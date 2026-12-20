"""Configurable SQLAlchemy 2.0 engine and transactional session factory."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from procurement_intel.db.schemas import SQLITE_SCHEMA_TRANSLATE_MAP


def build_engine(database_url: str, *, echo: bool = False) -> Engine:
    """Create a configured SQLAlchemy 2.0 engine for PostgreSQL or SQLite test DB."""
    is_sqlite = database_url.startswith("sqlite://")
    kwargs: dict[str, Any] = {
        "echo": echo,
        "future": True,
        "pool_pre_ping": not is_sqlite,
    }
    engine = create_engine(database_url, **kwargs)

    if is_sqlite:
        engine = engine.execution_options(schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP)

        @event.listens_for(engine, "connect")
        def _set_sqlite_fk(dbapi_conn: Any, _connection_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    else:

        @event.listens_for(engine, "connect")
        def _set_postgres_utc(dbapi_conn: Any, _connection_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("SET TIME ZONE 'UTC'")
            cursor.close()

    return engine


class DatabaseSessionManager:
    """Manages SQLAlchemy engine lifecycle and explicit transactional sessions."""

    def __init__(self, database_url: str, *, echo: bool = False) -> None:
        self._database_url = database_url
        self._engine = build_engine(database_url, echo=echo)
        self._session_factory = sessionmaker(
            bind=self._engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )

    @property
    def engine(self) -> Engine:
        return self._engine

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Yield a transactional Session; commit on exit or rollback on exception."""
        db_session = self._session_factory()
        try:
            yield db_session
            db_session.commit()
        except Exception:
            db_session.rollback()
            raise
        finally:
            db_session.close()

    def ping(self) -> bool:
        """Verify live database connectivity."""
        with self._engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar_one()
            return bool(result == 1)

    def dispose(self) -> None:
        self._engine.dispose()
