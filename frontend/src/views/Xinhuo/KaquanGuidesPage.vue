<script setup lang="ts">
// 91卡券说明：账号格式 + 安装/使用步骤（自动识别教程链接）+ 注意事项，内容在管理后台维护并拖拽排序
import { computed, onMounted, ref } from 'vue'
import { ElButton, ElEmpty, ElInput, ElMessage, ElSkeleton } from 'element-plus'
import { listKaquanGuides, type KaquanGuide } from '@/api/xinhuo/infoPages'

defineOptions({ name: 'KaquanGuides' })

const loading = ref(true)
const rows = ref<KaquanGuide[]>([])
const q = ref('')
const activeCat = ref('all')

async function load() {
  loading.value = true
  try {
    const { data } = await listKaquanGuides()
    rows.value = Array.isArray(data) ? data : []
  } catch (e: any) {
    rows.value = []
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}
onMounted(load)

const categories = computed(() => {
  const seen = new Set<string>()
  const list: string[] = []
  for (const r of rows.value) {
    const c = (r.category || '').trim()
    if (c && !seen.has(c)) {
      seen.add(c)
      list.push(c)
    }
  }
  return list
})

const filtered = computed(() => {
  const kw = q.value.trim().toLowerCase()
  return rows.value.filter((r) => {
    if (activeCat.value !== 'all' && (r.category || '').trim() !== activeCat.value) return false
    if (!kw) return true
    return [r.category, r.title, r.account_format, r.steps, r.note].join(' ').toLowerCase().includes(kw)
  })
})

type StepSegment = { type: 'text' | 'link'; value: string }

function parseStepLines(raw: string): StepSegment[][] {
  const text = String(raw || '').trim()
  if (!text) return []
  const urlRe = /(https?:\/\/[^\s<>"，。；;]+)/g
  return text.split(/\r?\n/).map((line) => {
    const parts: StepSegment[] = []
    let last = 0
    let m: RegExpExecArray | null
    urlRe.lastIndex = 0
    while ((m = urlRe.exec(line)) !== null) {
      if (m.index > last) parts.push({ type: 'text', value: line.slice(last, m.index) })
      parts.push({ type: 'link', value: m[0] })
      last = m.index + m[0].length
    }
    if (last < line.length) parts.push({ type: 'text', value: line.slice(last) })
    return parts
  })
}

function buildFullText(g: KaquanGuide) {
  const lines: string[] = [`【${g.title}】`]
  if (g.account_format?.trim()) lines.push(`账号格式：${g.account_format.trim()}`)
  if (g.steps?.trim()) {
    lines.push('', '安装 / 使用步骤：', g.steps.trim())
  }
  if (g.note?.trim()) {
    lines.push('', `注意：${g.note.trim()}`)
  }
  return lines.join('\n')
}

function buildStepsText(g: KaquanGuide) {
  const parts: string[] = []
  if (g.steps?.trim()) parts.push(g.steps.trim())
  if (g.note?.trim()) parts.push(`注意：${g.note.trim()}`)
  return parts.join('\n')
}

async function copyText(text: string, msg: string) {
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
  ElMessage.success(msg)
}
</script>

<template>
  <div class="kq-page">
    <div class="kq-head">
      <div class="kq-left">
        <h2 class="kq-title">91卡券说明</h2>
        <span class="kq-count">{{ filtered.length }} 条</span>
        <div v-if="categories.length" class="kq-cats">
          <button
            type="button"
            class="kq-pill"
            :class="{ active: activeCat === 'all' }"
            @click="activeCat = 'all'"
          >
            全部
          </button>
          <button
            v-for="c in categories"
            :key="c"
            type="button"
            class="kq-pill"
            :class="{ active: activeCat === c }"
            @click="activeCat = c"
          >
            {{ c }}
          </button>
        </div>
      </div>
      <ElInput v-model="q" clearable placeholder="搜商品名 / 格式 / 步骤…" class="kq-search" />
    </div>

    <ElSkeleton v-if="loading" :rows="6" animated />

    <ElEmpty v-else-if="!filtered.length" description="暂无 91卡券说明（在管理后台「91卡券说明」添加）" />

    <div v-else class="kq-grid">
      <div v-for="g in filtered" :key="g.id" class="kq-card">
        <div class="kq-card-top">
          <div class="kq-name">{{ g.title }}</div>
          <span v-if="g.category" class="kq-cat-tag">{{ g.category }}</span>
        </div>

        <div class="kq-card-body">
          <div v-if="g.account_format" class="kq-blk">
            <div class="kq-lbl">账号格式</div>
            <div class="kq-fmt" title="点击复制格式" @click="copyText(g.account_format, '已复制账号格式')">
              {{ g.account_format }}
            </div>
          </div>

          <div v-if="g.steps" class="kq-blk">
            <div class="kq-lbl">安装 / 使用步骤</div>
            <div class="kq-steps">
              <div v-for="(segs, idx) in parseStepLines(g.steps)" :key="idx" class="kq-line">
                <template v-if="!segs.length">&nbsp;</template>
                <template v-for="(seg, j) in segs" :key="j">
                  <a
                    v-if="seg.type === 'link'"
                    :href="seg.value"
                    target="_blank"
                    rel="noopener"
                    class="kq-link"
                  >
                    {{ seg.value }}
                  </a>
                  <span v-else>{{ seg.value }}</span>
                </template>
              </div>
            </div>
          </div>

          <div v-if="g.note" class="kq-note">注意：{{ g.note }}</div>

          <div class="kq-ops">
            <ElButton v-if="g.steps" size="small" @click="copyText(buildStepsText(g), '已复制安装步骤')">
              仅复制步骤
            </ElButton>
            <ElButton size="small" @click="copyText(buildFullText(g), '已复制完整发货文案')">
              复制完整文案
            </ElButton>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.kq-page {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  padding: 16px 20px 20px;
}
.kq-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.kq-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.kq-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.kq-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.kq-cats {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 2px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}
.kq-pill {
  border: 1px solid transparent;
  background: transparent;
  color: var(--el-text-color-secondary);
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.12s ease;
}
.kq-pill:hover {
  color: var(--el-text-color-primary);
}
.kq-pill.active {
  background: var(--el-bg-color);
  border-color: var(--el-border-color);
  color: var(--el-text-color-primary);
  font-weight: 600;
}
.kq-search {
  width: 240px;
}
.kq-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 14px;
  margin-top: 14px;
}
.kq-card {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.kq-card:hover {
  border-color: var(--el-text-color-secondary);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
.kq-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 12px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.kq-name {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.4;
  color: var(--el-text-color-primary);
  word-break: break-word;
}
.kq-cat-tag {
  flex-shrink: 0;
  font-size: 11px;
  padding: 1px 7px;
  border-radius: 5px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  color: var(--el-text-color-secondary);
}
.kq-card-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
}
.kq-blk {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.kq-lbl {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
.kq-fmt {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  line-height: 1.55;
  padding: 7px 10px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  color: var(--el-text-color-primary);
  word-break: break-all;
  cursor: pointer;
}
.kq-fmt:hover {
  border-color: var(--el-border-color-dark);
}
.kq-steps {
  font-size: 13px;
  line-height: 1.65;
  color: var(--el-text-color-primary);
  word-break: break-word;
}
.kq-line {
  white-space: pre-wrap;
}
.kq-link {
  color: var(--el-color-primary);
  text-decoration: underline;
  word-break: break-all;
}
.kq-note {
  font-size: 12px;
  line-height: 1.55;
  color: var(--el-text-color-secondary);
  white-space: pre-wrap;
  word-break: break-word;
}
.kq-ops {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
  margin-top: auto;
  padding-top: 4px;
}
</style>
