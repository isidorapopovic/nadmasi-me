"""Unit tests for strict Pydantic v2 procurement validation schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from procurement_intel.validation import (
    ContractIn,
    TenderAwardIn,
    TenderBidIn,
    TenderIn,
)


@pytest.mark.unit
def test_tender_preserves_serbian_text_and_quantizes_decimal() -> None:
    tender = TenderIn(
        source_system="synthetic_test",
        source_natural_id="T-1",
        title_raw="Набавка софтвера и услуга одржавања",
        estimated_value=Decimal("125000.5"),
        currency="rsd",
        vat_basis="VAT_EXCLUDED",
        submission_deadline_at_utc=datetime.fromisoformat("2026-12-30T12:00:00+01:00"),
    )
    assert tender.title_raw == "Набавка софтвера и услуга одржавања"
    assert tender.estimated_value == Decimal("125000.50")
    assert tender.currency == "RSD"
    assert tender.submission_deadline_at_utc is not None
    assert tender.submission_deadline_at_utc.hour == 11  # converted to UTC


@pytest.mark.unit
def test_rejects_negative_money_and_invalid_currency() -> None:
    with pytest.raises(ValidationError):
        TenderIn(
            source_system="synthetic_test",
            source_natural_id="T-2",
            title_raw="Test",
            estimated_value=Decimal("-10.00"),
        )
    with pytest.raises(ValidationError):
        TenderBidIn(
            source_system="synthetic_test",
            source_natural_id="B-1",
            tender_natural_id="T-2",
            currency="DINAR",
        )


@pytest.mark.unit
def test_rejects_naive_datetime_and_extra_fields() -> None:
    with pytest.raises(ValidationError, match="timezone-aware"):
        TenderIn(
            source_system="synthetic_test",
            source_natural_id="T-3",
            title_raw="Test",
            submission_deadline_at_utc=datetime(2026, 12, 30, 12, 0),
        )
    with pytest.raises(ValidationError):
        TenderAwardIn(
            source_system="synthetic_test",
            source_natural_id="A-1",
            unexpected_field="should_fail",  # type: ignore[call-arg]
        )


@pytest.mark.unit
def test_distinct_money_fields_allow_null_without_zero_coercion() -> None:
    bid = TenderBidIn(source_system="synthetic_test", source_natural_id="B-2", tender_natural_id="T-1")
    award = TenderAwardIn(source_system="synthetic_test", source_natural_id="A-2")
    contract = ContractIn(source_system="synthetic_test", source_natural_id="C-1")
    assert bid.bid_value is None
    assert award.awarded_value is None
    assert contract.final_contract_value is None
