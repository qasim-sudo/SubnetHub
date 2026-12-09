<!-- Request an IP: pick one of your devices and a lab, and send a request.
     An admin then approves it (the backend gives the next free IP) or rejects it. -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'
import { formatDate } from '../format.js'

const requests = ref([])
const devicesWithoutIp = ref([])
const labs = ref([])
const deviceId = ref('')
const labId = ref('')
const reason = ref('')
const errorMessage = ref('')
const successMessage = ref('')
const busy = ref(false)

async function loadPage() {
  const requestResult = await api('GET', '/ip-requests')
  const deviceResult = await api('GET', '/devices')
  const labResult = await api('GET', '/labs')

  if (requestResult.ok) {
    requests.value = requestResult.data
  }
  if (labResult.ok) {
    labs.value = labResult.data
  }
  // Only devices that have no IP yet can ask for one.
  if (deviceResult.ok) {
    const list = []
    for (const device of deviceResult.data) {
      if (!device.ip_address) {
        list.push(device)
      }
    }
    devicesWithoutIp.value = list
  }
}

async function sendRequest() {
  errorMessage.value = ''
  successMessage.value = ''
  busy.value = true
  const body = { device_id: Number(deviceId.value), lab_id: Number(labId.value), reason: reason.value }
  const result = await api('POST', '/ip-requests', body)
  busy.value = false

  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Request sent for "' + result.data.device_name + '". An admin will approve or reject it.'
  deviceId.value = ''
  reason.value = ''
  await loadPage()
}

onMounted(loadPage)
</script>

<template>
  <h1 class="page-title">Request an IP</h1>
  <p class="page-subtitle">Ask for an IP for one of your devices in a lab.</p>

  <p v-if="devicesWithoutIp.length === 0" class="message">
    All your devices already have an IP, or you have no devices yet.
    <RouterLink to="/devices">Add a device</RouterLink>
  </p>

  <form v-else class="card form form-row" @submit.prevent="sendRequest">
    <label class="field">
      <span class="label">Device</span>
      <select v-model="deviceId" required>
        <option value="" disabled>Choose a device</option>
        <option v-for="device in devicesWithoutIp" :key="device.id" :value="device.id">
          {{ device.name }} ({{ device.mac }})
        </option>
      </select>
    </label>
    <label class="field">
      <span class="label">Lab</span>
      <select v-model="labId" required>
        <option value="" disabled>Choose a lab</option>
        <option v-for="lab in labs" :key="lab.id" :value="lab.id">
          {{ lab.name }}
          <template v-if="lab.subnet">({{ lab.subnet }})</template>
          <template v-else>(no subnet yet)</template>
        </option>
      </select>
    </label>
    <label class="field">
      <span class="label">Reason (optional)</span>
      <input v-model="reason" type="text" maxlength="500" placeholder="Lab work">
    </label>
    <button class="btn" type="submit" :disabled="busy">Send request</button>
  </form>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
  <div v-if="successMessage" class="message success">{{ successMessage }}</div>

  <div class="card table-card">
    <div class="label">Your requests ({{ requests.length }})</div>
    <p v-if="requests.length === 0" class="hint">No requests yet.</p>
    <table v-else class="table">
      <thead>
        <tr>
          <th>Device</th>
          <th>Lab</th>
          <th>Reason</th>
          <th>Status</th>
          <th>Admin note</th>
          <th>Sent</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in requests" :key="item.id">
          <td>{{ item.device_name }}</td>
          <td>{{ item.lab_name }}</td>
          <td class="muted">{{ item.reason }}</td>
          <td><span class="badge" :class="item.status">{{ item.status }}</span></td>
          <td class="muted">{{ item.admin_note }}</td>
          <td class="muted">{{ formatDate(item.created_at) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
