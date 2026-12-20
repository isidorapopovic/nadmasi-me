"""Listing & notice discovery extractor (separated from tender detail extraction)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from procurement_intel.sources.protocol import DateFilter, RawSourceRecord


@dataclass(frozen=True)
class DiscoveredNoticeRef:
    """Lightweight reference emitted by listing discovery."""

    source_system: str
    notice_natural_id: str
    tender_natural_id: str | None
    notice_type_code: str | None
    published_date_local: date | None
    source_url: str | None


def _parse_iso_date(raw: object) -> date | None:
    if raw is None:
        return None
    if isinstance(raw, date):
        return raw
    text = str(raw).strip()
    if not text:
        return None
    return date.fromisoformat(text[:10])


def matches_date_filter(record_date: date | None, date_filter: DateFilter | None) -> bool:
    """Evaluate a DateFilter (e.g. ['PublishDate', '>=', '2026-12-20']) safely."""
    if date_filter is None:
        return True
    if record_date is None:
        return False
    target = date.fromisoformat(date_filter.value[:10])
    op = date_filter.operator
    if op == ">=":
        return record_date >= target
    if op == ">":
        return record_date > target
    if op == "<=":
        return record_date <= target
    if op == "<":
        return record_date < target
    if op == "=":
        return record_date == target
    if op == "!=":
        return record_date != target
    return False


def discover_notice_refs(
    records: Iterable[RawSourceRecord],
    *,
    date_filter: DateFilter | None = None,
) -> list[DiscoveredNoticeRef]:
    """Extract lightweight notice/tender discovery refs from listing records."""
    discovered: list[DiscoveredNoticeRef] = []
    for rec in records:
        p = rec.payload
        pub_date = _parse_iso_date(
            p.get("published_date_local") or p.get("PublishDate")
        )
        if not matches_date_filter(pub_date, date_filter):
            continue
        notice_id = str(
            p.get("notice_natural_id") or p.get("source_natural_id") or rec.source_natural_id
        )
        tender_id = p.get("tender_natural_id")
        discovered.append(
            DiscoveredNoticeRef(
                source_system=rec.source_system,
                notice_natural_id=notice_id,
                tender_natural_id=str(tender_id) if tender_id is not None else None,
                notice_type_code=p.get("notice_type_code"),
                published_date_local=pub_date,
                source_url=rec.source_url or p.get("source_url"),
            )
        )
    return discovered
