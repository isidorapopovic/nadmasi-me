"""Phase 11 (`P11-T06`) — Automated Data Quality Framework with persistent reporting."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Company, Contract, Tender, TenderAward
from procurement_intel.db.models.lifecycle import DataQualityReport, ProcurementLifecycleEvent
from procurement_intel.db.models.meta import FailedIngestionRecord, IngestionRun


def run_data_quality_audit(
    session: Session,
    *,
    source_system: str = "all",
    run_id: UUID | None = None,
    freshness_max_hours: int = 72,
    persist: bool = True,
) -> dict[str, Any]:
    """Execute automated DQ checks across completeness, uniqueness, validity, consistency & freshness."""
    t_stmt = select(Tender)
    if source_system != "all":
        t_stmt = t_stmt.where(Tender.source_system == source_system)
    tenders = list(session.scalars(t_stmt))
    total = len(tenders)

    missing_title = sum(1 for t in tenders if not t.title_raw or not t.title_raw.strip())
    missing_cpv = sum(1 for t in tenders if not t.primary_cpv_code)
    missing_value = sum(1 for t in tenders if t.estimated_value is None)
    missing_pub_date = sum(1 for t in tenders if t.published_date_local is None)
    invalid_date_order = sum(
        1
        for t in tenders
        if t.published_date_local
        and t.submission_deadline_local_date
        and t.submission_deadline_local_date < t.published_date_local
    )
    negative_values = sum(1 for t in tenders if t.estimated_value is not None and t.estimated_value < 0)

    # Duplicate natural ID check (should be 0 due to UNIQUE constraint)
    nat_keys = [(t.source_system, t.source_natural_id) for t in tenders]
    duplicate_count = len(nat_keys) - len(set(nat_keys))

    # Impossible lifecycle transitions (e.g. both COMPLETED and CANCELLED on same tender)
    events = list(session.scalars(select(ProcurementLifecycleEvent)))
    stages_by_tender: dict[UUID, set[str]] = {}
    for ev in events:
        stages_by_tender.setdefault(ev.tender_id, set()).add(ev.stage)
    impossible_transitions = sum(
        1 for st in stages_by_tender.values() if "COMPLETED" in st and "CANCELLED" in st
    )

    # Quarantine & failed runs
    open_quarantine = int(
        session.scalar(
            select(func.count()).select_from(FailedIngestionRecord).where(FailedIngestionRecord.status == "OPEN")
        )
        or 0
    )
    last_ok_run = session.scalar(
        select(func.max(IngestionRun.finished_at_utc)).where(IngestionRun.status == "SUCCEEDED")
    )
    now_utc = datetime.now(tz=UTC)
    is_fresh = bool(
        last_ok_run
        and (
            (last_ok_run if last_ok_run.tzinfo else last_ok_run.replace(tzinfo=UTC))
            >= now_utc - timedelta(hours=freshness_max_hours)
        )
    )

    checks = {
        "no_missing_titles": missing_title == 0,
        "no_negative_values": negative_values == 0,
        "no_invalid_date_orders": invalid_date_order == 0,
        "zero_duplicate_natural_ids": duplicate_count == 0,
        "no_impossible_lifecycle_transitions": impossible_transitions == 0,
        "data_fresh_within_window": is_fresh if total > 0 else True,
    }
    passed_checks = sum(1 for v in checks.values() if v)
    failed_checks = sum(1 for v in checks.values() if not v)

    metrics: dict[str, Any] = {
        "source_system": source_system,
        "total_tenders": total,
        "total_companies": int(session.scalar(select(func.count()).select_from(Company)) or 0),
        "total_awards": int(session.scalar(select(func.count()).select_from(TenderAward)) or 0),
        "total_contracts": int(session.scalar(select(func.count()).select_from(Contract)) or 0),
        "completeness": {
            "missing_title": missing_title,
            "missing_cpv": missing_cpv,
            "missing_estimated_value": missing_value,
            "missing_published_date": missing_pub_date,
        },
        "validity": {
            "invalid_date_order": invalid_date_order,
            "negative_values": negative_values,
        },
        "uniqueness": {"duplicate_natural_ids": duplicate_count},
        "lifecycle": {"impossible_transitions": impossible_transitions},
        "operations": {
            "open_quarantine_records": open_quarantine,
            "last_successful_run_utc": last_ok_run.isoformat() if last_ok_run else None,
            "is_fresh": is_fresh,
        },
        "checks": checks,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
    }

    if persist:
        session.add(
            DataQualityReport(
                run_id=run_id,
                source_system=source_system,
                total_records_checked=total,
                passed_checks=passed_checks,
                failed_checks=failed_checks,
                metrics_json=metrics,
            )
        )
        session.flush()
    return metrics
