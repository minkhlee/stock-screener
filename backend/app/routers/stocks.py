import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.stocks import (
    CompanyOut,
    CompareItem,
    CompareRequest,
    CompareResponse,
    FinancialsResponse,
    FinancialSeries,
    FinancialSeriesPoint,
    PricePoint,
    PricesResponse,
    ScoreSummary,
    ScreenerResponse,
    StockDetail,
    StockListItem,
)
from app.services import stock_service as svc

router = APIRouter(tags=["stocks"])


def _parse_components(raw: Optional[str]) -> Optional[dict[str, float]]:
    if not raw:
        return None
    try:
        data = json.loads(raw)
        return {str(k): float(v) for k, v in data.items()}
    except Exception:  # noqa: BLE001
        return None


@router.get("/stocks", response_model=list[StockListItem])
def list_stocks(
    exchange: Optional[str] = None,
    industry: Optional[str] = None,
    q: Optional[str] = None,
    min_score: Optional[float] = None,
    min_roe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_dividend_yield: Optional[float] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    # If scoring filters present, use screener overall
    if any(v is not None for v in (min_score, min_roe, max_pe, min_dividend_yield)):
        items, _, _ = svc.screener_query(
            db,
            strategy="overall",
            exchange=exchange,
            industry=industry,
            min_score=min_score,
            min_roe=min_roe,
            max_pe=max_pe,
            min_dividend_yield=min_dividend_yield,
            limit=limit,
            offset=offset,
        )
        if q:
            ql = q.lower()
            items = [
                i
                for i in items
                if ql in (i.get("symbol") or "").lower() or ql in (i.get("name") or "").lower()
            ]
        return items

    companies = svc.list_companies(
        db, exchange=exchange, industry=industry, q=q, limit=limit, offset=offset
    )
    result: list[StockListItem] = []
    for c in companies:
        score = svc.latest_score(db, c.id, "overall")
        metrics = svc.latest_metrics_map(db, c.id)
        ratios = svc.latest_ratios_map(db, c.id)
        price = svc.latest_price(db, c.id)
        result.append(
            StockListItem(
                symbol=c.symbol,
                name=c.name,
                exchange=c.exchange,
                industry=c.industry,
                current_price=score.current_price if score else (price.close if price else None),
                pe=metrics.get("pe") or ratios.get("pe"),
                pb=metrics.get("pb") or ratios.get("pb"),
                roe=metrics.get("roe") or ratios.get("roe"),
                dividend_yield=metrics.get("dividend_yield"),
                overall_score=score.total_score if score else None,
                grade=score.grade if score else None,
                recommendation=score.recommendation if score else None,
                fair_value=score.fair_value if score else None,
                margin_of_safety=score.margin_of_safety if score else None,
            )
        )
    return result


@router.get("/screener/{strategy}", response_model=ScreenerResponse)
def screener(
    strategy: str,
    exchange: Optional[str] = None,
    industry: Optional[str] = None,
    min_score: Optional[float] = None,
    min_roe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_dividend_yield: Optional[float] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    strategy = strategy.lower()
    allowed = {"value", "growth", "dividend", "quality", "overall"}
    if strategy not in allowed:
        raise HTTPException(400, f"strategy must be one of {sorted(allowed)}")
    items, total, as_of = svc.screener_query(
        db,
        strategy=strategy,
        exchange=exchange,
        industry=industry,
        min_score=min_score,
        min_roe=min_roe,
        max_pe=max_pe,
        min_dividend_yield=min_dividend_yield,
        limit=limit,
        offset=offset,
    )
    return ScreenerResponse(strategy=strategy, as_of_date=as_of, items=items, total=total)


@router.get("/stocks/{symbol}", response_model=StockDetail)
def stock_detail(symbol: str, db: Session = Depends(get_db)):
    company = svc.get_company(db, symbol)
    if not company:
        raise HTTPException(404, f"Symbol {symbol} not found")
    scores = svc.get_all_scores(db, company.id)
    metrics = svc.latest_metrics_map(db, company.id)
    ratios = svc.latest_ratios_map(db, company.id)
    overall = next((s for s in scores if s.strategy == "overall"), None)
    reco = None
    if overall:
        reco = (
            f"Khuyến nghị: {overall.recommendation or 'hold'} | "
            f"Điểm {overall.total_score:.0f} ({overall.grade}) | "
            f"Giá KN: {overall.fair_value_low or '-'} – {overall.fair_value or '-'} – {overall.fair_value_high or '-'}"
        )
    return StockDetail(
        company=CompanyOut.model_validate(company),
        scores=[
            ScoreSummary(
                strategy=s.strategy,
                total_score=s.total_score,
                grade=s.grade,
                recommendation=s.recommendation,
                fair_value=s.fair_value,
                fair_value_low=s.fair_value_low,
                fair_value_high=s.fair_value_high,
                current_price=s.current_price,
                margin_of_safety=s.margin_of_safety,
                component_scores=_parse_components(s.component_scores),
                as_of_date=s.as_of_date,
            )
            for s in scores
        ],
        metrics=metrics,
        latest_ratios=ratios,
        recommendation_summary=reco,
    )


@router.get("/stocks/{symbol}/financials", response_model=FinancialsResponse)
def stock_financials(
    symbol: str,
    period_type: str = Query("year", pattern="^(year|quarter)$"),
    db: Session = Depends(get_db),
):
    company = svc.get_company(db, symbol)
    if not company:
        raise HTTPException(404, f"Symbol {symbol} not found")
    keys = [
        "revenue",
        "gross_profit",
        "ebit",
        "ebitda",
        "net_profit",
        "operating_cash_flow",
        "equity",
        "total_assets",
    ]
    series = svc.financial_series(db, company.id, period_type=period_type, item_keys=keys)
    return FinancialsResponse(
        symbol=company.symbol,
        period_type=period_type,
        series=[
            FinancialSeries(
                item_key=s["item_key"],
                item_label=s["item_label"],
                points=[FinancialSeriesPoint(**p) for p in s["points"]],
            )
            for s in series
        ],
    )


@router.get("/stocks/{symbol}/prices", response_model=PricesResponse)
def stock_prices(symbol: str, db: Session = Depends(get_db)):
    company = svc.get_company(db, symbol)
    if not company:
        raise HTTPException(404, f"Symbol {symbol} not found")
    prices = svc.price_history(db, company.id)
    return PricesResponse(
        symbol=company.symbol,
        prices=[
            PricePoint(
                trade_date=p.trade_date,
                open=p.open,
                high=p.high,
                low=p.low,
                close=p.close,
                volume=p.volume,
            )
            for p in prices
        ],
    )


@router.post("/compare", response_model=CompareResponse)
def compare_stocks(body: CompareRequest, db: Session = Depends(get_db)):
    items: list[CompareItem] = []
    for symbol in body.symbols:
        company = svc.get_company(db, symbol)
        if not company:
            continue
        metrics = svc.latest_metrics_map(db, company.id)
        scores = {s.strategy: s.total_score for s in svc.get_all_scores(db, company.id)}
        items.append(
            CompareItem(
                symbol=company.symbol,
                name=company.name,
                metrics=metrics,
                scores=scores,
            )
        )
    return CompareResponse(items=items)
