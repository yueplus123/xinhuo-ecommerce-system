<script setup lang="ts">
// 服务器server监控：展示独立监控程序（yueplus123/xinhuo-monitor）的巡检结果，和企业微信告警是同一份数据
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElAlert, ElButton, ElMessage } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { getServerMonitor, runServerMonitor } from '@/api/xinhuo/serverMonitor'

defineOptions({ name: 'ServerMonitor' })

type St = 'ok' | 'warn' | 'fail' | 'skip'
const data = ref<any>(null)
const loadErr = ref('')
const running = ref(false)
let timer: number | undefined
let fastTimer: number | undefined

const TAG: Record<St, string> = { ok: '正常', warn: '提醒', fail: '故障', skip: '未配置' }
const GROUPS = ['网站', '推送', '服务器', '其它']

function d(s?: string | null) {
  return s ? new Date(s) : null
}
function hm(s?: string | null) {
  const t = d(s)
  return t ? `${String(t.getHours()).padStart(2, '0')}:${String(t.getMinutes()).padStart(2, '0')}` : ''
}
function mdhm(s?: string | null) {
  const t = d(s)
  return t ? `${String(t.getMonth() + 1).padStart(2, '0')}-${String(t.getDate()).padStart(2, '0')} ${hm(s)}` : ''
}
function dur(from?: string | null) {
  const t = d(from)
  if (!t) return ''
  const sec = Math.max(0, (Date.now() - t.getTime()) / 1000)
  const dd = Math.floor(sec / 86400)
  const h = Math.floor((sec % 86400) / 3600)
  const m = Math.max(1, Math.floor((sec % 3600) / 60))
  return dd ? `${dd} 天 ${h} 小时` : h ? `${h} 小时 ${m} 分` : `${m} 分钟`
}

const results = computed<any[]>(() => data.value?.results || [])
const real = computed(() => results.value.filter((r) => r.status !== 'skip'))
const nFail = computed(() => real.value.filter((r) => r.status === 'fail').length)
const nWarn = computed(() => real.value.filter((r) => r.status === 'warn').length)
const overall = computed<St>(() => (nFail.value ? 'fail' : nWarn.value ? 'warn' : 'ok'))
const headline = computed(() => {
  const n = real.value.length
  if (nFail.value) return `${nFail.value} 项故障 · ${nWarn.value} 项提醒 · ${n - nFail.value - nWarn.value} 项正常`
  if (nWarn.value) return `${nWarn.value} 项提醒 · ${n - nWarn.value} 项正常`
  return `${n} 项全部正常`
})
const groups = computed(() =>
  GROUPS.map((g) => ({ name: g, items: results.value.filter((r) => r.group === g) })).filter((g) => g.items.length)
)

/** 最近 24 小时，每小时一格：这一小时里最差的状态 */
function bars(key: string) {
  const rows: [string, St][] = data.value?.history?.[key] || []
  const end = d(data.value?.checked_at)?.getTime() || Date.now()
  const rank: Record<string, number> = { n: 0, skip: 0, ok: 1, warn: 2, fail: 3 }
  const cells: string[] = Array(24).fill('n')
  for (const [ts, st] of rows) {
    const idx = 23 - Math.floor((end - new Date(ts).getTime()) / 3600000)
    if (idx < 0 || idx > 23) continue
    if (rank[st] > rank[cells[idx]]) cells[idx] = st
  }
  return cells.map((c, i) => ({ c, title: `${24 - i} 小时前 ~ ${23 - i} 小时前` }))
}
function uptime(key: string) {
  const rows: [string, St][] = (data.value?.history?.[key] || []).filter((r: any) => r[1] !== 'skip')
  if (!rows.length) return '—'
  const ok = rows.filter((r) => r[1] !== 'fail').length
  return `${((ok / rows.length) * 100).toFixed(ok === rows.length ? 0 : 1)}%`
}

const EV: Record<string, { label: string; cls: string }> = {
  alert: { label: '❌ 告警', cls: 'fail' },
  again: { label: '❌ 仍未恢复', cls: 'fail' },
  recover: { label: '✅ 恢复', cls: 'ok' }
}

async function load() {
  try {
    const res = await getServerMonitor()
    data.value = res.data
    loadErr.value = ''
    if (!res.data?.run_pending) stopFast()
  } catch (e: any) {
    loadErr.value = e?.response?.data?.detail || '加载失败'
  }
}

function stopFast() {
  if (fastTimer) window.clearInterval(fastTimer)
  fastTimer = undefined
  running.value = false
}

async function runNow() {
  running.value = true
  try {
    const res = await runServerMonitor()
    ElMessage.success(res.data?.detail || '已提交')
    data.value = { ...data.value, run_pending: true }
    // 每 5 秒刷新一次，巡检完成（请求文件被取走）后停止，最多等 2 分钟
    const started = Date.now()
    stopFast()
    running.value = true
    fastTimer = window.setInterval(() => {
      if (Date.now() - started > 120000) return stopFast()
      load()
    }, 5000)
  } catch (e: any) {
    running.value = false
    ElMessage.warning(e?.response?.data?.detail || '提交失败')
  }
}

onMounted(() => {
  load()
  timer = window.setInterval(load, 60000)
})
onBeforeUnmount(() => {
  window.clearInterval(timer)
  stopFast()
})
</script>

<template>
  <ContentWrap>
    <ElAlert v-if="loadErr" :title="loadErr" type="error" show-icon :closable="false" class="mb" />
    <div v-if="data && !data.has_data" class="sm-empty">
      还没有巡检数据：监控程序还没安装，或者还没跑过第一次巡检。
    </div>
    <template v-else-if="data">
      <ElAlert
        v-if="data.is_stale"
        type="warning"
        show-icon
        :closable="false"
        class="mb"
        :title="`监控程序已经 ${dur(data.checked_at)} 没有新的巡检结果，可能停了（服务器上看 tail -20 /var/log/xinhuo-monitor.log）`"
      />
      <div class="sm-top">
        <div class="sm-big">
          <div class="sm-dot" :class="overall">{{ overall === 'fail' ? '❌' : overall === 'warn' ? '⚠️' : '✅' }}</div>
          <div>
            <b>{{ headline }}</b>
            <small>
              上次巡检 {{ mdhm(data.checked_at) }}（{{ data.trigger || '定时巡检' }}）· 每 {{ data.interval_minutes }} 分钟一次 · 页面每分钟自动刷新
            </small>
          </div>
        </div>
        <div class="sm-actions">
          <ElButton type="primary" :loading="running || data.run_pending" @click="runNow">
            {{ running || data.run_pending ? '巡检中…（1 分钟内完成）' : '立即巡检' }}
          </ElButton>
          <ElButton @click="load">⟳ 刷新</ElButton>
        </div>
      </div>

      <template v-for="g in groups" :key="g.name">
        <div class="sm-grp">{{ g.name }}</div>
        <div class="sm-cards">
          <div v-for="r in g.items" :key="r.key" class="sm-c" :class="r.status">
            <h4>
              {{ r.name }}<span class="sm-tag">{{ TAG[r.status as St] || r.status }}</span>
            </h4>
            <div class="sm-s">{{ r.summary }}</div>
            <div v-if="r.hint && r.status !== 'ok'" class="sm-hint">排查：{{ r.hint }}</div>
            <template v-if="r.status !== 'skip'">
              <div class="sm-bars">
                <i v-for="(b, i) in bars(r.key)" :key="i" :class="b.c" :title="b.title"></i>
              </div>
              <div class="sm-bl"><span>24 小时前</span><span>现在</span></div>
            </template>
            <div class="sm-m">
              <span>{{ r.status === 'fail' && r.since ? `故障已持续 ${dur(r.since)}` : r.status === 'skip' ? '' : `最近 24 小时可用 ${uptime(r.key)}` }}</span>
              <span>{{ hm(data.checked_at) }} 检查</span>
            </div>
          </div>
        </div>
      </template>

      <div class="sm-grp">最近 7 天告警记录 <span>和企业微信群里收到的一致</span></div>
      <div class="sm-ev">
        <div v-if="!(data.events || []).length" class="sm-ev-empty">最近 7 天没有告警 🎉</div>
        <div v-for="(e, i) in data.events || []" :key="i" class="sm-ev-r">
          <time>{{ mdhm(e.at) }}</time>
          <span class="k" :class="EV[e.kind]?.cls">{{ EV[e.kind]?.label || e.kind }}</span>
          <b>{{ e.name }}</b>
          <span class="t">{{ e.text }}</span>
        </div>
      </div>
    </template>
  </ContentWrap>
</template>

<style scoped>
.mb {
  margin-bottom: 12px;
}
.sm-empty {
  padding: 40px 0;
  text-align: center;
  color: var(--el-text-color-secondary);
}
.sm-top {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  background: var(--el-bg-color);
}
.sm-big {
  display: flex;
  align-items: center;
  gap: 12px;
}
.sm-big b {
  font-size: 20px;
}
.sm-big small {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.sm-dot {
  display: flex;
  width: 44px;
  height: 44px;
  font-size: 22px;
  border-radius: 50%;
  align-items: center;
  justify-content: center;
  flex: none;
}
.sm-dot.ok {
  background: rgba(22, 163, 74, 0.12);
}
.sm-dot.warn {
  background: rgba(217, 119, 6, 0.14);
}
.sm-dot.fail {
  background: rgba(220, 38, 38, 0.12);
}
.sm-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.sm-grp {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin: 18px 0 10px;
  font-size: 15px;
  font-weight: 700;
}
.sm-grp span {
  font-size: 12px;
  font-weight: 400;
  color: var(--el-text-color-secondary);
}
.sm-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.sm-c {
  --st: #67c23a;
  position: relative;
  padding: 0;
  overflow: hidden;
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  background: var(--el-bg-color);
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.sm-c:hover {
  border-color: var(--el-text-color-secondary);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
.sm-c.warn {
  --st: #e6a23c;
  border-color: var(--el-color-warning-light-3);
}
.sm-c.fail {
  --st: #f56c6c;
  border-color: var(--el-color-danger-light-3);
}
.sm-c.skip {
  --st: #909399;
  opacity: 0.78;
}
.sm-c h4 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  padding: 9px 12px;
  font-size: 14px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.sm-tag {
  margin-left: auto;
  padding: 1px 8px;
  font-size: 11px;
  font-weight: 600;
  color: var(--st);
  border-radius: 5px;
  border: 1px solid color-mix(in srgb, var(--st) 30%, transparent);
  background: color-mix(in srgb, var(--st) 12%, transparent);
}
.sm-s {
  min-height: 36px;
  margin: 0;
  padding: 10px 12px 6px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  word-break: break-all;
}
.sm-hint {
  padding: 0 12px 6px;
  font-size: 12px;
  color: #f56c6c;
  word-break: break-all;
}
.sm-c.warn .sm-hint {
  color: #e6a23c;
}
.sm-bars {
  display: flex;
  gap: 2px;
  padding: 0 12px;
}
.sm-bars i {
  flex: 1;
  height: 12px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}
.sm-bars i.ok {
  background: #67c23a;
}
.sm-bars i.warn {
  background: #e6a23c;
}
.sm-bars i.fail {
  background: #f56c6c;
}
.sm-bl {
  display: flex;
  justify-content: space-between;
  padding: 4px 12px 0;
  font-size: 11px;
  color: var(--el-text-color-secondary);
}
.sm-m {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin: 8px 12px 10px;
  padding-top: 7px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  border-top: 1px dashed var(--el-border-color-lighter);
}
.sm-ev {
  padding: 4px 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 12px;
  background: var(--el-bg-color);
}
.sm-ev-empty {
  padding: 14px 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.sm-ev-r {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 12px;
  padding: 9px 0;
  font-size: 13px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.sm-ev-r:last-child {
  border: 0;
}
.sm-ev-r time {
  width: 92px;
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  flex: none;
}
.sm-ev-r .k {
  font-weight: 700;
}
.sm-ev-r .k.fail {
  color: #dc2626;
}
.sm-ev-r .k.ok {
  color: #16a34a;
}
.sm-ev-r .t {
  color: var(--el-text-color-regular);
}
</style>
