"""Integration tests loading Phase 2 extracted tenders into Phase 1 database."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models import Tender, TenderDocument, TenderLot, TenderNotice
from procurement_intel.extraction import extract_tender_detail, persist_extracted_tender
from procurement_intel.sources import RawSourceRecord
from procurement_intel.storage import LocalRawArtifactStore


@pytest.mark.integration
def test_extracted_tender_persists_idempotently_into_phase1_db(
    db_session: Session,
    raw_store: LocalRawArtifactStore,
) -> None:
    payload: dict[str, object] = {
        "source_natural_id": "EXP-T-1",
        "title_raw": "Набавка лабораторијске опреме",
        "buyer_name_raw": "Институт Тест Београд",
        "buyer_location_raw": "Београд",
        "estimated_value": "750000.00",
        "currency": "RSD",
        "vat_basis": "VAT_EXCLUDED",
        "published_date_local": "2026-12-20",
        "lots": [{"source_natural_id": "EXP-L-1", "lot_number": "1", "title_raw": "Партија 1"}],
        "notices": [{"source_natural_id": "EXP-N-1", "notice_type_code": "CALL_FOR_TENDERS", "title_raw": "Јавни позив"}],
        "documents": [{"source_natural_id": "EXP-D-1", "original_filename": "spec.pdf", "document_category": "TENDER_DOCS"}],
    }
    rec = RawSourceRecord(
        source_system="official_export",
        entity_type="tender",
        source_natural_id="EXP-T-1",
        source_url=None,
        payload=payload,
        fetched_at_utc=datetime.now(tz=UTC),
    )
    extracted = extract_tender_detail(rec)

    res1 = persist_extracted_tender(
        session=db_session, raw_store=raw_store, extracted=extracted, raw_payload=payload
    )
    assert res1.failed == 0
    assert res1.inserted == 5  # buyer + tender + lot + notice + doc

    # Re-run identical extraction -> unchanged
    res2 = persist_extracted_tender(
        session=db_session, raw_store=raw_store, extracted=extracted, raw_payload=payload
    )
    assert res2.inserted == 0
    assert res2.updated == 0
    assert res2.unchanged == 5

    tender = db_session.execute(
        select(Tender).where(Tender.source_natural_id == "EXP-T-1")
    ).scalar_one()
    assert len(db_session.execute(select(TenderLot).where(TenderLot.tender_id == tender.id)).scalars().all()) == 1
    assert len(db_session.execute(select(TenderNotice).where(TenderNotice.tender_id == tender.id)).scalars().all()) == 1
    assert len(db_session.execute(select(TenderDocument).where(TenderDocument.tender_id == tender.id)).scalars().all()) == 1
