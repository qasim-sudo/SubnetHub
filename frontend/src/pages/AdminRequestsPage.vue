<!-- Admin only: approve or reject IP requests.
     Approve: the backend picks the next free IP in the lab's subnet.
     Reject: the admin must write a short note that the user will see. -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'
import { formatDate } from '../format.js'

const statusChoices = ['pending', 'approved', 'rejected', 'all']
const statusFilter = ref('pending')
const requests = ref([])
// the note typed for each request, by request id
const notes = ref({})
const errorMessage = ref('')
const successMessage = ref('')

async function loadRequests() {
  let path = '/ip-requests'
  if (statusFilter.value !== 'all') {
    path = path + '?status=' + statusFilter.value
  }
  const result = await api('GET', path)
  if (result.ok) {
    requests.value = result.data
  } else {
    errorMessage.value = result.message
  }
}

function clearMessages() {
  errorMessage.value = ''
  successMessage.value = ''
}

async function approve(item) {
  clearMessages()
  const result = await api('PATCH', '/ip-requests/' + item.id + '/approve')
  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Approved: ' + item.device_name + ' got ' + result.data.ip_address + ' in ' + result.data.cidr
  await loadRequests()
}

async function reject(item) {
  clearMessages()
  let note = notes.value[item.id]
  if (!note) {
    note = ''
  }
  const result = await api('PATCH', '/ip-requests/' + item.id + '/reject', { note: note })
  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'Rejected the request for ' + item.device_name + '.'
  await loadRequests()
}

async function changeFilter(status) {
  statusFilter.value = status
  clearMessages()
  await loadRequests()
}

onMounted(loadRequests)
</script>

<template>
  <h1 class="page-title">IP requests</h1>
  <p class="page-subtitle">Approve gives the next free IP in the lab's subnet. Reject needs a short note.</p>

  <div class="filters">
    <button
      v-for="status in statusChoices"
      :key="status"
      class="btn small"
      :class="{ outline: status !== statusFilter }"
      @click="changeFilter(status)"
    >{{ status }}</button>
  </div>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
  <div v-if="successMessage" class="message success">{{ successMessage }}</div>

  <div class="card table-card">
    <div class="label">Requests ({{ requests.length }})</div>
    <p v-if="requests.length === 0" class="hint">No {{ statusFilter }} requests.</p>
    <table v-else class="table">
      <thead>
        <tr>
          <th>Device</th>
          <th>Lab</th>
          <th>User id</th>
          <th>Reason</th>
          <th>Status</th>
          <th>Sent</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in requests" :key="item.id">
          <td>{{ item.device_name }}</td>
          <td>{{ item.lab_name }}</td>
          <td class="mono">{{ item.requested_by }}</td>
          <td class="muted">{{ item.reason }}</td>
          <td><span class="badge" :class="item.status">{{ item.status }}</span></td>
          <td class="muted">{{ formatDate(item.created_at) }}</td>
          <td>
            <div v-if="item.status === 'pending'" class="actions">
              <button class="btn small" @click="approve(item)">Approve</button>
              <input v-model="notes[item.id]" type="text" placeholder="Reason for rejecting" class="note-input">
              <button class="btn outline small" @click="reject(item)">Reject</button>
            </div>
            <span v-else class="muted">{{ item.admin_note }}</span>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
