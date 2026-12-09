<!-- My IPs: the IP addresses given to your devices. Releasing one frees it for other devices. -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'
import { isAdmin } from '../auth.js'
import { formatDate } from '../format.js'

const allocations = ref([])
const errorMessage = ref('')
const successMessage = ref('')

async function loadAllocations() {
  const result = await api('GET', '/allocations')
  if (result.ok) {
    allocations.value = result.data
  } else {
    errorMessage.value = result.message
  }
}

async function release(allocation) {
  errorMessage.value = ''
  successMessage.value = ''
  const result = await api('POST', '/allocations/' + allocation.id + '/release')
  if (!result.ok) {
    errorMessage.value = result.message
    return
  }
  successMessage.value = 'IP ' + allocation.ip_address + ' released. It can be given to another device now.'
  await loadAllocations()
}

onMounted(loadAllocations)
</script>

<template>
  <h1 class="page-title">My IPs</h1>
  <p class="page-subtitle" v-if="isAdmin()">As an admin you see every IP that is in use.</p>
  <p class="page-subtitle" v-else>The IP addresses given to your devices.</p>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
  <div v-if="successMessage" class="message success">{{ successMessage }}</div>

  <p v-if="allocations.length === 0" class="card hint">
    No IPs yet. <RouterLink to="/requests">Request one</RouterLink> and wait for an admin to approve it.
  </p>

  <div v-else class="cards">
    <div class="card" v-for="allocation in allocations" :key="allocation.id">
      <div class="label">{{ allocation.device_name }}</div>
      <div class="big-value">{{ allocation.ip_address }}</div>
      <div class="row"><span class="key">Subnet</span><span class="mono">{{ allocation.cidr }}</span></div>
      <div class="row" v-if="isAdmin()"><span class="key">Owner id</span><span class="mono">{{ allocation.owner_id }}</span></div>
      <div class="row"><span class="key">Since</span><span>{{ formatDate(allocation.allocated_at) }}</span></div>
      <p><button class="btn outline small" @click="release(allocation)">Release</button></p>
    </div>
  </div>
</template>
