<script setup lang="ts">
// 发卡网：填网址 + 备注即可，系统自动识别独角数卡 / 新版独角数卡 / 异次元 / 16688，每天 07:00 抓取
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import {
  ElAlert, ElButton, ElDialog, ElForm, ElFormItem, ElInput, ElMessage, ElMessageBox, ElSwitch, ElTable,
  ElTableColumn, ElTag, ElTooltip
} from 'element-plus'
import ContentWrap from '@/components/ContentWrap.vue'
import {
  crawlAll, crawlShop, createShop, deleteShop, listShops, updateShop, type SupplierShopRow
} from '@/api/modules/suppliers'
import { formatRequestError } from '@/utils/format'

defineOptions({ name: 'ManageSupplierShops' })

const rows = ref<SupplierShopRow[]>([])
const loading = ref(false)
const loadErr = ref('')
const form = reactive({ url: '', note: '' })
const adding = ref(false)
const edit = reactive({ open: false, id: 0, url: '', note: '', custom_name: '', auto_name: '', enabled: true, saving: false })
let timer: number | undefined

const PAY: Record<string, [string, string]> = {
  ali: ['支付宝', 'primary'], wx: ['微信', 'success'], usdt: ['USDT', 'info'], other: ['其他', 'warning']
}
const fmt = (s: string | null) => (s ? s.replace('T', ' ').slice(5, 16) : '—')
const anyRunning = computed(() => rows.value.some((r) => r.running))

async function load(quiet = false) {
  if (!quiet) loading.value = true
  loadErr.value = ''
  try {
    const { data } = await listShops()
    rows.value = data
  } catch (e) {
    loadErr.value = formatRequestError(e, '加载失败')
  } finally {
    loading.value = false
  }
  clearTimeout(timer)
  if (anyRunning.value) timer = window.setTimeout(() => load(true), 3000)
}

async function add() {
  if (!form.url.trim()) return ElMessage.warning('请输入网址')
  adding.value = true
  try {
    const { data } = await createShop({ url: form.url.trim(), note: form.note.trim(), enabled: true })
    form.url = ''
    form.note = ''
    await crawlShop(data.id)
    ElMessage.success('已添加，正在识别并抓取…')
    await load(true)
  } catch (e) {
    ElMessage.error(formatRequestError(e, '添加失败'))
  } finally {
    adding.value = false
  }
}

async function crawl(r: SupplierShopRow) {
  try {
    await crawlShop(r.id)
    ElMessage.success(`开始抓取 ${r.name || r.domain}`)
    await load(true)
  } catch (e) {
    ElMessage.error(formatRequestError(e, '操作失败'))
  }
}

async function crawlEverything() {
  try {
    const { data } = await crawlAll()
    ElMessage.success(data.started ? `开始抓取 ${data.started} 家` : '都在抓取中')
    await load(true)
  } catch (e) {
    ElMessage.error(formatRequestError(e, '操作失败'))
  }
}

async function toggle(r: SupplierShopRow, v: boolean) {
  try {
    await updateShop(r.id, { url: r.url, note: r.note, custom_name: r.custom_name, enabled: v })
    r.enabled = v
  } catch (e) {
    ElMessage.error(formatRequestError(e, '保存失败'))
  }
}

function openEdit(r: SupplierShopRow) {
  Object.assign(edit, { open: true, id: r.id, url: r.url, note: r.note, custom_name: r.custom_name, auto_name: r.auto_name, enabled: r.enabled, saving: false })
}
async function saveEdit() {
  edit.saving = true
  try {
    await updateShop(edit.id, { url: edit.url.trim(), note: edit.note.trim(), custom_name: edit.custom_name.trim(), enabled: edit.enabled })
    edit.open = false
    ElMessage.success('已保存')
    await load(true)
  } catch (e) {
    ElMessage.error(formatRequestError(e, '保存失败'))
  } finally {
    edit.saving = false
  }
}

async function remove(r: SupplierShopRow) {
  try {
    await ElMessageBox.confirm(`删除「${r.name || r.domain}」及抓到的 ${r.product_count} 个商品？`, '删除发卡网', {
      type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消'
    })
  } catch {
    return
  }
  try {
    await deleteShop(r.id)
    ElMessage.success('已删除')
    await load(true)
  } catch (e) {
    ElMessage.error(formatRequestError(e, '删除失败'))
  }
}

onMounted(() => load())
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <ContentWrap title="发卡网">
    <p class="hint">
      填发卡网网址和备注即可，系统会自动识别是独角数卡、新版独角数卡、异次元还是 16688 店铺。每天 07:00 自动抓取商品、价格、库存和收款方式，职员在「薪火工具箱 → 货源」里按关键词比价。只读公开页面，遇到人机验证会显示失败，需要手动查看。
    </p>
    <div class="addrow">
      <ElInput v-model="form.url" placeholder="发卡网网址，例如 https://ios165.cn/ 或 16688 店铺网址" clearable @keyup.enter="add" />
      <ElInput v-model="form.note" placeholder="备注（选填），例如：苹果ID 便宜" clearable @keyup.enter="add" />
      <ElButton type="primary" :loading="adding" @click="add">添加</ElButton>
      <ElButton :disabled="!rows.length" @click="crawlEverything">全部立即抓取</ElButton>
    </div>
    <ElAlert v-if="loadErr" :title="loadErr" type="error" show-icon :closable="false" class="mb" />
    <ElTable v-loading="loading" :data="rows" border stripe>
      <ElTableColumn label="店铺" min-width="200">
        <template #default="{ row }">
          <div class="nm">{{ row.name || '（待识别）' }}</div>
          <a class="url" :href="row.url" target="_blank" rel="noopener">{{ row.domain }}</a>
          <div v-if="row.note" class="note">{{ row.note }}</div>
        </template>
      </ElTableColumn>
      <ElTableColumn label="识别为" width="120">
        <template #default="{ row }">{{ row.kind_label || '待识别' }}</template>
      </ElTableColumn>
      <ElTableColumn label="收款方式" min-width="150">
        <template #default="{ row }">
          <ElTooltip v-if="row.pay_names?.length" :content="row.pay_names.join('、')" placement="top">
            <span class="pays">
              <ElTag v-for="p in row.pays" :key="p" :type="(PAY[p]?.[1] as any)" size="small" effect="light">{{ PAY[p]?.[0] || p }}</ElTag>
            </span>
          </ElTooltip>
          <span v-else class="muted">—</span>
        </template>
      </ElTableColumn>
      <ElTableColumn label="商品" width="110">
        <template #default="{ row }">
          <span v-if="row.product_count">{{ row.product_count }}<span class="muted">（有货 {{ row.in_stock_count }}）</span></span>
          <span v-else class="muted">—</span>
        </template>
      </ElTableColumn>
      <ElTableColumn label="上次抓取" width="120">
        <template #default="{ row }">{{ fmt(row.last_run_at) }}</template>
      </ElTableColumn>
      <ElTableColumn label="状态" min-width="160">
        <template #default="{ row }">
          <ElTag v-if="row.running" type="primary" size="small">抓取中…</ElTag>
          <ElTag v-else-if="!row.last_run_at" type="info" size="small">还没抓过</ElTag>
          <ElTag v-else-if="!row.last_error" type="success" size="small">✓ 正常</ElTag>
          <ElTooltip v-else :content="row.last_error" placement="top">
            <ElTag type="danger" size="small">✕ {{ row.last_error.slice(0, 14) }}{{ row.fail_streak > 1 ? `（连续 ${row.fail_streak} 次）` : '' }}</ElTag>
          </ElTooltip>
        </template>
      </ElTableColumn>
      <ElTableColumn label="自动抓取" width="90" align="center">
        <template #default="{ row }"><ElSwitch :model-value="row.enabled" @change="(v: any) => toggle(row, !!v)" /></template>
      </ElTableColumn>
      <ElTableColumn label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <ElButton size="small" :disabled="row.running" @click="crawl(row)">立即抓取</ElButton>
          <ElButton size="small" @click="openEdit(row)">编辑</ElButton>
          <ElButton size="small" type="danger" plain @click="remove(row)">删除</ElButton>
        </template>
      </ElTableColumn>
    </ElTable>

    <ElDialog v-model="edit.open" title="编辑发卡网" width="480px">
      <ElForm label-width="80px">
        <ElFormItem label="网址"><ElInput v-model="edit.url" /></ElFormItem>
        <ElFormItem label="店铺名">
          <ElInput v-model="edit.custom_name" :placeholder="edit.auto_name ? `留空用抓到的：${edit.auto_name}` : '没抓到店名时可以自己填'" />
        </ElFormItem>
        <ElFormItem label="备注"><ElInput v-model="edit.note" /></ElFormItem>
        <ElFormItem label="自动抓取"><ElSwitch v-model="edit.enabled" /></ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="edit.open = false">取消</ElButton>
        <ElButton type="primary" :loading="edit.saving" @click="saveEdit">保存</ElButton>
      </template>
    </ElDialog>
  </ContentWrap>
</template>

<style scoped>
.hint { color: var(--el-text-color-secondary); font-size: 13px; line-height: 1.7; margin: 0 0 12px; }
.addrow { display: grid; grid-template-columns: 2fr 1.5fr auto auto; gap: 8px; margin-bottom: 12px; }
.mb { margin-bottom: 12px; }
.nm { font-weight: 600; }
.url { font-size: 12px; color: var(--el-color-primary); font-family: ui-monospace, Consolas, monospace; }
.note { font-size: 12px; color: var(--el-text-color-secondary); }
.muted { color: var(--el-text-color-secondary); font-size: 12px; }
.pays { display: inline-flex; gap: 4px; flex-wrap: wrap; }
@media (max-width: 760px) { .addrow { grid-template-columns: 1fr; } }
</style>
