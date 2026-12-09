<!-- Login: POST /api/v1/auth/login. The backend puts the token in an HttpOnly cookie. -->
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { loadCurrentUser } from '../auth.js'

const router = useRouter()
const email = ref('')
const password = ref('')
const errorMessage = ref('')
const busy = ref(false)

async function login() {
  errorMessage.value = ''
  busy.value = true
  const result = await api('POST', '/auth/login', { email: email.value, password: password.value })
  busy.value = false

  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  // The cookie is set now. Ask /auth/me who we are, then go to the dashboard.
  await loadCurrentUser()
  router.push('/')
}
</script>

<template>
  <div class="form-box">
    <h1 class="page-title">Log in</h1>
    <p class="page-subtitle">Use your SubnetHub account.</p>

    <form class="card form" @submit.prevent="login">
      <label class="field">
        <span class="label">Email</span>
        <input v-model="email" type="email" required autocomplete="username">
      </label>
      <label class="field">
        <span class="label">Password</span>
        <input v-model="password" type="password" required autocomplete="current-password">
      </label>

      <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>

      <button class="btn" type="submit" :disabled="busy">Log in</button>
      <p class="hint">No account yet? <RouterLink to="/register">Register</RouterLink></p>
    </form>
  </div>
</template>
