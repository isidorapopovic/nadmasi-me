"""Phase 15 (`P15-T02`, `P15-T03`, `P15-T05`, `P15-T06`) — Evaluation corpus audit, candidate prep & governed splits."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

EXPANDED_18_CATEGORIES: tuple[str, ...] = (
    "legal_eligibility",
    "financial_requirements",
    "technical_capacity",
    "professional_experience",
    "required_documentation",
    "certifications",
    "personnel_requirements",
    "equipment_requirements",
    "submission_deadlines",
    "contract_guarantees",
    "award_criteria",
    "amendment_interpretation",
    "numerical_thresholds",
    "serbian_script_consistency",
    "unanswerable_questions",
    "contradictory_evidence",
    "multi_document_reasoning",
    "citation_correctness",
)

_CAT_MAP_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("unanswerable_questions", re.compile(r"(unanswerable|neodgovoriv|nije naveden|ne postoji u dokument)", re.I)),
    ("amendment_interpretation", re.compile(r"(izmen|ispravk|amendment|aneks|corrigendum)", re.I)),
    ("submission_deadlines", re.compile(r"(rok|deadline|closing|datum podno|otvaranj)", re.I)),
    ("contract_guarantees", re.compile(r"(garancij|guarantee|bid security|performance security)", re.I)),
    ("financial_requirements", re.compile(r"(finansijsk|prihod|promet|turnover|budžet|vrednost|cena|eur|rsd)", re.I)),
    ("certifications", re.compile(r"(iso|sertifikat|certificate|akreditac)", re.I)),
    ("personnel_requirements", re.compile(r"(kadrovs|inženjer|inzenjer|licenc|personnel|stručn)", re.I)),
    ("equipment_requirements", re.compile(r"(oprem|mehanizac|vozil|equipment)", re.I)),
    ("professional_experience", re.compile(r"(iskustv|referenc|prethodn|experience|similar)", re.I)),
    ("technical_capacity", re.compile(r"(tehničk|tehnick|technical|specifikac)", re.I)),
    ("award_criteria", re.compile(r"(kriterijum|dodel|ponder|award|najniža)", re.I)),
    ("required_documentation", re.compile(r"(obrazac|dokument|prilog|mandatory document|izjava)", re.I)),
    ("legal_eligibility", re.compile(r"(član 111|eligibility|isključen|porez|registr)", re.I)),
    ("numerical_thresholds", re.compile(r"(\d+[.,]\d+|\d+\s*%)", re.I)),
]


def classify_eval_category(question: str, existing_category: str = "", should_abstain: bool = False) -> str:
    if should_abstain:
        return "unanswerable_questions"
    combined = f"{existing_category} {question}"
    for cat, pat in _CAT_MAP_RULES:
        if pat.search(combined):
            return cat
    return "citation_correctness"


def estimate_difficulty(question: str, should_abstain: bool = False) -> Literal["easy", "medium", "hard"]:
    if should_abstain:
        return "hard"
    q_low = question.lower()
    if any(k in q_low for k in ("izmen", "amendment", "upored", "kontradik", "prag", "uslov")):
        return "hard"
    if len(question.split()) >= 10:
        return "medium"
    return "easy"


@dataclass(frozen=True)
class GovernedEvalRecord:
    question_id: str
    question_text: str
    language: str
    script: Literal["latin", "cyrillic"]
    procedure_id: str
    document_id: str
    document_version: int
    document_sha256: str
    expected_answer: str
    supporting_quotation: str
    structural_locator: str
    relevant_chunk_ids: list[str]
    requirement_category: str
    difficulty: Literal["easy", "medium", "hard"]
    answerability_status: Literal["ANSWERABLE", "UNANSWERABLE"]
    abstention_justification: str | None
    annotation_origin: Literal["AUTO_CANDIDATE", "HUMAN_AUTHORED"]
    human_review_status: Literal["UNVERIFIED", "APPROVED", "REJECTED", "AMBIGUOUS", "NEEDS_EXPERT"]
    split: Literal["dev", "val", "frozen_test"]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def assign_procedure_splits(
    procedure_ids: list[str], *, dev_ratio: float = 0.6, val_ratio: float = 0.2
) -> dict[str, Literal["dev", "val", "frozen_test"]]:
    """Deterministic procedure-grouped split preventing evidence leakage across dev/val/frozen_test."""
    unique_sorted = sorted(set(procedure_ids))
    # Stable hash ordering avoids chronological bias while remaining 100% reproducible
    hashed = sorted(
        unique_sorted,
        key=lambda pid: hashlib.sha256(f"phase15-split-v1:{pid}".encode("utf-8")).hexdigest(),
    )
    n = len(hashed)
    n_dev = max(1, int(round(n * dev_ratio))) if n >= 3 else max(1, n)
    n_val = max(1, int(round(n * val_ratio))) if n >= 3 else 0
    mapping: dict[str, Literal["dev", "val", "frozen_test"]] = {}
    for idx, pid in enumerate(hashed):
        if idx < n_dev:
            mapping[pid] = "dev"
        elif idx < n_dev + n_val:
            mapping[pid] = "val"
        else:
            mapping[pid] = "frozen_test"
    return mapping


def build_governed_evaluation_dataset(
    raw_candidates: list[dict[str, Any]],
    docs_by_id: dict[str, dict[str, Any]],
    *,
    dataset_version: str = "phase15-v1.0.0",
) -> dict[str, Any]:
    """Audit raw candidates, deduplicate, enrich with candidate evidence (UNVERIFIED), and split by procedure."""
    seen_q_norm: set[str] = set()
    change_history: list[dict[str, Any]] = []
    valid_items: list[tuple[dict[str, Any], dict[str, Any]]] = []

    for idx, rec in enumerate(raw_candidates):
        q_text = str(rec.get("question") or rec.get("question_text") or "").strip()
        doc_id = str(rec.get("document_id") or "").strip()
        if not q_text or len(q_text) < 8:
            change_history.append({"index": idx, "action": "REMOVED", "reason": "Empty or too-short question"})
            continue
        q_key = re.sub(r"\s+", " ", q_text.lower())
        if q_key in seen_q_norm:
            change_history.append({"index": idx, "action": "REMOVED_DUPLICATE", "question": q_text[:80]})
            continue
        seen_q_norm.add(q_key)

        doc_meta = docs_by_id.get(doc_id)
        if doc_meta is None:
            change_history.append(
                {"index": idx, "action": "REMOVED_ORPHAN_DOC", "document_id": doc_id, "question": q_text[:80]}
            )
            continue
        valid_items.append((rec, doc_meta))

    proc_ids = [str(dm.get("procedure_id") or dm.get("document_id")) for _, dm in valid_items]
    split_map = assign_procedure_splits(proc_ids)

    governed_records: list[GovernedEvalRecord] = []
    for idx, (rec, dm) in enumerate(valid_items, start=1):
        q_text = str(rec.get("question") or rec.get("question_text") or "").strip()
        should_abstain = bool(rec.get("should_abstain", False))
        script_raw = str(rec.get("script") or "latin").lower()
        has_cyr = bool(re.search(r"[\u0400-\u04FF]", q_text))
        script: Literal["latin", "cyrillic"] = "cyrillic" if (script_raw == "cyrillic" or has_cyr) else "latin"
        lang = "sr" if (has_cyr or any(w in q_text.lower() for w in ("koji", "kakav", "rok", "nabavk", "uslov", "ponud"))) else "en"

        proc_id = str(dm.get("procedure_id") or dm["document_id"])
        cat = classify_eval_category(q_text, str(rec.get("category") or ""), should_abstain=should_abstain)
        diff = estimate_difficulty(q_text, should_abstain=should_abstain)

        # Candidate evidence snippet (explicitly AUTO_CANDIDATE & UNVERIFIED — never auto-approved!)
        chunks = dm.get("chunks", [])
        top_chunk = chunks[0] if chunks else None
        cand_quote = str(rec.get("evidence_quotation") or "").strip()
        if not cand_quote and top_chunk and not should_abstain:
            cand_quote = str(top_chunk.get("text_raw", ""))[:240].strip()
        cand_ans = str(rec.get("expected_answer") or "").strip()
        if not cand_ans and not should_abstain and cand_quote:
            cand_ans = f"[AUTO_CANDIDATE_UNVERIFIED] Proveriti u odnosu na citat: {cand_quote[:160]}"
        locator = str(rec.get("structural_locator") or (top_chunk.get("structural_locator") if top_chunk else "section:1"))
        chunk_ids = [str(top_chunk["chunk_id"])] if (top_chunk and not should_abstain) else []

        qid = str(rec.get("id") or f"P15-Q{idx:04d}")
        governed_records.append(
            GovernedEvalRecord(
                question_id=qid,
                question_text=q_text,
                language=lang,
                script=script,
                procedure_id=proc_id,
                document_id=str(dm["document_id"]),
                document_version=int(dm.get("document_version", 1)),
                document_sha256=str(dm.get("content_sha256") or ""),
                expected_answer="" if should_abstain else cand_ans,
                supporting_quotation="" if should_abstain else cand_quote,
                structural_locator=locator,
                relevant_chunk_ids=chunk_ids,
                requirement_category=cat,
                difficulty=diff,
                answerability_status="UNANSWERABLE" if should_abstain else "ANSWERABLE",
                abstention_justification="Pitanje zahteva podatak koji nije prisutan u priloženom dokumentu." if should_abstain else None,
                annotation_origin="AUTO_CANDIDATE",
                human_review_status="UNVERIFIED",
                split=split_map[proc_id],
            )
        )

    cat_counts = Counter(r.requirement_category for r in governed_records)
    missing_categories = [c for c in EXPANDED_18_CATEGORIES if cat_counts.get(c, 0) == 0]
    split_counts = Counter(r.split for r in governed_records)

    # Verify zero procedure overlap across splits
    split_procs: dict[str, set[str]] = {"dev": set(), "val": set(), "frozen_test": set()}
    for r in governed_records:
        split_procs[r.split].add(r.procedure_id)
    leakage_count = (
        len(split_procs["dev"] & split_procs["val"])
        + len(split_procs["dev"] & split_procs["frozen_test"])
        + len(split_procs["val"] & split_procs["frozen_test"])
    )

    return {
        "dataset_version": dataset_version,
        "created_at_utc": datetime.now(tz=UTC).isoformat(),
        "human_review_gate": "BLOCKED_HUMAN_REVIEW (0 human-approved records; all candidates UNVERIFIED)",
        "audit_summary": {
            "raw_candidates_input": len(raw_candidates),
            "retained_governed_records": len(governed_records),
            "removed_or_revised_count": len(change_history),
            "procedure_leakage_across_splits": leakage_count,
            "split_counts": dict(split_counts),
            "language_distribution": dict(Counter(r.language for r in governed_records)),
            "script_distribution": dict(Counter(r.script for r in governed_records)),
            "difficulty_distribution": dict(Counter(r.difficulty for r in governed_records)),
            "answerability_distribution": dict(Counter(r.answerability_status for r in governed_records)),
            "category_distribution": dict(cat_counts),
            "missing_expanded_categories_corpus_gap": missing_categories,
        },
        "change_history": change_history,
        "records": [r.to_dict() for r in governed_records],
    }
