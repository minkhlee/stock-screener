<script setup lang="ts">
import type { StockListItem } from '~/types/api'

const props = defineProps<{ item: StockListItem }>()
const { formatPrice, recoLabel, gradeClass } = useFormat()
</script>

<template>
  <NuxtLink
    :to="`/stocks/${props.item.symbol}`"
    class="card flex items-center gap-3 p-4 transition hover:-translate-y-0.5 hover:shadow-md"
  >
    <div
      class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-lg font-bold"
      :class="gradeClass(props.item.grade)"
    >
      {{ props.item.grade || '—' }}
    </div>
    <div class="min-w-0 flex-1">
      <div class="flex flex-wrap items-center gap-2">
        <span class="font-bold">{{ props.item.symbol }}</span>
        <span
          v-if="props.item.exchange"
          class="rounded-md bg-black/5 px-1.5 py-0.5 text-[11px] text-[var(--color-muted)]"
        >
          {{ props.item.exchange }}
        </span>
      </div>
      <div class="truncate text-sm text-[var(--color-muted)]">{{ props.item.name || '—' }}</div>
      <div class="mt-1 text-xs text-[var(--color-muted)]">
        Giá: {{ formatPrice(props.item.current_price) }}
        <span v-if="props.item.fair_value"> · KN: {{ formatPrice(props.item.fair_value) }}</span>
        <span v-if="props.item.recommendation"> · {{ recoLabel(props.item.recommendation) }}</span>
      </div>
    </div>
    <div class="text-right">
      <div class="text-xl font-bold">
        {{ props.item.overall_score != null ? Math.round(props.item.overall_score) : '—' }}
      </div>
      <div class="text-[11px] text-[var(--color-muted)]">điểm</div>
    </div>
  </NuxtLink>
</template>
