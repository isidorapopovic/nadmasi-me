"""Bounded retry and dead-letter replay for meta.failed_ingestion_records."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.meta import FailedIngestionRecord


@dataclass
class RetrySummary:
    attempted: int = 0
    resolved: int = 0
    still_open: int = 0
    exhausted: int = 0


class RetryManager:
    """Replays OPEN failed ingestion records with bounded retry limits."""

    def __init__(self, session: Session, *, max_retries: int = 3) -> None:
        self._session = session
        self._max_retries = max(1, max_retries)

    def get_open_failures(
        self,
        *,
        source_system: str | None = None,
        limit: int = 100,
    ) -> list[FailedIngestionRecord]:
        stmt = select(FailedIngestionRecord).where(
            FailedIngestionRecord.status == "OPEN",
            FailedIngestionRecord.retry_count < self._max_retries,
        )
        if source_system:
            stmt = stmt.where(FailedIngestionRecord.source_system == source_system)
        stmt = stmt.order_by(FailedIngestionRecord.id.asc()).limit(limit)
        return list(self._session.execute(stmt).scalars().all())

    def replay_open(
        self,
        handler: Callable[[FailedIngestionRecord], None],
        *,
        source_system: str | None = None,
        limit: int = 100,
    ) -> RetrySummary:
        summary = RetrySummary()
        entries = self.get_open_failures(source_system=source_system, limit=limit)
        for entry in entries:
            summary.attempted += 1
            entry.retry_count += 1
            try:
                handler(entry)
                entry.status = "RESOLVED"
                entry.resolved_at_utc = datetime.now(tz=UTC)
                summary.resolved += 1
            except Exception as exc:
                entry.error_class = type(exc).__name__
                entry.error_message = str(exc)
                if entry.retry_count >= self._max_retries:
                    entry.status = "IGNORED"
                    summary.exhausted += 1
                else:
                    entry.status = "OPEN"
                    summary.still_open += 1
        self._session.flush()
        return summary
