<script setup lang="ts">
defineProps<{ message: string; onRetry?: () => void }>()
</script>

<template>
  <div class="card flex flex-col items-center gap-3 p-10 text-center">
    <div class="text-sm font-semibold text-[var(--color-brand)]">Không kết nối được API</div>
    <p class="max-w-lg text-sm text-[var(--color-muted)]">{{ message }}</p>
    <button v-if="onRetry" type="button" class="btn-primary" @click="onRetry">Thử lại</button>
    <p class="text-xs text-[var(--color-muted)]">
      Kiểm tra backend tại <code class="rounded bg-black/5 px-1">NUXT_PUBLIC_API_BASE</code>
      (mặc định http://localhost:8000)
    </p>
  </div>
</template>
