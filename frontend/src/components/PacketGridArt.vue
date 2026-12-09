<!-- Background art: some dots of the page's dot grid light up in red, a few in a row,
     like IP addresses being given out one after another (.2, .3, .4 ...) and then
     fading away again. It uses the same 18px spacing as the dot grid in style.css,
     so the lit squares sit exactly on the dots on any screen size. -->
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const GRID = 18          // same as background-size in style.css
const NEW_RUN_EVERY = 300 // ms between new runs
const CELL_DELAY = 140    // ms between two squares of the same run
const LIFETIME = 2600     // ms a square stays visible (fade in + fade out)

const canvas = ref(null)
let frameId = 0
let runs = []
let lastRunTime = 0

// A run: a row of 3 to 6 grid cells next to each other, started at "start".
function makeRun(time) {
  const columns = Math.floor(window.innerWidth / GRID)
  const rows = Math.floor(window.innerHeight / GRID)
  const length = 3 + Math.floor(Math.random() * 4)
  return {
    column: Math.floor(Math.random() * (columns - length)),
    row: Math.floor(Math.random() * rows),
    length: length,
    start: time,
  }
}

// How visible a square is (0 to 1), "age" ms after it appeared.
function brightness(age) {
  if (age < 0 || age > LIFETIME) {
    return 0
  }
  return Math.sin((Math.PI * age) / LIFETIME)
}

function draw(time) {
  const element = canvas.value
  if (element === null) {
    return
  }
  const context = element.getContext('2d')
  context.clearRect(0, 0, window.innerWidth, window.innerHeight)
  context.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()

  for (const run of runs) {
    for (let i = 0; i < run.length; i++) {
      const age = time - run.start - i * CELL_DELAY
      const alpha = brightness(age)
      if (alpha > 0) {
        // the dots are in the middle of each 18px tile, so the centre is at 9px
        const x = (run.column + i) * GRID + GRID / 2
        const y = run.row * GRID + GRID / 2
        context.globalAlpha = alpha * 0.8
        context.fillRect(x - 3, y - 3, 6, 6)
      }
    }
  }
  context.globalAlpha = 1
}

// Drop runs that have fully faded out.
function removeOldRuns(time) {
  const stillVisible = []
  for (const run of runs) {
    const end = run.start + run.length * CELL_DELAY + LIFETIME
    if (time < end) {
      stillVisible.push(run)
    }
  }
  runs = stillVisible
}

function animate(time) {
  if (time - lastRunTime > NEW_RUN_EVERY) {
    runs.push(makeRun(time))
    lastRunTime = time
  }
  removeOldRuns(time)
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
  draw(performance.now())
}

// People who turn off animations in their system settings get a few still squares.
function drawStillPicture() {
  const time = performance.now()
  for (let i = 0; i < 8; i++) {
    const run = makeRun(time)
    // start them back in time so they are half-way, at full brightness
    run.start = time - LIFETIME / 2
    runs.push(run)
  }
  draw(time)
}

function reducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

onMounted(function () {
  resize()
  window.addEventListener('resize', resize)
  if (reducedMotion()) {
    drawStillPicture()
  } else {
    frameId = requestAnimationFrame(animate)
  }
})

onUnmounted(function () {
  cancelAnimationFrame(frameId)
  window.removeEventListener('resize', resize)
})
</script>

<template>
  <canvas ref="canvas" class="packet-grid-art" aria-hidden="true"></canvas>
</template>

<style scoped>
.packet-grid-art {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: -1;
  pointer-events: none;
}
</style>
