"""Integration tests for transaction rollback and explicit NULL handling."""

from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db import DatabaseSessionManager
from procurement_intel.db.models import Tender
from procurement_intel.hashing import sha256_bytes
from procurement_intel.repositories import IngestionMetaRepository


@pytest.mark.integration
def test_transaction_rollback_discards_uncommitted_writes(
    db_manager: DatabaseSessionManager,
) -> None:
    nat_id = "T-ROLLBACK-CHECK"
    with pytest.raises(RuntimeError, match="boom"):
        with db_manager.session() as s:
            meta = IngestionMetaRepository(s)
            run = meta.create_run(
                run_type="synthetic_test", source_system="syn", entity_type="tender"
            )
            s.add(
                Tender(
                    source_system="syn",
                    source_natural_id=nat_id,
                    title_raw="Must roll back",
                    payload_sha256=sha256_bytes(b"rb"),
                    last_run_id=run.id,
                )
            )
            s.flush()
            raise RuntimeError("boom")

    with db_manager.session() as s:
        found = s.execute(
            select(Tender).where(Tender.source_natural_id == nat_id)
        ).scalar_one_or_none()
        assert found is None


@pytest.mark.integration
def test_null_fields_remain_null_not_zero_or_empty(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="tender")
    tender = Tender(
        source_system="syn",
        source_natural_id="T-NULLS-1",
        title_raw="Minimal tender",
        estimated_value=None,
        description_raw=None,
        primary_cpv_code=None,
        published_date_local=None,
        payload_sha256=sha256_bytes(b"nulls"),
        last_run_id=run.id,
    )
    db_session.add(tender)
    db_session.flush()
    db_session.refresh(tender)

    assert tender.estimated_value is None
    assert tender.description_raw is None
    assert tender.primary_cpv_code is None
    assert tender.published_date_local is None
