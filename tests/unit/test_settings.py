"""Unit tests for environment configuration validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from procurement_intel.config import Settings, load_settings


@pytest.mark.unit
def test_settings_requires_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        load_settings(env_file=None)


@pytest.mark.unit
def test_settings_accepts_valid_postgres_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:5432/db")
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("BUSINESS_TIMEZONE", "Europe/Belgrade")
    cfg = load_settings(env_file=None)
    assert cfg.environment == "test"
    assert cfg.system_timezone == "UTC"
    assert cfg.business_timezone == "Europe/Belgrade"
    assert not cfg.is_sqlite


@pytest.mark.unit
def test_settings_rejects_non_utc_system_timezone() -> None:
    with pytest.raises(ValidationError, match="UTC"):
        Settings(database_url="sqlite:///:memory:", system_timezone="Europe/Belgrade")


@pytest.mark.unit
def test_settings_rejects_unsupported_dsn_scheme() -> None:
    with pytest.raises(ValidationError, match="Unsupported database URL scheme"):
        Settings(database_url="mysql://user:pass@localhost/db")
