<!-- Account: shows who is logged in, lets the user change the password and log out. -->
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { currentUser, logout } from '../auth.js'

const router = useRouter()
const oldPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const errorMessage = ref('')
const successMessage = ref('')
const busy = ref(false)

async function changePassword() {
  errorMessage.value = ''
  successMessage.value = ''
  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = 'New passwords do not match.'
    return
  }
  busy.value = true
  const body = { old_password: oldPassword.value, new_password: newPassword.value }
  const result = await api('PUT', '/auth/password', body)
  busy.value = false

  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Password changed.'
  oldPassword.value = ''
  newPassword.value = ''
  confirmPassword.value = ''
}

async function logoutAndLeave() {
  await logout()
  router.push('/login')
}
</script>

<template>
  <h1 class="page-title">Account</h1>
  <p class="page-subtitle">Your details and password.</p>

  <!-- v-if: after logout the user is gone for a moment before the page changes -->
  <div class="cards" v-if="currentUser">
    <div class="card">
      <div class="label">Signed in as</div>
      <div class="big-value">{{ currentUser.full_name }}</div>
      <div class="row"><span class="key">Email</span><span class="mono">{{ currentUser.email }}</span></div>
      <div class="row"><span class="key">Role</span><span class="badge">{{ currentUser.role }}</span></div>
      <p><button class="btn outline" @click="logoutAndLeave">Log out</button></p>
    </div>

    <form class="card form" @submit.prevent="changePassword">
      <div class="label">Change password</div>
      <label class="field">
        <span class="label">Old password</span>
        <input v-model="oldPassword" type="password" required autocomplete="current-password">
      </label>
      <label class="field">
        <span class="label">New password (at least 8 characters)</span>
        <input v-model="newPassword" type="password" required minlength="8" autocomplete="new-password">
      </label>
      <label class="field">
        <span class="label">Confirm new password</span>
        <input v-model="confirmPassword" type="password" required minlength="8" autocomplete="new-password">
      </label>

      <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
      <div v-if="successMessage" class="message success">{{ successMessage }}</div>

      <button class="btn" type="submit" :disabled="busy">Change password</button>
    </form>
  </div>
</template>
