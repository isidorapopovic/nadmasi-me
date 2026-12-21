"""Phase 009b — Deterministic amendment diffing, deduplication & watchlist alert notifications."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Tender, TenderVersion
from procurement_intel.db.models.intelligence import AlertSubscription, AmendmentEvent


@dataclass(frozen=True)
class FieldDiff:
    field: str
    old_value: Any
    new_value: Any


def compute_version_diffs(prev: TenderVersion, curr: TenderVersion) -> list[FieldDiff]:
    """Compare two consecutive `TenderVersion` snapshots and return structured diffs."""
    diffs: list[FieldDiff] = []
    pairs = [
        ("status_code", prev.status_code, curr.status_code),
        ("title_raw", prev.title_raw, curr.title_raw),
        (
            "estimated_value",
            str(prev.estimated_value) if prev.estimated_value is not None else None,
            str(curr.estimated_value) if curr.estimated_value is not None else None,
        ),
        ("currency", prev.currency, curr.currency),
        (
            "submission_deadline_at_utc",
            prev.submission_deadline_at_utc.isoformat() if prev.submission_deadline_at_utc else None,
            curr.submission_deadline_at_utc.isoformat() if curr.submission_deadline_at_utc else None,
        ),
    ]
    for field, old_val, new_val in pairs:
        if old_val != new_val:
            diffs.append(FieldDiff(field=field, old_value=old_val, new_value=new_val))
    return diffs


def classify_event_type(diffs: list[FieldDiff]) -> str:
    fields = {d.field for d in diffs}
    if "submission_deadline_at_utc" in fields:
        return "DEADLINE_CHANGED"
    if "estimated_value" in fields or "currency" in fields:
        return "VALUE_CHANGED"
    if "status_code" in fields:
        return "STATUS_CHANGED"
    return "METADATA_CHANGED"


def detect_and_record_amendments(session: Session, tender_id: UUID) -> list[AmendmentEvent]:
    """Scan `core.tender_versions` for a tender and idempotently record deduplicated events."""
    versions = list(
        session.scalars(
            select(TenderVersion)
            .where(TenderVersion.tender_id == tender_id)
            .order_by(TenderVersion.version_number.asc())
        )
    )
    created: list[AmendmentEvent] = []
    for prev, curr in zip(versions, versions[1:], strict=False):
        diffs = compute_version_diffs(prev, curr)
        if not diffs:
            continue
        event_type = classify_event_type(diffs)
        diff_payload = {"diffs": [asdict(d) for d in diffs]}
        canonical = json.dumps(
            {
                "tender_id": str(tender_id),
                "from": prev.version_number,
                "to": curr.version_number,
                "diffs": diff_payload["diffs"],
            },
            sort_keys=True,
        )
        event_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        existing = session.scalar(
            select(AmendmentEvent).where(AmendmentEvent.event_sha256 == event_sha)
        )
        if existing is not None:
            continue
        evt = AmendmentEvent(
            tender_id=tender_id,
            from_version_number=prev.version_number,
            to_version_number=curr.version_number,
            event_type=event_type,
            field_diffs_json=diff_payload,
            event_sha256=event_sha,
            detected_at_utc=datetime.now(UTC),
        )
        session.add(evt)
        session.flush()
        created.append(evt)
    return created


def match_subscriptions_for_event(
    session: Session, event: AmendmentEvent
) -> list[AlertSubscription]:
    """Return active watchlist subscriptions matching an amendment event."""
    tender = session.get(Tender, event.tender_id)
    if tender is None:
        return []
    subs = list(
        session.scalars(select(AlertSubscription).where(AlertSubscription.is_active.is_(True)))
    )
    matched: list[AlertSubscription] = []
    for sub in subs:
        if sub.tender_id and sub.tender_id == tender.id:
            matched.append(sub)
        elif sub.buyer_company_id and tender.contracting_authority_id == sub.buyer_company_id:
            matched.append(sub)
        elif (
            sub.cpv_prefix
            and tender.primary_cpv_code
            and tender.primary_cpv_code.startswith(sub.cpv_prefix)
        ):
            matched.append(sub)
    return matched
