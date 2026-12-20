"""Phase 4 enrichment tables: offer_bidders, contract_amendments, field_provenance.

Revision ID: 0002_enrichment_tables
Revises: 0001_initial_foundation
Create Date: 2026-12-21 00:05:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

from procurement_intel.db.models.enrichment import (
    ContractAmendment,
    FieldProvenance,
    OfferBidder,
)
from procurement_intel.db.schemas import SQLITE_SCHEMA_TRANSLATE_MAP

revision: str = "0002_enrichment_tables"
down_revision: str | None = "0001_initial_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = [OfferBidder.__table__, ContractAmendment.__table__, FieldProvenance.__table__]


def upgrade() -> None:
    bind = op.get_bind()
    target = (
        bind
        if bind.dialect.name == "postgresql"
        else bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
    )
    for table in _TABLES:
        table.create(bind=target, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    target = (
        bind
        if bind.dialect.name == "postgresql"
        else bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
    )
    for table in reversed(_TABLES):
        table.drop(bind=target, checkfirst=True)
