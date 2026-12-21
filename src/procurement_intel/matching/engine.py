"""Phase 009d — Explainable personalized tender matching engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Tender
from procurement_intel.pipeline.loader import normalize_text as _normalize_text


def normalize_serbian_text(text: str) -> str:
    return _normalize_text(text) or ""


@dataclass(frozen=True)
class CompanyMatchProfile:
    cpv_prefixes: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    preferred_currency: str = "RSD"
    min_value: Decimal | None = None
    max_value: Decimal | None = None
    certifications_held: list[str] = field(default_factory=list)
    active_only: bool = True


@dataclass(frozen=True)
class TenderMatchResult:
    tender_id: str
    title_raw: str
    primary_cpv_code: str | None
    status_code: str | None
    estimated_value: str | None
    currency: str
    submission_deadline_local_date: str | None
    hard_eligibility_passed: bool
    hard_eligibility_issues: list[str]
    soft_relevance_score: float  # 0.0 - 1.0 (NOT a win probability!)
    match_reasons_sr: list[str]
    deadline_days_remaining: int | None
    disclaimer_sr: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def match_tenders_for_profile(
    session: Session,
    profile: CompanyMatchProfile,
    *,
    today: date | None = None,
    limit: int = 25,
) -> list[TenderMatchResult]:
    """Score and explain tender matches separating hard eligibility from soft relevance."""
    ref_today = today or date.today()
    tenders = list(session.scalars(select(Tender)))
    norm_keywords = [normalize_serbian_text(k) for k in profile.keywords if k.strip()]

    results: list[TenderMatchResult] = []
    for t in tenders:
        if profile.active_only and (t.status_code or "").upper() not in {"ACTIVE", "OPEN", "PUBLISHED"}:
            continue

        hard_issues: list[str] = []
        if profile.preferred_currency and t.currency != profile.preferred_currency:
            hard_issues.append(f"Valuta postupka ({t.currency}) ne odgovara profilu ({profile.preferred_currency}).")
        if profile.min_value is not None and t.estimated_value is not None and t.estimated_value < profile.min_value:
            hard_issues.append("Procenjena vrednost je ispod minimalnog praga profila.")
        if profile.max_value is not None and t.estimated_value is not None and t.estimated_value > profile.max_value:
            hard_issues.append("Procenjena vrednost premašuje maksimalni prag profila.")

        score = 0.0
        reasons: list[str] = []

        if profile.cpv_prefixes and t.primary_cpv_code:
            if any(t.primary_cpv_code.startswith(p) for p in profile.cpv_prefixes):
                score += 0.55
                reasons.append(f"CPV šifra ({t.primary_cpv_code}) odgovara profilu kompanije.")

        title_norm = t.title_normalized or normalize_serbian_text(t.title_raw)
        desc_norm = normalize_serbian_text(t.description_raw or "")
        haystack = f"{title_norm} {desc_norm}"
        matched_kw = [kw for kw in norm_keywords if kw and kw in haystack]
        if matched_kw:
            kw_score = min(0.45, 0.45 * (len(matched_kw) / max(1, len(norm_keywords))))
            score += kw_score
            reasons.append(f"Podudaranje ključnih reči: {', '.join(matched_kw)}.")

        if score <= 0.0 and (profile.cpv_prefixes or norm_keywords):
            continue

        days_rem: int | None = None
        if t.submission_deadline_local_date:
            days_rem = (t.submission_deadline_local_date - ref_today).days
            if 0 <= days_rem <= 7:
                reasons.append(f"Hitnost roka: preostalo {days_rem} dana do predaje ponude.")

        results.append(
            TenderMatchResult(
                tender_id=str(t.id),
                title_raw=t.title_raw,
                primary_cpv_code=t.primary_cpv_code,
                status_code=t.status_code,
                estimated_value=str(t.estimated_value) if t.estimated_value is not None else None,
                currency=t.currency,
                submission_deadline_local_date=(
                    t.submission_deadline_local_date.isoformat()
                    if t.submission_deadline_local_date
                    else None
                ),
                hard_eligibility_passed=len(hard_issues) == 0,
                hard_eligibility_issues=hard_issues,
                soft_relevance_score=round(min(1.0, score), 4),
                match_reasons_sr=reasons or ["Opšta relevantnost prema aktivnom postupku."],
                deadline_days_remaining=days_rem,
                disclaimer_sr="Ocena relevantnosti odražava podudaranje profila i ne predstavlja verovatnoću pobede.",
            )
        )

    results.sort(key=lambda r: (r.hard_eligibility_passed, r.soft_relevance_score), reverse=True)
    return results[:limit]
