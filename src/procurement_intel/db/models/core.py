"""Core Serbian public procurement lifecycle ORM models (`core` schema).

Covers Entities 1–9:
- Company (`core.companies`)
- Tender (`core.tenders`) — `estimated_value`
- TenderVersion (`core.tender_versions`) — immutable append-only history
- TenderNotice (`core.tender_notices`) — 1:N with Tender
- TenderLot (`core.tender_lots`) — 1:N with Tender, per-lot `estimated_value`
- TenderDocument (`core.tender_documents`) — 1:N with Tender/Notice/Contract
- TenderBid (`core.tender_bids`) — `bid_value` (submitted offer)
- TenderAward (`core.tender_awards`) — `awarded_value`
- Contract (`core.contracts`) — `final_contract_value`
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from procurement_intel.db.base import (
    Base,
    JSONType,
    LineageMixin,
    UUIDPrimaryKeyMixin,
    utc_now,
)
from procurement_intel.db.schemas import CORE_SCHEMA, META_SCHEMA

_VAT_BASIS_CHECK = "vat_basis IN ('VAT_EXCLUDED', 'VAT_INCLUDED', 'UNKNOWN')"


class Company(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 5: Unified organization (Contracting Authority and/or Economic Operator)."""

    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_companies_source_natural_id"
        ),
        CheckConstraint("length(country_code) = 2", name="country_code_iso2"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        Index("ix_companies_pib", "pib"),
        Index("ix_companies_mb", "mb"),
        Index("ix_companies_name_norm", "legal_name_normalized"),
        {"schema": CORE_SCHEMA},
    )

    pib: Mapped[str | None] = mapped_column(String(16), nullable=True)
    mb: Mapped[str | None] = mapped_column(String(16), nullable=True)
    legal_name_raw: Mapped[str] = mapped_column(Text, nullable=False)
    legal_name_normalized: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_contracting_authority: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_economic_operator: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    authority_type_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    registry_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False, default="RS")
    city_raw: Mapped[str | None] = mapped_column(String(128), nullable=True)
    address_raw: Mapped[str | None] = mapped_column(Text, nullable=True)


class Tender(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 1: Public procurement procedure/tender header (`estimated_value`)."""

    __tablename__ = "tenders"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_tenders_source_natural_id"
        ),
        CheckConstraint(
            "estimated_value IS NULL OR estimated_value >= 0", name="estimated_non_negative"
        ),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint(_VAT_BASIS_CHECK, name="vat_basis_valid"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        Index("ix_tenders_status_published", "status_code", "published_date_local"),
        Index("ix_tenders_cpv", "primary_cpv_code"),
        {"schema": CORE_SCHEMA},
    )

    portal_reference_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    contracting_authority_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    title_raw: Mapped[str] = mapped_column(Text, nullable=False)
    title_normalized: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_raw: Mapped[str | None] = mapped_column(Text, nullable=True)

    primary_cpv_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    object_type_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    procedure_type_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status_code: Mapped[str | None] = mapped_column(String(64), nullable=True)

    estimated_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    vat_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")

    is_divided_into_lots: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_framework_agreement: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    published_date_local: Mapped[date | None] = mapped_column(Date, nullable=True)
    submission_deadline_local_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    submission_deadline_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    source_updated_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    notices: Mapped[list[TenderNotice]] = relationship(back_populates="tender")
    lots: Mapped[list[TenderLot]] = relationship(
        back_populates="tender", cascade="all, delete-orphan"
    )
    documents: Mapped[list[TenderDocument]] = relationship(back_populates="tender")
    bids: Mapped[list[TenderBid]] = relationship(back_populates="tender")
    awards: Mapped[list[TenderAward]] = relationship(back_populates="tender")
    contracts: Mapped[list[Contract]] = relationship(back_populates="tender")
    versions: Mapped[list[TenderVersion]] = relationship(
        back_populates="tender", cascade="all, delete-orphan"
    )


class TenderVersion(UUIDPrimaryKeyMixin, Base):
    """Entity 9: Append-only snapshot history for tender mutations."""

    __tablename__ = "tender_versions"
    __table_args__ = (
        UniqueConstraint("tender_id", "version_number", name="uq_tender_versions_number"),
        UniqueConstraint("tender_id", "payload_sha256", name="uq_tender_versions_hash"),
        CheckConstraint("version_number >= 1", name="version_positive"),
        CheckConstraint(
            "estimated_value IS NULL OR estimated_value >= 0", name="estimated_non_negative"
        ),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    title_raw: Mapped[str] = mapped_column(Text, nullable=False)
    status_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estimated_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    submission_deadline_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    change_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)

    observed_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.ingestion_runs.id", ondelete="RESTRICT"),
        nullable=False,
    )
    raw_artifact_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.raw_artifacts.id", ondelete="SET NULL"),
        nullable=True,
    )

    tender: Mapped[Tender] = relationship(back_populates="versions")


class TenderNotice(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 2: Official notice published in a tender lifecycle (1:N)."""

    __tablename__ = "tender_notices"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_tender_notices_source_natural_id"
        ),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    notice_type_code: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    notice_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    title_raw: Mapped[str] = mapped_column(Text, nullable=False)
    published_date_local: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    published_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    tender: Mapped[Tender | None] = relationship(back_populates="notices")


class TenderLot(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 3: Separately biddable subdivision/lot of a tender (1:N)."""

    __tablename__ = "tender_lots"
    __table_args__ = (
        UniqueConstraint("tender_id", "source_natural_id", name="uq_tender_lots_tender_natural"),
        CheckConstraint(
            "estimated_value IS NULL OR estimated_value >= 0", name="estimated_non_negative"
        ),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint(_VAT_BASIS_CHECK, name="vat_basis_valid"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lot_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    title_raw: Mapped[str] = mapped_column(Text, nullable=False)
    title_normalized: Mapped[str | None] = mapped_column(Text, nullable=True)
    cpv_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    estimated_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    vat_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    status_code: Mapped[str | None] = mapped_column(String(64), nullable=True)

    tender: Mapped[Tender] = relationship(back_populates="lots")


class TenderDocument(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 4: Official attachment metadata (tender docs, notice PDF, award, contract)."""

    __tablename__ = "tender_documents"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_tender_documents_source_natural_id"
        ),
        CheckConstraint(
            "download_status IN ('PENDING', 'DOWNLOADED', 'SKIPPED_QUOTA', 'SKIPPED_TYPE', 'FAILED')",
            name="download_status_valid",
        ),
        CheckConstraint("byte_size IS NULL OR byte_size >= 0", name="byte_size_non_negative"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        Index("ix_tender_documents_content_sha256", "content_sha256"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    notice_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_notices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    contract_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.contracts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    document_category: Mapped[str] = mapped_column(String(48), nullable=False, default="OTHER")
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    local_storage_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    byte_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    download_status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING")

    tender: Mapped[Tender | None] = relationship(back_populates="documents")


class TenderBid(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 6: Submitted offer/bid (`bid_value`, distinct from estimated/awarded/contract)."""

    __tablename__ = "tender_bids"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_tender_bids_source_natural_id"
        ),
        CheckConstraint("bid_value IS NULL OR bid_value >= 0", name="bid_value_non_negative"),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint(_VAT_BASIS_CHECK, name="vat_basis_valid"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lot_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_lots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    bidder_company_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    bid_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    vat_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    is_joint_bid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rank: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    status_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    rejection_reason_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    tender: Mapped[Tender] = relationship(back_populates="bids")


class TenderAward(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 7: Formal award/cancellation decision (`awarded_value`)."""

    __tablename__ = "tender_awards"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_tender_awards_source_natural_id"
        ),
        CheckConstraint(
            "awarded_value IS NULL OR awarded_value >= 0", name="awarded_non_negative"
        ),
        CheckConstraint(
            "decision_type IN ('AWARD', 'CANCEL', 'SUSPEND', 'UNKNOWN')",
            name="decision_type_valid",
        ),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint(_VAT_BASIS_CHECK, name="vat_basis_valid"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    lot_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_lots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    winning_bid_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_bids.id", ondelete="SET NULL"),
        nullable=True,
    )
    winning_company_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    decision_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    decision_date_local: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    decision_type: Mapped[str] = mapped_column(String(24), nullable=False, default="UNKNOWN")
    awarded_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    vat_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    total_offers_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    valid_offers_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    legal_basis_raw: Mapped[str | None] = mapped_column(Text, nullable=True)

    tender: Mapped[Tender | None] = relationship(back_populates="awards")


class Contract(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Entity 8: Executed public procurement contract (`final_contract_value`)."""

    __tablename__ = "contracts"
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_natural_id", name="uq_contracts_source_natural_id"
        ),
        CheckConstraint(
            "final_contract_value IS NULL OR final_contract_value >= 0",
            name="final_value_non_negative",
        ),
        CheckConstraint(
            "contract_type IN ('CONTRACT', 'FRAMEWORK_AGREEMENT', 'UNKNOWN')",
            name="contract_type_valid",
        ),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint(_VAT_BASIS_CHECK, name="vat_basis_valid"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    lot_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_lots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    award_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_awards.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    contracting_authority_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    supplier_company_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    contract_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    contract_type: Mapped[str] = mapped_column(String(32), nullable=False, default="UNKNOWN")
    signed_date_local: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    effective_from_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_to_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    final_contract_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    vat_basis: Mapped[str] = mapped_column(String(16), nullable=False, default="UNKNOWN")
    status_code: Mapped[str | None] = mapped_column(String(64), nullable=True)

    tender: Mapped[Tender | None] = relationship(back_populates="contracts")
