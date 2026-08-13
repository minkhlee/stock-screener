<script setup lang="ts">
import { STRATEGY_LABELS, type StrategyKey } from '~/types/api'

const route = useRoute()
const api = useApi()
const strategy = computed(() => String(route.params.strategy || 'overall') as StrategyKey)
const label = computed(() => STRATEGY_LABELS[strategy.value] || strategy.value)

const { data, pending, error, refresh } = await useAsyncData(
  () => `screener-${strategy.value}`,
  () => api.screener(strategy.value, { limit: 50 }),
  { watch: [strategy] },
)
</script>

<template>
  <div>
    <PageHeader
      :title="`Chiến lược: ${label}`"
      subtitle="Danh sách xếp theo điểm của bộ tiêu chí này"
    >
      <template #actions>
        <NuxtLink to="/strategies" class="btn-ghost">← Tất cả chiến lược</NuxtLink>
        <button type="button" class="btn-primary" :disabled="pending" @click="refresh()">Làm mới</button>
      </template>
    </PageHeader>

    <ErrorState v-if="error" :message="String(error)" :on-retry="() => refresh()" />
    <div v-else-if="pending" class="card p-10 text-center text-sm text-[var(--color-muted)]">Đang tải…</div>
    <div v-else-if="!data?.items?.length" class="card p-10 text-center text-sm text-[var(--color-muted)]">
      Không có kết quả.
    </div>
    <template v-else>
      <p class="mb-4 text-sm text-[var(--color-muted)]">{{ data.total }} mã</p>
      <StockTable :items="data.items" />
    </template>
  </div>
</template>
