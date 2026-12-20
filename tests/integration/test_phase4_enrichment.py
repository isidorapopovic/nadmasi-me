"""Integration tests for Phase 4 enrichment, provenance, annexes, and validators."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models import (
    Company,
    Contract,
    ContractAmendment,
    FieldProvenance,
    OfferBidder,
    Tender,
    TenderAward,
    TenderBid,
)
from procurement_intel.enrichment import (
    classify_bid_visibility,
    link_offer_bidder,
    record_field_provenance,
    upsert_contract_amendment,
    validate_enrichment_integrity,
)
from procurement_intel.hashing import sha256_bytes
from procurement_intel.repositories import IngestionMetaRepository


def _valid_pib(first8: str) -> str:
    rem = 10
    for ch in first8:
        t = (int(ch) + rem) % 10
        if t == 0:
            t = 10
        rem = (t * 2) % 11
    return f"{first8}{(11 - rem) % 10}"


@pytest.mark.integration
def test_active_tender_without_bids_is_not_assumed_zero_bids(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="tender")
    t_active = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="T-ACT-NOBIDS",
        title_raw="Active tender",
        status_code="ACTIVE",
        payload_sha256=sha256_bytes(b"a"),
        last_run_id=run.id,
    )
    t_closed = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="T-CLOSED-ZERO",
        title_raw="Closed zero bids",
        status_code="CANCELLED",
        payload_sha256=sha256_bytes(b"b"),
        last_run_id=run.id,
    )
    award_zero = TenderAward(
        id=uuid4(),
        tender_id=t_closed.id,
        source_system="syn",
        source_natural_id="AWD-ZERO",
        decision_type="CANCEL",
        total_offers_count=0,
        payload_sha256=sha256_bytes(b"c"),
        last_run_id=run.id,
    )
    assert classify_bid_visibility(t_active, 0, []) == "NOT_YET_PUBLIC"
    assert classify_bid_visibility(t_closed, 0, [award_zero]) == "CONFIRMED_ZERO_BIDS"


@pytest.mark.integration
def test_consortium_contract_amendment_provenance_and_validators(db_session: Session) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="enrichment")
    h = sha256_bytes(b"enr")

    lead = Company(
        id=uuid4(),
        source_system="syn",
        source_natural_id="SUP-1",
        pib=_valid_pib("10000010"),
        mb="17000010",
        legal_name_raw="Alpha d.o.o.",
        legal_name_normalized="alpha d.o.o.",
        is_economic_operator=True,
        payload_sha256=h,
        last_run_id=run.id,
    )
    member = Company(
        id=uuid4(),
        source_system="syn",
        source_natural_id="SUP-2",
        pib=_valid_pib("10000020"),
        mb="17000020",
        legal_name_raw="Alpha d.o.o.",  # SAME NAME, DIFFERENT PIB!
        legal_name_normalized="alpha d.o.o.",
        is_economic_operator=True,
        payload_sha256=h,
        last_run_id=run.id,
    )
    tender = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="T-ENR-1",
        title_raw="Completed enriched tender",
        estimated_value=Decimal("1000000.00"),
        currency="RSD",
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add_all([lead, member, tender])
    db_session.flush()

    bid = TenderBid(
        id=uuid4(),
        tender_id=tender.id,
        bidder_company_id=lead.id,
        bid_value=Decimal("950000.00"),
        currency="RSD",
        is_joint_bid=True,
        rank=1,
        source_system="syn",
        source_natural_id="B-ENR-1",
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add(bid)
    db_session.flush()

    # Consortium linking (idempotent)
    link_offer_bidder(db_session, bid_id=bid.id, company_id=lead.id, role="LEAD", share_percent=Decimal("70.00"))
    link_offer_bidder(db_session, bid_id=bid.id, company_id=member.id, role="MEMBER", share_percent=Decimal("30.00"))
    link_offer_bidder(db_session, bid_id=bid.id, company_id=lead.id, role="LEAD", share_percent=Decimal("70.00"))
    assert len(db_session.execute(select(OfferBidder).where(OfferBidder.bid_id == bid.id)).scalars().all()) == 2

    award = TenderAward(
        id=uuid4(),
        tender_id=tender.id,
        winning_bid_id=bid.id,
        winning_company_id=lead.id,
        decision_type="AWARD",
        awarded_value=Decimal("8000.00"),
        currency="EUR",  # intentional currency mismatch to verify DQ-FIN-003
        source_system="syn",
        source_natural_id="AWD-ENR-1",
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add(award)
    db_session.flush()

    contract = Contract(
        id=uuid4(),
        tender_id=tender.id,
        award_id=award.id,
        supplier_company_id=lead.id,
        contract_type="CONTRACT",
        final_contract_value=Decimal("950000.00"),
        currency="RSD",
        signed_date_local=date(2026, 12, 1),
        source_system="syn",
        source_natural_id="CTR-ENR-1",
        payload_sha256=h,
        last_run_id=run.id,
    )
    db_session.add(contract)
    db_session.flush()

    annex = upsert_contract_amendment(
        db_session,
        contract_id=contract.id,
        source_system="syn",
        source_natural_id="ANX-1",
        run_id=run.id,
        annex_number="1",
        previous_value=Decimal("950000.00"),
        new_value=Decimal("1025000.00"),
        currency="RSD",
        reason_raw="Додатни радови",
    )
    assert annex.value_delta == Decimal("75000.00")
    assert len(db_session.execute(select(ContractAmendment)).scalars().all()) == 1

    # Field-level provenance
    record_field_provenance(
        db_session,
        entity_table="core.tender_bids",
        entity_id=bid.id,
        field_name="bid_value",
        field_value=bid.bid_value,
        source_system="syn",
        source_url=None,
        raw_artifact_id=None,
        extraction_method="synthetic_test",
    )
    assert len(db_session.execute(select(FieldProvenance)).scalars().all()) == 1

    report = validate_enrichment_integrity(db_session)
    codes = {f.code for f in report.findings}
    assert "DQ-FIN-003" in codes  # currency mismatch detected!
    assert "DQ-ID-002" in codes   # same name, different PIB kept separate!
