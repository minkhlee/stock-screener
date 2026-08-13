<script setup lang="ts">
const api = useApi()
const view = ref<'table' | 'cards'>('table')

const { data, pending, error, refresh } = await useAsyncData('screener-overall', () =>
  api.screener('overall', { limit: 50 }),
)
</script>

<template>
  <div>
    <PageHeader
      title="Cổ phiếu tốt"
      subtitle="Xếp hạng theo điểm tổng hợp từ 4 chiến lược đầu tư"
    >
      <template #actions>
        <div class="flex gap-2">
          <button type="button" class="btn-ghost" :class="view === 'table' && 'ring-2 ring-[var(--color-brand)]'" @click="view = 'table'">
            Bảng
          </button>
          <button type="button" class="btn-ghost" :class="view === 'cards' && 'ring-2 ring-[var(--color-brand)]'" @click="view = 'cards'">
            Thẻ
          </button>
          <button type="button" class="btn-primary" :disabled="pending" @click="refresh()">
            Làm mới
          </button>
        </div>
      </template>
    </PageHeader>

    <ErrorState
      v-if="error"
      :message="String(error)"
      :on-retry="() => refresh()"
    />

    <div v-else-if="pending" class="card p-10 text-center text-sm text-[var(--color-muted)]">
      Đang tải dữ liệu…
    </div>

    <div v-else-if="!data?.items?.length" class="card p-10 text-center text-sm text-[var(--color-muted)]">
      Chưa có dữ liệu chấm điểm. Hãy chạy
      <code class="rounded bg-black/5 px-1">python -m ingestion.seed_demo</code>
      trên backend.
    </div>

    <template v-else>
      <p class="mb-4 text-sm text-[var(--color-muted)]">
        {{ data.total }} mã
        <span v-if="data.as_of_date"> · cập nhật {{ data.as_of_date }}</span>
      </p>

      <StockTable v-if="view === 'table'" :items="data.items" />
      <div v-else class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <StockCard v-for="item in data.items" :key="item.symbol" :item="item" />
      </div>
    </template>
  </div>
</template>
