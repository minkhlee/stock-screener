<script setup lang="ts">
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from 'chart.js'
import { Line } from 'vue-chartjs'
import type { PricePoint } from '~/types/api'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Filler, Tooltip, Legend)

const props = defineProps<{ prices: PricePoint[] }>()

const valid = computed(() => props.prices.filter((p) => p.close != null))

const chartData = computed(() => ({
  labels: valid.value.map((p) => p.trade_date),
  datasets: [
    {
      label: 'Giá đóng cửa',
      data: valid.value.map((p) => p.close as number),
      borderColor: '#0b6e4f',
      backgroundColor: 'rgba(11, 110, 79, 0.12)',
      fill: true,
      tension: 0.25,
      pointRadius: 0,
      borderWidth: 2,
    },
  ],
}))

const options = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    x: {
      ticks: { maxTicksLimit: 6 },
      grid: { display: false },
    },
    y: { grid: { color: 'rgba(0,0,0,0.06)' } },
  },
}
</script>

<template>
  <div v-if="!valid.length" class="py-8 text-center text-sm text-[var(--color-muted)]">Chưa có dữ liệu giá</div>
  <div v-else class="h-56">
    <Line :data="chartData" :options="options" />
  </div>
</template>
