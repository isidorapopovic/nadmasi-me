"""Phase 14 (`P14-T09`, `P14-T10`) — Canonical 14-category requirement schema & amendment diffing."""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from typing import Any, Literal

from procurement_intel.documents.bundles import SemanticChunk
from procurement_intel.pipeline.loader import normalize_text

RequirementCategory = Literal[
    "legal_eligibility",
    "registration_requirements",
    "financial_capacity",
    "technical_capacity",
    "professional_experience",
    "certifications",
    "personnel_requirements",
    "equipment_requirements",
    "required_documents",
    "bid_guarantees",
    "performance_guarantees",
    "submission_deadlines",
    "contract_obligations",
    "award_criteria",
]

ObligationType = Literal["MANDATORY", "OPTIONAL", "UNKNOWN"]

ALL_REQUIREMENT_CATEGORIES: tuple[RequirementCategory, ...] = (
    "legal_eligibility",
    "registration_requirements",
    "financial_capacity",
    "technical_capacity",
    "professional_experience",
    "certifications",
    "personnel_requirements",
    "equipment_requirements",
    "required_documents",
    "bid_guarantees",
    "performance_guarantees",
    "submission_deadlines",
    "contract_obligations",
    "award_criteria",
)

_CATEGORY_PATTERNS: list[tuple[RequirementCategory, re.Pattern[str]]] = [
    ("bid_guarantees", re.compile(r"(garancij[ae] za ozbiljnost|bid security|tender guarantee|bankarsk[ae] garancij)", re.I)),
    ("performance_guarantees", re.compile(r"(dobro izvršenje posla|dobro izvrsenje|performance security|performance guarantee)", re.I)),
    ("submission_deadlines", re.compile(r"(rok za podnošenje|rok za podnosenje|submission deadline|closing date|otvaranje ponuda|deadline)", re.I)),
    ("certifications", re.compile(r"(iso\s*\d{4,5}|sertifikat|certificate|akreditacij|ce\s*znak|standard\s*srps)", re.I)),
    ("financial_capacity", re.compile(r"(poslovni prihod|finansijsk[ia] kapacitet|godišnji promet|godisnji promet|annual turnover|bilans uspeha|likvidnost)", re.I)),
    ("professional_experience", re.compile(r"(referenc|iskustv[oa]|prethodn[ae] ugovor|similar contracts|realizovan[ih]|izveden[ih] radov)", re.I)),
    ("personnel_requirements", re.compile(r"(kadrovs|inženjer|inzenjer|licenc[ae] iks|stručn[ia] lic|key personnel|zaposlen[ih])", re.I)),
    ("equipment_requirements", re.compile(r"(oprem[ae]|mehanizacij|vozil[ae]|mašin[ae]|technical equipment|alati)", re.I)),
    ("technical_capacity", re.compile(r"(tehničk[ia] kapacitet|tehnick[ia] kapacitet|tehničk[ae] specifikacij|technical specification|tehnički uslov)", re.I)),
    ("registration_requirements", re.compile(r"(apr|registar privrednih|upis u registar|matični broj|pib|business registr)", re.I)),
    ("legal_eligibility", re.compile(r"(član\s*111|clan\s*111|osnovi za isključenje|exclusion criteria|porez[ae] i doprinos|kažnjavan|kaznjavan|stečaj|likvidacij)", re.I)),
    ("required_documents", re.compile(r"(obrazac ponude|izjava o ispunjenosti|obavezn[ae] dokument|mandatory document|prilog\s*\d|struktura cene)", re.I)),
    ("award_criteria", re.compile(r"(kriterijum za dodelu|ekonomski najpovoljnij|najniža ponuđena cena|najniza ponudjena cena|award criteria|ponder|bodovanj)", re.I)),
    ("contract_obligations", re.compile(r"(rok izvršenja|rok isporuke|ugovorn[ae] kazn|garantni rok|plaćanje u roku|placanje u roku|contract duration)", re.I)),
]

_MANDATORY_RE = re.compile(r"\b(mora|obavezn|dužan|duzan|neophodn|uslov|mandatory|must|required|shall)\b", re.I)
_OPTIONAL_RE = re.compile(r"\b(poželjn|pozeljn|opcion|može|moze|optional|may|desirable|dodatni bodovi)\b", re.I)

_MONEY_RE = re.compile(
    r"(?P<val>\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s*(?P<unit>milion[a]?|million|hiljad[a]?|k|m)?\s*(?P<cur>EUR|RSD|USD|dinara|din|€|\$)",
    re.I,
)
_PERCENT_RE = re.compile(r"(?P<val>\d+(?:[.,]\d+)?)\s*%")
_DATE_RE = re.compile(r"\b(?P<date>(?:\d{1,2}\.\d{1,2}\.\d{4})|(?:\d{4}-\d{2}-\d{2}))\b")
_LOT_RE = re.compile(r"\b(?:partij[ae]|lot)\s*#?\s*(\d+)\b", re.I)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?;\n])\s+")


def _parse_number(raw: str) -> float | None:
    cleaned = raw.strip()
    if "," in cleaned and "." in cleaned:
        # Decide decimal separator by whichever comes last
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) == 3 and all(p.isdigit() for p in parts):
            cleaned = "".join(parts)
        else:
            cleaned = cleaned.replace(",", ".")
    elif "." in cleaned:
        parts = cleaned.split(".")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[-1]) == 3 and all(p.isdigit() for p in parts)):
            cleaned = "".join(parts)
    try:
        return float(cleaned)
    except ValueError:
        return None


def _extract_numeric_threshold(text: str) -> tuple[float | None, str | None, str | None]:
    """Deterministic extraction of (threshold, unit, currency); returns (None, None, None) if absent."""
    m = _MONEY_RE.search(text)
    if m:
        num = _parse_number(m.group("val"))
        unit_raw = (m.group("unit") or "").lower()
        if num is not None:
            if unit_raw.startswith(("milion", "million")) or unit_raw == "m":
                num *= 1_000_000.0
            elif unit_raw.startswith("hiljad") or unit_raw == "k":
                num *= 1_000.0
        cur_raw = m.group("cur").upper()
        cur_map = {"€": "EUR", "$": "USD", "DINARA": "RSD", "DIN": "RSD"}
        cur = cur_map.get(cur_raw, cur_raw)
        return (round(num, 2) if num is not None else None, "amount", cur)

    p = _PERCENT_RE.search(text)
    if p:
        num = _parse_number(p.group("val"))
        return (num, "percent", None)

    return (None, None, None)


def _classify_obligation(text: str) -> ObligationType:
    if _MANDATORY_RE.search(text):
        return "MANDATORY"
    if _OPTIONAL_RE.search(text):
        return "OPTIONAL"
    return "UNKNOWN"


@dataclass(frozen=True)
class CanonicalRequirement:
    requirement_id: str
    procedure_id: str
    category: RequirementCategory
    original_text: str
    normalized_text: str
    obligation: ObligationType
    numeric_threshold: float | None
    unit: str | None
    currency: str | None
    applicable_lot: str | None
    applicable_deadline: str | None
    evidence_quotation: str
    document_id: str
    document_version: int
    structural_locator: str
    page_number: int | None
    extraction_method: str
    confidence: float
    human_review_status: Literal["UNVERIFIED", "APPROVED", "REJECTED"] = "UNVERIFIED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def extract_canonical_requirements(
    chunks: list[SemanticChunk],
    *,
    max_per_chunk: int = 8,
) -> list[CanonicalRequirement]:
    """Extract canonical 14-category procurement requirements with verbatim evidence locators."""
    results: list[CanonicalRequirement] = []
    seen_keys: set[tuple[str, str, str]] = set()

    for ch in chunks:
        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(ch.text_raw) if len(s.strip()) >= 15]
        chunk_hits = 0
        for sent in sentences:
            if chunk_hits >= max_per_chunk:
                break
            norm_sent = normalize_text(sent) or ""
            for cat, pat in _CATEGORY_PATTERNS:
                if not pat.search(sent):
                    continue
                dedup_key = (ch.procedure_id, cat, norm_sent[:120])
                if dedup_key in seen_keys:
                    continue
                seen_keys.add(dedup_key)

                threshold, unit, currency = _extract_numeric_threshold(sent)
                obligation = _classify_obligation(sent)
                date_match = _DATE_RE.search(sent)
                deadline = date_match.group("date") if date_match else None
                lot_match = _LOT_RE.search(sent)
                lot = f"Lot {lot_match.group(1)}" if lot_match else None

                # Higher deterministic confidence when explicit threshold/date/mandatory signal exists
                conf = 0.72
                if obligation != "UNKNOWN":
                    conf += 0.1
                if threshold is not None or deadline is not None:
                    conf += 0.12
                conf = round(min(0.95, conf), 3)

                req_hash = hashlib.sha256(f"{ch.chunk_id}|{cat}|{sent}".encode("utf-8")).hexdigest()[:12]
                results.append(
                    CanonicalRequirement(
                        requirement_id=f"REQ-{req_hash}",
                        procedure_id=ch.procedure_id,
                        category=cat,
                        original_text=sent[:400],
                        normalized_text=norm_sent[:400],
                        obligation=obligation,
                        numeric_threshold=threshold,
                        unit=unit,
                        currency=currency,
                        applicable_lot=lot,
                        applicable_deadline=deadline,
                        evidence_quotation=sent[:400],
                        document_id=ch.document_id,
                        document_version=ch.document_version,
                        structural_locator=ch.structural_locator,
                        page_number=ch.page_number,
                        extraction_method="deterministic_rule_v2",
                        confidence=conf,
                        human_review_status="UNVERIFIED",
                    )
                )
                chunk_hits += 1
                break  # Primary category match per sentence
    return results


@dataclass(frozen=True)
class RequirementAmendmentDiff:
    change_type: Literal["ADDED", "REMOVED", "MODIFIED_THRESHOLD", "MODIFIED_DEADLINE", "MODIFIED_TEXT"]
    category: RequirementCategory
    amendment_confirmed: bool
    old_requirement_id: str | None
    new_requirement_id: str | None
    old_value: str | None
    new_value: str | None
    old_document_id: str | None
    new_document_id: str | None
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def diff_requirement_sets(
    old_requirements: list[CanonicalRequirement],
    new_requirements: list[CanonicalRequirement],
    *,
    confirmed_amendment: bool = False,
) -> dict[str, Any]:
    """Compare two requirement versions without overwriting originals (`P14-T10`).

    Distinguishes confirmed source-supported amendments from documents that merely appear newer.
    """
    diffs: list[RequirementAmendmentDiff] = []
    old_by_cat: dict[RequirementCategory, list[CanonicalRequirement]] = {}
    new_by_cat: dict[RequirementCategory, list[CanonicalRequirement]] = {}
    for r in old_requirements:
        old_by_cat.setdefault(r.category, []).append(r)
    for r in new_requirements:
        new_by_cat.setdefault(r.category, []).append(r)

    all_cats = sorted(set(old_by_cat.keys()) | set(new_by_cat.keys()))
    for cat in all_cats:
        o_list = old_by_cat.get(cat, [])
        n_list = new_by_cat.get(cat, [])
        o_texts = {r.normalized_text: r for r in o_list}
        n_texts = {r.normalized_text: r for r in n_list}

        if len(o_list) == 1 and len(n_list) == 1 and o_list[0].normalized_text != n_list[0].normalized_text:
            o, n = o_list[0], n_list[0]
            if o.applicable_deadline != n.applicable_deadline and (o.applicable_deadline or n.applicable_deadline):
                diffs.append(
                    RequirementAmendmentDiff(
                        change_type="MODIFIED_DEADLINE",
                        category=cat,
                        amendment_confirmed=confirmed_amendment,
                        old_requirement_id=o.requirement_id,
                        new_requirement_id=n.requirement_id,
                        old_value=o.applicable_deadline,
                        new_value=n.applicable_deadline,
                        old_document_id=o.document_id,
                        new_document_id=n.document_id,
                        summary=f"Promena roka u kategoriji {cat}: {o.applicable_deadline} -> {n.applicable_deadline}",
                    )
                )
            elif o.numeric_threshold != n.numeric_threshold and (o.numeric_threshold is not None or n.numeric_threshold is not None):
                diffs.append(
                    RequirementAmendmentDiff(
                        change_type="MODIFIED_THRESHOLD",
                        category=cat,
                        amendment_confirmed=confirmed_amendment,
                        old_requirement_id=o.requirement_id,
                        new_requirement_id=n.requirement_id,
                        old_value=f"{o.numeric_threshold} {o.currency or o.unit or ''}".strip(),
                        new_value=f"{n.numeric_threshold} {n.currency or n.unit or ''}".strip(),
                        old_document_id=o.document_id,
                        new_document_id=n.document_id,
                        summary=f"Promena praga u kategoriji {cat}: {o.numeric_threshold} -> {n.numeric_threshold}",
                    )
                )
            else:
                diffs.append(
                    RequirementAmendmentDiff(
                        change_type="MODIFIED_TEXT",
                        category=cat,
                        amendment_confirmed=confirmed_amendment,
                        old_requirement_id=o.requirement_id,
                        new_requirement_id=n.requirement_id,
                        old_value=o.original_text[:160],
                        new_value=n.original_text[:160],
                        old_document_id=o.document_id,
                        new_document_id=n.document_id,
                        summary=f"Izmenjen tekst zahteva u kategoriji {cat}.",
                    )
                )
            continue

        for norm, r in n_texts.items():
            if norm not in o_texts:
                diffs.append(
                    RequirementAmendmentDiff(
                        change_type="ADDED",
                        category=cat,
                        amendment_confirmed=confirmed_amendment,
                        old_requirement_id=None,
                        new_requirement_id=r.requirement_id,
                        old_value=None,
                        new_value=r.original_text[:160],
                        old_document_id=None,
                        new_document_id=r.document_id,
                        summary=f"Dodat zahtev u kategoriji {cat}.",
                    )
                )
        for norm, r in o_texts.items():
            if norm not in n_texts:
                diffs.append(
                    RequirementAmendmentDiff(
                        change_type="REMOVED",
                        category=cat,
                        amendment_confirmed=confirmed_amendment,
                        old_requirement_id=r.requirement_id,
                        new_requirement_id=None,
                        old_value=r.original_text[:160],
                        new_value=None,
                        old_document_id=r.document_id,
                        new_document_id=None,
                        summary=f"Uklonjen zahtev u kategoriji {cat}.",
                    )
                )

    return {
        "confirmed_amendment": confirmed_amendment,
        "relationship_status": "CONFIRMED_AMENDMENT" if confirmed_amendment else "UNCONFIRMED_NEWER_DOCUMENT",
        "total_changes": len(diffs),
        "changes": [d.to_dict() for d in diffs],
    }
