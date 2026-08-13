from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255))
    exchange: Mapped[Optional[str]] = mapped_column(String(16), index=True)  # HOSE, HNX, UPCOM
    industry: Mapped[Optional[str]] = mapped_column(String(128), index=True)
    sector: Mapped[Optional[str]] = mapped_column(String(128))
    listing_date: Mapped[Optional[date]] = mapped_column(Date)
    source: Mapped[Optional[str]] = mapped_column(String(32))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    financial_items: Mapped[list["FinancialItem"]] = relationship(back_populates="company")
    ratios: Mapped[list["FinancialRatio"]] = relationship(back_populates="company")
    prices: Mapped[list["DailyPrice"]] = relationship(back_populates="company")
    dividends: Mapped[list["Dividend"]] = relationship(back_populates="company")
    scores: Mapped[list["Score"]] = relationship(back_populates="company")
    derived_metrics: Mapped[list["DerivedMetric"]] = relationship(back_populates="company")


class FinancialItem(Base):
    """Normalized line items from income / balance / cashflow statements."""

    __tablename__ = "financial_items"
    __table_args__ = (
        UniqueConstraint("company_id", "statement_type", "item_key", "period", "period_type", "source"),
        Index("ix_financial_items_lookup", "company_id", "statement_type", "period"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    statement_type: Mapped[str] = mapped_column(String(32), nullable=False)  # income|balance|cashflow
    item_key: Mapped[str] = mapped_column(String(64), nullable=False)
    item_label: Mapped[Optional[str]] = mapped_column(String(255))
    period: Mapped[str] = mapped_column(String(16), nullable=False)  # 2024 or 2024-Q1
    period_type: Mapped[str] = mapped_column(String(8), nullable=False)  # year|quarter
    value: Mapped[Optional[float]] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="vnstock")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship(back_populates="financial_items")


class FinancialRatio(Base):
    __tablename__ = "financial_ratios"
    __table_args__ = (
        UniqueConstraint("company_id", "ratio_key", "period", "period_type", "source"),
        Index("ix_financial_ratios_lookup", "company_id", "period"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    ratio_key: Mapped[str] = mapped_column(String(64), nullable=False)
    ratio_label: Mapped[Optional[str]] = mapped_column(String(255))
    period: Mapped[str] = mapped_column(String(16), nullable=False)
    period_type: Mapped[str] = mapped_column(String(8), nullable=False)
    value: Mapped[Optional[float]] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="vnstock")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship(back_populates="ratios")


class DailyPrice(Base):
    __tablename__ = "daily_prices"
    __table_args__ = (UniqueConstraint("company_id", "trade_date", "source"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    open: Mapped[Optional[float]] = mapped_column(Float)
    high: Mapped[Optional[float]] = mapped_column(Float)
    low: Mapped[Optional[float]] = mapped_column(Float)
    close: Mapped[Optional[float]] = mapped_column(Float)
    volume: Mapped[Optional[float]] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="vnstock")

    company: Mapped["Company"] = relationship(back_populates="prices")


class Dividend(Base):
    __tablename__ = "dividends"
    __table_args__ = (UniqueConstraint("company_id", "ex_date", "dividend_type", "source"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    ex_date: Mapped[Optional[date]] = mapped_column(Date)
    pay_date: Mapped[Optional[date]] = mapped_column(Date)
    cash_amount: Mapped[Optional[float]] = mapped_column(Float)
    stock_ratio: Mapped[Optional[float]] = mapped_column(Float)
    dividend_type: Mapped[str] = mapped_column(String(32), default="cash")
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="vnstock")

    company: Mapped["Company"] = relationship(back_populates="dividends")


class DerivedMetric(Base):
    """Computed metrics used by the scoring engine."""

    __tablename__ = "derived_metrics"
    __table_args__ = (UniqueConstraint("company_id", "metric_key", "as_of_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    metric_key: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[Optional[float]] = mapped_column(Float)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship(back_populates="derived_metrics")


class Score(Base):
    __tablename__ = "scores"
    __table_args__ = (UniqueConstraint("company_id", "strategy", "as_of_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    strategy: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # value | growth | dividend | quality | overall
    total_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    grade: Mapped[str] = mapped_column(String(4), nullable=False, default="D")
    component_scores: Mapped[Optional[str]] = mapped_column(Text)  # JSON string
    recommendation: Mapped[Optional[str]] = mapped_column(String(32))  # buy|hold|avoid
    fair_value: Mapped[Optional[float]] = mapped_column(Float)
    fair_value_low: Mapped[Optional[float]] = mapped_column(Float)
    fair_value_high: Mapped[Optional[float]] = mapped_column(Float)
    current_price: Mapped[Optional[float]] = mapped_column(Float)
    margin_of_safety: Mapped[Optional[float]] = mapped_column(Float)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company: Mapped["Company"] = relationship(back_populates="scores")


class IngestionLog(Base):
    __tablename__ = "ingestion_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_name: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(32))
    symbol: Mapped[Optional[str]] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # success|error|skipped
    message: Mapped[Optional[str]] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
