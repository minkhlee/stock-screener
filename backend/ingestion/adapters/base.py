from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional


@dataclass
class CompanyInfo:
    symbol: str
    name: Optional[str] = None
    exchange: Optional[str] = None
    industry: Optional[str] = None
    sector: Optional[str] = None
    listing_date: Optional[date] = None
    source: str = ""


@dataclass
class StatementRow:
    statement_type: str  # income|balance|cashflow
    item_key: str
    item_label: Optional[str]
    period: str
    period_type: str  # year|quarter
    value: Optional[float]
    source: str


@dataclass
class RatioRow:
    ratio_key: str
    ratio_label: Optional[str]
    period: str
    period_type: str
    value: Optional[float]
    source: str


@dataclass
class PriceRow:
    trade_date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[float] = None
    source: str = ""


@dataclass
class DividendRow:
    ex_date: Optional[date] = None
    pay_date: Optional[date] = None
    cash_amount: Optional[float] = None
    stock_ratio: Optional[float] = None
    dividend_type: str = "cash"
    source: str = ""


@dataclass
class FetchResult:
    company: Optional[CompanyInfo] = None
    statements: list[StatementRow] = field(default_factory=list)
    ratios: list[RatioRow] = field(default_factory=list)
    prices: list[PriceRow] = field(default_factory=list)
    dividends: list[DividendRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def normalize_key(raw: str) -> str:
    """Normalize item labels/keys to snake_case english-ish keys."""
    if not raw:
        return "unknown"
    text = str(raw).strip().lower()
    mapping = {
        "doanh thu thuần": "revenue",
        "doanh thu thuân": "revenue",
        "net revenue": "revenue",
        "revenue": "revenue",
        "net_sales": "revenue",
        "lợi nhuận gộp": "gross_profit",
        "gross profit": "gross_profit",
        "gross_profit": "gross_profit",
        "chi phí bán hàng": "selling_expenses",
        "chi phí quản lý doanh nghiệp": "admin_expenses",
        "lợi nhuận thuần từ hoạt động kinh doanh": "operating_profit",
        "ebit": "ebit",
        "ebitda": "ebitda",
        "lợi nhuận trước thuế": "profit_before_tax",
        "lợi nhuận sau thuế": "net_profit",
        "lợi nhuận sau thuế của cổ đông công ty mẹ": "net_profit",
        "net profit": "net_profit",
        "net_profit": "net_profit",
        "net_income": "net_profit",
        "tổng tài sản": "total_assets",
        "total assets": "total_assets",
        "total_assets": "total_assets",
        "tài sản ngắn hạn": "current_assets",
        "current assets": "current_assets",
        "nợ ngắn hạn": "current_liabilities",
        "current liabilities": "current_liabilities",
        "nợ phải trả": "total_liabilities",
        "total liabilities": "total_liabilities",
        "vốn chủ sở hữu": "equity",
        "owner equity": "equity",
        "equity": "equity",
        "tiền và tương đương tiền": "cash",
        "khấu hao tài sản cố định": "depreciation",
        "depreciation": "depreciation",
        "depreciation_and_amortisation": "depreciation",
        "lưu chuyển tiền thuần từ hoạt động kinh doanh": "operating_cash_flow",
        "operating cash flow": "operating_cash_flow",
        "operating_cash_flow": "operating_cash_flow",
        "eps": "eps",
        "roe": "roe",
        "roa": "roa",
        "pe": "pe",
        "p/e": "pe",
        "pricetoearning": "pe",
        "price_to_earning": "pe",
        "pb": "pb",
        "p/b": "pb",
        "pricetobook": "pb",
        "price_to_book": "pb",
        "dividend yield": "dividend_yield",
        "dividend_yield": "dividend_yield",
        "tỷ suất cổ tức": "dividend_yield",
        "current ratio": "current_ratio",
        "current_ratio": "current_ratio",
        "debt to equity": "debt_to_equity",
        "debt_to_equity": "debt_to_equity",
        "debt/equity": "debt_to_equity",
        "book value": "book_value",
        "book_value": "book_value",
        "bvps": "book_value",
    }
    if text in mapping:
        return mapping[text]
    # strip accents-ish simple replace and spaces
    cleaned = (
        text.replace("/", "_")
        .replace("-", "_")
        .replace(" ", "_")
        .replace("(", "")
        .replace(")", "")
        .replace("%", "pct")
    )
    return mapping.get(cleaned, cleaned)


class DataAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def is_available(self) -> bool:
        ...

    @abstractmethod
    def list_symbols(self) -> list[CompanyInfo]:
        ...

    @abstractmethod
    def fetch_company_info(self, symbol: str) -> Optional[CompanyInfo]:
        ...

    @abstractmethod
    def fetch_income_statement(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        ...

    @abstractmethod
    def fetch_balance_sheet(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        ...

    @abstractmethod
    def fetch_cash_flow(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        ...

    @abstractmethod
    def fetch_ratios(self, symbol: str, period_type: str = "year") -> list[RatioRow]:
        ...

    @abstractmethod
    def fetch_price_history(
        self, symbol: str, start: Optional[date] = None, end: Optional[date] = None
    ) -> list[PriceRow]:
        ...

    def fetch_dividends(self, symbol: str) -> list[DividendRow]:
        return []

    def fetch_all(self, symbol: str) -> FetchResult:
        result = FetchResult()
        try:
            result.company = self.fetch_company_info(symbol)
        except Exception as exc:  # noqa: BLE001
            result.errors.append(f"company_info: {exc}")
        for label, fn in [
            ("income", lambda: self.fetch_income_statement(symbol, "year")),
            ("balance", lambda: self.fetch_balance_sheet(symbol, "year")),
            ("cashflow", lambda: self.fetch_cash_flow(symbol, "year")),
            ("income_q", lambda: self.fetch_income_statement(symbol, "quarter")),
            ("ratios", lambda: self.fetch_ratios(symbol, "year")),
            ("prices", lambda: self.fetch_price_history(symbol)),
            ("dividends", lambda: self.fetch_dividends(symbol)),
        ]:
            try:
                data = fn()
                if label.startswith("income") or label.startswith("balance") or label.startswith("cash"):
                    result.statements.extend(data)
                elif label == "ratios":
                    result.ratios.extend(data)
                elif label == "prices":
                    result.prices.extend(data)
                elif label == "dividends":
                    result.dividends.extend(data)
            except Exception as exc:  # noqa: BLE001
                result.errors.append(f"{label}: {exc}")
        return result
