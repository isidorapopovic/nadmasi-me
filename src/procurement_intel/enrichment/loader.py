"""Lifecycle enrichment loader preserving field-level provenance."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.enrichment import (
    ContractAmendment,
    FieldProvenance,
    OfferBidder,
)
from procurement_intel.hashing import sha256_payload


def record_field_provenance(
    session: Session,
    *,
    entity_table: str,
    entity_id: UUID,
    field_name: str,
    field_value: Any,
    source_system: str,
    source_url: str | None,
    raw_artifact_id: UUID | None,
    extraction_method: str,
) -> FieldProvenance:
    """Persist auditable field-level provenance for prices, bidders, and awards."""
    entry = FieldProvenance(
        id=uuid4(),
        entity_table=entity_table,
        entity_id=entity_id,
        field_name=field_name,
        field_value_text=None if field_value is None else str(field_value),
        source_system=source_system,
        source_url=source_url,
        raw_artifact_id=raw_artifact_id,
        extraction_method=extraction_method,
        captured_at_utc=datetime.now(tz=UTC),
    )
    session.add(entry)
    session.flush()
    return entry


def link_offer_bidder(
    session: Session,
    *,
    bid_id: UUID,
    company_id: UUID,
    role: str = "LEAD",
    share_percent: Decimal | None = None,
) -> OfferBidder:
    """Idempotently link a bidder/consortium member/subcontractor to a bid."""
    existing = session.execute(
        select(OfferBidder).where(
            OfferBidder.bid_id == bid_id,
            OfferBidder.company_id == company_id,
            OfferBidder.role == role,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    link = OfferBidder(
        id=uuid4(),
        bid_id=bid_id,
        company_id=company_id,
        role=role,
        share_percent=share_percent,
    )
    session.add(link)
    session.flush()
    return link


def upsert_contract_amendment(
    session: Session,
    *,
    contract_id: UUID,
    source_system: str,
    source_natural_id: str,
    run_id: UUID,
    raw_artifact_id: UUID | None = None,
    annex_number: str | None = None,
    signed_date_local: date | None = None,
    previous_value: Decimal | None = None,
    new_value: Decimal | None = None,
    currency: str = "RSD",
    previous_end_date: date | None = None,
    new_end_date: date | None = None,
    reason_raw: str | None = None,
    source_url: str | None = None,
) -> ContractAmendment:
    """Idempotently insert/update a contract annex and compute exact value_delta."""
    value_delta: Decimal | None = None
    if previous_value is not None and new_value is not None:
        value_delta = (new_value - previous_value).quantize(Decimal("0.01"))

    payload_for_hash = {
        "contract_id": contract_id,
        "annex_number": annex_number,
        "signed_date_local": signed_date_local,
        "previous_value": previous_value,
        "new_value": new_value,
        "currency": currency.upper(),
        "previous_end_date": previous_end_date,
        "new_end_date": new_end_date,
        "reason_raw": reason_raw,
    }
    digest = sha256_payload(payload_for_hash)
    now = datetime.now(tz=UTC)

    existing = session.execute(
        select(ContractAmendment).where(
            ContractAmendment.source_system == source_system,
            ContractAmendment.source_natural_id == source_natural_id,
        )
    ).scalar_one_or_none()
    if existing is None:
        rec = ContractAmendment(
            id=uuid4(),
            contract_id=contract_id,
            source_system=source_system,
            source_natural_id=source_natural_id,
            source_url=source_url,
            payload_sha256=digest,
            last_run_id=run_id,
            raw_artifact_id=raw_artifact_id,
            first_seen_at_utc=now,
            last_seen_at_utc=now,
            annex_number=annex_number,
            signed_date_local=signed_date_local,
            previous_value=previous_value,
            new_value=new_value,
            value_delta=value_delta,
            currency=currency.upper(),
            previous_end_date=previous_end_date,
            new_end_date=new_end_date,
            reason_raw=reason_raw,
        )
        session.add(rec)
        session.flush()
        return rec

    existing.last_seen_at_utc = now
    existing.last_run_id = run_id
    if existing.payload_sha256 != digest:
        existing.payload_sha256 = digest
        existing.previous_value = previous_value
        existing.new_value = new_value
        existing.value_delta = value_delta
        existing.previous_end_date = previous_end_date
        existing.new_end_date = new_end_date
        existing.reason_raw = reason_raw
    session.flush()
    return existing
