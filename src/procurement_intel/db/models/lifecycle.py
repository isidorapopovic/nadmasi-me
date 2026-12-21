"""Phase 11 ORM models: lifecycle events, entity resolution review queue, and DQ reports."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from procurement_intel.db.base import Base, UUIDPrimaryKeyMixin, utc_now
from procurement_intel.db.schemas import CORE_SCHEMA, META_SCHEMA


class ProcurementLifecycleEvent(UUIDPrimaryKeyMixin, Base):
    """Observed canonical procurement lifecycle event (`P11-T05`)."""

    __tablename__ = "procurement_lifecycle_events"
    __table_args__ = (
        UniqueConstraint("event_sha256", name="uq_lifecycle_events_sha256"),
        CheckConstraint(
            "stage IN ('PLANNING','PUBLISHED','AMENDED','SUBMISSION_CLOSED','EVALUATION',"
            "'AWARDED','CONTRACT_SIGNED','CONTRACT_AMENDED','COMPLETED','CANCELLED')",
            name="ck_lifecycle_stage_valid",
        ),
        Index("ix_lifecycle_events_tender_stage", "tender_id", "stage"),
        {"schema": CORE_SCHEMA},
    )

    tender_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.tenders.id", ondelete="CASCADE"), nullable=False
    )
    stage: Mapped[str] = mapped_column(String(32), nullable=False)
    event_date_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    source_evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    event_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    recorded_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class EntityResolutionCandidate(UUIDPrimaryKeyMixin, Base):
    """Manual review queue for ambiguous cross-source company matches (`P11-T04`)."""

    __tablename__ = "entity_resolution_candidates"
    __table_args__ = (
        UniqueConstraint(
            "left_company_id",
            "right_company_id",
            name="uq_er_candidates_pair",
        ),
        CheckConstraint(
            "status IN ('PENDING_REVIEW','APPROVED_MERGE','REJECTED')",
            name="ck_er_candidate_status",
        ),
        Index("ix_er_candidates_status", "status"),
        {"schema": CORE_SCHEMA},
    )

    left_company_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="CASCADE"), nullable=False
    )
    right_company_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{CORE_SCHEMA}.companies.id", ondelete="CASCADE"), nullable=False
    )
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING_REVIEW")
    reviewed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reviewed_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class DataQualityReport(UUIDPrimaryKeyMixin, Base):
    """Persistent automated data quality execution report (`P11-T06`)."""

    __tablename__ = "data_quality_reports"
    __table_args__ = (
        Index("ix_dq_reports_source_created", "source_system", "created_at_utc"),
        {"schema": META_SCHEMA},
    )

    run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(f"{META_SCHEMA}.ingestion_runs.id", ondelete="SET NULL"), nullable=True
    )
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    total_records_checked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    passed_checks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_checks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
