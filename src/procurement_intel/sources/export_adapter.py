"""Supported export-based ingestion adapter (CSV, XLSX, JSON).

Used whenever direct automated portal collection is disallowed (e.g.,
jnportal.ujn.gov.rs/robots.txt Disallow: /) or when ingesting official
manual exports without modifying database or business logic.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from procurement_intel.errors import PermanentParseError
from procurement_intel.sources.data_gov_rs import decode_csv_bytes
from procurement_intel.sources.protocol import RawSourceRecord


class LocalExportAdapter:
    """Reads user-supplied official CSV, XLSX, or JSON export files."""

    def __init__(
        self,
        file_path: Path | str,
        *,
        source_system: str = "official_export",
        entity_type: str = "tender",
        natural_id_field: str = "source_natural_id",
        column_mapping: dict[str, str] | None = None,
    ) -> None:
        self._path = Path(file_path)
        self.source_system = source_system
        self._entity_type = entity_type
        self._natural_id_field = natural_id_field
        self._column_mapping = column_mapping or {}

    def _remap(self, row: dict[str, Any]) -> dict[str, Any]:
        if not self._column_mapping:
            return row
        remapped: dict[str, Any] = {}
        for key, value in row.items():
            target = self._column_mapping.get(key, key)
            remapped[target] = value
        return remapped

    def _clean_empty(self, value: Any) -> Any:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped != "" else None
        return value

    def _load_rows(self) -> list[dict[str, Any]]:
        if not self._path.is_file():
            raise PermanentParseError(f"Export file not found: {self._path}")
        suffix = self._path.suffix.lower()

        if suffix == ".json":
            raw = json.loads(self._path.read_text(encoding="utf-8-sig"))
            if isinstance(raw, list):
                return [dict(r) for r in raw]
            if isinstance(raw, dict):
                return [raw]
            raise PermanentParseError(f"Unsupported JSON export root type: {type(raw).__name__}")

        if suffix == ".csv":
            text, _enc = decode_csv_bytes(self._path.read_bytes())
            reader = csv.DictReader(io.StringIO(text))
            if not reader.fieldnames:
                raise PermanentParseError("CSV export missing header row")
            return [
                {k: self._clean_empty(v) for k, v in row.items() if k is not None}
                for row in reader
            ]

        if suffix == ".xlsx":
            wb = load_workbook(filename=self._path, read_only=True, data_only=True)
            try:
                ws = wb.active
                if ws is None:
                    return []
                rows_iter = ws.iter_rows(values_only=True)
                try:
                    header_row = next(rows_iter)
                except StopIteration:
                    return []
                headers = [str(h).strip() if h is not None else "" for h in header_row]
                results: list[dict[str, Any]] = []
                for values in rows_iter:
                    row_dict = {
                        headers[i]: self._clean_empty(values[i])
                        for i in range(len(headers))
                        if headers[i]
                    }
                    if any(v is not None for v in row_dict.values()):
                        results.append(row_dict)
                return results
            finally:
                wb.close()

        raise PermanentParseError(f"Unsupported export format: {suffix!r}")

    def iter_records(self) -> Iterator[RawSourceRecord]:
        fetched_at = datetime.now(tz=UTC)
        for idx, raw_row in enumerate(self._load_rows(), start=1):
            mapped = self._remap(raw_row)
            nat_id = mapped.get(self._natural_id_field)
            if nat_id is None or str(nat_id).strip() == "":
                raise PermanentParseError(
                    f"Row {idx} missing required natural ID field {self._natural_id_field!r}"
                )
            yield RawSourceRecord(
                source_system=self.source_system,
                entity_type=self._entity_type,
                source_natural_id=str(nat_id).strip(),
                source_url=mapped.get("source_url"),
                payload=mapped,
                fetched_at_utc=fetched_at,
            )
