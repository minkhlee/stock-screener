"""
Seed demo data without external APIs — useful for local UI development.
Usage: python -m ingestion.seed_demo
"""

from __future__ import annotations

from datetime import date, timedelta
from random import Random

from sqlalchemy import select

from app.database import SessionLocal, init_db
from db.models import Company, DailyPrice, FinancialItem, FinancialRatio
from scoring.engine import run_scoring

DEMO = [
    ("FPT", "FPT Corporation", "HOSE", "Technology"),
    ("VNM", "Vinamilk", "HOSE", "Consumer"),
    ("VCB", "Vietcombank", "HOSE", "Banking"),
    ("HPG", "Hoa Phat Group", "HOSE", "Materials"),
    ("MWG", "Mobile World", "HOSE", "Retail"),
    ("TCB", "Techcombank", "HOSE", "Banking"),
    ("MBB", "MB Bank", "HOSE", "Banking"),
    ("SSI", "SSI Securities", "HOSE", "Financials"),
    ("HDB", "HDBank", "HOSE", "Banking"),
    ("ACB", "ACB", "HOSE", "Banking"),
]


def _add_financials(db, company, rng: Random):
    base_rev = rng.uniform(5e12, 5e13)
    base_profit = base_rev * rng.uniform(0.05, 0.2)
    equity = base_rev * rng.uniform(0.4, 1.2)
    for year in range(2020, 2026):
        growth = 1 + rng.uniform(0.02, 0.18)
        base_rev *= growth
        base_profit *= growth * rng.uniform(0.95, 1.1)
        equity *= 1 + rng.uniform(0.05, 0.15)
        period = str(year)
        items = [
            ("income", "revenue", "Doanh thu thuần", base_rev),
            ("income", "gross_profit", "Lợi nhuận gộp", base_rev * rng.uniform(0.2, 0.45)),
            ("income", "ebit", "EBIT", base_profit * 1.2),
            ("income", "net_profit", "LNST", base_profit),
            ("balance", "equity", "Vốn chủ sở hữu", equity),
            ("balance", "total_assets", "Tổng tài sản", equity * rng.uniform(1.5, 3.0)),
            ("balance", "current_assets", "TS ngắn hạn", equity * 0.6),
            ("balance", "current_liabilities", "Nợ ngắn hạn", equity * 0.3),
            ("balance", "total_liabilities", "Nợ phải trả", equity * rng.uniform(0.3, 1.5)),
            ("cashflow", "depreciation", "Khấu hao", base_rev * 0.03),
            ("cashflow", "operating_cash_flow", "LCTT HĐKD", base_profit * rng.uniform(0.8, 1.4)),
        ]
        for st, key, label, val in items:
            db.add(
                FinancialItem(
                    company_id=company.id,
                    statement_type=st,
                    item_key=key,
                    item_label=label,
                    period=period,
                    period_type="year",
                    value=val,
                    source="demo",
                )
            )
        shares = 1e9
        eps = base_profit / shares
        price_guess = eps * rng.uniform(10, 25)
        db.add(
            FinancialRatio(
                company_id=company.id,
                ratio_key="eps",
                ratio_label="EPS",
                period=period,
                period_type="year",
                value=eps,
                source="demo",
            )
        )
        db.add(
            FinancialRatio(
                company_id=company.id,
                ratio_key="roe",
                ratio_label="ROE",
                period=period,
                period_type="year",
                value=base_profit / equity,
                source="demo",
            )
        )
        db.add(
            FinancialRatio(
                company_id=company.id,
                ratio_key="roa",
                ratio_label="ROA",
                period=period,
                period_type="year",
                value=(base_profit / (equity * 2)),
                source="demo",
            )
        )
        db.add(
            FinancialRatio(
                company_id=company.id,
                ratio_key="book_value",
                ratio_label="BVPS",
                period=period,
                period_type="year",
                value=equity / shares,
                source="demo",
            )
        )
        db.add(
            FinancialRatio(
                company_id=company.id,
                ratio_key="pe",
                ratio_label="P/E",
                period=period,
                period_type="year",
                value=price_guess / eps if eps else None,
                source="demo",
            )
        )
        db.add(
            FinancialRatio(
                company_id=company.id,
                ratio_key="pb",
                ratio_label="P/B",
                period=period,
                period_type="year",
                value=price_guess / (equity / shares),
                source="demo",
            )
        )
        if year == 2025:
            # prices last 120 days
            px = price_guess
            for i in range(120, 0, -1):
                px *= 1 + rng.uniform(-0.02, 0.025)
                db.add(
                    DailyPrice(
                        company_id=company.id,
                        trade_date=date.today() - timedelta(days=i),
                        open=px * 0.99,
                        high=px * 1.02,
                        low=px * 0.98,
                        close=px,
                        volume=rng.uniform(1e6, 5e6),
                        source="demo",
                    )
                )


def main():
    init_db()
    db = SessionLocal()
    rng = Random(42)
    try:
        for symbol, name, exchange, industry in DEMO:
            existing = db.scalar(select(Company).where(Company.symbol == symbol))
            if existing:
                company = existing
            else:
                company = Company(
                    symbol=symbol, name=name, exchange=exchange, industry=industry, source="demo"
                )
                db.add(company)
                db.flush()
            has = db.scalar(
                select(FinancialItem).where(
                    FinancialItem.company_id == company.id, FinancialItem.source == "demo"
                )
            )
            if not has:
                _add_financials(db, company, rng)
        db.commit()
        run_scoring(db)
        print("Demo seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
