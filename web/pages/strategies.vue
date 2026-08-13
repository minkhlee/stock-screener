<script setup lang="ts">
import { STRATEGY_DESCRIPTIONS, STRATEGY_LABELS, type StrategyKey } from '~/types/api'

const strategies = (['value', 'growth', 'dividend', 'quality'] as const).map((key) => ({
  key,
  label: STRATEGY_LABELS[key as StrategyKey],
  description: STRATEGY_DESCRIPTIONS[key],
}))
</script>

<template>
  <div>
    <PageHeader
      title="Chiến lược đầu tư"
      subtitle="Chọn bộ tiêu chí để xem danh sách cổ phiếu phù hợp"
    />

    <div class="grid gap-4 sm:grid-cols-2">
      <NuxtLink
        v-for="s in strategies"
        :key="s.key"
        :to="`/screener/${s.key}`"
        class="card group p-5 transition hover:-translate-y-0.5 hover:shadow-md"
      >
        <div class="mb-3 flex items-center justify-between">
          <h2 class="text-lg font-bold">{{ s.label }}</h2>
          <span class="text-[var(--color-brand)] opacity-0 transition group-hover:opacity-100">→</span>
        </div>
        <p class="text-sm text-[var(--color-muted)]">{{ s.description }}</p>
      </NuxtLink>
    </div>
  </div>
</template>
