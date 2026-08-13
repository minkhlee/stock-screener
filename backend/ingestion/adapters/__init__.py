from __future__ import annotations

import logging
from typing import Iterable, Optional

from ingestion.adapters.base import DataAdapter
from ingestion.adapters.fireant_adapter import FireantAdapter
from ingestion.adapters.vietstock_adapter import VietstockAdapter
from ingestion.adapters.vnstock_adapter import VnstockAdapter

logger = logging.getLogger(__name__)

SOURCE_PRIORITY = ["vnstock", "fireant", "vietstock"]


def get_adapters(*, include_unavailable: bool = False) -> list[DataAdapter]:
    candidates: list[DataAdapter] = [
        VnstockAdapter(),
        FireantAdapter(),
        VietstockAdapter(),
    ]
    ordered: list[DataAdapter] = []
    for name in SOURCE_PRIORITY:
        for adapter in candidates:
            if adapter.name == name:
                if include_unavailable or adapter.is_available():
                    ordered.append(adapter)
                elif adapter.name == "vietstock":
                    # keep vietstock as best-effort optional
                    ordered.append(adapter)
                break
    return ordered


def get_primary_adapter() -> Optional[DataAdapter]:
    adapters = get_adapters()
    return adapters[0] if adapters else None


def merge_by_priority(values: Iterable[tuple[str, object]]) -> object | None:
    """Pick first non-null value by SOURCE_PRIORITY order of sources."""
    by_source = {s: v for s, v in values}
    for source in SOURCE_PRIORITY:
        if source in by_source and by_source[source] is not None:
            return by_source[source]
    return None
