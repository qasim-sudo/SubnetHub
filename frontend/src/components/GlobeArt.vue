<!-- Background art: a slowly turning globe made of dots, with red arcs between a few
     points (like data travelling between labs). It is drawn on a <canvas> because
     about 2,500 dots move every frame. The globe size comes from the smaller
     side of the screen, so it fits phones and wide screens. -->
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const canvas = ref(null)
let frameId = 0
let dots = []

// [latitude, longitude] pairs in degrees: each arc joins two points on the globe.
const arcs = [
  [[31, 74], [51, 0]],
  [[31, 74], [40, -74]],
  [[1, 104], [-34, 151]],
  [[35, 139], [37, -122]],
  [[-23, -46], [52, 13]],
]

function toRadians(degrees) {
  return degrees * Math.PI / 180
}

// A point on the globe as x, y, z on a sphere of radius 1.
function toVector(latitude, longitude) {
  const lat = toRadians(latitude)
  const lon = toRadians(longitude)
  return { x: Math.cos(lat) * Math.sin(lon), y: Math.sin(lat), z: Math.cos(lat) * Math.cos(lon) }
}

// Make evenly spaced dots: fewer dots on the rings near the poles.
function makeDots() {
  const list = []
  for (let latitude = -86; latitude <= 86; latitude = latitude + 4) {
    const count = Math.round(90 * Math.cos(toRadians(latitude)))
    for (let i = 0; i < count; i++) {
      list.push(toVector(latitude, (i * 360) / count))
    }
  }
  dots = list
}

// Turn the globe (around its axis), then tilt it a little towards the viewer.
function rotate(point, turn) {
  const x = point.x * Math.cos(turn) + point.z * Math.sin(turn)
  const z = -point.x * Math.sin(turn) + point.z * Math.cos(turn)
  const tilt = 0.35
  const y = point.y * Math.cos(tilt) - z * Math.sin(tilt)
  const z2 = point.y * Math.sin(tilt) + z * Math.cos(tilt)
  return { x: x, y: y, z: z2 }
}

// A point between a and b (t from 0 to 1), lifted above the surface in the middle.
function arcPoint(a, b, t) {
  const x = a.x + (b.x - a.x) * t
  const y = a.y + (b.y - a.y) * t
  const z = a.z + (b.z - a.z) * t
  const length = Math.sqrt(x * x + y * y + z * z)
  const lift = 1 + 0.1 * Math.sin(Math.PI * t)
  return { x: (x / length) * lift, y: (y / length) * lift, z: (z / length) * lift }
}

function themeColor(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

function draw(time) {
  const element = canvas.value
  if (element === null) {
    return
  }
  const context = element.getContext('2d')
  const width = window.innerWidth
  const height = window.innerHeight
  const centerX = width / 2
  const centerY = height / 2
  const radius = Math.min(width, height) * 0.44
  const turn = time / 9000
  const dotColor = themeColor('--text')
  const accent = themeColor('--accent')

  context.clearRect(0, 0, width, height)

  // a thin rim so the round shape is easy to see
  context.strokeStyle = dotColor
  context.globalAlpha = 0.12
  context.lineWidth = 1
  context.beginPath()
  context.arc(centerX, centerY, radius, 0, Math.PI * 2)
  context.stroke()

  // dots: the front half bright, the back half very faint
  context.fillStyle = dotColor
  for (const dot of dots) {
    const p = rotate(dot, turn)
    if (p.z > 0) {
      context.globalAlpha = 0.12 + 0.43 * p.z
    } else {
      context.globalAlpha = 0.05
    }
    context.beginPath()
    context.arc(centerX + p.x * radius, centerY - p.y * radius, 0.8 + 0.9 * Math.max(p.z, 0), 0, Math.PI * 2)
    context.fill()
  }

  // red arcs and the packets moving along them (only the parts on the front side)
  context.strokeStyle = accent
  context.fillStyle = accent
  context.lineWidth = 1.2
  for (let i = 0; i < arcs.length; i++) {
    const a = toVector(arcs[i][0][0], arcs[i][0][1])
    const b = toVector(arcs[i][1][0], arcs[i][1][1])
    context.globalAlpha = 0.6
    context.beginPath()
    let drawing = false
    for (let step = 0; step <= 40; step++) {
      const p = rotate(arcPoint(a, b, step / 40), turn)
      const x = centerX + p.x * radius
      const y = centerY - p.y * radius
      if (p.z > 0 && drawing) {
        context.lineTo(x, y)
      } else if (p.z > 0) {
        context.moveTo(x, y)
        drawing = true
      } else {
        drawing = false
      }
    }
    context.stroke()

    // each packet takes 4 to 6 seconds to cross its arc
    const t = ((time / (4000 + i * 500)) + i * 0.3) % 1
    const packet = rotate(arcPoint(a, b, t), turn)
    if (packet.z > 0) {
      context.globalAlpha = 0.9
      context.beginPath()
      context.arc(centerX + packet.x * radius, centerY - packet.y * radius, 2.6, 0, Math.PI * 2)
      context.fill()
    }
  }
  context.globalAlpha = 1
}

// Make the canvas match the window; devicePixelRatio keeps it sharp on high-resolution screens.
function resize() {
  const element = canvas.value
  const ratio = window.devicePixelRatio || 1
  element.width = window.innerWidth * ratio
  element.height = window.innerHeight * ratio
  element.getContext('2d').setTransform(ratio, 0, 0, ratio, 0, 0)
  draw(performance.now())
}

function animate(time) {
  draw(time)
  frameId = requestAnimationFrame(animate)
}

// People who turn off animations in their system settings get a still globe.
function reducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

// Redraw at once when dark/light mode changes (needed when the globe is not moving).
const themeWatcher = new MutationObserver(function () {
  draw(performance.now())
})

onMounted(function () {
  makeDots()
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
  <canvas ref="canvas" class="globe-art" aria-hidden="true"></canvas>
</template>

<style scoped>
.globe-art {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: -1;
  pointer-events: none;
}
</style>
