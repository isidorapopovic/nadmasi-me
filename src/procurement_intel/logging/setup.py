"""Structured JSON logging with mandatory secret redaction (Constitution §5 & §8)."""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

_DSN_PASSWORD_RE = re.compile(r"(?P<prefix>://[^:/\s]+:)(?P<secret>[^@\s]+)(?P<suffix>@)")
_KV_SECRET_RE = re.compile(
    r"(?i)(?P<key>(?:password|passwd|pwd|secret|token|api[_-]?key|authorization)\s*[=:]\s*)"
    r"(?P<val>'[^']*'|\"[^\"]*\"|[^\s,;]+)"
)

_CONTEXT_FIELDS = (
    "run_id",
    "source_system",
    "entity_type",
    "phase",
    "duration_ms",
    "error_class",
    "record_id",
)


def redact_secrets(text: str) -> str:
    """Mask passwords in DSNs and common key/value secret patterns."""
    sanitized = _DSN_PASSWORD_RE.sub(r"\g<prefix>***REDACTED***\g<suffix>", text)
    sanitized = _KV_SECRET_RE.sub(r"\g<key>***REDACTED***", sanitized)
    return sanitized


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line UTF-8 JSON with UTC timestamps."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp_utc": datetime.now(tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        for field_name in _CONTEXT_FIELDS:
            value = getattr(record, field_name, None)
            if value is not None:
                payload[field_name] = redact_secrets(str(value))

        if record.exc_info:
            payload["exception"] = redact_secrets(self.formatException(record.exc_info))

        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(level: str = "INFO", *, json_output: bool = True) -> None:
    """Configure root logger for structured JSON output to stderr/stdout."""
    root = logging.getLogger()
    root.setLevel(level.upper())

    for handler in list(root.handlers):
        root.removeHandler(handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    if json_output:
        stream_handler.setFormatter(JsonLogFormatter())
    else:
        stream_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
    root.addHandler(stream_handler)


def get_logger(name: str, **context: Any) -> logging.LoggerAdapter[logging.Logger]:
    """Return a LoggerAdapter carrying optional structured context fields."""
    base = logging.getLogger(name)
    return logging.LoggerAdapter(base, extra=context)
