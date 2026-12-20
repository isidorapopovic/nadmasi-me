"""Unit tests for structured JSON logging and secret redaction."""

from __future__ import annotations

import json
import logging

import pytest

from procurement_intel.logging.setup import JsonLogFormatter, redact_secrets


@pytest.mark.unit
def test_redact_secrets_masks_dsn_and_kv_pairs() -> None:
    raw = (
        "Connecting to postgresql+psycopg://proc_ingestor:SuperSecret99@127.0.0.1:5432/db "
        "with api_key=my_secret_token password=abc123"
    )
    masked = redact_secrets(raw)
    assert "SuperSecret99" not in masked
    assert "my_secret_token" not in masked
    assert "abc123" not in masked
    assert "***REDACTED***" in masked


@pytest.mark.unit
def test_json_formatter_emits_valid_json_with_utc_and_context() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="procurement_intel.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Connected to postgresql://u:TopSecret!@localhost/db",
        args=(),
        exc_info=None,
    )
    record.run_id = "run-123"
    record.source_system = "synthetic_test"

    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["run_id"] == "run-123"
    assert parsed["source_system"] == "synthetic_test"
    assert "TopSecret!" not in parsed["message"]
    assert parsed["timestamp_utc"].endswith("+00:00")
