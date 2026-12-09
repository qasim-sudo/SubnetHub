<!-- Account: shows who is logged in, lets the user change the password and log out. -->
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { currentUser, logout } from '../auth.js'
import { formatDate, initials } from '../format.js'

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
  <!-- v-if: after logout the user is gone for a moment before the page changes -->
  <div v-if="currentUser" class="account">
    <section class="card profile-card">
      <div class="avatar huge">{{ initials(currentUser.full_name) }}</div>
      <div class="profile-info">
        <div class="label">Signed in as</div>
        <h1 class="profile-name">{{ currentUser.full_name }}</h1>
        <div class="profile-meta">
          <span class="mono">{{ currentUser.email }}</span>
          <span class="badge">{{ currentUser.role }}</span>
        </div>
        <div class="muted small-text">Member since {{ formatDate(currentUser.created_at) }}</div>
      </div>
      <button class="btn outline profile-logout" @click="logoutAndLeave">Log out</button>
    </section>

    <form class="card form password-card" @submit.prevent="changePassword">
      <div class="label">Change password</div>
      <label class="field">
        <span class="label">Old password</span>
        <input v-model="oldPassword" type="password" required autocomplete="current-password">
      </label>
      <div class="two-fields">
        <label class="field">
          <span class="label">New password (8+ characters)</span>
          <input v-model="newPassword" type="password" required minlength="8" autocomplete="new-password">
        </label>
        <label class="field">
          <span class="label">Confirm new password</span>
          <input v-model="confirmPassword" type="password" required minlength="8" autocomplete="new-password">
        </label>
      </div>

      <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
      <div v-if="successMessage" class="message success">{{ successMessage }}</div>

      <button class="btn" type="submit" :disabled="busy">Change password</button>
    </form>
  </div>
</template>

<style scoped>
.account {
  max-width: 760px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* big profile card: icon, name and details side by side */
.profile-card {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.profile-info {
  flex: 1 1 260px;
}

.profile-name {
  font-family: "Doto", monospace;
  font-weight: 800;
  font-size: 32px;
  margin: 0 0 8px 0;
  line-height: 1.1;
}

.profile-meta {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.small-text {
  font-size: 13px;
}

.profile-logout {
  align-self: flex-start;
}

/* new password + confirm side by side on wide screens */
.two-fields {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.two-fields .field {
  flex: 1 1 220px;
}
</style>
