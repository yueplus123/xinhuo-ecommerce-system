<script setup lang="ts">
// CEO 专属「采购渠道」：
// 支持前端直接新增/编辑/删除、行内增删买过的商品、账号密码明文展示与一键复制、
// 分类自动汇总筛选与联想输入、⭐ 优先 / 拉黑标记、整行拖拽排序、一键导出 CSV 备份。
import { computed, onMounted, reactive, ref } from 'vue'
import {
  ElButton,
  ElDialog,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElRadioButton,
  ElRadioGroup,
  ElSelect,
  ElSkeleton,
  ElSwitch
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import api from '@/api/xinhuo/client'

defineOptions({ name: 'ProcurementChannels' })

type ChannelItem = {
  id: number
  name: string
  url: string
  category: string
  account: string
  password: string
  purchased_items: string[]
  note: string
  is_preferred: boolean
  is_blacklisted: boolean
  sort_order: number
}

const loading = ref(true)
const rows = ref<ChannelItem[]>([])
const q = ref('')
const statusFilter = ref<'all' | 'preferred' | 'normal' | 'blacklisted'>('all')
const categoryFilter = ref<string>('')
const itemFilter = ref<string>('')

// 拖拽排序状态
const dragId = ref<number | null>(null)
const dragOverId = ref<number | null>(null)

// 买过的商品展开态（默认每行展示前 5 个彩色标签，超出 5 个才折叠）
const expandedItemRows = ref<Record<number, boolean>>({})

function toggleExpandItems(id: number) {
  expandedItemRows.value[id] = !expandedItemRows.value[id]
}

function visibleItemsOf(r: ChannelItem): string[] {
  const list = r.purchased_items || []
  return expandedItemRows.value[r.id] ? list : list.slice(0, 5)
}

// 8 套 Notion 风格柔和彩色标签：同一种商品在全表固定同一颜色
const TAG_PALETTE = ['tc-green', 'tc-cyan', 'tc-purple', 'tc-orange', 'tc-rose', 'tc-blue', 'tc-indigo', 'tc-teal']
const TAG_KEYWORD_RULES: Array<[RegExp, string]> = [
  [/谷歌|gmail|邮箱/i, 'tc-green'],
  [/飞机|tg|telegram/i, 'tc-cyan'],
  [/推特|twitter|x号/i, 'tc-purple'],
  [/gpt|openai|codex/i, 'tc-orange'],
  [/苹果|apple|icloud|id/i, 'tc-rose'],
  [/gemini|claude|ai/i, 'tc-blue'],
  [/卡|visa|代充/i, 'tc-teal']
]

function tagColorClass(name: string): string {
  const s = String(name || '').trim()
  for (const [re, cls] of TAG_KEYWORD_RULES) {
    if (re.test(s)) return cls
  }
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0
  return TAG_PALETTE[h % TAG_PALETTE.length]
}

// Notion 风格行内商品标签选择器弹窗
const pickerOpen = ref(false)
const pickerRowId = ref<number | null>(null)
const pickerInput = ref('')
const pickerSaving = ref(false)

const pickerRow = computed(() => rows.value.find((r) => r.id === pickerRowId.value) || null)

// 弹窗状态
const dialogOpen = ref(false)
const saving = ref(false)
const editingId = ref<number | null>(null)
const newItemInput = ref('')
const form = reactive<{
  name: string
  url: string
  category: string
  account: string
  password: string
  purchased_items: string[]
  note: string
  is_preferred: boolean
  is_blacklisted: boolean
}>({
  name: '',
  url: '',
  category: '',
  account: '',
  password: '',
  purchased_items: [],
  note: '',
  is_preferred: false,
  is_blacklisted: false
})

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/procurement-channels/')
    rows.value = Array.isArray(data) ? data : []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)

// 自动汇总全部已有分类（带条数）
const categoryOptions = computed(() => {
  const counts = new Map<string, number>()
  for (const r of rows.value) {
    const c = (r.category || '').trim()
    if (c) counts.set(c, (counts.get(c) || 0) + 1)
  }
  return Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'zh-CN'))
    .map(([name, count]) => ({ name, count }))
})

// 自动汇总全部已有买过的商品标签（带店铺数）
const itemOptions = computed(() => {
  const counts = new Map<string, number>()
  for (const r of rows.value) {
    for (const it of r.purchased_items || []) {
      const s = String(it || '').trim()
      if (s) counts.set(s, (counts.get(s) || 0) + 1)
    }
  }
  return Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'zh-CN'))
    .map(([name, count]) => ({ name, count }))
})

const pickerFilteredTags = computed(() => {
  const kw = pickerInput.value.trim().toLowerCase()
  return itemOptions.value.filter((t) => !kw || t.name.toLowerCase().includes(kw))
})

const isFiltered = computed(
  () => !!q.value.trim() || statusFilter.value !== 'all' || !!categoryFilter.value || !!itemFilter.value
)

const filteredRows = computed(() => {
  const kw = q.value.trim().toLowerCase()
  return rows.value.filter((r) => {
    if (statusFilter.value === 'preferred' && !r.is_preferred) return false
    if (statusFilter.value === 'normal' && r.is_blacklisted) return false
    if (statusFilter.value === 'blacklisted' && !r.is_blacklisted) return false
    if (categoryFilter.value && (r.category || '').trim() !== categoryFilter.value) return false
    if (itemFilter.value && !(r.purchased_items || []).includes(itemFilter.value)) return false
    if (!kw) return true
    const hay = [
      r.name,
      r.url,
      r.category,
      r.account,
      r.password,
      (r.purchased_items || []).join(' '),
      r.note
    ]
      .join(' ')
      .toLowerCase()
    return hay.includes(kw)
  })
})

function safeHref(raw: string): string {
  const u = String(raw || '').trim()
  if (!u) return ''
  return /^https?:\/\//i.test(u) ? u : `https://${u}`
}

function displayUrl(raw: string): string {
  return String(raw || '')
    .trim()
    .replace(/^https?:\/\//i, '')
    .replace(/\/+$/, '')
}

async function copyText(text: string, label: string) {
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
  ElMessage.success(`已复制${label}`)
}

// ===== 新增 / 编辑弹窗 =====
function openCreate() {
  editingId.value = null
  form.name = ''
  form.url = ''
  form.category = categoryFilter.value || ''
  form.account = ''
  form.password = ''
  form.purchased_items = []
  form.note = ''
  form.is_preferred = false
  form.is_blacklisted = false
  newItemInput.value = ''
  dialogOpen.value = true
}

function openEdit(r: ChannelItem) {
  editingId.value = r.id
  form.name = r.name || ''
  form.url = r.url || ''
  form.category = r.category || ''
  form.account = r.account || ''
  form.password = r.password || ''
  form.purchased_items = [...(r.purchased_items || [])]
  form.note = r.note || ''
  form.is_preferred = !!r.is_preferred
  form.is_blacklisted = !!r.is_blacklisted
  newItemInput.value = ''
  dialogOpen.value = true
}

function addModalItem() {
  const v = newItemInput.value.trim()
  if (!v) return
  if (!form.purchased_items.includes(v)) {
    form.purchased_items.push(v)
  }
  newItemInput.value = ''
}

function removeModalItem(idx: number) {
  form.purchased_items.splice(idx, 1)
}

async function saveForm() {
  const name = form.name.trim()
  const url = form.url.trim()
  if (!name && !url) {
    ElMessage.warning('店铺名和网址至少填写一项')
    return
  }
  // 如果输入框里还有未按回车的商品名，顺手一起加上
  addModalItem()

  saving.value = true
  try {
    const payload = {
      name,
      url,
      category: form.category.trim(),
      account: form.account.trim(),
      password: form.password.trim(),
      purchased_items: [...form.purchased_items],
      note: form.note.trim(),
      is_preferred: form.is_preferred,
      is_blacklisted: form.is_blacklisted
    }
    if (editingId.value) {
      const { data } = await api.patch(`/procurement-channels/${editingId.value}/`, payload)
      rows.value = rows.value.map((x) => (x.id === editingId.value ? data : x))
      ElMessage.success('已保存修改')
    } else {
      const { data } = await api.post('/procurement-channels/', payload)
      rows.value.push(data)
      ElMessage.success('已新增采购渠道')
    }
    dialogOpen.value = false
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function removeRow(r: ChannelItem) {
  try {
    await ElMessageBox.confirm(`确定删除「${r.name || r.url}」吗？`, '确认删除', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }
  try {
    await api.delete(`/procurement-channels/${r.id}/`)
    rows.value = rows.value.filter((x) => x.id !== r.id)
    ElMessage.success('已删除')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '删除失败')
  }
}

// ===== 行内快捷操作 =====
async function togglePreferred(r: ChannelItem) {
  const next = !r.is_preferred
  try {
    const { data } = await api.patch(`/procurement-channels/${r.id}/`, { is_preferred: next })
    rows.value = rows.value.map((x) => (x.id === r.id ? data : x))
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '操作失败')
  }
}

function openTagPicker(r: ChannelItem) {
  pickerRowId.value = r.id
  pickerInput.value = ''
  pickerOpen.value = true
}

async function togglePickerTag(tagName: string) {
  const r = pickerRow.value
  if (!r || pickerSaving.value) return
  const cur = [...(r.purchased_items || [])]
  const idx = cur.indexOf(tagName)
  if (idx >= 0) cur.splice(idx, 1)
  else cur.push(tagName)
  pickerSaving.value = true
  try {
    const { data } = await api.patch(`/procurement-channels/${r.id}/`, { purchased_items: cur })
    rows.value = rows.value.map((x) => (x.id === r.id ? data : x))
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '保存失败')
  } finally {
    pickerSaving.value = false
  }
}

async function createPickerTag() {
  const r = pickerRow.value
  const parts = pickerInput.value
    .split(/[,，、\n]+/)
    .map((s) => s.trim())
    .filter(Boolean)
  if (!r || !parts.length || pickerSaving.value) return
  const next = Array.from(new Set([...(r.purchased_items || []), ...parts]))
  pickerSaving.value = true
  try {
    const { data } = await api.patch(`/procurement-channels/${r.id}/`, { purchased_items: next })
    rows.value = rows.value.map((x) => (x.id === r.id ? data : x))
    pickerInput.value = ''
    ElMessage.success('已添加商品标签')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '添加失败')
  } finally {
    pickerSaving.value = false
  }
}

async function quickRemoveItem(r: ChannelItem, idx: number) {
  const next = [...(r.purchased_items || [])]
  next.splice(idx, 1)
  try {
    const { data } = await api.patch(`/procurement-channels/${r.id}/`, { purchased_items: next })
    rows.value = rows.value.map((x) => (x.id === r.id ? data : x))
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '删除失败')
  }
}

// ===== 整行拖拽排序 =====
function onDragStart(e: DragEvent, id: number) {
  if (isFiltered.value) {
    e.preventDefault()
    ElMessage.info('请先清空筛选条件后再拖动排序')
    return
  }
  dragId.value = id
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', String(id))
  }
}

function onDragOver(e: DragEvent, id: number) {
  if (dragId.value === null || dragId.value === id) return
  e.preventDefault()
  dragOverId.value = id
}

function onDragEnd() {
  dragId.value = null
  dragOverId.value = null
}

async function onDrop(e: DragEvent, targetId: number) {
  e.preventDefault()
  const fromId = dragId.value
  dragId.value = null
  dragOverId.value = null
  if (!fromId || fromId === targetId) return

  const fromIdx = rows.value.findIndex((x) => x.id === fromId)
  const toIdx = rows.value.findIndex((x) => x.id === targetId)
  if (fromIdx < 0 || toIdx < 0) return

  const next = [...rows.value]
  const [moved] = next.splice(fromIdx, 1)
  next.splice(toIdx, 0, moved)
  rows.value = next

  try {
    await api.post('/procurement-channels/reorder/', { ids: next.map((x) => x.id) })
    ElMessage.success('排序已保存')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '排序保存失败')
    await load()
  }
}

// ===== 一键导出 CSV 备份 =====
function csvCell(v: string): string {
  const s = String(v ?? '')
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

function exportCsv() {
  const headers = ['序号', '优先', '店铺名', '网址', '分类', '账号', '密码', '在本店买过的商品', '备注', '拉黑']
  const lines = [headers.join(',')]
  rows.value.forEach((r, idx) => {
    lines.push(
      [
        String(idx + 1),
        r.is_preferred ? '优先' : '',
        r.name,
        r.url,
        r.category,
        r.account,
        r.password,
        (r.purchased_items || []).join(' / '),
        r.note,
        r.is_blacklisted ? '已拉黑' : ''
      ]
        .map(csvCell)
        .join(',')
    )
  })
  const now = new Date()
  const ds = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}`
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `采购渠道备份-${ds}.csv`
  document.body.appendChild(a)
  a.click()
  a.remove()
  ElMessage.success(`已导出 ${rows.value.length} 条采购渠道备份`)
}
</script>

<template>
  <ContentWrap title="采购渠道">
    <div class="pc-bar">
      <div class="pc-left">
        <ElRadioGroup v-model="statusFilter" size="small">
          <ElRadioButton value="all">全部 ({{ rows.length }})</ElRadioButton>
          <ElRadioButton value="preferred">⭐ 优先</ElRadioButton>
          <ElRadioButton value="normal">正常</ElRadioButton>
          <ElRadioButton value="blacklisted">已拉黑</ElRadioButton>
        </ElRadioGroup>

        <ElSelect
          v-model="categoryFilter"
          clearable
          filterable
          size="small"
          placeholder="按分类筛选"
          class="pc-cat-sel"
        >
          <ElOption
            v-for="c in categoryOptions"
            :key="c.name"
            :value="c.name"
            :label="`${c.name} (${c.count})`"
          />
        </ElSelect>

        <ElSelect
          v-model="itemFilter"
          clearable
          filterable
          size="small"
          placeholder="按买过的商品筛选"
          class="pc-cat-sel"
        >
          <ElOption
            v-for="it in itemOptions"
            :key="it.name"
            :value="it.name"
            :label="`${it.name} (${it.count})`"
          />
        </ElSelect>

        <span class="pc-tip">按住行首 ⋮⋮ 拖动可排序</span>
      </div>

      <div class="pc-right">
        <ElInput
          v-model="q"
          clearable
          size="small"
          placeholder="搜店铺 / 网址 / 分类 / 商品 / 备注…"
          class="pc-search"
        />
        <ElButton size="small" :disabled="!rows.length" @click="exportCsv">导出备份</ElButton>
        <ElButton type="primary" size="small" @click="openCreate">+ 新增渠道</ElButton>
      </div>
    </div>

    <ElSkeleton v-if="loading" :rows="6" animated />

    <ElEmpty v-else-if="!filteredRows.length" description="暂无采购渠道，点击右上角「+ 新增渠道」添加" />

    <div v-else class="pc-tbl-wrap">
      <table class="pc-tbl">
        <thead>
          <tr>
            <th class="col-ord">序/星</th>
            <th class="col-shop">店铺 / 网址</th>
            <th class="col-cat">分类</th>
            <th class="col-cred">账号 / 密码</th>
            <th class="col-items">在本店买过的商品</th>
            <th class="col-note">备注</th>
            <th class="col-act">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="r in filteredRows"
            :key="r.id"
            class="pc-row"
            :class="{
              'is-black': r.is_blacklisted,
              'is-pref': r.is_preferred && !r.is_blacklisted,
              'is-dragging': dragId === r.id,
              'is-drag-over': dragOverId === r.id
            }"
            :draggable="!isFiltered"
            @dragstart="onDragStart($event, r.id)"
            @dragover="onDragOver($event, r.id)"
            @dragleave="dragOverId === r.id && (dragOverId = null)"
            @drop="onDrop($event, r.id)"
            @dragend="onDragEnd"
          >
            <td class="col-ord">
              <div class="ord-wrap">
                <span
                  class="drag-handle"
                  :class="{ disabled: isFiltered }"
                  :title="isFiltered ? '清空筛选后可拖动排序' : '按住上下拖动排序'"
                >
                  ⋮⋮
                </span>
                <button
                  type="button"
                  class="star-btn"
                  :class="{ on: r.is_preferred }"
                  :title="r.is_preferred ? '取消优先标记' : '标为优先推荐'"
                  @click="togglePreferred(r)"
                >
                  {{ r.is_preferred ? '★' : '☆' }}
                </button>
              </div>
            </td>
            <td class="col-shop">
              <div class="name-wrap">
                <span class="shop-name" :title="r.name">{{ r.name || '未命名' }}</span>
                <span v-if="r.is_blacklisted" class="black-badge">已拉黑</span>
              </div>
              <a
                v-if="r.url"
                :href="safeHref(r.url)"
                target="_blank"
                rel="noopener noreferrer"
                class="shop-url"
                :title="r.url"
              >
                {{ displayUrl(r.url) }}
              </a>
            </td>
            <td class="col-cat">
              <span v-if="r.category" class="cat-badge">{{ r.category }}</span>
              <span v-else class="muted">—</span>
            </td>
            <td class="col-cred">
              <div v-if="r.account || r.password" class="cred-stack">
                <div v-if="r.account" class="cred-line">
                  <span class="cred-lbl">账</span>
                  <span class="cred-txt" :title="r.account">{{ r.account }}</span>
                  <button
                    type="button"
                    class="copy-btn"
                    title="复制账号"
                    @click="copyText(r.account, '账号')"
                  >
                    复制
                  </button>
                </div>
                <div v-if="r.password" class="cred-line">
                  <span class="cred-lbl">密</span>
                  <span class="cred-txt" :title="r.password">{{ r.password }}</span>
                  <button
                    type="button"
                    class="copy-btn"
                    title="复制密码"
                    @click="copyText(r.password, '密码')"
                  >
                    复制
                  </button>
                </div>
              </div>
              <span v-else class="muted">—</span>
            </td>
            <td class="col-items">
              <div class="items-wrap">
                <span
                  v-for="(it, idx) in visibleItemsOf(r)"
                  :key="idx"
                  class="item-chip"
                  :class="tagColorClass(it)"
                >
                  {{ it }}
                  <button
                    type="button"
                    class="item-x"
                    title="移除该商品"
                    @click="quickRemoveItem(r, idx)"
                  >
                    ×
                  </button>
                </span>
                <button
                  v-if="!expandedItemRows[r.id] && (r.purchased_items?.length || 0) > 5"
                  type="button"
                  class="item-more"
                  @click="toggleExpandItems(r.id)"
                >
                  +{{ (r.purchased_items?.length || 0) - 5 }} 展开
                </button>
                <button
                  v-else-if="expandedItemRows[r.id] && (r.purchased_items?.length || 0) > 5"
                  type="button"
                  class="item-more"
                  @click="toggleExpandItems(r.id)"
                >
                  收起
                </button>
                <button
                  type="button"
                  class="item-add"
                  title="选择或新建买过的商品"
                  @click="openTagPicker(r)"
                >
                  +
                </button>
              </div>
            </td>
            <td class="col-note" :title="r.note">
              <span v-if="r.note" class="note-txt">{{ r.note }}</span>
              <span v-else class="muted">—</span>
            </td>
            <td class="col-act">
              <ElButton link type="primary" size="small" @click="openEdit(r)">编辑</ElButton>
              <ElButton link type="danger" size="small" @click="removeRow(r)">删除</ElButton>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 新增 / 编辑弹窗 -->
    <ElDialog
      v-model="dialogOpen"
      :title="editingId ? '编辑采购渠道' : '新增采购渠道'"
      width="580px"
      destroy-on-close
    >
      <ElForm label-position="top">
        <div class="form-row-2">
          <ElFormItem label="店铺名">
            <ElInput v-model="form.name" placeholder="例如：虾仁、火之星苹果id" />
          </ElFormItem>
          <ElFormItem label="分类（可选已有分类或直接输入新分类）">
            <ElSelect
              v-model="form.category"
              filterable
              allow-create
              default-first-option
              clearable
              placeholder="选择或输入分类"
              style="width: 100%"
            >
              <ElOption
                v-for="c in categoryOptions"
                :key="c.name"
                :value="c.name"
                :label="c.name"
              />
            </ElSelect>
          </ElFormItem>
        </div>

        <ElFormItem label="网址">
          <ElInput v-model="form.url" placeholder="https://..." />
        </ElFormItem>

        <div class="form-row-2">
          <ElFormItem label="账号">
            <ElInput v-model="form.account" placeholder="登录账号 / 邮箱 / 手机号" />
          </ElFormItem>
          <ElFormItem label="密码">
            <ElInput v-model="form.password" placeholder="明文保存，列表中直接展示" />
          </ElFormItem>
        </div>

        <ElFormItem label="在本店买过的商品（可从已有标签勾选或输入新商品）">
          <div class="modal-items-box">
            <div v-if="form.purchased_items.length" class="items-wrap mb-2">
              <span
                v-for="(it, idx) in form.purchased_items"
                :key="idx"
                class="item-chip"
                :class="tagColorClass(it)"
              >
                {{ it }}
                <button type="button" class="item-x" @click="removeModalItem(idx)">×</button>
              </span>
            </div>
            <div class="modal-add-row">
              <ElInput
                v-model="newItemInput"
                placeholder="输入商品名称后回车或点添加，如：谷歌账号"
                @keydown.enter.prevent="addModalItem"
              />
              <ElButton @click="addModalItem">+ 添加</ElButton>
            </div>
            <div v-if="itemOptions.length" class="picker-quick-pool">
              <span class="picker-pool-lbl">常用标签：</span>
              <button
                v-for="opt in itemOptions.slice(0, 16)"
                :key="opt.name"
                type="button"
                class="item-chip picker-chip"
                :class="[tagColorClass(opt.name), { picked: form.purchased_items.includes(opt.name) }]"
                @click="
                  form.purchased_items.includes(opt.name)
                    ? form.purchased_items.splice(form.purchased_items.indexOf(opt.name), 1)
                    : form.purchased_items.push(opt.name)
                "
              >
                {{ form.purchased_items.includes(opt.name) ? '✓ ' : '' }}{{ opt.name }}
              </button>
            </div>
          </div>
        </ElFormItem>

        <ElFormItem label="备注">
          <ElInput
            v-model="form.note"
            type="textarea"
            :rows="2"
            placeholder="例如：不能删卡 / 售后响应快 / 发货稳定"
          />
        </ElFormItem>

        <div class="form-switches">
          <label class="sw-item">
            <ElSwitch v-model="form.is_preferred" style="--el-switch-on-color: #f59e0b" />
            <span>⭐ 标记为优先推荐</span>
          </label>
          <label class="sw-item">
            <ElSwitch v-model="form.is_blacklisted" style="--el-switch-on-color: #ef4444" />
            <span class="danger-txt">标记为已拉黑</span>
          </label>
        </div>
      </ElForm>
      <template #footer>
        <ElButton @click="dialogOpen = false">取消</ElButton>
        <ElButton type="primary" :loading="saving" @click="saveForm">保存</ElButton>
      </template>
    </ElDialog>

    <!-- Notion 风格行内彩色商品标签选择 / 新建弹窗 -->
    <ElDialog
      v-model="pickerOpen"
      :title="`给「${pickerRow?.name || pickerRow?.url || ''}」选择买过的商品`"
      width="440px"
      destroy-on-close
    >
      <div class="picker-body">
        <div class="modal-add-row">
          <ElInput
            v-model="pickerInput"
            clearable
            placeholder="搜索已有标签，或输入新商品名回车新建…"
            @keydown.enter.prevent="createPickerTag"
          />
          <ElButton type="primary" :loading="pickerSaving" @click="createPickerTag">添加</ElButton>
        </div>
        <div class="picker-hint">点击下方彩色标签即可勾选 / 取消（同商品全表同色）：</div>
        <div v-if="pickerFilteredTags.length" class="items-wrap">
          <button
            v-for="opt in pickerFilteredTags"
            :key="opt.name"
            type="button"
            class="item-chip picker-chip"
            :class="[
              tagColorClass(opt.name),
              { picked: !!pickerRow?.purchased_items?.includes(opt.name) }
            ]"
            @click="togglePickerTag(opt.name)"
          >
            {{ pickerRow?.purchased_items?.includes(opt.name) ? '✓ ' : '' }}{{ opt.name }}
          </button>
        </div>
        <div v-else class="picker-empty">没有匹配的已有标签，直接点「添加」或按回车新建</div>
      </div>
    </ElDialog>
  </ContentWrap>
</template>

<style scoped>
.pc-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}
.pc-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.pc-cat-sel {
  width: 150px;
}
.pc-tip {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.pc-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.pc-search {
  width: 240px;
}

.pc-tbl-wrap {
  width: 100%;
  overflow-x: auto;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
}
.pc-tbl {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.pc-tbl th {
  padding: 10px 10px;
  text-align: left;
  font-size: 12px;
  font-weight: 700;
  color: var(--el-text-color-regular);
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color);
  white-space: nowrap;
}
.pc-tbl td {
  padding: 10px 10px;
  border-top: 1px solid var(--el-border-color-lighter);
  vertical-align: middle;
  color: var(--el-text-color-primary);
}
.pc-row {
  transition: background-color 0.12s ease;
}
.pc-row:hover {
  background: var(--el-fill-color-lighter);
}
.pc-row.is-pref {
  background: color-mix(in srgb, #f59e0b 6%, var(--el-bg-color));
}
.pc-row.is-black {
  background: var(--el-color-danger-light-9);
}
.pc-row.is-black .shop-name,
.pc-row.is-black .shop-url {
  text-decoration: line-through;
  opacity: 0.65;
}
.pc-row.is-dragging {
  opacity: 0.45;
  background: var(--el-color-primary-light-9);
}
.pc-row.is-drag-over {
  box-shadow: inset 0 2px 0 var(--el-color-primary);
}

.col-ord {
  width: 56px;
  text-align: center !important;
  white-space: nowrap;
}
.ord-wrap {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.drag-handle {
  cursor: grab;
  color: var(--el-text-color-secondary);
  user-select: none;
  font-size: 14px;
}
.drag-handle:active {
  cursor: grabbing;
}
.drag-handle.disabled {
  cursor: not-allowed;
  opacity: 0.35;
}
.star-btn {
  background: transparent;
  border: none;
  padding: 0;
  cursor: pointer;
  font-size: 17px;
  line-height: 1;
  color: var(--el-text-color-placeholder);
  transition: transform 0.12s ease, color 0.12s ease;
}
.star-btn:hover {
  transform: scale(1.15);
  color: #f59e0b;
}
.star-btn.on {
  color: #f59e0b;
}

.col-shop {
  min-width: 170px;
  max-width: 240px;
}
.name-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.shop-name {
  font-weight: 700;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.black-badge {
  flex: none;
  font-size: 11px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--el-color-danger);
  color: #fff;
}
.shop-url {
  display: block;
  max-width: 100%;
  margin-top: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-color-primary);
  text-decoration: none;
}
.shop-url:hover {
  text-decoration: underline;
}

.col-cat {
  white-space: nowrap;
}
.cat-badge {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 5px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.col-cred {
  min-width: 170px;
  max-width: 240px;
}
.cred-stack {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.cred-line {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.cred-lbl {
  flex: none;
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
.cred-txt {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.copy-btn {
  flex: none;
  padding: 1px 6px;
  font-size: 11px;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary-light-7);
  border-radius: 4px;
  cursor: pointer;
}
.copy-btn:hover {
  background: var(--el-color-primary);
  color: #fff;
}

.col-items {
  min-width: 280px;
  max-width: 420px;
}
.items-wrap {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
}
.item-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  font-size: 12px;
  font-weight: 600;
  border-radius: 5px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color);
  color: var(--el-text-color-primary);
}
/* 8 套柔和低饱和彩色标签（自动适配亮色 / 暗黑模式） */
.item-chip.tc-blue {
  background: color-mix(in srgb, #3b82f6 14%, var(--el-bg-color));
  color: #2563eb;
  border-color: color-mix(in srgb, #3b82f6 32%, var(--el-bg-color));
}
.item-chip.tc-green {
  background: color-mix(in srgb, #10b981 14%, var(--el-bg-color));
  color: #059669;
  border-color: color-mix(in srgb, #10b981 32%, var(--el-bg-color));
}
.item-chip.tc-purple {
  background: color-mix(in srgb, #8b5cf6 14%, var(--el-bg-color));
  color: #7c3aed;
  border-color: color-mix(in srgb, #8b5cf6 32%, var(--el-bg-color));
}
.item-chip.tc-orange {
  background: color-mix(in srgb, #f59e0b 15%, var(--el-bg-color));
  color: #d97706;
  border-color: color-mix(in srgb, #f59e0b 34%, var(--el-bg-color));
}
.item-chip.tc-rose {
  background: color-mix(in srgb, #f43f5e 14%, var(--el-bg-color));
  color: #e11d48;
  border-color: color-mix(in srgb, #f43f5e 32%, var(--el-bg-color));
}
.item-chip.tc-cyan {
  background: color-mix(in srgb, #06b6d4 14%, var(--el-bg-color));
  color: #0891b2;
  border-color: color-mix(in srgb, #06b6d4 32%, var(--el-bg-color));
}
.item-chip.tc-indigo {
  background: color-mix(in srgb, #6366f1 14%, var(--el-bg-color));
  color: #4f46e5;
  border-color: color-mix(in srgb, #6366f1 32%, var(--el-bg-color));
}
.item-chip.tc-teal {
  background: color-mix(in srgb, #14b8a6 14%, var(--el-bg-color));
  color: #0d9488;
  border-color: color-mix(in srgb, #14b8a6 32%, var(--el-bg-color));
}
:global(html.dark) .item-chip.tc-blue { color: #93c5fd; }
:global(html.dark) .item-chip.tc-green { color: #6ee7b7; }
:global(html.dark) .item-chip.tc-purple { color: #c4b5fd; }
:global(html.dark) .item-chip.tc-orange { color: #fcd34d; }
:global(html.dark) .item-chip.tc-rose { color: #fda4af; }
:global(html.dark) .item-chip.tc-cyan { color: #67e8f9; }
:global(html.dark) .item-chip.tc-indigo { color: #a5b4fc; }
:global(html.dark) .item-chip.tc-teal { color: #5eead4; }

.picker-chip {
  cursor: pointer;
  transition: transform 0.1s ease, box-shadow 0.1s ease;
}
.picker-chip:hover {
  transform: translateY(-1px);
}
.picker-chip.picked {
  box-shadow: 0 0 0 2px var(--el-color-primary);
}
.picker-quick-pool {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
}
.picker-pool-lbl {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.picker-body {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.picker-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.picker-empty {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
  padding: 6px 0;
}
.item-x {
  background: transparent;
  border: none;
  padding: 0;
  font-size: 13px;
  line-height: 1;
  color: inherit;
  opacity: 0.6;
  cursor: pointer;
}
.item-x:hover {
  opacity: 1;
}
.item-more {
  padding: 2px 7px;
  font-size: 11px;
  font-weight: 600;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary-light-7);
  border-radius: 4px;
  cursor: pointer;
}
.item-more:hover {
  background: var(--el-color-primary);
  color: #fff;
}
.item-add {
  padding: 2px 7px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: transparent;
  border: 1px dashed var(--el-border-color-dark);
  border-radius: 4px;
  cursor: pointer;
}
.item-add:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.col-note {
  max-width: 130px;
  font-size: 12px;
  color: var(--el-text-color-regular);
}
.note-txt {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.col-center {
  text-align: center !important;
  white-space: nowrap;
}
.col-act {
  text-align: right !important;
  white-space: nowrap;
}
.muted {
  color: var(--el-text-color-placeholder);
}

.form-row-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.modal-items-box {
  width: 100%;
}
.modal-add-row {
  display: flex;
  gap: 8px;
}
.form-switches {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 24px;
  padding-top: 4px;
}
.sw-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.danger-txt {
  color: var(--el-color-danger);
}
.mb-2 {
  margin-bottom: 8px;
}

@media (max-width: 720px) {
  .form-row-2 {
    grid-template-columns: 1fr;
  }
  .pc-search {
    width: 100%;
  }
}
</style>
