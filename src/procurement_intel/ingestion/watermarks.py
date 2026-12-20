"""Watermark / checkpoint manager with overlapping lookback windows."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from procurement_intel.repositories import IngestionMetaRepository


@dataclass(frozen=True)
class IngestionWindow:
    """Resolved UTC time window for an incremental batch run."""

    start_utc: datetime
    end_utc: datetime
    lookback_applied: bool
    previous_cursor: str | None


class WatermarkManager:
    """Manages incremental ingestion checkpoints safely inside transactions."""

    def __init__(
        self,
        session: Session,
        *,
        default_lookback_hours: int = 48,
        initial_lookback_days: int = 7,
    ) -> None:
        self._meta = IngestionMetaRepository(session)
        self._lookback = timedelta(hours=max(0, default_lookback_hours))
        self._initial_lookback = timedelta(days=max(1, initial_lookback_days))

    def resolve_window(
        self,
        *,
        source_system: str,
        entity_type: str,
        now_utc: datetime | None = None,
        lookback_hours: int | None = None,
    ) -> IngestionWindow:
        """Compute overlapping incremental window recovering any missed scheduled runs."""
        end = (now_utc or datetime.now(tz=UTC)).astimezone(UTC)
        checkpoint = self._meta.get_checkpoint(source_system, entity_type)
        lookback = (
            timedelta(hours=max(0, lookback_hours))
            if lookback_hours is not None
            else self._lookback
        )

        if checkpoint is None or checkpoint.last_successful_published_at_utc is None:
            return IngestionWindow(
                start_utc=end - self._initial_lookback,
                end_utc=end,
                lookback_applied=False,
                previous_cursor=checkpoint.last_successful_cursor if checkpoint else None,
            )

        last_ts = checkpoint.last_successful_published_at_utc
        if last_ts.tzinfo is None:
            last_ts = last_ts.replace(tzinfo=UTC)
        else:
            last_ts = last_ts.astimezone(UTC)

        start = min(last_ts - lookback, end)
        return IngestionWindow(
            start_utc=start,
            end_utc=end,
            lookback_applied=True,
            previous_cursor=checkpoint.last_successful_cursor,
        )

    def advance_if_safe(
        self,
        *,
        source_system: str,
        entity_type: str,
        run_id: UUID,
        window_end_utc: datetime,
        has_unrecovered_failures: bool,
        last_successful_source_id: str | None = None,
        cursor: str | None = None,
    ) -> bool:
        """Advance checkpoint ONLY when no unrecovered failures risk losing records."""
        if has_unrecovered_failures:
            return False
        self._meta.upsert_checkpoint(
            source_system=source_system,
            entity_type=entity_type,
            last_run_id=run_id,
            last_successful_cursor=cursor,
            last_successful_source_id=last_successful_source_id,
            last_successful_published_at_utc=window_end_utc.astimezone(UTC),
        )
        return True
