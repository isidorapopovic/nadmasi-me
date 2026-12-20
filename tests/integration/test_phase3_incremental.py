"""Comprehensive Phase 3 integration tests for incremental ingestion & lifecycle."""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models import (
    FailedIngestionRecord,
    IngestionCheckpoint,
    IngestionRun,
    Tender,
    TenderVersion,
)
from procurement_intel.ingestion import (
    BatchOrchestrator,
    ConcurrentExecutionError,
    ExecutionLock,
    RefreshPolicy,
    RetryManager,
    WatermarkManager,
    recover_stale_runs,
    select_tenders_due_for_refresh,
)
from procurement_intel.repositories import IngestionMetaRepository
from procurement_intel.sources import RawSourceRecord
from procurement_intel.storage import LocalRawArtifactStore


def _rec(
    nat_id: str,
    title: str,
    est: str = "1000.00",
    status: str = "OPEN",
    source_system: str = "syn_p3",
) -> RawSourceRecord:
    return RawSourceRecord(
        source_system=source_system,
        entity_type="tender",
        source_natural_id=nat_id,
        source_url=None,
        payload={
            "source_natural_id": nat_id,
            "title_raw": title,
            "estimated_value": est,
            "currency": "RSD",
            "status_code": status,
        },
        fetched_at_utc=datetime.now(tz=UTC),
    )


@pytest.mark.integration
def test_double_run_idempotency_and_change_versioning(
    db_session: Session, raw_store: LocalRawArtifactStore, tmp_path: Path
) -> None:
    orch = BatchOrchestrator(
        session=db_session,
        raw_store=raw_store,
        lock_file=tmp_path / "run.lock",
    )
    batch_v1 = [_rec("P3-1", "Nabavka A", "1000.00", "OPEN")]

    s1 = orch.run_discovery_batch(source_system="syn_p3", records=batch_v1)
    assert s1.status == "SUCCEEDED"
    assert s1.records_inserted == 1
    assert s1.checkpoint_advanced is True

    # Re-run identical batch -> unchanged, no extra version
    s2 = orch.run_discovery_batch(source_system="syn_p3", records=batch_v1)
    assert s2.records_inserted == 0
    assert s2.records_updated == 0
    assert s2.records_unchanged == 1

    # Update tender -> updated + version 2
    batch_v2 = [_rec("P3-1", "Nabavka A (izmena)", "1500.00", "AWARDED")]
    s3 = orch.run_discovery_batch(source_system="syn_p3", records=batch_v2)
    assert s3.records_updated == 1

    versions = db_session.execute(select(func.count(TenderVersion.id))).scalar_one()
    assert versions == 2


@pytest.mark.integration
def test_missed_run_recovery_and_lookback_window(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    wm = WatermarkManager(db_session, default_lookback_hours=48)
    run = meta.create_run(run_type="daily", source_system="syn_wm", entity_type="tender")

    last_ok = datetime(2026, 12, 15, 7, 0, tzinfo=UTC)
    wm.advance_if_safe(
        source_system="syn_wm",
        entity_type="tender",
        run_id=run.id,
        window_end_utc=last_ok,
        has_unrecovered_failures=False,
    )

    now = datetime(2026, 12, 20, 7, 0, tzinfo=UTC)  # 5 days later (missed runs)
    win = wm.resolve_window(source_system="syn_wm", entity_type="tender", now_utc=now)
    assert win.lookback_applied is True
    assert win.start_utc == last_ok - timedelta(hours=48)
    assert win.end_utc == now


@pytest.mark.integration
def test_partial_failure_isolates_bad_record_and_blocks_checkpoint(
    db_session: Session, raw_store: LocalRawArtifactStore, tmp_path: Path
) -> None:
    orch = BatchOrchestrator(
        session=db_session,
        raw_store=raw_store,
        lock_file=tmp_path / "pf.lock",
        dq_max_failure_rate=0.50,
    )
    bad = RawSourceRecord(
        source_system="syn_pf",
        entity_type="tender",
        source_natural_id="BAD-1",
        source_url=None,
        payload={"source_natural_id": "BAD-1"},  # missing title_raw -> KeyError
        fetched_at_utc=datetime.now(tz=UTC),
    )
    good = _rec("GOOD-1", "Validan tender")
    summary = orch.run_discovery_batch(source_system="syn_pf", records=[good, bad])

    assert summary.status == "PARTIAL"
    assert summary.records_inserted == 1
    assert summary.records_failed == 1
    assert summary.checkpoint_advanced is False

    cp = db_session.execute(
        select(IngestionCheckpoint).where(
            IngestionCheckpoint.source_system == "syn_pf",
            IngestionCheckpoint.entity_type == "tender",
        )
    ).scalar_one_or_none()
    assert cp is None

    # Replay failed record -> bounded retry resolves or exhausts
    retry_mgr = RetryManager(db_session, max_retries=2)
    res1 = retry_mgr.replay_open(lambda _e: (_ for _ in ()).throw(RuntimeError("still broken")), source_system="syn_pf")
    assert res1.still_open == 1
    res2 = retry_mgr.replay_open(lambda _e: (_ for _ in ()).throw(RuntimeError("still broken")), source_system="syn_pf")
    assert res2.exhausted == 1

    f_row = db_session.execute(
        select(FailedIngestionRecord).where(FailedIngestionRecord.source_natural_id == "BAD-1")
    ).scalar_one()
    assert f_row.status == "IGNORED"


@pytest.mark.integration
def test_concurrent_execution_is_prevented(tmp_path: Path) -> None:
    lock_file = tmp_path / "shared.lock"
    with ExecutionLock(lock_file=lock_file):
        with pytest.raises(ConcurrentExecutionError):
            with ExecutionLock(lock_file=lock_file):
                pass
    assert not lock_file.exists()


@pytest.mark.integration
def test_graceful_shutdown_stops_batch_without_advancing_checkpoint(
    db_session: Session, raw_store: LocalRawArtifactStore, tmp_path: Path
) -> None:
    stop = threading.Event()
    stop.set()  # signal already requested before processing
    orch = BatchOrchestrator(
        session=db_session,
        raw_store=raw_store,
        lock_file=tmp_path / "stop.lock",
    )
    summary = orch.run_discovery_batch(
        source_system="syn_stop",
        records=[_rec("S-1", "Should not run")],
        stop_event=stop,
    )
    assert summary.interrupted is True
    assert summary.records_fetched == 0
    assert summary.checkpoint_advanced is False


@pytest.mark.integration
def test_refresh_policy_and_separate_refresh_workflow(
    db_session: Session, raw_store: LocalRawArtifactStore, tmp_path: Path
) -> None:
    orch = BatchOrchestrator(
        session=db_session,
        raw_store=raw_store,
        lock_file=tmp_path / "ref.lock",
    )
    orch.run_discovery_batch(
        source_system="syn_ref",
        records=[
            _rec("R-ACT", "Aktivni tender", status="ACTIVE", source_system="syn_ref"),
            _rec("R-CMP", "Zavrseni tender", status="COMPLETED", source_system="syn_ref"),
        ],
    )
    # Age both tenders by 2 days
    tenders = db_session.execute(select(Tender).where(Tender.source_system == "syn_ref")).scalars().all()
    for t in tenders:
        t.last_seen_at_utc = datetime.now(tz=UTC) - timedelta(hours=30)
    db_session.flush()

    due = select_tenders_due_for_refresh(
        db_session, policy=RefreshPolicy(), source_system="syn_ref"
    )
    assert [t.source_natural_id for t in due] == ["R-ACT"]  # COMPLETED skipped!

    # Execute separate refresh workflow updating R-ACT
    ref_summary = orch.run_refresh_batch(
        source_system="syn_ref",
        fetcher=lambda tid: _rec(
            tid, "Aktivni tender (osvezen)", est="2000.00", status="AWARDED", source_system="syn_ref"
        ),
    )
    assert ref_summary.records_fetched == 1
    assert ref_summary.records_updated == 1


@pytest.mark.integration
def test_recover_stale_running_runs(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="daily", source_system="syn_stale", entity_type="tender")
    run.started_at_utc = datetime.now(tz=UTC) - timedelta(hours=5)
    db_session.flush()

    recovered = recover_stale_runs(db_session, max_age_minutes=120)
    assert recovered >= 1
    db_session.refresh(run)
    assert run.status == "FAILED"
