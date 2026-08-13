from __future__ import annotations

import json
import logging
import statistics
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Optional

from sqlalchemy import and_, desc, select
from sqlalchemy.orm import Session

from db.models import Company, DailyPrice, DerivedMetric, Dividend, FinancialItem, FinancialRatio, Score
from scoring.metrics import (
    cagr,
    grade_from_score,
    margin,
    percentile_rank,
    recommendation_from,
    safe_div,
    weighted_score,
)
from scoring.strategies import OVERALL_WEIGHTS, STRATEGIES
from scoring.valuation import (
    combine_fair_values,
    graham_number,
    margin_of_safety,
    pb_valuation,
    pe_valuation,
)

logger = logging.getLogger(__name__)

SOURCE_PRIORITY = {"vnstock": 3, "fireant": 2, "vietstock": 1}


def _pick_best(rows: list[Any], key_attr: str, value_attr: str = "value") -> dict[str, float]:
    best: dict[str, tuple[int, float]] = {}
    for r in rows:
        key = getattr(r, key_attr)
        src = SOURCE_PRIORITY.get(getattr(r, "source", "") or "", 0)
        val = getattr(r, value_attr)
        if val is None:
            continue
        if key not in best or src > best[key][0]:
            best[key] = (src, float(val))
    return {k: v[1] for k, v in best.items()}


def _periods_sorted(periods: list[str]) -> list[str]:
    return sorted(periods)


def _get_item_series(db: Session, company_id: int, statement: str, item_key: str, period_type: str = "year") -> dict[str, float]:
    rows = list(
        db.scalars(
            select(FinancialItem).where(
                and_(
                    FinancialItem.company_id == company_id,
                    FinancialItem.statement_type == statement,
                    FinancialItem.item_key == item_key,
                    FinancialItem.period_type == period_type,
                )
            )
        ).all()
    )
    # also try common aliases
    if not rows:
        aliases = {
            "revenue": ["net_revenue", "net_sales", "doanh_thu_thuan"],
            "net_profit": ["net_income", "loi_nhuan_sau_thue"],
            "gross_profit": ["loi_nhuan_gop"],
            "equity": ["owner_equity", "von_chu_so_huu"],
            "total_assets": ["tong_tai_san"],
            "depreciation": ["depreciation_and_amortisation", "khau_hao"],
            "operating_cash_flow": ["operating_cf", "luu_chuyen_tien_thuan_tu_hoat_dong_kinh_doanh"],
            "current_assets": ["tai_san_ngan_han"],
            "current_liabilities": ["no_ngan_han"],
            "total_liabilities": ["no_phai_tra", "liabilities"],
            "ebit": ["operating_profit", "loi_nhuan_thuan_tu_hoat_dong_kinh_doanh"],
        }
        for alias in aliases.get(item_key, []):
            rows = list(
                db.scalars(
                    select(FinancialItem).where(
                        and_(
                            FinancialItem.company_id == company_id,
                            FinancialItem.statement_type == statement,
                            FinancialItem.item_key == alias,
                            FinancialItem.period_type == period_type,
                        )
                    )
                ).all()
            )
            if rows:
                break
    by_period: dict[str, list[Any]] = defaultdict(list)
    for r in rows:
        by_period[r.period].append(r)
    result: dict[str, float] = {}
    for period, group in by_period.items():
        picked = _pick_best(group, "item_key")
        # only one key expected
        if picked:
            result[period] = list(picked.values())[0]
        else:
            # fallback first non-null
            for g in sorted(group, key=lambda x: SOURCE_PRIORITY.get(x.source, 0), reverse=True):
                if g.value is not None:
                    result[period] = float(g.value)
                    break
    return result


def _latest_ratios(db: Session, company_id: int) -> dict[str, float]:
    periods = list(
        db.scalars(
            select(FinancialRatio.period)
            .where(and_(FinancialRatio.company_id == company_id, FinancialRatio.period_type == "year"))
            .distinct()
        ).all()
    )
    if not periods:
        return {}
    period = max(periods)
    rows = list(
        db.scalars(
            select(FinancialRatio).where(
                and_(FinancialRatio.company_id == company_id, FinancialRatio.period == period)
            )
        ).all()
    )
    return _pick_best(rows, "ratio_key")


def _latest_price(db: Session, company_id: int) -> Optional[float]:
    row = db.scalar(
        select(DailyPrice)
        .where(DailyPrice.company_id == company_id)
        .order_by(desc(DailyPrice.trade_date))
        .limit(1)
    )
    return float(row.close) if row and row.close is not None else None


def _dividend_yield(db: Session, company_id: int, price: Optional[float]) -> Optional[float]:
    if not price or price <= 0:
        return None
    # sum cash dividends in last ~365 days if dates available; else last known cash * assume yearly
    rows = list(
        db.scalars(
            select(Dividend)
            .where(Dividend.company_id == company_id)
            .order_by(desc(Dividend.ex_date))
        ).all()
    )
    if not rows:
        return None
    total = 0.0
    cutoff = date.today().replace(year=date.today().year - 1)
    counted = False
    for r in rows:
        if r.cash_amount is None:
            continue
        amt = float(r.cash_amount)
        # FireAnt/vnstock sometimes give percentage (e.g. 0.1 = 10% of par 10,000 => 1000 VND)
        if amt <= 1:
            amt = amt * 10000  # assume par 10,000
        if r.ex_date and r.ex_date >= cutoff:
            total += amt
            counted = True
    if not counted and rows[0].cash_amount is not None:
        amt = float(rows[0].cash_amount)
        if amt <= 1:
            amt = amt * 10000
        total = amt
    return total / price if total > 0 else None


def compute_derived_metrics(db: Session, company: Company, as_of: date) -> dict[str, Optional[float]]:
    revenue = _get_item_series(db, company.id, "income", "revenue")
    gross = _get_item_series(db, company.id, "income", "gross_profit")
    net = _get_item_series(db, company.id, "income", "net_profit")
    ebit = _get_item_series(db, company.id, "income", "ebit")
    equity = _get_item_series(db, company.id, "balance", "equity")
    assets = _get_item_series(db, company.id, "balance", "total_assets")
    current_assets = _get_item_series(db, company.id, "balance", "current_assets")
    current_liab = _get_item_series(db, company.id, "balance", "current_liabilities")
    total_liab = _get_item_series(db, company.id, "balance", "total_liabilities")
    depreciation = _get_item_series(db, company.id, "cashflow", "depreciation")
    ocf = _get_item_series(db, company.id, "cashflow", "operating_cash_flow")

    periods = _periods_sorted(list(set(revenue) | set(net)))
    latest = periods[-1] if periods else None
    prev3 = periods[-4] if len(periods) >= 4 else (periods[0] if periods else None)

    ratios = _latest_ratios(db, company.id)
    price = _latest_price(db, company.id)

    metrics: dict[str, Optional[float]] = {}
    if latest:
        metrics["revenue"] = revenue.get(latest)
        metrics["gross_profit"] = gross.get(latest)
        metrics["net_profit"] = net.get(latest)
        metrics["ebit"] = ebit.get(latest)
        dep = depreciation.get(latest)
        if metrics["ebit"] is not None and dep is not None:
            metrics["ebitda"] = metrics["ebit"] + dep
        elif metrics["ebit"] is not None:
            metrics["ebitda"] = metrics["ebit"]
        metrics["gross_margin"] = margin(gross.get(latest), revenue.get(latest))
        metrics["net_margin"] = margin(net.get(latest), revenue.get(latest))
        metrics["ebit_margin"] = margin(ebit.get(latest), revenue.get(latest))
        metrics["equity"] = equity.get(latest)
        metrics["total_assets"] = assets.get(latest)
        metrics["current_ratio"] = safe_div(current_assets.get(latest), current_liab.get(latest))
        metrics["debt_to_equity"] = safe_div(total_liab.get(latest), equity.get(latest))
        metrics["operating_cash_flow"] = ocf.get(latest)
        metrics["fcf"] = ocf.get(latest)  # simplified: OCF as FCF proxy
        metrics["fcf_margin"] = margin(metrics["fcf"], revenue.get(latest))

        years = 3.0
        if prev3 and latest:
            try:
                y0 = int(str(prev3)[:4])
                y1 = int(str(latest)[:4])
                years = max(1.0, float(y1 - y0))
            except ValueError:
                years = 3.0
        metrics["revenue_cagr_3y"] = cagr(revenue.get(prev3) if prev3 else None, revenue.get(latest), years)
        metrics["net_profit_cagr_3y"] = cagr(net.get(prev3) if prev3 else None, net.get(latest), years)

        if len(periods) >= 2:
            p0, p1 = periods[-2], periods[-1]
            eps0 = ratios.get("eps")  # may only have latest; try series from items if needed
            # approximate EPS growth from net profit growth YoY
            metrics["eps_growth"] = safe_div(
                (net.get(p1) or 0) - (net.get(p0) or 0),
                abs(net.get(p0)) if net.get(p0) else None,
            )

    # overlay ratios
    for k_src, k_dst in [
        ("roe", "roe"),
        ("roa", "roa"),
        ("pe", "pe"),
        ("pb", "pb"),
        ("eps", "eps"),
        ("pricetoearning", "pe"),
        ("pricetobook", "pb"),
        ("current_ratio", "current_ratio"),
        ("debt_to_equity", "debt_to_equity"),
        ("book_value", "book_value"),
        ("bvps", "book_value"),
        ("dividend_yield", "dividend_yield"),
    ]:
        if k_src in ratios and metrics.get(k_dst) is None:
            metrics[k_dst] = ratios[k_src]

    # compute PE/PB from price if possible
    eps = metrics.get("eps") or ratios.get("eps")
    bvps = metrics.get("book_value") or ratios.get("book_value") or ratios.get("bvps")
    if price and eps and eps > 0 and metrics.get("pe") is None:
        metrics["pe"] = price / eps
    if price and bvps and bvps > 0 and metrics.get("pb") is None:
        metrics["pb"] = price / bvps

    dy = metrics.get("dividend_yield")
    if dy is None:
        dy = _dividend_yield(db, company.id, price)
    metrics["dividend_yield"] = dy

    # payout score: prefer 30%-70% range if we can estimate
    if dy is not None and eps and eps > 0 and price:
        payout = (dy * price) / eps if eps else None
        if payout is not None:
            metrics["payout_ratio"] = payout
            # score peak at 0.5
            metrics["payout_score"] = max(0.0, 1.0 - abs(payout - 0.5) * 2)

    metrics["current_price"] = price

    # persist
    for key, value in metrics.items():
        existing = db.scalar(
            select(DerivedMetric).where(
                and_(
                    DerivedMetric.company_id == company.id,
                    DerivedMetric.metric_key == key,
                    DerivedMetric.as_of_date == as_of,
                )
            )
        )
        if existing:
            existing.value = value
            existing.updated_at = datetime.utcnow()
        else:
            db.add(
                DerivedMetric(
                    company_id=company.id,
                    metric_key=key,
                    value=value,
                    as_of_date=as_of,
                )
            )
    return metrics


def _industry_median(db: Session, industry: Optional[str], metric_key: str, as_of: date) -> Optional[float]:
    stmt = (
        select(DerivedMetric.value)
        .join(Company, Company.id == DerivedMetric.company_id)
        .where(
            and_(
                DerivedMetric.metric_key == metric_key,
                DerivedMetric.as_of_date == as_of,
                DerivedMetric.value.isnot(None),
            )
        )
    )
    if industry:
        stmt = stmt.where(Company.industry == industry)
    vals = [float(v) for v in db.scalars(stmt).all() if v is not None]
    if not vals:
        # fallback market-wide
        vals = [
            float(v)
            for v in db.scalars(
                select(DerivedMetric.value).where(
                    and_(
                        DerivedMetric.metric_key == metric_key,
                        DerivedMetric.as_of_date == as_of,
                        DerivedMetric.value.isnot(None),
                    )
                )
            ).all()
            if v is not None
        ]
    if not vals:
        return None
    return float(statistics.median(vals))


def _metric_universe(db: Session, metric_key: str, as_of: date) -> list[float]:
    return [
        float(v)
        for v in db.scalars(
            select(DerivedMetric.value).where(
                and_(
                    DerivedMetric.metric_key == metric_key,
                    DerivedMetric.as_of_date == as_of,
                    DerivedMetric.value.isnot(None),
                )
            )
        ).all()
        if v is not None
    ]


def score_company(db: Session, company: Company, as_of: date, metrics: dict[str, Optional[float]]) -> None:
    component_universe: dict[str, list[float]] = {}
    strategy_scores: dict[str, float] = {}
    strategy_components: dict[str, dict[str, float]] = {}

    for strat_key, strat in STRATEGIES.items():
        comps: dict[str, Optional[float]] = {}
        weights: dict[str, float] = {}
        for criterion in strat.criteria:
            raw = metrics.get(criterion.metric_key)
            universe = component_universe.get(criterion.metric_key)
            if universe is None:
                universe = _metric_universe(db, criterion.metric_key, as_of)
                component_universe[criterion.metric_key] = universe
            if raw is None:
                comps[criterion.key] = None
            else:
                comps[criterion.key] = percentile_rank(
                    universe, float(raw), higher_is_better=criterion.higher_is_better
                )
            weights[criterion.key] = criterion.weight
        score = weighted_score(comps, weights)
        strategy_scores[strat_key] = score
        strategy_components[strat_key] = {k: v for k, v in comps.items() if v is not None}

    overall = weighted_score(
        {k: strategy_scores.get(k) for k in OVERALL_WEIGHTS},
        OVERALL_WEIGHTS,
    )
    strategy_scores["overall"] = overall

    # valuation
    industry_pe = _industry_median(db, company.industry, "pe", as_of)
    industry_pb = _industry_median(db, company.industry, "pb", as_of)
    # clamp extreme industry multiples
    if industry_pe is not None:
        industry_pe = min(max(industry_pe, 5.0), 40.0)
    if industry_pb is not None:
        industry_pb = min(max(industry_pb, 0.5), 10.0)

    fv_pe = pe_valuation(metrics.get("eps"), industry_pe)
    fv_pb = pb_valuation(metrics.get("book_value"), industry_pb)
    fv_graham = graham_number(metrics.get("eps"), metrics.get("book_value"))
    fair, low, high = combine_fair_values([fv_pe, fv_pb, fv_graham])
    price = metrics.get("current_price")
    mos = margin_of_safety(fair, price)

    for strat_key, score in strategy_scores.items():
        grade = grade_from_score(score)
        reco = recommendation_from(score, mos)
        comps = strategy_components.get(strat_key, {})
        if strat_key == "overall":
            comps = {k: strategy_scores[k] for k in STRATEGIES}
        existing = db.scalar(
            select(Score).where(
                and_(Score.company_id == company.id, Score.strategy == strat_key, Score.as_of_date == as_of)
            )
        )
        payload = {
            "total_score": round(score, 2),
            "grade": grade,
            "component_scores": json.dumps(comps, ensure_ascii=False),
            "recommendation": reco,
            "fair_value": fair,
            "fair_value_low": low,
            "fair_value_high": high,
            "current_price": price,
            "margin_of_safety": mos,
            "notes": None,
            "updated_at": datetime.utcnow(),
        }
        if existing:
            for k, v in payload.items():
                setattr(existing, k, v)
        else:
            db.add(Score(company_id=company.id, strategy=strat_key, as_of_date=as_of, **payload))


def run_scoring(db: Session, *, as_of: Optional[date] = None, symbols: Optional[list[str]] = None) -> int:
    as_of = as_of or date.today()
    stmt = select(Company)
    if symbols:
        stmt = stmt.where(Company.symbol.in_([s.upper() for s in symbols]))
    companies = list(db.scalars(stmt).all())
    # First pass: compute metrics for all
    metrics_map: dict[int, dict[str, Optional[float]]] = {}
    for company in companies:
        try:
            metrics_map[company.id] = compute_derived_metrics(db, company, as_of)
        except Exception as exc:  # noqa: BLE001
            logger.exception("metrics failed %s: %s", company.symbol, exc)
    db.commit()

    # Second pass: score using universe percentiles
    count = 0
    for company in companies:
        metrics = metrics_map.get(company.id)
        if not metrics:
            continue
        try:
            score_company(db, company, as_of, metrics)
            count += 1
        except Exception as exc:  # noqa: BLE001
            logger.exception("score failed %s: %s", company.symbol, exc)
    db.commit()
    logger.info("Scored %d companies as of %s", count, as_of)
    return count
