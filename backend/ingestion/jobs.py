from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from db.models import Company
from ingestion.adapters import get_adapters
from ingestion.adapters.base import CompanyInfo, FetchResult
from ingestion.persist import log_ingestion, persist_fetch_result, upsert_company

logger = logging.getLogger(__name__)


def ingest_universe(db: Session) -> int:
    """Load / refresh company universe from available adapters."""
    adapters = get_adapters()
    seen: dict[str, CompanyInfo] = {}
    for adapter in adapters:
        if adapter.name == "vietstock":
            continue
        try:
            companies = adapter.list_symbols()
            for c in companies:
                if c.symbol not in seen:
                    seen[c.symbol] = c
                else:
                    # fill missing fields from lower priority later sources only if empty
                    cur = seen[c.symbol]
                    if not cur.name and c.name:
                        cur.name = c.name
                    if not cur.exchange and c.exchange:
                        cur.exchange = c.exchange
                    if not cur.industry and c.industry:
                        cur.industry = c.industry
        except Exception as exc:  # noqa: BLE001
            logger.warning("list_symbols %s failed: %s", adapter.name, exc)
            log_ingestion(
                db,
                job_name="universe",
                status="error",
                source=adapter.name,
                message=str(exc),
                success=False,
            )
    for info in seen.values():
        upsert_company(db, info)
    db.commit()
    log_ingestion(db, job_name="universe", status="success", message=f"loaded {len(seen)} symbols")
    db.commit()
    return len(seen)


def ingest_symbol(db: Session, symbol: str, *, sources: Optional[list[str]] = None) -> FetchResult:
    """Fetch from all adapters (priority order) and persist. Later sources only fill gaps."""
    settings = get_settings()
    adapters = get_adapters(include_unavailable=False)
    if sources:
        adapters = [a for a in adapters if a.name in sources]

    merged = FetchResult()
    company_info: Optional[CompanyInfo] = None
    started = datetime.utcnow()

    for adapter in adapters:
        if adapter.name == "vietstock" and not settings.fireant_token:
            # still try vietstock as optional enrichment but soft-fail
            pass
        try:
            result = adapter.fetch_all(symbol)
            if result.company and company_info is None:
                company_info = result.company
            elif result.company and company_info:
                if not company_info.name and result.company.name:
                    company_info.name = result.company.name
                if not company_info.industry and result.company.industry:
                    company_info.industry = result.company.industry
                if not company_info.exchange and result.company.exchange:
                    company_info.exchange = result.company.exchange
            merged.statements.extend(result.statements)
            merged.ratios.extend(result.ratios)
            merged.prices.extend(result.prices)
            merged.dividends.extend(result.dividends)
            merged.errors.extend([f"{adapter.name}: {e}" for e in result.errors])
            log_ingestion(
                db,
                job_name="ingest_symbol",
                status="success" if not result.errors else "partial",
                source=adapter.name,
                symbol=symbol,
                message="; ".join(result.errors) if result.errors else "ok",
                started_at=started,
                success=not bool(result.errors),
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("ingest %s via %s failed", symbol, adapter.name)
            merged.errors.append(f"{adapter.name}: {exc}")
            log_ingestion(
                db,
                job_name="ingest_symbol",
                status="error",
                source=adapter.name,
                symbol=symbol,
                message=str(exc),
                started_at=started,
                success=False,
            )
        time.sleep(settings.ingestion_throttle_seconds)

    merged.company = company_info or CompanyInfo(symbol=symbol.upper(), source="merged")
    persist_fetch_result(db, merged, symbol)
    db.commit()
    return merged


def ingest_all_symbols(db: Session, *, limit: Optional[int] = None, symbols: Optional[list[str]] = None) -> int:
    if symbols:
        targets = [s.upper() for s in symbols]
    else:
        rows = list(db.scalars(select(Company.symbol).order_by(Company.symbol)).all())
        if not rows:
            ingest_universe(db)
            rows = list(db.scalars(select(Company.symbol).order_by(Company.symbol)).all())
        targets = rows
    if limit:
        targets = targets[:limit]
    count = 0
    for symbol in targets:
        try:
            ingest_symbol(db, symbol)
            count += 1
            logger.info("Ingested %s (%d/%d)", symbol, count, len(targets))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed ingest %s: %s", symbol, exc)
            db.rollback()
    return count


def ingest_prices_only(db: Session, *, limit: Optional[int] = None) -> int:
    adapters = [a for a in get_adapters() if a.name in ("vnstock", "fireant")]
    if not adapters:
        return 0
    symbols = list(db.scalars(select(Company.symbol).order_by(Company.symbol)).all())
    if limit:
        symbols = symbols[:limit]
    count = 0
    for symbol in symbols:
        company = db.scalar(select(Company).where(Company.symbol == symbol))
        if not company:
            continue
        for adapter in adapters:
            try:
                prices = adapter.fetch_price_history(symbol)
                from ingestion.persist import upsert_prices

                upsert_prices(db, company, prices)
                db.commit()
            except Exception as exc:  # noqa: BLE001
                logger.debug("price ingest %s/%s: %s", adapter.name, symbol, exc)
                db.rollback()
        count += 1
        time.sleep(get_settings().ingestion_throttle_seconds)
    return count
