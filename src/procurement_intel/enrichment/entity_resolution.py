"""Phase 11 (`P11-T04`) — Deterministic, explainable cross-source entity resolution.

Rules:
- Exact validated PIB or MB match → high-confidence deterministic link (0.98).
- Different validated PIBs → NEVER merge (hard conflict, score 0.0).
- Ambiguous normalized Latin/Cyrillic name + city/address overlap → queued in
  `core.entity_resolution_candidates` (`PENDING_REVIEW`) with explicit evidence;
  NEVER auto-merged.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Company
from procurement_intel.db.models.lifecycle import EntityResolutionCandidate
from procurement_intel.pipeline.loader import normalize_text

_LEGAL_FORM_RE = re.compile(r"\b(d\.?o\.?o\.?|a\.?d\.?|j\.?p\.?|j\.?k\.?p\.?|p\.?r\.?|ltd|inc|gmbh)\b", re.I)


def canonical_company_tokens(name: str | None) -> set[str]:
    norm = normalize_text(name) or ""
    cleaned = _LEGAL_FORM_RE.sub(" ", norm)
    return {t for t in re.findall(r"[a-z0-9]+", cleaned) if len(t) >= 2}


@dataclass(frozen=True)
class EntityMatchAssessment:
    left_company_id: str
    right_company_id: str
    confidence_score: float
    decision: str  # "EXACT_ID_MATCH" | "QUEUE_FOR_REVIEW" | "CONFLICT_NO_MERGE" | "NO_MATCH"
    evidence: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def score_company_pair(a: Company, b: Company) -> EntityMatchAssessment:
    """Deterministically score two company records with explicit matching evidence."""
    # Hard conflict: two distinct non-null PIBs must NEVER merge
    if a.pib and b.pib and a.pib != b.pib:
        return EntityMatchAssessment(
            left_company_id=str(a.id),
            right_company_id=str(b.id),
            confidence_score=0.0,
            decision="CONFLICT_NO_MERGE",
            evidence={"reason": "distinct_pib", "left_pib": a.pib, "right_pib": b.pib},
        )
    if a.mb and b.mb and a.mb != b.mb:
        return EntityMatchAssessment(
            left_company_id=str(a.id),
            right_company_id=str(b.id),
            confidence_score=0.0,
            decision="CONFLICT_NO_MERGE",
            evidence={"reason": "distinct_mb", "left_mb": a.mb, "right_mb": b.mb},
        )

    if a.pib and b.pib and a.pib == b.pib:
        return EntityMatchAssessment(
            left_company_id=str(a.id),
            right_company_id=str(b.id),
            confidence_score=0.98,
            decision="EXACT_ID_MATCH",
            evidence={"matched_on": "pib", "pib": a.pib},
        )
    if a.mb and b.mb and a.mb == b.mb:
        return EntityMatchAssessment(
            left_company_id=str(a.id),
            right_company_id=str(b.id),
            confidence_score=0.95,
            decision="EXACT_ID_MATCH",
            evidence={"matched_on": "mb", "mb": a.mb},
        )

    tok_a = canonical_company_tokens(a.legal_name_raw)
    tok_b = canonical_company_tokens(b.legal_name_raw)
    if not tok_a or not tok_b:
        return EntityMatchAssessment(str(a.id), str(b.id), 0.0, "NO_MATCH", {})

    jaccard = len(tok_a & tok_b) / len(tok_a | tok_b)
    city_match = bool(
        a.city_raw
        and b.city_raw
        and (normalize_text(a.city_raw) or "") == (normalize_text(b.city_raw) or "")
    )
    score = round(min(0.89, jaccard * 0.8 + (0.15 if city_match else 0.0)), 4)

    if score >= 0.65:
        return EntityMatchAssessment(
            left_company_id=str(a.id),
            right_company_id=str(b.id),
            confidence_score=score,
            decision="QUEUE_FOR_REVIEW",
            evidence={
                "name_token_jaccard": round(jaccard, 4),
                "shared_tokens": sorted(tok_a & tok_b),
                "city_match": city_match,
                "left_name": a.legal_name_raw,
                "right_name": b.legal_name_raw,
                "left_source": a.source_system,
                "right_source": b.source_system,
            },
        )
    return EntityMatchAssessment(str(a.id), str(b.id), score, "NO_MATCH", {"name_token_jaccard": round(jaccard, 4)})


def run_entity_resolution_scan(session: Session, *, max_companies: int = 500) -> dict[str, int]:
    """Scan companies and enqueue ambiguous matches into `core.entity_resolution_candidates`."""
    companies = list(session.scalars(select(Company).limit(max_companies)))
    queued = 0
    exact = 0
    conflicts = 0

    for i in range(len(companies)):
        for j in range(i + 1, len(companies)):
            c1, c2 = companies[i], companies[j]
            assessment = score_company_pair(c1, c2)
            if assessment.decision == "CONFLICT_NO_MERGE":
                conflicts += 1
                continue
            if assessment.decision in {"EXACT_ID_MATCH", "QUEUE_FOR_REVIEW"}:
                if assessment.decision == "EXACT_ID_MATCH":
                    exact += 1
                left_id, right_id = (c1.id, c2.id) if str(c1.id) < str(c2.id) else (c2.id, c1.id)
                exists = session.scalar(
                    select(EntityResolutionCandidate).where(
                        EntityResolutionCandidate.left_company_id == left_id,
                        EntityResolutionCandidate.right_company_id == right_id,
                    )
                )
                if exists is None:
                    session.add(
                        EntityResolutionCandidate(
                            left_company_id=left_id,
                            right_company_id=right_id,
                            confidence_score=assessment.confidence_score,
                            match_evidence_json=assessment.evidence,
                            status="PENDING_REVIEW",
                        )
                    )
                    queued += 1
    session.flush()
    return {
        "companies_scanned": len(companies),
        "exact_id_matches": exact,
        "candidates_queued": queued,
        "hard_conflicts_blocked": conflicts,
    }
