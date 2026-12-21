"""Phase 11 (`P11-T05`) — Canonical 9-stage procurement lifecycle reconstruction.

Stages:
  PLANNING → PUBLISHED → AMENDED → SUBMISSION_CLOSED → EVALUATION →
  AWARDED → CONTRACT_SIGNED → CONTRACT_AMENDED → COMPLETED | CANCELLED

Hard rule: NEVER infer missing lifecycle events as established facts. Only emit events
backed by observed database records, dates, or status snapshots.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import (
    Contract,
    Tender,
    TenderAward,
    TenderNotice,
    TenderVersion,
)
from procurement_intel.db.models.enrichment import ContractAmendment
from procurement_intel.db.models.lifecycle import ProcurementLifecycleEvent

STAGE_ORDER: dict[str, int] = {
    "PLANNING": 1,
    "PUBLISHED": 2,
    "AMENDED": 3,
    "SUBMISSION_CLOSED": 4,
    "EVALUATION": 5,
    "AWARDED": 6,
    "CONTRACT_SIGNED": 7,
    "CONTRACT_AMENDED": 8,
    "COMPLETED": 9,
    "CANCELLED": 9,
}


def _to_utc(d: object) -> datetime | None:
    if d is None:
        return None
    if isinstance(d, datetime):
        return d if d.tzinfo else d.replace(tzinfo=UTC)
    return datetime(d.year, d.month, d.day, tzinfo=UTC)  # type: ignore[attr-defined]


def _upsert_event(
    session: Session,
    *,
    tender_id: UUID,
    stage: str,
    event_date_utc: datetime | None,
    source_system: str,
    evidence: dict[str, object],
    confidence: float = 1.0,
) -> bool:
    canonical = json.dumps(
        {
            "tender_id": str(tender_id),
            "stage": stage,
            "date": event_date_utc.isoformat() if event_date_utc else None,
            "evidence": evidence,
        },
        sort_keys=True,
    )
    sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    existing = session.scalar(
        select(ProcurementLifecycleEvent).where(ProcurementLifecycleEvent.event_sha256 == sha)
    )
    if existing is not None:
        return False
    session.add(
        ProcurementLifecycleEvent(
            tender_id=tender_id,
            stage=stage,
            event_date_utc=event_date_utc,
            source_system=source_system,
            source_evidence_json=evidence,
            confidence=confidence,
            event_sha256=sha,
        )
    )
    return True


def reconstruct_tender_lifecycle(session: Session, tender_id: UUID) -> int:
    """Reconstruct strictly observed lifecycle events for a tender; returns newly recorded count."""
    tender = session.get(Tender, tender_id)
    if tender is None:
        return 0
    created = 0

    # PUBLISHED (from observed published_date_local or CALL_FOR_TENDERS notice)
    if tender.published_date_local is not None:
        if _upsert_event(
            session,
            tender_id=tender.id,
            stage="PUBLISHED",
            event_date_utc=_to_utc(tender.published_date_local),
            source_system=tender.source_system,
            evidence={"source": "tender.published_date_local", "natural_id": tender.source_natural_id},
        ):
            created += 1

    # AMENDED (from observed corrigenda notices or >1 tender versions)
    notices = list(session.scalars(select(TenderNotice).where(TenderNotice.tender_id == tender.id)))
    for n in notices:
        if (n.notice_type_code or "").upper() in {"CORRIGENDUM", "AMENDMENT"}:
            if _upsert_event(
                session,
                tender_id=tender.id,
                stage="AMENDED",
                event_date_utc=n.published_at_utc or _to_utc(n.published_date_local),
                source_system=n.source_system,
                evidence={"notice_id": str(n.id), "notice_type": n.notice_type_code},
            ):
                created += 1

    versions = list(session.scalars(select(TenderVersion).where(TenderVersion.tender_id == tender.id)))
    for v in versions:
        if v.version_number > 1:
            if _upsert_event(
                session,
                tender_id=tender.id,
                stage="AMENDED",
                event_date_utc=v.observed_at_utc,
                source_system=tender.source_system,
                evidence={"tender_version": v.version_number},
                confidence=0.95,
            ):
                created += 1

    # SUBMISSION_CLOSED (only if observed deadline has already passed)
    now_utc = datetime.now(tz=UTC)
    deadline_utc = tender.submission_deadline_at_utc or _to_utc(tender.submission_deadline_local_date)
    if deadline_utc is not None and deadline_utc < now_utc:
        if _upsert_event(
            session,
            tender_id=tender.id,
            stage="SUBMISSION_CLOSED",
            event_date_utc=deadline_utc,
            source_system=tender.source_system,
            evidence={"source": "observed_submission_deadline_passed"},
            confidence=0.9,
        ):
            created += 1

    # EVALUATION (only when explicitly observed in status_code)
    status_up = (tender.status_code or "").upper()
    if status_up == "EVALUATION":
        if _upsert_event(
            session,
            tender_id=tender.id,
            stage="EVALUATION",
            event_date_utc=tender.last_seen_at_utc,
            source_system=tender.source_system,
            evidence={"status_code": tender.status_code},
        ):
            created += 1

    # AWARDED / CANCELLED (from observed awards or explicit status)
    awards = list(session.scalars(select(TenderAward).where(TenderAward.tender_id == tender.id)))
    for a in awards:
        stage = "CANCELLED" if (a.decision_type or "").upper() == "CANCEL" else "AWARDED"
        if _upsert_event(
            session,
            tender_id=tender.id,
            stage=stage,
            event_date_utc=_to_utc(a.decision_date_local),
            source_system=a.source_system,
            evidence={"award_id": str(a.id), "decision_type": a.decision_type},
        ):
            created += 1

    # CONTRACT_SIGNED & CONTRACT_AMENDED
    contracts = list(session.scalars(select(Contract).where(Contract.tender_id == tender.id)))
    for c in contracts:
        if _upsert_event(
            session,
            tender_id=tender.id,
            stage="CONTRACT_SIGNED",
            event_date_utc=_to_utc(c.signed_date_local),
            source_system=c.source_system,
            evidence={"contract_id": str(c.id), "contract_number": c.contract_number},
        ):
            created += 1
        amds = list(
            session.scalars(select(ContractAmendment).where(ContractAmendment.contract_id == c.id))
        )
        for amd in amds:
            if _upsert_event(
                session,
                tender_id=tender.id,
                stage="CONTRACT_AMENDED",
                event_date_utc=_to_utc(amd.signed_date_local),
                source_system=amd.source_system,
                evidence={"amendment_id": str(amd.id), "annex_number": amd.annex_number},
            ):
                created += 1

    if status_up in {"COMPLETED", "CANCELLED"}:
        if _upsert_event(
            session,
            tender_id=tender.id,
            stage=status_up,
            event_date_utc=tender.last_seen_at_utc,
            source_system=tender.source_system,
            evidence={"status_code": tender.status_code},
        ):
            created += 1

    session.flush()
    return created


def reconstruct_all_lifecycles(session: Session) -> dict[str, int]:
    tenders = list(session.scalars(select(Tender)))
    total_created = 0
    for t in tenders:
        total_created += reconstruct_tender_lifecycle(session, t.id)
    return {"tenders_processed": len(tenders), "events_created": total_created}
