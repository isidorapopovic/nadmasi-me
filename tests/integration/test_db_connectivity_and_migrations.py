"""Integration tests for DB connectivity and reversible Alembic migrations."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect, text

from alembic import command
from procurement_intel.db import DatabaseSessionManager

EXPECTED_TABLES = {
    "ingestion_runs",
    "raw_artifacts",
    "ingestion_checkpoints",
    "failed_ingestion_records",
    "companies",
    "tenders",
    "tender_versions",
    "tender_notices",
    "tender_lots",
    "tender_documents",
    "tender_bids",
    "tender_awards",
    "contracts",
}


@pytest.mark.integration
def test_database_connectivity_ping(db_manager: DatabaseSessionManager) -> None:
    assert db_manager.ping() is True


@pytest.mark.integration
def test_alembic_upgrade_downgrade_upgrade_round_trip(tmp_path: Path) -> None:
    db_path = tmp_path / "alembic_roundtrip.db"
    url = f"sqlite:///{db_path.as_posix()}"
    cfg = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url)

    command.upgrade(cfg, "head")
    manager = DatabaseSessionManager(url)
    try:
        tables_up = set(inspect(manager.engine).get_table_names())
        assert EXPECTED_TABLES.issubset(tables_up)
    finally:
        manager.dispose()

    command.downgrade(cfg, "base")
    manager = DatabaseSessionManager(url)
    try:
        tables_down = set(inspect(manager.engine).get_table_names())
        assert EXPECTED_TABLES.isdisjoint(tables_down)
    finally:
        manager.dispose()

    command.upgrade(cfg, "head")
    manager = DatabaseSessionManager(url)
    try:
        tables_reup = set(inspect(manager.engine).get_table_names())
        assert EXPECTED_TABLES.issubset(tables_reup)
        with manager.engine.connect() as conn:
            assert conn.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        manager.dispose()
