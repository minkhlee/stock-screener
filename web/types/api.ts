export type StrategyKey = 'overall' | 'value' | 'growth' | 'dividend' | 'quality'

export interface StockListItem {
  symbol: string
  name?: string | null
  exchange?: string | null
  industry?: string | null
  current_price?: number | null
  pe?: number | null
  pb?: number | null
  roe?: number | null
  dividend_yield?: number | null
  overall_score?: number | null
  grade?: string | null
  recommendation?: string | null
  fair_value?: number | null
  margin_of_safety?: number | null
}

export interface ScoreSummary {
  strategy: string
  total_score: number
  grade: string
  recommendation?: string | null
  fair_value?: number | null
  fair_value_low?: number | null
  fair_value_high?: number | null
  current_price?: number | null
  margin_of_safety?: number | null
  component_scores?: Record<string, number> | null
  as_of_date: string
}

export interface StockDetail {
  company: {
    symbol: string
    name?: string | null
    exchange?: string | null
    industry?: string | null
    sector?: string | null
  }
  scores: ScoreSummary[]
  metrics: Record<string, number | null>
  latest_ratios: Record<string, number | null>
  recommendation_summary?: string | null
}

export interface FinancialSeries {
  item_key: string
  item_label?: string | null
  points: Array<{ period: string; value?: number | null }>
}

export interface FinancialsResponse {
  symbol: string
  period_type: string
  series: FinancialSeries[]
}

export interface PricePoint {
  trade_date: string
  open?: number | null
  high?: number | null
  low?: number | null
  close?: number | null
  volume?: number | null
}

export interface PricesResponse {
  symbol: string
  prices: PricePoint[]
}

export interface ScreenerResponse {
  strategy: string
  as_of_date?: string | null
  items: StockListItem[]
  total: number
}

export interface CompareItem {
  symbol: string
  name?: string | null
  metrics: Record<string, number | null | string>
  scores: Record<string, number>
}

export interface CompareResponse {
  items: CompareItem[]
}

export interface StockFilter {
  q?: string
  exchange?: string
  industry?: string
  min_score?: number
  min_roe?: number
  max_pe?: number
  min_dividend_yield?: number
  limit?: number
  offset?: number
}

export const STRATEGY_LABELS: Record<StrategyKey, string> = {
  overall: 'Tổng hợp',
  value: 'Giá trị',
  growth: 'Tăng trưởng',
  dividend: 'Cổ tức',
  quality: 'Chất lượng',
}

export const STRATEGY_DESCRIPTIONS: Record<Exclude<StrategyKey, 'overall'>, string> = {
  value: 'P/E, P/B thấp so với thị trường, ROE cao, nợ thấp',
  growth: 'CAGR doanh thu/LN cao, biên lợi nhuận mở rộng',
  dividend: 'Tỷ suất cổ tức cao và ổn định, payout hợp lý',
  quality: 'ROE, ROA, tăng trưởng EPS, dòng tiền dương',
}
