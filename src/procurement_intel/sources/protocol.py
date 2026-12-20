"""Configurable source adapter seams separating discovery, detail, and exports."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal, Protocol

FilterOperator = Literal["=", "!=", ">", ">=", "<", "<=", "contains"]


@dataclass(frozen=True)
class DateFilter:
    """Represents a listing filter such as ['PublishDate', '>=', '2026-12-20']."""

    field_name: str
    operator: FilterOperator
    value: str

    def to_dx_expression(self) -> list[str]:
        """Serialize to DevExtreme-compatible filter array."""
        return [self.field_name, self.operator, self.value]


@dataclass(frozen=True)
class RawSourceRecord:
    """Raw extracted payload preserving provenance before validation/mapping."""

    source_system: str
    entity_type: str
    source_natural_id: str
    source_url: str | None
    payload: dict[str, Any]
    fetched_at_utc: datetime
    availability_notes: dict[str, str] = field(default_factory=dict)


class NoticeDiscoveryAdapter(Protocol):
    """Seam for discovering notice/listing identifiers separately from details."""

    source_system: str

    def discover_notices(
        self,
        *,
        date_filter: DateFilter | None = None,
        limit: int | None = None,
    ) -> Iterator[RawSourceRecord]: ...


class TenderDetailAdapter(Protocol):
    """Seam for extracting full details of a single procurement procedure."""

    source_system: str

    def fetch_tender_detail(self, tender_natural_id: str) -> RawSourceRecord | None: ...


class ExportAdapter(Protocol):
    """Seam for reading supported official CSV/XLSX/JSON exports."""

    source_system: str

    def iter_records(self) -> Iterator[RawSourceRecord]: ...
