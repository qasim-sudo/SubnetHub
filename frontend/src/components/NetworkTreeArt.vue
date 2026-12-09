<!-- Background art: a small campus network drawn like a textbook diagram.
     One router at the top (with the uplink to the internet), switches under it,
     computers under each switch. Red packets travel router -> switch -> PC and back up.
     The layout is worked out from the window size, so it fits phones and wide screens. -->
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const SPEED = 0.12           // pixels per millisecond
const NEW_PACKET_EVERY = 900 // ms between new packets

const canvas = ref(null)
let frameId = 0
let router = null
let switches = []
let computers = []
let packets = []
let lastPacketTime = 0

// Work out where every device goes for the current window size.
function makeLayout() {
  const width = window.innerWidth
  const height = window.innerHeight
  // fewer devices on small screens so they do not overlap
  let switchCount = 4
  let pcsPerSwitch = 3
  if (width < 1200) {
    switchCount = 3
  }
  if (width < 700) {
    switchCount = 2
    pcsPerSwitch = 2
  }

  router = { x: width / 2, y: height * 0.22, label: 'router 10.10.0.1' }
  switches = []
  computers = []
  packets = []
  const section = width / switchCount
  const spacing = Math.min(section / pcsPerSwitch, 130)
  for (let i = 0; i < switchCount; i++) {
    const sw = { x: section * (i + 0.5), y: height * 0.52, label: 'switch ' + (i + 1) }
    switches.push(sw)
    for (let j = 0; j < pcsPerSwitch; j++) {
      const x = sw.x + (j - (pcsPerSwitch - 1) / 2) * spacing
      const label = '10.10.' + (i + 1) + '.' + (j + 2)
      computers.push({ x: x, y: height * 0.82, parent: sw, label: label })
    }
  }
}

// The cable from a parent down to a child, with right-angle turns like a diagram:
// down from the parent, across, then down into the child.
function cablePoints(parent, child) {
  const middleY = (parent.y + child.y) / 2
  return [
    { x: parent.x, y: parent.y },
    { x: parent.x, y: middleY },
    { x: child.x, y: middleY },
    { x: child.x, y: child.y },
  ]
}

// A new packet goes down to a random PC, or comes up from one (half the time each).
function makePacket(time) {
  const pc = computers[Math.floor(Math.random() * computers.length)]
  const points = cablePoints(router, pc.parent)
  const lower = cablePoints(pc.parent, pc)
  for (let i = 1; i < lower.length; i++) {
    points.push(lower[i])
  }
  if (Math.random() < 0.5) {
    points.reverse()
  }
  return { points: points, start: time }
}

// Where a packet is after travelling "distance" pixels along its points, or null at the end.
// Every piece of cable is straight up/down or left/right, so its length is |dx| + |dy|.
function positionAlong(points, distance) {
  let left = distance
  for (let i = 1; i < points.length; i++) {
    const dx = points[i].x - points[i - 1].x
    const dy = points[i].y - points[i - 1].y
    const length = Math.abs(dx) + Math.abs(dy)
    if (length > 0 && left <= length) {
      const t = left / length
      return { x: points[i - 1].x + dx * t, y: points[i - 1].y + dy * t }
    }
    left = left - length
  }
  return null
}

function themeColor(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

function drawCable(context, parent, child) {
  const points = cablePoints(parent, child)
  context.beginPath()
  context.moveTo(points[0].x, points[0].y)
  for (let i = 1; i < points.length; i++) {
    context.lineTo(points[i].x, points[i].y)
  }
  context.stroke()
}

// Router: a circle with a line through it (the usual diagram symbol).
function drawRouter(context, device) {
  context.beginPath()
  context.arc(device.x, device.y, 13, 0, Math.PI * 2)
  context.fill()
  context.stroke()
  context.beginPath()
  context.moveTo(device.x - 7, device.y)
  context.lineTo(device.x + 7, device.y)
  context.stroke()
}

// Switch: a flat box with two small ports.
function drawSwitch(context, device) {
  context.beginPath()
  context.rect(device.x - 18, device.y - 8, 36, 16)
  context.fill()
  context.stroke()
  context.strokeRect(device.x - 10, device.y - 2, 6, 4)
  context.strokeRect(device.x + 4, device.y - 2, 6, 4)
}

// Computer: a small screen on a stand.
function drawComputer(context, device) {
  context.beginPath()
  context.rect(device.x - 11, device.y - 9, 22, 15)
  context.fill()
  context.stroke()
  context.beginPath()
  context.moveTo(device.x, device.y + 6)
  context.lineTo(device.x, device.y + 10)
  context.moveTo(device.x - 6, device.y + 10)
  context.lineTo(device.x + 6, device.y + 10)
  context.stroke()
}

function drawLabel(context, device, offsetY) {
  context.fillText(device.label, device.x, device.y + offsetY)
}
function draw(time) {
  const element = canvas.value
  if (element === null) {
    return
  }
  const context = element.getContext('2d')
  const text = themeColor('--text')
  const background = themeColor('--bg')
  context.clearRect(0, 0, window.innerWidth, window.innerHeight)

  // cables: the uplink to the internet (dashed), then router -> switches -> computers
  context.strokeStyle = text
  context.lineWidth = 1
  context.globalAlpha = 0.16
  context.setLineDash([4, 5])
  context.beginPath()
  context.moveTo(router.x, 0)
  context.lineTo(router.x, router.y)
  context.stroke()
  context.setLineDash([])
  for (const sw of switches) {
    drawCable(context, router, sw)
  }
  for (const pc of computers) {
    drawCable(context, pc.parent, pc)
  }

  // devices: filled with the page colour so the cables stop at their edges
  context.fillStyle = background
  context.globalAlpha = 0.45
  context.lineWidth = 1.2
  drawRouter(context, router)
  for (const sw of switches) {
    drawSwitch(context, sw)
  }
  for (const pc of computers) {
    drawComputer(context, pc)
  }

  // small labels under the devices
  context.fillStyle = text
  context.globalAlpha = 0.35
  context.font = '10px ui-monospace, "DejaVu Sans Mono", monospace'
  context.textAlign = 'center'
  drawLabel(context, router, 30)
  for (const sw of switches) {
    drawLabel(context, sw, 24)
  }
  for (const pc of computers) {
    drawLabel(context, pc, 26)
  }

  // red packets
  context.fillStyle = themeColor('--accent')
  context.globalAlpha = 0.9
  for (const packet of packets) {
    const spot = positionAlong(packet.points, (time - packet.start) * SPEED)
    if (spot !== null) {
      context.fillRect(spot.x - 3, spot.y - 3, 6, 6)
    }
  }
  context.globalAlpha = 1
}

// Drop packets that reached the end of their path.
function removeFinishedPackets(time) {
  const stillMoving = []
  for (const packet of packets) {
    if (positionAlong(packet.points, (time - packet.start) * SPEED) !== null) {
      stillMoving.push(packet)
    }
  }
  packets = stillMoving
}

function animate(time) {
  if (time - lastPacketTime > NEW_PACKET_EVERY) {
    packets.push(makePacket(time))
    lastPacketTime = time
  }
  removeFinishedPackets(time)
  draw(time)
  frameId = requestAnimationFrame(animate)
}

// Make the canvas match the window; devicePixelRatio keeps it sharp on high-resolution screens.
function resize() {
  const element = canvas.value
  const ratio = window.devicePixelRatio || 1
  element.width = window.innerWidth * ratio
  element.height = window.innerHeight * ratio
  element.getContext('2d').setTransform(ratio, 0, 0, ratio, 0, 0)
  makeLayout()
  draw(performance.now())
}

// People who turn off animations in their system settings get a still diagram.
function reducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Redraw at once when dark/light mode changes (needed when nothing is moving).
const themeWatcher = new MutationObserver(function () {
  draw(performance.now())
})

onMounted(function () {
  resize()
  window.addEventListener('resize', resize)
  themeWatcher.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] })
  if (!reducedMotion()) {
    frameId = requestAnimationFrame(animate)
  }
})

onUnmounted(function () {
  cancelAnimationFrame(frameId)
  window.removeEventListener('resize', resize)
  themeWatcher.disconnect()
})
</script>

<template>
  <canvas ref="canvas" class="network-tree-art" aria-hidden="true"></canvas>
</template>

<style scoped>
.network-tree-art {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: -1;
  pointer-events: none;
}
</style>
