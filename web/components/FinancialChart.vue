<script setup lang="ts">
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js'
import { Bar } from 'vue-chartjs'
import type { FinancialSeries } from '~/types/api'

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend)

const props = defineProps<{ series: FinancialSeries[] }>()

const chartData = computed(() => {
  const revenue = props.series.find((s) => s.item_key === 'revenue')
  const profit = props.series.find((s) => s.item_key === 'net_profit')
  const periods = revenue?.points.map((p) => p.period) ?? []
  const profitMap = Object.fromEntries((profit?.points ?? []).map((p) => [p.period, p.value ?? 0]))

  return {
    labels: periods,
    datasets: [
      {
        label: 'Doanh thu (tỷ)',
        data: (revenue?.points ?? []).map((p) => Math.abs((p.value ?? 0) / 1e9)),
        backgroundColor: '#0b6e4f',
        borderRadius: 6,
      },
      {
        label: 'LNST (tỷ)',
        data: periods.map((p) => Math.abs((profitMap[p] ?? 0) / 1e9)),
        backgroundColor: '#2f80ed',
        borderRadius: 6,
      },
    ],
  }
})

const options = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom' as const },
  },
  scales: {
    x: { grid: { display: false } },
    y: { grid: { color: 'rgba(0,0,0,0.06)' } },
  },
}

const empty = computed(() => !props.series.some((s) => s.item_key === 'revenue' && s.points.length))
</script>

<template>
  <div v-if="empty" class="py-8 text-center text-sm text-[var(--color-muted)]">Chưa có dữ liệu BCTC</div>
  <div v-else class="h-64">
    <Bar :data="chartData" :options="options" />
  </div>
</template>
