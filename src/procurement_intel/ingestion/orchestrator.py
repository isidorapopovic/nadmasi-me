"""Batch orchestrator with locking, watermarks, DQ gate, graceful shutdown, and recovery."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from procurement_intel.db.models.meta import IngestionRun
from procurement_intel.extraction import extract_tender_detail, persist_extracted_tender
from procurement_intel.ingestion.locks import ExecutionLock
from procurement_intel.ingestion.refresh_policy import (
    RefreshPolicy,
    select_tenders_due_for_refresh,
)
from procurement_intel.ingestion.watermarks import WatermarkManager
from procurement_intel.quality import QualityReport, evaluate_batch_quality
from procurement_intel.repositories import IngestionMetaRepository
from procurement_intel.sources.protocol import RawSourceRecord
from procurement_intel.storage import RawArtifactStore


@dataclass
class BatchRunSummary:
    run_id: UUID
    workflow: str
    status: str
    records_fetched: int = 0
    records_inserted: int = 0
    records_updated: int = 0
    records_unchanged: int = 0
    records_failed: int = 0
    checkpoint_advanced: bool = False
    interrupted: bool = False
    quality_report: QualityReport | None = None
    notes: list[str] = field(default_factory=list)


def recover_stale_runs(session: Session, *, max_age_minutes: int = 120) -> int:
    """Mark orphaned RUNNING ingestion runs as FAILED without advancing checkpoints."""
    now = datetime.now(tz=UTC)
    rows = session.execute(
        select(IngestionRun).where(IngestionRun.status == "RUNNING")
    ).scalars().all()
    recovered = 0
    for run in rows:
        started = run.started_at_utc
        if started.tzinfo is None:
            started = started.replace(tzinfo=UTC)
        if (now - started).total_seconds() >= max_age_minutes * 60:
            run.status = "FAILED"
            run.finished_at_utc = now
            run.error_summary = {"reason": "Recovered stale RUNNING batch after interruption"}
            recovered += 1
    session.flush()
    return recovered


class BatchOrchestrator:
    """Coordinates discovery & refresh workflows safely with idempotency guarantees."""

    def __init__(
        self,
        *,
        session: Session,
        raw_store: RawArtifactStore,
        lock_file: Path | str = Path("data/.ingestion.lock"),
        pg_engine: Engine | None = None,
        lookback_hours: int = 48,
        dq_max_failure_rate: float = 0.10,
        dq_max_consecutive_errors: int = 50,
    ) -> None:
        self._session = session
        self._raw_store = raw_store
        self._lock_file = Path(lock_file)
        self._pg_engine = pg_engine
        self._watermarks = WatermarkManager(session, default_lookback_hours=lookback_hours)
        self._meta = IngestionMetaRepository(session)
        self._dq_max_rate = dq_max_failure_rate
        self._dq_max_consec = dq_max_consecutive_errors

    def run_discovery_batch(
        self,
        *,
        source_system: str,
        records: Iterable[RawSourceRecord],
        entity_type: str = "tender",
        stop_event: threading.Event | None = None,
        now_utc: datetime | None = None,
    ) -> BatchRunSummary:
        """Workflow A: Incremental discovery/ingestion with safe checkpoint advancement."""
        with ExecutionLock(lock_file=self._lock_file, pg_engine=self._pg_engine):
            window = self._watermarks.resolve_window(
                source_system=source_system,
                entity_type=entity_type,
                now_utc=now_utc,
            )
            run = self._meta.create_run(
                run_type="daily",
                source_system=source_system,
                entity_type=entity_type,
                window_start_utc=window.start_utc,
                window_end_utc=window.end_utc,
            )
            summary = BatchRunSummary(run_id=run.id, workflow="discovery", status="RUNNING")
            consecutive_errors = 0
            last_nat_id: str | None = None

            for rec in records:
                if stop_event is not None and stop_event.is_set():
                    summary.interrupted = True
                    summary.notes.append("Graceful shutdown signal received")
                    break

                summary.records_fetched += 1
                try:
                    extracted = extract_tender_detail(rec)
                    res = persist_extracted_tender(
                        session=self._session,
                        raw_store=self._raw_store,
                        extracted=extracted,
                        raw_payload=rec.payload,
                        run_type="daily",
                    )
                    if res.failed > 0:
                        summary.records_failed += res.failed
                        consecutive_errors += res.failed
                    else:
                        summary.records_inserted += res.inserted
                        summary.records_updated += res.updated
                        summary.records_unchanged += res.unchanged
                        consecutive_errors = 0
                        last_nat_id = rec.source_natural_id
                except (KeyError, ValueError, ValidationError) as exc:
                    summary.records_failed += 1
                    consecutive_errors += 1
                    self._meta.record_failure(
                        run_id=run.id,
                        source_system=source_system,
                        entity_type=entity_type,
                        source_natural_id=rec.source_natural_id,
                        source_url=rec.source_url,
                        error_class=type(exc).__name__,
                        error_message=str(exc),
                        raw_payload=rec.payload,
                    )

            dq = evaluate_batch_quality(
                records_total=summary.records_fetched,
                records_failed=summary.records_failed,
                max_failure_rate=self._dq_max_rate,
                consecutive_errors=consecutive_errors,
                max_consecutive_errors=self._dq_max_consec,
                session=self._session,
            )
            summary.quality_report = dq

            if summary.interrupted:
                summary.status = "PARTIAL"
            elif not dq.passed:
                summary.status = "FAILED_DQ"
            elif summary.records_failed > 0:
                summary.status = "PARTIAL"
            else:
                summary.status = "SUCCEEDED"

            # Never advance checkpoint on interrupted, failed, or DQ-blocked runs.
            summary.checkpoint_advanced = self._watermarks.advance_if_safe(
                source_system=source_system,
                entity_type=entity_type,
                run_id=run.id,
                window_end_utc=window.end_utc,
                has_unrecovered_failures=(summary.records_failed > 0 or summary.interrupted or not dq.passed),
                last_successful_source_id=last_nat_id,
            )
            self._meta.finish_run(
                run,
                status=summary.status,
                records_fetched=summary.records_fetched,
                records_staged=summary.records_inserted + summary.records_updated + summary.records_unchanged,
                records_inserted=summary.records_inserted,
                records_updated=summary.records_updated,
                records_unchanged=summary.records_unchanged,
                records_failed=summary.records_failed,
                error_summary={
                    "dq_passed": dq.passed,
                    "interrupted": summary.interrupted,
                    "checkpoint_advanced": summary.checkpoint_advanced,
                },
            )
            return summary

    def run_refresh_batch(
        self,
        *,
        fetcher: Callable[[str], RawSourceRecord | None],
        policy: RefreshPolicy | None = None,
        source_system: str | None = None,
        now_utc: datetime | None = None,
        limit: int = 200,
    ) -> BatchRunSummary:
        """Workflow B: Refresh existing tenders due under RefreshPolicy."""
        active_policy = policy or RefreshPolicy()
        with ExecutionLock(lock_file=self._lock_file, pg_engine=self._pg_engine):
            run = self._meta.create_run(
                run_type="daily",
                source_system=source_system or "all_sources",
                entity_type="tender_refresh",
            )
            summary = BatchRunSummary(run_id=run.id, workflow="refresh", status="RUNNING")
            due_tenders = select_tenders_due_for_refresh(
                self._session,
                policy=active_policy,
                source_system=source_system,
                now_utc=now_utc,
                limit=limit,
            )
            for tender in due_tenders:
                summary.records_fetched += 1
                try:
                    rec = fetcher(tender.source_natural_id)
                    if rec is None:
                        continue
                    extracted = extract_tender_detail(rec)
                    res = persist_extracted_tender(
                        session=self._session,
                        raw_store=self._raw_store,
                        extracted=extracted,
                        raw_payload=rec.payload,
                        run_type="daily",
                    )
                    summary.records_inserted += res.inserted
                    summary.records_updated += res.updated
                    summary.records_unchanged += res.unchanged
                    summary.records_failed += res.failed
                except Exception as exc:
                    summary.records_failed += 1
                    self._meta.record_failure(
                        run_id=run.id,
                        source_system=tender.source_system,
                        entity_type="tender_refresh",
                        source_natural_id=tender.source_natural_id,
                        error_class=type(exc).__name__,
                        error_message=str(exc),
                    )

            summary.status = "PARTIAL" if summary.records_failed > 0 else "SUCCEEDED"
            self._meta.finish_run(
                run,
                status=summary.status,
                records_fetched=summary.records_fetched,
                records_inserted=summary.records_inserted,
                records_updated=summary.records_updated,
                records_unchanged=summary.records_unchanged,
                records_failed=summary.records_failed,
            )
            return summary
