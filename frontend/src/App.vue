<!-- The main layout: top bar with the menu and the theme switch, then the current page. -->
<script setup>
import { ref } from 'vue'
import { getTheme, setTheme } from './theme.js'

const theme = ref(getTheme())

function toggleTheme() {
  if (theme.value === 'dark') {
    theme.value = 'light'
  } else {
    theme.value = 'dark'
  }
  setTheme(theme.value)
}
</script>

<template>
  <header class="topbar">
    <RouterLink to="/" class="brand">SUBNETHUB<span class="red-dot"></span></RouterLink>

    <nav class="nav">
      <RouterLink to="/">Status</RouterLink>
    </nav>

    <div class="topbar-right">
      <button class="btn outline" @click="toggleTheme">
        <span v-if="theme === 'dark'">Light mode</span>
        <span v-else>Dark mode</span>
      </button>
    </div>
  </header>

  <main class="page">
    <RouterView />
  </main>

  <footer class="footer">SubnetHub &middot; Straw Hat &middot; CN Project Phase 2</footer>
</template>
