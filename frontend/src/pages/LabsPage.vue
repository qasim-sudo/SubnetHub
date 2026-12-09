<!-- Labs & subnets: everyone can see them; only an admin can create or delete.
     The backend does all subnet checks (overlap, gateway inside, /16 to /30). -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'
import { isAdmin } from '../auth.js'

const labs = ref([])
const subnets = ref([])
const labsWithoutSubnet = ref([])
const errorMessage = ref('')
const successMessage = ref('')

// admin form: new lab
const labName = ref('')
const labBuilding = ref('')

// admin form: give a lab a subnet
const subnetLabId = ref('')
const subnetCidr = ref('')
const subnetGateway = ref('')

async function loadPage() {
  const labResult = await api('GET', '/labs')
  const subnetResult = await api('GET', '/subnets')
  if (labResult.ok) {
    labs.value = labResult.data
    const list = []
    for (const lab of labResult.data) {
      if (!lab.subnet) {
        list.push(lab)
      }
    }
    labsWithoutSubnet.value = list
  }
  if (subnetResult.ok) {
    subnets.value = subnetResult.data
  }
}

function clearMessages() {
  errorMessage.value = ''
  successMessage.value = ''
}

function showResult(result, text) {
  clearMessages()
  if (result.ok) {
    successMessage.value = text
  } else {
    errorMessage.value = result.message
  }
}

async function createLab() {
  clearMessages()
  const result = await api('POST', '/labs', { name: labName.value, building: labBuilding.value })
  showResult(result, 'Lab created.')
  if (result.ok) {
    labName.value = ''
    labBuilding.value = ''
    await loadPage()
  }
}

async function createSubnet() {
  clearMessages()
  const body = { lab_id: Number(subnetLabId.value), cidr: subnetCidr.value, gateway: subnetGateway.value }
  const result = await api('POST', '/subnets', body)
  showResult(result, 'Subnet created.')
  if (result.ok) {
    subnetLabId.value = ''
    subnetCidr.value = ''
    subnetGateway.value = ''
    await loadPage()
  }
}

async function deleteSubnet(subnet) {
  clearMessages()
  const result = await api('DELETE', '/subnets/' + subnet.id)
  showResult(result, 'Subnet ' + subnet.cidr + ' deleted.')
  await loadPage()
}

async function deleteLab(lab) {
  clearMessages()
  const result = await api('DELETE', '/labs/' + lab.id)
  showResult(result, 'Lab "' + lab.name + '" deleted.')
  await loadPage()
}

// width of the usage bar, in percent
function usedPercent(subnet) {
  if (subnet.total_usable === 0) {
    return 0
  }
  // the gateway also takes one usable address
  return Math.round(((subnet.used + 1) * 100) / subnet.total_usable)
}

onMounted(loadPage)
</script>

<template>
  <h1 class="page-title">Labs &amp; subnets</h1>
  <p class="page-subtitle">Each lab has one IPv4 subnet. SubnetHub gives out the free addresses.</p>

  <div v-if="isAdmin()" class="cards">
    <form class="card form" @submit.prevent="createLab">
      <div class="label">New lab (admin)</div>
      <label class="field">
        <span class="label">Name</span>
        <input v-model="labName" type="text" required minlength="2" placeholder="Lab 1 Networks">
      </label>
      <label class="field">
        <span class="label">Building (optional)</span>
        <input v-model="labBuilding" type="text" placeholder="Block A">
      </label>
      <button class="btn" type="submit">Create lab</button>
    </form>

    <form class="card form" @submit.prevent="createSubnet">
      <div class="label">Give a lab a subnet (admin)</div>
      <label class="field">
        <span class="label">Lab</span>
        <select v-model="subnetLabId" required>
          <option value="" disabled>Choose a lab without a subnet</option>
          <option v-for="lab in labsWithoutSubnet" :key="lab.id" :value="lab.id">{{ lab.name }}</option>
        </select>
      </label>
      <label class="field">
        <span class="label">Subnet (CIDR)</span>
        <input v-model="subnetCidr" type="text" required placeholder="10.10.1.0/24" class="mono">
      </label>
      <label class="field">
        <span class="label">Gateway</span>
        <input v-model="subnetGateway" type="text" required placeholder="10.10.1.1" class="mono">
      </label>
      <button class="btn" type="submit">Create subnet</button>
    </form>
  </div>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
  <div v-if="successMessage" class="message success">{{ successMessage }}</div>

  <div class="section-label label">Subnets ({{ subnets.length }})</div>
  <p v-if="subnets.length === 0" class="card hint">No subnets yet.</p>
  <div v-else class="cards">
    <div class="card" v-for="subnet in subnets" :key="subnet.id">
      <div class="label">{{ subnet.lab_name }}</div>
      <div class="big-value">{{ subnet.cidr }}</div>
      <div class="usage"><div class="usage-fill" :style="{ width: usedPercent(subnet) + '%' }"></div></div>
      <div class="row"><span class="key">Used / free</span><span class="mono">{{ subnet.used }} / {{ subnet.free }}</span></div>
      <div class="row"><span class="key">Gateway</span><span class="mono">{{ subnet.gateway }}</span></div>
      <div class="row"><span class="key">Netmask</span><span class="mono">{{ subnet.netmask }}</span></div>
      <div class="row"><span class="key">Usable range</span><span class="mono">{{ subnet.first_usable }} &ndash; {{ subnet.last_usable }}</span></div>
      <div class="row"><span class="key">Broadcast</span><span class="mono">{{ subnet.broadcast_address }}</span></div>
      <p v-if="isAdmin()"><button class="btn outline small" @click="deleteSubnet(subnet)">Delete subnet</button></p>
    </div>
  </div>

  <div class="card table-card">
    <div class="label">All labs ({{ labs.length }})</div>
    <table class="table">
      <thead>
        <tr>
          <th>Lab</th>
          <th>Building</th>
          <th>Subnet</th>
          <th v-if="isAdmin()"></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="lab in labs" :key="lab.id">
          <td>{{ lab.name }}</td>
          <td class="muted">{{ lab.building }}</td>
          <td class="mono">
            <span v-if="lab.subnet">{{ lab.subnet }}</span>
            <span v-else class="muted">none</span>
          </td>
          <td v-if="isAdmin()"><button class="btn outline small" @click="deleteLab(lab)">Delete</button></td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
