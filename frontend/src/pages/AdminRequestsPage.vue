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

  <h2 class="section-title">Requests <span class="count">{{ requests.length }}</span></h2>
  <p v-if="requests.length === 0" class="card hint">No {{ statusFilter }} requests.</p>

  <!-- one card per request: details on the left, the decision on the right -->
  <article class="card request" v-for="item in requests" :key="item.id">
    <div class="request-info">
      <div class="request-top">
        <span class="device-name">{{ item.device_name }}</span>
        <span class="badge" :class="item.status">{{ item.status }}</span>
      </div>
      <div class="request-meta">
        <span>{{ item.lab_name }}</span>
        <span class="mono">user #{{ item.requested_by }}</span>
        <span>{{ formatDate(item.created_at) }}</span>
      </div>
      <p v-if="item.reason" class="request-reason">"{{ item.reason }}"</p>
      <p v-else class="request-reason muted">No reason given.</p>
    </div>

    <div v-if="item.status === 'pending'" class="request-actions">
      <input v-model="notes[item.id]" type="text" placeholder="Reason for rejecting">
      <div class="action-buttons">
        <button class="btn outline small" @click="reject(item)">Reject</button>
        <button class="btn small" @click="approve(item)">Approve</button>
      </div>
    </div>
    <div v-else class="request-actions">
      <div class="label">Admin note</div>
      <div v-if="item.admin_note">{{ item.admin_note }}</div>
      <div v-else class="muted">none</div>
    </div>
  </article>
</template>

<style scoped>
.section-title {
  font-size: 12px;
  font-weight: normal;
  text-transform: uppercase;
  letter-spacing: 2px;
  color: var(--muted);
  margin: 24px 0 12px 0;
}

.count {
  display: inline-block;
  margin-left: 6px;
  color: var(--text);
}

/* details take the free space, the decision column has a fixed width */
.request {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 24px;
  align-items: center;
  margin-bottom: 12px;
}

.request-top {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.device-name {
  font-size: 18px;
  font-weight: 600;
}

/* lab, user and date on one line, separated by a dot */
.request-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  margin-top: 6px;
  color: var(--muted);
  font-size: 13px;
}

.request-meta span + span::before {
  content: "\00B7";
  margin-right: 16px;
}

.request-reason {
  margin: 10px 0 0 0;
  font-size: 14px;
}

.request-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  border-left: 1px solid var(--line);
  padding-left: 24px;
}

.request-actions input {
  width: 100%;
}

.action-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

/* phones: the decision goes under the details */
@media (max-width: 760px) {
  .request {
    grid-template-columns: minmax(0, 1fr);
    gap: 16px;
  }

  /* lab, user and date each on their own line, without the dots */
  .request-meta {
    flex-direction: column;
  }

  .request-meta span + span::before {
    content: none;
  }

  .request-actions {
    border-left: none;
    padding-left: 0;
    border-top: 1px solid var(--line);
    padding-top: 16px;
  }
}
</style>
