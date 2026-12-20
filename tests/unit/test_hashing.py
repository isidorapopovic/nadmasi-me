"""Unit tests for canonical SHA-256 hashing."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from procurement_intel.hashing import sha256_bytes, sha256_payload


@pytest.mark.unit
def test_sha256_payload_is_key_order_independent() -> None:
    p1 = {"b": "Београд", "a": Decimal("100.5"), "t": datetime(2026, 1, 1, 12, 0, tzinfo=UTC)}
    p2 = {"t": datetime(2026, 1, 1, 12, 0, tzinfo=UTC), "a": Decimal("100.50"), "b": "Београд"}
    assert sha256_payload(p1) == sha256_payload(p2)
    assert len(sha256_payload(p1)) == 64


@pytest.mark.unit
def test_sha256_bytes_changes_on_single_byte_diff() -> None:
    assert sha256_bytes(b"hello") != sha256_bytes(b"hellO")
