<template>
  <div class="dashboard">
    <!-- Top bar -->
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark">◆</span>
        <span class="brand-name">Sigorta</span>
      </div>
      <button class="logout-btn" @click="handleLogout">Çıkış</button>
    </header>

    <div class="layout">
      <!-- Sidebar -->
      <aside class="sidebar">
        <div class="sidebar-top">
          <button
            class="upload-trigger"
            :class="{ active: showUploadForm }"
            @click="toggleUploadForm"
          >
            <span class="plus">+</span> Yeni Poliçe
          </button>
        </div>

        <!-- Inline upload form -->
        <div v-if="showUploadForm" class="upload-form">
          <label class="file-pick" :class="{ picked: !!uploadFile }">
            <input type="file" accept=".pdf" hidden @change="onFileChange" ref="fileInputEl" />
            <span v-if="!uploadFile">PDF dosyası seçin</span>
            <span v-else class="picked-name">{{ uploadFile.name }}</span>
          </label>
          <template v-if="uploadFile">
            <input
              v-model="uploadName"
              class="name-input"
              placeholder="Poliçe adı"
              @keydown.enter="doUpload"
            />
            <p v-if="uploadError" class="upload-error">{{ uploadError }}</p>
            <div class="upload-actions">
              <button class="btn-primary" :disabled="uploading || !uploadName.trim()" @click="doUpload">
                {{ uploading ? 'Yükleniyor…' : 'Yükle' }}
              </button>
              <button class="btn-ghost" @click="cancelUpload">İptal</button>
            </div>
          </template>
          <p v-if="uploadError && !uploadFile" class="upload-error">{{ uploadError }}</p>
        </div>

        <!-- Policy list -->
        <div class="policy-list">
          <p v-if="policies.length === 0" class="list-empty">Poliçe yüklenmedi</p>
          <div
            v-for="p in policies"
            :key="p.policyName"
            class="policy-item"
            :class="{ selected: selectedNames.has(p.policyName) }"
            @click="toggleSelect(p.policyName)"
          >
            <div class="pi-left">
              <span class="pi-check">{{ selectedNames.has(p.policyName) ? '■' : '□' }}</span>
              <div class="pi-info">
                <span class="pi-name">{{ p.policyName }}</span>
                <span class="pi-meta">{{ p.fieldCount }} alan</span>
              </div>
            </div>
            <button class="del-btn" title="Sil" @click.stop="deletePolicy(p.policyName)">×</button>
          </div>
        </div>

        <!-- Compare trigger -->
        <div v-if="selectedNames.size >= 2" class="compare-footer">
          <button class="btn-compare" :disabled="loadingContent" @click="doCompare">
            {{ loadingContent ? 'Karşılaştırılıyor…' : `Karşılaştır (${selectedNames.size})` }}
          </button>
        </div>
      </aside>

      <!-- Main content area -->
      <main class="content">
        <!-- Empty state -->
        <div v-if="viewState === 'empty'" class="state-empty">
          <p class="state-title">Poliçe seçin</p>
          <p class="state-sub">Sol taraftan bir veya birden fazla poliçe seçin</p>
        </div>

        <!-- Loading -->
        <div v-else-if="loadingContent" class="state-loading">Yükleniyor…</div>

        <!-- Error -->
        <div v-else-if="contentError" class="state-error">{{ contentError }}</div>

        <!-- Single policy detail -->
        <div v-else-if="viewState === 'single' && activePolicy" class="detail-view">
          <div class="content-header">
            <h2>{{ activePolicy.policyName }}</h2>
            <span class="header-meta">{{ activePolicy.fieldCount }} alan</span>
          </div>
          <table class="data-table">
            <thead>
              <tr>
                <th>Başlık</th>
                <th>Değer</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="[key, value] in sortedPolicyEntries"
                :key="key"
                :class="{ 'row-na': value === 'N/A' }"
              >
                <td class="col-title">{{ key }}</td>
                <td class="col-value">{{ value }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Comparison view -->
        <div v-else-if="viewState === 'compare-result' && compareResult" class="compare-view">
          <div class="content-header">
            <h2>Karşılaştırma</h2>
            <div class="compare-stats">
              <span class="pill pill-diff">{{ compareResult.comparison.differentTitles }} farklı</span>
              <span class="pill pill-same">{{ compareResult.comparison.sameTitles }} aynı</span>
            </div>
          </div>
          <div class="table-scroll">
            <table class="compare-table">
              <thead>
                <tr>
                  <th class="col-title-th">Başlık</th>
                  <th v-for="name in compareResult.comparison.policyNames" :key="name">
                    {{ name }}
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="row in sortedCompareRows"
                  :key="row.title"
                  :class="{ 'row-diff': row.isDifferent }"
                >
                  <td class="col-title">{{ row.title }}</td>
                  <td
                    v-for="name in compareResult.comparison.policyNames"
                    :key="name"
                    :class="{ 'val-na': (row.values[name] || 'N/A') === 'N/A' }"
                  >
                    {{ row.values[name] || 'N/A' }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="legend">
            <span class="legend-swatch diff-swatch"></span>
            <span>Farklı değer</span>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import { api } from '../api.js'

const router = useRouter()
const auth = useAuthStore()

// Data
const policies = ref([])
const titles = ref([])
const selectedNames = ref(new Set())
const viewState = ref('empty')
const activePolicy = ref(null)
const compareResult = ref(null)
const loadingContent = ref(false)
const contentError = ref('')

// Upload form
const showUploadForm = ref(false)
const uploadFile = ref(null)
const uploadName = ref('')
const uploading = ref(false)
const uploadError = ref('')
const fileInputEl = ref(null)

// Computed: single policy rows sorted with titles.txt first
const sortedPolicyEntries = computed(() => {
  if (!activePolicy.value?.data) return []
  const data = activePolicy.value.data
  const ordered = []
  for (const t of titles.value) {
    if (t in data) ordered.push([t, data[t]])
  }
  for (const [k, v] of Object.entries(data)) {
    if (!titles.value.includes(k)) ordered.push([k, v])
  }
  return ordered
})

// Computed: compare rows sorted with titles.txt first
// comparisonData comes back as { "Bina": { values, isDifferent }, ... }
const sortedCompareRows = computed(() => {
  if (!compareResult.value?.data) return []
  const dataObj = compareResult.value.data
  const rows = Object.entries(dataObj).map(([title, info]) => ({
    title,
    isDifferent: info.isDifferent,
    values: info.values
  }))
  const titlesSet = new Set(titles.value)
  const ordered = []
  for (const t of titles.value) {
    const row = rows.find(r => r.title === t)
    if (row) ordered.push(row)
  }
  for (const row of rows) {
    if (!titlesSet.has(row.title)) ordered.push(row)
  }
  return ordered
})

// Watch selection changes → auto-load single policy
watch(
  () => selectedNames.value.size,
  async (size) => {
    if (size === 0) {
      viewState.value = 'empty'
      activePolicy.value = null
      compareResult.value = null
    } else if (size === 1) {
      const [name] = selectedNames.value
      await loadPolicy(name)
    } else {
      viewState.value = 'comparing'
    }
  }
)

async function loadPolicy(name) {
  loadingContent.value = true
  contentError.value = ''
  viewState.value = 'single'
  try {
    const res = await api.policies.get(name)
    activePolicy.value = res.policy
  } catch (e) {
    contentError.value = e.message
    viewState.value = 'empty'
  } finally {
    loadingContent.value = false
  }
}

async function doCompare() {
  loadingContent.value = true
  contentError.value = ''
  try {
    const names = [...selectedNames.value]
    const res = await api.policies.compare(names)
    compareResult.value = res
    viewState.value = 'compare-result'
  } catch (e) {
    contentError.value = e.message
  } finally {
    loadingContent.value = false
  }
}

function toggleSelect(name) {
  const next = new Set(selectedNames.value)
  if (next.has(name)) {
    next.delete(name)
  } else {
    next.add(name)
  }
  selectedNames.value = next
}

async function deletePolicy(name) {
  try {
    await api.policies.delete(name)
    const next = new Set(selectedNames.value)
    next.delete(name)
    selectedNames.value = next
    await fetchPolicies()
  } catch (e) {
    alert(e.message)
  }
}

function toggleUploadForm() {
  showUploadForm.value = !showUploadForm.value
  if (!showUploadForm.value) {
    uploadFile.value = null
    uploadName.value = ''
    uploadError.value = ''
  }
}

function onFileChange(e) {
  const file = e.target.files[0]
  if (!file) return
  uploadFile.value = file
  uploadName.value = file.name.replace(/\.pdf$/i, '')
  uploadError.value = ''
}

async function doUpload() {
  if (!uploadFile.value || !uploadName.value.trim()) return
  uploading.value = true
  uploadError.value = ''
  try {
    await api.policies.upload(uploadName.value.trim(), uploadFile.value)
    await fetchPolicies()
    cancelUpload()
  } catch (e) {
    uploadError.value = e.message
  } finally {
    uploading.value = false
  }
}

function cancelUpload() {
  showUploadForm.value = false
  uploadFile.value = null
  uploadName.value = ''
  uploadError.value = ''
  if (fileInputEl.value) fileInputEl.value.value = ''
}

async function fetchPolicies() {
  try {
    const res = await api.policies.list()
    policies.value = res.policies
  } catch (e) {
    console.error('Failed to fetch policies', e)
  }
}

async function handleLogout() {
  await auth.logout()
  router.push('/login')
}

onMounted(async () => {
  const [titlesRes] = await Promise.allSettled([
    api.titles.list(),
    fetchPolicies()
  ])
  if (titlesRes.status === 'fulfilled') {
    titles.value = titlesRes.value.titles || []
  }
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}

/* ── Topbar ───────────────────────── */
.topbar {
  height: 48px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
  background: var(--bg);
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
}

.brand-mark {
  color: var(--accent);
  font-size: 18px;
  line-height: 1;
}

.brand-name {
  font-weight: 600;
  font-size: 15px;
  letter-spacing: -0.2px;
}

.logout-btn {
  padding: 5px 12px;
  background: none;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-muted);
  font-size: 12px;
  transition: border-color 0.15s, color 0.15s;
}

.logout-btn:hover {
  border-color: var(--text-muted);
  color: var(--text);
}

/* ── Layout ───────────────────────── */
.layout {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* ── Sidebar ──────────────────────── */
.sidebar {
  width: 260px;
  flex-shrink: 0;
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--bg);
}

.sidebar-top {
  padding: 14px 14px 0;
}

.upload-trigger {
  width: 100%;
  padding: 8px 12px;
  background: none;
  border: 1px dashed var(--border);
  border-radius: var(--radius);
  color: var(--text-muted);
  font-size: 13px;
  transition: border-color 0.15s, color 0.15s;
  text-align: left;
  display: flex;
  align-items: center;
  gap: 6px;
}

.upload-trigger:hover,
.upload-trigger.active {
  border-color: var(--accent);
  color: var(--accent);
}

.plus {
  font-size: 16px;
  line-height: 1;
}

/* Upload form */
.upload-form {
  padding: 10px 14px;
  border-bottom: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.file-pick {
  display: block;
  padding: 10px;
  border: 1px dashed var(--border);
  border-radius: var(--radius);
  text-align: center;
  color: var(--text-muted);
  font-size: 12px;
  cursor: pointer;
  transition: border-color 0.15s;
}

.file-pick:hover,
.file-pick.picked {
  border-color: var(--accent);
  color: var(--text);
}

.picked-name {
  font-size: 12px;
  word-break: break-all;
}

.name-input {
  padding: 7px 10px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text);
  outline: none;
  font-size: 13px;
  width: 100%;
  transition: border-color 0.15s;
}

.name-input:focus {
  border-color: var(--accent);
}

.upload-actions {
  display: flex;
  gap: 6px;
}

.btn-primary {
  flex: 1;
  padding: 7px 12px;
  background: var(--accent);
  color: #fff;
  border: none;
  border-radius: var(--radius);
  font-weight: 500;
  transition: background 0.15s;
}

.btn-primary:hover:not(:disabled) {
  background: var(--accent-hover);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-ghost {
  padding: 7px 12px;
  background: none;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text-muted);
  transition: border-color 0.15s;
}

.btn-ghost:hover {
  border-color: var(--text-muted);
}

.upload-error {
  font-size: 12px;
  color: var(--danger);
}

/* Policy list */
.policy-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.list-empty {
  font-size: 12px;
  color: var(--text-muted);
  text-align: center;
  padding: 20px 0;
}

.policy-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 10px;
  border-radius: var(--radius);
  border: 1px solid transparent;
  cursor: pointer;
  transition: background 0.1s, border-color 0.1s;
  user-select: none;
}

.policy-item:hover {
  background: var(--surface);
}

.policy-item.selected {
  background: #eff6ff;
  border-color: #bfdbfe;
}

.pi-left {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.pi-check {
  color: var(--accent);
  font-size: 11px;
  width: 12px;
  flex-shrink: 0;
}

.pi-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.pi-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pi-meta {
  font-size: 11px;
  color: var(--text-muted);
}

.del-btn {
  flex-shrink: 0;
  background: none;
  border: none;
  color: var(--text-muted);
  font-size: 16px;
  line-height: 1;
  padding: 2px 4px;
  border-radius: 4px;
  opacity: 0;
  transition: opacity 0.1s, color 0.1s;
}

.policy-item:hover .del-btn {
  opacity: 1;
}

.del-btn:hover {
  color: var(--danger);
}

/* Compare footer */
.compare-footer {
  padding: 10px 14px;
  border-top: 1px solid var(--border);
}

.btn-compare {
  width: 100%;
  padding: 8px 14px;
  background: var(--accent);
  color: #fff;
  border: none;
  border-radius: var(--radius);
  font-weight: 500;
  transition: background 0.15s;
}

.btn-compare:hover:not(:disabled) {
  background: var(--accent-hover);
}

.btn-compare:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ── Content ──────────────────────── */
.content {
  flex: 1;
  overflow-y: auto;
  padding: 28px 32px;
  background: var(--bg);
}

/* States */
.state-empty,
.state-loading,
.state-error {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.state-title {
  font-size: 16px;
  font-weight: 500;
  color: var(--text);
}

.state-sub {
  font-size: 13px;
  color: var(--text-muted);
}

.state-loading {
  color: var(--text-muted);
  font-size: 14px;
}

.state-error {
  color: var(--danger);
  font-size: 13px;
}

/* Content header */
.content-header {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 20px;
}

.content-header h2 {
  font-size: 18px;
  font-weight: 600;
  color: var(--text);
}

.header-meta {
  font-size: 12px;
  color: var(--text-muted);
}

/* Compare stats */
.compare-stats {
  display: flex;
  gap: 6px;
}

.pill {
  padding: 2px 10px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.pill-diff {
  background: #fef3c7;
  color: #92400e;
}

.pill-same {
  background: #dcfce7;
  color: #166534;
}

/* Data table (single view) */
.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.data-table thead th {
  text-align: left;
  padding: 8px 12px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border);
}

.data-table tbody tr {
  border-bottom: 1px solid var(--border);
  transition: background 0.1s;
}

.data-table tbody tr:last-child {
  border-bottom: none;
}

.data-table tbody tr:hover {
  background: var(--surface);
}

.data-table tbody tr.row-na {
  opacity: 0.5;
}

.col-title {
  padding: 10px 12px;
  font-weight: 500;
  color: var(--text);
  width: 220px;
}

.col-value {
  padding: 10px 12px;
  color: var(--text);
}

/* Compare table */
.table-scroll {
  overflow-x: auto;
}

.compare-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  min-width: 500px;
}

.compare-table thead th {
  text-align: left;
  padding: 8px 12px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border);
  background: var(--bg);
}

.col-title-th {
  width: 200px;
}

.compare-table tbody tr {
  border-bottom: 1px solid var(--border);
  transition: background 0.1s;
}

.compare-table tbody tr:last-child {
  border-bottom: none;
}

.compare-table tbody tr:hover {
  background: var(--surface);
}

.compare-table tbody tr.row-diff {
  background: var(--diff);
}

.compare-table tbody tr.row-diff:hover {
  background: #fde68a;
}

.compare-table td {
  padding: 10px 12px;
  color: var(--text);
}

.compare-table td.val-na {
  color: var(--text-muted);
  font-style: italic;
}

/* Legend */
.legend {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-muted);
}

.legend-swatch {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  flex-shrink: 0;
}

.diff-swatch {
  background: var(--diff);
  border: 1px solid #f59e0b;
}
</style>
