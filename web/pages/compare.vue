<script setup lang="ts">
const api = useApi()
const input = ref('FPT, VNM, VCB')
const loading = ref(false)
const errorMsg = ref('')
const items = ref<Awaited<ReturnType<typeof api.compare>>['items']>([])

const metricKeys = ['pe', 'pb', 'roe', 'dividend_yield', 'net_margin', 'debt_to_equity']

async function runCompare() {
  const symbols = input.value
    .split(/[,\s]+/)
    .map((s) => s.trim().toUpperCase())
    .filter(Boolean)
  if (symbols.length < 2) {
    errorMsg.value = 'Nhập ít nhất 2 mã cổ phiếu'
    return
  }
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await api.compare(symbols)
    items.value = res.items
  } catch (e) {
    errorMsg.value = String(e)
  } finally {
    loading.value = false
  }
}

const { formatNumber } = useFormat()

function metricValue(raw: unknown) {
  if (raw === undefined || raw === null) return '—'
  if (typeof raw === 'number') return formatNumber(raw, 2)
  return String(raw)
}

onMounted(() => {
  runCompare()
})
</script>

<template>
  <div>
    <PageHeader title="So sánh cổ phiếu" subtitle="Đối chiếu 2–5 mã cạnh nhau" />

    <div class="card mb-6 flex flex-col gap-3 p-4 sm:flex-row">
      <input
        v-model="input"
        class="input flex-1"
        placeholder="FPT, VNM, VCB"
        @keyup.enter="runCompare"
      />
      <button type="button" class="btn-primary" :disabled="loading" @click="runCompare">
        {{ loading ? 'Đang so sánh…' : 'So sánh' }}
      </button>
    </div>

    <p v-if="errorMsg" class="mb-4 text-sm text-[var(--color-grade-d)]">{{ errorMsg }}</p>

    <div v-if="items.length" class="card overflow-x-auto">
      <table class="min-w-full text-sm">
        <thead class="bg-black/[0.03] text-xs uppercase text-[var(--color-muted)]">
          <tr>
            <th class="px-4 py-3 text-left">Chỉ tiêu</th>
            <th v-for="item in items" :key="item.symbol" class="px-4 py-3 text-left">
              <NuxtLink :to="`/stocks/${item.symbol}`" class="font-bold text-[var(--color-brand)] hover:underline">
                {{ item.symbol }}
              </NuxtLink>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr class="border-t border-black/5">
            <td class="px-4 py-3 font-medium">Tên</td>
            <td v-for="item in items" :key="`${item.symbol}-name`" class="px-4 py-3">
              {{ item.name || '—' }}
            </td>
          </tr>
          <tr class="border-t border-black/5">
            <td class="px-4 py-3 font-medium">Điểm tổng</td>
            <td v-for="item in items" :key="`${item.symbol}-score`" class="px-4 py-3 font-semibold">
              {{ item.scores.overall != null ? Math.round(item.scores.overall) : '—' }}
            </td>
          </tr>
          <tr v-for="key in metricKeys" :key="key" class="border-t border-black/5">
            <td class="px-4 py-3 font-medium uppercase">{{ key }}</td>
            <td v-for="item in items" :key="`${item.symbol}-${key}`" class="px-4 py-3">
              {{ metricValue(item.metrics[key]) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
