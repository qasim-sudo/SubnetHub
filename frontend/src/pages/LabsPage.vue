<!-- Labs & subnets: everyone can see them; only an admin can create or delete.
     The backend does all subnet checks (overlap, gateway inside, /16 to /30). -->
<script setup>
import { ref, onMounted } from 'vue'
import { api } from '../api.js'
import { isAdmin } from '../auth.js'

const labs = ref([])
const subnets = ref([])
const labsWithoutSubnet = ref([])
const totalUsed = ref(0)
const totalFree = ref(0)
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
    // totals for the overview tiles
    let used = 0
    let free = 0
    for (const subnet of subnetResult.data) {
      used = used + subnet.used
      free = free + subnet.free
    }
    totalUsed.value = used
    totalFree.value = free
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

  <!-- overview tiles -->
  <div class="stats">
    <div class="card stat">
      <div class="label">Labs</div>
      <div class="stat-number">{{ labs.length }}</div>
    </div>
    <div class="card stat">
      <div class="label">Subnets</div>
      <div class="stat-number">{{ subnets.length }}</div>
    </div>
    <div class="card stat">
      <div class="label">IPs in use</div>
      <div class="stat-number">{{ totalUsed }}</div>
    </div>
    <div class="card stat">
      <div class="label">Free IPs</div>
      <div class="stat-number">{{ totalFree }}</div>
    </div>
  </div>

  <div v-if="errorMessage" class="message error">{{ errorMessage }}</div>
  <div v-if="successMessage" class="message success">{{ successMessage }}</div>

  <!-- admin tools: both forms in one card, side by side -->
  <section v-if="isAdmin()" class="card admin-tools">
    <form class="tool" @submit.prevent="createLab">
      <div class="label">New lab</div>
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

    <form class="tool" @submit.prevent="createSubnet">
      <div class="label">Give a lab a subnet</div>
      <label class="field">
        <span class="label">Lab</span>
        <select v-model="subnetLabId" required>
          <option value="" disabled>Choose a lab without a subnet</option>
          <option v-for="lab in labsWithoutSubnet" :key="lab.id" :value="lab.id">{{ lab.name }}</option>
        </select>
      </label>
      <div class="pair">
        <label class="field">
          <span class="label">Subnet (CIDR)</span>
          <input v-model="subnetCidr" type="text" required placeholder="10.10.1.0/24" class="mono">
        </label>
        <label class="field">
          <span class="label">Gateway</span>
          <input v-model="subnetGateway" type="text" required placeholder="10.10.1.1" class="mono">
        </label>
      </div>
      <button class="btn" type="submit">Create subnet</button>
    </form>
  </section>

  <!-- subnets -->
  <h2 class="section-title">Subnets <span class="count">{{ subnets.length }}</span></h2>
  <p v-if="subnets.length === 0" class="card hint">No subnets yet.</p>
  <div v-else class="subnet-grid">
    <article class="card subnet-card" v-for="subnet in subnets" :key="subnet.id">
      <div class="label subnet-lab">{{ subnet.lab_name }}</div>
      <div class="subnet-cidr mono">{{ subnet.cidr }}</div>

      <div class="usage"><div class="usage-fill" :style="{ width: usedPercent(subnet) + '%' }"></div></div>
      <div class="usage-text">
        <span>{{ subnet.used }} used</span>
        <span>{{ subnet.free }} free</span>
      </div>

      <dl class="details">
        <dt>Gateway</dt><dd>{{ subnet.gateway }}</dd>
        <dt>Netmask</dt><dd>{{ subnet.netmask }}</dd>
        <dt>First usable</dt><dd>{{ subnet.first_usable }}</dd>
        <dt>Last usable</dt><dd>{{ subnet.last_usable }}</dd>
        <dt>Broadcast</dt><dd>{{ subnet.broadcast_address }}</dd>
      </dl>

      <div v-if="isAdmin()" class="card-actions">
        <button class="btn outline small" @click="deleteSubnet(subnet)">Delete subnet</button>
      </div>
    </article>
  </div>

  <!-- labs -->
  <h2 class="section-title">All labs <span class="count">{{ labs.length }}</span></h2>
  <div class="card lab-list">
    <p v-if="labs.length === 0" class="hint">No labs yet.</p>
    <div class="lab-row" v-for="lab in labs" :key="lab.id">
      <div class="lab-name">
        <div>{{ lab.name }}</div>
        <div class="muted lab-building" v-if="lab.building">{{ lab.building }}</div>
      </div>
      <div class="lab-subnet mono">
        <span v-if="lab.subnet" class="badge">{{ lab.subnet }}</span>
        <span v-else class="muted">no subnet</span>
      </div>
      <div v-if="isAdmin()" class="lab-actions">
        <button class="btn outline small" @click="deleteLab(lab)">Delete</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ---------- overview tiles ---------- */
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.stat {
  padding: 16px 18px;
}

.stat-number {
  font-family: "Doto", monospace;
  font-weight: 800;
  font-size: 34px;
  line-height: 1;
}

/* ---------- admin tools ---------- */
/* minmax(0, 1fr): columns may shrink below an input's default width (no overflow on phones) */
.admin-tools {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 28px;
  margin-bottom: 8px;
}

/* each form is a column; the button is pushed to the bottom so both line up */
.tool {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.tool .btn {
  margin-top: auto;
  align-self: flex-start;
}

.tool + .tool {
  border-left: 1px solid var(--line);
  padding-left: 28px;
}

.pair {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 12px;
}

.tool input,
.tool select {
  width: 100%;
}

/* ---------- section headings ---------- */
.section-title {
  font-size: 12px;
  font-weight: normal;
  text-transform: uppercase;
  letter-spacing: 2px;
  color: var(--muted);
  margin: 28px 0 12px 0;
}

.count {
  display: inline-block;
  margin-left: 6px;
  color: var(--text);
}

/* ---------- subnet cards ---------- */
.subnet-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.subnet-card {
  display: flex;
  flex-direction: column;
}

.subnet-lab {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.subnet-cidr {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: 14px;
}

.usage-text {
  display: flex;
  justify-content: space-between;
  color: var(--muted);
  font-size: 12px;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin: -6px 0 14px 0;
}

/* label on the left, value on the right, every row lined up */
.details {
  display: grid;
  grid-template-columns: auto 1fr;
  margin: 0;
  font-size: 14px;
}

.details dt,
.details dd {
  margin: 0;
  padding: 7px 0;
  border-top: 1px solid var(--line);
}

.details dt {
  color: var(--muted);
  padding-right: 16px;
}

.details dd {
  text-align: right;
  font-family: ui-monospace, "JetBrains Mono", "DejaVu Sans Mono", monospace;
}

.card-actions {
  margin-top: auto;
  padding-top: 14px;
  display: flex;
  justify-content: flex-end;
}

/* ---------- lab list ---------- */
.lab-list {
  padding: 6px 22px;
}

.lab-row {
  display: grid;
  grid-template-columns: 1fr auto auto;
  align-items: center;
  gap: 16px;
  padding: 12px 0;
  border-top: 1px solid var(--line);
}

.lab-row:first-of-type {
  border-top: none;
}

.lab-building {
  font-size: 12px;
}

.lab-subnet {
  text-align: right;
  font-size: 13px;
}

/* ---------- phones ---------- */
@media (max-width: 760px) {
  .stats {
    grid-template-columns: 1fr 1fr;
  }

  .admin-tools {
    grid-template-columns: minmax(0, 1fr);
  }

  .tool + .tool {
    border-left: none;
    padding-left: 0;
    border-top: 1px solid var(--line);
    padding-top: 22px;
  }

  .lab-row {
    grid-template-columns: 1fr auto;
  }

  /* the subnet moves under the name; Delete stays on the right */
  .lab-subnet {
    grid-column: 1;
    grid-row: 2;
    text-align: left;
  }

  .lab-actions {
    grid-column: 2;
    grid-row: 1 / span 2;
  }
}
</style>
