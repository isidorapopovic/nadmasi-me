"""Integration tests for idempotent insert/update and tender version history."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models import TenderVersion
from procurement_intel.hashing import sha256_payload
from procurement_intel.repositories import IngestionMetaRepository, ProcurementRepository


@pytest.mark.integration
def test_tender_upsert_idempotency_and_versioning(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    repo = ProcurementRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="tender")

    payload_v1 = {
        "source_system": "syn",
        "source_natural_id": "T-IDEMP-1",
        "title_raw": "Првобитни назив",
        "status_code": "OPEN",
        "estimated_value": Decimal("1000000.00"),
        "currency": "RSD",
        "vat_basis": "VAT_EXCLUDED",
    }
    res1 = repo.upsert_tender(payload_v1 | {"payload_sha256": sha256_payload(payload_v1), "last_run_id": run.id})
    assert res1.action == "inserted"
    assert res1.version_number == 1

    # Re-insert identical payload -> unchanged, NO new version
    res2 = repo.upsert_tender(payload_v1 | {"payload_sha256": sha256_payload(payload_v1), "last_run_id": run.id})
    assert res2.action == "unchanged"
    assert res2.entity_id == res1.entity_id

    # Update estimated_value & status -> updated, version 2 appended
    payload_v2 = payload_v1 | {"status_code": "AWARDED", "estimated_value": Decimal("1200000.00")}
    res3 = repo.upsert_tender(payload_v2 | {"payload_sha256": sha256_payload(payload_v2), "last_run_id": run.id})
    assert res3.action == "updated"
    assert res3.version_number == 2

    ver_count = db_session.execute(
        select(func.count(TenderVersion.id)).where(TenderVersion.tender_id == res1.entity_id)
    ).scalar_one()
    assert ver_count == 2
