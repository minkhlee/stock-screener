from __future__ import annotations

import logging
import re
from datetime import date, datetime, timedelta
from typing import Any, Optional

import httpx
from bs4 import BeautifulSoup

from ingestion.adapters.base import (
    CompanyInfo,
    DataAdapter,
    PriceRow,
    RatioRow,
    StatementRow,
    normalize_key,
)

logger = logging.getLogger(__name__)

BASE = "https://finance.vietstock.vn"


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, str):
        value = value.replace(",", "").replace("%", "").strip()
        if not value or value == "-":
            return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class VietstockAdapter(DataAdapter):
    """Best-effort scraper for Vietstock. May break when site changes."""

    name = "vietstock"

    def __init__(self) -> None:
        self._headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/json",
            "Referer": BASE,
        }

    def is_available(self) -> bool:
        # Always "available" as best-effort; failures are soft
        return True

    def _get_html(self, path: str) -> Optional[str]:
        url = path if path.startswith("http") else f"{BASE}{path}"
        try:
            with httpx.Client(timeout=25.0, headers=self._headers, follow_redirects=True) as client:
                resp = client.get(url)
                if resp.status_code >= 400:
                    return None
                return resp.text
        except Exception as exc:  # noqa: BLE001
            logger.debug("Vietstock GET failed %s: %s", path, exc)
            return None

    def _get_json(self, url: str, params: Optional[dict] = None) -> Any:
        try:
            with httpx.Client(timeout=25.0, headers=self._headers, follow_redirects=True) as client:
                resp = client.get(url, params=params)
                if resp.status_code >= 400:
                    return None
                return resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Vietstock JSON failed %s: %s", url, exc)
            return None

    def list_symbols(self) -> list[CompanyInfo]:
        # Soft fallback — rely on other adapters for universe
        return []

    def fetch_company_info(self, symbol: str) -> Optional[CompanyInfo]:
        html = self._get_html(f"/{symbol.upper()}-CT.htm")
        if not html:
            return None
        soup = BeautifulSoup(html, "lxml")
        title = soup.find("title")
        name = None
        if title:
            name = title.get_text(strip=True).split("-")[0].strip()
        industry = None
        for label in soup.select(".company-info span, .stock-info span, .row-info"):
            text = label.get_text(" ", strip=True)
            if "Ngành" in text or "Industry" in text:
                industry = text.split(":")[-1].strip()
        return CompanyInfo(symbol=symbol.upper(), name=name, industry=industry, source=self.name)

    def _parse_table_financials(self, html: str, statement_type: str) -> list[StatementRow]:
        soup = BeautifulSoup(html, "lxml")
        table = soup.find("table")
        if not table:
            return []
        headers = [th.get_text(strip=True) for th in table.select("thead th, tr th")]
        period_headers = []
        for h in headers[1:]:
            # Match 2024, Quý 1/2024, Q1/2024
            m = re.search(r"(?:Q|Quý\s*)?(\d)?[/\s-]*?(20\d{2})", h, re.IGNORECASE)
            if not m:
                continue
            q, year = m.group(1), m.group(2)
            if q and q in "1234":
                period_headers.append((f"{year}-Q{q}", "quarter"))
            else:
                period_headers.append((year, "year"))
        rows: list[StatementRow] = []
        body_rows = table.select("tbody tr") or table.select("tr")[1:]
        for tr in body_rows:
            cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
            if len(cells) < 2:
                continue
            label = cells[0]
            key = normalize_key(label)
            for idx, (period, period_type) in enumerate(period_headers):
                if idx + 1 >= len(cells):
                    break
                val = _safe_float(cells[idx + 1])
                if val is None:
                    continue
                rows.append(
                    StatementRow(
                        statement_type=statement_type,
                        item_key=key,
                        item_label=label,
                        period=period,
                        period_type=period_type,
                        value=val,
                        source=self.name,
                    )
                )
        return rows

    def fetch_income_statement(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        # Common Vietstock finance page patterns
        html = self._get_html(f"/{symbol.upper()}/tai-chinh.htm")
        if not html:
            html = self._get_html(f"/{symbol.upper()}-KQKD.htm")
        if not html:
            return []
        return self._parse_table_financials(html, "income")

    def fetch_balance_sheet(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        html = self._get_html(f"/{symbol.upper()}/can-doi-ke-toan.htm")
        if not html:
            return []
        return self._parse_table_financials(html, "balance")

    def fetch_cash_flow(self, symbol: str, period_type: str = "year") -> list[StatementRow]:
        html = self._get_html(f"/{symbol.upper()}/luu-chuyen-tien-te.htm")
        if not html:
            return []
        return self._parse_table_financials(html, "cashflow")

    def fetch_ratios(self, symbol: str, period_type: str = "year") -> list[RatioRow]:
        html = self._get_html(f"/{symbol.upper()}/tai-chinh.htm")
        if not html:
            return []
        soup = BeautifulSoup(html, "lxml")
        rows: list[RatioRow] = []
        # scrape key-value metric cards if present
        for node in soup.select(".finance-info .row, .stock-financial .item, .box-finance li"):
            text = node.get_text(" ", strip=True)
            if ":" not in text:
                continue
            label, val_s = text.split(":", 1)
            val = _safe_float(val_s)
            if val is None:
                continue
            rows.append(
                RatioRow(
                    ratio_key=normalize_key(label),
                    ratio_label=label.strip(),
                    period=str(date.today().year),
                    period_type="year",
                    value=val,
                    source=self.name,
                )
            )
        return rows

    def fetch_price_history(
        self, symbol: str, start: Optional[date] = None, end: Optional[date] = None
    ) -> list[PriceRow]:
        # Vietstock chart endpoints are unstable; return empty as soft fail
        end = end or date.today()
        start = start or (end - timedelta(days=30))
        _ = (symbol, start, end)
        return []
