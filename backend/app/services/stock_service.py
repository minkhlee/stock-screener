from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy import and_, desc, func, select
from sqlalchemy.orm import Session

from db.models import Company, DailyPrice, DerivedMetric, FinancialItem, FinancialRatio, Score


def get_company(db: Session, symbol: str) -> Optional[Company]:
    return db.scalar(select(Company).where(Company.symbol == symbol.upper()))


def list_companies(
    db: Session,
    *,
    exchange: Optional[str] = None,
    industry: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Company]:
    stmt = select(Company)
    if exchange:
        stmt = stmt.where(Company.exchange == exchange.upper())
    if industry:
        stmt = stmt.where(Company.industry.ilike(f"%{industry}%"))
    if q:
        like = f"%{q}%"
        stmt = stmt.where((Company.symbol.ilike(like)) | (Company.name.ilike(like)))
    stmt = stmt.order_by(Company.symbol).offset(offset).limit(limit)
    return list(db.scalars(stmt).all())


def latest_price(db: Session, company_id: int) -> Optional[DailyPrice]:
    return db.scalar(
        select(DailyPrice)
        .where(DailyPrice.company_id == company_id)
        .order_by(desc(DailyPrice.trade_date))
        .limit(1)
    )


def latest_score(db: Session, company_id: int, strategy: str = "overall") -> Optional[Score]:
    return db.scalar(
        select(Score)
        .where(and_(Score.company_id == company_id, Score.strategy == strategy))
        .order_by(desc(Score.as_of_date))
        .limit(1)
    )


def latest_metrics_map(db: Session, company_id: int) -> dict[str, Optional[float]]:
    latest_date = db.scalar(
        select(func.max(DerivedMetric.as_of_date)).where(DerivedMetric.company_id == company_id)
    )
    if not latest_date:
        return {}
    rows = db.scalars(
        select(DerivedMetric).where(
            and_(DerivedMetric.company_id == company_id, DerivedMetric.as_of_date == latest_date)
        )
    ).all()
    return {r.metric_key: r.value for r in rows}


def latest_ratios_map(db: Session, company_id: int) -> dict[str, Optional[float]]:
    # Prefer yearly periods, take the max period string lexicographically (YYYY works)
    periods = db.scalars(
        select(FinancialRatio.period)
        .where(and_(FinancialRatio.company_id == company_id, FinancialRatio.period_type == "year"))
        .distinct()
    ).all()
    if not periods:
        periods = db.scalars(
            select(FinancialRatio.period).where(FinancialRatio.company_id == company_id).distinct()
        ).all()
    if not periods:
        return {}
    period = max(periods)
    rows = db.scalars(
        select(FinancialRatio).where(
            and_(FinancialRatio.company_id == company_id, FinancialRatio.period == period)
        )
    ).all()
    # Prefer higher-priority source if duplicates exist
    priority = {"vnstock": 3, "fireant": 2, "vietstock": 1}
    result: dict[str, tuple[int, Optional[float]]] = {}
    for r in rows:
        p = priority.get(r.source or "", 0)
        if r.ratio_key not in result or p > result[r.ratio_key][0]:
            result[r.ratio_key] = (p, r.value)
    return {k: v[1] for k, v in result.items()}


def get_all_scores(db: Session, company_id: int) -> list[Score]:
    latest = db.scalar(
        select(func.max(Score.as_of_date)).where(Score.company_id == company_id)
    )
    if not latest:
        return []
    return list(
        db.scalars(
            select(Score).where(and_(Score.company_id == company_id, Score.as_of_date == latest))
        ).all()
    )


def screener_query(
    db: Session,
    *,
    strategy: str,
    exchange: Optional[str] = None,
    industry: Optional[str] = None,
    min_score: Optional[float] = None,
    min_roe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_dividend_yield: Optional[float] = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int, Optional[date]]:
    latest_date = db.scalar(select(func.max(Score.as_of_date)).where(Score.strategy == strategy))
    if not latest_date:
        return [], 0, None

    stmt = (
        select(Score, Company)
        .join(Company, Company.id == Score.company_id)
        .where(and_(Score.strategy == strategy, Score.as_of_date == latest_date))
    )
    if exchange:
        stmt = stmt.where(Company.exchange == exchange.upper())
    if industry:
        stmt = stmt.where(Company.industry.ilike(f"%{industry}%"))
    if min_score is not None:
        stmt = stmt.where(Score.total_score >= min_score)

    rows = list(db.execute(stmt.order_by(desc(Score.total_score))).all())

    items: list[dict[str, Any]] = []
    for score, company in rows:
        metrics = latest_metrics_map(db, company.id)
        ratios = latest_ratios_map(db, company.id)
        pe = metrics.get("pe") if metrics.get("pe") is not None else ratios.get("pe") or ratios.get("priceToEarning")
        pb = metrics.get("pb") if metrics.get("pb") is not None else ratios.get("pb") or ratios.get("priceToBook")
        roe = metrics.get("roe") if metrics.get("roe") is not None else ratios.get("roe")
        div_yield = metrics.get("dividend_yield")
        if min_roe is not None and (roe is None or roe < min_roe):
            continue
        if max_pe is not None and (pe is None or pe > max_pe):
            continue
        if min_dividend_yield is not None and (div_yield is None or div_yield < min_dividend_yield):
            continue
        items.append(
            {
                "symbol": company.symbol,
                "name": company.name,
                "exchange": company.exchange,
                "industry": company.industry,
                "current_price": score.current_price,
                "pe": pe,
                "pb": pb,
                "roe": roe,
                "dividend_yield": div_yield,
                "overall_score": score.total_score,
                "grade": score.grade,
                "recommendation": score.recommendation,
                "fair_value": score.fair_value,
                "margin_of_safety": score.margin_of_safety,
            }
        )

    total = len(items)
    return items[offset : offset + limit], total, latest_date


def financial_series(
    db: Session,
    company_id: int,
    *,
    period_type: str = "year",
    item_keys: Optional[list[str]] = None,
) -> list[dict[str, Any]]:
    stmt = select(FinancialItem).where(
        and_(FinancialItem.company_id == company_id, FinancialItem.period_type == period_type)
    )
    if item_keys:
        stmt = stmt.where(FinancialItem.item_key.in_(item_keys))
    rows = list(db.scalars(stmt).all())
    priority = {"vnstock": 3, "fireant": 2, "vietstock": 1}
    grouped: dict[str, dict[str, Any]] = {}
    for r in rows:
        g = grouped.setdefault(
            r.item_key, {"item_key": r.item_key, "item_label": r.item_label, "points": {}}
        )
        existing = g["points"].get(r.period)
        if existing is None or priority.get(r.source, 0) > existing[0]:
            g["points"][r.period] = (priority.get(r.source, 0), r.value)
    result = []
    for item in grouped.values():
        periods = sorted(item["points"].keys())
        result.append(
            {
                "item_key": item["item_key"],
                "item_label": item["item_label"],
                "points": [{"period": p, "value": item["points"][p][1]} for p in periods],
            }
        )
    return result


def price_history(
    db: Session, company_id: int, *, start: Optional[date] = None, end: Optional[date] = None
) -> list[DailyPrice]:
    stmt = select(DailyPrice).where(DailyPrice.company_id == company_id)
    if start:
        stmt = stmt.where(DailyPrice.trade_date >= start)
    if end:
        stmt = stmt.where(DailyPrice.trade_date <= end)
    stmt = stmt.order_by(DailyPrice.trade_date)
    # Prefer vnstock when duplicates exist for same date — take highest priority per date
    rows = list(db.scalars(stmt).all())
    priority = {"vnstock": 3, "fireant": 2, "vietstock": 1}
    best: dict[date, DailyPrice] = {}
    for r in rows:
        cur = best.get(r.trade_date)
        if cur is None or priority.get(r.source, 0) > priority.get(cur.source, 0):
            best[r.trade_date] = r
    return [best[d] for d in sorted(best.keys())]
