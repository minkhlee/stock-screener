from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any, Optional

import httpx

from app.config import get_settings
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

BASE_URL = "https://restv2.fireant.vn"


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


class FireantAdapter(DataAdapter):
    name = "fireant"

    def __init__(self, token: Optional[str] = None) -> None:
        self.token = token if token is not None else get_settings().fireant_token
        self._client: Optional[httpx.Client] = None

    def is_available(self) -> bool:
        return bool(self.token)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "User-Agent": "stock-screener/1.0",
        }

    def _get(self, path: str, params: Optional[dict] = None) -> Any:
        if not self.is_available():
            return None
        url = f"{BASE_URL}{path}"
        try:
            with httpx.Client(timeout=30.0, headers=self._headers()) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 401:
                    logger.warning("FireAnt unauthorized — check FIREANT_TOKEN")
                    return None
                if resp.status_code >= 400:
                    logger.debug("FireAnt %s -> %s", path, resp.status_code)
                    return None
                return resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.debug("FireAnt request failed %s: %s", path, exc)
            return None

    def list_symbols(self) -> list[CompanyInfo]:
        data = self._get("/symbols")
        if not data:
            return []
        results: list[CompanyInfo] = []
        items = data if isinstance(data, list) else data.get("data") or data.get("symbols") or []
        for item in items:
            if isinstance(item, str):
                results.append(CompanyInfo(symbol=item.upper(), source=self.name))
                continue
            sym = (item.get("symbol") or item.get("code") or "").upper()
            if not sym:
                continue
            results.append(
                CompanyInfo(
                    symbol=sym,
                    name=item.get("name") or item.get("fullName"),
                    exchange=item.get("exchange") or item.get("board"),
                    industry=item.get("industry") or item.get("icbName"),
                    source=self.name,
                )
            )
        return results

    def fetch_company_info(self, symbol: str) -> Optional[CompanyInfo]:
        data = self._get(f"/symbols/{symbol.upper()}/fundamental")
        if not data:
            data = self._get(f"/symbols/{symbol.upper()}")
        if not data:
            return CompanyInfo(symbol=symbol.upper(), source=self.name) if self.is_available() else None
        payload = data if isinstance(data, dict) else {}
        return CompanyInfo(
            symbol=symbol.upper(),
            name=payload.get("companyName") or payload.get("name") or payload.get("fullName"),
            exchange=payload.get("exchange") or payload.get("floor"),
            industry=payload.get("industryName") or payload.get("icbName"),
            sector=payload.get("sector"),
            source=self.name,
        )

    def _parse_financials(self, data: Any, statement_type: str) -> list[StatementRow]:
        rows: list[StatementRow] = []
        if not data:
            return rows
        items = data if isinstance(data, list) else data.get("data") or data.get("items") or []
        for entry in items:
            if not isinstance(entry, dict):
                continue
            year = entry.get("year") or entry.get("yearReport")
            quarter = entry.get("quarter") or entry.get("lengthReport")
            if year and quarter and int(quarter) <= 4:
                period = f"{int(year)}-Q{int(quarter)}"
                period_type = "quarter"
            elif year:
                period = str(int(year))
                period_type = "year"
            else:
                continue
            values = entry.get("values") or entry.get("items") or entry
            if isinstance(values, dict):
                iterable = values.items()
            else:
                continue
            for key, val in iterable:
                if key in ("year", "quarter", "yearReport", "lengthReport", "values", "items"):
                    continue
                num = _safe_float(val)
                if num is None:
                    continue
                rows.append(
                    StatementRow(
                        statement_type=statement_type,
                        item_key=normalize_key(str(key)),
                        item_label=str(key),
                        period=period,
                        period_type=period_type,
                        value=num,
                        source=self.name,
                    )
                )
        return rows

    def fetch_income_statement(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        data = self._get(f"/symbols/{symbol.upper()}/financial-reports", params={"type": "1"})
        return self._parse_financials(data, "income")

    def fetch_balance_sheet(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        data = self._get(f"/symbols/{symbol.upper()}/financial-reports", params={"type": "2"})
        return self._parse_financials(data, "balance")

    def fetch_cash_flow(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        data = self._get(f"/symbols/{symbol.upper()}/financial-reports", params={"type": "3"})
        return self._parse_financials(data, "cashflow")

    def fetch_ratios(self, symbol: str, period_type: str = "year") -> list[RatioRow]:
        data = self._get(f"/symbols/{symbol.upper()}/financial-indicators")
        if not data:
            return []
        rows: list[RatioRow] = []
        items = data if isinstance(data, list) else data.get("data") or []
        for entry in items:
            if not isinstance(entry, dict):
                continue
            year = entry.get("year") or entry.get("yearReport")
            if not year:
                continue
            period = str(int(year))
            for key, val in entry.items():
                if key in ("year", "quarter", "yearReport", "symbol"):
                    continue
                num = _safe_float(val)
                if num is None:
                    continue
                rows.append(
                    RatioRow(
                        ratio_key=normalize_key(str(key)),
                        ratio_label=str(key),
                        period=period,
                        period_type="year",
                        value=num,
                        source=self.name,
                    )
                )
        return rows

    def fetch_price_history(
        self, symbol: str, start: Optional[date] = None, end: Optional[date] = None
    ) -> list[PriceRow]:
        end = end or date.today()
        start = start or (end - timedelta(days=365))
        start_ms = int(datetime.combine(start, datetime.min.time()).timestamp() * 1000)
        end_ms = int(datetime.combine(end, datetime.max.time()).timestamp() * 1000)
        data = self._get(
            f"/symbols/{symbol.upper()}/historical-quotes",
            params={"startDate": start_ms, "endDate": end_ms},
        )
        if not data:
            return []
        items = data if isinstance(data, list) else data.get("data") or []
        rows: list[PriceRow] = []
        for entry in items:
            if not isinstance(entry, dict):
                continue
            raw = entry.get("date") or entry.get("time") or entry.get("tradingDate")
            if raw is None:
                continue
            if isinstance(raw, (int, float)):
                d = datetime.utcfromtimestamp(raw / 1000 if raw > 1e12 else raw).date()
            else:
                try:
                    d = datetime.fromisoformat(str(raw).replace("Z", "")).date()
                except Exception:  # noqa: BLE001
                    continue
            rows.append(
                PriceRow(
                    trade_date=d,
                    open=_safe_float(entry.get("open") or entry.get("priceOpen")),
                    high=_safe_float(entry.get("high") or entry.get("priceHigh")),
                    low=_safe_float(entry.get("low") or entry.get("priceLow")),
                    close=_safe_float(entry.get("close") or entry.get("priceClose") or entry.get("price")),
                    volume=_safe_float(entry.get("volume") or entry.get("totalVolume")),
                    source=self.name,
                )
            )
        return rows

    def fetch_dividends(self, symbol: str) -> list[DividendRow]:
        data = self._get(f"/symbols/{symbol.upper()}/dividends")
        if not data:
            return []
        items = data if isinstance(data, list) else data.get("data") or []
        rows: list[DividendRow] = []
        for entry in items:
            if not isinstance(entry, dict):
                continue
            ex = entry.get("exDate") or entry.get("exerciseDate")
            ex_date = None
            if ex:
                try:
                    if isinstance(ex, (int, float)):
                        ex_date = datetime.utcfromtimestamp(ex / 1000 if ex > 1e12 else ex).date()
                    else:
                        ex_date = datetime.fromisoformat(str(ex).replace("Z", "")).date()
                except Exception:  # noqa: BLE001
                    ex_date = None
            rows.append(
                DividendRow(
                    ex_date=ex_date,
                    cash_amount=_safe_float(entry.get("cashDividend") or entry.get("value")),
                    stock_ratio=_safe_float(entry.get("stockDividend")),
                    source=self.name,
                )
            )
        return rows
