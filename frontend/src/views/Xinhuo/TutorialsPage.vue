<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElButton, ElEmpty, ElInput, ElMessage, ElSkeleton } from 'element-plus'
import { listPaymentTutorials, reorderPaymentTutorials } from '@/api/xinhuo/tutorials'
import { useXinhuoAuthStore } from '@/store/modules/xinhuoAuth'

defineOptions({ name: 'PaymentTutorials' })

interface TutorialItem {
  id: number
  name: string
  detail_url: string
  sort_order?: number
}

const auth = useXinhuoAuthStore()
const loading = ref(true)
const savingOrder = ref(false)
const rows = ref<TutorialItem[]>([])
const q = ref('')

const dragId = ref<number | null>(null)
const dragOverId = ref<number | null>(null)

const canReorder = computed(() => !auth.isGuest)
const canDrag = computed(() => canReorder.value && !q.value.trim() && !savingOrder.value)

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase()
  if (!s) return rows.value
  return rows.value.filter(
    (r) =>
      String(r.name || '').toLowerCase().includes(s) ||
      String(r.detail_url || '').toLowerCase().includes(s)
  )
})

function shortUrl(url: string) {
  const clean = String(url || '').trim().replace(/^https?:\/\//i, '').split('?')[0]
  if (!clean) return '暂无链接'
  return clean.length > 38 ? clean.slice(0, 38) + '…' : clean
}

function openUrl(url: string) {
  const v = String(url || '').trim()
  if (v) window.open(v, '_blank', 'noopener')
}

async function copyText(text: string) {
  const val = String(text || '').trim()
  if (!val) return
  try {
    await navigator.clipboard.writeText(val)
  } catch {
    const ta = document.createElement('textarea')
    ta.value = val
    ta.setAttribute('readonly', '')
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
  ElMessage.success('已复制链接')
}

async function load() {
  loading.value = true
  try {
    const { data } = await listPaymentTutorials()
    const raw = data?.results || data
    const list: TutorialItem[] = (Array.isArray(raw) ? raw : []).slice()
    list.sort((a, b) => {
      const ao = Number(a?.sort_order ?? 0)
      const bo = Number(b?.sort_order ?? 0)
      if (ao !== bo) return ao - bo
      return (Number(a?.id) || 0) - (Number(b?.id) || 0)
    })
    rows.value = list
  } catch (e: any) {
    rows.value = []
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

function onDragStart(id: number, e: DragEvent) {
  if (!canDrag.value) return
  dragId.value = id
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', String(id))
  }
}

function onDragOver(id: number, e: DragEvent) {
  if (!canDrag.value || dragId.value === null) return
  e.preventDefault()
  if (id !== dragId.value) dragOverId.value = id
}

function onDragLeave(id: number) {
  if (dragOverId.value === id) dragOverId.value = null
}

function onDragEnd() {
  dragId.value = null
  dragOverId.value = null
}

async function onDrop(targetId: number, e: DragEvent) {
  e.preventDefault()
  dragOverId.value = null
  const fromId = dragId.value
  dragId.value = null
  if (!canDrag.value || fromId === null || fromId === targetId) return

  const prev = rows.value.slice()
  const fromIdx = rows.value.findIndex((r) => r.id === fromId)
  const toIdx = rows.value.findIndex((r) => r.id === targetId)
  if (fromIdx < 0 || toIdx < 0) return

  const next = rows.value.slice()
  const [moved] = next.splice(fromIdx, 1)
  next.splice(toIdx, 0, moved)
  rows.value = next

  savingOrder.value = true
  try {
    await reorderPaymentTutorials(next.map((r) => r.id))
    ElMessage.success('排序已保存')
  } catch (err: any) {
    rows.value = prev
    ElMessage.error(err?.response?.data?.error || err?.response?.data?.detail || '保存排序失败')
  } finally {
    savingOrder.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="tut-page">
    <div class="tut-head">
      <div class="tut-left">
        <h2 class="tut-title">远程电脑图文</h2>
        <span class="tut-count">{{ filtered.length }} 篇</span>
        <span v-if="canReorder" class="tut-hint">
          {{ q.trim() ? '清空搜索后可拖动卡片排序' : '拖动卡片可调整顺序，自动保存' }}
        </span>
      </div>
      <ElInput v-model="q" clearable placeholder="搜索教程名字或链接…" class="tut-search" />
    </div>

    <ElSkeleton v-if="loading" :rows="6" animated />

    <ElEmpty v-else-if="!filtered.length" description="暂无匹配的图文教程" />

    <div v-else class="tut-grid">
      <div
        v-for="item in filtered"
        :key="item.id"
        class="tut-card"
        :class="{
          'is-draggable': canDrag,
          'is-dragging': dragId === item.id,
          'is-over': dragOverId === item.id
        }"
        :draggable="canDrag"
        @dragstart="onDragStart(item.id, $event)"
        @dragover="onDragOver(item.id, $event)"
        @dragleave="onDragLeave(item.id)"
        @dragend="onDragEnd"
        @drop="onDrop(item.id, $event)"
      >
        <div class="tut-card-top">
          <span v-if="canDrag" class="tut-handle" title="拖动排序">⋮⋮</span>
          <div class="tut-name" :title="item.name">{{ item.name }}</div>
        </div>

        <div class="tut-card-body">
          <div class="tut-url" :title="item.detail_url" @click="openUrl(item.detail_url)">
            {{ shortUrl(item.detail_url) }}
          </div>

          <div class="tut-ops">
            <ElButton v-if="item.detail_url" size="small" @click="openUrl(item.detail_url)">打开</ElButton>
            <ElButton v-if="item.detail_url" size="small" @click="copyText(item.detail_url)">复制链接</ElButton>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tut-page {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  padding: 16px 20px 20px;
}
.tut-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.tut-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}
.tut-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.tut-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.tut-hint {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}
.tut-search {
  width: 240px;
}
.tut-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
  margin-top: 14px;
}
.tut-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  overflow: hidden;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  transition: border-color 0.14s ease, box-shadow 0.14s ease, opacity 0.14s ease;
}
.tut-card:hover {
  border-color: var(--el-text-color-secondary);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
.tut-card.is-draggable {
  cursor: grab;
}
.tut-card.is-dragging {
  opacity: 0.45;
  border-style: dashed;
}
.tut-card.is-over {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 2px var(--el-color-primary-light-8);
}
.tut-card-top {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 9px 12px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.tut-card-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 12px;
}
.tut-handle {
  color: var(--el-text-color-placeholder);
  font-size: 13px;
  line-height: 20px;
  user-select: none;
  flex-shrink: 0;
}
.tut-name {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.45;
  color: var(--el-text-color-primary);
  word-break: break-word;
}
.tut-url {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: pointer;
}
.tut-url:hover {
  color: var(--el-color-primary);
}
.tut-ops {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
  margin-top: 2px;
}
</style>
