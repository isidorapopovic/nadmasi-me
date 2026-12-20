"""Phase 5 document extraction ORM models (`core` schema)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from procurement_intel.db.base import Base, JSONType, UUIDPrimaryKeyMixin, utc_now
from procurement_intel.db.schemas import CORE_SCHEMA


class DocumentVersion(UUIDPrimaryKeyMixin, Base):
    """Tracks document versions whenever a source document's SHA-256 changes."""

    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "version_number", name="uq_doc_versions_num"),
        UniqueConstraint("document_id", "content_sha256", name="uq_doc_versions_sha256"),
        CheckConstraint("version_number >= 1", name="version_positive"),
        CheckConstraint("byte_size >= 0", name="byte_size_non_negative"),
        CheckConstraint("length(content_sha256) = 64", name="sha256_len"),
        {"schema": CORE_SCHEMA},
    )

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    local_storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    observed_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class DocumentExtraction(UUIDPrimaryKeyMixin, Base):
    """Stores parsed text, tables, status, and metadata for one document."""

    __tablename__ = "document_extractions"
    __table_args__ = (
        CheckConstraint(
            "extraction_status IN ('SUCCEEDED', 'PARTIAL', 'ENCRYPTED', 'OCR_UNAVAILABLE', 'LEGACY_CONVERTER_UNAVAILABLE', 'UNSUPPORTED', 'FAILED')",
            name="extraction_status_valid",
        ),
        {"schema": CORE_SCHEMA},
    )

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    extractor_engine: Mapped[str] = mapped_column(String(64), nullable=False)
    extractor_version: Mapped[str] = mapped_column(String(32), nullable=False, default="0.1.0")
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sheet_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ocr_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    script_detected: Mapped[str] = mapped_column(String(24), nullable=False, default="UNKNOWN")
    extracted_text_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_text_normalized: Mapped[str | None] = mapped_column(Text, nullable=True)
    segments_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONType, nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(40), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class ExtractedRequirement(UUIDPrimaryKeyMixin, Base):
    """Deterministically extracted procurement field preserving page/sheet reference."""

    __tablename__ = "extracted_requirements"
    __table_args__ = (
        Index("ix_extracted_req_doc_cat", "document_id", "category"),
        {"schema": CORE_SCHEMA},
    )

    document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.tender_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    extraction_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CORE_SCHEMA}.document_extractions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sheet_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    matched_text_raw: Mapped[str] = mapped_column(Text, nullable=False)
    extraction_method: Mapped[str] = mapped_column(
        String(32), nullable=False, default="deterministic_regex"
    )
    extracted_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
