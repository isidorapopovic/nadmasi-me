"""Phase 5 document extraction tables: document_versions, document_extractions, extracted_requirements.

Revision ID: 0003_document_extractions
Revises: 0002_enrichment_tables
Create Date: 2026-12-21 00:08:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

from procurement_intel.db.models.documents import (
    DocumentExtraction,
    DocumentVersion,
    ExtractedRequirement,
)
from procurement_intel.db.schemas import SQLITE_SCHEMA_TRANSLATE_MAP

revision: str = "0003_document_extractions"
down_revision: str | None = "0002_enrichment_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TABLES = [
    DocumentVersion.__table__,
    DocumentExtraction.__table__,
    ExtractedRequirement.__table__,
]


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
