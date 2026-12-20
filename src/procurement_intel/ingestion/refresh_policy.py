"""Configurable lifecycle refresh policy (separate from new-notice discovery)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Tender


@dataclass(frozen=True)
class RefreshPolicy:
    """Refresh intervals in hours per tender status code.

    `None` means terminal state — do NOT automatically re-fetch to avoid
    unnecessary repeated source requests.
    """

    status_intervals_hours: dict[str, int | None] = field(
        default_factory=lambda: {
            "ACTIVE": 24,
            "OPEN": 24,
            "PUBLISHED": 24,
            "PENDING": 48,
            "EVALUATION": 48,
            "SUSPENDED": 48,
            "AWARDED": 168,  # weekly check for late contract/amendment updates
            "COMPLETED": None,
            "CANCELLED": None,
            "CLOSED": None,
        }
    )
    default_interval_hours: int | None = 72

    def interval_for(self, status_code: str | None) -> timedelta | None:
        if not status_code:
            return (
                timedelta(hours=self.default_interval_hours)
                if self.default_interval_hours is not None
                else None
            )
        key = status_code.strip().upper()
        if key in self.status_intervals_hours:
            hours = self.status_intervals_hours[key]
            return timedelta(hours=hours) if hours is not None else None
        return (
            timedelta(hours=self.default_interval_hours)
            if self.default_interval_hours is not None
            else None
        )

    def is_due(self, tender: Tender, *, now_utc: datetime | None = None) -> bool:
        interval = self.interval_for(tender.status_code)
        if interval is None:
            return False
        now = (now_utc or datetime.now(tz=UTC)).astimezone(UTC)
        last_seen = tender.last_seen_at_utc
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=UTC)
        else:
            last_seen = last_seen.astimezone(UTC)
        return (now - last_seen) >= interval


def select_tenders_due_for_refresh(
    session: Session,
    *,
    policy: RefreshPolicy,
    source_system: str | None = None,
    now_utc: datetime | None = None,
    limit: int = 200,
) -> list[Tender]:
    """Return existing tenders eligible for refresh under the configured policy."""
    stmt = select(Tender).order_by(Tender.last_seen_at_utc.asc()).limit(limit * 4)
    if source_system:
        stmt = stmt.where(Tender.source_system == source_system)
    candidates = list(session.execute(stmt).scalars().all())
    due = [t for t in candidates if policy.is_due(t, now_utc=now_utc)]
    return due[:limit]
