<script setup lang="ts">
import { LoginForm } from './components'
import { useDesign } from '@/hooks/web/useDesign'
import { ElScrollbar } from 'element-plus'
import loginLogo from '@/assets/imgs/login-logo.png'

const { getPrefixCls } = useDesign()

const prefixCls = getPrefixCls('login')

const highlights = [
  '多平台业务矩阵与质保管理',
  '全流程交付指南与快捷响应',
  '经营数据洞察与全天候监控'
]
</script>

<template>
  <div :class="prefixCls" class="xh-login-page">
    <ElScrollbar class="h-full">
      <div class="xh-login-stage">
        <div class="xh-login-card">
          <!-- Left brand info panel -->
          <section class="xh-login-brand">
            <div class="xh-login-brand__top">
              <div class="xh-login-logo-row">
                <img :src="loginLogo" alt="薪火电商" class="xh-login-logo" />
                <div class="xh-login-brand-text">
                  <span class="xh-login-name">薪火电商</span>
                  <span class="xh-login-sub">运营工作台 · WORKSPACE</span>
                </div>
              </div>
              <div class="xh-login-divider" aria-hidden="true"></div>
              <p class="xh-login-intro__desc">
                聚合全渠道报价、标准交付与数据协同，让每一笔服务更高效可控。
              </p>
            </div>

            <ul class="xh-login-points">
              <li v-for="item in highlights" :key="item" class="xh-login-points__item">
                <span class="xh-login-points__check" aria-hidden="true">✓</span>
                <span>{{ item }}</span>
              </li>
            </ul>
          </section>

          <!-- Right form panel -->
          <section class="xh-login-form-panel">
            <div class="xh-login-form-wrap">
              <LoginForm />
            </div>
          </section>
        </div>
      </div>
    </ElScrollbar>
  </div>
</template>

<style lang="less" scoped>
@prefix-cls: ~'@{adminNamespace}-login';

.xh-login-page {
  height: 100%;
  background: var(--app-content-bg-color, #f5f7f9);
  overflow: auto;
}

.xh-login-stage {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 24px 16px;
}

.xh-login-card {
  display: grid;
  grid-template-columns: 5fr 7fr;
  width: 100%;
  max-width: 820px;
  overflow: hidden;
  background: var(--el-bg-color, #fff);
  border: 1px solid var(--el-border-color-light, #e4e7ed);
  border-radius: 16px;
  box-shadow: 0 16px 48px rgb(15 23 42 / 8%);
  animation: xhLoginFadeUp 0.28s ease-out;
}

:global(html.dark) .xh-login-card {
  box-shadow: 0 24px 60px rgb(0 0 0 / 50%);
}

.xh-login-brand {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 28px;
  padding: 36px 32px;
  background: var(--el-fill-color-lighter, #f5f7fa);
  border-right: 1px solid var(--el-border-color-lighter, #ebeef5);
}

:global(html.dark) .xh-login-brand {
  background: #12171e;
}

.xh-login-brand__top {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.xh-login-logo-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.xh-login-logo {
  width: 44px;
  height: 44px;
  border-radius: 11px;
  object-fit: cover;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgb(232 40 23 / 18%);
}

.xh-login-brand-text {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.xh-login-name {
  font-size: 20px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: 0.04em;
  color: var(--el-text-color-primary);
}

.xh-login-sub {
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.08em;
  color: var(--el-text-color-secondary);
}

.xh-login-divider {
  width: 32px;
  height: 2.5px;
  border-radius: 999px;
  background: var(--el-color-primary);
  opacity: 0.75;
}

.xh-login-intro__desc {
  margin: 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--el-text-color-secondary);
}

.xh-login-points {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 0;
  margin: 0;
  list-style: none;
}

.xh-login-points__item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.xh-login-points__check {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  font-size: 12px;
  font-weight: 700;
  color: #fff;
  background: var(--el-color-primary);
  border-radius: 6px;
  flex-shrink: 0;
}

.xh-login-form-panel {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 36px 40px;
}

.xh-login-form-wrap {
  width: 100%;
}

@keyframes xhLoginFadeUp {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 768px) {
  .xh-login-stage {
    padding: 16px 12px;
  }

  .xh-login-card {
    grid-template-columns: 1fr;
    max-width: 440px;
  }

  .xh-login-brand {
    gap: 16px;
    padding: 24px 22px 20px;
    border-right: none;
    border-bottom: 1px solid var(--el-border-color-lighter, #ebeef5);
  }

  .xh-login-points {
    display: none;
  }

  .xh-login-form-panel {
    padding: 24px 22px 28px;
  }
}
</style>
