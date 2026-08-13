from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Company, DailyPrice, Dividend, FinancialItem, FinancialRatio, IngestionLog
from ingestion.adapters.base import (
    CompanyInfo,
    DividendRow,
    FetchResult,
    PriceRow,
    RatioRow,
    StatementRow,
)

logger = logging.getLogger(__name__)


def upsert_company(db: Session, info: CompanyInfo) -> Company:
    company = db.scalar(select(Company).where(Company.symbol == info.symbol.upper()))
    if company is None:
        company = Company(symbol=info.symbol.upper())
        db.add(company)
    if info.name:
        company.name = info.name
    if info.exchange:
        company.exchange = info.exchange
    if info.industry:
        company.industry = info.industry
    if info.sector:
        company.sector = info.sector
    if info.listing_date:
        company.listing_date = info.listing_date
    company.source = info.source or company.source
    company.updated_at = datetime.utcnow()
    db.flush()
    return company


def upsert_statements(db: Session, company: Company, rows: list[StatementRow]) -> int:
    count = 0
    for row in rows:
        existing = db.scalar(
            select(FinancialItem).where(
                FinancialItem.company_id == company.id,
                FinancialItem.statement_type == row.statement_type,
                FinancialItem.item_key == row.item_key,
                FinancialItem.period == row.period,
                FinancialItem.period_type == row.period_type,
                FinancialItem.source == row.source,
            )
        )
        if existing:
            existing.value = row.value
            existing.item_label = row.item_label or existing.item_label
            existing.updated_at = datetime.utcnow()
        else:
            db.add(
                FinancialItem(
                    company_id=company.id,
                    statement_type=row.statement_type,
                    item_key=row.item_key,
                    item_label=row.item_label,
                    period=row.period,
                    period_type=row.period_type,
                    value=row.value,
                    source=row.source,
                )
            )
        count += 1
    return count


def upsert_ratios(db: Session, company: Company, rows: list[RatioRow]) -> int:
    count = 0
    for row in rows:
        existing = db.scalar(
            select(FinancialRatio).where(
                FinancialRatio.company_id == company.id,
                FinancialRatio.ratio_key == row.ratio_key,
                FinancialRatio.period == row.period,
                FinancialRatio.period_type == row.period_type,
                FinancialRatio.source == row.source,
            )
        )
        if existing:
            existing.value = row.value
            existing.ratio_label = row.ratio_label or existing.ratio_label
            existing.updated_at = datetime.utcnow()
        else:
            db.add(
                FinancialRatio(
                    company_id=company.id,
                    ratio_key=row.ratio_key,
                    ratio_label=row.ratio_label,
                    period=row.period,
                    period_type=row.period_type,
                    value=row.value,
                    source=row.source,
                )
            )
        count += 1
    return count


def upsert_prices(db: Session, company: Company, rows: list[PriceRow]) -> int:
    count = 0
    for row in rows:
        existing = db.scalar(
            select(DailyPrice).where(
                DailyPrice.company_id == company.id,
                DailyPrice.trade_date == row.trade_date,
                DailyPrice.source == row.source,
            )
        )
        if existing:
            existing.open = row.open
            existing.high = row.high
            existing.low = row.low
            existing.close = row.close
            existing.volume = row.volume
        else:
            db.add(
                DailyPrice(
                    company_id=company.id,
                    trade_date=row.trade_date,
                    open=row.open,
                    high=row.high,
                    low=row.low,
                    close=row.close,
                    volume=row.volume,
                    source=row.source,
                )
            )
        count += 1
    return count


def upsert_dividends(db: Session, company: Company, rows: list[DividendRow]) -> int:
    count = 0
    for row in rows:
        existing = db.scalar(
            select(Dividend).where(
                Dividend.company_id == company.id,
                Dividend.ex_date == row.ex_date,
                Dividend.dividend_type == row.dividend_type,
                Dividend.source == row.source,
            )
        )
        if existing:
            existing.cash_amount = row.cash_amount
            existing.stock_ratio = row.stock_ratio
            existing.pay_date = row.pay_date
        else:
            db.add(
                Dividend(
                    company_id=company.id,
                    ex_date=row.ex_date,
                    pay_date=row.pay_date,
                    cash_amount=row.cash_amount,
                    stock_ratio=row.stock_ratio,
                    dividend_type=row.dividend_type,
                    source=row.source,
                )
            )
        count += 1
    return count


def persist_fetch_result(db: Session, result: FetchResult, symbol: str) -> Company:
    info = result.company or CompanyInfo(symbol=symbol.upper(), source="unknown")
    company = upsert_company(db, info)
    upsert_statements(db, company, result.statements)
    upsert_ratios(db, company, result.ratios)
    upsert_prices(db, company, result.prices)
    upsert_dividends(db, company, result.dividends)
    return company


def log_ingestion(
    db: Session,
    *,
    job_name: str,
    status: str,
    source: Optional[str] = None,
    symbol: Optional[str] = None,
    message: Optional[str] = None,
    started_at: Optional[datetime] = None,
    success: bool = True,
) -> None:
    db.add(
        IngestionLog(
            job_name=job_name,
            source=source,
            symbol=symbol,
            status=status,
            message=message,
            started_at=started_at or datetime.utcnow(),
            finished_at=datetime.utcnow(),
            success=success,
        )
    )
