<script setup lang="ts">
const api = useApi()

const form = reactive({
  q: '',
  exchange: '',
  min_score: '',
  min_roe: '',
  max_pe: '',
  min_dividend_yield: '',
})

const applied = ref({ ...form })
const trigger = ref(0)

function apply() {
  applied.value = { ...form }
  trigger.value += 1
}

const { data, pending, error, refresh } = await useAsyncData(
  'filtered-stocks',
  () =>
    api.listStocks({
      q: applied.value.q || undefined,
      exchange: applied.value.exchange || undefined,
      min_score: applied.value.min_score ? Number(applied.value.min_score) : undefined,
      min_roe: applied.value.min_roe ? Number(applied.value.min_roe) : undefined,
      max_pe: applied.value.max_pe ? Number(applied.value.max_pe) : undefined,
      min_dividend_yield: applied.value.min_dividend_yield
        ? Number(applied.value.min_dividend_yield)
        : undefined,
      limit: 100,
    }),
  { watch: [trigger] },
)
</script>

<template>
  <div>
    <PageHeader title="Bộ lọc tùy chỉnh" subtitle="Đặt điều kiện P/E, ROE, cổ tức, sàn…" />

    <form class="card mb-6 grid gap-4 p-4 sm:grid-cols-2 lg:grid-cols-3" @submit.prevent="apply">
      <div>
        <label class="label">Tìm mã / tên</label>
        <input v-model="form.q" class="input" placeholder="FPT, Vinamilk…" />
      </div>
      <div>
        <label class="label">Sàn</label>
        <select v-model="form.exchange" class="input">
          <option value="">Tất cả</option>
          <option value="HOSE">HOSE</option>
          <option value="HNX">HNX</option>
          <option value="UPCOM">UPCOM</option>
        </select>
      </div>
      <div>
        <label class="label">Điểm tối thiểu</label>
        <input v-model="form.min_score" class="input" type="number" placeholder="70" />
      </div>
      <div>
        <label class="label">ROE tối thiểu</label>
        <input v-model="form.min_roe" class="input" type="number" step="0.01" placeholder="0.15" />
      </div>
      <div>
        <label class="label">P/E tối đa</label>
        <input v-model="form.max_pe" class="input" type="number" step="0.1" placeholder="15" />
      </div>
      <div>
        <label class="label">Cổ tức tối thiểu</label>
        <input v-model="form.min_dividend_yield" class="input" type="number" step="0.01" placeholder="0.05" />
      </div>
      <div class="sm:col-span-2 lg:col-span-3">
        <button type="submit" class="btn-primary w-full sm:w-auto">Áp dụng bộ lọc</button>
      </div>
    </form>

    <ErrorState v-if="error" :message="String(error)" :on-retry="() => refresh()" />
    <div v-else-if="pending" class="card p-10 text-center text-sm text-[var(--color-muted)]">Đang lọc…</div>
    <div v-else-if="!data?.length" class="card p-10 text-center text-sm text-[var(--color-muted)]">
      Không có kết quả phù hợp.
    </div>
    <template v-else>
      <p class="mb-4 text-sm text-[var(--color-muted)]">{{ data.length }} kết quả</p>
      <StockTable :items="data" />
    </template>
  </div>
</template>
