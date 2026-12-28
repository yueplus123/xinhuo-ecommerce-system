<script setup lang="ts">
/**
 * 业务+价格（原生 Vue 3 + Element Plus 版，已去除 iframe）
 * 数据来自 GET /api/catalog/library/
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElButton, ElDrawer, ElEmpty, ElInput, ElMessage, ElSkeleton, ElTag } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import api from '@/api/xinhuo/client'
import { byLetter, copyToClipboard, firstLetter, splitLinks } from '../utils/pinyinSort'

defineOptions({ name: 'ProductPlatforms' })

interface PriceItem {
  label: string
  rmb_amount: number
  notice: string
}
interface SkuItem {
  id: number
  name: string
  status: string
  price: number | null
  price_type: string
  price_notice: string
  precaution: string
  warranty: string
  warranty_note: string
  price_items: PriceItem[]
  channels: string[]
  image_urls: string[]
  images: number
}
interface BizItem {
  id: number
  name: string
  status: string
  skus: SkuItem[]
}
interface PlatformItem {
  id: number
  name: string
  status: string
  note: string
  url: string
  tags: string[]
  businesses: BizItem[]
}
interface UsdTier {
  usd_range: string
  rate_percent: number
}

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const platforms = ref<PlatformItem[]>([])
const usdTiers = ref<UsdTier[]>([])
const q = ref('')
const statusFilter = ref<'' | 'on_sale' | 'off_sale' | 'pending_test'>('')
const openSkuIds = ref<Record<number, boolean>>({})
const activePlatformId = ref<number | null>(null)
const drawerOpen = ref(false)
const drawerQuery = ref('')
const previewImg = ref<string | null>(null)
const searchInputRef = ref<InstanceType<typeof ElInput> | null>(null)

const RECENT_KEY = 'xh_lib_recent'
const recentIds = ref<number[]>([])
try {
  recentIds.value = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]') || []
} catch {
  recentIds.value = []
}

const PLACEHOLDER = 100000
const STATUS_LABEL: Record<string, string> = {
  on_sale: '在售',
  off_sale: '禁售',
  pending_test: '待测试'
}
const SYN: string[][] = [
  ['美区', '美国区', '美国'],
  ['港区', '香港区', '香港'],
  ['日区', '日本区', '日本'],
  ['韩区', '韩国区', '韩国', '韩服'],
  ['苹果', 'apple', 'ios', 'icloud'],
  ['id', '账号', 'apple id', '苹果id'],
  ['小火箭', 'shadowrocket'],
  ['谷歌', 'google', 'gmail'],
  ['gpt', 'chatgpt', 'openai'],
  ['tg', 'telegram', '飞机', '电报'],
  ['推特', 'twitter', 'x'],
  ['ins', 'instagram'],
  ['油管', 'youtube'],
  ['奈飞', 'netflix']
]
const WARN_RE = /风险|付不了|失败/
const W_NO = /(不(?:另外|再|提供|予|给|做)?(?:质保|保修|保|包换|包补|包|退款|退|负责)|无法质保|概不)/
const W_OK = /(包换|包补|免费补|补发|补卡|换新|可以找回|找回|退款|保修)/

function expandWord(w: string) {
  for (const grp of SYN) if (grp.includes(w)) return grp
  return [w]
}
const queryWords = computed(() => q.value.trim().toLowerCase().split(/\s+/).filter(Boolean))

function money(n: number) {
  return String(Math.round(Number(n) * 100) / 100)
}
function isUsd(s: SkuItem) {
  return s.price_type === 'usd_proxy'
}
function isRealtime(s: SkuItem) {
  return s.price_type === 'realtime_inquiry'
}
function realItems(s: SkuItem) {
  return (s.price_items || []).filter((i) => Number(i.rmb_amount) < PLACEHOLDER)
}
function skuPrices(s: SkuItem) {
  const it = realItems(s)
  if (it.length) return it.map((i) => Number(i.rmb_amount))
  if (s.price != null && Number(s.price) < PLACEHOLDER) return [Number(s.price)]
  return []
}
function rangeText(nums: number[]) {
  if (!nums.length) return ''
  const lo = Math.min(...nums)
  const hi = Math.max(...nums)
  return lo === hi ? `¥${money(lo)}` : `¥${money(lo)}–${money(hi)}`
}
function onSaleSkus(b: BizItem) {
  return b.skus.filter((s) => s.status !== 'off_sale')
}
function bizOff(b: BizItem) {
  return b.status === 'off_sale' || !onSaleSkus(b).length
}
function bizPrices(b: BizItem) {
  const arr: number[] = []
  for (const s of onSaleSkus(b)) if (!isRealtime(s)) arr.push(...skuPrices(s))
  return arr
}

function priceDisplay(s: SkuItem): { text: string; kind: 'num' | 'text' | 'empty' } {
  if (isRealtime(s)) return { text: '实时价格 请咨询', kind: 'text' }
  const pr = skuPrices(s)
  if (pr.length) return { text: rangeText(pr), kind: 'num' }
  if (s.price_notice) {
    const t = s.price_notice.length > 26 ? s.price_notice.slice(0, 26) + '…' : s.price_notice
    return { text: t, kind: 'text' }
  }
  if (isUsd(s)) return { text: '按美金代付收费', kind: 'text' }
  return { text: '价格未填', kind: 'empty' }
}

function showTierTable(s: SkuItem) {
  if (isRealtime(s)) return false
  const items = realItems(s)
  return items.length > 1 || (items.length === 1 && !!(items[0].label || items[0].notice))
}

function warrantyLines(note: string) {
  return String(note || '')
    .split(/[；;\n]+/)
    .map((t) => t.trim().replace(/[。.]$/, ''))
    .filter(Boolean)
    .map((text) => {
      const kind: 'no' | 'ok' | 'tx' = W_NO.test(text) ? 'no' : W_OK.test(text) ? 'ok' : 'tx'
      return { text, kind }
    })
}

function missingFields(s: SkuItem) {
  const miss: string[] = []
  if (!s.price_notice && !skuPrices(s).length && !isUsd(s) && !isRealtime(s)) miss.push('价格')
  if (!s.warranty) miss.push('质保')
  if (!(s.precaution || '').trim()) miss.push('注意事项')
  if (!s.images) miss.push('会员截图')
  if (!s.channels.length) miss.push('收款渠道')
  return miss
}

function skuMatches(p: PlatformItem, b: BizItem, s: SkuItem, ws: string[]) {
  if (
    statusFilter.value &&
    s.status !== statusFilter.value &&
    !(statusFilter.value === 'off_sale' && (p.status === 'off_sale' || b.status === 'off_sale'))
  ) {
    return false
  }
  if (!ws.length) return true
  const hay = [p.name, p.note, p.tags.join(' '), b.name, s.name, s.price_notice, s.precaution, s.channels.join(' ')]
    .join(' ')
    .toLowerCase()
  return ws.every((w) => expandWord(w).some((v) => hay.includes(v)))
}

const statusCounts = computed(() => {
  const c = { all: 0, on_sale: 0, off_sale: 0, pending_test: 0 }
  for (const p of platforms.value) {
    for (const b of p.businesses) {
      for (const s of b.skus) {
        c.all++
        if (s.status in c) c[s.status as keyof typeof c]++
      }
    }
  }
  return c
})

const filteredPlatforms = computed(() => {
  const ws = queryWords.value
  const out: PlatformItem[] = []
  for (const p of platforms.value) {
    const bizList: BizItem[] = []
    for (const b of p.businesses) {
      const skus = b.skus.filter((s) => skuMatches(p, b, s, ws))
      if (skus.length) bizList.push({ ...b, skus })
    }
    if (bizList.length) out.push({ ...p, businesses: bizList })
  }
  return out
})

const totalVisibleSkus = computed(() =>
  filteredPlatforms.value.reduce((acc, p) => acc + p.businesses.reduce((a, b) => a + b.skus.length, 0), 0)
)

const groupedNav = computed(() => {
  const groups: Array<{ letter: string; items: PlatformItem[] }> = []
  let cur: { letter: string; items: PlatformItem[] } | null = null
  for (const p of filteredPlatforms.value) {
    const l = firstLetter(p.name)
    if (!cur || cur.letter !== l) {
      cur = { letter: l, items: [] }
      groups.push(cur)
    }
    cur.items.push(p)
  }
  return groups
})

const recentPlatforms = computed(() => {
  if (q.value.trim()) return []
  const map = new Map(filteredPlatforms.value.map((p) => [p.id, p]))
  return recentIds.value.map((id) => map.get(id)).filter((x): x is PlatformItem => !!x)
})

const drawerFilteredGroups = computed(() => {
  const kw = drawerQuery.value.trim().toLowerCase()
  if (!kw) return groupedNav.value
  return groupedNav.value
    .map((g) => ({
      letter: g.letter,
      items: g.items.filter((p) => p.name.toLowerCase().includes(kw))
    }))
    .filter((g) => g.items.length)
})

function quoteText(b: BizItem, s: SkuItem) {
  const it = realItems(s)
  let out = `${b.name} · ${s.name}`
  if (isRealtime(s)) out += '：实时价格 请咨询'
  else if (it.length > 1)
    out += '\n' + it.map((t) => `${t.label ? t.label + '：' : ''}¥${money(t.rmb_amount)}${t.notice ? `（${t.notice}）` : ''}`).join('\n')
  else if (skuPrices(s).length) out += `：¥${money(skuPrices(s)[0])}`
  if (s.price_notice) out += `\n${s.price_notice}`
  if (isUsd(s) && usdTiers.value.length)
    out += '\n按美金代付收费：' + usdTiers.value.map((t) => `${t.usd_range} ${money(t.rate_percent)}%`).join('，')
  return out
}

function waysText(p: PlatformItem) {
  const ws = p.businesses.filter((b) => !bizOff(b))
  const body = ws
    .map((b, i) => {
      const r = rangeText(bizPrices(b))
      const o = onSaleSkus(b)
      const rt = o.some(isRealtime)
      const priceStr = r || (o[0] && o[0].price_notice) || (rt ? '实时价格 请咨询' : '')
      return `${i + 1}. ${b.name}（${o.map((k) => k.name).join(' / ')}）${priceStr ? '：' + priceStr : ''}`
    })
    .join('\n')
  return `${p.name} 目前有这几种方式：\n${body}\n\n你看想要哪一种，我给你详细说～`
}

function priceListText(p: PlatformItem) {
  const body = p.businesses
    .map((b) => onSaleSkus(b).map((s) => quoteText(b, s)).join('\n'))
    .filter(Boolean)
    .join('\n\n')
  return `${p.name} 价格表\n${body}`
}

function exportBiz() {
  const ws = queryWords.value
  const lines: string[] = []
  for (const p of platforms.value) {
    if (p.status !== 'on_sale') continue
    for (const b of p.businesses) {
      if (b.status === 'on_sale' && b.skus.some((s) => skuMatches(p, b, s, ws))) {
        lines.push(`${(p.name || '').trim()}----${(b.name || '').trim()}`)
      }
    }
  }
  const body = lines.join('\n') + (lines.length ? '\n' : '')
  try {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([body], { type: 'text/plain;charset=utf-8' }))
    a.download = '薪火business.txt'
    document.body.appendChild(a)
    a.click()
    a.remove()
    ElMessage.success(`已导出 ${lines.length} 个在售业务`)
  } catch {
    copyToClipboard(body, `已复制 ${lines.length} 个在售业务`)
  }
}

function rememberPlatform(id: number) {
  recentIds.value = [id, ...recentIds.value.filter((x) => x !== id)].slice(0, 5)
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify(recentIds.value))
  } catch {
    /* ignore */
  }
}

function jumpToPlatform(id: number, smooth = true) {
  activePlatformId.value = id
  rememberPlatform(id)
  drawerOpen.value = false
  nextTick(() => {
    const el = document.getElementById(`plat-${id}`)
    if (el) el.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' })
  })
}

function toggleSku(id: number) {
  openSkuIds.value[id] = !openSkuIds.value[id]
}

function goTutorial(platformId: number) {
  router.push({ path: '/knowledge', query: { p: String(platformId), k: 'tutorial' } })
}

function onKeydown(e: KeyboardEvent) {
  const tag = (document.activeElement as HTMLElement | null)?.tagName
  if (e.key === '/' && tag !== 'INPUT' && tag !== 'TEXTAREA') {
    e.preventDefault()
    searchInputRef.value?.focus()
  } else if (e.key === 'Escape') {
    if (previewImg.value) previewImg.value = null
    else if (drawerOpen.value) drawerOpen.value = false
    else if (q.value) q.value = ''
  }
}

async function load() {
  loading.value = true
  try {
    const { data } = await api.get('/catalog/library/')
    const list: PlatformItem[] = (Array.isArray(data) ? data : data?.platforms || []).map((p: any) => ({
      ...p,
      tags: p.tags || [],
      businesses: (p.businesses || []).map((b: any) => ({
        ...b,
        skus: (b.skus || []).map((s: any) => {
          const urls = Array.from(new Set((s.image_urls || []) as string[]))
          return { ...s, channels: s.channels || [], image_urls: urls, images: urls.length }
        })
      }))
    }))
    list.sort((a, b) => byLetter(a.name, b.name))
    platforms.value = list
    usdTiers.value = data?.usd_proxy_tiers || []
    if (list.length) activePlatformId.value = list[0].id

    const rawId = Array.isArray(route.params.platformId) ? route.params.platformId[0] : route.params.platformId
    if (rawId && /^\d+$/.test(String(rawId))) {
      jumpToPlatform(Number(rawId), false)
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  load()
  window.addEventListener('keydown', onKeydown)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <ContentWrap title="业务+价格">
    <div class="lib-bar">
      <ElInput
        ref="searchInputRef"
        v-model="q"
        clearable
        placeholder="搜平台、业务、档位、别名… 例如：gpt plus、tg、苹果（按 / 聚焦）"
        class="lib-search"
      />
      <div class="lib-seg">
        <button
          v-for="tab in [
            { k: '', l: '全部', n: statusCounts.all },
            { k: 'on_sale', l: '在售', n: statusCounts.on_sale },
            { k: 'off_sale', l: '禁售', n: statusCounts.off_sale },
            { k: 'pending_test', l: '待测试', n: statusCounts.pending_test }
          ]"
          :key="tab.k"
          type="button"
          class="seg-btn"
          :class="{ on: statusFilter === tab.k }"
          @click="statusFilter = tab.k as any"
        >
          {{ tab.l }} <b>{{ tab.n }}</b>
        </button>
      </div>
      <ElButton @click="exportBiz">一键导出业务</ElButton>
    </div>

    <div v-if="q.trim() || statusFilter" class="lib-sum">
      找到 {{ filteredPlatforms.length }} 个平台、{{ totalVisibleSkus }} 个档位
    </div>

    <ElSkeleton v-if="loading" :rows="8" animated />

    <ElEmpty v-else-if="!filteredPlatforms.length" description="没找到匹配的平台或档位，换个词试试吧" />

    <div v-else class="lib-layout">
      <!-- 左侧平台目录 -->
      <aside class="lib-side">
        <template v-if="recentPlatforms.length">
          <div class="side-h">常用</div>
          <button
            v-for="p in recentPlatforms"
            :key="'r-' + p.id"
            type="button"
            class="side-btn"
            :class="{ on: activePlatformId === p.id, off: p.status === 'off_sale' }"
            @click="jumpToPlatform(p.id)"
          >
            <span>{{ p.name }}</span>
            <i>{{ p.businesses.length }}</i>
          </button>
          <div class="side-sep"></div>
        </template>

        <div class="side-h">全部平台 {{ filteredPlatforms.length }}</div>
        <template v-for="g in groupedNav" :key="g.letter">
          <div class="side-lt">{{ g.letter }}</div>
          <button
            v-for="p in g.items"
            :key="p.id"
            type="button"
            class="side-btn"
            :class="{ on: activePlatformId === p.id, off: p.status === 'off_sale' }"
            @click="jumpToPlatform(p.id)"
          >
            <span>{{ p.name }}</span>
            <i>{{ p.businesses.length }}</i>
          </button>
        </template>
      </aside>

      <!-- 右侧平台列表 -->
      <div class="lib-main">
        <section
          v-for="p in filteredPlatforms"
          :id="'plat-' + p.id"
          :key="p.id"
          class="pcard"
          :class="{ offp: p.status === 'off_sale' }"
        >
          <div class="pcard-head">
            <div class="pcard-title">
              <span class="pn">{{ p.name }}</span>
              <ElTag v-if="p.status === 'off_sale'" type="danger" size="small">禁售</ElTag>
              <ElTag v-else-if="p.status === 'pending_test'" type="warning" size="small">待测试</ElTag>
              <a
                v-if="p.url"
                :href="p.url"
                target="_blank"
                rel="noopener"
                class="purl"
              >
                {{ p.url.replace(/^https?:\/\//, '').replace(/\/$/, '') }}
              </a>
              <span class="pcnt">{{ p.businesses.length }} 个业务</span>
            </div>
            <div class="pcard-acts">
              <ElButton v-if="p.url" size="small" @click="copyToClipboard(p.url, '已复制官网链接')">复制官网</ElButton>
              <ElButton size="small" @click="copyToClipboard(waysText(p), '已复制方式给客户')">复制方式给客户</ElButton>
              <ElButton size="small" @click="copyToClipboard(priceListText(p), '已复制价格表')">复制价格表</ElButton>
            </div>
          </div>

          <div v-if="p.status === 'off_sale' || p.note" class="pnote" :class="{ warn: p.status === 'off_sale' || WARN_RE.test(p.note || '') }">
            <span v-if="p.status === 'off_sale'">平台禁售。</span>
            <template v-if="p.note">
              备注：
              <template v-for="(seg, idx) in splitLinks(p.note)" :key="idx">
                <a v-if="seg.type === 'link'" :href="seg.value" target="_blank" rel="noopener">{{ seg.value }}</a>
                <span v-else>{{ seg.value }}</span>
              </template>
            </template>
          </div>

          <div v-for="b in p.businesses" :key="b.id" class="bgrp" :class="{ off: bizOff(b) }">
            <template v-for="(s, si) in b.skus" :key="s.id">
              <div
                class="sku-row"
                :class="{
                  open: !!openSkuIds[s.id],
                  off: s.status === 'off_sale' || b.status === 'off_sale' || p.status === 'off_sale',
                  cont: si > 0
                }"
                @click="toggleSku(s.id)"
              >
                <div class="col-biz">{{ si === 0 ? b.name : '' }}</div>
                <div class="col-sku">
                  <span class="arrow">{{ openSkuIds[s.id] ? '▾' : '▸' }}</span>
                  <span class="sku-name">{{ s.name }}</span>
                  <ElTag v-if="s.precaution" type="warning" size="small" effect="plain">⚠ 注意</ElTag>
                  <ElTag v-if="s.status !== 'on_sale'" type="info" size="small" effect="plain">
                    {{ STATUS_LABEL[s.status] || s.status }}
                  </ElTag>
                </div>
                <div class="col-pr" :class="priceDisplay(s).kind">{{ priceDisplay(s).text }}</div>
              </div>

              <!-- 展开详情 -->
              <div v-if="openSkuIds[s.id]" class="sku-detail">
                <div class="dg">
                  <div class="dg-left">
                    <div v-if="(s.precaution || '').trim()" class="blk">
                      <div class="blk-k">注意事项</div>
                      <div class="pre-box">
                        <template v-for="(seg, idx) in splitLinks(s.precaution.replace(/\t/g, '\n').trim())" :key="idx">
                          <a v-if="seg.type === 'link'" :href="seg.value" target="_blank" rel="noopener">{{ seg.value }}</a>
                          <span v-else>{{ seg.value }}</span>
                        </template>
                      </div>
                    </div>

                    <div v-if="showTierTable(s) || isUsd(s)" class="blk">
                      <div class="blk-k">价格表</div>
                      <div v-if="showTierTable(s)" class="tiers-wrap">
                        <table class="tiers">
                          <thead>
                            <tr>
                              <th>档位</th>
                              <th>价格</th>
                              <th>说明</th>
                            </tr>
                          </thead>
                          <tbody>
                            <tr v-for="(t, ti) in realItems(s)" :key="ti">
                              <td>{{ t.label || '—' }}</td>
                              <td class="p mono">¥{{ money(t.rmb_amount) }}</td>
                              <td>{{ t.notice || '—' }}</td>
                            </tr>
                          </tbody>
                        </table>
                      </div>
                      <template v-if="isUsd(s)">
                        <div v-if="usdTiers.length" class="tiers-wrap" style="margin-top: 6px">
                          <table class="tiers">
                            <thead>
                              <tr>
                                <th>美金区间</th>
                                <th>费率</th>
                              </tr>
                            </thead>
                            <tbody>
                              <tr v-for="(t, ti) in usdTiers" :key="ti">
                                <td>{{ t.usd_range }}</td>
                                <td class="p mono">{{ money(t.rate_percent) }}%</td>
                              </tr>
                            </tbody>
                          </table>
                        </div>
                        <div v-else class="muted-txt">美金代付价格表还没设置</div>
                      </template>
                    </div>

                    <div v-if="s.price_notice && (s.price_notice.length > 26 || skuPrices(s).length)" class="blk">
                      <div class="blk-k">价格说明</div>
                      <div class="plain-txt">
                        <template v-for="(seg, idx) in splitLinks(s.price_notice)" :key="idx">
                          <a v-if="seg.type === 'link'" :href="seg.value" target="_blank" rel="noopener">{{ seg.value }}</a>
                          <span v-else>{{ seg.value }}</span>
                        </template>
                      </div>
                    </div>

                    <div class="blk">
                      <div class="blk-k">收款渠道</div>
                      <div v-if="s.channels.length" class="ch-list">
                        <ElTag v-for="c in s.channels" :key="c" size="small" effect="plain">{{ c }}</ElTag>
                      </div>
                      <span v-else class="muted-txt">未设置</span>
                    </div>

                    <div v-if="s.image_urls.length" class="blk">
                      <div class="blk-k">图片（会员截图）</div>
                      <div class="shots">
                        <button
                          v-for="(u, ui) in s.image_urls"
                          :key="ui"
                          type="button"
                          class="shot-btn"
                          @click="previewImg = u"
                        >
                          <img :src="u" alt="会员截图" loading="lazy" />
                        </button>
                      </div>
                    </div>

                    <div class="detail-acts">
                      <ElButton size="small" type="primary" plain @click="goTutorial(p.id)">去看对应的教程</ElButton>
                    </div>
                  </div>

                  <div class="dg-right">
                    <div class="blk">
                      <div class="blk-k">质保条件</div>
                      <div
                        class="wty-card"
                        :class="{
                          empty: !(s.warranty || '').trim(),
                          none: (s.warranty || '').trim() === '不质保'
                        }"
                      >
                        <div class="wty-badge">{{ (s.warranty || '').trim() || '未填写' }}</div>
                        <ul v-if="warrantyLines(s.warranty_note).length" class="wty-ul">
                          <li v-for="(wl, wi) in warrantyLines(s.warranty_note)" :key="wi" :class="wl.kind">
                            <span class="wty-m">{{ wl.kind === 'ok' ? '✓' : wl.kind === 'no' ? '✕' : '•' }}</span>
                            <span>{{ wl.text }}</span>
                          </li>
                        </ul>
                      </div>
                    </div>
                    <div v-if="missingFields(s).length" class="miss-txt">
                      这个档位还没填：{{ missingFields(s).join('、') }}
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </section>
      </div>
    </div>

    <!-- 手机端浮动平台跳转按钮 -->
    <button type="button" class="mob-fab" @click="drawerOpen = true">☰ 平台</button>

    <ElDrawer v-model="drawerOpen" direction="btt" title="跳到平台" size="70%">
      <ElInput v-model="drawerQuery" clearable placeholder="输入平台名…" style="margin-bottom: 12px" />
      <div class="drawer-list">
        <template v-for="g in drawerFilteredGroups" :key="g.letter">
          <div class="drawer-lt">{{ g.letter }}</div>
          <div class="drawer-ps">
            <ElButton v-for="p in g.items" :key="p.id" size="small" @click="jumpToPlatform(p.id)">
              {{ p.name }}
            </ElButton>
          </div>
        </template>
      </div>
    </ElDrawer>

    <!-- 截图放大预览 -->
    <div v-if="previewImg" class="lightbox" @click="previewImg = null">
      <img :src="previewImg" alt="截图预览" />
    </div>
  </ContentWrap>
</template>

<style scoped>
.mono {
  font-family: ui-monospace, 'JetBrains Mono', Menlo, Consolas, monospace;
  font-variant-numeric: tabular-nums;
}
.lib-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.lib-search {
  flex: 1 1 280px;
}
.lib-seg {
  display: inline-flex;
  padding: 3px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}
.seg-btn {
  height: 30px;
  padding: 0 11px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
}
.seg-btn b {
  margin-left: 3px;
  font-weight: 600;
}
.seg-btn.on {
  background: var(--el-color-primary);
  color: #fff;
}
.lib-sum {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin: -4px 0 10px;
}

.lib-layout {
  display: grid;
  grid-template-columns: 196px minmax(0, 1fr);
  gap: 14px;
  align-items: start;
}
.lib-side {
  position: sticky;
  top: 12px;
  max-height: calc(100vh - 180px);
  overflow-y: auto;
  padding: 8px 6px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}
.side-h {
  font-size: 12px;
  font-weight: 700;
  color: var(--el-text-color-regular);
  padding: 4px 10px;
}
.side-lt {
  font-size: 12px;
  font-weight: 700;
  color: var(--el-text-color-secondary);
  padding: 6px 10px 2px;
}
.side-sep {
  border-top: 1px solid var(--el-border-color-lighter);
  margin: 6px 4px;
}
.side-btn {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 5px 10px;
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  text-align: left;
}
.side-btn span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.side-btn i {
  font-style: normal;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.side-btn:hover {
  background: var(--el-fill-color-light);
}
.side-btn.on {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  font-weight: 600;
}
.side-btn.on i {
  color: var(--el-color-primary);
}
.side-btn.off span {
  text-decoration: line-through;
  color: var(--el-text-color-placeholder);
}

.lib-main {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
}
.pcard {
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  scroll-margin-top: 12px;
}
.pcard-head {
  position: sticky;
  top: 0;
  z-index: 4;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 14px;
  background: var(--el-color-primary-light-9);
  border-bottom: 1px solid var(--el-color-primary-light-7);
  border-radius: 7.5px 7.5px 0 0;
}
.pcard-title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-width: 0;
}
.pn {
  font-size: 16px;
  font-weight: 800;
  color: var(--el-text-color-primary);
}
.purl {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-color-primary);
  text-decoration: none;
  max-width: 240px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.purl:hover {
  text-decoration: underline;
}
.pcnt {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.pcard-acts {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.pnote {
  padding: 8px 14px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.pnote.warn {
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning-dark-2);
}

.bgrp {
  border-top: 3px solid var(--el-fill-color-light);
}
.bgrp:first-of-type {
  border-top: none;
}
.sku-row {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr) minmax(110px, auto);
  align-items: center;
  cursor: pointer;
  border-bottom: 1px dashed var(--el-border-color-lighter);
  transition: background 0.12s ease;
}
.sku-row:last-child {
  border-bottom: none;
}
.sku-row:hover,
.sku-row.open {
  background: var(--el-color-primary-light-9);
}
.sku-row > div {
  padding: 10px 14px;
  min-width: 0;
}
.col-biz {
  font-weight: 700;
  color: var(--el-text-color-primary);
}
.col-sku {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}
.arrow {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.sku-row.open .arrow {
  color: var(--el-color-primary);
}
.col-pr {
  text-align: right;
  white-space: nowrap;
}
.col-pr.num {
  font-family: ui-monospace, Menlo, Consolas, monospace;
  font-weight: 800;
  font-size: 16px;
  color: var(--xh-price-color, #d9381e);
}
.col-pr.text {
  font-size: 13px;
  font-weight: 700;
  color: var(--el-color-primary);
  white-space: normal;
}
.col-pr.empty {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}
.sku-row.off .col-biz,
.sku-row.off .sku-name {
  text-decoration: line-through;
  color: var(--el-text-color-placeholder);
}
.sku-row.off .col-pr {
  color: var(--el-text-color-placeholder);
}

.sku-detail {
  padding: 12px 14px 14px 194px;
  background: var(--el-fill-color-lighter);
  border-bottom: 1px solid var(--el-border-color-lighter);
  font-size: 13px;
}
.dg {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(240px, 280px);
  gap: 16px;
}
.dg > div {
  min-width: 0;
}
.blk {
  margin-bottom: 10px;
}
.blk:last-child {
  margin-bottom: 0;
}
.blk-k {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 4px;
}
.pre-box {
  padding: 8px 10px;
  border-radius: 6px;
  background: var(--el-color-warning-light-9);
  color: var(--el-color-warning-dark-2);
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.6;
}
.plain-txt {
  white-space: pre-wrap;
  word-break: break-word;
  color: var(--el-text-color-regular);
  line-height: 1.6;
}
.muted-txt {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}
.ch-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.tiers-wrap {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-lighter);
}
.tiers {
  width: 100%;
  border-collapse: collapse;
  background: var(--el-bg-color);
  font-size: 13px;
}
.tiers th {
  text-align: left;
  font-weight: 500;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 6px 10px;
  background: var(--el-fill-color-light);
  white-space: nowrap;
}
.tiers td {
  padding: 6px 10px;
  border-top: 1px solid var(--el-border-color-lighter);
  vertical-align: top;
  word-break: break-word;
}
.tiers td.p {
  color: var(--xh-price-color, #d9381e);
  font-weight: 800;
  white-space: nowrap;
}
.shots {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.shot-btn {
  width: 108px;
  height: 70px;
  padding: 0;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  overflow: hidden;
  cursor: zoom-in;
  background: var(--el-fill-color-light);
}
.shot-btn img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.detail-acts {
  margin-top: 8px;
}
.wty-card {
  padding: 10px 12px;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-color-primary-light-5);
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.wty-card.none {
  border-color: var(--el-color-danger-light-5);
}
.wty-card.empty {
  border: 1.5px dashed var(--el-border-color);
  background: transparent;
}
.wty-badge {
  display: inline-flex;
  align-self: flex-start;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 700;
  background: var(--el-color-primary);
  color: #fff;
}
.wty-card.none .wty-badge {
  background: var(--el-text-color-secondary);
}
.wty-card.empty .wty-badge {
  background: transparent;
  color: var(--el-text-color-placeholder);
  padding: 0;
  font-weight: 500;
}
.wty-ul {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.wty-ul li {
  display: flex;
  gap: 6px;
  font-size: 12px;
  line-height: 1.55;
}
.wty-m {
  font-weight: 700;
  flex: none;
}
.wty-ul li.ok .wty-m {
  color: var(--el-color-success);
}
.wty-ul li.no .wty-m {
  color: var(--el-color-danger);
}
.miss-txt {
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.mob-fab {
  display: none;
  position: fixed;
  right: 16px;
  bottom: 24px;
  z-index: 30;
  height: 44px;
  padding: 0 18px;
  border: none;
  border-radius: 999px;
  background: var(--el-color-primary);
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  box-shadow: 0 4px 14px rgba(64, 158, 255, 0.35);
  cursor: pointer;
}
.drawer-lt {
  font-size: 12px;
  font-weight: 700;
  color: var(--el-text-color-secondary);
  margin: 10px 0 6px;
}
.drawer-ps {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.lightbox {
  position: fixed;
  inset: 0;
  z-index: 2000;
  background: rgba(0, 0, 0, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  cursor: zoom-out;
}
.lightbox img {
  max-width: 100%;
  max-height: 100%;
  border-radius: 8px;
}

@media (max-width: 1120px) {
  .sku-detail {
    padding: 12px 14px;
  }
  .dg {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}
@media (max-width: 900px) {
  .lib-layout {
    grid-template-columns: 1fr;
  }
  .lib-side {
    display: none;
  }
  .mob-fab {
    display: inline-flex;
    align-items: center;
  }
  .sku-row {
    grid-template-columns: 130px minmax(0, 1fr) minmax(90px, auto);
  }
}
@media (max-width: 640px) {
  .sku-row {
    grid-template-columns: minmax(0, 1fr) auto;
    grid-template-areas:
      'biz pr'
      'sku pr';
    padding: 6px 0;
  }
  .sku-row > div {
    padding: 2px 12px;
  }
  .col-biz {
    grid-area: biz;
  }
  .col-sku {
    grid-area: sku;
    font-size: 13px;
  }
  .col-pr {
    grid-area: pr;
    align-self: center;
  }
  .sku-row.cont {
    grid-template-areas: 'sku pr';
  }
  .sku-row.cont .col-biz {
    display: none;
  }
}
</style>
