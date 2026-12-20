"""Unit tests for the supported export-based ingestion adapter (CSV, XLSX, JSON)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from openpyxl import Workbook

from procurement_intel.sources import LocalExportAdapter


@pytest.mark.unit
def test_export_adapter_reads_csv_with_column_mapping_and_empty_to_none(tmp_path: Path) -> None:
    csv_file = tmp_path / "export.csv"
    csv_file.write_text(
        "Id,Naziv,ProcenjenaVrednost,PublishDate\n"
        "411933,Набавка услуга,,2026-12-20\n",
        encoding="utf-8-sig",
    )
    adapter = LocalExportAdapter(
        csv_file,
        source_system="manual_export",
        natural_id_field="source_natural_id",
        column_mapping={
            "Id": "source_natural_id",
            "Naziv": "title_raw",
            "ProcenjenaVrednost": "estimated_value",
            "PublishDate": "published_date_local",
        },
    )
    records = list(adapter.iter_records())
    assert len(records) == 1
    assert records[0].source_natural_id == "411933"
    assert records[0].payload["title_raw"] == "Набавка услуга"
    assert records[0].payload["estimated_value"] is None  # empty string != 0


@pytest.mark.unit
def test_export_adapter_reads_xlsx(tmp_path: Path) -> None:
    xlsx_file = tmp_path / "export.xlsx"
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["source_natural_id", "title_raw", "estimated_value"])
    ws.append(["90001", "Тест XLSX набавка", "250000.00"])
    wb.save(xlsx_file)
    wb.close()

    records = list(LocalExportAdapter(xlsx_file).iter_records())
    assert len(records) == 1
    assert records[0].source_natural_id == "90001"
    assert records[0].payload["estimated_value"] == "250000.00"


@pytest.mark.unit
def test_export_adapter_reads_json_list(tmp_path: Path) -> None:
    json_file = tmp_path / "export.json"
    json_file.write_text(
        json.dumps([{"source_natural_id": "J-1", "title_raw": "JSON test"}], ensure_ascii=False),
        encoding="utf-8",
    )
    records = list(LocalExportAdapter(json_file).iter_records())
    assert len(records) == 1
    assert records[0].source_natural_id == "J-1"
