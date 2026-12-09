<!-- The main layout: top bar with the menu and the theme switch, then the current page. -->
<script setup>
import { ref } from 'vue'
import { getTheme, setTheme } from './theme.js'
import { currentUser, isAdmin } from './auth.js'
import NetworkArt from './components/NetworkArt.vue'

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
  <NetworkArt />

  <header class="topbar">
    <RouterLink to="/" class="brand">SUBNETHUB<span class="red-dot"></span></RouterLink>

    <nav class="nav">
      <RouterLink to="/">Status</RouterLink>
      <template v-if="currentUser">
        <RouterLink to="/devices">Devices</RouterLink>
        <RouterLink to="/requests">Request IP</RouterLink>
        <RouterLink to="/my-ips">My IPs</RouterLink>
        <RouterLink to="/labs">Labs</RouterLink>
        <RouterLink v-if="isAdmin()" to="/admin/requests">Approve</RouterLink>
        <RouterLink to="/account">Account</RouterLink>
      </template>
      <template v-else>
        <RouterLink to="/login">Log in</RouterLink>
        <RouterLink to="/register">Register</RouterLink>
      </template>
    </nav>

    <div class="topbar-right">
      <span v-if="currentUser" class="user-chip">
        {{ currentUser.full_name }} <span class="badge">{{ currentUser.role }}</span>
      </span>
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
