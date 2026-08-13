from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class Criterion:
    key: str
    label: str
    weight: float
    higher_is_better: bool = True
    # metric key looked up from derived metrics / ratios
    metric_key: str = ""


@dataclass(frozen=True)
class StrategyDef:
    key: str
    label: str
    description: str
    criteria: list[Criterion]


STRATEGIES: dict[str, StrategyDef] = {
    "value": StrategyDef(
        key="value",
        label="Giá trị (Value)",
        description="P/E, P/B thấp so với thị trường, ROE cao, nợ thấp",
        criteria=[
            Criterion("pe", "P/E thấp", 0.30, higher_is_better=False, metric_key="pe"),
            Criterion("pb", "P/B thấp", 0.25, higher_is_better=False, metric_key="pb"),
            Criterion("roe", "ROE cao", 0.25, higher_is_better=True, metric_key="roe"),
            Criterion("debt_to_equity", "Nợ/VCSH thấp", 0.20, higher_is_better=False, metric_key="debt_to_equity"),
        ],
    ),
    "growth": StrategyDef(
        key="growth",
        label="Tăng trưởng (Growth)",
        description="CAGR doanh thu/LN cao, biên lợi nhuận mở rộng",
        criteria=[
            Criterion("revenue_cagr", "CAGR doanh thu", 0.30, True, "revenue_cagr_3y"),
            Criterion("profit_cagr", "CAGR lợi nhuận", 0.30, True, "net_profit_cagr_3y"),
            Criterion("gross_margin", "Biên gộp", 0.20, True, "gross_margin"),
            Criterion("net_margin", "Biên ròng", 0.20, True, "net_margin"),
        ],
    ),
    "dividend": StrategyDef(
        key="dividend",
        label="Cổ tức (Dividend)",
        description="Tỷ suất cổ tức cao và ổn định, payout hợp lý",
        criteria=[
            Criterion("dividend_yield", "Tỷ suất cổ tức", 0.45, True, "dividend_yield"),
            Criterion("payout", "Payout hợp lý", 0.25, True, "payout_score"),
            Criterion("roe", "ROE", 0.15, True, "roe"),
            Criterion("debt_to_equity", "Nợ thấp", 0.15, False, "debt_to_equity"),
        ],
    ),
    "quality": StrategyDef(
        key="quality",
        label="Chất lượng (Quality)",
        description="ROE > 15%, tăng trưởng EPS, dòng tiền dương",
        criteria=[
            Criterion("roe", "ROE", 0.30, True, "roe"),
            Criterion("roa", "ROA", 0.20, True, "roa"),
            Criterion("eps_growth", "Tăng trưởng EPS", 0.25, True, "eps_growth"),
            Criterion("fcf_margin", "FCF / Doanh thu", 0.25, True, "fcf_margin"),
        ],
    ),
}

OVERALL_WEIGHTS = {
    "value": 0.25,
    "growth": 0.25,
    "dividend": 0.20,
    "quality": 0.30,
}
