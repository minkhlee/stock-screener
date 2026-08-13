import type {
  CompareResponse,
  FinancialsResponse,
  PricesResponse,
  ScreenerResponse,
  StockDetail,
  StockFilter,
  StockListItem,
} from '~/types/api'

export function useApi() {
  const config = useRuntimeConfig()
  const baseURL = config.public.apiBase as string

  async function apiFetch<T>(path: string, opts: Parameters<typeof $fetch<T>>[1] = {}) {
    return await $fetch<T>(path, {
      baseURL,
      ...opts,
    })
  }

  function cleanQuery(params?: Record<string, unknown>) {
    if (!params) return undefined
    const out: Record<string, string | number> = {}
    for (const [k, v] of Object.entries(params)) {
      if (v === undefined || v === null || v === '') continue
      out[k] = v as string | number
    }
    return Object.keys(out).length ? out : undefined
  }

  return {
    baseURL,
    health: () => apiFetch<{ status: string; database: string }>('/health'),
    screener: (strategy: string, filter: StockFilter = {}) =>
      apiFetch<ScreenerResponse>(`/screener/${strategy}`, { query: cleanQuery(filter as Record<string, unknown>) }),
    listStocks: (filter: StockFilter = {}) =>
      apiFetch<StockListItem[]>('/stocks', { query: cleanQuery(filter as Record<string, unknown>) }),
    stockDetail: (symbol: string) => apiFetch<StockDetail>(`/stocks/${symbol}`),
    financials: (symbol: string, periodType: 'year' | 'quarter' = 'year') =>
      apiFetch<FinancialsResponse>(`/stocks/${symbol}/financials`, {
        query: { period_type: periodType },
      }),
    prices: (symbol: string) => apiFetch<PricesResponse>(`/stocks/${symbol}/prices`),
    compare: (symbols: string[]) =>
      apiFetch<CompareResponse>('/compare', {
        method: 'POST',
        body: { symbols },
      }),
  }
}
