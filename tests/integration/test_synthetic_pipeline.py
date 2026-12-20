"""End-to-end Phase 1 test using ONLY the explicitly labeled synthetic fixture."""

from __future__ import annotations

import json
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models import (
    Contract,
    FailedIngestionRecord,
    IngestionCheckpoint,
    Tender,
    TenderAward,
    TenderBid,
)
from procurement_intel.pipeline import ingest_bundle_bytes
from procurement_intel.storage import LocalRawArtifactStore


@pytest.mark.integration
def test_synthetic_bundle_loads_idempotently_and_preserves_distinct_values(
    db_session: Session,
    raw_store: LocalRawArtifactStore,
    synthetic_bundle_bytes: bytes,
) -> None:
    raw_json = json.loads(synthetic_bundle_bytes.decode("utf-8"))
    assert raw_json["_fixture_type"] == "SYNTHETIC"

    # First run: inserts all entities
    stats1 = ingest_bundle_bytes(
        session=db_session,
        raw_store=raw_store,
        raw_bytes=synthetic_bundle_bytes,
        source_system="synthetic_test",
        bundle_natural_id="SYN-BUNDLE-001",
    )
    assert stats1.failed == 0
    assert stats1.inserted == 16  # 3 companies + 1 tender + 2 notices + 2 lots + 3 bids + 2 awards + 1 contract + 2 docs
    assert stats1.updated == 0

    # Verify all four distinct monetary values
    tender = db_session.execute(
        select(Tender).where(Tender.source_natural_id == "SYN-TND-001")
    ).scalar_one()
    bid = db_session.execute(
        select(TenderBid).where(TenderBid.source_natural_id == "SYN-BID-001")
    ).scalar_one()
    award = db_session.execute(
        select(TenderAward).where(TenderAward.source_natural_id == "SYN-AWD-001")
    ).scalar_one()
    contract = db_session.execute(
        select(Contract).where(Contract.source_natural_id == "SYN-CTR-001")
    ).scalar_one()

    assert tender.estimated_value == Decimal("10000000.00")
    assert bid.bid_value == Decimal("5450000.00")
    assert award.awarded_value == Decimal("5400000.00")
    assert contract.final_contract_value == Decimal("6480000.00")
    assert contract.vat_basis == "VAT_INCLUDED"
    assert tender.title_raw == "Набавка опреме за одржавање водоводне мреже"
    assert tender.title_normalized == "nabavka opreme za održavanje vodovodne mreže"

    # Second run with identical bytes: 0 inserts, 0 updates, all unchanged + artifact deduplicated
    stats2 = ingest_bundle_bytes(
        session=db_session,
        raw_store=raw_store,
        raw_bytes=synthetic_bundle_bytes,
        source_system="synthetic_test",
        bundle_natural_id="SYN-BUNDLE-001",
    )
    assert stats2.inserted == 0
    assert stats2.updated == 0
    assert stats2.unchanged == 16
    assert stats2.failed == 0

    cp = db_session.execute(
        select(IngestionCheckpoint).where(
            IngestionCheckpoint.source_system == "synthetic_test",
            IngestionCheckpoint.entity_type == "bundle",
        )
    ).scalar_one()
    assert cp.last_successful_source_id == "SYN-BUNDLE-001"


@pytest.mark.integration
def test_invalid_record_routes_to_failed_ingestion_records(
    db_session: Session,
    raw_store: LocalRawArtifactStore,
) -> None:
    bad_bundle = {
        "_fixture_type": "SYNTHETIC",
        "tenders": [
            {
                "source_system": "synthetic_test",
                "source_natural_id": "SYN-BAD-1",
                "title_raw": "Bad negative tender",
                "estimated_value": "-50.00",
                "currency": "RSD",
            }
        ],
    }
    stats = ingest_bundle_bytes(
        session=db_session,
        raw_store=raw_store,
        raw_bytes=json.dumps(bad_bundle).encode("utf-8"),
        source_system="synthetic_test",
        bundle_natural_id="SYN-BAD-BUNDLE",
    )
    assert stats.failed == 1
    assert stats.inserted == 0
    failures = db_session.execute(
        select(FailedIngestionRecord).where(FailedIngestionRecord.run_id == stats.run_id)
    ).scalars().all()
    assert len(failures) == 1
    assert failures[0].error_class == "ValidationError"
    assert failures[0].source_natural_id == "SYN-BAD-1"
    # Failed/partial runs must NEVER advance the bundle checkpoint.
    cp = db_session.execute(
        select(IngestionCheckpoint).where(
            IngestionCheckpoint.source_system == "synthetic_test",
            IngestionCheckpoint.entity_type == "bundle",
        )
    ).scalar_one_or_none()
    assert cp is None
