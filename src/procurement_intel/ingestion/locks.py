"""Concurrent execution protection using PG advisory locks or local lockfiles."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from procurement_intel.errors import ProcurementIntelError

_DEFAULT_PG_LOCK_KEY = 842_026_001


class ConcurrentExecutionError(ProcurementIntelError):
    """Raised when another ingestion batch already holds the execution lock."""


class ExecutionLock:
    """Context manager preventing overlapping daily ingestion runs."""

    def __init__(
        self,
        *,
        lock_file: Path | str = Path("data/.ingestion.lock"),
        pg_engine: Engine | None = None,
        pg_lock_key: int = _DEFAULT_PG_LOCK_KEY,
    ) -> None:
        self._lock_file = Path(lock_file)
        self._pg_engine = pg_engine
        self._pg_lock_key = pg_lock_key
        self._pg_conn: Any = None
        self._file_acquired = False

    def __enter__(self) -> ExecutionLock:
        if self._pg_engine is not None and self._pg_engine.dialect.name == "postgresql":
            conn = self._pg_engine.connect()
            acquired = bool(
                conn.execute(
                    text("SELECT pg_try_advisory_lock(:k)"),
                    {"k": self._pg_lock_key},
                ).scalar_one()
            )
            if not acquired:
                conn.close()
                raise ConcurrentExecutionError(
                    f"PostgreSQL advisory lock {self._pg_lock_key} is already held"
                )
            self._pg_conn = conn
            return self

        self._lock_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(
                str(self._lock_file),
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            )
        except FileExistsError as exc:
            raise ConcurrentExecutionError(
                f"Ingestion lock already held: {self._lock_file}"
            ) from exc
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(f"pid={os.getpid()}\n")
        self._file_acquired = True
        return self

    def __exit__(self, _exc_type: Any, _exc: Any, _tb: Any) -> None:
        if self._pg_conn is not None:
            try:
                self._pg_conn.execute(
                    text("SELECT pg_advisory_unlock(:k)"),
                    {"k": self._pg_lock_key},
                )
            finally:
                self._pg_conn.close()
                self._pg_conn = None

        if self._file_acquired:
            try:
                self._lock_file.unlink(missing_ok=True)
            finally:
                self._file_acquired = False
