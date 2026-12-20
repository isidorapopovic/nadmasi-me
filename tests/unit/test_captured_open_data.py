"""Regression tests against real sodl-licensed CSVs captured from data.gov.rs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from procurement_intel.sources import parse_codebook_csv

CAPTURED_DIR = Path(__file__).parents[1] / "fixtures" / "captured"


@pytest.mark.unit
def test_captured_kategorija_codebook_parses_cleanly() -> None:
    csv_path = CAPTURED_DIR / "kategorija-ujn-2015.csv"
    meta_path = CAPTURED_DIR / "kategorija-ujn-2015.csv.meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta["fixture_type"] == "CAPTURED_OFFICIAL_OPEN_DATA"
    assert "sodl" in meta["license"]

    rows, enc = parse_codebook_csv(csv_path.read_bytes())
    assert enc == "utf-8-sig"
    assert len(rows) == 9
    assert rows[0]["IdKategorija"] == "1"
    assert rows[0]["Naziv"] == "органи државне управе"


@pytest.mark.unit
def test_captured_vrsta_postupka_codebook_parses_cleanly() -> None:
    csv_path = CAPTURED_DIR / "vrstapostupka-ujn-2015.csv"
    meta_path = CAPTURED_DIR / "vrstapostupka-ujn-2015.csv.meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta["fixture_type"] == "CAPTURED_OFFICIAL_OPEN_DATA"

    rows, enc = parse_codebook_csv(csv_path.read_bytes())
    assert enc == "utf-8-sig"
    assert len(rows) == 8
    assert rows[0]["IdVrstaPostupka"] == "1"
    assert rows[0]["Naziv"] == "отворени поступак"
