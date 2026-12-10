<script setup lang="ts">
// 薪火工具箱 → 货源：各家发卡网的商品比价（店铺名 / 商品名 / 价格 / 支付方式 / 店铺链接）
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getSupply, getSupplyShop, refreshSupplyShop, type SupplyResp, type SupplyRow } from '@/api/xinhuo/infoPages'

const q = ref('')
const onlyPay = ref(true)
const onlyIn = ref(true)
const onlyChg = ref(false)
const shop = ref('')
const asc = ref(true)
const data = ref<SupplyResp | null>(null)
const loading = ref(false)
const err = ref('')
const refreshing = ref(false)
let seq = 0
let debounce: number | undefined
let poll: number | undefined

const PAY: Record<string, string> = { ali: '支付宝', wx: '微信', usdt: 'USDT', other: '其他' }
const shopMap = computed(() => Object.fromEntries((data.value?.shops || []).map((s) => [s.id, s])))
const minPrice = computed(() => {
  const ps = (data.value?.rows || []).filter((r) => r.stock !== 'out' && r.can_pay && r.price !== null).map((r) => r.price as number)
  return ps.length ? Math.min(...ps) : null
})
const updated = computed(() => (data.value?.updated_at ? data.value.updated_at.replace('T', ' ').slice(5, 16) : '还没抓取过'))
const failed = computed(() => (data.value?.shops || []).filter((s) => s.last_error))
const words = computed(() => q.value.trim().toLowerCase().split(/\s+/).filter(Boolean))

async function load() {
  const my = ++seq
  loading.value = true
  err.value = ''
  try {
    const { data: d } = await getSupply({
      q: q.value.trim(),
      only_pay: onlyPay.value ? '1' : '0',
      only_in: onlyIn.value ? '1' : '0',
      only_chg: onlyChg.value ? '1' : '0',
      shop: shop.value,
      sort: asc.value ? 'asc' : 'desc'
    })
    if (my === seq) data.value = d
  } catch (e) {
    if (my === seq) err.value = (e as Error).message || '加载失败'
  } finally {
    if (my === seq) loading.value = false
  }
}
watch(q, () => {
  clearTimeout(debounce)
  debounce = window.setTimeout(load, 250)
})
watch([onlyPay, onlyIn, onlyChg, shop, asc], load)
onMounted(load)
onBeforeUnmount(() => {
  clearTimeout(debounce)
  clearTimeout(poll)
})

async function refreshShop() {
  if (!shop.value) return
  const id = Number(shop.value)
  refreshing.value = true
  try {
    await refreshSupplyShop(id)
    ElMessage.success('开始重新抓取这一家，完成后自动刷新')
    const wait = async (n: number) => {
      const { data: s } = await getSupplyShop(id)
      if (s.running && n < 40) {
        poll = window.setTimeout(() => wait(n + 1), 3000)
        return
      }
      refreshing.value = false
      if (s.shop.last_error) ElMessage.error(`抓取失败：${s.shop.last_error}`)
      else ElMessage.success('已更新')
      load()
    }
    poll = window.setTimeout(() => wait(0), 2500)
  } catch (e) {
    refreshing.value = false
    ElMessage.error((e as Error).message || '操作失败')
  }
}

function esc(t: string) {
  return t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c] as string)
}
function hl(t: string) {
  let h = esc(t || '')
  for (const w of words.value) {
    h = h.replace(new RegExp(`(${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'ig'), '<mark>$1</mark>')
  }
  return h
}
const money = (v: number | null) => (v === null ? '—' : `¥${Number(v.toFixed(2))}`)
function chgText(r: SupplyRow) {
  if (r.change === 'new') return ['new', '● 新上架']
  if (r.change === 'restock') return ['new', '● 今日补货']
  if (r.change === 'dn') return ['dn', `↓ 昨 ${money(r.prev_price)}`]
  if (r.change === 'up') return ['up', `↑ 昨 ${money(r.prev_price)}`]
  return null
}
</script>

<template>
  <div class="sp">
    <div class="bar">
      <input v-model="q" class="search" placeholder="搜商品或店铺，例如：美区、gpt、谷歌、小火箭…" />
      <label class="tg" :class="{ on: onlyPay }"><input v-model="onlyPay" type="checkbox" />只看能付款（支付宝/微信）</label>
      <label class="tg" :class="{ on: onlyIn }"><input v-model="onlyIn" type="checkbox" />只看有货</label>
      <label class="tg" :class="{ on: onlyChg }"><input v-model="onlyChg" type="checkbox" />今日变化</label>
      <select v-model="shop" class="tg">
        <option value="">全部店铺</option>
        <option v-for="s in data?.shops || []" :key="s.id" :value="String(s.id)">{{ s.name }}</option>
      </select>
      <button v-if="shop" class="tg btn" :disabled="refreshing" @click="refreshShop">{{ refreshing ? '抓取中…' : '立即刷新这家' }}</button>
    </div>
    <div class="meta">
      <span>每天 07:00 自动抓取 · 上次 <b>{{ updated }}</b></span>
      <span>{{ data?.shops.length || 0 }} 家店铺 · <b>{{ data?.total || 0 }}</b> 个商品</span>
      <span v-if="data && (words.length || shop || onlyChg)">找到 {{ data.count }} 个{{ data.truncated ? `，只显示前 ${data.rows.length} 个` : '' }}</span>
      <span v-if="failed.length" class="warn">⚠ {{ failed.map((s) => s.name).join('、') }} 上次抓取失败，数据可能不是最新</span>
    </div>
    <div class="box" :class="{ dim: loading }">
      <table>
        <thead>
          <tr>
            <th class="c-shop">店铺名</th>
            <th>商品名</th>
            <th class="c-price sort" @click="asc = !asc">价格 {{ asc ? '↑' : '↓' }}</th>
            <th class="c-pay">支付方式</th>
            <th class="c-go">店铺链接</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in data?.rows || []" :key="r.id" :class="{ oos: r.stock === 'out', nopay: !r.can_pay }">
            <td class="c-shop">
              <div class="shop"><b v-html="hl(shopMap[r.shop]?.name || '')"></b><small>{{ shopMap[r.shop]?.domain }}</small></div>
            </td>
            <td class="c-name">
              <span v-html="hl(r.name)"></span>
              <span v-if="r.stock === 'in'" class="st in">有货{{ r.qty ? ` ${r.qty}` : '' }}</span>
              <span v-else-if="r.stock === 'low'" class="st low">库存紧张{{ r.qty ? ` ${r.qty}` : '' }}</span>
              <span v-else class="st out">缺货</span>
              <span v-if="chgText(r)" class="chg" :class="chgText(r)![0]">{{ chgText(r)![1] }}</span>
            </td>
            <td class="c-price">
              <span class="price">{{ money(r.price) }}</span>
              <span v-if="r.price !== null && r.price === minPrice && r.stock !== 'out' && r.can_pay" class="best">最低</span>
            </td>
            <td class="c-pay">
              <span v-for="p in r.pays" :key="p" class="pay" :class="p">{{ PAY[p] || p }}</span>
            </td>
            <td class="c-go">
              <a v-if="r.url && r.stock !== 'out'" class="go" :href="r.url" target="_blank" rel="noopener noreferrer">去购买 ↗</a>
              <a v-else-if="r.url" class="go dis" :href="r.url" target="_blank" rel="noopener noreferrer">缺货</a>
              <span v-else class="go dis">缺货</span>
            </td>
          </tr>
          <tr v-if="data && !data.rows.length">
            <td colspan="5" class="empty">
              {{ data.total ? '没找到，试试换个词，或关掉「只看能付款」「只看有货」' : '还没有货源数据：请先在管理后台「资源池 → 发卡网」添加发卡网' }}
            </td>
          </tr>
          <tr v-if="err">
            <td colspan="5" class="empty">{{ err }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.sp { display: flex; flex-direction: column; height: calc(100vh - 190px); min-height: 420px; padding-top: 12px; }
.bar { flex: none; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
.search { flex: 1 1 320px; height: 40px; border: 2px solid var(--el-border-color); border-radius: 8px; padding: 0 12px; font-size: 14px; outline: none; background: var(--el-bg-color); color: var(--el-text-color-primary); }
.search:focus { border-color: #00704a; }
.tg { height: 40px; display: inline-flex; align-items: center; gap: 6px; padding: 0 10px; border: 1px solid var(--el-border-color-lighter); border-radius: 8px; background: var(--el-bg-color); font-size: 13px; color: var(--el-text-color-regular); cursor: pointer; user-select: none; }
.tg input { accent-color: #00704a; width: 15px; height: 15px; }
.tg.on { border-color: #00704a; color: #00704a; background: #e6f2ec; }
.tg.btn:disabled { opacity: 0.6; cursor: default; }
.meta { flex: none; font-size: 12px; color: var(--el-text-color-secondary); margin: 0 2px 8px; display: flex; gap: 12px; flex-wrap: wrap; }
.meta b { color: var(--el-text-color-regular); }
.meta .warn { color: #b88230; }
.box { flex: 1; min-height: 0; border: 1px solid var(--el-border-color-lighter); border-radius: 10px; overflow: auto; transition: opacity 0.15s; }
.box.dim { opacity: 0.6; }
table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 14px; }
thead th { position: sticky; top: 0; z-index: 2; background: #1e3932; color: #fff; font-weight: 600; font-size: 13px; text-align: left; padding: 10px 12px; white-space: nowrap; }
thead th.sort { cursor: pointer; }
tbody td { padding: 10px 12px; border-bottom: 1px solid var(--el-border-color-lighter); vertical-align: middle; }
tbody tr:nth-child(even) td { background: var(--el-fill-color-lighter); }
tbody tr:hover td { background: #e6f2ec; }
.c-shop { width: 200px; }
.c-price { width: 120px; }
.c-pay { width: 170px; }
.c-go { width: 100px; }
.shop b { display: block; }
.shop small { color: var(--el-text-color-secondary); font-size: 11px; font-family: ui-monospace, Consolas, monospace; }
.st { display: inline-block; font-size: 11px; border-radius: 4px; padding: 0 6px; margin-left: 6px; white-space: nowrap; }
.st.in { background: #e8f5ee; color: #15803d; }
.st.low { background: #fef3c7; color: #92400e; }
.st.out { background: #f1f1f1; color: #8a8a8a; }
.chg { font-size: 11px; margin-left: 6px; white-space: nowrap; }
.chg.dn { color: #15803d; }
.chg.up { color: #c45656; }
.chg.new { color: #1d4ed8; }
.price { font-family: ui-monospace, Consolas, monospace; font-weight: 800; color: #00704a; font-size: 16px; white-space: nowrap; }
.best { display: inline-block; font-size: 10px; background: #cba258; color: #1e3932; border-radius: 3px; padding: 0 4px; margin-left: 5px; font-weight: 700; }
.pay { display: inline-block; font-size: 11px; padding: 2px 7px; border-radius: 4px; margin: 1px 4px 1px 0; font-weight: 600; }
.pay.ali { background: #e6f0ff; color: #1677ff; }
.pay.wx { background: #e8f8ee; color: #07a15a; }
.pay.usdt { background: #f1f1f1; color: #8a8a8a; }
.pay.other { background: #fef3c7; color: #92400e; }
.go { display: inline-flex; align-items: center; height: 30px; padding: 0 12px; border-radius: 6px; background: #00704a; color: #fff; text-decoration: none; font-size: 12px; font-weight: 600; white-space: nowrap; }
.go.dis { background: #c9c9c9; }
tr.oos td { color: #a8a8a8; }
tr.oos .price { color: #a8a8a8; text-decoration: line-through; }
tr.nopay .price { color: #9aa5a0; }
.empty { padding: 50px 20px; text-align: center; color: var(--el-text-color-secondary); }
:deep(mark) { background: #ffe9a8; color: inherit; border-radius: 2px; }
@media (max-width: 720px) {
  .sp { height: calc(100vh - 150px); }
  .tg { height: 34px; font-size: 12px; padding: 0 8px; }
  thead { display: none; }
  table, tbody, tr, td { display: block; width: 100%; }
  tbody tr { display: grid; grid-template-columns: 1fr auto; grid-template-areas: 'shop price' 'name name' 'pay go'; gap: 4px 10px; padding: 10px 12px; border-bottom: 6px solid var(--el-fill-color-light); }
  tbody td, tbody tr:nth-child(even) td { background: none !important; border: none; padding: 0; width: auto; }
  td.c-shop { grid-area: shop; } td.c-price { grid-area: price; text-align: right; } td.c-name { grid-area: name; }
  td.c-pay { grid-area: pay; align-self: center; } td.c-go { grid-area: go; text-align: right; }
  .shop b { display: inline; } .shop small { margin-left: 6px; }
  td.empty { display: block; }
}
</style>
