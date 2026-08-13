from datetime import date
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    name: Optional[str] = None
    exchange: Optional[str] = None
    industry: Optional[str] = None
    sector: Optional[str] = None


class ScoreSummary(BaseModel):
    strategy: str
    total_score: float
    grade: str
    recommendation: Optional[str] = None
    fair_value: Optional[float] = None
    fair_value_low: Optional[float] = None
    fair_value_high: Optional[float] = None
    current_price: Optional[float] = None
    margin_of_safety: Optional[float] = None
    component_scores: Optional[dict[str, float]] = None
    as_of_date: date


class StockListItem(BaseModel):
    symbol: str
    name: Optional[str] = None
    exchange: Optional[str] = None
    industry: Optional[str] = None
    current_price: Optional[float] = None
    pe: Optional[float] = None
    pb: Optional[float] = None
    roe: Optional[float] = None
    dividend_yield: Optional[float] = None
    overall_score: Optional[float] = None
    grade: Optional[str] = None
    recommendation: Optional[str] = None
    fair_value: Optional[float] = None
    margin_of_safety: Optional[float] = None


class StockDetail(BaseModel):
    company: CompanyOut
    scores: list[ScoreSummary] = Field(default_factory=list)
    metrics: dict[str, Optional[float]] = Field(default_factory=dict)
    latest_ratios: dict[str, Optional[float]] = Field(default_factory=dict)
    recommendation_summary: Optional[str] = None


class FinancialSeriesPoint(BaseModel):
    period: str
    value: Optional[float] = None


class FinancialSeries(BaseModel):
    item_key: str
    item_label: Optional[str] = None
    points: list[FinancialSeriesPoint] = Field(default_factory=list)


class FinancialsResponse(BaseModel):
    symbol: str
    period_type: str
    series: list[FinancialSeries] = Field(default_factory=list)


class PricePoint(BaseModel):
    trade_date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[float] = None


class PricesResponse(BaseModel):
    symbol: str
    prices: list[PricePoint] = Field(default_factory=list)


class ScreenerResponse(BaseModel):
    strategy: str
    as_of_date: Optional[date] = None
    items: list[StockListItem] = Field(default_factory=list)
    total: int = 0


class CompareRequest(BaseModel):
    symbols: list[str] = Field(min_length=2, max_length=5)


class CompareItem(BaseModel):
    symbol: str
    name: Optional[str] = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    scores: dict[str, float] = Field(default_factory=dict)


class CompareResponse(BaseModel):
    items: list[CompareItem] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    database: str
