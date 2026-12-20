"""Strict Pydantic v2 validation schemas for all Phase 1 procurement entities."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

VatBasis = Literal["VAT_EXCLUDED", "VAT_INCLUDED", "UNKNOWN"]
DecisionType = Literal["AWARD", "CANCEL", "SUSPEND", "UNKNOWN"]
ContractType = Literal["CONTRACT", "FRAMEWORK_AGREEMENT", "UNKNOWN"]
DownloadStatus = Literal["PENDING", "DOWNLOADED", "SKIPPED_QUOTA", "SKIPPED_TYPE", "FAILED"]


def _validate_currency(value: str) -> str:
    cleaned = value.strip().upper()
    if len(cleaned) != 3 or not cleaned.isalpha():
        raise ValueError(f"Invalid ISO 4217 currency code: {value!r}")
    return cleaned


def _validate_non_negative_decimal(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    if value < Decimal("0"):
        raise ValueError(f"Monetary value must be non-negative, got {value}")
    return value.quantize(Decimal("0.01"))


def _validate_utc_aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        raise ValueError("Timestamp must be timezone-aware (naive datetimes are rejected)")
    return value.astimezone(UTC)


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Required string field must not be empty or whitespace")
    return cleaned


class SourceEntityBase(BaseModel):
    """Common provenance envelope required on every validated domain input."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)

    source_system: str = Field(..., min_length=1, max_length=64)
    source_natural_id: str = Field(..., min_length=1, max_length=255)
    source_url: str | None = None

    @field_validator("source_system", "source_natural_id")
    @classmethod
    def _non_blank_id(cls, value: str) -> str:
        return _strip_required(value)


class CompanyIn(SourceEntityBase):
    """Validated company (Contracting Authority and/or Economic Operator)."""

    pib: str | None = Field(default=None, max_length=16)
    mb: str | None = Field(default=None, max_length=16)
    legal_name_raw: str = Field(..., min_length=1)
    is_contracting_authority: bool = False
    is_economic_operator: bool = False
    authority_type_code: str | None = Field(default=None, max_length=64)
    registry_status: str | None = Field(default=None, max_length=64)
    country_code: str = Field(default="RS", min_length=2, max_length=2)
    city_raw: str | None = Field(default=None, max_length=128)
    address_raw: str | None = None

    @field_validator("legal_name_raw")
    @classmethod
    def _non_blank_name(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("country_code")
    @classmethod
    def _upper_iso2(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 2 or not cleaned.isalpha():
            raise ValueError(f"Invalid ISO-2 country code: {value!r}")
        return cleaned


class TenderIn(SourceEntityBase):
    """Validated tender header carrying `estimated_value`."""

    portal_reference_number: str | None = Field(default=None, max_length=128)
    contracting_authority_natural_id: str | None = Field(default=None, max_length=255)
    title_raw: str = Field(..., min_length=1)
    description_raw: str | None = None
    primary_cpv_code: str | None = Field(default=None, max_length=16)
    object_type_code: str | None = Field(default=None, max_length=32)
    procedure_type_code: str | None = Field(default=None, max_length=64)
    status_code: str | None = Field(default=None, max_length=64)

    estimated_value: Decimal | None = None
    currency: str = Field(default="RSD", min_length=3, max_length=3)
    vat_basis: VatBasis = "UNKNOWN"

    is_divided_into_lots: bool = False
    is_framework_agreement: bool = False

    published_date_local: date | None = None
    submission_deadline_local_date: date | None = None
    submission_deadline_at_utc: datetime | None = None
    source_updated_at_utc: datetime | None = None

    @field_validator("title_raw")
    @classmethod
    def _non_blank_title(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("estimated_value")
    @classmethod
    def _valid_money(cls, value: Decimal | None) -> Decimal | None:
        return _validate_non_negative_decimal(value)

    @field_validator("currency")
    @classmethod
    def _valid_currency(cls, value: str) -> str:
        return _validate_currency(value)

    @field_validator("submission_deadline_at_utc", "source_updated_at_utc")
    @classmethod
    def _valid_ts(cls, value: datetime | None) -> datetime | None:
        return _validate_utc_aware(value)


class TenderNoticeIn(SourceEntityBase):
    """Validated tender notice linked to a tender."""

    tender_natural_id: str | None = Field(default=None, max_length=255)
    notice_type_code: str | None = Field(default=None, max_length=64)
    notice_number: str | None = Field(default=None, max_length=128)
    title_raw: str = Field(..., min_length=1)
    published_date_local: date | None = None
    published_at_utc: datetime | None = None

    @field_validator("title_raw")
    @classmethod
    def _non_blank_title(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("published_at_utc")
    @classmethod
    def _valid_ts(cls, value: datetime | None) -> datetime | None:
        return _validate_utc_aware(value)


class TenderLotIn(SourceEntityBase):
    """Validated tender lot carrying per-lot `estimated_value`."""

    tender_natural_id: str = Field(..., min_length=1, max_length=255)
    lot_number: str | None = Field(default=None, max_length=32)
    title_raw: str = Field(..., min_length=1)
    cpv_code: str | None = Field(default=None, max_length=16)
    estimated_value: Decimal | None = None
    currency: str = Field(default="RSD", min_length=3, max_length=3)
    vat_basis: VatBasis = "UNKNOWN"
    status_code: str | None = Field(default=None, max_length=64)

    @field_validator("title_raw")
    @classmethod
    def _non_blank_title(cls, value: str) -> str:
        return _strip_required(value)

    @field_validator("estimated_value")
    @classmethod
    def _valid_money(cls, value: Decimal | None) -> Decimal | None:
        return _validate_non_negative_decimal(value)

    @field_validator("currency")
    @classmethod
    def _valid_currency(cls, value: str) -> str:
        return _validate_currency(value)


class TenderDocumentIn(SourceEntityBase):
    """Validated document attachment metadata."""

    tender_natural_id: str | None = Field(default=None, max_length=255)
    notice_natural_id: str | None = Field(default=None, max_length=255)
    contract_natural_id: str | None = Field(default=None, max_length=255)
    document_category: str = Field(default="OTHER", max_length=48)
    original_filename: str = Field(..., min_length=1)
    mime_type: str | None = Field(default=None, max_length=128)
    local_storage_path: str | None = None
    byte_size: int | None = Field(default=None, ge=0)
    content_sha256: str | None = Field(default=None, min_length=64, max_length=64)
    download_status: DownloadStatus = "PENDING"

    @field_validator("original_filename")
    @classmethod
    def _non_blank_filename(cls, value: str) -> str:
        return _strip_required(value)


class TenderBidIn(SourceEntityBase):
    """Validated submitted offer carrying `bid_value`."""

    tender_natural_id: str = Field(..., min_length=1, max_length=255)
    lot_natural_id: str | None = Field(default=None, max_length=255)
    bidder_company_natural_id: str | None = Field(default=None, max_length=255)

    bid_value: Decimal | None = None
    currency: str = Field(default="RSD", min_length=3, max_length=3)
    vat_basis: VatBasis = "UNKNOWN"
    is_joint_bid: bool = False
    rank: int | None = Field(default=None, ge=1)
    status_code: str | None = Field(default=None, max_length=32)
    rejection_reason_raw: str | None = None
    submitted_at_utc: datetime | None = None

    @field_validator("bid_value")
    @classmethod
    def _valid_money(cls, value: Decimal | None) -> Decimal | None:
        return _validate_non_negative_decimal(value)

    @field_validator("currency")
    @classmethod
    def _valid_currency(cls, value: str) -> str:
        return _validate_currency(value)

    @field_validator("submitted_at_utc")
    @classmethod
    def _valid_ts(cls, value: datetime | None) -> datetime | None:
        return _validate_utc_aware(value)


class TenderAwardIn(SourceEntityBase):
    """Validated award decision carrying `awarded_value`."""

    tender_natural_id: str | None = Field(default=None, max_length=255)
    lot_natural_id: str | None = Field(default=None, max_length=255)
    winning_bid_natural_id: str | None = Field(default=None, max_length=255)
    winning_company_natural_id: str | None = Field(default=None, max_length=255)

    decision_number: str | None = Field(default=None, max_length=128)
    decision_date_local: date | None = None
    decision_type: DecisionType = "UNKNOWN"
    awarded_value: Decimal | None = None
    currency: str = Field(default="RSD", min_length=3, max_length=3)
    vat_basis: VatBasis = "UNKNOWN"
    total_offers_count: int | None = Field(default=None, ge=0)
    valid_offers_count: int | None = Field(default=None, ge=0)
    legal_basis_raw: str | None = None

    @field_validator("awarded_value")
    @classmethod
    def _valid_money(cls, value: Decimal | None) -> Decimal | None:
        return _validate_non_negative_decimal(value)

    @field_validator("currency")
    @classmethod
    def _valid_currency(cls, value: str) -> str:
        return _validate_currency(value)


class ContractIn(SourceEntityBase):
    """Validated contract carrying `final_contract_value`."""

    tender_natural_id: str | None = Field(default=None, max_length=255)
    lot_natural_id: str | None = Field(default=None, max_length=255)
    award_natural_id: str | None = Field(default=None, max_length=255)
    contracting_authority_natural_id: str | None = Field(default=None, max_length=255)
    supplier_company_natural_id: str | None = Field(default=None, max_length=255)

    contract_number: str | None = Field(default=None, max_length=128)
    contract_type: ContractType = "UNKNOWN"
    signed_date_local: date | None = None
    effective_from_date: date | None = None
    effective_to_date: date | None = None
    final_contract_value: Decimal | None = None
    currency: str = Field(default="RSD", min_length=3, max_length=3)
    vat_basis: VatBasis = "UNKNOWN"
    status_code: str | None = Field(default=None, max_length=64)

    @field_validator("final_contract_value")
    @classmethod
    def _valid_money(cls, value: Decimal | None) -> Decimal | None:
        return _validate_non_negative_decimal(value)

    @field_validator("currency")
    @classmethod
    def _valid_currency(cls, value: str) -> str:
        return _validate_currency(value)
