"""Phase 4 enrichment ORM models: consortiums, contract amendments, field provenance."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from procurement_intel.db.base import Base, LineageMixin, UUIDPrimaryKeyMixin, utc_now
from procurement_intel.db.schemas import CORE_SCHEMA, META_SCHEMA


class OfferBidder(UUIDPrimaryKeyMixin, Base):
    """Links a submitted bid to one or more companies (consortiums / subcontractors)."""

    __tablename__ = "offer_bidders"
    __table_args__ = (
        UniqueConstraint("bid_id", "company_id", "role", name="uq_offer_bidders_bid_company_role"),
        CheckConstraint(
            "role IN ('LEAD', 'MEMBER', 'SUBCONTRACTOR')",
            name="role_valid",
        ),
        CheckConstraint(
            "share_percent IS NULL OR (share_percent >= 0 AND share_percent <= 100)",
            name="share_range",
        ),
        {"schema": CORE_SCHEMA},
    )

    bid_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_bids.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="LEAD")
    share_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)


class ContractAmendment(UUIDPrimaryKeyMixin, LineageMixin, Base):
    """Tracks post-award contract annexes, value deltas, and duration extensions."""

    __tablename__ = "contract_amendments"
    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "source_natural_id",
            name="uq_contract_amendments_source_natural_id",
        ),
        CheckConstraint("length(currency) = 3", name="currency_iso3"),
        CheckConstraint("length(payload_sha256) = 64", name="payload_sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    contract_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.contracts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    annex_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    signed_date_local: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    previous_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    new_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    value_delta: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="RSD")
    previous_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    new_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    reason_raw: Mapped[str | None] = mapped_column(Text, nullable=True)


class FieldProvenance(UUIDPrimaryKeyMixin, Base):
    """Field-level provenance for extracted prices, bidders, and award decisions."""

    __tablename__ = "field_provenance"
    __table_args__ = (
        Index("ix_field_provenance_entity", "entity_table", "entity_id", "field_name"),
        {"schema": CORE_SCHEMA},
    )

    entity_table: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    field_name: Mapped[str] = mapped_column(String(64), nullable=False)
    field_value_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_artifact_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.raw_artifacts.id", ondelete="SET NULL"),
        nullable=True,
    )
    extraction_method: Mapped[str] = mapped_column(String(64), nullable=False)
    captured_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
