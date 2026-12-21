"""Phase 009c — Serbian ZZPL-aware PII redactor (preserves public business PIB/MB)."""

from __future__ import annotations

import re
from dataclasses import dataclass

# 13-digit Serbian JMBG (DDMMYYYRRBBBK)
_JMBG_RE = re.compile(r"\b(0[1-9]|[12]\d|3[01])(0[1-9]|1[0-2])\d{9}\b")
# Personal email addresses (preserve official institutional/procurement mailboxes optionally, redact personal)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# Serbian phone numbers (+381 6x..., 06x/..., 011/...)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+381|00381|0)\s*(?:6\d|1\d|2\d|3\d)[\s/-]?\d{3}[\s/-]?\d{3,4}(?!\d)")
# Serbian bank account (tekući račun: 3 digits - 13 digits - 2 digits) or IBAN RS35...
_BANK_ACCOUNT_RE = re.compile(r"\b(?:RS35\s?\d{18}|\d{3}-\d{13}-\d{2})\b")


@dataclass(frozen=True)
class RedactionResult:
    redacted_text: str
    counts: dict[str, int]

    @property
    def total_redacted(self) -> int:
        return sum(self.counts.values())


def redact_serbian_pii(text: str) -> RedactionResult:
    """Redact protected Serbian personal identifiers while keeping public 9-digit PIB & 8-digit MB."""
    counts = {"jmbg": 0, "email": 0, "phone": 0, "bank_account": 0}
    out = text

    def _sub(pattern: re.Pattern[str], label: str, key: str, value: str) -> str:
        def _repl(_m: re.Match[str]) -> str:
            counts[key] += 1
            return label

        return pattern.sub(_repl, value)

    out = _sub(_JMBG_RE, "[REDACTED_JMBG]", "jmbg", out)
    out = _sub(_BANK_ACCOUNT_RE, "[REDACTED_BANK_ACCOUNT]", "bank_account", out)
    out = _sub(_EMAIL_RE, "[REDACTED_EMAIL]", "email", out)
    out = _sub(_PHONE_RE, "[REDACTED_PHONE]", "phone", out)
    return RedactionResult(redacted_text=out, counts=counts)
