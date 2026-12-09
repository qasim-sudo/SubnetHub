<!-- My devices: the form (name, type, MAC) and the list of stored devices.
     The backend saves the MAC encrypted and sends it back decrypted. -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'
import { isAdmin } from '../auth.js'

// Same list as DEVICE_TYPES in the backend (app/schemas.py).
const deviceTypes = ['laptop', 'desktop', 'phone', 'tablet', 'printer', 'server', 'other']

const devices = ref([])
const name = ref('')
const deviceType = ref('laptop')
const mac = ref('')
const errorMessage = ref('')
const successMessage = ref('')
const busy = ref(false)

async function loadDevices() {
  const result = await api('GET', '/devices')
  if (result.ok) {
    devices.value = result.data
  } else {
    errorMessage.value = result.message
  }
}

async function addDevice() {
  errorMessage.value = ''
  successMessage.value = ''
  busy.value = true
  const body = { name: name.value, device_type: deviceType.value, mac: mac.value }
  const result = await api('POST', '/devices', body)
  busy.value = false

  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Device "' + result.data.name + '" saved.'
  name.value = ''
  mac.value = ''
  await loadDevices()
}

async function deleteDevice(device) {
  errorMessage.value = ''
  successMessage.value = ''
  const result = await api('DELETE', '/devices/' + device.id)
  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Device "' + device.name + '" deleted.'
  await loadDevices()
}

function formatDate(text) {
  return new Date(text).toLocaleString()
}

onMounted(loadDevices)
</script>

<template>
  <h1 class="page-title">My devices</h1>
  <p class="page-subtitle" v-if="isAdmin()">As an admin you see the devices of all users.</p>
  <p class="page-subtitle" v-else>Add a device, then request an IP for it.</p>

  <form class="card form form-row" @submit.prevent="addDevice">
    <label class="field">
      <span class="label">Device name</span>
      <input v-model="name" type="text" required minlength="2" placeholder="My laptop">
    </label>
    <label class="field">
      <span class="label">Type</span>
      <select v-model="deviceType">
        <option v-for="type in deviceTypes" :key="type" :value="type">{{ type }}</option>
      </select>
    </label>
    <label class="field">
      <span class="label">MAC address</span>
      <input v-model="mac" type="text" required placeholder="AA:BB:CC:DD:EE:FF" class="mono">
    </label>
    <button class="btn" type="submit" :disabled="busy">Add device</button>
  </form>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
  <div v-if="successMessage" class="message success">{{ successMessage }}</div>

  <div class="card table-card">
    <div class="label">Stored devices ({{ devices.length }})</div>
    <p v-if="devices.length === 0" class="hint">No devices yet.</p>
    <table v-else class="table">
      <thead>
        <tr>
          <th>Name</th>
          <th>Type</th>
          <th>MAC address</th>
          <th>IP address</th>
          <th v-if="isAdmin()">Owner id</th>
          <th>Added</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="device in devices" :key="device.id">
          <td>{{ device.name }}</td>
          <td><span class="badge">{{ device.device_type }}</span></td>
          <td class="mono">{{ device.mac }}</td>
          <td class="mono">
            <span v-if="device.ip_address">{{ device.ip_address }}</span>
            <span v-else class="muted">none</span>
          </td>
          <td v-if="isAdmin()" class="mono">{{ device.owner_id }}</td>
          <td class="muted">{{ formatDate(device.created_at) }}</td>
          <td><button class="btn outline small" @click="deleteDevice(device)">Delete</button></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
