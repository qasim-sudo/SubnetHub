<!-- Background art: a small network of computers, switches and links, drawn as SVG.
     preserveAspectRatio="xMidYMid slice" makes it fill any screen shape without stretching
     (like a cover photo): on a phone you see the middle part, on a wide screen all of it.
     The colours come from the theme, so it works in dark and light mode. -->
<script setup>
// Points on a 1600 x 1000 drawing. kind: "host" = computer, "switch" = switch/router.
const nodes = [
  { id: 1, x: 140, y: 160, kind: 'host' },
  { id: 2, x: 360, y: 90, kind: 'host' },
  { id: 3, x: 300, y: 300, kind: 'switch' },
  { id: 4, x: 110, y: 470, kind: 'host' },
  { id: 5, x: 470, y: 520, kind: 'host' },
  { id: 6, x: 620, y: 220, kind: 'switch' },
  { id: 7, x: 800, y: 110, kind: 'host' },
  { id: 8, x: 980, y: 260, kind: 'switch' },
  { id: 9, x: 1180, y: 120, kind: 'host' },
  { id: 10, x: 1300, y: 330, kind: 'switch' },
  { id: 11, x: 1490, y: 200, kind: 'host' },
  { id: 12, x: 1470, y: 560, kind: 'host' },
  { id: 13, x: 1160, y: 640, kind: 'host' },
  { id: 14, x: 900, y: 760, kind: 'switch' },
  { id: 15, x: 640, y: 860, kind: 'host' },
  { id: 16, x: 300, y: 800, kind: 'host' },
  { id: 17, x: 1080, y: 900, kind: 'host' },
  { id: 18, x: 1400, y: 860, kind: 'host' },
  { id: 19, x: 140, y: 900, kind: 'host' },
  { id: 20, x: 780, y: 520, kind: 'switch' },
]

// Which points are connected by a cable.
const links = [
  [1, 3], [2, 3], [4, 3], [5, 3], [3, 6], [6, 7], [6, 8], [8, 9], [8, 10],
  [10, 11], [10, 12], [10, 13], [6, 20], [8, 20], [20, 14], [14, 13], [14, 15],
  [14, 17], [15, 16], [16, 19], [16, 5], [13, 18], [17, 18],
]

// The few links that carry a moving red "packet".
const packetLinks = [[3, 6], [20, 14], [8, 10], [16, 5]]

function findNode(id) {
  for (const node of nodes) {
    if (node.id === id) {
      return node
    }
  }
  return null
}

// SVG path "M x1 y1 L x2 y2" for a link between two nodes.
function linePath(pair) {
  const a = findNode(pair[0])
  const b = findNode(pair[1])
  return 'M ' + a.x + ' ' + a.y + ' L ' + b.x + ' ' + b.y
}
</script>

<template>
  <svg class="network-art" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <g class="links">
      <path v-for="pair in links" :key="pair[0] + '-' + pair[1]" :d="linePath(pair)" />
    </g>

    <g class="nodes">
      <template v-for="node in nodes" :key="node.id">
        <!-- a switch is a small square, a computer is a ring -->
        <rect v-if="node.kind === 'switch'" :x="node.x - 9" :y="node.y - 9" width="18" height="18" rx="3" />
        <circle v-else :cx="node.x" :cy="node.y" r="7" />
      </template>
    </g>

    <g class="packets">
      <circle v-for="(pair, index) in packetLinks" :key="'p' + index" r="4">
        <animateMotion :dur="(5 + index * 2) + 's'" repeatCount="indefinite" :path="linePath(pair)" />
      </circle>
    </g>
  </svg>
</template>

<style scoped>
.network-art {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: -1;
  pointer-events: none;
}

.links path {
  stroke: var(--art);
  stroke-width: 1.2;
  fill: none;
}

.nodes rect,
.nodes circle {
  fill: var(--bg);
  stroke: var(--art-strong);
  stroke-width: 1.5;
}

.packets circle {
  fill: var(--accent);
  opacity: 0.8;
}

/* People who turn off animations in their system settings get a still picture. */
@media (prefers-reduced-motion: reduce) {
  .packets {
    display: none;
  }
}
</style>
