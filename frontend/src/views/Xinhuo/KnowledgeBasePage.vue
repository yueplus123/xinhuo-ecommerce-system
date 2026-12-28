<script setup lang="ts">
/**
 * 教程+话术（原生 Vue 3 + Element Plus 版，已去除 iframe）
 * 数据来自 GET /api/knowledge/
 */
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElButton, ElEmpty, ElInput, ElMessage, ElSkeleton, ElTag } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import api from '@/api/xinhuo/client'
import { byLetter, copyToClipboard, shortUrl, splitLinks } from './utils/pinyinSort'

defineOptions({ name: 'KnowledgeBase' })

type KnowledgeKind = 'faq' | 'tutorial' | 'phrase' | 'format'

interface KbPlatform {
  id: number
  name: string
  status: string
}
interface KbEntry {
  id: number
  platform_id: number | null
  kind: KnowledgeKind
  title: string
  content: string
  url: string
  tutorials: number[]
  sort_order: number
  updated_at: number | null
  updated_by: string
}

const ALL_KINDS: Array<{ key: KnowledgeKind; label: string }> = [
  { key: 'faq', label: '问答' },
  { key: 'tutorial', label: '教程' },
  { key: 'phrase', label: '快捷语' },
  { key: 'format', label: '账号格式' }
]
const KLABEL: Record<KnowledgeKind, string> = {
  faq: '问答',
  tutorial: '教程',
  phrase: '快捷语',
  format: '账号格式'
}

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const platforms = ref<KbPlatform[]>([])
const entries = ref<KbEntry[]>([])
const selectedPid = ref<number | null>(null)
const selectedKind = ref<KnowledgeKind>('tutorial')
const platQuery = ref('')
const globalQuery = ref('')

const platformMap = computed(() => {
  const m = new Map<number, KbPlatform>()
  for (const p of platforms.value) m.set(p.id, p)
  return m
})

const entryMap = computed(() => {
  const m = new Map<number, KbEntry>()
  for (const e of entries.value) m.set(e.id, e)
  return m
})

function pname(id: number | null) {
  if (id == null) return '通用'
  return platformMap.value.get(id)?.name || '（已删除的平台）'
}

function entriesOf(pid: number | null, kind?: KnowledgeKind) {
  return entries.value.filter((e) => e.platform_id === pid && (!kind || e.kind === kind))
}

function attachedTutorials(e: KbEntry) {
  return (e.tutorials || [])
    .map((id) => entryMap.value.get(id))
    .filter((t): t is KbEntry => !!t && t.kind === 'tutorial')
}

function copyPayload(e: KbEntry) {
  if (e.kind === 'tutorial') return `${e.title}\n🔗 ${e.url}`
  let txt = (e.content || '').trim()
  const att = attachedTutorials(e)
  if (att.length) {
    txt += '\n\n' + att.map((t) => `${t.title}\n🔗 ${t.url}`).join('\n')
  }
  return txt
}

function formatParts(content: string) {
  const lines = String(content || '').split('\n')
  const first = lines[0] || ''
  const rest = lines.slice(1).join('\n')
  return { parts: first.split(/-{3,}/), rest }
}

function fmtTime(ms: number | null) {
  if (!ms) return ''
  const d = new Date(ms)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getMonth() + 1}/${d.getDate()} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const filteredPlatforms = computed(() => {
  const kw = platQuery.value.trim().toLowerCase()
  return platforms.value.filter((p) => !kw || p.name.toLowerCase().includes(kw))
})

const showGeneralNav = computed(() => !platQuery.value.trim() || '通用（所有平台）'.includes(platQuery.value.trim()))

const visibleKinds = computed(() =>
  ALL_KINDS.filter((k) => k.key !== 'format' || entriesOf(selectedPid.value, 'format').length > 0)
)

const currentList = computed(() => entriesOf(selectedPid.value, selectedKind.value))

const searchResults = computed(() => {
  const ts = globalQuery.value
    .trim()
    .toLowerCase()
    .split(/[\s,，、]+/)
    .filter(Boolean)
  if (!ts.length) return []
  const out: Array<{ e: KbEntry; score: number }> = []
  for (const e of entries.value) {
    const hay = `${e.title} ${e.content} ${e.url} ${pname(e.platform_id)}`.toLowerCase()
    const titleHay = `${e.title} ${pname(e.platform_id)}`.toLowerCase()
    if (!ts.every((t) => hay.includes(t))) continue
    const score = ts.reduce((a, t) => a + (titleHay.includes(t) ? 3 : 1), 0)
    out.push({ e, score })
  }
  out.sort((a, b) => b.score - a.score)
  return out.slice(0, 100).map((x) => x.e)
})

function ensureValidKind() {
  if (selectedKind.value === 'format' && !entriesOf(selectedPid.value, 'format').length) {
    const hit = visibleKinds.value.find((k) => entriesOf(selectedPid.value, k.key).length > 0)
    selectedKind.value = hit ? hit.key : 'faq'
  }
}

function selectPlatform(pid: number | null) {
  selectedPid.value = pid
  globalQuery.value = ''
  ensureValidKind()
  if (!entriesOf(pid, selectedKind.value).length) {
    const hit = visibleKinds.value.find((k) => entriesOf(pid, k.key).length > 0)
    if (hit) selectedKind.value = hit.key
  }
  saveLast()
}

function selectKind(k: KnowledgeKind) {
  selectedKind.value = k
  saveLast()
}

function saveLast() {
  try {
    localStorage.setItem('xh_kb_last', `${selectedPid.value == null ? 0 : selectedPid.value}/${selectedKind.value}`)
  } catch {
    /* ignore */
  }
  router.replace({
    query: {
      p: String(selectedPid.value == null ? 0 : selectedPid.value),
      k: selectedKind.value
    }
  })
}

function applyRouteQuery() {
  const p = String(route.query.p ?? '')
  const k = String(route.query.k ?? '')
  if (/^\d+$/.test(p)) {
    const id = Number(p)
    selectedPid.value = id === 0 ? null : platformMap.value.has(id) ? id : null
  }
  if (k === 'faq' || k === 'tutorial' || k === 'phrase' || k === 'format') {
    selectedKind.value = k
  }
  ensureValidKind()
}

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/knowledge/')
    const list: KbPlatform[] = (data?.platforms || []).slice()
    list.sort((a, b) => byLetter(a.name, b.name))
    platforms.value = list
    entries.value = data?.entries || []

    const hasQuery = route.query.p !== undefined || route.query.k !== undefined
    if (hasQuery) {
      applyRouteQuery()
    } else {
      let last = ''
      try {
        last = localStorage.getItem('xh_kb_last') || ''
      } catch {
        /* ignore */
      }
      if (last) {
        const [pidStr, kStr] = last.split('/')
        const id = Number(pidStr)
        selectedPid.value = id && platformMap.value.has(id) ? id : null
        if (kStr === 'faq' || kStr === 'tutorial' || kStr === 'phrase' || kStr === 'format') {
          selectedKind.value = kStr
        }
      } else {
        const first = list.find((p) => entriesOf(p.id).length > 0)
        selectedPid.value = first ? first.id : null
      }
    }
    ensureValidKind()
    if (!entriesOf(selectedPid.value, selectedKind.value).length) {
      const hit = visibleKinds.value.find((k) => entriesOf(selectedPid.value, k.key).length > 0)
      if (hit) selectedKind.value = hit.key
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

watch(
  () => [route.query.p, route.query.k],
  () => {
    if (!loading.value) applyRouteQuery()
  }
)

onMounted(load)
</script>

<template>
  <ContentWrap title="教程+话术">
    <div class="kb-bar">
      <ElInput
        v-model="globalQuery"
        clearable
        placeholder="全局搜索所有平台的问答、教程、快捷语、账号格式…"
        class="kb-search"
      />
    </div>

    <ElSkeleton v-if="loading" :rows="8" animated />

    <div v-else class="kb-layout">
      <!-- 左侧平台目录 -->
      <aside class="kb-side">
        <ElInput v-model="platQuery" size="small" clearable placeholder="找平台…" style="margin-bottom: 8px" />
        <div class="kb-plist">
          <button
            v-if="showGeneralNav"
            type="button"
            class="kb-pbtn"
            :class="{ on: !globalQuery.trim() && selectedPid === null, none: !entriesOf(null).length }"
            @click="selectPlatform(null)"
          >
            <span>通用（所有平台）</span>
            <i>{{ entriesOf(null).length || '' }}</i>
          </button>
          <button
            v-for="p in filteredPlatforms"
            :key="p.id"
            type="button"
            class="kb-pbtn"
            :class="{ on: !globalQuery.trim() && selectedPid === p.id, none: !entriesOf(p.id).length }"
            @click="selectPlatform(p.id)"
          >
            <span>
              {{ p.name }}
              <em v-if="p.status === 'off_sale'" class="off-tag">禁售</em>
            </span>
            <i>{{ entriesOf(p.id).length || '' }}</i>
          </button>
        </div>
      </aside>

      <!-- 右侧内容 -->
      <div class="kb-main">
        <!-- 全局搜索视图 -->
        <template v-if="globalQuery.trim()">
          <div class="kb-head-box">
            <h3 class="kb-h3">搜索「{{ globalQuery.trim() }}」</h3>
            <span class="kb-sub">所有平台里找到 {{ searchResults.length }} 条</span>
          </div>
          <ElEmpty v-if="!searchResults.length" description="没有找到相关内容" />
          <div v-else class="kb-list">
            <div v-for="e in searchResults" :key="e.id" class="kb-card">
              <div class="kb-card-top">
                <div class="kb-card-tl">
                  <ElTag size="small" effect="plain">{{ KLABEL[e.kind] }}</ElTag>
                  <span class="kb-card-title">{{ e.title }}</span>
                </div>
                <span class="kb-plat-tag">{{ pname(e.platform_id) }}</span>
              </div>
              <div class="kb-card-body">
                <a v-if="e.kind === 'tutorial' && e.url" :href="e.url" target="_blank" rel="noopener" class="kb-url">
                  {{ shortUrl(e.url, 56) }}
                </a>
                <div v-if="e.content" class="kb-content">{{ e.content }}</div>
                <div class="kb-ops">
                  <a v-if="e.kind === 'tutorial' && e.url" :href="e.url" target="_blank" rel="noopener" class="kb-link-btn">
                    <ElButton size="small">打开</ElButton>
                  </a>
                  <ElButton size="small" @click="copyToClipboard(copyPayload(e))">
                    {{ e.kind === 'faq' ? '复制答案' : e.kind === 'format' ? '复制格式' : '复制' }}
                  </ElButton>
                </div>
              </div>
            </div>
          </div>
        </template>

        <!-- 单平台视图 -->
        <template v-else>
          <div class="kb-head-box">
            <div class="kb-head-row">
              <h3 class="kb-h3">{{ pname(selectedPid) }}</h3>
              <ElTag
                v-if="selectedPid != null && platformMap.get(selectedPid)?.status === 'off_sale'"
                type="danger"
                size="small"
              >
                禁售
              </ElTag>
              <span v-if="selectedPid === null" class="kb-sub">所有平台都适用的内容，比如下单多久、能不能退款</span>
            </div>
            <div class="kb-tabs">
              <button
                v-for="k in visibleKinds"
                :key="k.key"
                type="button"
                class="kb-tab"
                :class="{ on: selectedKind === k.key }"
                @click="selectKind(k.key)"
              >
                {{ k.label }} <b>{{ entriesOf(selectedPid, k.key).length }}</b>
              </button>
            </div>
          </div>

          <ElEmpty v-if="!currentList.length" :description="`${pname(selectedPid)} 还没有${KLABEL[selectedKind]}`" />

          <!-- 教程卡片（方案 B 素雅风格） -->
          <div v-else-if="selectedKind === 'tutorial'" class="kb-tgrid">
            <div v-for="e in currentList" :key="e.id" class="kb-card">
              <div class="kb-card-top">
                <span class="kb-card-title">{{ e.title }}</span>
              </div>
              <div class="kb-card-body">
                <div v-if="e.content" class="kb-desc">{{ e.content }}</div>
                <a :href="e.url" target="_blank" rel="noopener" class="kb-url" :title="e.url">
                  {{ shortUrl(e.url) }}
                </a>
                <div class="kb-ops">
                  <a :href="e.url" target="_blank" rel="noopener" class="kb-link-btn">
                    <ElButton size="small">打开</ElButton>
                  </a>
                  <ElButton size="small" @click="copyToClipboard(copyPayload(e))">复制</ElButton>
                </div>
              </div>
            </div>
          </div>

          <!-- 账号格式卡片 -->
          <div v-else-if="selectedKind === 'format'" class="kb-tgrid">
            <div v-for="e in currentList" :key="e.id" class="kb-card">
              <div class="kb-card-top">
                <span class="kb-card-title">{{ e.title }}</span>
              </div>
              <div class="kb-card-body">
                <div class="kb-fmt-box" title="点击复制" @click="copyToClipboard(copyPayload(e), '已复制账号格式')">
                  <template v-for="(part, i) in formatParts(e.content).parts" :key="i">
                    <span v-if="i" class="sep">----</span><b>{{ part }}</b>
                  </template>
                  <template v-if="formatParts(e.content).rest">
                    <br />{{ formatParts(e.content).rest }}
                  </template>
                </div>
                <div class="kb-ops">
                  <ElButton size="small" @click="copyToClipboard(copyPayload(e), '已复制账号格式')">复制格式</ElButton>
                </div>
              </div>
            </div>
          </div>

          <!-- 问答 / 快捷语卡片 -->
          <div v-else class="kb-list">
            <div v-for="e in currentList" :key="e.id" class="kb-card">
              <div class="kb-card-top">
                <div class="kb-card-tl">
                  <ElTag v-if="e.kind === 'faq'" type="primary" size="small" effect="plain">问</ElTag>
                  <span class="kb-card-title">{{ e.title }}</span>
                </div>
                <span class="kb-meta">
                  {{ [e.updated_by, fmtTime(e.updated_at)].filter(Boolean).join(' · ') }}
                </span>
              </div>
              <div class="kb-card-body">
                <div class="kb-content">
                  <template v-for="(seg, idx) in splitLinks(e.content)" :key="idx">
                    <a v-if="seg.type === 'link'" :href="seg.value" target="_blank" rel="noopener">{{ seg.value }}</a>
                    <span v-else>{{ seg.value }}</span>
                  </template>
                </div>
                <div v-if="attachedTutorials(e).length" class="kb-att">
                  <span class="kb-att-lb">附带教程：</span>
                  <a
                    v-for="t in attachedTutorials(e)"
                    :key="t.id"
                    :href="t.url"
                    target="_blank"
                    rel="noopener"
                    class="kb-att-pill"
                  >
                    📄 {{ t.title }}
                  </a>
                </div>
                <div class="kb-ops">
                  <span v-if="attachedTutorials(e).length" class="kb-att-tip">
                    复制时会带上 {{ attachedTutorials(e).length }} 个教程链接
                  </span>
                  <ElButton size="small" @click="copyToClipboard(copyPayload(e))">
                    {{ e.kind === 'faq' ? '复制答案' : '复制' }}
                  </ElButton>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>
  </ContentWrap>
</template>

<style scoped>
.kb-bar {
  margin-bottom: 12px;
}
.kb-search {
  max-width: 460px;
}
.kb-layout {
  display: grid;
  grid-template-columns: 200px minmax(0, 1fr);
  gap: 14px;
  align-items: start;
}
.kb-side {
  position: sticky;
  top: 12px;
  max-height: calc(100vh - 180px);
  display: flex;
  flex-direction: column;
  padding: 10px 8px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}
.kb-plist {
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.kb-pbtn {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 6px 10px;
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  text-align: left;
}
.kb-pbtn:hover {
  background: var(--el-fill-color-light);
}
.kb-pbtn.on {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  font-weight: 700;
}
.kb-pbtn.none {
  color: var(--el-text-color-secondary);
}
.kb-pbtn i {
  font-style: normal;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.kb-pbtn.on i {
  color: var(--el-color-primary);
}
.off-tag {
  font-style: normal;
  font-size: 11px;
  color: var(--el-color-danger);
  margin-left: 4px;
}

.kb-main {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}
.kb-head-box {
  padding: 12px 14px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.kb-head-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.kb-h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: var(--el-text-color-primary);
}
.kb-sub {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.kb-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.kb-tab {
  height: 34px;
  padding: 0 14px;
  border-radius: 7px;
  border: 1px solid var(--el-border-color);
  background: var(--el-bg-color);
  color: var(--el-text-color-regular);
  font-size: 13px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.kb-tab b {
  font-size: 11px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
}
.kb-tab.on {
  background: var(--el-color-primary);
  border-color: var(--el-color-primary);
  color: #fff;
  font-weight: 600;
}
.kb-tab.on b {
  background: rgba(255, 255, 255, 0.24);
  color: #fff;
}

.kb-tgrid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.kb-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.kb-card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.kb-card:hover {
  border-color: var(--el-text-color-secondary);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
.kb-card-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 12px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.kb-card-tl {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.kb-card-title {
  font-size: 15px;
  font-weight: 700;
  line-height: 1.45;
  color: var(--el-text-color-primary);
  word-break: break-word;
}
.kb-plat-tag {
  font-size: 12px;
  font-weight: 600;
  color: var(--el-color-primary);
  white-space: nowrap;
}
.kb-meta {
  font-size: 11px;
  color: var(--el-text-color-placeholder);
  white-space: nowrap;
}
.kb-card-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 12px;
}
.kb-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}
.kb-url {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-decoration: none;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: block;
}
.kb-url:hover {
  color: var(--el-color-primary);
}
.kb-content {
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 14px;
  line-height: 1.65;
  color: var(--el-text-color-primary);
}
.kb-content a {
  color: var(--el-color-primary);
  text-decoration: underline;
}
.kb-fmt-box {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  line-height: 1.6;
  padding: 8px 10px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  word-break: break-all;
  cursor: pointer;
}
.kb-fmt-box b {
  color: var(--el-color-primary);
}
.kb-fmt-box .sep {
  color: var(--el-text-color-placeholder);
}
.kb-att {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.kb-att-lb {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.kb-att-pill {
  font-size: 12px;
  padding: 2px 9px;
  border-radius: 999px;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  text-decoration: none;
}
.kb-att-tip {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
  margin-right: auto;
}
.kb-ops {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
  margin-top: 2px;
}
.kb-link-btn {
  text-decoration: none;
}

@media (max-width: 820px) {
  .kb-layout {
    grid-template-columns: 1fr;
  }
  .kb-side {
    position: static;
    max-height: none;
  }
  .kb-plist {
    flex-direction: row;
    overflow-x: auto;
    padding-bottom: 4px;
  }
  .kb-pbtn {
    width: auto;
    flex: none;
    white-space: nowrap;
    border: 1px solid var(--el-border-color-lighter);
  }
}
</style>
