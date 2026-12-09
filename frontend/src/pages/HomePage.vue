<!-- Status page: is the backend up, can it reach the database, and who is connecting?
     It uses the two public endpoints /health and /whoami, so no login is needed. -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'

const health = ref(null)
const whoami = ref(null)
const errorMessage = ref('')
const loading = ref(false)

async function loadStatus() {
  loading.value = true
  errorMessage.value = ''

  const healthResult = await api('GET', '/health')
  const whoamiResult = await api('GET', '/whoami')

  if (healthResult.ok) {
    health.value = healthResult.data
  } else {
    errorMessage.value = healthResult.message
  }
  if (whoamiResult.ok) {
    whoami.value = whoamiResult.data
  }
  loading.value = false
}

onMounted(loadStatus)
</script>

<template>
  <h1 class="page-title">System status</h1>
  <p class="page-subtitle">Live answers from the SubnetHub backend.</p>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>

  <div class="cards">
    <div class="card">
      <div class="label">Server</div>
      <div class="big-value">{{ health ? health.hostname : '...' }}</div>
      <div class="row"><span class="key">Server IP</span><span class="mono">{{ health ? health.server_ip : '...' }}</span></div>
    </div>

    <div class="card">
      <div class="label">Database</div>
      <div class="big-value" v-if="health">
        <span class="status-dot" :class="{ bad: !health.database }"></span>
        <span v-if="health.database">ONLINE</span>
        <span v-else>OFFLINE</span>
      </div>
      <div class="big-value" v-else>...</div>
      <div class="row"><span class="key">PostgreSQL</span><span class="mono">127.0.0.1:5432</span></div>
    </div>

    <div class="card">
      <div class="label">Your connection</div>
      <div class="big-value">{{ whoami ? whoami.connection.toUpperCase() : '...' }}</div>
      <div class="row"><span class="key">Your IP</span><span class="mono">{{ whoami ? whoami.client_ip : '...' }}</span></div>
    </div>
  </div>

  <p style="margin-top: 24px">
    <button class="btn" @click="loadStatus" :disabled="loading">Refresh</button>
  </p>
</template>
