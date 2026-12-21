"""Tests for SourceRegistry, Phase 3 backfill, and immutable raw reprocessing."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from procurement_intel.ingestion.reprocess import reprocess_raw_artifacts, run_backfill
from procurement_intel.sources import RawSourceRecord, SourceRegistry
from procurement_intel.storage import LocalRawArtifactStore


@pytest.mark.unit
def test_source_registry_enforces_authorization_policy() -> None:
    reg = SourceRegistry()
    assert reg.get("data_gov_rs_codebooks").classification == "VERIFIED_AUTHORIZED"
    assert reg.get("data_gov_rs_notices").classification == "HISTORICAL_ONLY"
    assert reg.get("jnportal_live").classification == "RESTRICTED"
    with pytest.raises(PermissionError):
        reg.assert_permitted("jnportal_live")
    assert reg.assert_permitted("official_export").automated_ingestion_permitted is True


@pytest.mark.integration
def test_backfill_dry_run_and_idempotent_reprocess(
    db_session: Session, raw_store: LocalRawArtifactStore, tmp_path: Path
) -> None:
    records = [
        RawSourceRecord(
            source_system="official_export",
            entity_type="tender",
            source_natural_id="BF-2026-001",
            payload={
                "source_natural_id": "BF-2026-001",
                "title_raw": "Набавка ИТ опреме",
                "published_date_local": "2026-06-15",
                "status_code": "ACTIVE",
                "estimated_value": "2500000.00",
                "currency": "RSD",
            },
            source_url="file://export.json",
            fetched_at_utc=datetime(2026, 6, 15, 10, 0, tzinfo=UTC),
        ),
        RawSourceRecord(
            source_system="official_export",
            entity_type="tender",
            source_natural_id="BF-2025-999",
            payload={
                "source_natural_id": "BF-2025-999",
                "title_raw": "Stara nabavka",
                "published_date_local": "2025-01-10",
                "status_code": "COMPLETED",
                "estimated_value": "500000.00",
                "currency": "RSD",
            },
            source_url="file://export.json",
            fetched_at_utc=datetime(2025, 1, 10, 10, 0, tzinfo=UTC),
        ),
    ]

    dry = run_backfill(
        session=db_session,
        raw_store=raw_store,
        source_system="official_export",
        records=records,
        from_date=date(2026, 1, 1),
        to_date=date(2026, 12, 31),
        dry_run=True,
    )
    assert dry.dry_run is True
    assert dry.matched_records == 1
    assert dry.processed_records == 0

    first = run_backfill(
        session=db_session,
        raw_store=raw_store,
        source_system="official_export",
        records=records,
        from_date=date(2026, 1, 1),
        to_date=date(2026, 12, 31),
        dry_run=False,
    )
    assert first.matched_records == 1
    assert first.failed == 0

    reproc_dry = reprocess_raw_artifacts(
        session=db_session,
        raw_store=raw_store,
        source_system="official_export",
        dry_run=True,
    )
    assert reproc_dry.dry_run is True
    assert reproc_dry.artifacts_found >= 1

    # Confirm raw files on disk are never deleted by reprocessing
    raw_root = tmp_path / "raw"
    raw_files_before = list(raw_root.rglob("*.*"))
    reproc = reprocess_raw_artifacts(
        session=db_session,
        raw_store=raw_store,
        source_system="official_export",
        dry_run=False,
    )
    raw_files_after = list(raw_root.rglob("*.*"))
    assert reproc.reprocessed_ok >= 1
    assert len(raw_files_after) >= len(raw_files_before)
