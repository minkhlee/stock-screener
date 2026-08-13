from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any, Optional

import pandas as pd

from ingestion.adapters.base import (
    CompanyInfo,
    DataAdapter,
    DividendRow,
    PriceRow,
    RatioRow,
    StatementRow,
    normalize_key,
)

logger = logging.getLogger(__name__)


def _safe_float(value: Any) -> Optional[float]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _period_columns(df: pd.DataFrame) -> list[str]:
    skip = {
        "item",
        "item_en",
        "item_id",
        "unit",
        "level",
        "ticker",
        "symbol",
        "index",
        "yearReport",
        "lengthReport",
        "quarter",
        "year",
    }
    cols = []
    for c in df.columns:
        cs = str(c)
        if cs in skip or cs.lower() in skip:
            continue
        # period-like: 2024, 2024-Q1, 2023Q1
        if any(ch.isdigit() for ch in cs):
            cols.append(cs)
    return cols


def _detect_period_type(period: str) -> str:
    p = period.upper()
    if "Q" in p or "-" in p:
        return "quarter"
    return "year"


def _item_identity(row: pd.Series) -> tuple[str, Optional[str]]:
    for key_col in ("item_id", "item_en", "item"):
        if key_col in row.index and pd.notna(row[key_col]):
            label = None
            if "item" in row.index and pd.notna(row["item"]):
                label = str(row["item"])
            elif "item_en" in row.index and pd.notna(row["item_en"]):
                label = str(row["item_en"])
            return normalize_key(str(row[key_col])), label
    # fallback: first column
    first = row.iloc[0]
    return normalize_key(str(first)), str(first)


def _melt_statement(df: pd.DataFrame, statement_type: str, source: str, period_type: str) -> list[StatementRow]:
    if df is None or df.empty:
        return []
    work = df.copy()
    if work.index.name or not isinstance(work.index, pd.RangeIndex):
        work = work.reset_index()
    periods = _period_columns(work)
    rows: list[StatementRow] = []
    for _, row in work.iterrows():
        item_key, item_label = _item_identity(row)
        for period in periods:
            val = _safe_float(row.get(period))
            if val is None:
                continue
            rows.append(
                StatementRow(
                    statement_type=statement_type,
                    item_key=item_key,
                    item_label=item_label,
                    period=str(period),
                    period_type=period_type or _detect_period_type(str(period)),
                    value=val,
                    source=source,
                )
            )
    return rows


def _melt_ratios(df: pd.DataFrame, source: str, period_type: str) -> list[RatioRow]:
    if df is None or df.empty:
        return []
    work = df.copy()
    # VCI style: wide with ticker/year columns
    if "ticker" in [c.lower() for c in work.columns] or "yearReport" in work.columns:
        return _melt_ratios_wide(work, source, period_type)
    if work.index.name or not isinstance(work.index, pd.RangeIndex):
        work = work.reset_index()
    periods = _period_columns(work)
    rows: list[RatioRow] = []
    for _, row in work.iterrows():
        item_key, item_label = _item_identity(row)
        for period in periods:
            val = _safe_float(row.get(period))
            if val is None:
                continue
            rows.append(
                RatioRow(
                    ratio_key=item_key,
                    ratio_label=item_label,
                    period=str(period),
                    period_type=period_type or _detect_period_type(str(period)),
                    value=val,
                    source=source,
                )
            )
    return rows


def _melt_ratios_wide(df: pd.DataFrame, source: str, period_type: str) -> list[RatioRow]:
    rows: list[RatioRow] = []
    skip = {"ticker", "symbol", "yearreport", "lengthreport", "quarter", "year", "updateDate"}
    for _, row in df.iterrows():
        period = None
        if "yearReport" in row.index and pd.notna(row["yearReport"]):
            year = int(row["yearReport"])
            if "lengthReport" in row.index and pd.notna(row["lengthReport"]) and int(row["lengthReport"]) <= 4:
                period = f"{year}-Q{int(row['lengthReport'])}"
                pt = "quarter"
            else:
                period = str(year)
                pt = "year"
        else:
            period = str(row.get("year") or row.get("period") or "")
            pt = period_type
        if not period:
            continue
        for col in df.columns:
            if str(col).lower() in skip or col in ("yearReport", "lengthReport"):
                continue
            val = _safe_float(row[col])
            if val is None:
                continue
            rows.append(
                RatioRow(
                    ratio_key=normalize_key(str(col)),
                    ratio_label=str(col),
                    period=period,
                    period_type=pt,
                    value=val,
                    source=source,
                )
            )
    return rows


class VnstockAdapter(DataAdapter):
    name = "vnstock"

    def __init__(self) -> None:
        self._available: Optional[bool] = None

    def is_available(self) -> bool:
        if self._available is not None:
            return self._available
        try:
            import vnstock  # noqa: F401

            self._available = True
        except Exception:  # noqa: BLE001
            self._available = False
        return self._available

    def list_symbols(self) -> list[CompanyInfo]:
        results: list[CompanyInfo] = []
        try:
            from vnstock import Listing

            listing = Listing()
            df = None
            for method in ("all_symbols", "symbols_by_exchange", "symbols"):
                if hasattr(listing, method):
                    try:
                        df = getattr(listing, method)()
                        break
                    except Exception:  # noqa: BLE001
                        continue
            if df is None:
                # fallback known bluechips for bootstrap
                return [
                    CompanyInfo(symbol=s, exchange="HOSE", source=self.name)
                    for s in ["VNM", "FPT", "VCB", "HPG", "MWG", "VIC", "VHM", "TCB", "MBB", "SSI"]
                ]
            if isinstance(df, pd.DataFrame):
                symbol_col = next(
                    (c for c in df.columns if str(c).lower() in ("symbol", "ticker", "code")),
                    df.columns[0],
                )
                name_col = next(
                    (c for c in df.columns if str(c).lower() in ("organ_name", "name", "company")),
                    None,
                )
                exchange_col = next(
                    (c for c in df.columns if str(c).lower() in ("exchange", "board", "san")),
                    None,
                )
                for _, row in df.iterrows():
                    sym = str(row[symbol_col]).upper().strip()
                    if not sym or len(sym) > 10:
                        continue
                    results.append(
                        CompanyInfo(
                            symbol=sym,
                            name=str(row[name_col]) if name_col else None,
                            exchange=str(row[exchange_col]).upper() if exchange_col else None,
                            source=self.name,
                        )
                    )
        except Exception as exc:  # noqa: BLE001
            logger.warning("vnstock list_symbols failed: %s", exc)
            return [
                CompanyInfo(symbol=s, exchange="HOSE", source=self.name)
                for s in ["VNM", "FPT", "VCB", "HPG", "MWG", "VIC", "VHM", "TCB", "MBB", "SSI"]
            ]
        return results

    def fetch_company_info(self, symbol: str) -> Optional[CompanyInfo]:
        symbol = symbol.upper()
        try:
            from vnstock import Company

            company = Company(symbol=symbol)
            overview = None
            for method in ("overview", "profile", "info"):
                if hasattr(company, method):
                    try:
                        overview = getattr(company, method)()
                        break
                    except Exception:  # noqa: BLE001
                        continue
            name = industry = exchange = sector = None
            if isinstance(overview, pd.DataFrame) and not overview.empty:
                row = overview.iloc[0]
                name = str(row.get("shortName") or row.get("organName") or row.get("name") or symbol)
                industry = str(row.get("industry") or row.get("icbName") or "") or None
                exchange = str(row.get("exchange") or row.get("board") or "") or None
                sector = str(row.get("sector") or "") or None
            return CompanyInfo(
                symbol=symbol, name=name, exchange=exchange, industry=industry, sector=sector, source=self.name
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("company info %s: %s", symbol, exc)
            return CompanyInfo(symbol=symbol, source=self.name)

    def _finance(self, symbol: str):
        try:
            from vnstock import Finance

            try:
                return Finance(symbol=symbol, source="VCI")
            except Exception:  # noqa: BLE001
                return Finance(symbol=symbol)
        except Exception:
            from vnstock import Fundamental

            return Fundamental(symbol=symbol)

    def fetch_income_statement(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        finance = self._finance(symbol)
        df = finance.income_statement(period=period_type)
        return _melt_statement(df, "income", self.name, period_type)

    def fetch_balance_sheet(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        finance = self._finance(symbol)
        df = finance.balance_sheet(period=period_type)
        return _melt_statement(df, "balance", self.name, period_type)

    def fetch_cash_flow(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        finance = self._finance(symbol)
        df = finance.cash_flow(period=period_type)
        return _melt_statement(df, "cashflow", self.name, period_type)

    def fetch_ratios(self, symbol: str, period_type: str = "year") -> list[RatioRow]:
        finance = self._finance(symbol)
        try:
            df = finance.ratio(period=period_type)
        except TypeError:
            df = finance.ratio()
        return _melt_ratios(df, self.name, period_type)

    def fetch_price_history(
        self, symbol: str, start: Optional[date] = None, end: Optional[date] = None
    ) -> list[PriceRow]:
        end = end or date.today()
        start = start or (end - timedelta(days=365 * 2))
        df = None
        try:
            from vnstock import Vnstock

            stock = Vnstock().stock(symbol=symbol.upper(), source="VCI")
            df = stock.quote.history(start=start.isoformat(), end=end.isoformat())
        except Exception:  # noqa: BLE001
            try:
                from vnstock import Quote

                quote = Quote(symbol=symbol.upper())
                df = quote.history(start=start.isoformat(), end=end.isoformat())
            except Exception as exc:  # noqa: BLE001
                logger.debug("price history %s: %s", symbol, exc)
                return []
        if df is None or df.empty:
            return []
        work = df.reset_index() if not isinstance(df.index, pd.RangeIndex) else df.copy()
        date_col = next((c for c in work.columns if "time" in str(c).lower() or "date" in str(c).lower()), None)
        close_col = next((c for c in work.columns if str(c).lower() in ("close", "close_price", "price")), None)
        if not date_col or not close_col:
            return []
        rows: list[PriceRow] = []
        for _, row in work.iterrows():
            raw_date = row[date_col]
            if isinstance(raw_date, datetime):
                d = raw_date.date()
            elif isinstance(raw_date, date):
                d = raw_date
            else:
                try:
                    d = pd.to_datetime(raw_date).date()
                except Exception:  # noqa: BLE001
                    continue
            rows.append(
                PriceRow(
                    trade_date=d,
                    open=_safe_float(row.get("open") or row.get("Open")),
                    high=_safe_float(row.get("high") or row.get("High")),
                    low=_safe_float(row.get("low") or row.get("Low")),
                    close=_safe_float(row[close_col]),
                    volume=_safe_float(row.get("volume") or row.get("Volume")),
                    source=self.name,
                )
            )
        return rows

    def fetch_dividends(self, symbol: str) -> list[DividendRow]:
        # Best-effort; vnstock APIs vary by version
        try:
            from vnstock import Company

            company = Company(symbol=symbol.upper())
            if hasattr(company, "dividends"):
                df = company.dividends()
            elif hasattr(company, "dividend"):
                df = company.dividend()
            else:
                return []
            if df is None or getattr(df, "empty", True):
                return []
            rows: list[DividendRow] = []
            for _, row in df.iterrows():
                ex = row.get("ex_date") or row.get("exerciseDate") or row.get("ngaygdkhq")
                cash = row.get("cash_dividend") or row.get("cashDividendPercentage") or row.get("cash")
                rows.append(
                    DividendRow(
                        ex_date=pd.to_datetime(ex).date() if ex is not None and pd.notna(ex) else None,
                        cash_amount=_safe_float(cash),
                        source=self.name,
                    )
                )
            return rows
        except Exception as exc:  # noqa: BLE001
            logger.debug("dividends %s: %s", symbol, exc)
            return []
