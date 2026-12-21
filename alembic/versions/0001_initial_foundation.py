"""Initial Phase 1 data foundation schema (12 entities + raw_artifacts).

Revision ID: 0001_initial_foundation
Revises:
Create Date: 2026-12-20 23:35:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

from procurement_intel.db import Base
from procurement_intel.db import models as _models  # noqa: F401
from procurement_intel.db.schemas import ALL_SCHEMAS, SQLITE_SCHEMA_TRANSLATE_MAP

revision: str = "0001_initial_foundation"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    if is_pg:
        op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
        op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        for schema in ALL_SCHEMAS:
            op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        Base.metadata.create_all(bind=bind, checkfirst=True)
        op.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_ingestor') THEN
                    GRANT USAGE ON SCHEMA meta, stg, core, mart TO proc_ingestor;
                    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA meta, stg, core, mart TO proc_ingestor;
                    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA meta, stg, core, mart TO proc_ingestor;
                END IF;
                IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_api_ro') THEN
                    REVOKE ALL ON SCHEMA meta, stg FROM proc_api_ro;
                    GRANT USAGE ON SCHEMA core, mart TO proc_api_ro;
                    GRANT SELECT ON ALL TABLES IN SCHEMA core, mart TO proc_api_ro;
                END IF;
            END
            $$;
            """
        )
    else:
        translated = bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
        Base.metadata.create_all(bind=translated, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    if is_pg:
        Base.metadata.drop_all(bind=bind, checkfirst=True)
    else:
        translated = bind.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)
        Base.metadata.drop_all(bind=translated, checkfirst=True)
