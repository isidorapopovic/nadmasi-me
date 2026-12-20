"""Integration tests for FK constraints, duplicate prevention, and 1:N cardinalities."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from procurement_intel.db.models import (
    Company,
    Tender,
    TenderAward,
    TenderBid,
    TenderDocument,
    TenderLot,
    TenderNotice,
)
from procurement_intel.hashing import sha256_bytes
from procurement_intel.repositories import IngestionMetaRepository


@pytest.mark.integration
def test_foreign_key_constraint_rejects_orphan_lot(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="lot")
    bad_lot = TenderLot(
        id=uuid4(),
        tender_id=uuid4(),  # nonexistent parent tender
        source_system="syn",
        source_natural_id="LOT-ORPHAN",
        title_raw="Test lot",
        payload_sha256=sha256_bytes(b"lot"),
        last_run_id=run.id,
    )
    db_session.add(bad_lot)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


@pytest.mark.integration
def test_unique_constraint_prevents_duplicate_tender(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="tender")
    h = sha256_bytes(b"t1")
    t1 = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="DUP-1",
        title_raw="Prvi tender",
        payload_sha256=h,
        last_run_id=run.id,
    )
    t2 = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="DUP-1",
        title_raw="Dupli tender",
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add(t1)
    db_session.flush()
    db_session.add(t2)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


@pytest.mark.integration
def test_one_tender_supports_multiple_notices_lots_bids_awards_docs(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="bundle")
    h = sha256_bytes(b"x")

    ca = Company(
        id=uuid4(),
        source_system="syn",
        source_natural_id="CA-1",
        legal_name_raw="Наручилац 1",
        is_contracting_authority=True,
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add(ca)
    db_session.flush()

    tender = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="T-MULTI",
        contracting_authority_id=ca.id,
        title_raw="Тендер са више партија",
        estimated_value=Decimal("500000.00"),
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add(tender)
    db_session.flush()

    for i in range(2):
        db_session.add(
            TenderNotice(
                id=uuid4(),
                tender_id=tender.id,
                source_system="syn",
                source_natural_id=f"N-{i}",
                title_raw=f"Oglas {i}",
                payload_sha256=h,
                last_run_id=run.id,
            )
        )
        lot = TenderLot(
            id=uuid4(),
            tender_id=tender.id,
            source_system="syn",
            source_natural_id=f"L-{i}",
            title_raw=f"Partija {i}",
            estimated_value=Decimal("250000.00"),
            payload_sha256=h,
            last_run_id=run.id,
        )
        db_session.add(lot)
        db_session.flush()
        db_session.add(
            TenderBid(
                id=uuid4(),
                tender_id=tender.id,
                lot_id=lot.id,
                source_system="syn",
                source_natural_id=f"B-{i}",
                bid_value=Decimal("240000.00"),
                payload_sha256=h,
                last_run_id=run.id,
            )
        )
        db_session.add(
            TenderAward(
                id=uuid4(),
                tender_id=tender.id,
                lot_id=lot.id,
                decision_type="AWARD",
                awarded_value=Decimal("235000.00"),
                source_system="syn",
                source_natural_id=f"A-{i}",
                payload_sha256=h,
                last_run_id=run.id,
            )
        )
        db_session.add(
            TenderDocument(
                id=uuid4(),
                tender_id=tender.id,
                original_filename=f"doc_{i}.pdf",
                source_system="syn",
                source_natural_id=f"D-{i}",
                payload_sha256=h,
                last_run_id=run.id,
            )
        )
    db_session.flush()
    db_session.refresh(tender)
    assert len(tender.notices) == 2
    assert len(tender.lots) == 2
    assert len(tender.bids) == 2
    assert len(tender.awards) == 2
    assert len(tender.documents) == 2
