"""FastAPI dependency injection providing read-only DB sessions."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from procurement_intel.db import DatabaseSessionManager


def get_db(request: Request) -> Iterator[Session]:
    """Yield a database session from the app-scoped session manager."""
    manager: DatabaseSessionManager = request.app.state.db_manager
    with manager.session() as session:
        yield session
