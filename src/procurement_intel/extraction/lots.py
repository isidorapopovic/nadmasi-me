"""Procurement lot extractor preserving unavailable vs confirmed-empty distinction."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any


@dataclass(frozen=True)
class ExtractedLot:
    source_system: str
    source_natural_id: str
    tender_natural_id: str
    lot_number: str | None
    title_raw: str
    cpv_code: str | None
    estimated_value: Decimal | None
    currency: str
    vat_basis: str
    status_code: str | None
    source_url: str | None


def _to_decimal_or_none(value: Any) -> Decimal | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        return Decimal(str(value).replace(",", ".").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def extract_lots(
    payload: dict[str, Any],
    *,
    source_system: str,
    tender_natural_id: str,
) -> list[ExtractedLot] | None:
    """Extract lots.

    Returns:
        - `None` when lots field is absent (information UNAVAILABLE).
        - `[]` when explicitly empty list (CONFIRMED undivided tender).
    """
    if "lots" not in payload or payload["lots"] is None:
        return None
    raw_items = payload["lots"]
    if not isinstance(raw_items, list):
        return None

    lots: list[ExtractedLot] = []
    for item in raw_items:
        lots.append(
            ExtractedLot(
                source_system=source_system,
                source_natural_id=str(item["source_natural_id"]),
                tender_natural_id=tender_natural_id,
                lot_number=str(item["lot_number"]) if item.get("lot_number") is not None else None,
                title_raw=str(item["title_raw"]),
                cpv_code=item.get("cpv_code"),
                estimated_value=_to_decimal_or_none(item.get("estimated_value")),
                currency=str(item.get("currency") or "RSD").upper(),
                vat_basis=str(item.get("vat_basis") or "UNKNOWN"),
                status_code=item.get("status_code"),
                source_url=item.get("source_url"),
            )
        )
    return lots
