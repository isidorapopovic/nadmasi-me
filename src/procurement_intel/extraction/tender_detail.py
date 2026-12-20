"""Tender detail extractor covering all 22 Phase 2 target fields."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from procurement_intel.extraction.documents import ExtractedDocumentMeta, extract_document_metadata
from procurement_intel.extraction.lots import ExtractedLot, extract_lots
from procurement_intel.extraction.notices import ExtractedNotice, extract_notices
from procurement_intel.sources.protocol import RawSourceRecord


@dataclass(frozen=True)
class ExtractedTender:
    """Normalized representation preserving missing values honestly as None."""

    source_system: str
    tender_natural_id: str
    reference_number: str | None
    title_raw: str
    procurement_plan_title_raw: str | None
    buyer_name_raw: str | None
    buyer_location_raw: str | None
    buyer_natural_id: str | None
    buyer_pib: str | None
    cpv_code: str | None
    cpv_description_raw: str | None
    procurement_type_code: str | None
    procedure_type_code: str | None
    procurement_technique_raw: str | None
    is_framework_agreement: bool
    estimated_value: Decimal | None
    currency: str
    vat_basis: str
    publication_date_local: date | None
    submission_deadline_local_date: date | None
    submission_deadline_at_utc: datetime | None
    tender_status_code: str | None
    award_criteria_raw: str | None
    source_url: str | None

    # Optional child collections: None = UNAVAILABLE, [] = CONFIRMED EMPTY
    lots: list[ExtractedLot] | None
    notices: list[ExtractedNotice] | None
    documents: list[ExtractedDocumentMeta] | None


def _opt_date(val: Any) -> date | None:
    if val is None or (isinstance(val, str) and not val.strip()):
        return None
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    return date.fromisoformat(str(val).strip()[:10])


def _opt_dt(val: Any) -> datetime | None:
    if val is None or (isinstance(val, str) and not val.strip()):
        return None
    if isinstance(val, datetime):
        return val
    return datetime.fromisoformat(str(val).strip().replace("Z", "+00:00"))


def _opt_decimal(val: Any) -> Decimal | None:
    if val is None or (isinstance(val, str) and not val.strip()):
        return None
    try:
        return Decimal(str(val).replace(",", ".").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def extract_tender_detail(record: RawSourceRecord) -> ExtractedTender:
    """Extract all 22 requested tender fields without inventing missing values."""
    p = record.payload
    tender_id = str(p.get("source_natural_id") or record.source_natural_id)
    title_raw = str(p["title_raw"])
    technique = p.get("procurement_technique_raw")
    is_fw = bool(
        p.get("is_framework_agreement")
        or (isinstance(technique, str) and "оквирн" in technique.lower())
        or (isinstance(technique, str) and "framework" in technique.lower())
    )

    return ExtractedTender(
        source_system=record.source_system,
        tender_natural_id=tender_id,
        reference_number=p.get("portal_reference_number") or p.get("reference_number"),
        title_raw=title_raw,
        procurement_plan_title_raw=p.get("procurement_plan_title_raw"),
        buyer_name_raw=p.get("buyer_name_raw"),
        buyer_location_raw=p.get("buyer_location_raw"),
        buyer_natural_id=p.get("contracting_authority_natural_id") or p.get("buyer_natural_id"),
        buyer_pib=p.get("buyer_pib"),
        cpv_code=p.get("primary_cpv_code") or p.get("cpv_code"),
        cpv_description_raw=p.get("cpv_description_raw"),
        procurement_type_code=p.get("object_type_code") or p.get("procurement_type_code"),
        procedure_type_code=p.get("procedure_type_code"),
        procurement_technique_raw=technique,
        is_framework_agreement=is_fw,
        estimated_value=_opt_decimal(p.get("estimated_value")),
        currency=str(p.get("currency") or "RSD").upper(),
        vat_basis=str(p.get("vat_basis") or "UNKNOWN"),
        publication_date_local=_opt_date(p.get("published_date_local") or p.get("publication_date")),
        submission_deadline_local_date=_opt_date(p.get("submission_deadline_local_date")),
        submission_deadline_at_utc=_opt_dt(p.get("submission_deadline_at_utc")),
        tender_status_code=p.get("status_code") or p.get("tender_status_code"),
        award_criteria_raw=p.get("award_criteria_raw"),
        source_url=record.source_url or p.get("source_url"),
        lots=extract_lots(p, source_system=record.source_system, tender_natural_id=tender_id),
        notices=extract_notices(
            p, source_system=record.source_system, tender_natural_id=tender_id
        ),
        documents=extract_document_metadata(
            p, source_system=record.source_system, tender_natural_id=tender_id
        ),
    )
