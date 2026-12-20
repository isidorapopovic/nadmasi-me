"""Serbian PIB (ISO 7064 Mod 11,10) / MB validation and safe identity resolution."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from procurement_intel.db.models.core import Company

_DIGITS_9_RE = re.compile(r"^\d{9}$")
_DIGITS_8_RE = re.compile(r"^\d{8}$")

MatchMethod = Literal["VALIDATED_PIB", "VALIDATED_MB", "SOURCE_NATURAL_ID", "NO_MATCH"]


def validate_pib(pib: str | None) -> bool:
    """Validate a 9-digit Serbian PIB using ISO 7064 Mod 11,10 check digit."""
    if not pib:
        return False
    cleaned = pib.strip()
    if not _DIGITS_9_RE.match(cleaned):
        return False
    digits = [int(ch) for ch in cleaned]
    remainder = 10
    for d in digits[:8]:
        total = (d + remainder) % 10
        if total == 0:
            total = 10
        remainder = (total * 2) % 11
    check = (11 - remainder) % 10
    return digits[8] == check


def validate_mb(mb: str | None) -> bool:
    """Validate an 8-digit Serbian APR Matični broj (format check)."""
    if not mb:
        return False
    return bool(_DIGITS_8_RE.match(mb.strip()))


@dataclass(frozen=True)
class IdentityMatch:
    """Outcome of safe company identity resolution (never merges by name alone)."""

    company: Company | None
    match_method: MatchMethod
    is_ambiguous: bool = False
    warning: str | None = None


def resolve_company_identity(
    candidates: list[Company],
    *,
    source_system: str,
    source_natural_id: str,
    country_code: str = "RS",
    pib: str | None = None,
    mb: str | None = None,
) -> IdentityMatch:
    """Resolve an existing Company safely using validated identifiers only.

    Guarantees:
    - Never merges two entities solely because `legal_name_raw` matches.
    - Never auto-merges on invalid domestic PIBs.
    - Flags ambiguous multi-matches instead of guessing.
    """
    cc = country_code.strip().upper()
    if cc == "RS" and pib:
        if validate_pib(pib):
            matches = [c for c in candidates if c.country_code == "RS" and c.pib == pib.strip()]
            if len(matches) == 1:
                return IdentityMatch(company=matches[0], match_method="VALIDATED_PIB")
            if len(matches) > 1:
                return IdentityMatch(
                    company=None,
                    match_method="VALIDATED_PIB",
                    is_ambiguous=True,
                    warning=f"Multiple companies share validated PIB {pib!r}",
                )
        else:
            warning = f"Invalid Serbian PIB check digit for {pib!r}; refusing PIB merge"
            nat_matches = [
                c
                for c in candidates
                if c.source_system == source_system and c.source_natural_id == source_natural_id
            ]
            if len(nat_matches) == 1:
                return IdentityMatch(
                    company=nat_matches[0], match_method="SOURCE_NATURAL_ID", warning=warning
                )
            return IdentityMatch(company=None, match_method="NO_MATCH", warning=warning)

    if cc == "RS" and mb and validate_mb(mb):
        matches = [c for c in candidates if c.country_code == "RS" and c.mb == mb.strip()]
        if len(matches) == 1:
            return IdentityMatch(company=matches[0], match_method="VALIDATED_MB")
        if len(matches) > 1:
            return IdentityMatch(
                company=None,
                match_method="VALIDATED_MB",
                is_ambiguous=True,
                warning=f"Multiple companies share MB {mb!r}",
            )

    nat_matches = [
        c
        for c in candidates
        if c.source_system == source_system and c.source_natural_id == source_natural_id
    ]
    if len(nat_matches) == 1:
        return IdentityMatch(company=nat_matches[0], match_method="SOURCE_NATURAL_ID")
    return IdentityMatch(company=None, match_method="NO_MATCH")
