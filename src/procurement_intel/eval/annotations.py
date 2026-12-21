"""Workstream C — Human evaluation annotation store, approval gate & extended metrics export."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from sqlalchemy.orm import Session

from procurement_intel.ai.rag_qa import answer_document_question
from procurement_intel.eval.benchmark import RetrievalCase, evaluate_retrieval_mode


@dataclass
class AnnotationRecord:
    id: str
    question: str
    script: Literal["latin", "cyrillic"]
    expected_answer: str
    document_id: str
    page_number: int | None
    evidence_quotation: str
    reviewer_name: str
    reviewer_comment: str
    should_abstain: bool = False
    human_approved: bool = False
    approved_by: str | None = None
    approved_at_utc: str | None = None
    created_at_utc: str = ""
    structural_locator: str | None = None
    review_status: Literal[
        "PENDING",
        "APPROVED",
        "REJECTED",
        "CORRECTED",
        "UNANSWERABLE",
        "AMBIGUOUS",
        "NEEDS_EXPERT",
    ] = "PENDING"
    revision_history: list[dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class AnnotationStore:
    """File-backed store for human-authored procurement evaluation annotations.

    Hard governance rule: records ALWAYS start with `human_approved = False` and
    can only transition to `True` via explicit `approve(...)` with a reviewer name.
    """

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)

    def _load(self) -> list[AnnotationRecord]:
        if not self._path.exists():
            return []
        raw = json.loads(self._path.read_text(encoding="utf-8"))
        items = raw.get("annotations", []) if isinstance(raw, dict) else raw
        return [AnnotationRecord(**item) for item in items]

    def _save(self, records: list[AnnotationRecord]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "1.0.0",
            "total_records": len(records),
            "approved_records": sum(1 for r in records if r.human_approved),
            "annotations": [r.to_dict() for r in records],
        }
        self._path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def list_all(self) -> list[AnnotationRecord]:
        return self._load()

    def list_approved(self) -> list[AnnotationRecord]:
        return [r for r in self._load() if r.human_approved]

    def add(
        self,
        *,
        question: str,
        script: Literal["latin", "cyrillic"],
        expected_answer: str,
        document_id: str,
        page_number: int | None,
        evidence_quotation: str,
        reviewer_name: str,
        reviewer_comment: str = "",
        should_abstain: bool = False,
    ) -> AnnotationRecord:
        records = self._load()
        rec = AnnotationRecord(
            id=str(uuid4()),
            question=question.strip(),
            script=script,
            expected_answer=expected_answer.strip(),
            document_id=document_id.strip(),
            page_number=page_number,
            evidence_quotation=evidence_quotation.strip(),
            reviewer_name=reviewer_name.strip(),
            reviewer_comment=reviewer_comment.strip(),
            should_abstain=should_abstain,
            human_approved=False,
            approved_by=None,
            approved_at_utc=None,
            created_at_utc=datetime.now(tz=UTC).isoformat(),
        )
        records.append(rec)
        self._save(records)
        return rec

    def approve(
        self, record_id: str, *, reviewer_name: str, comment: str | None = None
    ) -> AnnotationRecord:
        if not reviewer_name.strip():
            raise ValueError("Explicit reviewer_name is required to approve an annotation.")
        records = self._load()
        for rec in records:
            if rec.id == record_id:
                if not rec.should_abstain:
                    has_locator = rec.page_number is not None or bool((rec.structural_locator or "").strip())
                    if not rec.expected_answer.strip() or not rec.evidence_quotation.strip() or not has_locator:
                        raise ValueError(
                            "Cannot approve answerable annotation without non-empty expected_answer, "
                            "evidence_quotation, and page_number or structural_locator (Phase 12-14 governance rule)."
                        )
                rec.human_approved = True
                rec.review_status = "APPROVED"
                rec.approved_by = reviewer_name.strip()
                rec.approved_at_utc = datetime.now(tz=UTC).isoformat()
                if comment is not None:
                    rec.reviewer_comment = comment.strip()
                hist = list(rec.revision_history or [])
                hist.append(
                    {
                        "action": "APPROVED",
                        "reviewer": reviewer_name.strip(),
                        "timestamp_utc": rec.approved_at_utc,
                        "comment": rec.reviewer_comment,
                    }
                )
                rec.revision_history = hist
                self._save(records)
                return rec
        raise KeyError(f"Annotation not found: {record_id}")

    def apply_review_decision(
        self,
        record_id: str,
        *,
        action: Literal[
            "APPROVE",
            "REJECT",
            "CORRECT",
            "CORRECT_ANSWER",
            "CORRECT_EVIDENCE",
            "CHANGE_LOCATOR",
            "MARK_UNANSWERABLE",
            "FLAG_AMBIGUOUS",
            "REQUEST_EXPERT_REVIEW",
        ],
        reviewer_name: str,
        expected_answer: str | None = None,
        evidence_quotation: str | None = None,
        page_number: int | None = None,
        structural_locator: str | None = None,
        comment: str | None = None,
    ) -> AnnotationRecord:
        """Apply explicit human review decision with revision history audit trail (`P14-T13`, `P15-T04`)."""
        if not reviewer_name.strip():
            raise ValueError("Explicit reviewer_name is required.")
        records = self._load()
        for rec in records:
            if rec.id != record_id:
                continue
            now_iso = datetime.now(tz=UTC).isoformat()
            if expected_answer is not None:
                rec.expected_answer = expected_answer.strip()
            if evidence_quotation is not None:
                rec.evidence_quotation = evidence_quotation.strip()
            if page_number is not None:
                rec.page_number = page_number
            if structural_locator is not None:
                rec.structural_locator = structural_locator.strip() or None
            if comment is not None:
                rec.reviewer_comment = comment.strip()

            if action == "APPROVE":
                if not rec.should_abstain:
                    has_locator = rec.page_number is not None or bool((rec.structural_locator or "").strip())
                    if not rec.expected_answer.strip() or not rec.evidence_quotation.strip() or not has_locator:
                        raise ValueError(
                            "Cannot approve answerable annotation without expected_answer, "
                            "evidence_quotation, and page_number or structural_locator."
                        )
                rec.human_approved = True
                rec.review_status = "APPROVED"
                rec.approved_by = reviewer_name.strip()
                rec.approved_at_utc = now_iso
            elif action == "REJECT":
                rec.human_approved = False
                rec.review_status = "REJECTED"
                rec.approved_by = None
                rec.approved_at_utc = None
            elif action == "MARK_UNANSWERABLE":
                rec.should_abstain = True
                rec.human_approved = False
                rec.review_status = "UNANSWERABLE"
                rec.approved_by = None
                rec.approved_at_utc = None
            elif action == "FLAG_AMBIGUOUS":
                rec.human_approved = False
                rec.review_status = "AMBIGUOUS"
                rec.approved_by = None
                rec.approved_at_utc = None
            elif action == "REQUEST_EXPERT_REVIEW":
                rec.human_approved = False
                rec.review_status = "NEEDS_EXPERT"
                rec.approved_by = None
                rec.approved_at_utc = None
            else:
                # CORRECT | CORRECT_ANSWER | CORRECT_EVIDENCE | CHANGE_LOCATOR
                rec.human_approved = False
                rec.review_status = "CORRECTED"

            hist = list(rec.revision_history or [])
            hist.append(
                {
                    "action": action,
                    "reviewer": reviewer_name.strip(),
                    "timestamp_utc": now_iso,
                    "comment": rec.reviewer_comment,
                }
            )
            rec.revision_history = hist
            self._save(records)
            return rec
        raise KeyError(f"Annotation not found: {record_id}")


def evaluate_approved_annotations(
    session: Session,
    annotations: list[AnnotationRecord],
    *,
    mode: str = "hybrid",
    k: int = 5,
) -> dict[str, Any]:
    """Run retrieval, citation, abstention, and hallucination checks over human-approved records."""
    approved = [a for a in annotations if a.human_approved]
    if not approved:
        return {
            "status": "NO_APPROVED_ANNOTATIONS",
            "mode": mode,
            "approved_count": 0,
            "retrieval": None,
            "qa_metrics": None,
            "notice": "No human-approved annotations available. Approve records explicitly before reporting verified metrics.",
        }

    retrieval_cases = [
        RetrievalCase(a.id, a.question, a.script, a.document_id)
        for a in approved
        if not a.should_abstain
    ]
    retrieval = (
        evaluate_retrieval_mode(session, retrieval_cases, mode=mode, k=k).to_dict()
        if retrieval_cases
        else None
    )

    citation_valid = 0
    citation_total = 0
    abstention_correct = 0
    unsupported_claims = 0

    for ann in approved:
        ans = answer_document_question(session, question=ann.question)
        if ann.should_abstain:
            if ans.abstained:
                abstention_correct += 1
        else:
            if not ans.abstained:
                abstention_correct += 1
                citation_total += 1
                if ans.citations and any(c.document_id == ann.document_id for c in ans.citations):
                    citation_valid += 1
                if not ans.grounding_verified:
                    unsupported_claims += 1

    total = len(approved)
    return {
        "status": "EVALUATED",
        "mode": mode,
        "approved_count": total,
        "evaluated_at_utc": datetime.now(tz=UTC).isoformat(),
        "retrieval": retrieval,
        "qa_metrics": {
            "citation_validity_rate": round(citation_valid / citation_total, 4) if citation_total else None,
            "abstention_accuracy": round(abstention_correct / total, 4),
            "unsupported_claim_rate": round(unsupported_claims / citation_total, 4) if citation_total else 0.0,
        },
    }


def export_eval_report_json(report: dict[str, Any]) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2)


def export_annotations_csv(annotations: list[AnnotationRecord]) -> str:
    buf = io.StringIO()
    fields = [
        "id",
        "question",
        "script",
        "expected_answer",
        "document_id",
        "page_number",
        "evidence_quotation",
        "reviewer_name",
        "reviewer_comment",
        "should_abstain",
        "human_approved",
        "approved_by",
        "approved_at_utc",
        "created_at_utc",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for rec in annotations:
        writer.writerow(rec.to_dict())
    return buf.getvalue()
