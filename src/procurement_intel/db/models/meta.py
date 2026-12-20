"""Operational & lineage ORM models (`meta` schema)."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from procurement_intel.db.base import Base, JSONType, UUIDPrimaryKeyMixin, utc_now
from procurement_intel.db.schemas import META_SCHEMA


class IngestionRun(UUIDPrimaryKeyMixin, Base):
    """Entity 10: Audit record for every ingestion/load run."""

    __tablename__ = "ingestion_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('RUNNING', 'SUCCEEDED', 'PARTIAL', 'FAILED', 'FAILED_DQ')",
            name="status_valid",
        ),
        CheckConstraint(
            "run_type IN ('daily', 'backfill', 'reprocess', 'synthetic_test', 'manual')",
            name="run_type_valid",
        ),
        Index("ix_ingestion_runs_source_started", "source_system", "started_at_utc"),
        {"schema": META_SCHEMA},
    )

    run_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="RUNNING")

    window_start_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    window_end_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    started_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    finished_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    records_fetched: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_staged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_unchanged: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    error_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    parser_version: Mapped[str] = mapped_column(String(32), nullable=False, default="0.1.0")

    raw_artifacts: Mapped[list[RawArtifact]] = relationship(back_populates="run")
    failed_records: Mapped[list[FailedIngestionRecord]] = relationship(back_populates="run")


class RawArtifact(UUIDPrimaryKeyMixin, Base):
    """Lineage companion: immutable manifest of archived raw payloads on disk."""

    __tablename__ = "raw_artifacts"
    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "entity_type",
            "content_sha256",
            name="uq_raw_artifacts_source_entity_hash",
        ),
        CheckConstraint("byte_size >= 0", name="byte_size_non_negative"),
        CheckConstraint("length(content_sha256) = 64", name="sha256_len"),
        {"schema": META_SCHEMA},
    )

    run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.ingestion_runs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_system: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_natural_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    fetched_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    encoding_detected: Mapped[str] = mapped_column(String(32), nullable=False, default="utf-8")

    run: Mapped[IngestionRun] = relationship(back_populates="raw_artifacts")


class IngestionCheckpoint(Base):
    """Entity 11: Incremental ingestion checkpoint / watermark per source & entity."""

    __tablename__ = "ingestion_checkpoints"
    __table_args__ = {"schema": META_SCHEMA}

    source_system: Mapped[str] = mapped_column(String(64), primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(64), primary_key=True)

    last_successful_cursor: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_successful_source_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_successful_published_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_run_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.ingestion_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class FailedIngestionRecord(Base):
    """Entity 12: Dead-letter quarantine table for malformed or failed records."""

    __tablename__ = "failed_ingestion_records"
    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN', 'RETRIED', 'RESOLVED', 'IGNORED')",
            name="status_valid",
        ),
        CheckConstraint("retry_count >= 0", name="retry_count_non_negative"),
        Index("ix_failed_records_source_status", "source_system", "status"),
        {"schema": META_SCHEMA},
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.ingestion_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    raw_artifact_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.raw_artifacts.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_natural_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    error_class: Mapped[str] = mapped_column(String(128), nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)

    status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    resolved_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    run: Mapped[IngestionRun] = relationship(back_populates="failed_records")
