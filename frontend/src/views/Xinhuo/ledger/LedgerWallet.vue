<script setup lang="ts">
// 钱包余额：只记一个总金额 + 备注（2026-12 起不再分微信 / 支付宝 / 卡片 / 小荷包）
import { onMounted, ref } from 'vue'
import {
  ElAlert,
  ElButton,
  ElCard,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElTable,
  ElTableColumn
} from 'element-plus'
import { api, type WalletRow } from '@/api/xinhuo/ledger'
import { formatBeijing, formatMoneyOnBlur, notifyWalletUpdated, parseMoney, sanitizeMoneyInput } from './ledgerUtils'

const rows = ref<WalletRow[]>([])
const loadError = ref('')
async function load() {
  try {
    rows.value = [...(await api.walletList())].reverse()
    loadError.value = ''
  } catch (e) {
    loadError.value = (e as Error).message
  }
}
onMounted(load)
async function afterMutation() {
  await load()
  notifyWalletUpdated()
}

const money = (v: unknown) =>
  (Number.isFinite(Number(v)) ? Number(v) : 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

// ---------- 新增 ----------
const total = ref('')
const note = ref('')
const saving = ref(false)
async function submit() {
  if (!total.value.trim()) {
    ElMessage.warning('请填写总金额')
    return
  }
  saving.value = true
  try {
    await api.walletCreate({ recordAt: formatBeijing(), total: parseMoney(total.value), note: note.value.trim() })
    total.value = ''
    note.value = ''
    ElMessage.success('已保存')
    await afterMutation()
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    saving.value = false
  }
}

// ---------- 编辑 ----------
const editOpen = ref(false)
const editRow = ref<WalletRow | null>(null)
const editAt = ref('')
const editTotal = ref('')
const editNote = ref('')
const editSaving = ref(false)

function openEdit(r: WalletRow) {
  editRow.value = r
  editAt.value = r.recordAt
  editTotal.value = (Number(r.total) || 0).toFixed(2)
  editNote.value = r.note || ''
  editOpen.value = true
}
async function saveEdit() {
  if (!editRow.value) return
  editSaving.value = true
  try {
    await api.walletUpdate(editRow.value.id, {
      recordAt: editAt.value,
      total: parseMoney(editTotal.value),
      note: editNote.value.trim()
    })
    editOpen.value = false
    await afterMutation()
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    editSaving.value = false
  }
}

async function remove(r: WalletRow) {
  try {
    await ElMessageBox.confirm(`确定删除 ${r.recordAt} 这条记录？`, '提示', { type: 'warning' })
  } catch {
    return
  }
  try {
    await api.walletDelete(r.id)
    await afterMutation()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}
</script>

<template>
  <div>
    <ElAlert v-if="loadError" type="error" :closable="false" class="mb-12px" :title="loadError" />

    <ElCard shadow="never" class="mb-16px">
      <ElForm inline @submit.prevent="submit">
        <ElFormItem label="总金额">
          <ElInput
            v-model="total"
            inputmode="decimal"
            autocomplete="off"
            placeholder="0.00"
            style="width: 180px"
            @input="total = sanitizeMoneyInput($event)"
            @blur="total = formatMoneyOnBlur(total)"
          />
        </ElFormItem>
        <ElFormItem label="备注">
          <ElInput v-model="note" maxlength="255" placeholder="选填" style="width: 320px" />
        </ElFormItem>
        <ElFormItem><ElButton type="primary" :loading="saving" native-type="submit">保存本条</ElButton></ElFormItem>
      </ElForm>
    </ElCard>

    <ElCard shadow="never">
      <template #header>
        <div class="head">
          <span>钱包余额记录</span>
          <ElButton size="small" @click="load">刷新</ElButton>
        </div>
      </template>
      <ElTable :data="rows" border stripe empty-text="暂无记录">
        <ElTableColumn prop="recordAt" label="记录日期" width="200" />
        <ElTableColumn label="总金额" width="180">
          <template #default="{ row }">{{ money(row.total) }}</template>
        </ElTableColumn>
        <ElTableColumn prop="note" label="备注" min-width="200" show-overflow-tooltip />
        <ElTableColumn label="操作" width="120">
          <template #default="{ row }">
            <ElButton link type="primary" @click="openEdit(row)">修改</ElButton>
            <ElButton link type="danger" @click="remove(row)">删除</ElButton>
          </template>
        </ElTableColumn>
      </ElTable>
    </ElCard>

    <ElDialog v-model="editOpen" title="编辑钱包余额" width="460px" destroy-on-close>
      <ElForm label-width="90px">
        <ElFormItem label="记录日期"><ElInput v-model="editAt" /></ElFormItem>
        <ElFormItem label="总金额">
          <ElInput
            v-model="editTotal"
            inputmode="decimal"
            autocomplete="off"
            @input="editTotal = sanitizeMoneyInput($event)"
            @blur="editTotal = formatMoneyOnBlur(editTotal)"
          />
        </ElFormItem>
        <ElFormItem label="备注"><ElInput v-model="editNote" maxlength="255" placeholder="选填" /></ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="editOpen = false">取消</ElButton>
        <ElButton type="primary" :loading="editSaving" @click="saveEdit">保存</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<style scoped>
.mb-12px {
  margin-bottom: 12px;
}
.mb-16px {
  margin-bottom: 16px;
}
.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>
