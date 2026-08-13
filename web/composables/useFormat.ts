export function useFormat() {
  const numberFmt = new Intl.NumberFormat('vi-VN')
  const percentFmt = new Intl.NumberFormat('vi-VN', {
    style: 'percent',
    maximumFractionDigits: 1,
  })

  function formatNumber(value?: number | null, digits = 0) {
    if (value === undefined || value === null || Number.isNaN(value)) return '—'
    return new Intl.NumberFormat('vi-VN', {
      maximumFractionDigits: digits,
      minimumFractionDigits: digits,
    }).format(value)
  }

  function formatPrice(value?: number | null) {
    if (value === undefined || value === null) return '—'
    return numberFmt.format(Math.round(value))
  }

  function formatPercent(value?: number | null, assumeRatio = true) {
    if (value === undefined || value === null) return '—'
    const v = assumeRatio && Math.abs(value) <= 1.5 ? value : value / 100
    return percentFmt.format(v)
  }

  function formatRatio(value?: number | null, digits = 2) {
    return formatNumber(value, digits)
  }

  function recoLabel(reco?: string | null) {
    switch (reco) {
      case 'buy':
        return 'Mua'
      case 'hold':
        return 'Theo dõi'
      case 'avoid':
        return 'Tránh'
      default:
        return reco || '—'
    }
  }

  function gradeClass(grade?: string | null) {
    switch (grade) {
      case 'A':
        return 'text-[var(--color-grade-a)] bg-[var(--color-grade-a)]/15'
      case 'B':
        return 'text-[var(--color-grade-b)] bg-[var(--color-grade-b)]/15'
      case 'C':
        return 'text-[var(--color-grade-c)] bg-[var(--color-grade-c)]/15'
      default:
        return 'text-[var(--color-grade-d)] bg-[var(--color-grade-d)]/15'
    }
  }

  return {
    formatNumber,
    formatPrice,
    formatPercent,
    formatRatio,
    recoLabel,
    gradeClass,
  }
}
