"""Phase 10 FastAPI routes:
- Workstream A/B: Source coverage & freshness summary + Admin authorized export upload (CSV/XLSX/JSON/XML/PDF)
- Workstream C: Human evaluation annotation CRUD, explicit approval gate, & CSV/JSON export
- Workstream D: Commercial MVP document-based tender assessment, grounded Q&A & Markdown report export
"""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.ai.citation_verifier import answer_grounded_v2
from procurement_intel.api.deps import get_db
from procurement_intel.api.security import require_admin_token
from procurement_intel.commercial import (
    CompanyAssessmentProfile,
    ask_uploaded_document,
    assess_tender_document,
    parse_uploaded_bytes,
    render_assessment_markdown,
)
from procurement_intel.documents.bundles import ProcurementBundle
from procurement_intel.documents.requirements_v2 import (
    diff_requirement_sets,
    extract_canonical_requirements,
)
from procurement_intel.db.models.core import (
    Company,
    Contract,
    Tender,
    TenderAward,
    TenderNotice,
)
from procurement_intel.db.models.lifecycle import (
    EntityResolutionCandidate,
    ProcurementLifecycleEvent,
)
from procurement_intel.eval.annotations import (
    AnnotationStore,
    evaluate_approved_annotations,
    export_annotations_csv,
    export_eval_report_json,
)
from procurement_intel.quality.framework import run_data_quality_audit
from procurement_intel.sources import LocalExportAdapter, SourceRegistry

commercial_router = APIRouter(prefix="/api/v1", tags=["Phase 10 Commercial & Evaluation"])

_DEFAULT_ANNOTATIONS_PATH = Path("data/eval/annotations.json")


class ExportUploadRequest(BaseModel):
    filename: str = Field(..., min_length=3, max_length=255)
    content_base64: str = Field(..., min_length=1)
    source_system: str = Field(default="admin_upload", min_length=2, max_length=64)
    natural_id_field: str = Field(default="source_natural_id", min_length=1, max_length=64)


class AnnotationCreateRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    script: Literal["latin", "cyrillic"] = "latin"
    expected_answer: str = Field(..., min_length=1, max_length=2000)
    document_id: str = Field(..., min_length=1, max_length=128)
    page_number: int | None = Field(default=None, ge=1)
    evidence_quotation: str = Field(..., min_length=1, max_length=2000)
    reviewer_name: str = Field(..., min_length=2, max_length=128)
    reviewer_comment: str = Field(default="", max_length=1000)
    should_abstain: bool = False


class AnnotationApproveRequest(BaseModel):
    reviewer_name: str = Field(..., min_length=2, max_length=128)
    comment: str | None = Field(default=None, max_length=1000)


class DocumentAssessRequest(BaseModel):
    filename: str = Field(..., min_length=3, max_length=255)
    content_base64: str = Field(..., min_length=1)
    company_name: str = Field(default="", max_length=200)
    certifications_held: list[str] = Field(default_factory=list, max_length=30)
    cpv_prefixes: list[str] = Field(default_factory=list, max_length=20)
    years_experience: int | None = Field(default=None, ge=0, le=100)
    has_bank_guarantee_capacity: bool = True


class DocumentAskRequest(BaseModel):
    filename: str = Field(..., min_length=3, max_length=255)
    content_base64: str = Field(..., min_length=1)
    question: str = Field(..., min_length=3, max_length=500)


class BundleDocumentInput(BaseModel):
    filename: str = Field(..., min_length=3, max_length=255)
    content_base64: str = Field(..., min_length=1)
    version_number: int = Field(default=1, ge=1, le=50)
    confirmed_amendment: bool = False


class BundleAssessRequest(BaseModel):
    procedure_id: str = Field(default="bundle-upload-1", min_length=2, max_length=128)
    documents: list[BundleDocumentInput] = Field(..., min_length=1, max_length=20)
    question: str | None = Field(default=None, max_length=500)


class AnnotationDecisionRequest(BaseModel):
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
    ]
    reviewer_name: str = Field(..., min_length=2, max_length=128)
    expected_answer: str | None = Field(default=None, max_length=2000)
    evidence_quotation: str | None = Field(default=None, max_length=2000)
    page_number: int | None = Field(default=None, ge=1)
    structural_locator: str | None = Field(default=None, max_length=128)
    comment: str | None = Field(default=None, max_length=1000)


def _decode_b64_safe(b64: str, max_bytes: int = 20 * 1024 * 1024) -> bytes:
    try:
        raw = base64.b64decode(b64, validate=True)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid base64 file content"
        ) from exc
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds 20 MB limit",
        )
    return raw


@commercial_router.get("/sources/coverage")
def get_source_coverage() -> dict[str, Any]:
    """Expose transparent source availability, licensing, and freshness metadata to the UI."""
    reg = SourceRegistry()
    sources = [
        {
            "source_id": s.source_id,
            "name": s.name,
            "owner": s.owner,
            "classification": s.classification,
            "automated_ingestion_permitted": s.automated_ingestion_permitted,
            "license_code": s.license_code,
            "formats": list(s.formats),
            "historical_coverage": s.historical_coverage,
            "notes": s.notes,
        }
        for s in reg.list_all()
    ]
    return {
        "data_categories": ["HISTORICAL", "CURRENT_INTERNATIONAL", "USER_PROVIDED", "SYNTHETIC_TESTS_ONLY"],
        "sources": sources,
    }


@commercial_router.get("/sources/live-metrics")
def get_live_coverage_metrics(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return actual database-calculated coverage, DQ completeness & ER review queue metrics."""
    by_source_rows = db.execute(
        select(
            Tender.source_system,
            func.count(Tender.id),
            func.min(Tender.published_date_local),
            func.max(Tender.published_date_local),
        ).group_by(Tender.source_system)
    ).all()

    domestic_sources = {"data_gov_rs", "jnportal", "official_export", "admin_upload"}
    international_sources = {"ted_europa_v3", "world_bank_procnotices"}

    source_breakdown = []
    domestic_count = 0
    international_count = 0
    for src, cnt, min_d, max_d in by_source_rows:
        category = (
            "INTERNATIONAL_INVOLVING_SERBIA"
            if src in international_sources
            else ("SERBIAN_DOMESTIC" if src in domestic_sources else "OTHER_OR_TEST")
        )
        if category == "INTERNATIONAL_INVOLVING_SERBIA":
            international_count += int(cnt)
        elif category == "SERBIAN_DOMESTIC":
            domestic_count += int(cnt)
        source_breakdown.append(
            {
                "source_system": src,
                "scope": category,
                "procedures_count": int(cnt),
                "earliest_published_date": min_d.isoformat() if min_d else None,
                "latest_published_date": max_d.isoformat() if max_d else None,
            }
        )

    er_pending = list(
        db.scalars(
            select(EntityResolutionCandidate)
            .where(EntityResolutionCandidate.status == "PENDING_REVIEW")
            .limit(25)
        )
    )

    return {
        "totals": {
            "unique_procedures": int(db.scalar(select(func.count()).select_from(Tender)) or 0),
            "notices": int(db.scalar(select(func.count()).select_from(TenderNotice)) or 0),
            "awards": int(db.scalar(select(func.count()).select_from(TenderAward)) or 0),
            "contracts": int(db.scalar(select(func.count()).select_from(Contract)) or 0),
            "suppliers": int(
                db.scalar(
                    select(func.count()).select_from(Company).where(Company.is_economic_operator.is_(True))
                )
                or 0
            ),
            "contracting_authorities": int(
                db.scalar(
                    select(func.count())
                    .select_from(Company)
                    .where(Company.is_contracting_authority.is_(True))
                )
                or 0
            ),
            "lifecycle_events": int(
                db.scalar(select(func.count()).select_from(ProcurementLifecycleEvent)) or 0
            ),
        },
        "scope_split": {
            "serbian_domestic_procedures": domestic_count,
            "international_serbia_procedures": international_count,
        },
        "missing_fields": {
            "tenders_missing_cpv": int(
                db.scalar(select(func.count()).select_from(Tender).where(Tender.primary_cpv_code.is_(None)))
                or 0
            ),
            "tenders_missing_estimated_value": int(
                db.scalar(select(func.count()).select_from(Tender).where(Tender.estimated_value.is_(None)))
                or 0
            ),
            "tenders_missing_published_date": int(
                db.scalar(
                    select(func.count()).select_from(Tender).where(Tender.published_date_local.is_(None))
                )
                or 0
            ),
        },
        "source_breakdown": source_breakdown,
        "entity_resolution_review_queue": {
            "pending_count": len(er_pending),
            "items": [
                {
                    "id": str(c.id),
                    "left_company_id": str(c.left_company_id),
                    "right_company_id": str(c.right_company_id),
                    "confidence_score": c.confidence_score,
                    "evidence": c.match_evidence_json,
                    "status": c.status,
                }
                for c in er_pending
            ],
        },
    }


@commercial_router.get(
    "/admin/dq-coverage",
    dependencies=[Depends(require_admin_token)],
)
def get_admin_dq_coverage(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Protected operational DQ audit combining live DB metrics with quarantine & freshness."""
    return run_data_quality_audit(db, source_system="all", persist=False)


@commercial_router.post(
    "/admin/uploads/export",
    dependencies=[Depends(require_admin_token)],
)
def post_admin_export_upload(payload: ExportUploadRequest) -> dict[str, Any]:
    """Validate and parse an authorized CSV/XLSX/JSON/XML/PDF export returning an ingestion manifest."""
    raw = _decode_b64_safe(payload.content_base64)
    suffix = Path(payload.filename).suffix.lower()
    if suffix not in {".csv", ".xlsx", ".json", ".xml", ".pdf"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported export format: {suffix}",
        )
    with tempfile.TemporaryDirectory() as tmpdir:
        safe_name = Path(payload.filename).name
        file_path = Path(tmpdir) / safe_name
        file_path.write_bytes(raw)
        adapter = LocalExportAdapter(
            file_path,
            source_system=payload.source_system,
            natural_id_field=payload.natural_id_field,
        )
        try:
            records, manifest = adapter.parse_with_manifest()
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Export parsing failed: {exc}",
            ) from exc
    return {
        "manifest": manifest.to_dict(),
        "preview_ids": [r.source_natural_id for r in records[:10]],
    }


@commercial_router.get("/eval/annotations")
def list_eval_annotations() -> dict[str, Any]:
    store = AnnotationStore(_DEFAULT_ANNOTATIONS_PATH)
    items = store.list_all()
    return {
        "total": len(items),
        "approved": sum(1 for i in items if i.human_approved),
        "target_questions": 100,
        "items": [i.to_dict() for i in items],
    }


@commercial_router.post(
    "/eval/annotations",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin_token)],
)
def create_eval_annotation(payload: AnnotationCreateRequest) -> dict[str, Any]:
    store = AnnotationStore(_DEFAULT_ANNOTATIONS_PATH)
    rec = store.add(
        question=payload.question,
        script=payload.script,
        expected_answer=payload.expected_answer,
        document_id=payload.document_id,
        page_number=payload.page_number,
        evidence_quotation=payload.evidence_quotation,
        reviewer_name=payload.reviewer_name,
        reviewer_comment=payload.reviewer_comment,
        should_abstain=payload.should_abstain,
    )
    return rec.to_dict()


@commercial_router.post(
    "/eval/annotations/{record_id}/approve",
    dependencies=[Depends(require_admin_token)],
)
def approve_eval_annotation(record_id: str, payload: AnnotationApproveRequest) -> dict[str, Any]:
    store = AnnotationStore(_DEFAULT_ANNOTATIONS_PATH)
    try:
        rec = store.approve(record_id, reviewer_name=payload.reviewer_name, comment=payload.comment)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Annotation not found") from exc
    return rec.to_dict()


@commercial_router.get("/eval/export")
def export_eval_dataset(
    fmt: Literal["json", "csv"] = "json",
    mode: Literal["lexical", "semantic", "hybrid"] = "hybrid",
    db: Session = Depends(get_db),
) -> Response:
    store = AnnotationStore(_DEFAULT_ANNOTATIONS_PATH)
    items = store.list_all()
    if fmt == "csv":
        return Response(
            content=export_annotations_csv(items),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="eval_annotations.csv"'},
        )
    report = evaluate_approved_annotations(db, items, mode=mode)
    return Response(
        content=export_eval_report_json(report),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="eval_report.json"'},
    )


@commercial_router.post("/commercial/assess-document")
def post_assess_document(payload: DocumentAssessRequest) -> dict[str, Any]:
    """Document-based Commercial MVP assessment (independent of live portal ingestion)."""
    raw = _decode_b64_safe(payload.content_base64)
    profile = CompanyAssessmentProfile(
        company_name=payload.company_name,
        certifications_held=payload.certifications_held,
        cpv_prefixes=payload.cpv_prefixes,
        years_experience=payload.years_experience,
        has_bank_guarantee_capacity=payload.has_bank_guarantee_capacity,
    )
    try:
        report = assess_tender_document(filename=payload.filename, data=raw, profile=profile)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Document assessment failed: {exc}",
        ) from exc
    report["markdown_report"] = render_assessment_markdown(report)
    return report


@commercial_router.post("/commercial/ask-document")
def post_ask_document(payload: DocumentAskRequest) -> dict[str, Any]:
    """Ask citation-grounded questions directly against an uploaded tender document."""
    raw = _decode_b64_safe(payload.content_base64)
    try:
        full_text, _status, _pages, _segs = parse_uploaded_bytes(payload.filename, raw)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Document parsing failed: {exc}",
        ) from exc
    return ask_uploaded_document(
        document_id=f"upload-{Path(payload.filename).name}",
        filename=payload.filename,
        text=full_text,
        question=payload.question,
    )


@commercial_router.post(
    "/eval/annotations/{record_id}/decision",
    dependencies=[Depends(require_admin_token)],
)
def post_eval_annotation_decision(
    record_id: str, payload: AnnotationDecisionRequest
) -> dict[str, Any]:
    """Apply explicit APPROVE, REJECT, or CORRECT human decision with audit trail (`P14-T13`)."""
    store = AnnotationStore(_DEFAULT_ANNOTATIONS_PATH)
    try:
        rec = store.apply_review_decision(
            record_id,
            action=payload.action,
            reviewer_name=payload.reviewer_name,
            expected_answer=payload.expected_answer,
            evidence_quotation=payload.evidence_quotation,
            page_number=payload.page_number,
            structural_locator=payload.structural_locator,
            comment=payload.comment,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Annotation not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return rec.to_dict()


@commercial_router.post("/commercial/assess-bundle")
def post_assess_bundle(payload: BundleAssessRequest) -> dict[str, Any]:
    """Phase 14 multi-document bundle assessment, 14-cat requirements, amendment diff & grounded Q&A."""
    bundle = ProcurementBundle(bundle_id=f"bnd-{payload.procedure_id}", procedure_id=payload.procedure_id)
    doc_summaries: list[dict[str, Any]] = []
    reqs_by_doc: list[tuple[bool, list[Any]]] = []

    for idx, item in enumerate(payload.documents, start=1):
        raw = _decode_b64_safe(item.content_base64)
        try:
            full_text, parse_status, pages, _segs = parse_uploaded_bytes(item.filename, raw)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Parsing failed for {item.filename}: {exc}",
            ) from exc
        ext = Path(item.filename).suffix.lower().lstrip(".") or "txt"
        bdoc = bundle.add_document(
            document_id=f"{payload.procedure_id}-doc-{idx}",
            filename=Path(item.filename).name,
            text=full_text,
            content_format=ext,
            version_number=item.version_number,
            page_number=1 if ext == "pdf" else None,
        )
        doc_reqs = extract_canonical_requirements(bdoc.chunks)
        reqs_by_doc.append((item.confirmed_amendment, doc_reqs))
        doc_summaries.append(
            {
                "document_id": bdoc.document_id,
                "filename": bdoc.filename,
                "category": bdoc.document_category,
                "version_number": bdoc.version_number,
                "parse_status": parse_status,
                "pages": pages,
                "chunk_count": len(bdoc.chunks),
                "requirement_count": len(doc_reqs),
                "content_sha256": bdoc.content_sha256,
            }
        )

    all_chunks = [c for d in bundle.documents for c in d.chunks]
    all_reqs = [r for _, rs in reqs_by_doc for r in rs]

    amendment_diff: dict[str, Any] | None = None
    if len(reqs_by_doc) >= 2:
        confirmed = reqs_by_doc[-1][0]
        amendment_diff = diff_requirement_sets(
            reqs_by_doc[0][1], reqs_by_doc[-1][1], confirmed_amendment=confirmed
        )

    qa_result: dict[str, Any] | None = None
    if payload.question and payload.question.strip():
        qa_result = answer_grounded_v2(
            question=payload.question.strip(),
            procedure_id=payload.procedure_id,
            chunks=all_chunks,
        )

    return {
        "bundle_id": bundle.bundle_id,
        "procedure_id": bundle.procedure_id,
        "documents": doc_summaries,
        "total_chunks": len(all_chunks),
        "total_requirements": len(all_reqs),
        "requirements": [r.to_dict() for r in all_reqs],
        "amendment_comparison": amendment_diff,
        "grounded_qa": qa_result,
        "missing_information": [
            "Proverite da li su svi prilozi i naknadna pojašnjenja uključeni u paket."
        ]
        if len(bundle.documents) < 2
        else [],
    }
