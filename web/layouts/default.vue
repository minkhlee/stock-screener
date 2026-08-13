<template>
  <div class="min-h-screen">
    <AppNav />
    <main class="mx-auto max-w-7xl px-4 pb-16 pt-6 sm:px-6 lg:px-8">
      <slot />
    </main>
    <footer class="border-t border-black/5 bg-white/60 py-6 text-center text-xs text-[var(--color-muted)]">
      Thông tin chỉ mang tính tham khảo, không phải khuyến nghị đầu tư.
    </footer>
  </div>
</template>
