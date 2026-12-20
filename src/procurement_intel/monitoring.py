"""Lightweight ingestion health, freshness monitoring, and alert payload builder."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models import FailedIngestionRecord, IngestionRun


@dataclass(frozen=True)
class FreshnessReport:
    healthy: bool
    last_successful_run_utc: datetime | None
    hours_since_last_success: float | None
    open_failed_records: int
    latest_run_status: str | None
    alerts: list[str] = field(default_factory=list)

    def to_alert_payload(self) -> dict[str, Any]:
        return {
            "severity": "OK" if self.healthy else "WARNING",
            "healthy": self.healthy,
            "last_successful_run_utc": self.last_successful_run_utc.isoformat()
            if self.last_successful_run_utc
            else None,
            "hours_since_last_success": round(self.hours_since_last_success, 2)
            if self.hours_since_last_success is not None
            else None,
            "open_failed_records": self.open_failed_records,
            "latest_run_status": self.latest_run_status,
            "alerts": self.alerts,
        }


def check_freshness(
    session: Session,
    *,
    max_stale_hours: int = 36,
    now_utc: datetime | None = None,
) -> FreshnessReport:
    """Inspect DB runs and flag stale data, failed runs, or open failure backlogs."""
    now = (now_utc or datetime.now(tz=UTC)).astimezone(UTC)
    alerts: list[str] = []

    last_ok = session.execute(
        select(func.max(IngestionRun.finished_at_utc)).where(IngestionRun.status == "SUCCEEDED")
    ).scalar_one_or_none()
    if last_ok is not None and last_ok.tzinfo is None:
        last_ok = last_ok.replace(tzinfo=UTC)

    latest_run = session.execute(
        select(IngestionRun).order_by(desc(IngestionRun.started_at_utc)).limit(1)
    ).scalar_one_or_none()
    latest_status = latest_run.status if latest_run else None

    open_failures = int(
        session.execute(
            select(func.count(FailedIngestionRecord.id)).where(
                FailedIngestionRecord.status == "OPEN"
            )
        ).scalar_one()
    )

    hours_since: float | None = None
    if last_ok is None:
        alerts.append("No SUCCEEDED ingestion run recorded yet.")
    else:
        hours_since = (now - last_ok.astimezone(UTC)).total_seconds() / 3600.0
        if hours_since > max_stale_hours:
            alerts.append(
                f"Data is stale: {hours_since:.1f}h since last success (max {max_stale_hours}h)."
            )

    if latest_status in {"FAILED", "FAILED_DQ"}:
        alerts.append(f"Latest ingestion run ended with status {latest_status}.")
    if open_failures > 0:
        alerts.append(f"{open_failures} open failed ingestion records require review/replay.")

    return FreshnessReport(
        healthy=len(alerts) == 0,
        last_successful_run_utc=last_ok,
        hours_since_last_success=hours_since,
        open_failed_records=open_failures,
        latest_run_status=latest_status,
        alerts=alerts,
    )
