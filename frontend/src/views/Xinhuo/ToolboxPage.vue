<script setup lang="ts">
// 薪火工具箱：工具网址 / 账号格式 / 渠道（内容在管理后台「薪火工具箱」维护，所有职员可看）
import { computed, onMounted, ref } from 'vue'
import { ElButton, ElEmpty, ElInput, ElMessage, ElSkeleton, ElTabPane, ElTabs } from 'element-plus'
import SupplyPanel from './SupplyPanel.vue'
import { getToolbox, type ToolboxChannel, type ToolboxFormat, type ToolboxSite } from '@/api/xinhuo/infoPages'

defineOptions({ name: 'XinhuoToolbox' })

type Tab = 'sites' | 'formats' | 'channels' | 'cards' | 'supply'
const tab = ref<Tab>('sites')
const q = ref('')
const loading = ref(true)
const sites = ref<ToolboxSite[]>([])
const formats = ref<ToolboxFormat[]>([])
const channels = ref<ToolboxChannel[]>([])
const cards = ref<ToolboxChannel[]>([])
const shown = ref<Record<string, boolean>>({})

const PALETTE = ['#9b59b6', '#e6a23c', '#409eff', '#67c23a', '#f56c6c', '#10a37f', '#909399']
const SEP = '----'

async function load() {
  loading.value = true
  try {
    const { data } = await getToolbox()
    sites.value = data.sites || []
    formats.value = data.formats || []
    channels.value = data.channels || []
    cards.value = data.cards || []
  } catch (e) {
    ElMessage.error((e as Error).message || '加载失败')
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function copy(text: string) {
  const v = String(text || '').trim()
  if (!v) return
  try {
    await navigator.clipboard.writeText(v)
  } catch {
    const ta = document.createElement('textarea')
    ta.value = v
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
  ElMessage.success('已复制')
}
const open = (url: string) => url && window.open(url, '_blank', 'noopener')

const match = (o: object) => {
  const s = q.value.trim().toLowerCase()
  return !s || Object.values(o).join(' ').toLowerCase().includes(s)
}

/** 按模块分组，模块顺序 = 该模块第一条出现的位置（后台拖动排序决定） */
function group<T extends { category: string }>(list: T[]) {
  const order: string[] = []
  const map: Record<string, T[]> = {}
  for (const x of list) {
    const c = x.category || '其他'
    if (!map[c]) {
      map[c] = []
      order.push(c)
    }
    map[c].push(x)
  }
  return order.map((c, i) => ({ name: c, color: PALETTE[i % PALETTE.length], items: map[c] }))
}

const siteGroups = computed(() => group(sites.value.filter(match)))
const formatGroups = computed(() => group(formats.value.filter(match)))
const accountList = computed(() => (tab.value === 'cards' ? cards.value : channels.value).filter(match))
const fmtParts = (f: string) => f.split(/-{3,}/).map((x) => x.trim()).filter(Boolean)
const placeholder = computed(
  () =>
    ({
      sites: '搜索名称 / 网址 / 备注',
      formats: '搜索格式名称 / 字段',
      channels: '搜索渠道名称 / 账号 / 备注',
      cards: '搜索平台名称 / 账号 / 备注',
      supply: ''
    })[tab.value]
)
</script>

<template>
  <div class="tb">
    <div class="tb-head">
      <ElTabs v-model="tab" class="tb-tabs">
        <ElTabPane label="工具网址" name="sites" />
        <ElTabPane label="账号格式" name="formats" />
        <ElTabPane label="渠道" name="channels" />
        <ElTabPane label="虚拟卡平台" name="cards" />
        <ElTabPane label="货源" name="supply" />
      </ElTabs>
      <ElInput v-if="tab !== 'supply'" v-model="q" clearable :placeholder="placeholder" class="tb-search" />
    </div>

    <SupplyPanel v-if="tab === 'supply'" />

    <ElSkeleton v-else-if="loading" :rows="6" animated />

    <!-- 工具网址 -->
    <template v-else-if="tab === 'sites'">
      <ElEmpty v-if="!siteGroups.length" description="暂无网址（在管理后台「薪火工具箱」添加）" />
      <div v-for="g in siteGroups" :key="g.name" class="grp">
        <div class="grp-h" :style="{ borderColor: g.color }">{{ g.name }}<i>{{ g.items.length }}</i></div>
        <div class="grid">
          <div v-for="s in g.items" :key="s.id" class="item">
            <div class="top">
              <span class="ico" :style="{ background: g.color }">{{ s.name.slice(0, 1) }}</span>
              <span class="name">{{ s.name }}</span>
            </div>
            <div class="url" @click="open(s.url)">{{ s.url }}</div>
            <div class="note">{{ s.note }}</div>
            <div class="ops">
              <ElButton type="primary" size="small" @click="open(s.url)">打开</ElButton>
              <ElButton size="small" @click="copy(s.url)">复制网址</ElButton>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- 账号格式 -->
    <template v-else-if="tab === 'formats'">
      <ElEmpty v-if="!formatGroups.length" description="暂无格式（在管理后台「薪火工具箱」添加）" />
      <div v-for="g in formatGroups" :key="g.name" class="grp">
        <div class="grp-h" :style="{ borderColor: g.color }">{{ g.name }}<i>{{ g.items.length }}</i></div>
        <div class="grid">
          <div v-for="f in g.items" :key="f.id" class="item">
            <div class="top">
              <span class="ico" :style="{ background: g.color }">{{ g.name.slice(0, 1) }}</span>
              <span class="name">{{ f.name }}</span>
            </div>
            <div class="fmt" @click="copy(f.format)">
              <template v-for="(p, i) in fmtParts(f.format)" :key="i"
                ><span v-if="i" class="sep">{{ SEP }}</span><b>{{ p }}</b></template
              >
            </div>
            <div v-if="f.example" class="ex">例：{{ f.example }}</div>
            <div class="note">{{ f.note }}</div>
            <div class="ops">
              <ElButton type="primary" size="small" @click="copy(f.format)">复制格式</ElButton>
              <ElButton v-if="f.example" size="small" @click="copy(f.example)">复制示例</ElButton>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- 渠道 / 虚拟卡平台（字段相同） -->
    <template v-else>
      <ElEmpty
        v-if="!accountList.length"
        :description="`暂无${tab === 'cards' ? '虚拟卡平台' : '渠道'}（在管理后台「薪火工具箱」添加）`"
      />
      <div v-else class="grid">
        <div v-for="c in accountList" :key="c.id" class="item">
          <div class="top">
            <span class="ico" :style="{ background: tab === 'cards' ? '#e6a23c' : '#409eff' }">{{ c.name.slice(0, 1) }}</span>
            <span class="name">{{ c.name }}</span>
          </div>
          <div v-if="c.url" class="url" @click="open(c.url)">{{ c.url }}</div>
          <div v-if="c.account" class="kv" @click="copy(c.account)"><span>账号</span><b>{{ c.account }}</b></div>
          <div v-if="c.password" class="kv" @click="copy(c.password)">
            <span>密码</span><b>{{ shown[tab + c.id] ? c.password : '••••••••' }}</b>
            <a class="eye" @click.stop="shown[tab + c.id] = !shown[tab + c.id]">{{ shown[tab + c.id] ? '隐藏' : '显示' }}</a>
          </div>
          <div class="note">{{ c.note }}</div>
          <div class="ops">
            <ElButton v-if="c.url" type="primary" size="small" @click="open(c.url)">打开</ElButton>
            <ElButton v-if="c.account" size="small" @click="copy(c.account)">复制账号</ElButton>
            <ElButton v-if="c.password" size="small" @click="copy(c.password)">复制密码</ElButton>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.tb {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 4px;
  padding: 4px 20px 20px;
}
.tb-head {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 8px;
}
.tb-tabs {
  flex: 1;
}
.tb-tabs :deep(.el-tabs__header) {
  margin: 0;
}
.tb-tabs :deep(.el-tabs__item) {
  font-size: 15px;
}
.tb-search {
  width: 240px;
}
.grp {
  margin-top: 16px;
}
.grp-h {
  font-weight: 600;
  font-size: 14px;
  padding-left: 10px;
  border-left: 3px solid;
  margin-bottom: 10px;
}
.grp-h i {
  font-style: normal;
  font-weight: 400;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-left: 8px;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
  margin-top: 12px;
}
.grp .grid {
  margin-top: 0;
}
.item {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  transition: 0.15s;
}
.item:hover {
  border-color: var(--el-color-primary-light-7);
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.12);
}
.top {
  display: flex;
  align-items: center;
  gap: 8px;
}
.ico {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.name {
  font-weight: 600;
  font-size: 14px;
}
.url {
  color: var(--el-color-primary);
  font-size: 12px;
  word-break: break-all;
  cursor: pointer;
}
.note {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  min-height: 16px;
  white-space: pre-wrap;
}
.fmt {
  font-family: Menlo, Consolas, monospace;
  font-size: 13px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  padding: 8px 10px;
  word-break: break-all;
  cursor: pointer;
}
.fmt b {
  color: var(--el-color-primary);
}
.fmt .sep {
  color: var(--el-text-color-secondary);
}
.ex {
  font-family: Menlo, Consolas, monospace;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  word-break: break-all;
}
.kv {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  padding: 5px 10px;
  cursor: pointer;
}
.kv span {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  flex-shrink: 0;
}
.kv b {
  font-family: Menlo, Consolas, monospace;
  font-weight: 500;
  word-break: break-all;
}
.eye {
  margin-left: auto;
  font-size: 12px;
  color: var(--el-color-primary);
}
.ops {
  display: flex;
  gap: 6px;
  margin-top: 2px;
}
</style>
