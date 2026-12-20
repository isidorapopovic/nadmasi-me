"""FastAPI security helpers: constant-time admin Bearer auth & safe CORS parsing."""

from __future__ import annotations

import hmac
import os

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

_bearer_scheme = HTTPBearer(auto_error=False)


def parse_cors_origins(raw: str | None = None) -> list[str]:
    """Parse explicit CORS origin allowlist (never defaults to wildcard)."""
    value = raw if raw is not None else os.environ.get("API_CORS_ORIGINS", "")
    return [o.strip() for o in value.split(",") if o.strip() and o.strip() != "*"]


def require_admin_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> str:
    """Protect administrative/operational endpoints with constant-time token check."""
    expected = os.environ.get("ADMIN_API_TOKEN", "").strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin endpoint disabled: ADMIN_API_TOKEN is not configured",
        )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token",
        )
    if not hmac.compare_digest(credentials.credentials.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin credentials",
        )
    return "admin"
