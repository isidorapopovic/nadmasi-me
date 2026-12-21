"""Phase 6/9 shared mart materialized views and Phase 9b chunk/alert tables.

Revision ID: 0004_phase9_intelligence
Revises: 0003_document_extractions
Create Date: 2026-12-21 17:10:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

from procurement_intel.db.models.intelligence import (
    AlertSubscription,
    AmendmentEvent,
    DocumentChunk,
)
from procurement_intel.db.schemas import SQLITE_SCHEMA_TRANSLATE_MAP

revision: str = "0004_phase9_intelligence"
down_revision: str | None = "0003_document_extractions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_TABLES = [
    DocumentChunk.__table__,
    AlertSubscription.__table__,
    AmendmentEvent.__table__,
]

_MART_VIEWS_UP = [
    """
    CREATE MATERIALIZED VIEW IF NOT EXISTS mart.mv_procurement_trends AS
    SELECT
        COALESCE(EXTRACT(YEAR FROM t.published_date_local)::int, 0) AS pub_year,
        t.currency,
        COALESCE(t.status_code, 'UNKNOWN') AS status_code,
        COUNT(*)::bigint AS tender_count,
        COALESCE(SUM(t.estimated_value), 0)::numeric(18, 2) AS total_estimated_value
    FROM core.tenders t
    GROUP BY 1, 2, 3
    WITH DATA
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_procurement_trends
        ON mart.mv_procurement_trends (pub_year, currency, status_code)
    """,
    """
    CREATE MATERIALIZED VIEW IF NOT EXISTS mart.mv_cpv_competition AS
    SELECT
        COALESCE(LEFT(t.primary_cpv_code, 8), 'UNKNOWN') AS cpv_code,
        COALESCE(EXTRACT(YEAR FROM t.published_date_local)::int, 0) AS pub_year,
        t.currency,
        COUNT(DISTINCT t.id)::bigint AS tender_count,
        COUNT(DISTINCT CASE WHEN UPPER(COALESCE(t.status_code, '')) = 'CANCELLED' THEN t.id END)::bigint AS cancelled_count,
        COALESCE(SUM(t.estimated_value), 0)::numeric(18, 2) AS total_estimated_value
    FROM core.tenders t
    GROUP BY 1, 2, 3
    WITH DATA
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_cpv_competition
        ON mart.mv_cpv_competition (cpv_code, pub_year, currency)
    """,
    """
    CREATE MATERIALIZED VIEW IF NOT EXISTS mart.mv_buyer_intelligence AS
    SELECT
        c.id AS buyer_company_id,
        c.pib,
        c.legal_name_raw,
        COALESCE(t.currency, 'RSD') AS currency,
        COUNT(DISTINCT t.id)::bigint AS tender_count,
        COALESCE(SUM(t.estimated_value), 0)::numeric(18, 2) AS total_estimated_value
    FROM core.companies c
    LEFT JOIN core.tenders t ON t.contracting_authority_id = c.id
    WHERE c.is_contracting_authority = TRUE
    GROUP BY c.id, c.pib, c.legal_name_raw, COALESCE(t.currency, 'RSD')
    WITH DATA
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_buyer_intelligence
        ON mart.mv_buyer_intelligence (buyer_company_id, currency)
    """,
    """
    CREATE MATERIALIZED VIEW IF NOT EXISTS mart.mv_supplier_intelligence AS
    SELECT
        c.id AS supplier_company_id,
        c.pib,
        c.legal_name_raw,
        COALESCE(ct.currency, 'RSD') AS currency,
        COUNT(DISTINCT ct.id)::bigint AS contract_count,
        COALESCE(SUM(ct.final_contract_value), 0)::numeric(18, 2) AS total_contract_value
    FROM core.companies c
    LEFT JOIN core.contracts ct ON ct.supplier_company_id = c.id
    WHERE c.is_economic_operator = TRUE
    GROUP BY c.id, c.pib, c.legal_name_raw, COALESCE(ct.currency, 'RSD')
    WITH DATA
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS uq_mv_supplier_intelligence
        ON mart.mv_supplier_intelligence (supplier_company_id, currency)
    """,
]

_MART_VIEWS_DOWN = [
    "DROP MATERIALIZED VIEW IF EXISTS mart.mv_supplier_intelligence",
    "DROP MATERIALIZED VIEW IF EXISTS mart.mv_buyer_intelligence",
    "DROP MATERIALIZED VIEW IF EXISTS mart.mv_cpv_competition",
    "DROP MATERIALIZED VIEW IF EXISTS mart.mv_procurement_trends",
]


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    if is_pg:
        for table in _NEW_TABLES:
            table.create(bind=bind, checkfirst=True)
        for sql in _MART_VIEWS_UP:
            op.execute(sql)
        op.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_ingestor') THEN
                    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA core TO proc_ingestor;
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
        for sql in _MART_VIEWS_DOWN:
            op.execute(sql)
        for table in reversed(_NEW_TABLES):
            table.drop(bind=bind, checkfirst=True)
    else:
        translated = bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
        for table in reversed(_NEW_TABLES):
            table.drop(bind=translated, checkfirst=True)
