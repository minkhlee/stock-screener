from __future__ import annotations

import math
from typing import Optional


def cagr(start: Optional[float], end: Optional[float], years: float) -> Optional[float]:
    if start is None or end is None or years <= 0:
        return None
    if start <= 0 or end <= 0:
        return None
    try:
        return (end / start) ** (1 / years) - 1
    except (ZeroDivisionError, ValueError, OverflowError):
        return None


def safe_div(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return a / b


def margin(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    return safe_div(numerator, denominator)


def percentile_rank(values: list[float], value: float, *, higher_is_better: bool = True) -> float:
    """Return 0-100 percentile rank of value within values."""
    if not values:
        return 50.0
    sorted_vals = sorted(values)
    # fraction of values <= value
    below = sum(1 for v in sorted_vals if v <= value)
    rank = below / len(sorted_vals) * 100.0
    if not higher_is_better:
        rank = 100.0 - rank
    return max(0.0, min(100.0, rank))


def grade_from_score(score: float) -> str:
    if score >= 80:
        return "A"
    if score >= 65:
        return "B"
    if score >= 50:
        return "C"
    return "D"


def recommendation_from(score: float, margin_of_safety: Optional[float]) -> str:
    """buy | hold | avoid"""
    if score >= 70 and margin_of_safety is not None and margin_of_safety >= 0.15:
        return "buy"
    if score >= 55:
        return "hold"
    if score < 40 or (margin_of_safety is not None and margin_of_safety < -0.2):
        return "avoid"
    return "hold"


def weighted_score(components: dict[str, Optional[float]], weights: dict[str, float]) -> float:
    total_w = 0.0
    acc = 0.0
    for key, weight in weights.items():
        val = components.get(key)
        if val is None or (isinstance(val, float) and math.isnan(val)):
            continue
        acc += val * weight
        total_w += weight
    if total_w == 0:
        return 0.0
    return acc / total_w
