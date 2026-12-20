"""Unit tests for separated listing, tender, notice, lot, and document extractors."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from procurement_intel.extraction import (
    discover_notice_refs,
    extract_tender_detail,
)
from procurement_intel.sources import DateFilter, RawSourceRecord


@pytest.mark.unit
def test_date_filter_dx_expression_and_discovery_filtering() -> None:
    flt = DateFilter(field_name="PublishDate", operator=">=", value="2026-12-20")
    assert flt.to_dx_expression() == ["PublishDate", ">=", "2026-12-20"]

    now = datetime.now(tz=UTC)
    recs = [
        RawSourceRecord("exp", "notice", "N-OLD", None, {"PublishDate": "2026-12-19", "tender_natural_id": "T-1"}, now),
        RawSourceRecord("exp", "notice", "N-NEW", None, {"PublishDate": "2026-12-20", "tender_natural_id": "T-2"}, now),
        RawSourceRecord("exp", "notice", "N-NONE", None, {"tender_natural_id": "T-3"}, now),
    ]
    found = discover_notice_refs(recs, date_filter=flt)
    assert [r.notice_natural_id for r in found] == ["N-NEW"]
    assert found[0].published_date_local == date(2026, 12, 20)


@pytest.mark.unit
def test_unavailable_vs_confirmed_empty_collections() -> None:
    now = datetime.now(tz=UTC)
    # Missing keys -> None (UNAVAILABLE)
    rec_missing = RawSourceRecord(
        "exp", "tender", "T-MISS", None, {"title_raw": "Bez polja"}, now
    )
    t_miss = extract_tender_detail(rec_missing)
    assert t_miss.lots is None
    assert t_miss.notices is None
    assert t_miss.documents is None
    assert t_miss.estimated_value is None

    # Explicit empty lists -> [] (CONFIRMED EMPTY)
    rec_empty = RawSourceRecord(
        "exp",
        "tender",
        "T-EMPTY",
        None,
        {"title_raw": "Potvrdjeno prazno", "lots": [], "notices": [], "documents": []},
        now,
    )
    t_empty = extract_tender_detail(rec_empty)
    assert t_empty.lots == []
    assert t_empty.notices == []
    assert t_empty.documents == []


@pytest.mark.unit
def test_extracts_all_nested_sections_and_amendment_flag() -> None:
    now = datetime.now(tz=UTC)
    rec = RawSourceRecord(
        "exp",
        "tender",
        "T-FULL",
        "https://example.invalid/tender/T-FULL",
        {
            "portal_reference_number": "JN-01",
            "title_raw": "Оквирни споразум за ИТ услуге",
            "procurement_technique_raw": "Оквирни споразум",
            "buyer_name_raw": "Тест наручилац",
            "estimated_value": "500000,50",
            "currency": "RSD",
            "vat_basis": "VAT_EXCLUDED",
            "lots": [{"source_natural_id": "L-1", "lot_number": 1, "title_raw": "Partija 1", "estimated_value": "500000.50"}],
            "notices": [
                {"source_natural_id": "N-1", "notice_type_code": "CALL_FOR_TENDERS", "title_raw": "Poziv"},
                {"source_natural_id": "N-2", "notice_type_code": "CORRIGENDUM", "title_raw": "Ispravka"},
            ],
            "documents": [
                {"source_natural_id": "D-1", "original_filename": "doc.pdf", "document_category": "TENDER_DOCS"}
            ],
        },
        now,
    )
    t = extract_tender_detail(rec)
    assert t.is_framework_agreement is True
    assert t.estimated_value == Decimal("500000.50")
    assert t.lots is not None and len(t.lots) == 1
    assert t.notices is not None and len(t.notices) == 2
    assert t.notices[0].is_amendment is False
    assert t.notices[1].is_amendment is True
    assert t.documents is not None and len(t.documents) == 1
