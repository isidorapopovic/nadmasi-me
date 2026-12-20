"""Deterministic SHA-256 hashing helpers for idempotency and content lineage."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID


def _json_default(value: Any) -> str:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, UUID):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def sha256_bytes(data: bytes) -> str:
    """Return lowercase 64-character hex SHA-256 digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(payload: dict[str, Any] | list[Any]) -> bytes:
    """Serialize JSON deterministically (sorted keys, UTF-8, no extra whitespace)."""
    text = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=_json_default,
    )
    return text.encode("utf-8")


def sha256_payload(payload: dict[str, Any] | list[Any]) -> str:
    """Return deterministic SHA-256 hex digest of a JSON-serializable payload."""
    return sha256_bytes(canonical_json_bytes(payload))
