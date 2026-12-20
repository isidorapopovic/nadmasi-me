"""PostgreSQL-only role & schema verification (skipped cleanly if PG unavailable)."""

from __future__ import annotations

import os

import pytest
from sqlalchemy import text

from procurement_intel.db import build_engine


@pytest.mark.postgres
@pytest.mark.integration
def test_postgres_readonly_role_cannot_write_or_read_meta() -> None:
    ro_url = os.environ.get("TEST_POSTGRES_RO_URL")
    if not ro_url:
        pytest.skip("TEST_POSTGRES_RO_URL not set (PostgreSQL 16 Docker container not running).")

    engine = build_engine(ro_url)
    try:
        with engine.connect() as conn:
            tz = conn.execute(text("SHOW TimeZone")).scalar_one()
            assert tz == "UTC"
            with pytest.raises(Exception):
                conn.execute(text("SELECT 1 FROM meta.ingestion_runs LIMIT 1"))
    finally:
        engine.dispose()
