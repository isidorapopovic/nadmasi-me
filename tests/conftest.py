"""Shared pytest fixtures for Phase 1 unit and integration tests."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy.orm import Session

from alembic import command
from procurement_intel.db import DatabaseSessionManager
from procurement_intel.storage import LocalRawArtifactStore

SYNTHETIC_BUNDLE_PATH = (
    Path(__file__).parent / "fixtures" / "synthetic" / "synthetic_procurement_bundle.json"
)


@pytest.fixture(scope="session")
def test_database_url(tmp_path_factory: pytest.TempPathFactory) -> str:
    """Use TEST_DATABASE_URL (PostgreSQL) when set; else isolated temp SQLite DB."""
    env_url = os.environ.get("TEST_DATABASE_URL")
    if env_url:
        return env_url
    db_file = tmp_path_factory.mktemp("pg_fallback_sqlite") / "phase1_test.db"
    return f"sqlite:///{db_file.as_posix()}"


@pytest.fixture(scope="session")
def migrated_database_url(test_database_url: str) -> Iterator[str]:
    """Run Alembic upgrade head once per session for repository/constraint tests."""
    alembic_cfg = Config(str(Path(__file__).parent.parent / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_database_url)
    command.upgrade(alembic_cfg, "head")
    yield test_database_url


@pytest.fixture()
def db_manager(migrated_database_url: str) -> Iterator[DatabaseSessionManager]:
    manager = DatabaseSessionManager(migrated_database_url)
    yield manager
    manager.dispose()


@pytest.fixture()
def db_session(db_manager: DatabaseSessionManager) -> Iterator[Session]:
    """Yield an isolated session that rolls back after every test."""
    conn = db_manager.engine.connect()
    trans = conn.begin()
    session = Session(bind=conn, autoflush=False, expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        if trans.is_active:
            trans.rollback()
        conn.close()


@pytest.fixture()
def raw_store(tmp_path: Path, db_session: Session) -> LocalRawArtifactStore:
    return LocalRawArtifactStore(tmp_path / "raw", session_getter=lambda: db_session)


@pytest.fixture()
def synthetic_bundle_bytes() -> bytes:
    return SYNTHETIC_BUNDLE_PATH.read_bytes()
