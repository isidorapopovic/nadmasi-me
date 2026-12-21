"""PostgreSQL 16 role, schema, RBAC, and migration verification."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import text

from alembic import command
from procurement_intel.db import DatabaseSessionManager, build_engine


@pytest.mark.postgres
@pytest.mark.integration
def test_postgres_version_timezone_and_schemas() -> None:
    db_url = os.environ.get("TEST_DATABASE_URL")
    if not db_url or not db_url.startswith("postgresql"):
        pytest.skip("TEST_DATABASE_URL (PostgreSQL 16) not set.")

    manager = DatabaseSessionManager(db_url)
    try:
        assert manager.ping() is True
        with manager.engine.connect() as conn:
            ver_num = int(conn.execute(text("SHOW server_version_num")).scalar_one())
            assert 160000 <= ver_num < 170000, f"Expected PostgreSQL 16, got {ver_num}"
            assert conn.execute(text("SHOW TimeZone")).scalar_one() == "UTC"
            schemas = {
                row[0]
                for row in conn.execute(
                    text(
                        "SELECT schema_name FROM information_schema.schemata "
                        "WHERE schema_name IN ('meta', 'stg', 'core', 'mart')"
                    )
                )
            }
            assert schemas == {"meta", "stg", "core", "mart"}
    finally:
        manager.dispose()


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
            # Can SELECT from core
            cnt = conn.execute(text("SELECT count(*) FROM core.tenders")).scalar_one()
            assert cnt >= 0

        # Cannot SELECT from meta
        with engine.connect() as conn:
            with pytest.raises(Exception):
                conn.execute(text("SELECT 1 FROM meta.ingestion_runs LIMIT 1"))

        # Cannot INSERT into core
        with engine.connect() as conn:
            with pytest.raises(Exception):
                conn.execute(
                    text(
                        "INSERT INTO core.companies (id, name_raw, name_normalized, is_buyer, is_supplier) "
                        "VALUES (gen_random_uuid(), 'Blocked', 'blocked', false, false)"
                    )
                )

        # Cannot UPDATE core
        with engine.connect() as conn:
            with pytest.raises(Exception):
                conn.execute(text("UPDATE core.tenders SET title_raw = 'hack' WHERE false"))

        # Cannot DELETE from core
        with engine.connect() as conn:
            with pytest.raises(Exception):
                conn.execute(text("DELETE FROM core.tenders WHERE false"))

        # Cannot execute DDL
        with engine.connect() as conn:
            with pytest.raises(Exception):
                conn.execute(text("CREATE TABLE core.unauthorized_ddl_test (id int)"))
    finally:
        engine.dispose()


@pytest.mark.postgres
@pytest.mark.integration
def test_postgres_alembic_roundtrip_with_migrator_role() -> None:
    migrator_url = os.environ.get("TEST_POSTGRES_MIGRATOR_URL")
    if not migrator_url:
        pytest.skip("TEST_POSTGRES_MIGRATOR_URL not set.")
    db_name = migrator_url.rsplit("/", 1)[-1].split("?")[0]
    if "test" not in db_name.lower():
        pytest.skip(
            f"Refusing destructive downgrade round-trip on non-test database {db_name!r}."
        )

    cfg = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", migrator_url)

    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
