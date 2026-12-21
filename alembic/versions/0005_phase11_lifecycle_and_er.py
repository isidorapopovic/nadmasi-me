"""Phase 11 non-destructive migration: lifecycle events, ER review queue, DQ reports.

Revision ID: 0005_phase11_lifecycle_and_er
Revises: 0004_phase9_intelligence
Create Date: 2026-12-21 20:30:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

from procurement_intel.db.models.lifecycle import (
    DataQualityReport,
    EntityResolutionCandidate,
    ProcurementLifecycleEvent,
)
from procurement_intel.db.schemas import SQLITE_SCHEMA_TRANSLATE_MAP

revision: str = "0005_phase11_lifecycle_and_er"
down_revision: str | None = "0004_phase9_intelligence"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_TABLES = [
    ProcurementLifecycleEvent.__table__,
    EntityResolutionCandidate.__table__,
    DataQualityReport.__table__,
]


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    if is_pg:
        for table in _NEW_TABLES:
            table.create(bind=bind, checkfirst=True)
        op.execute(
            """
            CREATE OR REPLACE FUNCTION mart.refresh_all_marts()
            RETURNS void
            LANGUAGE plpgsql
            SECURITY DEFINER
            AS $$
            BEGIN
                REFRESH MATERIALIZED VIEW mart.mv_procurement_trends;
                REFRESH MATERIALIZED VIEW mart.mv_cpv_competition;
                REFRESH MATERIALIZED VIEW mart.mv_buyer_intelligence;
                REFRESH MATERIALIZED VIEW mart.mv_supplier_intelligence;
            END;
            $$;
            """
        )
        op.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_ingestor') THEN
                    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA core, meta TO proc_ingestor;
                    GRANT EXECUTE ON FUNCTION mart.refresh_all_marts() TO proc_ingestor;
                END IF;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_api_ro') THEN
                    GRANT SELECT ON ALL TABLES IN SCHEMA core, mart TO proc_api_ro;
                END IF;
            END
            $$;
            """
        )
    else:
        translated = bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
        for table in _NEW_TABLES:
            table.create(bind=translated, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    if is_pg:
        for table in reversed(_NEW_TABLES):
            table.drop(bind=bind, checkfirst=True)
    else:
        translated = bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
        for table in reversed(_NEW_TABLES):
            table.drop(bind=translated, checkfirst=True)
