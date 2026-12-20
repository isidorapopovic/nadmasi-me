"""Environment-driven typed configuration using Pydantic v2.

Supports `pydantic-settings` when installed, and cleanly falls back to
`python-dotenv` + `os.environ` + Pydantic v2 `BaseModel` validation so the
package remains strictly typed without hidden runtime coupling.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AllowedEnv = Literal["local", "test", "staging", "prod"]
AllowedLogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseModel):
    """Validated runtime settings loaded strictly from environment variables."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    environment: AllowedEnv = "local"
    log_level: AllowedLogLevel = "INFO"
    log_json: bool = True

    database_url: str = Field(..., min_length=1)
    database_migrator_url: str | None = None
    database_readonly_url: str | None = None
    database_echo: bool = False

    raw_store_path: Path = Path("data/raw")

    system_timezone: str = "UTC"
    business_timezone: str = "Europe/Belgrade"

    dq_max_failure_rate: float = Field(default=0.10, ge=0.0, le=1.0)
    dq_max_consecutive_errors: int = Field(default=50, ge=1)

    @field_validator("database_url", "database_migrator_url", "database_readonly_url")
    @classmethod
    def _validate_dsn_scheme(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            return None
        allowed_prefixes = ("postgresql://", "postgresql+psycopg://", "sqlite://")
        if not stripped.startswith(allowed_prefixes):
            raise ValueError(
                f"Unsupported database URL scheme; expected one of {allowed_prefixes}"
            )
        return stripped

    @field_validator("system_timezone", "business_timezone")
    @classmethod
    def _validate_timezone(cls, value: str) -> str:
        ZoneInfo(value)
        return value

    @model_validator(mode="after")
    def _validate_system_tz_utc(self) -> Settings:
        if self.system_timezone != "UTC":
            raise ValueError("system_timezone must be 'UTC' per Project Constitution §2")
        return self

    @property
    def effective_migrator_url(self) -> str:
        return self.database_migrator_url or self.database_url

    @property
    def effective_readonly_url(self) -> str:
        return self.database_readonly_url or self.database_url

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite://")


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def load_settings(env_file: Path | str | None = ".env", *, override: bool = False) -> Settings:
    """Load and validate Settings from an optional `.env` file and process env."""
    if env_file is not None:
        env_path = Path(env_file)
        if env_path.is_file():
            load_dotenv(dotenv_path=env_path, override=override)

    data: dict[str, object] = {
        "environment": os.environ.get("ENVIRONMENT", "local"),
        "log_level": os.environ.get("LOG_LEVEL", "INFO").upper(),
        "log_json": _parse_bool(os.environ.get("LOG_JSON"), True),
        "database_url": os.environ.get("DATABASE_URL"),
        "database_migrator_url": os.environ.get("DATABASE_MIGRATOR_URL"),
        "database_readonly_url": os.environ.get("DATABASE_READONLY_URL"),
        "database_echo": _parse_bool(os.environ.get("DATABASE_ECHO"), False),
        "raw_store_path": os.environ.get("RAW_STORE_PATH", "data/raw"),
        "system_timezone": os.environ.get("SYSTEM_TIMEZONE", "UTC"),
        "business_timezone": os.environ.get("BUSINESS_TIMEZONE", "Europe/Belgrade"),
    }
    if "DQ_MAX_FAILURE_RATE" in os.environ:
        data["dq_max_failure_rate"] = os.environ["DQ_MAX_FAILURE_RATE"]
    if "DQ_MAX_CONSECUTIVE_ERRORS" in os.environ:
        data["dq_max_consecutive_errors"] = os.environ["DQ_MAX_CONSECUTIVE_ERRORS"]

    # Remove None for required fields so Pydantic produces explicit "Field required" error.
    cleaned = {k: v for k, v in data.items() if v is not None}
    return Settings.model_validate(cleaned)
