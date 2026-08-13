from __future__ import annotations

from typing import Optional

from scoring.metrics import safe_div


def pe_valuation(eps: Optional[float], industry_pe: Optional[float]) -> Optional[float]:
    if eps is None or industry_pe is None or eps <= 0 or industry_pe <= 0:
        return None
    return eps * industry_pe


def pb_valuation(book_value_per_share: Optional[float], industry_pb: Optional[float]) -> Optional[float]:
    if book_value_per_share is None or industry_pb is None:
        return None
    if book_value_per_share <= 0 or industry_pb <= 0:
        return None
    return book_value_per_share * industry_pb


def graham_number(eps: Optional[float], book_value_per_share: Optional[float]) -> Optional[float]:
    """Classic Graham: sqrt(22.5 * EPS * BVPS)."""
    if eps is None or book_value_per_share is None or eps <= 0 or book_value_per_share <= 0:
        return None
    try:
        return (22.5 * eps * book_value_per_share) ** 0.5
    except (ValueError, OverflowError):
        return None


def combine_fair_values(values: list[Optional[float]]) -> tuple[Optional[float], Optional[float], Optional[float]]:
    nums = [v for v in values if v is not None and v > 0]
    if not nums:
        return None, None, None
    avg = sum(nums) / len(nums)
    low = min(nums)
    high = max(nums)
    return avg, low, high


def margin_of_safety(fair_value: Optional[float], current_price: Optional[float]) -> Optional[float]:
    if fair_value is None or current_price is None or fair_value <= 0:
        return None
    return (fair_value - current_price) / fair_value
