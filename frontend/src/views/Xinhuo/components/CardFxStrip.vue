<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { getCardFx, type CardFxPayload } from '@/api/xinhuo/cardFx'
import { useXinhuoAuthStore } from '@/store/modules/xinhuoAuth'

defineOptions({ name: 'CardFxStrip' })

const data = ref<CardFxPayload | null>(null)
const state = ref<'loading' | 'ok' | 'hidden' | 'error'>('loading')

function md(s: string | null) {
  if (!s) return ''
  const [, m, d] = s.split('-')
  return `${Number(m)}月${Number(d)}日`
}

async function load() {
  if (useXinhuoAuthStore().isGuest) {
    state.value = 'hidden'
    return
  }
  state.value = 'loading'
  try {
    const res = await getCardFx()
    data.value = res.data
    state.value = 'ok'
  } catch (e: any) {
    // 游客没有权限：整块不显示
    state.value = e?.response?.status === 403 || e?.response?.status === 401 ? 'hidden' : 'error'
  }
}

onMounted(load)
</script>

<template>
  <div v-if="state !== 'hidden'" class="fx-wrap mb-16px">
    <!-- 加载 / 错误 / 无数据态 -->
    <section
      v-if="state !== 'ok' || !data || !data.has_data"
      class="fx fx-jpy"
      aria-label="日元充值汇率"
    >
      <div class="fx-h">
        <span class="ic">¥</span>
        <template v-if="state === 'loading'">
          <span class="tt">日元充值</span>
          <span class="meta">加载中…</span>
        </template>
        <template v-else-if="state === 'error'">
          <span class="tt">日元充值</span>
          <span class="meta">汇率加载失败</span>
          <span class="sp"></span>
          <button type="button" class="tg" @click="load">重试</button>
        </template>
        <template v-else>
          <span class="tt">日元充值该充多少美元</span>
        </template>
      </div>
      <div v-if="state === 'ok' && data && !data.has_data" class="fx-empty">
        还没有汇率数据，请联系管理员执行一次取数
      </div>
    </section>

    <!-- 正常数据态：左 2/3 日元充值 + 右 1/3 美金兑换人民币 -->
    <div v-else class="fx-row">
      <section
        class="fx fx-jpy"
        :class="{ stale: data.is_stale }"
        aria-label="日元充值汇率"
      >
        <div class="fx-h">
          <span class="ic">¥</span>
          <span class="tt">日元充值该充多少美元</span>
          <span class="meta">
            <span class="pill">× <b>{{ data.factor_percent }}%</b></span>
            <span v-if="data.is_stale" class="fx-warn">
              ⚠️ 汇率已 {{ data.stale_days }} 天未更新，充值请多留余量（{{ md(data.rate_date) }}）
            </span>
            <span v-else>汇率日期 {{ md(data.rate_date) }}</span>
          </span>
        </div>
        <div class="fx-grid">
          <div v-for="it in data.items" :key="it.jpy" class="fx-it">
            <span class="j">{{ it.jpy.toLocaleString('en-US') }} 日元</span>
            <span class="u">{{ it.usd }}</span>
          </div>
        </div>
      </section>

      <section
        class="fx fx-usd"
        :class="{ stale: data.is_stale }"
        aria-label="美金兑换人民币"
      >
        <div class="fx-h">
          <span class="ic">$</span>
          <span class="tt">美金兑换人民币</span>
          <span class="sp"></span>
          <span class="pill pill-tag">实时</span>
        </div>
        <div class="fx-usd-body">
          <div class="fx-rate-box">
            <div class="fx-rate-top">
              <span>1 美元 (USD)</span>
              <span class="mono">{{ md(data.rate_date) }}</span>
            </div>
            <div class="fx-rate-main">
              <span class="fx-rate-num">{{ data.usd_cny ?? '—' }}</span>
              <span class="fx-rate-unit">人民币</span>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.fx-row {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  gap: 12px;
  align-items: stretch;
}

.fx {
  --card: #fff;
  --line: #e4e7ed;
  --muted: #6b7280;
  --ink2: #374151;
  --warn: #b45309;
  --warn-bg: #fff7e0;
  --warn-line: #f5d58a;
  --mono: ui-monospace, 'SF Mono', 'JetBrains Mono', Menlo, Consolas, monospace;

  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--g-bg);
  border: 1.5px solid var(--g);
  border-radius: 12px;
}

.fx-jpy {
  --g: #00704a;
  --house: #1e3932;
  --g-soft: #d4e9e2;
  --g-bg: #eef6f2;
}

.fx-usd {
  --g: #2563eb;
  --house: #1e3a8a;
  --g-soft: #bfdbfe;
  --g-bg: #eff6ff;
}

:global(html.dark) .fx {
  --card: #1d1e1f;
  --line: #2a312e;
  --muted: #9ca3af;
  --ink2: #d1d5db;
  --warn: #fbbf24;
  --warn-bg: #2e2610;
  --warn-line: #6b5520;
}

:global(html.dark) .fx-jpy {
  --g: #2fa37a;
  --house: #a7e3c9;
  --g-soft: #173a2e;
  --g-bg: #122a21;
}

:global(html.dark) .fx-usd {
  --g: #60a5fa;
  --house: #bfdbfe;
  --g-soft: #1e3a5f;
  --g-bg: #122036;
}

.fx-h {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
}

.fx-h .ic {
  display: flex;
  width: 26px;
  height: 26px;
  font-size: 14px;
  font-weight: 700;
  color: #fff;
  background: var(--g);
  border-radius: 7px;
  flex: none;
  align-items: center;
  justify-content: center;
}

.fx-h .tt {
  font-size: 15px;
  font-weight: 800;
  color: var(--house);
}

.fx-h .meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--muted);
}

.fx-h .pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 9px;
  font-family: var(--mono);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  color: var(--ink2);
  white-space: nowrap;
  background: var(--card);
  border: 1px solid var(--g-soft);
  border-radius: 999px;
}

.fx-h .pill b {
  color: var(--g);
}

.fx-h .pill-tag {
  font-family: inherit;
  font-weight: 600;
  color: var(--g);
}

.fx-h .sp {
  flex: 1;
}

.fx-h .tg {
  min-height: 28px;
  padding: 0 10px;
  font-size: 12px;
  color: var(--g);
  white-space: nowrap;
  cursor: pointer;
  background: var(--card);
  border: 1px solid var(--g-soft);
  border-radius: 8px;
}

.fx-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 6px;
  padding: 0 12px 10px;
  flex: 1;
}

.fx-it {
  display: flex;
  min-width: 0;
  padding: 5px 8px;
  background: var(--card);
  border: 1px solid var(--line);
  border-left: 3.5px solid var(--g);
  border-radius: 7px;
  flex-direction: column;
  justify-content: center;
  gap: 1px;
}

.fx-it .j {
  font-family: var(--mono);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  color: var(--muted);
  white-space: nowrap;
}

.fx-it .u {
  font-family: var(--mono);
  font-size: 19px;
  font-variant-numeric: tabular-nums;
  font-weight: 800;
  line-height: 1.15;
  color: var(--g);
  white-space: nowrap;
}

.fx-usd-body {
  display: flex;
  padding: 0 12px 10px;
  flex: 1;
}

.fx-rate-box {
  display: flex;
  width: 100%;
  padding: 10px 14px;
  background: var(--card);
  border: 1px solid var(--line);
  border-left: 3.5px solid var(--g);
  border-radius: 8px;
  flex-direction: column;
  justify-content: center;
  gap: 6px;
}

.fx-rate-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 12px;
  color: var(--muted);
}

.fx-rate-top .mono {
  font-family: var(--mono);
  font-variant-numeric: tabular-nums;
}

.fx-rate-main {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}

.fx-rate-num {
  font-family: var(--mono);
  font-size: 32px;
  font-variant-numeric: tabular-nums;
  font-weight: 800;
  line-height: 1.05;
  color: var(--g);
}

.fx-rate-unit {
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
}

.fx.stale {
  background: var(--warn-bg);
  border-color: var(--warn-line);
}

.fx.stale .fx-h .ic {
  background: var(--warn);
}

.fx-warn {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 700;
  color: var(--warn);
}

.fx-empty {
  padding: 0 12px 10px;
  font-size: 14px;
  color: var(--muted);
}

@media (width <= 640px) {
  .fx-row {
    grid-template-columns: 1fr;
  }

  .fx-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-rows: repeat(5, auto);
    grid-auto-flow: column;
  }

  .fx-it .u {
    font-size: 18px;
  }

  .fx-rate-num {
    font-size: 28px;
  }
}
</style>
