"""SQLAlchemy 2.0 declarative base, naming conventions, and shared mixins."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, MetaData, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from procurement_intel.db.schemas import META_SCHEMA

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Portable JSON type: JSONB on PostgreSQL 16+, JSON on SQLite isolated tests.
JSONType: Any = JSON().with_variant(JSONB(), "postgresql")


def utc_now() -> datetime:
    """Return timezone-aware current UTC timestamp."""
    return datetime.now(tz=UTC)


class Base(DeclarativeBase):
    """Shared declarative base with explicit constraint naming conventions."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UUIDPrimaryKeyMixin:
    """UUID primary key generated client-side (works identically on PG & SQLite)."""

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)


class LineageMixin:
    """Mandatory lineage & provenance columns on every core lifecycle entity."""

    source_system: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_natural_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    last_run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.ingestion_runs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    raw_artifact_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{META_SCHEMA}.raw_artifacts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    first_seen_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    last_seen_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
