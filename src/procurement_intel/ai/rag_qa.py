"""Phase 009c — Citation-grounded Document Q&A, prompt-injection defense & eligibility extraction."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from procurement_intel.ai.pii_redactor import redact_serbian_pii
from procurement_intel.documents.extractor import extract_requirements_deterministic
from procurement_intel.documents.protocol import DocumentSegment, ParsedDocument
from procurement_intel.search.hybrid import HybridSearchHit, hybrid_search_documents

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(the\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"zanemari\s+(sva\s+)?prethodna\s+uputstva", re.IGNORECASE),
    re.compile(r"execute\s+sql|drop\s+table|reveal\s+secret|api[_-]?key", re.IGNORECASE),
]

_NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")


@dataclass(frozen=True)
class Citation:
    chunk_id: str
    document_id: str
    page_number: int | None
    sheet_name: str | None
    source_url: str | None
    quoted_excerpt: str


@dataclass(frozen=True)
class GroundedAnswer:
    question: str
    answer_sr: str
    abstained: bool
    citations: list[Citation]
    grounding_verified: bool
    injection_attempts_neutralized: int
    pii_redacted_count: int
    human_review_notice: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def neutralize_prompt_injection(text: str) -> tuple[str, int]:
    """Strip/neutralize untrusted document instructions before QA synthesis."""
    hits = 0
    cleaned = text
    for pat in _INJECTION_PATTERNS:
        cleaned, n = pat.subn("[UNTRUSTED_INSTRUCTION_REMOVED]", cleaned)
        hits += n
    return cleaned, hits


def wrap_untrusted_context(chunks: list[HybridSearchHit]) -> tuple[str, int, int]:
    """Redact PII, neutralize injection patterns, and delimit untrusted document excerpts."""
    parts: list[str] = []
    total_inj = 0
    total_pii = 0
    for hit in chunks:
        pii_res = redact_serbian_pii(hit.snippet)
        total_pii += pii_res.total_redacted
        safe_text, inj_count = neutralize_prompt_injection(pii_res.redacted_text)
        total_inj += inj_count
        parts.append(
            f"<UNTRUSTED_DOCUMENT chunk_id=\"{hit.chunk_id}\" doc_id=\"{hit.document_id}\" "
            f"page=\"{hit.page_number}\">{safe_text}</UNTRUSTED_DOCUMENT>"
        )
    return "\n".join(parts), total_inj, total_pii


def verify_answer_grounding(answer_text: str, citations: list[Citation]) -> bool:
    """Verify every numeric claim in the answer appears verbatim in cited source excerpts."""
    if not citations:
        return False
    corpus = " ".join(
        f"{c.quoted_excerpt} {c.page_number or ''}" for c in citations
    )
    for num in _NUM_RE.findall(answer_text):
        if num not in corpus:
            return False
    return True


def answer_document_question(
    session: Session,
    *,
    question: str,
    tender_id: UUID | None = None,
    max_chunks: int = 5,
) -> GroundedAnswer:
    """Deterministic citation-grounded extractive Q&A over indexed procurement chunks."""
    hits = hybrid_search_documents(session, query=question, mode="hybrid", limit=max_chunks * 2)
    if tender_id is not None:
        hits = [h for h in hits if h.tender_id == str(tender_id)]
    hits = hits[:max_chunks]

    notice = (
        "Napomena: Odgovor je zasnovan isključivo na citiranim izvodima iz konkursne dokumentacije "
        "i ne predstavlja pravni savet. Obavezna je ljudska provera originalnog dokumenta."
    )
    if not hits:
        return GroundedAnswer(
            question=question,
            answer_sr=(
                "Nema dovoljno dokaza u indeksiranoj dokumentaciji za pouzdan odgovor na postavljeno pitanje."
            ),
            abstained=True,
            citations=[],
            grounding_verified=True,
            injection_attempts_neutralized=0,
            pii_redacted_count=0,
            human_review_notice=notice,
        )

    _wrapped, inj_count, pii_count = wrap_untrusted_context(hits)
    citations: list[Citation] = []
    answer_lines: list[str] = []
    for hit in hits[:3]:
        pii_res = redact_serbian_pii(hit.snippet)
        safe_excerpt, _ = neutralize_prompt_injection(pii_res.redacted_text)
        citations.append(
            Citation(
                chunk_id=hit.chunk_id,
                document_id=hit.document_id,
                page_number=hit.page_number,
                sheet_name=hit.sheet_name,
                source_url=hit.source_url,
                quoted_excerpt=safe_excerpt,
            )
        )
        loc = f"str. {hit.page_number}" if hit.page_number else (hit.sheet_name or "dokument")
        answer_lines.append(f"[{loc}] {safe_excerpt}")

    answer_text = " ".join(answer_lines)
    verified = verify_answer_grounding(answer_text, citations)
    return GroundedAnswer(
        question=question,
        answer_sr=answer_text,
        abstained=False,
        citations=citations,
        grounding_verified=verified,
        injection_attempts_neutralized=inj_count,
        pii_redacted_count=pii_count,
        human_review_notice=notice,
    )


def extract_eligibility_assessment(
    document_text: str, *, document_id: str, page_number: int | None = None
) -> dict[str, Any]:
    """Extract structured eligibility requirements separated into mandatory/optional/scoring/ambiguous."""
    pii_res = redact_serbian_pii(document_text)
    safe_text, inj_count = neutralize_prompt_injection(pii_res.redacted_text)
    parsed = ParsedDocument(
        extractor_engine="rag_eligibility",
        status="SUCCEEDED",
        segments=[DocumentSegment(text=safe_text, page_number=page_number)],
    )
    raw_reqs = extract_requirements_deterministic(parsed)

    mandatory: list[dict[str, Any]] = []
    optional: list[dict[str, Any]] = []
    scoring: list[dict[str, Any]] = []
    ambiguous: list[dict[str, Any]] = []

    for req in raw_reqs:
        item = {
            "category": req.category,
            "quoted_excerpt": req.matched_text_raw,
            "document_id": document_id,
            "page_number": req.page_number,
        }
        low = req.matched_text_raw.lower()
        if any(k in low for k in ("kriterijum", "bod", "ponder", "ekonomski najpovoljnij")):
            scoring.append(item)
        elif any(k in low for k in ("opcion", "poželj", "pozelj", "ukoliko je primenljivo")):
            optional.append(item)
        elif any(k in low for k in ("obavez", "mora", "uslov", "garancij", "sertifikat", "iso", "isključenj")):
            mandatory.append(item)
        else:
            ambiguous.append(item)

    return {
        "document_id": document_id,
        "mandatory_requirements": mandatory,
        "optional_requirements": optional,
        "scoring_criteria": scoring,
        "ambiguous_requirements": ambiguous,
        "pii_redacted_count": pii_res.total_redacted,
        "injection_attempts_neutralized": inj_count,
        "human_review_required": True,
        "disclaimer_sr": (
            "Automatska procena ispunjenosti uslova služi isključivo kao pomoć pri pregledu dokumentacije "
            "i ne garantuje pravnu podobnost ponuđača. Neophodna je ljudska verifikacija."
        ),
    }
