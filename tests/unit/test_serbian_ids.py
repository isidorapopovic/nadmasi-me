"""Unit tests for Serbian PIB (ISO 7064 Mod 11,10), MB, and safe identity resolution."""

from __future__ import annotations

from uuid import uuid4

import pytest

from procurement_intel.db.models.core import Company
from procurement_intel.enrichment import resolve_company_identity, validate_mb, validate_pib
from procurement_intel.hashing import sha256_bytes


def _make_valid_pib(first8: str) -> str:
    rem = 10
    for ch in first8:
        t = (int(ch) + rem) % 10
        if t == 0:
            t = 10
        rem = (t * 2) % 11
    check = (11 - rem) % 10
    return f"{first8}{check}"


@pytest.mark.unit
def test_validate_pib_and_mb() -> None:
    valid_pib = _make_valid_pib("10000001")
    assert validate_pib(valid_pib) is True
    # Flip check digit -> invalid
    bad_last = str((int(valid_pib[-1]) + 1) % 10)
    assert validate_pib(valid_pib[:-1] + bad_last) is False
    assert validate_pib("12345") is False
    assert validate_mb("07000001") is True
    assert validate_mb("7000001") is False


@pytest.mark.unit
def test_identical_names_with_different_pibs_do_not_merge() -> None:
    pib_a = _make_valid_pib("10000001")
    pib_b = _make_valid_pib("10000002")
    c_a = Company(
        id=uuid4(),
        source_system="s",
        source_natural_id="A",
        country_code="RS",
        pib=pib_a,
        legal_name_raw="Delta d.o.o.",
        legal_name_normalized="delta d.o.o.",
        payload_sha256=sha256_bytes(b"a"),
        last_run_id=uuid4(),
    )
    match = resolve_company_identity(
        [c_a],
        source_system="s",
        source_natural_id="B",
        country_code="RS",
        pib=pib_b,
    )
    assert match.company is None
    assert match.match_method == "NO_MATCH"

    # Matching validated PIB resolves cleanly
    match_ok = resolve_company_identity(
        [c_a],
        source_system="other",
        source_natural_id="X",
        country_code="RS",
        pib=pib_a,
    )
    assert match_ok.company is c_a
    assert match_ok.match_method == "VALIDATED_PIB"
