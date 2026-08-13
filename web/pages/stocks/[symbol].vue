<script setup lang="ts">
const route = useRoute()
const api = useApi()
const { formatPrice, formatPercent, formatRatio, recoLabel, gradeClass } = useFormat()

const symbol = computed(() => String(route.params.symbol || '').toUpperCase())

const { data, pending, error, refresh } = await useAsyncData(
  () => `stock-${symbol.value}`,
  () => api.stockDetail(symbol.value),
  { watch: [symbol] },
)

const { data: financials } = await useAsyncData(
  () => `fin-${symbol.value}`,
  () => api.financials(symbol.value),
  { watch: [symbol] },
)

const { data: prices } = await useAsyncData(
  () => `prices-${symbol.value}`,
  () => api.prices(symbol.value),
  { watch: [symbol] },
)

const overall = computed(() => data.value?.scores.find((s) => s.strategy === 'overall'))

const metricKeys = [
  'pe',
  'pb',
  'roe',
  'roa',
  'dividend_yield',
  'debt_to_equity',
  'gross_margin',
  'net_margin',
]

function metricDisplay(key: string, value?: number | null) {
  if (value == null) return '—'
  if (
    key.includes('margin') ||
    key.includes('roe') ||
    key.includes('roa') ||
    key.includes('yield') ||
    key.includes('debt')
  ) {
    return formatPercent(value)
  }
  return formatRatio(value)
}
</script>

<template>
  <div>
    <div v-if="pending" class="card p-10 text-center text-sm text-[var(--color-muted)]">Đang tải…</div>
    <ErrorState v-else-if="error" :message="String(error)" :on-retry="() => refresh()" />
    <template v-else-if="data">
      <PageHeader :title="data.company.symbol" :subtitle="data.company.name || ''">
        <template #actions>
          <NuxtLink to="/" class="btn-ghost">← Danh sách</NuxtLink>
        </template>
      </PageHeader>

      <p class="mb-4 text-sm text-[var(--color-muted)]">
        {{ data.company.exchange || '—' }} · {{ data.company.industry || '—' }}
      </p>

      <div v-if="overall" class="card mb-6 p-5">
        <div class="mb-4 flex flex-wrap items-center gap-3">
          <span class="rounded-xl px-3 py-2 text-lg font-bold" :class="gradeClass(overall.grade)">
            {{ overall.grade }} · {{ Math.round(overall.total_score) }}
          </span>
          <span class="rounded-full bg-black/5 px-3 py-1 text-sm font-medium">
            {{ recoLabel(overall.recommendation) }}
          </span>
        </div>
        <dl class="grid gap-2 text-sm sm:grid-cols-2">
          <div class="flex justify-between gap-4 border-b border-black/5 py-2">
            <dt class="text-[var(--color-muted)]">Giá hiện tại</dt>
            <dd class="font-semibold">{{ formatPrice(overall.current_price) }}</dd>
          </div>
          <div class="flex justify-between gap-4 border-b border-black/5 py-2">
            <dt class="text-[var(--color-muted)]">Giá khuyến nghị</dt>
            <dd class="font-semibold text-right">
              {{ formatPrice(overall.fair_value_low) }}
              – {{ formatPrice(overall.fair_value) }}
              – {{ formatPrice(overall.fair_value_high) }}
            </dd>
          </div>
          <div class="flex justify-between gap-4 border-b border-black/5 py-2">
            <dt class="text-[var(--color-muted)]">Biên an toàn</dt>
            <dd class="font-semibold">{{ formatPercent(overall.margin_of_safety) }}</dd>
          </div>
        </dl>
        <p v-if="data.recommendation_summary" class="mt-3 text-xs text-[var(--color-muted)]">
          {{ data.recommendation_summary }}
        </p>
      </div>

      <div class="mb-6 grid gap-6 lg:grid-cols-2">
        <div class="card p-5">
          <h2 class="mb-3 font-semibold">Điểm theo chiến lược</h2>
          <ScoreRadar :scores="data.scores" />
        </div>
        <div class="card p-5">
          <h2 class="mb-3 font-semibold">Chỉ số chính</h2>
          <div class="flex flex-wrap gap-2">
            <span
              v-for="key in metricKeys"
              :key="key"
              class="rounded-full bg-black/5 px-3 py-1.5 text-xs font-medium"
            >
              {{ key.toUpperCase() }}:
              {{ metricDisplay(key, data.metrics[key] ?? data.latest_ratios[key]) }}
            </span>
          </div>
        </div>
      </div>

      <div class="mb-6 card p-5">
        <h2 class="mb-3 font-semibold">Doanh thu & lợi nhuận</h2>
        <FinancialChart :series="financials?.series || []" />
      </div>

      <div class="card p-5">
        <h2 class="mb-3 font-semibold">Giá lịch sử</h2>
        <PriceChart :prices="prices?.prices || []" />
      </div>
    </template>
  </div>
</template>
