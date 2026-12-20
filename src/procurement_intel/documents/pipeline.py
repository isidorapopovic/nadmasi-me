"""Separated store -> parse -> extract -> load document processing pipeline.

Failures are strictly isolated to `core.document_extractions` so a corrupt or
unsupported document NEVER blocks or rolls back basic tender ingestion.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import TenderDocument
from procurement_intel.db.models.documents import (
    DocumentExtraction,
    DocumentVersion,
    ExtractedRequirement,
)
from procurement_intel.documents.adapters import select_adapter
from procurement_intel.documents.extractor import detect_script, extract_requirements_deterministic
from procurement_intel.documents.safety import (
    MAX_DOCUMENT_BYTES_DEFAULT,
    UnsafeDocumentError,
    detect_magic_type,
    safe_document_path,
    validate_file_size,
    validate_safe_extension,
)
from procurement_intel.hashing import sha256_bytes
from procurement_intel.pipeline.loader import normalize_text


@dataclass(frozen=True)
class DocumentProcessResult:
    document_id: UUID
    extraction_id: UUID | None
    status: str
    content_sha256: str | None
    version_number: int | None
    deduplicated: bool
    requirements_found: int = 0


def process_document_bytes(
    *,
    session: Session,
    document: TenderDocument,
    data: bytes,
    storage_root: Path | str,
    max_bytes: int = MAX_DOCUMENT_BYTES_DEFAULT,
    use_ocr: bool = False,
) -> DocumentProcessResult:
    """Safely persist, version, parse, extract requirements, and load results."""
    try:
        ext = validate_safe_extension(document.original_filename)
        validate_file_size(len(data), max_bytes=max_bytes)
        magic = detect_magic_type(data, ext)
    except UnsafeDocumentError as exc:
        extraction = DocumentExtraction(
            id=uuid4(),
            document_id=document.id,
            extractor_engine="safety_guard",
            extraction_status="UNSUPPORTED",
            error_message=str(exc),
            extracted_at_utc=datetime.now(tz=UTC),
        )
        document.download_status = "SKIPPED_TYPE"
        session.add(extraction)
        session.flush()
        return DocumentProcessResult(
            document_id=document.id,
            extraction_id=extraction.id,
            status="UNSUPPORTED",
            content_sha256=None,
            version_number=None,
            deduplicated=False,
        )

    digest = sha256_bytes(data)
    target = safe_document_path(Path(storage_root), digest, ext or f".{magic}")
    deduplicated = False

    existing_ver = session.execute(
        select(DocumentVersion).where(
            DocumentVersion.document_id == document.id,
            DocumentVersion.content_sha256 == digest,
        )
    ).scalar_one_or_none()

    if existing_ver is not None:
        deduplicated = True
        version_number = existing_ver.version_number
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(data)
        max_ver = session.execute(
            select(func.max(DocumentVersion.version_number)).where(
                DocumentVersion.document_id == document.id
            )
        ).scalar_one_or_none()
        version_number = (max_ver or 0) + 1
        session.add(
            DocumentVersion(
                id=uuid4(),
                document_id=document.id,
                version_number=version_number,
                content_sha256=digest,
                byte_size=len(data),
                local_storage_path=str(target),
                observed_at_utc=datetime.now(tz=UTC),
            )
        )
        document.content_sha256 = digest
        document.byte_size = len(data)
        document.local_storage_path = str(target)
        document.download_status = "DOWNLOADED"
        session.flush()

    adapter = select_adapter(magic, use_ocr=use_ocr)
    parsed = adapter.parse(data, filename=document.original_filename)
    full_text = parsed.full_text

    extraction = DocumentExtraction(
        id=uuid4(),
        document_id=document.id,
        extractor_engine=parsed.extractor_engine,
        page_count=parsed.page_count,
        sheet_count=parsed.sheet_count,
        ocr_used=parsed.ocr_used,
        script_detected=detect_script(full_text),
        extracted_text_raw=full_text or None,
        extracted_text_normalized=normalize_text(full_text) if full_text else None,
        segments_json=[
            {"page_number": s.page_number, "sheet_name": s.sheet_name, "text_len": len(s.text)}
            for s in parsed.segments
        ],
        extraction_status=parsed.status,
        error_message=parsed.error_message,
        extracted_at_utc=datetime.now(tz=UTC),
    )
    session.add(extraction)
    session.flush()

    reqs_count = 0
    if parsed.status == "SUCCEEDED":
        req_matches = extract_requirements_deterministic(parsed)
        for m in req_matches:
            session.add(
                ExtractedRequirement(
                    id=uuid4(),
                    document_id=document.id,
                    extraction_id=extraction.id,
                    category=m.category,
                    page_number=m.page_number,
                    sheet_name=m.sheet_name,
                    matched_text_raw=m.matched_text_raw,
                    extraction_method="deterministic_regex",
                    extracted_at_utc=datetime.now(tz=UTC),
                )
            )
            reqs_count += 1
        session.flush()

    return DocumentProcessResult(
        document_id=document.id,
        extraction_id=extraction.id,
        status=parsed.status,
        content_sha256=digest,
        version_number=version_number,
        deduplicated=deduplicated,
        requirements_found=reqs_count,
    )
