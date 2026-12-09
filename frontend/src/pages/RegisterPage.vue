<!-- Register: POST /api/v1/auth/register. New accounts are always normal users. -->
<script setup>
import { ref } from 'vue'
import { api } from '../api.js'

const fullName = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const errorMessage = ref('')
const successMessage = ref('')
const busy = ref(false)

async function register() {
  errorMessage.value = ''
  successMessage.value = ''
  // Check here first, so a typo in the password is caught before anything is sent.
  if (password.value !== confirmPassword.value) {
    errorMessage.value = 'Passwords do not match.'
    return
  }
  busy.value = true
  const body = { full_name: fullName.value, email: email.value, password: password.value }
  const result = await api('POST', '/auth/register', body)
  busy.value = false

  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Account created. You can log in now.'
  fullName.value = ''
  email.value = ''
  password.value = ''
  confirmPassword.value = ''
}
</script>

<template>
  <div class="form-box">
    <h1 class="page-title">Register</h1>
    <p class="page-subtitle">Create a user account.</p>

    <form class="card form" @submit.prevent="register">
      <label class="field">
        <span class="label">Full name</span>
        <input v-model="fullName" type="text" required minlength="2" autocomplete="name">
      </label>
      <label class="field">
        <span class="label">Email</span>
        <input v-model="email" type="email" required autocomplete="username">
      </label>
      <label class="field">
        <span class="label">Password (at least 8 characters)</span>
        <input v-model="password" type="password" required minlength="8" autocomplete="new-password">
      </label>
      <label class="field">
        <span class="label">Confirm password</span>
        <input v-model="confirmPassword" type="password" required minlength="8" autocomplete="new-password">
      </label>

      <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
      <div v-if="successMessage" class="message success">{{ successMessage }}</div>

      <button class="btn" type="submit" :disabled="busy">Create account</button>
      <p class="hint">Already registered? <RouterLink to="/login">Log in</RouterLink></p>
    </form>
  </div>
</template>
