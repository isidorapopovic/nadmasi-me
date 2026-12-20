"""Strict Pydantic v2 API response models (zero internal credentials/hash leaks)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class TenderSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_system: str
    source_natural_id: str
    portal_reference_number: str | None
    contracting_authority_id: UUID | None
    title_raw: str
    primary_cpv_code: str | None
    object_type_code: str | None
    procedure_type_code: str | None
    status_code: str | None
    estimated_value: Decimal | None
    currency: str
    vat_basis: str
    is_divided_into_lots: bool
    is_framework_agreement: bool
    published_date_local: date | None
    submission_deadline_local_date: date | None
    submission_deadline_at_utc: datetime | None
    source_url: str | None


class TenderDetailOut(TenderSummaryOut):
    description_raw: str | None
    first_seen_at_utc: datetime
    last_seen_at_utc: datetime


class TenderNoticeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tender_id: UUID | None
    source_natural_id: str
    notice_type_code: str | None
    notice_number: str | None
    title_raw: str
    published_date_local: date | None
    published_at_utc: datetime | None
    source_url: str | None


class TenderLotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tender_id: UUID
    source_natural_id: str
    lot_number: str | None
    title_raw: str
    cpv_code: str | None
    estimated_value: Decimal | None
    currency: str
    vat_basis: str
    status_code: str | None


class TenderDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tender_id: UUID | None
    document_category: str
    original_filename: str
    mime_type: str | None
    byte_size: int | None
    download_status: str
    source_url: str | None


class TenderVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version_number: int
    title_raw: str
    status_code: str | None
    estimated_value: Decimal | None
    currency: str
    submission_deadline_at_utc: datetime | None
    change_summary: dict[str, Any] | None
    observed_at_utc: datetime


class TenderAmendmentsOut(BaseModel):
    versions: list[TenderVersionOut]
    corrigenda: list[TenderNoticeOut]


class TenderBidOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tender_id: UUID
    lot_id: UUID | None
    bidder_company_id: UUID | None
    bid_value: Decimal | None
    currency: str
    vat_basis: str
    is_joint_bid: bool
    rank: int | None
    status_code: str | None
    rejection_reason_raw: str | None
    submitted_at_utc: datetime | None


class ContractOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tender_id: UUID | None
    lot_id: UUID | None
    award_id: UUID | None
    contracting_authority_id: UUID | None
    supplier_company_id: UUID | None
    contract_number: str | None
    contract_type: str
    signed_date_local: date | None
    effective_from_date: date | None
    effective_to_date: date | None
    final_contract_value: Decimal | None
    currency: str
    vat_basis: str
    status_code: str | None
    source_url: str | None


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_natural_id: str
    pib: str | None
    mb: str | None
    legal_name_raw: str
    is_contracting_authority: bool
    is_economic_operator: bool
    authority_type_code: str | None
    registry_status: str | None
    country_code: str
    city_raw: str | None
    address_raw: str | None


class CurrencyAggregateOut(BaseModel):
    currency: str
    count: int
    total_value: Decimal


class AnalyticsOverviewOut(BaseModel):
    total_tenders: int
    active_tenders: int
    completed_tenders: int
    total_awards: int
    total_contracts: int
    total_companies: int
    estimated_by_currency: list[CurrencyAggregateOut]
    contracted_by_currency: list[CurrencyAggregateOut]


class HealthOut(BaseModel):
    status: str
    db_connected: bool


class IngestionStatusOut(BaseModel):
    recent_runs: list[dict[str, Any]]
    open_failed_records: int


class DataFreshnessOut(BaseModel):
    last_successful_run_utc: datetime | None
    checkpoints: list[dict[str, Any]]
