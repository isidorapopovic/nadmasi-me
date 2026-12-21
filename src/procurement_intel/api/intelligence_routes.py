"""Phase 9 FastAPI endpoints (009a competition/risk, 009b hybrid search/alerts, 009c QA/eligibility, 009d price/competitors/matching)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from procurement_intel.ai import answer_document_question, extract_eligibility_assessment
from procurement_intel.analytics.competitors import compute_competitor_intelligence
from procurement_intel.analytics.price_analysis import compute_historical_price_bands
from procurement_intel.analytics.risk_indicators import (
    compute_competition_summary,
    evaluate_tender_risk_indicators,
)
from procurement_intel.analytics.service import get_tender
from procurement_intel.api.deps import get_db
from procurement_intel.matching import CompanyMatchProfile, match_tenders_for_profile
from procurement_intel.search import hybrid_search_documents

intelligence_router = APIRouter(prefix="/api/v1", tags=["Phase 9 Intelligence"])


class MatchProfileRequest(BaseModel):
    cpv_prefixes: list[str] = Field(default_factory=list, max_length=20)
    keywords: list[str] = Field(default_factory=list, max_length=20)
    preferred_currency: str = Field(default="RSD", min_length=3, max_length=3)
    min_value: Decimal | None = Field(default=None, ge=0)
    max_value: Decimal | None = Field(default=None, ge=0)
    certifications_held: list[str] = Field(default_factory=list, max_length=20)
    active_only: bool = True


class EligibilityRequest(BaseModel):
    document_id: str = Field(..., min_length=1, max_length=128)
    document_text: str = Field(..., min_length=1, max_length=50000)
    page_number: int | None = Field(default=None, ge=1)


@intelligence_router.get("/intelligence/competition")
def get_competition_intelligence(db: Session = Depends(get_db)) -> dict[str, Any]:
    return compute_competition_summary(db)


@intelligence_router.get("/intelligence/tenders/{tender_id}/risk-indicators")
def get_tender_risk_indicators(tender_id: UUID, db: Session = Depends(get_db)) -> dict[str, Any]:
    if get_tender(db, tender_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    indicators = evaluate_tender_risk_indicators(db, tender_id)
    return {
        "tender_id": str(tender_id),
        "disclaimer_sr": (
            "Svi indikatori su isključivo statistički pokazatelji koji zahtevaju dodatnu ljudsku proveru "
            "i ne predstavljaju tvrdnju o nezakonitosti."
        ),
        "indicators": [ind.to_dict() for ind in indicators],
    }


@intelligence_router.get("/intelligence/price-bands")
def get_price_bands(
    cpv_prefix: str = Query(..., min_length=2, max_length=16),
    currency: str = Query(default="RSD", min_length=3, max_length=3),
    vat_basis: Literal["VAT_EXCLUDED", "VAT_INCLUDED", "UNKNOWN"] = "VAT_EXCLUDED",
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return compute_historical_price_bands(
        db, cpv_prefix=cpv_prefix, currency=currency, vat_basis=vat_basis
    ).to_dict()


@intelligence_router.get("/intelligence/competitors")
def get_competitor_intelligence(
    cpv_prefix: str | None = Query(default=None, max_length=16),
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return compute_competitor_intelligence(db, cpv_prefix=cpv_prefix, limit=limit)


@intelligence_router.post("/intelligence/match")
def post_tender_match(
    payload: MatchProfileRequest,
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    profile = CompanyMatchProfile(
        cpv_prefixes=payload.cpv_prefixes,
        keywords=payload.keywords,
        preferred_currency=payload.preferred_currency,
        min_value=payload.min_value,
        max_value=payload.max_value,
        certifications_held=payload.certifications_held,
        active_only=payload.active_only,
    )
    matches = match_tenders_for_profile(db, profile, limit=limit)
    return {"total": len(matches), "items": [m.to_dict() for m in matches]}


@intelligence_router.get("/search/hybrid")
def get_hybrid_search(
    q: str = Query(..., min_length=2, max_length=300),
    mode: Literal["lexical", "semantic", "hybrid"] = "hybrid",
    cpv_prefix: str | None = Query(default=None, max_length=16),
    status_filter: str | None = Query(default=None, alias="status", max_length=64),
    currency: str | None = Query(default=None, min_length=3, max_length=3),
    published_from: date | None = None,
    published_to: date | None = None,
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    hits = hybrid_search_documents(
        db,
        query=q,
        mode=mode,
        cpv_prefix=cpv_prefix,
        status=status_filter,
        currency=currency,
        published_from=published_from,
        published_to=published_to,
        limit=limit,
    )
    return {"query": q, "mode": mode, "total": len(hits), "items": [h.to_dict() for h in hits]}


@intelligence_router.get("/ai/qa")
def get_document_qa(
    question: str = Query(..., min_length=3, max_length=500),
    tender_id: UUID | None = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return answer_document_question(db, question=question, tender_id=tender_id).to_dict()


@intelligence_router.post("/ai/eligibility")
def post_eligibility_extraction(payload: EligibilityRequest) -> dict[str, Any]:
    return extract_eligibility_assessment(
        payload.document_text,
        document_id=payload.document_id,
        page_number=payload.page_number,
    )
