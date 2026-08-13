<script setup lang="ts">
const route = useRoute()

const links = [
  { to: '/', label: 'Top', match: (p: string) => p === '/' },
  { to: '/strategies', label: 'Chiến lược', match: (p: string) => p.startsWith('/strategies') || p.startsWith('/screener') },
  { to: '/filter', label: 'Bộ lọc', match: (p: string) => p.startsWith('/filter') },
  { to: '/compare', label: 'So sánh', match: (p: string) => p.startsWith('/compare') },
]
</script>

<template>
  <header class="sticky top-0 z-40 border-b border-black/5 bg-white/80 backdrop-blur">
    <div class="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8">
      <NuxtLink to="/" class="flex items-center gap-2">
        <span class="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--color-brand)] text-sm font-bold text-white">
          SS
        </span>
        <div class="leading-tight">
          <div class="text-sm font-bold tracking-tight">Stock Screener</div>
          <div class="text-[11px] text-[var(--color-muted)]">Cổ phiếu VN · cơ bản</div>
        </div>
      </NuxtLink>

      <nav class="hidden items-center gap-1 md:flex">
        <NuxtLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="rounded-lg px-3 py-2 text-sm font-medium transition"
          :class="link.match(route.path) ? 'bg-[var(--color-brand)]/10 text-[var(--color-brand)]' : 'text-[var(--color-muted)] hover:bg-black/5'"
        >
          {{ link.label }}
        </NuxtLink>
      </nav>

      <a
        href="http://localhost:8000/docs"
        target="_blank"
        rel="noopener"
        class="btn-ghost hidden text-xs sm:inline-flex"
      >
        API Docs
      </a>
    </div>

    <nav class="flex gap-1 overflow-x-auto border-t border-black/5 px-2 py-2 md:hidden">
      <NuxtLink
        v-for="link in links"
        :key="link.to"
        :to="link.to"
        class="whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium"
        :class="link.match(route.path) ? 'bg-[var(--color-brand)]/10 text-[var(--color-brand)]' : 'text-[var(--color-muted)]'"
      >
        {{ link.label }}
      </NuxtLink>
    </nav>
  </header>
</template>
