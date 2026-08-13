<script setup lang="ts">
import {
  Chart as ChartJS,
  RadialLinearScale,
  PointElement,
  LineElement,
  Filler,
  Tooltip,
  Legend,
} from 'chart.js'
import { Radar } from 'vue-chartjs'
import type { ScoreSummary } from '~/types/api'

ChartJS.register(RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend)

const props = defineProps<{ scores: ScoreSummary[] }>()

const keys = ['value', 'growth', 'dividend', 'quality'] as const
const labels = ['Giá trị', 'Tăng trưởng', 'Cổ tức', 'Chất lượng']

const chartData = computed(() => {
  const map = Object.fromEntries(props.scores.map((s) => [s.strategy, s.total_score]))
  return {
    labels: [...labels],
    datasets: [
      {
        label: 'Điểm',
        data: keys.map((k) => map[k] ?? 0),
        backgroundColor: 'rgba(11, 110, 79, 0.25)',
        borderColor: '#0b6e4f',
        borderWidth: 2,
        pointBackgroundColor: '#0b6e4f',
      },
    ],
  }
})

const options = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    r: {
      min: 0,
      max: 100,
      ticks: { display: false },
      grid: { color: 'rgba(0,0,0,0.08)' },
      angleLines: { color: 'rgba(0,0,0,0.08)' },
      pointLabels: { font: { size: 12, family: 'Be Vietnam Pro' } },
    },
  },
  plugins: { legend: { display: false } },
}
</script>

<template>
  <div class="h-64">
    <Radar :data="chartData" :options="options" />
  </div>
</template>
