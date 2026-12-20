"""Deterministic rule-based procurement requirement extractor (NO LLM/AI).

Matches Serbian Cyrillic, Serbian Latin, and English keywords across parsed
document segments while preserving exact page_number / sheet_name references.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from procurement_intel.documents.protocol import ParsedDocument
from procurement_intel.pipeline.loader import normalize_text

# 12 requested deterministic requirement categories
REQUIREMENT_PATTERNS: dict[str, re.Pattern[str]] = {
    "eligibility_requirements": re.compile(
        r"(uslov[ia] za učešće|kriterijumi za izbor|eligibility|opšti uslovi|član 111)", re.I
    ),
    "required_certificates": re.compile(
        r"(sertifikat|potvrda|uvjerenje|uverenje|iso\s*\d{4,5}|certificate)", re.I
    ),
    "required_licenses": re.compile(
        r"(licenc[ae]|dozvol[ae]|ovlašćenj[ae]|license|rešenje o upisu)", re.I
    ),
    "technical_specifications": re.compile(
        r"(tehničk[ae] specifikacij[ae]|technical specification|tehnički opis|standard[ia])", re.I
    ),
    "price_structure": re.compile(
        r"(struktur[ae] cen[ae]|jediničn[ae] cen[ae]|predmer|obrasca ponude|price schedule)", re.I
    ),
    "evaluation_criteria": re.compile(
        r"(kriterijum[ia]? za dodelu|ekonomski najpovoljnij|ponuđena cena|bodovanj[ae]|award criteria)",
        re.I,
    ),
    "financial_requirements": re.compile(
        r"(finansijsk[ia]|ekonomski kapacitet|godišnji prihod|bonitet|blokad[ae]|financial)", re.I
    ),
    "required_equipment": re.compile(
        r"(tehnički kapacitet|oprem[ae]|mehanizacij[ae]|vozil[ao]|equipment)", re.I
    ),
    "contract_conditions": re.compile(
        r"(ugovorn[ia] uslov[ia]|model ugovora|aneks|raskid ugovora|contract condition)", re.I
    ),
    "delivery_deadlines": re.compile(
        r"(rok isporuke|rok izvršenj[ae]|kalendarskih dana|radnih dana|delivery deadline)", re.I
    ),
    "payment_terms": re.compile(
        r"(uslov[ia] plaćanj[ae]|rok plaćanj[ae]|avans|fakturisanj[ae]|payment term)", re.I
    ),
    "guarantees": re.compile(
        r"(bankarsk[ae] garancij[ae]|garantni rok|sredstv[oa] obezbeđenj[ae]|menic[ae]|guarantee)",
        re.I,
    ),
}


@dataclass(frozen=True)
class ExtractedFieldMatch:
    category: str
    page_number: int | None
    sheet_name: str | None
    matched_text_raw: str


def detect_script(text: str) -> str:
    has_cyr = bool(re.search(r"[\u0400-\u04FF]", text))
    has_lat = bool(re.search(r"[A-Za-zČčĆćĐđŠšŽž]", text))
    if has_cyr and has_lat:
        return "MIXED"
    if has_cyr:
        return "CYRILLIC"
    if has_lat:
        return "LATIN"
    return "UNKNOWN"


def extract_requirements_deterministic(parsed: ParsedDocument) -> list[ExtractedFieldMatch]:
    """Scan each segment line-by-line preserving page_number / sheet_name provenance."""
    matches: list[ExtractedFieldMatch] = []
    for seg in parsed.segments:
        for raw_line in seg.text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            norm = normalize_text(line) or ""
            for category, pattern in REQUIREMENT_PATTERNS.items():
                if pattern.search(norm) or pattern.search(line):
                    matches.append(
                        ExtractedFieldMatch(
                            category=category,
                            page_number=seg.page_number,
                            sheet_name=seg.sheet_name,
                            matched_text_raw=line[:1000],
                        )
                    )
    return matches
