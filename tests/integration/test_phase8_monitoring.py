"""Integration tests for Phase 8 freshness monitoring & alert payloads."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from procurement_intel.monitoring import check_freshness
from procurement_intel.repositories import IngestionMetaRepository


@pytest.mark.integration
def test_freshness_monitor_detects_healthy_stale_and_failures(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    now = datetime(2026, 12, 21, 8, 0, tzinfo=UTC)

    # Empty DB -> unhealthy alert
    rep_empty = check_freshness(db_session, max_stale_hours=36, now_utc=now)
    assert rep_empty.healthy is False
    assert rep_empty.to_alert_payload()["severity"] == "WARNING"

    # Recent SUCCEEDED run -> healthy
    run_ok = meta.create_run(run_type="daily", source_system="syn_mon", entity_type="tender")
    meta.finish_run(run_ok, status="SUCCEEDED", records_inserted=1)
    run_ok.finished_at_utc = now - timedelta(hours=2)
    run_ok.started_at_utc = now - timedelta(hours=2, minutes=5)
    db_session.flush()

    rep_ok = check_freshness(db_session, max_stale_hours=36, now_utc=now)
    assert rep_ok.healthy is True
    assert rep_ok.alerts == []

    # Stale timestamp (> 36h) -> alert
    run_ok.finished_at_utc = now - timedelta(hours=40)
    db_session.flush()
    rep_stale = check_freshness(db_session, max_stale_hours=36, now_utc=now)
    assert rep_stale.healthy is False
    assert any("stale" in a.lower() for a in rep_stale.alerts)

    # Open failed record -> alert
    meta.record_failure(
        run_id=run_ok.id,
        source_system="syn_mon",
        entity_type="tender",
        error_class="ValidationError",
        error_message="bad money",
    )
    rep_fail = check_freshness(db_session, max_stale_hours=36, now_utc=now)
    assert rep_fail.open_failed_records == 1
    assert any("open failed" in a.lower() for a in rep_fail.alerts)
