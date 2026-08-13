<script setup lang="ts">
import type { StockListItem } from '~/types/api'

defineProps<{ items: StockListItem[] }>()
const { formatPrice, formatRatio, formatPercent, recoLabel, gradeClass } = useFormat()
</script>

<template>
  <div class="card overflow-hidden">
    <div class="overflow-x-auto">
      <table class="min-w-full text-left text-sm">
        <thead class="bg-black/[0.03] text-xs uppercase tracking-wide text-[var(--color-muted)]">
          <tr>
            <th class="px-4 py-3 font-medium">Mã</th>
            <th class="px-4 py-3 font-medium">Điểm</th>
            <th class="px-4 py-3 font-medium">Hạng</th>
            <th class="px-4 py-3 font-medium">Giá</th>
            <th class="px-4 py-3 font-medium">Giá KN</th>
            <th class="px-4 py-3 font-medium">P/E</th>
            <th class="px-4 py-3 font-medium">ROE</th>
            <th class="px-4 py-3 font-medium">Cổ tức</th>
            <th class="px-4 py-3 font-medium">KN</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="item in items"
            :key="item.symbol"
            class="border-t border-black/5 transition hover:bg-[var(--color-brand)]/[0.04]"
          >
            <td class="px-4 py-3">
              <NuxtLink :to="`/stocks/${item.symbol}`" class="font-semibold text-[var(--color-brand)] hover:underline">
                {{ item.symbol }}
              </NuxtLink>
              <div class="text-xs text-[var(--color-muted)]">{{ item.name }}</div>
            </td>
            <td class="px-4 py-3 font-semibold">
              {{ item.overall_score != null ? Math.round(item.overall_score) : '—' }}
            </td>
            <td class="px-4 py-3">
              <span class="rounded-lg px-2 py-1 text-xs font-bold" :class="gradeClass(item.grade)">
                {{ item.grade || '—' }}
              </span>
            </td>
            <td class="px-4 py-3">{{ formatPrice(item.current_price) }}</td>
            <td class="px-4 py-3">{{ formatPrice(item.fair_value) }}</td>
            <td class="px-4 py-3">{{ formatRatio(item.pe) }}</td>
            <td class="px-4 py-3">{{ formatPercent(item.roe) }}</td>
            <td class="px-4 py-3">{{ formatPercent(item.dividend_yield) }}</td>
            <td class="px-4 py-3">{{ recoLabel(item.recommendation) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
