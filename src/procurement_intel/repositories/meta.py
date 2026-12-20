"""Operational metadata repository (`meta` schema)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.meta import (
    FailedIngestionRecord,
    IngestionCheckpoint,
    IngestionRun,
)


class IngestionMetaRepository:
    """Manages ingestion runs, checkpoints, and failed-record quarantine entries."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create_run(
        self,
        *,
        run_type: str,
        source_system: str,
        entity_type: str,
        parser_version: str = "0.1.0",
        window_start_utc: datetime | None = None,
        window_end_utc: datetime | None = None,
    ) -> IngestionRun:
        run = IngestionRun(
            id=uuid4(),
            run_type=run_type,
            source_system=source_system,
            entity_type=entity_type,
            status="RUNNING",
            parser_version=parser_version,
            window_start_utc=window_start_utc,
            window_end_utc=window_end_utc,
            started_at_utc=datetime.now(tz=UTC),
        )
        self._session.add(run)
        self._session.flush()
        return run

    def finish_run(
        self,
        run: IngestionRun,
        *,
        status: str,
        records_fetched: int = 0,
        records_staged: int = 0,
        records_inserted: int = 0,
        records_updated: int = 0,
        records_unchanged: int = 0,
        records_failed: int = 0,
        error_summary: dict[str, Any] | None = None,
    ) -> IngestionRun:
        run.status = status
        run.finished_at_utc = datetime.now(tz=UTC)
        run.records_fetched = records_fetched
        run.records_staged = records_staged
        run.records_inserted = records_inserted
        run.records_updated = records_updated
        run.records_unchanged = records_unchanged
        run.records_failed = records_failed
        run.error_summary = error_summary
        self._session.flush()
        return run

    def get_checkpoint(self, source_system: str, entity_type: str) -> IngestionCheckpoint | None:
        return self._session.execute(
            select(IngestionCheckpoint).where(
                IngestionCheckpoint.source_system == source_system,
                IngestionCheckpoint.entity_type == entity_type,
            )
        ).scalar_one_or_none()

    def upsert_checkpoint(
        self,
        *,
        source_system: str,
        entity_type: str,
        last_run_id: UUID,
        last_successful_cursor: str | None = None,
        last_successful_source_id: str | None = None,
        last_successful_published_at_utc: datetime | None = None,
    ) -> IngestionCheckpoint:
        existing = self.get_checkpoint(source_system, entity_type)
        now = datetime.now(tz=UTC)
        if existing is None:
            existing = IngestionCheckpoint(
                source_system=source_system,
                entity_type=entity_type,
                last_successful_cursor=last_successful_cursor,
                last_successful_source_id=last_successful_source_id,
                last_successful_published_at_utc=last_successful_published_at_utc,
                last_run_id=last_run_id,
                updated_at_utc=now,
            )
            self._session.add(existing)
        else:
            existing.last_successful_cursor = last_successful_cursor
            existing.last_successful_source_id = last_successful_source_id
            existing.last_successful_published_at_utc = last_successful_published_at_utc
            existing.last_run_id = last_run_id
            existing.updated_at_utc = now
        self._session.flush()
        return existing

    def record_failure(
        self,
        *,
        run_id: UUID,
        source_system: str,
        entity_type: str,
        error_class: str,
        error_message: str,
        source_natural_id: str | None = None,
        source_url: str | None = None,
        raw_payload: dict[str, Any] | None = None,
        raw_artifact_id: UUID | None = None,
    ) -> FailedIngestionRecord:
        entry = FailedIngestionRecord(
            run_id=run_id,
            raw_artifact_id=raw_artifact_id,
            source_system=source_system,
            entity_type=entity_type,
            source_natural_id=source_natural_id,
            source_url=source_url,
            error_class=error_class,
            error_message=error_message,
            raw_payload=raw_payload,
            status="OPEN",
            retry_count=0,
            created_at_utc=datetime.now(tz=UTC),
        )
        self._session.add(entry)
        self._session.flush()
        return entry
