<script setup lang="ts">
import { computed, onMounted, ref, unref, watch } from 'vue'
import { useAppStore } from '@/store/modules/app'
import { useDesign } from '@/hooks/web/useDesign'

const { getPrefixCls } = useDesign()

const prefixCls = getPrefixCls('logo')

const appStore = useAppStore()

const showFull = ref(true)

const title = computed(() => appStore.getTitle)

const layout = computed(() => appStore.getLayout)

const collapse = computed(() => appStore.getCollapse)

onMounted(() => {
  if (unref(collapse) && unref(layout) === 'classic') showFull.value = false
})

watch(
  () => collapse.value,
  (collapsed: boolean) => {
    if (unref(layout) === 'topLeft' || unref(layout) === 'cutMenu') {
      showFull.value = true
      return
    }
    showFull.value = !collapsed
  }
)

watch(
  () => layout.value,
  (layoutMode) => {
    if (layoutMode === 'top' || layoutMode === 'cutMenu' || layoutMode === 'topLeft') {
      showFull.value = true
    } else {
      showFull.value = !unref(collapse)
    }
  }
)
</script>

<template>
  <div :class="[prefixCls, 'xinhuo-logo-wrap']">
    <router-link
      :class="[
        `${prefixCls}__link`,
        layout !== 'classic' ? `${prefixCls}__Top` : '',
        'xinhuo-logo-link',
        { 'is-collapsed': !showFull }
      ]"
      to="/"
      :title="title"
    >
      <img src="/logo.png" :alt="title" class="xinhuo-logo-img" />
      <h1 v-if="showFull" class="xinhuo-logo-title">
        {{ title }}
      </h1>
    </router-link>
  </div>
</template>

<style lang="less" scoped>
.xinhuo-logo-wrap {
  width: 100%;
  height: var(--logo-height);
  overflow: hidden;
  border-bottom: 1px solid var(--logo-border-color, var(--el-border-color-lighter));
  box-sizing: border-box;
}

.xinhuo-logo-link {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 10px;
  width: 100%;
  height: 100%;
  padding: 0 16px;
  text-decoration: none;
  box-sizing: border-box;

  &.is-collapsed {
    justify-content: center;
    padding: 0;
  }
}

.xinhuo-logo-img {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  object-fit: cover;
  flex-shrink: 0;
}

.xinhuo-logo-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.02em;
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  user-select: none;
  color: var(--logo-title-text-color, var(--el-text-color-primary));
  font-family: var(--font-heading, 'PingFang SC', 'Microsoft YaHei', sans-serif);
}
</style>
