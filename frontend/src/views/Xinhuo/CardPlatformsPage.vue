<script setup lang="ts">
// 虚拟卡平台（内容在管理后台「虚拟卡平台」维护，所有职员可看）
import { computed, onMounted, ref } from 'vue'
import { ElButton, ElEmpty, ElInput, ElMessage, ElSkeleton } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { getToolbox, type ToolboxChannel } from '@/api/xinhuo/infoPages'

defineOptions({ name: 'CardPlatforms' })

const q = ref('')
const loading = ref(true)
const cards = ref<ToolboxChannel[]>([])
const shown = ref<Record<number, boolean>>({})

async function load() {
  loading.value = true
  try {
    const { data } = await getToolbox()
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

const list = computed(() => {
  const s = q.value.trim().toLowerCase()
  if (!s) return cards.value
  return cards.value.filter((o) => Object.values(o).join(' ').toLowerCase().includes(s))
})
</script>

<template>
  <ContentWrap title="虚拟卡平台">
    <div class="cp-head">
      <span class="cp-count">{{ list.length }} 个平台</span>
      <ElInput v-model="q" clearable placeholder="搜索平台名称 / 账号 / 备注" class="cp-search" />
    </div>

    <ElSkeleton v-if="loading" :rows="6" animated />

    <ElEmpty v-else-if="!list.length" description="暂无虚拟卡平台（在管理后台「虚拟卡平台」添加）" />

    <div v-else class="grid">
      <div v-for="c in list" :key="c.id" class="item">
        <div class="top">
          <span class="ico">{{ c.name.slice(0, 1) }}</span>
          <span class="name">{{ c.name }}</span>
        </div>
        <div class="item-body">
          <div v-if="c.url" class="url" @click="open(c.url)">{{ c.url }}</div>
          <div v-if="c.account" class="kv" @click="copy(c.account)"><span>账号</span><b>{{ c.account }}</b></div>
          <div v-if="c.password" class="kv" @click="copy(c.password)">
            <span>密码</span><b>{{ shown[c.id] ? c.password : '••••••••' }}</b>
            <a class="eye" @click.stop="shown[c.id] = !shown[c.id]">{{ shown[c.id] ? '隐藏' : '显示' }}</a>
          </div>
          <div v-if="c.note" class="note">{{ c.note }}</div>
          <div class="ops">
            <ElButton v-if="c.url" size="small" @click="open(c.url)">打开</ElButton>
            <ElButton v-if="c.account" size="small" @click="copy(c.account)">复制账号</ElButton>
            <ElButton v-if="c.password" size="small" @click="copy(c.password)">复制密码</ElButton>
          </div>
        </div>
      </div>
    </div>
  </ContentWrap>
</template>

<style scoped>
.cp-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.cp-count {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.cp-search {
  width: 240px;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.item {
  border: 1.5px solid var(--el-border-color-dark);
  border-radius: 9px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color);
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.item:hover {
  border-color: var(--el-text-color-secondary);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
.top {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  background: var(--el-fill-color-light);
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.item-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 7px;
  padding: 10px 12px;
}
.ico {
  width: 24px;
  height: 24px;
  border-radius: 6px;
  background: var(--el-color-primary);
  color: #fff;
  font-weight: 700;
  font-size: 12px;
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
