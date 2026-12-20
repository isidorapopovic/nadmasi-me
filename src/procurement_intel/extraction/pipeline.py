"""Integrates Phase 2 extracted tenders directly with the Phase 1 database."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.orm import Session

from procurement_intel.extraction.tender_detail import ExtractedTender
from procurement_intel.hashing import canonical_json_bytes, sha256_payload
from procurement_intel.pipeline.loader import normalize_text
from procurement_intel.repositories import IngestionMetaRepository, ProcurementRepository
from procurement_intel.storage import ArtifactMetadata, RawArtifactStore
from procurement_intel.validation import (
    CompanyIn,
    TenderDocumentIn,
    TenderIn,
    TenderLotIn,
    TenderNoticeIn,
)


@dataclass
class Phase2LoadResult:
    run_id: UUID
    tender_id: UUID | None
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    failed: int = 0


def persist_extracted_tender(
    *,
    session: Session,
    raw_store: RawArtifactStore,
    extracted: ExtractedTender,
    raw_payload: dict[str, object],
    run_type: str = "manual",
) -> Phase2LoadResult:
    """Archive raw payload, validate via Pydantic v2, and upsert into Phase 1 tables."""
    meta_repo = IngestionMetaRepository(session)
    proc_repo = ProcurementRepository(session)
    run = meta_repo.create_run(
        run_type=run_type,
        source_system=extracted.source_system,
        entity_type="tender",
    )
    raw_bytes = canonical_json_bytes(raw_payload)
    art = raw_store.put(
        ArtifactMetadata(
            run_id=run.id,
            source_system=extracted.source_system,
            entity_type="tender",
            source_natural_id=extracted.tender_natural_id,
            source_url=extracted.source_url,
            content_type="application/json",
            fetched_at_utc=datetime.now(tz=UTC),
        ),
        raw_bytes,
    )
    result = Phase2LoadResult(run_id=run.id, tender_id=None)

    def _count(action: str) -> None:
        if action == "inserted":
            result.inserted += 1
        elif action == "updated":
            result.updated += 1
        else:
            result.unchanged += 1

    try:
        buyer_id: UUID | None = None
        if extracted.buyer_name_raw:
            buyer_nat = extracted.buyer_natural_id or f"buyer-{extracted.tender_natural_id}"
            company_model = CompanyIn(
                source_system=extracted.source_system,
                source_natural_id=buyer_nat,
                source_url=extracted.source_url,
                pib=extracted.buyer_pib,
                legal_name_raw=extracted.buyer_name_raw,
                is_contracting_authority=True,
                city_raw=extracted.buyer_location_raw,
            )
            c_dump = company_model.model_dump()
            res_c = proc_repo.upsert_company(
                c_dump
                | {
                    "legal_name_normalized": normalize_text(company_model.legal_name_raw),
                    "payload_sha256": sha256_payload(c_dump),
                    "last_run_id": run.id,
                    "raw_artifact_id": art.artifact_id,
                }
            )
            buyer_id = res_c.entity_id
            _count(res_c.action)

        tender_model = TenderIn(
            source_system=extracted.source_system,
            source_natural_id=extracted.tender_natural_id,
            source_url=extracted.source_url,
            portal_reference_number=extracted.reference_number,
            contracting_authority_natural_id=extracted.buyer_natural_id,
            title_raw=extracted.title_raw,
            description_raw=extracted.procurement_plan_title_raw,
            primary_cpv_code=extracted.cpv_code,
            object_type_code=extracted.procurement_type_code,
            procedure_type_code=extracted.procedure_type_code,
            status_code=extracted.tender_status_code,
            estimated_value=extracted.estimated_value,
            currency=extracted.currency,
            vat_basis=extracted.vat_basis,  # type: ignore[arg-type]
            is_divided_into_lots=bool(extracted.lots),
            is_framework_agreement=extracted.is_framework_agreement,
            published_date_local=extracted.publication_date_local,
            submission_deadline_local_date=extracted.submission_deadline_local_date,
            submission_deadline_at_utc=extracted.submission_deadline_at_utc,
        )
        t_dump = tender_model.model_dump(exclude={"contracting_authority_natural_id"})
        res_t = proc_repo.upsert_tender(
            t_dump
            | {
                "contracting_authority_id": buyer_id,
                "title_normalized": normalize_text(tender_model.title_raw),
                "payload_sha256": sha256_payload(t_dump),
                "last_run_id": run.id,
                "raw_artifact_id": art.artifact_id,
            }
        )
        result.tender_id = res_t.entity_id
        _count(res_t.action)

        for lot in extracted.lots or []:
            lot_model = TenderLotIn(
                source_system=lot.source_system,
                source_natural_id=lot.source_natural_id,
                source_url=lot.source_url,
                tender_natural_id=extracted.tender_natural_id,
                lot_number=lot.lot_number,
                title_raw=lot.title_raw,
                cpv_code=lot.cpv_code,
                estimated_value=lot.estimated_value,
                currency=lot.currency,
                vat_basis=lot.vat_basis,  # type: ignore[arg-type]
                status_code=lot.status_code,
            )
            l_dump = lot_model.model_dump(exclude={"tender_natural_id"})
            res_l = proc_repo.upsert_lot(
                l_dump
                | {
                    "tender_id": result.tender_id,
                    "title_normalized": normalize_text(lot_model.title_raw),
                    "payload_sha256": sha256_payload(l_dump),
                    "last_run_id": run.id,
                    "raw_artifact_id": art.artifact_id,
                }
            )
            _count(res_l.action)

        for notice in extracted.notices or []:
            notice_model = TenderNoticeIn(
                source_system=notice.source_system,
                source_natural_id=notice.source_natural_id,
                source_url=notice.source_url,
                tender_natural_id=extracted.tender_natural_id,
                notice_type_code=notice.notice_type_code,
                notice_number=notice.notice_number,
                title_raw=notice.title_raw,
                published_date_local=notice.published_date_local,
                published_at_utc=notice.published_at_utc,
            )
            n_dump = notice_model.model_dump(exclude={"tender_natural_id"})
            res_n = proc_repo.upsert_notice(
                n_dump
                | {
                    "tender_id": result.tender_id,
                    "payload_sha256": sha256_payload(n_dump),
                    "last_run_id": run.id,
                    "raw_artifact_id": art.artifact_id,
                }
            )
            _count(res_n.action)

        for doc in extracted.documents or []:
            doc_model = TenderDocumentIn(
                source_system=doc.source_system,
                source_natural_id=doc.source_natural_id,
                source_url=doc.source_url,
                tender_natural_id=extracted.tender_natural_id,
                notice_natural_id=doc.notice_natural_id,
                contract_natural_id=doc.contract_natural_id,
                document_category=doc.document_category,
                original_filename=doc.original_filename,
                mime_type=doc.mime_type,
                download_status="PENDING",
            )
            d_dump = doc_model.model_dump(
                exclude={"tender_natural_id", "notice_natural_id", "contract_natural_id"}
            )
            res_d = proc_repo.upsert_document(
                d_dump
                | {
                    "tender_id": result.tender_id,
                    "notice_id": None,
                    "contract_id": None,
                    "payload_sha256": sha256_payload(d_dump),
                    "last_run_id": run.id,
                    "raw_artifact_id": art.artifact_id,
                }
            )
            _count(res_d.action)

        meta_repo.finish_run(
            run,
            status="SUCCEEDED",
            records_fetched=1,
            records_staged=result.inserted + result.updated + result.unchanged,
            records_inserted=result.inserted,
            records_updated=result.updated,
            records_unchanged=result.unchanged,
            records_failed=0,
        )
    except ValidationError as exc:
        result.failed += 1
        meta_repo.record_failure(
            run_id=run.id,
            raw_artifact_id=art.artifact_id,
            source_system=extracted.source_system,
            entity_type="tender",
            source_natural_id=extracted.tender_natural_id,
            source_url=extracted.source_url,
            error_class="ValidationError",
            error_message=str(exc),
            raw_payload=raw_payload,
        )
        meta_repo.finish_run(run, status="FAILED", records_fetched=1, records_failed=1)

    return result
