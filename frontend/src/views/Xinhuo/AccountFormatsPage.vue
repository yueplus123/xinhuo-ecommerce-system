<script setup lang="ts">
// CEO 专属「账号格式 & 交付话术」单页总览：
// 独立存储在 CeoAccountFormat 表，与「教程+话术」完全隔离、互不影响；写话术时可只读引用教程池链接。
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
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
  ElSkeleton
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import api from '@/api/xinhuo/client'

defineOptions({ name: 'AccountFormats' })

type PlatformItem = { id: number; name: string; status: string }
type EntryKind = 'format' | 'phrase'
type EntryItem = {
  id: number
  platform_id: number | null
  kind: EntryKind
  title: string
  content: string
  sort_order: number
  updated_at?: number | null
  updated_by?: string
}
type TutorialItem = {
  id: number
  platform_id: number | null
  title: string
  url: string
}

const loading = ref(true)
const platforms = ref<PlatformItem[]>([])
const entries = ref<EntryItem[]>([])
const tutorials = ref<TutorialItem[]>([])
const canEdit = ref(false)
const q = ref('')
const kindFilter = ref<'all' | EntryKind>('all')
const tutSearch = ref('')
const tutScope = ref<'platform' | 'all'>('platform')
const copiedId = ref<number | null>(null)
let copiedTimer: ReturnType<typeof setTimeout> | null = null

// 弹窗状态
const dialogOpen = ref(false)
const saving = ref(false)
const editingId = ref<number | null>(null)
const editorTab = ref<'write' | 'preview'>('write')
const textareaRef = ref<HTMLTextAreaElement | null>(null)
const form = reactive<{
  platform_id: number | null
  kind: EntryKind
  title: string
  content: string
}>({
  platform_id: null,
  kind: 'format',
  title: '',
  content: ''
})

type ToolItem = {
  label: string
  insert?: string
  key?: string
  title: string
  primary?: boolean
  action?: 'autonum'
}

const FORMAT_TOOLS: ToolItem[] = [
  { label: '----', insert: '----', key: 'Alt+-', title: '插入分隔符 ----（快捷键 Alt + -）', primary: true },
  { label: '账号', insert: '账号', title: '快速插入「账号」' },
  { label: '密码', insert: '密码', title: '快速插入「密码」' },
  { label: '邮箱', insert: '邮箱', title: '快速插入「邮箱」' },
  { label: '辅助邮箱', insert: '辅助邮箱', title: '快速插入「辅助邮箱」' },
  { label: '辅助邮箱密码', insert: '辅助邮箱密码', title: '快速插入「辅助邮箱密码」' },
  { label: '2FA码', insert: '2FA码', title: '快速插入「2FA码」' }
]

const PHRASE_TOOLS: ToolItem[] = [
  { label: '1️⃣', insert: '1️⃣ ', key: 'Alt+1', title: '插入 1️⃣（快捷键 Alt + 1）' },
  { label: '2️⃣', insert: '2️⃣ ', key: 'Alt+2', title: '插入 2️⃣（快捷键 Alt + 2）' },
  { label: '3️⃣', insert: '3️⃣ ', key: 'Alt+3', title: '插入 3️⃣（快捷键 Alt + 3）' },
  { label: '🔗', insert: '🔗 ', key: 'Alt+L', title: '插入 🔗（快捷键 Alt + L）' },
  { label: '一键编号', action: 'autonum', title: '给当前每行自动加上 1️⃣ 2️⃣ 3️⃣' }
]

const currentTools = computed(() => (form.kind === 'format' ? FORMAT_TOOLS : PHRASE_TOOLS))

function insertAtCursor(text: string) {
  if (editorTab.value !== 'write') editorTab.value = 'write'
  nextTick(() => {
    const el = textareaRef.value
    if (!el) {
      form.content += text
      return
    }
    const start = el.selectionStart ?? form.content.length
    const end = el.selectionEnd ?? form.content.length
    const val = form.content
    form.content = val.slice(0, start) + text + val.slice(end)
    const pos = start + text.length
    nextTick(() => {
      el.focus()
      el.setSelectionRange(pos, pos)
    })
  })
}

function autoNumberLines() {
  if (editorTab.value !== 'write') editorTab.value = 'write'
  const nums = ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣']
  const lines = form.content.split(/\r?\n/)
  let idx = 0
  form.content = lines
    .map((line) => {
      const clean = line.replace(/^\s*([1-9]️⃣|[1-9][.、])\s*/, '').trim()
      if (!clean) return ''
      const icon = nums[idx] || `${idx + 1}.`
      idx++
      return `${icon} ${clean}`
    })
    .join('\n')
  nextTick(() => textareaRef.value?.focus())
}

function onToolClick(tool: ToolItem) {
  if (tool.action === 'autonum') autoNumberLines()
  else if (tool.insert) insertAtCursor(tool.insert)
}

function onEditorKeydown(e: KeyboardEvent) {
  if (!e.altKey) return
  if (form.kind === 'format' && (e.key === '-' || e.code === 'Minus')) {
    e.preventDefault()
    insertAtCursor('----')
  } else if (form.kind === 'phrase') {
    if (e.key === '1') {
      e.preventDefault()
      insertAtCursor('1️⃣ ')
    } else if (e.key === '2') {
      e.preventDefault()
      insertAtCursor('2️⃣ ')
    } else if (e.key === '3') {
      e.preventDefault()
      insertAtCursor('3️⃣ ')
    } else if (e.key.toLowerCase() === 'l') {
      e.preventDefault()
      insertAtCursor('🔗 ')
    }
  }
}

function splitLinks(raw: string): Array<{ type: 'text' | 'link'; value: string }> {
  const text = String(raw || '')
  const urlRe = /(https?:\/\/[^\s<>"，。；;]+)/g
  const out: Array<{ type: 'text' | 'link'; value: string }> = []
  let last = 0
  let m: RegExpExecArray | null
  while ((m = urlRe.exec(text)) !== null) {
    if (m.index > last) out.push({ type: 'text', value: text.slice(last, m.index) })
    out.push({ type: 'link', value: m[0] })
    last = m.index + m[0].length
  }
  if (last < text.length) out.push({ type: 'text', value: text.slice(last) })
  return out
}

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/ceo-account-formats/')
    platforms.value = Array.isArray(data?.platforms) ? data.platforms : []
    entries.value = Array.isArray(data?.entries) ? data.entries : []
    tutorials.value = Array.isArray(data?.tutorials) ? data.tutorials : []
    canEdit.value = !!data?.can_edit
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)

const platformMap = computed(() => {
  const m = new Map<number, PlatformItem>()
  for (const p of platforms.value) m.set(p.id, p)
  return m
})

const filteredTutorials = computed(() => {
  const kw = tutSearch.value.trim().toLowerCase()
  const pid = form.platform_id
  const list = tutorials.value.filter((t) => {
    if (!kw && tutScope.value === 'platform' && pid !== null) {
      if (t.platform_id !== pid && t.platform_id !== null) return false
    }
    if (!kw) return true
    const pname = t.platform_id === null ? '通用' : platformMap.value.get(t.platform_id)?.name || ''
    return `${pname} ${t.title} ${t.url}`.toLowerCase().includes(kw)
  })
  // 当前平台的教程排最前面，通用其次，其余按平台名排
  return [...list].sort((a, b) => {
    const aMatch = pid !== null && a.platform_id === pid ? 0 : a.platform_id === null ? 1 : 2
    const bMatch = pid !== null && b.platform_id === pid ? 0 : b.platform_id === null ? 1 : 2
    if (aMatch !== bMatch) return aMatch - bMatch
    return a.title.localeCompare(b.title, 'zh-CN')
  })
})

function insertTutorial(t: TutorialItem, withTitle: boolean) {
  const snippet = withTitle ? `🔗 ${t.title}：${t.url}` : t.url
  const el = textareaRef.value
  const pos = el?.selectionStart ?? form.content.length
  const needsNewline = withTitle && pos > 0 && form.content[pos - 1] !== '\n'
  insertAtCursor((needsNewline ? '\n' : '') + snippet)
}

const sortedPlatforms = computed(() =>
  [...platforms.value].sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
)

type SectionGroup = {
  key: string
  platform_id: number | null
  platform_name: string
  hasFormat: boolean
  rows: EntryItem[]
}

const sections = computed<SectionGroup[]>(() => {
  const kw = q.value.trim().toLowerCase()
  const buckets = new Map<string, SectionGroup>()

  for (const e of entries.value) {
    if (kindFilter.value !== 'all' && e.kind !== kindFilter.value) continue
    const pid = e.platform_id ?? null
    const pname = pid === null ? '通用（所有平台）' : platformMap.value.get(pid)?.name || `平台 #${pid}`
    if (kw) {
      const hay = `${pname} ${e.title} ${e.content}`.toLowerCase()
      if (!hay.includes(kw)) continue
    }
    const key = pid === null ? 'general' : String(pid)
    let g = buckets.get(key)
    if (!g) {
      g = {
        key,
        platform_id: pid,
        platform_name: pname,
        hasFormat: false,
        rows: []
      }
      buckets.set(key, g)
    }
    if (e.kind === 'format') g.hasFormat = true
    g.rows.push(e)
  }

  const list = Array.from(buckets.values())
  for (const g of list) {
    // 同一平台卡片内：「账号格式」排在前面，「话术」紧随其后
    g.rows.sort((a, b) => {
      if (a.kind !== b.kind) return a.kind === 'format' ? -1 : 1
      return (a.sort_order ?? 0) - (b.sort_order ?? 0) || a.id - b.id
    })
  }

  // 有账号格式的平台优先排在最上面，通用放最后，方便发号时一眼看到
  list.sort((a, b) => {
    if (a.platform_id === null && b.platform_id !== null) return 1
    if (b.platform_id === null && a.platform_id !== null) return -1
    if (a.hasFormat !== b.hasFormat) return a.hasFormat ? -1 : 1
    return a.platform_name.localeCompare(b.platform_name, 'zh-CN')
  })

  return list
})

const totalCount = computed(() => sections.value.reduce((acc, s) => acc + s.rows.length, 0))

function formatParts(raw: string) {
  const text = String(raw || '').trim()
  const lines = text.split(/\r?\n/)
  const first = lines[0] || ''
  const rest = lines.slice(1).join('\n').trim()
  const parts = first.split(/\s*-{2,}\s*/).filter(Boolean)
  return { parts: parts.length > 1 ? parts : [first], rest }
}

async function copyText(text: string, label: string, itemId?: number) {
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
  if (itemId != null) {
    copiedId.value = itemId
    if (copiedTimer) clearTimeout(copiedTimer)
    copiedTimer = setTimeout(() => {
      if (copiedId.value === itemId) copiedId.value = null
    }, 1200)
  }
  ElMessage.success(`已复制「${label}」`)
}

function openCreate(platformId: number | null = null, defaultKind: EntryKind = 'format') {
  editingId.value = null
  editorTab.value = 'write'
  tutSearch.value = ''
  tutScope.value = platformId !== null ? 'platform' : 'all'
  form.platform_id = platformId
  form.kind = defaultKind
  form.title = ''
  form.content = ''
  dialogOpen.value = true
}

function openEdit(item: EntryItem) {
  editingId.value = item.id
  editorTab.value = 'write'
  tutSearch.value = ''
  tutScope.value = item.platform_id !== null ? 'platform' : 'all'
  form.platform_id = item.platform_id ?? null
  form.kind = item.kind
  form.title = item.title
  form.content = item.content
  dialogOpen.value = true
}

async function saveForm() {
  const title = form.title.trim()
  const content = form.content.trim()
  if (!title) {
    ElMessage.warning(form.kind === 'format' ? '请填写格式名称' : '请填写话术标题')
    return
  }
  if (!content) {
    ElMessage.warning(form.kind === 'format' ? '请填写账号格式内容' : '请填写话术内容')
    return
  }

  saving.value = true
  try {
    const payload = {
      platform_id: form.platform_id,
      kind: form.kind,
      title,
      content
    }
    if (editingId.value) {
      await api.patch(`/ceo-account-formats/${editingId.value}/`, payload)
      ElMessage.success('已保存修改')
    } else {
      await api.post('/ceo-account-formats/', payload)
      ElMessage.success('已新增')
    }
    dialogOpen.value = false
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

async function removeItem(item: EntryItem) {
  try {
    await ElMessageBox.confirm(
      `确定删除「${item.title}」吗？（仅删除 CEO 独立记录，不影响「教程+话术」）`,
      '确认删除',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return
  }
  try {
    await api.delete(`/ceo-account-formats/${item.id}/`)
    ElMessage.success('已删除')
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '删除失败')
  }
}
</script>

<template>
  <ContentWrap title="账号格式">
    <div class="af-bar">
      <div class="af-left">
        <ElRadioGroup v-model="kindFilter" size="small">
          <ElRadioButton value="all">全部</ElRadioButton>
          <ElRadioButton value="format">仅看格式</ElRadioButton>
          <ElRadioButton value="phrase">仅看话术</ElRadioButton>
        </ElRadioGroup>
        <span class="af-stat">{{ sections.length }} 个平台 · {{ totalCount }} 条（CEO 独立记录，与教程+话术互不影响）</span>
      </div>
      <div class="af-right">
        <ElInput
          v-model="q"
          clearable
          placeholder="搜平台、格式或话术…"
          class="af-search"
        />
        <ElButton v-if="canEdit" type="primary" @click="openCreate(null, 'format')">
          + 新增账号格式 / 话术
        </ElButton>
      </div>
    </div>

    <ElSkeleton v-if="loading" :rows="6" animated />

    <ElEmpty v-else-if="!sections.length" description="暂无匹配的账号格式或话术" />

    <div v-else class="af-grid">
      <section v-for="sec in sections" :key="sec.key" class="af-card">
        <header class="af-card-head">
          <div class="af-card-hl">
            <span class="af-plat">{{ sec.platform_name }}</span>
            <span class="af-cnt">{{ sec.rows.length }} 条</span>
          </div>
          <ElButton
            v-if="canEdit"
            link
            type="primary"
            size="small"
            @click="openCreate(sec.platform_id, 'format')"
          >
            + 添一条
          </ElButton>
        </header>

        <div class="af-rows">
          <div v-for="item in sec.rows" :key="item.id" class="af-row">
            <div class="af-row-top">
              <div class="af-row-tl">
                <span class="af-tag" :class="item.kind === 'format' ? 'is-fmt' : 'is-phr'">
                  {{ item.kind === 'format' ? '格式' : '话术' }}
                </span>
                <span class="af-title">{{ item.title }}</span>
              </div>
              <div class="af-ops">
                <button
                  type="button"
                  class="af-act af-act-copy"
                  :class="{ 'is-copied': copiedId === item.id }"
                  @click="copyText(item.content, item.title, item.id)"
                >
                  {{ copiedId === item.id ? '✓ 已复制' : '📋 复制' }}
                </button>
                <button
                  v-if="canEdit"
                  type="button"
                  class="af-act af-act-edit"
                  @click="openEdit(item)"
                >
                  编辑
                </button>
                <button
                  v-if="canEdit"
                  type="button"
                  class="af-act af-act-del"
                  @click="removeItem(item)"
                >
                  删除
                </button>
              </div>
            </div>

            <!-- 账号格式高亮展示（点击直接复制） -->
            <div
              v-if="item.kind === 'format'"
              class="af-fmt-box"
              title="点击直接复制"
              @click="copyText(item.content, item.title)"
            >
              <template v-for="(part, idx) in formatParts(item.content).parts" :key="idx">
                <span v-if="idx" class="af-sep">----</span><b>{{ part }}</b>
              </template>
              <div v-if="formatParts(item.content).rest" class="af-fmt-rest">
                {{ formatParts(item.content).rest }}
              </div>
            </div>

            <!-- 配套交付 / 售后话术（自动识别链接） -->
            <div v-else class="af-phrase">
              <template v-for="(seg, idx) in splitLinks(item.content)" :key="idx">
                <a
                  v-if="seg.type === 'link'"
                  :href="seg.value"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="gh-link"
                >
                  {{ seg.value }}
                </a>
                <span v-else>{{ seg.value }}</span>
              </template>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- 新增 / 编辑弹窗 -->
    <ElDialog
      v-model="dialogOpen"
      :title="editingId ? '编辑账号格式 / 话术' : '新增账号格式 / 话术'"
      width="620px"
      destroy-on-close
    >
      <ElForm label-position="top">
        <ElFormItem label="类型">
          <ElRadioGroup v-model="form.kind">
            <ElRadioButton value="format">账号格式</ElRadioButton>
            <ElRadioButton value="phrase">交付 / 售后话术</ElRadioButton>
          </ElRadioGroup>
        </ElFormItem>
        <ElFormItem label="所属平台">
          <ElSelect
            v-model="form.platform_id"
            filterable
            clearable
            placeholder="留空则为「通用（所有平台）」"
            style="width: 100%"
          >
            <ElOption :value="null" label="通用（所有平台）" />
            <ElOption
              v-for="p in sortedPlatforms"
              :key="p.id"
              :value="p.id"
              :label="p.name"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="form.kind === 'format' ? '格式标题' : '话术标题'">
          <ElInput
            v-model="form.title"
            :placeholder="form.kind === 'format' ? '例如：独享苹果id格式' : '例如：账号交付注意'"
          />
        </ElFormItem>
        <ElFormItem :label="form.kind === 'format' ? '账号格式内容（支持 ---- 分段高亮）' : '话术正文'">
          <!-- GitHub 风格编辑器：编辑/预览 + 快捷符号栏 + 快捷键提示 -->
          <div class="gh-editor">
            <div class="gh-toolbar">
              <div class="gh-tabs">
                <button
                  type="button"
                  class="gh-tab"
                  :class="{ active: editorTab === 'write' }"
                  @click="editorTab = 'write'"
                >
                  编辑
                </button>
                <button
                  type="button"
                  class="gh-tab"
                  :class="{ active: editorTab === 'preview' }"
                  @click="editorTab = 'preview'"
                >
                  预览效果
                </button>
              </div>
              <div class="gh-tools">
                <button
                  v-for="(tool, idx) in currentTools"
                  :key="idx"
                  type="button"
                  class="gh-chip"
                  :class="{ primary: tool.primary }"
                  :title="tool.title"
                  @click="onToolClick(tool)"
                >
                  <span>{{ tool.label }}</span>
                  <kbd v-if="tool.key" class="gh-kbd">{{ tool.key }}</kbd>
                </button>
              </div>
            </div>

            <div v-show="editorTab === 'write'" class="gh-body">
              <textarea
                ref="textareaRef"
                v-model="form.content"
                rows="6"
                class="gh-textarea"
                :class="{ mono: form.kind === 'format' }"
                :placeholder="
                  form.kind === 'format'
                    ? '点上方按钮或按 Alt+- 插入 ----，例如：账号----密码----辅助邮箱----2FA码\n可换行补充登录地址或使用说明'
                    : '点上方按钮或按 Alt+1/2/3/L 插入 1️⃣2️⃣3️⃣🔗，输入发给客户的交付或售后话术…'
                "
                @keydown="onEditorKeydown"
              ></textarea>
            </div>

            <div v-show="editorTab === 'preview'" class="gh-preview">
              <div v-if="!form.content.trim()" class="gh-empty">暂无内容可预览</div>
              <div v-else-if="form.kind === 'format'" class="af-fmt-box">
                <template v-for="(part, idx) in formatParts(form.content).parts" :key="idx">
                  <span v-if="idx" class="af-sep">----</span><b>{{ part }}</b>
                </template>
                <div v-if="formatParts(form.content).rest" class="af-fmt-rest">
                  {{ formatParts(form.content).rest }}
                </div>
              </div>
              <div v-else class="af-phrase">
                <template v-for="(seg, idx) in splitLinks(form.content)" :key="idx">
                  <a
                    v-if="seg.type === 'link'"
                    :href="seg.value"
                    target="_blank"
                    rel="noopener"
                    class="gh-link"
                  >
                    {{ seg.value }}
                  </a>
                  <span v-else>{{ seg.value }}</span>
                </template>
              </div>
            </div>

            <div class="gh-foot">
              <span v-if="form.kind === 'format'">
                快捷键：<kbd class="gh-kbd">Alt + -</kbd> 插入 <b>----</b>
              </span>
              <span v-else>
                快捷键：<kbd class="gh-kbd">Alt+1</kbd> 1️⃣　<kbd class="gh-kbd">Alt+2</kbd> 2️⃣　<kbd class="gh-kbd">Alt+3</kbd> 3️⃣　<kbd class="gh-kbd">Alt+L</kbd> 🔗
              </span>
              <span>光标处精准插入</span>
            </div>
          </div>

          <!-- 话术模式：直接选用教程池里的教程名与链接 -->
          <div v-if="form.kind === 'phrase'" class="tut-picker">
            <div class="tut-picker-head">
              <span class="tut-picker-title">📚 教程池快捷选用（点「插入」直接填进话术）</span>
              <div class="tut-picker-ctrl">
                <ElRadioGroup v-if="form.platform_id !== null" v-model="tutScope" size="small">
                  <ElRadioButton value="platform">本平台+通用</ElRadioButton>
                  <ElRadioButton value="all">全部教程</ElRadioButton>
                </ElRadioGroup>
                <ElInput
                  v-model="tutSearch"
                  clearable
                  size="small"
                  placeholder="搜教程名 / 平台…"
                  class="tut-search"
                />
              </div>
            </div>
            <div v-if="filteredTutorials.length" class="tut-list">
              <div v-for="t in filteredTutorials" :key="t.id" class="tut-row">
                <div class="tut-info">
                  <div class="tut-name-line">
                    <span class="tut-plat">
                      {{ t.platform_id === null ? '通用' : platformMap.get(t.platform_id)?.name || '' }}
                    </span>
                    <span class="tut-name" :title="t.title">{{ t.title }}</span>
                  </div>
                  <a
                    :href="t.url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="tut-url"
                    :title="t.url"
                  >
                    {{ t.url }}
                  </a>
                </div>
                <div class="tut-acts">
                  <button
                    type="button"
                    class="tut-btn primary"
                    title="插入：🔗 教程名：链接"
                    @click="insertTutorial(t, true)"
                  >
                    插入名+链接
                  </button>
                  <button
                    type="button"
                    class="tut-btn"
                    title="仅插入链接"
                    @click="insertTutorial(t, false)"
                  >
                    仅链接
                  </button>
                </div>
              </div>
            </div>
            <div v-else class="tut-empty">暂无匹配的教程（可切到「全部教程」或清空搜索）</div>
          </div>
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="dialogOpen = false">取消</ElButton>
        <ElButton type="primary" :loading="saving" @click="saveForm">保存</ElButton>
      </template>
    </ElDialog>
  </ContentWrap>
</template>

<style scoped>
.af-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}
.af-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.af-stat {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.af-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.af-search {
  width: 240px;
}

.af-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  align-items: stretch;
}
.af-card {
  display: flex;
  flex-direction: column;
  height: 360px;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  overflow: hidden;
}
.af-card-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 14px;
  background: var(--el-color-primary-light-9);
  border-bottom: 1px solid var(--el-color-primary-light-7);
}
.af-card-hl {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.af-plat {
  font-size: 15px;
  font-weight: 800;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.af-cnt {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}

.af-rows {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 4px 14px 8px;
}
.af-rows::-webkit-scrollbar {
  width: 5px;
}
.af-rows::-webkit-scrollbar-thumb {
  background: var(--el-border-color-dark);
  border-radius: 999px;
}
.af-rows::-webkit-scrollbar-track {
  background: transparent;
}
.af-row {
  padding: 10px 0;
  border-top: 1px dashed var(--el-border-color-lighter);
}
.af-row:first-child {
  border-top: none;
}
.af-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.af-row-tl {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.af-tag {
  font-size: 11px;
  font-weight: 700;
  padding: 1px 7px;
  border-radius: 4px;
  flex: none;
}
.af-tag.is-fmt {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}
.af-tag.is-phr {
  background: var(--el-color-success-light-9);
  color: var(--el-color-success);
}
.af-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.af-ops {
  display: flex;
  align-items: center;
  gap: 6px;
  flex: none;
}
.af-act {
  height: 30px;
  padding: 0 12px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.12s ease;
}
.af-act-copy {
  background: var(--el-color-primary);
  color: #fff;
  border: 1px solid var(--el-color-primary);
  box-shadow: 0 2px 6px rgba(64, 158, 255, 0.25);
}
.af-act-copy:hover {
  background: var(--el-color-primary-dark-2);
  border-color: var(--el-color-primary-dark-2);
}
.af-act-copy.is-copied {
  background: var(--el-color-success);
  border-color: var(--el-color-success);
  box-shadow: 0 2px 6px rgba(22, 163, 74, 0.25);
}
.af-act-edit {
  background: var(--el-bg-color);
  color: var(--el-text-color-primary);
  border: 1px solid var(--el-border-color);
}
.af-act-edit:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}
.af-act-del {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger);
  border: 1px solid var(--el-color-danger-light-5);
}
.af-act-del:hover {
  background: var(--el-color-danger);
  color: #fff;
  border-color: var(--el-color-danger);
}

.af-fmt-box {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 13px;
  line-height: 1.65;
  padding: 8px 10px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  word-break: break-all;
  cursor: pointer;
  transition: border-color 0.14s ease;
}
.af-fmt-box:hover {
  border-color: var(--el-color-primary);
}
.af-fmt-box b {
  color: var(--el-color-primary);
  font-weight: 700;
}
.af-sep {
  color: var(--el-text-color-secondary);
  margin: 0 3px;
}
.af-fmt-rest {
  margin-top: 4px;
  font-family: var(--font-body);
  font-size: 12px;
  color: var(--el-text-color-regular);
  white-space: pre-wrap;
}

.af-phrase {
  font-size: 13px;
  line-height: 1.65;
  color: var(--el-text-color-primary);
  white-space: pre-wrap;
  word-break: break-word;
}

/* GitHub 风格编辑器 */
.gh-editor {
  width: 100%;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  overflow: hidden;
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.gh-editor:focus-within {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 2px var(--el-color-primary-light-8);
}
.gh-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 10px 0;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.gh-tabs {
  display: flex;
  align-items: center;
  gap: 14px;
}
.gh-tab {
  padding: 2px 2px 8px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  line-height: 1.4;
}
.gh-tab.active {
  color: var(--el-text-color-primary);
  font-weight: 700;
  border-bottom-color: var(--el-color-primary);
}
.gh-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  padding-bottom: 6px;
}
.gh-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-primary);
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 5px;
  cursor: pointer;
  transition: all 0.1s ease;
}
.gh-chip.primary {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-weight: 700;
}
.gh-chip:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}
.gh-kbd {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 3px;
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
}
.gh-body {
  padding: 10px 12px;
}
.gh-textarea {
  width: 100%;
  border: none;
  outline: none;
  resize: vertical;
  background: transparent;
  color: var(--el-text-color-primary);
  font-size: 13px;
  line-height: 1.65;
  font-family: var(--font-body);
}
.gh-textarea.mono {
  font-family: ui-monospace, Menlo, Consolas, monospace;
}
.gh-preview {
  min-height: 132px;
  padding: 10px 12px;
}
.gh-empty {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.gh-link {
  color: var(--el-color-primary);
  text-decoration: underline;
}
.gh-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 12px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color-lighter);
  border-top: 1px solid var(--el-border-color-lighter);
}

/* 教程池快捷选用区 */
.tut-picker {
  width: 100%;
  margin-top: 10px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  overflow: hidden;
}
.tut-picker-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 10px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.tut-picker-title {
  font-size: 12px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}
.tut-picker-ctrl {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.tut-search {
  width: 150px;
}
.tut-list {
  max-height: 180px;
  overflow-y: auto;
  padding: 4px 10px;
}
.tut-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 7px 0;
  border-top: 1px dashed var(--el-border-color-lighter);
}
.tut-row:first-child {
  border-top: none;
}
.tut-info {
  min-width: 0;
  flex: 1;
}
.tut-name-line {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.tut-plat {
  flex: none;
  font-size: 11px;
  font-weight: 600;
  padding: 0 6px;
  line-height: 1.6;
  border-radius: 4px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}
.tut-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tut-url {
  display: block;
  margin-top: 2px;
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  text-decoration: none;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tut-url:hover {
  color: var(--el-color-primary);
  text-decoration: underline;
}
.tut-acts {
  display: flex;
  align-items: center;
  gap: 5px;
  flex: none;
}
.tut-btn {
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 600;
  color: var(--el-text-color-regular);
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 5px;
  cursor: pointer;
}
.tut-btn:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}
.tut-btn.primary {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary-light-7);
}
.tut-btn.primary:hover {
  background: var(--el-color-primary);
  color: #fff;
}
.tut-empty {
  padding: 14px 12px;
  font-size: 12px;
  text-align: center;
  color: var(--el-text-color-secondary);
}

@media (max-width: 960px) {
  .af-grid {
    grid-template-columns: 1fr;
  }
  .af-search {
    width: 100%;
  }
}
</style>
