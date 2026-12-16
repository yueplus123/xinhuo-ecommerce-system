<script setup lang="ts">
// 虚拟卡平台：虚拟卡平台 + 常用工具网址，按模块分组（内容在管理后台「虚拟卡平台」维护，所有职员可看）
// 原「薪火工具箱」：账号格式已移到「教程+话术」，工具网址并到这里，渠道和货源已删除
import { computed, onMounted, ref } from 'vue'
import { ElButton, ElEmpty, ElInput, ElMessage, ElSkeleton } from 'element-plus'
import { getCardPlatforms, type CardPlatform } from '@/api/xinhuo/infoPages'

defineOptions({ name: 'CardPlatforms' })

const q = ref('')
const loading = ref(true)
const items = ref<CardPlatform[]>([])
const shown = ref<Record<number, boolean>>({})

const PALETTE = ['#e6a23c', '#9b59b6', '#409eff', '#67c23a', '#f56c6c', '#10a37f', '#909399']

async function load() {
  loading.value = true
  try {
    const { data } = await getCardPlatforms()
    items.value = data.items || []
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

// 搜索不看密码
const match = (c: CardPlatform) => {
  const s = q.value.trim().toLowerCase()
  return !s || [c.category, c.name, c.url, c.account, c.note].join(' ').toLowerCase().includes(s)
}

/** 按模块分组，模块顺序 = 该模块第一条出现的位置（后台拖动排序决定） */
const groups = computed(() => {
  const order: string[] = []
  const map: Record<string, CardPlatform[]> = {}
  for (const x of items.value.filter(match)) {
    const c = x.category || '其他'
    if (!map[c]) {
      map[c] = []
      order.push(c)
    }
    map[c].push(x)
  }
  return order.map((c, i) => ({ name: c, color: PALETTE[i % PALETTE.length], items: map[c] }))
})
</script>

<template>
  <div class="tb">
    <div class="tb-head">
      <h2 class="tb-title">虚拟卡平台</h2>
      <ElInput
        v-model="q"
        clearable
        placeholder="搜索名称 / 网址 / 账号 / 备注"
        class="tb-search"
      />
    </div>

    <ElSkeleton v-if="loading" :rows="6" animated style="margin-top: 16px" />
    <template v-else>
      <ElEmpty
        v-if="!groups.length"
        :description="q ? '没找到，换个词试试' : '暂无内容（在管理后台「虚拟卡平台」添加）'"
      />
      <div v-for="g in groups" :key="g.name" class="grp">
        <div class="grp-h" :style="{ borderColor: g.color }"
          >{{ g.name }}<i>{{ g.items.length }}</i></div
        >
        <div class="grid">
          <div v-for="c in g.items" :key="c.id" class="item">
            <div class="top">
              <span class="ico" :style="{ background: g.color }">{{ c.name.slice(0, 1) }}</span>
              <span class="name">{{ c.name }}</span>
            </div>
            <div v-if="c.url" class="url" @click="open(c.url)">{{ c.url }}</div>
            <div v-if="c.account" class="kv" @click="copy(c.account)"
              ><span>账号</span><b>{{ c.account }}</b></div
            >
            <div v-if="c.password" class="kv" @click="copy(c.password)">
              <span>密码</span><b>{{ shown[c.id] ? c.password : '••••••••' }}</b>
              <a class="eye" @click.stop="shown[c.id] = !shown[c.id]">{{
                shown[c.id] ? '隐藏' : '显示'
              }}</a>
            </div>
            <div class="note">{{ c.note }}</div>
            <div class="ops">
              <ElButton v-if="c.url" type="primary" size="small" @click="open(c.url)"
                >打开</ElButton
              >
              <ElButton v-if="c.url && !c.account" size="small" @click="copy(c.url)"
                >复制网址</ElButton
              >
              <ElButton v-if="c.account" size="small" @click="copy(c.account)">复制账号</ElButton>
              <ElButton v-if="c.password" size="small" @click="copy(c.password)">复制密码</ElButton>
            </div>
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
  padding-top: 12px;
}
.tb-title {
  flex: 1;
  margin: 0;
  font-size: 16px;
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
