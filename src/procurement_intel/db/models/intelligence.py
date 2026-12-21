"""Phase 9 intelligence, semantic chunking, and amendment alert models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from procurement_intel.db.base import Base, UUIDPrimaryKeyMixin, utc_now
from procurement_intel.db.schemas import CORE_SCHEMA


class DocumentChunk(UUIDPrimaryKeyMixin, Base):
    """Chunked document text with provenance and embedding metadata (`009b`)."""

    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            "chunking_strategy",
            name="uq_document_chunks_doc_idx_strategy",
        ),
        Index("ix_document_chunks_document_id", "document_id"),
        Index("ix_document_chunks_content_sha256", "content_sha256"),
        {"schema": CORE_SCHEMA},
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.tender_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.document_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_normalized: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sheet_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    chunking_strategy: Mapped[str] = mapped_column(
        String(64), nullable=False, default="fixed_overlap_v1"
    )
    embedding_model_version: Mapped[str] = mapped_column(
        String(128), nullable=False, default="hash_trigram_v1"
    )
    embedding_dimensions: Mapped[int] = mapped_column(Integer, nullable=False, default=64)
    embedding_vector_json: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    language_code: Mapped[str] = mapped_column(String(16), nullable=False, default="sr")
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    indexed_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class AlertSubscription(UUIDPrimaryKeyMixin, Base):
    """Watchlist subscription for tender/CPV/buyer amendment alerts (`009b`)."""

    __tablename__ = "alert_subscriptions"
    __table_args__ = (
        Index("ix_alert_subscriptions_tender", "tender_id"),
        Index("ix_alert_subscriptions_cpv", "cpv_prefix"),
        Index("ix_alert_subscriptions_buyer", "buyer_company_id"),
        {"schema": CORE_SCHEMA},
    )

    subscriber_name: Mapped[str] = mapped_column(String(200), nullable=False)
    tender_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="CASCADE"), nullable=True
    )
    cpv_prefix: Mapped[str | None] = mapped_column(String(16), nullable=True)
    buyer_company_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="CASCADE"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class AmendmentEvent(UUIDPrimaryKeyMixin, Base):
    """Deduplicated structured amendment event derived from `core.tender_versions`."""

    __tablename__ = "amendment_events"
    __table_args__ = (
        UniqueConstraint("event_sha256", name="uq_amendment_events_sha256"),
        Index("ix_amendment_events_tender", "tender_id"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="CASCADE"), nullable=False
    )
    from_version_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    to_version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    field_diffs_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    event_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    detected_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
