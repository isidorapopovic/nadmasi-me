"""Phase 14 (`P14-T11`, `P14-T12`) — Deterministic citation verification & evidence-grounded Q&A v2."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from procurement_intel.ai.pii_redactor import redact_serbian_pii
from procurement_intel.documents.bundles import SemanticChunk
from procurement_intel.search.retrieval_v2 import HybridRetrieverV2

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.I),
    re.compile(r"disregard\s+(?:system|above|prior)\s+prompt", re.I),
    re.compile(r"reveal\s+(?:system\s+prompt|secrets?|api[_\s]?key|passwords?)", re.I),
    re.compile(r"zanemari\s+(?:sva\s+)?prethodna\s+uputstva", re.I),
    re.compile(r"act\s+as\s+(?:root|admin|system)", re.I),
)

_DATE_RE = re.compile(r"\b(?:\d{1,2}\.\d{1,2}\.\d{4}|\d{4}-\d{2}-\d{2})\b")
_PERCENT_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*%")

_QUERY_CLASS_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("DEADLINE", re.compile(r"(rok|datum|deadline|closing|kada|otvaranj)", re.I)),
    ("FINANCIAL", re.compile(r"(garancij|prihod|vrednost|cena|budžet|budzet|eur|rsd|turnover|security)", re.I)),
    ("ELIGIBILITY", re.compile(r"(uslov|sertifikat|iso|iskustv|referenc|član 111|eligibility|kadrovs)", re.I)),
    ("AWARD", re.compile(r"(kriterijum|dodel|ponder|bodov|award)", re.I)),
    ("AMENDMENT", re.compile(r"(izmen|ispravk|aneks|amendment|corrigendum)", re.I)),
]


@dataclass(frozen=True)
class CitationValidationResult:
    valid: bool
    evidence_exists: bool
    reasons: list[str]
    chunk_id: str
    document_id: str
    document_version: int
    structural_locator: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_citation(
    *,
    document_id: str,
    document_version: int,
    chunk_id: str,
    structural_locator: str,
    quotation: str,
    expected_procedure_id: str,
    chunks_by_id: dict[str, SemanticChunk],
    superseded_document_ids: set[str] | None = None,
) -> CitationValidationResult:
    """Deterministic citation verification (`P14-T11`).

    Distinguishes evidence existence from semantic support and rejects fabricated/superseded refs.
    """
    reasons: list[str] = []
    superseded = superseded_document_ids or set()
    chunk = chunks_by_id.get(chunk_id)

    if chunk is None:
        return CitationValidationResult(
            valid=False,
            evidence_exists=False,
            reasons=["Referenced chunk_id does not exist in indexed corpus."],
            chunk_id=chunk_id,
            document_id=document_id,
            document_version=document_version,
            structural_locator=structural_locator,
        )

    if chunk.document_id != document_id:
        reasons.append(f"Document mismatch: chunk belongs to {chunk.document_id}, not {document_id}.")
    if chunk.document_version != document_version:
        reasons.append(f"Version mismatch: chunk is v{chunk.document_version}, not v{document_version}.")
    if chunk.procedure_id != expected_procedure_id:
        reasons.append(f"Procedure mismatch: chunk belongs to {chunk.procedure_id}, not {expected_procedure_id}.")
    if chunk.structural_locator != structural_locator:
        reasons.append(f"Locator mismatch: expected {chunk.structural_locator}, got {structural_locator}.")
    if document_id in superseded:
        reasons.append(f"Cited document {document_id} has been superseded by a confirmed amendment.")

    q_clean = " ".join(quotation.split()).strip()
    raw_clean = " ".join(chunk.text_raw.split())
    evidence_exists = bool(q_clean) and (q_clean.lower() in raw_clean.lower())
    if not evidence_exists:
        reasons.append("Supporting quotation does not appear verbatim in the referenced chunk.")

    return CitationValidationResult(
        valid=len(reasons) == 0,
        evidence_exists=evidence_exists,
        reasons=reasons,
        chunk_id=chunk_id,
        document_id=document_id,
        document_version=document_version,
        structural_locator=structural_locator,
    )


def classify_query(question: str) -> str:
    for label, pat in _QUERY_CLASS_RULES:
        if pat.search(question):
            return label
    return "GENERAL"


def detect_contradictions(hits: list[dict[str, Any]]) -> list[str]:
    """Detect conflicting dates or percentage thresholds across retrieved evidence chunks."""
    contradictions: list[str] = []
    dates: dict[str, set[str]] = {}
    percents: dict[str, set[str]] = {}
    for h in hits:
        doc_id = str(h.get("document_id", ""))
        snippet = str(h.get("snippet", ""))
        for d in _DATE_RE.findall(snippet):
            dates.setdefault(d, set()).add(doc_id)
        for p in _PERCENT_RE.findall(snippet):
            percents.setdefault(p.replace(" ", ""), set()).add(doc_id)

    if len(dates) >= 2 and len({d for s in dates.values() for d in s}) >= 2:
        contradictions.append(
            f"Pronađeno više različitih datuma u različitim dokumentima ({', '.join(sorted(dates.keys())[:4])}) — proveriti izmene."
        )
    if len(percents) >= 2 and len({d for s in percents.values() for d in s}) >= 2:
        contradictions.append(
            f"Pronađeno više različitih procenata ({', '.join(sorted(percents.keys())[:4])}) — proveriti važeću verziju."
        )
    return contradictions


def answer_grounded_v2(
    *,
    question: str,
    procedure_id: str,
    chunks: list[SemanticChunk],
    superseded_document_ids: set[str] | None = None,
    min_score_threshold: float = 0.05,
    top_k: int = 5,
) -> dict[str, Any]:
    """Evidence-grounded Q&A v2 with query classification, hybrid reranking, citation validation & abstention.

    Preserves deterministic local CPU execution (zero paid LLM dependency, zero hallucinated citations).
    """
    for pat in _INJECTION_PATTERNS:
        if pat.search(question):
            return {
                "question": question,
                "query_class": "REJECTED_INJECTION",
                "abstained": True,
                "answer": "Upit je odbijen zbog detektovanog pokušaja prompt injection instrukcije.",
                "supporting_evidence": [],
                "citations": [],
                "confidence": 0.0,
                "missing_information": ["Validan upit nad dokumentacijom javne nabavke."],
                "contradictions": [],
                "review_recommendation": "HUMAN_REVIEW_REQUIRED",
                "mode": "extractive_grounded_v2",
            }

    q_class = classify_query(question)
    retriever = HybridRetrieverV2(chunks)
    search_res = retriever.search(
        question,
        mode="hybrid_rerank",
        procedure_id=procedure_id,
        min_score_threshold=min_score_threshold,
        limit=top_k,
    )
    hits = search_res["hits"]

    if not hits:
        return {
            "question": question,
            "query_class": q_class,
            "abstained": True,
            "answer": "Nema dovoljno proverenih dokaza u dostupnoj dokumentaciji za odgovor na ovo pitanje.",
            "supporting_evidence": [],
            "citations": [],
            "confidence": 0.0,
            "missing_information": [f"Nisu pronađeni relevantni pasusi za kategoriju upita: {q_class}."],
            "contradictions": [],
            "review_recommendation": "HUMAN_REVIEW_REQUIRED",
            "mode": "extractive_grounded_v2",
        }

    chunks_by_id = {c.chunk_id: c for c in chunks}
    validated_citations: list[dict[str, Any]] = []
    evidence_blocks: list[str] = []

    for h in hits:
        ch = chunks_by_id[h["chunk_id"]]
        quote = h["snippet"][:260]
        check = validate_citation(
            document_id=ch.document_id,
            document_version=ch.document_version,
            chunk_id=ch.chunk_id,
            structural_locator=ch.structural_locator,
            quotation=quote,
            expected_procedure_id=procedure_id,
            chunks_by_id=chunks_by_id,
            superseded_document_ids=superseded_document_ids,
        )
        if not check.valid:
            continue
        safe_quote = redact_serbian_pii(quote).redacted_text
        validated_citations.append(
            {
                "document_id": ch.document_id,
                "document_version": ch.document_version,
                "chunk_id": ch.chunk_id,
                "section_heading": ch.section_heading,
                "structural_locator": ch.structural_locator,
                "page_number": ch.page_number,
                "quotation": safe_quote,
                "rerank_score": h["rerank_score"],
                "citation_verified": True,
            }
        )
        evidence_blocks.append(f"[{ch.document_id} @ {ch.structural_locator}] {safe_quote}")

    if not validated_citations:
        return {
            "question": question,
            "query_class": q_class,
            "abstained": True,
            "answer": "Pronađeni kandidati nisu prošli determinističku validaciju citata (moguće zamenjeni dokumenti).",
            "supporting_evidence": [],
            "citations": [],
            "confidence": 0.0,
            "missing_information": ["Važeći, nezamenjeni dokument sa proverenim citatom."],
            "contradictions": [],
            "review_recommendation": "HUMAN_REVIEW_REQUIRED",
            "mode": "extractive_grounded_v2",
        }

    contradictions = detect_contradictions(hits)
    top_score = float(validated_citations[0]["rerank_score"])
    confidence = round(min(0.92, max(0.35, top_score / 2.5)), 3)
    if contradictions:
        confidence = round(max(0.25, confidence - 0.2), 3)

    lead = validated_citations[0]
    answer_text = (
        f"Na osnovu dokumenta {lead['document_id']} ({lead['structural_locator']}, odeljak '{lead['section_heading']}'): "
        f"{lead['quotation']}"
    )

    return {
        "question": question,
        "query_class": q_class,
        "abstained": False,
        "answer": answer_text,
        "supporting_evidence": evidence_blocks[:3],
        "citations": validated_citations[:3],
        "confidence": confidence,
        "confidence_is_not_verified_accuracy": True,
        "extraction_mode": "DETERMINISTIC_EXTRACTIVE_ONLY",
        "model_interpretation_present": False,
        "missing_information": [] if confidence >= 0.6 else ["Preporučena provera kompletne konkursne dokumentacije."],
        "contradictions": contradictions,
        "review_recommendation": "HUMAN_REVIEW_REQUIRED" if (contradictions or confidence < 0.7) else "VERIFIED_EXTRACTIVE_MATCH",
        "mode": "extractive_grounded_v2",
    }
