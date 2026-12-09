<!-- The round profile icon in the top-right corner. Clicking it opens a small
     floating panel with the user's details, a link to the account page and log out. -->
<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { currentUser, logout } from '../auth.js'
import { initials } from '../format.js'

const router = useRouter()
const open = ref(false)
// the whole menu (icon + panel), used to see if a click was outside it
const menuBox = ref(null)

function toggle() {
  open.value = !open.value
}

function close() {
  open.value = false
}

// Clicking anywhere outside the menu closes it.
function onPageClick(event) {
  if (menuBox.value !== null && !menuBox.value.contains(event.target)) {
    close()
  }
}

// The Escape key closes it too.
function onKey(event) {
  if (event.key === 'Escape') {
    close()
  }
}

function goToAccount() {
  close()
  router.push('/account')
}

async function logoutAndLeave() {
  close()
  await logout()
  router.push('/login')
}

onMounted(function () {
  document.addEventListener('click', onPageClick)
  document.addEventListener('keydown', onKey)
})

onUnmounted(function () {
  document.removeEventListener('click', onPageClick)
  document.removeEventListener('keydown', onKey)
})
</script>

<template>
  <div class="profile" ref="menuBox">
    <button class="avatar" :class="{ active: open }" @click="toggle" :aria-expanded="open" aria-label="Open profile menu">
      {{ initials(currentUser.full_name) }}
      <span class="online-dot"></span>
    </button>

    <div v-if="open" class="profile-panel">
      <div class="panel-head">
        <div class="avatar big">{{ initials(currentUser.full_name) }}</div>
        <div>
          <div class="panel-name">{{ currentUser.full_name }}</div>
          <div class="panel-email mono">{{ currentUser.email }}</div>
        </div>
      </div>
      <div class="panel-role"><span class="badge">{{ currentUser.role }}</span></div>
      <button class="panel-item" @click="goToAccount">Account settings</button>
      <button class="panel-item danger-text" @click="logoutAndLeave">Log out</button>
    </div>
  </div>
</template>

<style scoped>
.profile {
  position: relative;
}

.profile-panel {
  position: absolute;
  right: 0;
  top: 54px;
  width: 290px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 18px;
  z-index: 10;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.35);
}

.panel-head {
  display: flex;
  gap: 14px;
  align-items: center;
}

.panel-name {
  font-weight: 600;
}

.panel-email {
  color: var(--muted);
  font-size: 12px;
  word-break: break-all;
}

.panel-role {
  margin: 14px 0 10px 0;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--line);
}

.panel-item {
  display: block;
  width: 100%;
  text-align: left;
  font: inherit;
  font-size: 12px;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--text);
  background: transparent;
  border: none;
  border-radius: 10px;
  padding: 10px 12px;
  cursor: pointer;
}

.panel-item:hover {
  background: var(--line);
}

.danger-text {
  color: var(--accent);
}
</style>
