"""Separated validate -> transform -> load pipeline for Phase 1.

Accepts raw JSON bundle bytes (e.g. from local synthetic fixture files).
Contains ZERO live network/scraping logic (deferred to Phase 2).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, TypeVar
from uuid import UUID

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from procurement_intel.hashing import sha256_payload
from procurement_intel.repositories import IngestionMetaRepository, ProcurementRepository
from procurement_intel.storage import ArtifactMetadata, RawArtifactStore
from procurement_intel.validation import (
    CompanyIn,
    ContractIn,
    TenderAwardIn,
    TenderBidIn,
    TenderDocumentIn,
    TenderIn,
    TenderLotIn,
    TenderNoticeIn,
)

TModel = TypeVar("TModel", bound=BaseModel)

# Lightweight Serbian Cyrillic -> Latin digraph-safe mapping for search normalization only.
# Raw official text is NEVER modified. Full linguistic suite lands in Phase 2 (`srpski-tekst`).
_CYR_TO_LATN = str.maketrans(
    {
        "А": "A", "Б": "B", "В": "V", "Г": "G", "Д": "D", "Ђ": "Đ", "Е": "E",
        "Ж": "Ž", "З": "Z", "И": "I", "Ј": "J", "К": "K", "Л": "L", "М": "M",
        "Н": "N", "О": "O", "П": "P", "Р": "R", "С": "S", "Т": "T", "Ћ": "Ć",
        "У": "U", "Ф": "F", "Х": "H", "Ц": "C", "Ч": "Č", "Ш": "Š",
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e",
        "ж": "ž", "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "ć",
        "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "č", "ш": "š",
    }
)
_CYR_DIGRAPHS = (
    ("Љ", "Lj"), ("Њ", "Nj"), ("Џ", "Dž"),
    ("љ", "lj"), ("њ", "nj"), ("џ", "dž"),
)


def normalize_text(raw: str | None) -> str | None:
    """Create lowercase Latin search string without mutating raw source text."""
    if raw is None:
        return None
    text = raw
    for src, dst in _CYR_DIGRAPHS:
        text = text.replace(src, dst)
    text = text.translate(_CYR_TO_LATN)
    return " ".join(text.lower().split())


@dataclass
class LoadStats:
    """Summary metrics recorded for an ingestion bundle load."""

    run_id: UUID
    artifact_id: UUID | None = None
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)


def _record_stat(stats: LoadStats, action: str) -> None:
    if action == "inserted":
        stats.inserted += 1
    elif action == "updated":
        stats.updated += 1
    else:
        stats.unchanged += 1


def _validate_list(
    raw_items: list[dict[str, Any]],
    schema_cls: type[TModel],
    entity_type: str,
    source_system: str,
    run_id: UUID,
    raw_artifact_id: UUID | None,
    meta_repo: IngestionMetaRepository,
    stats: LoadStats,
) -> list[tuple[TModel, str]]:
    validated: list[tuple[TModel, str]] = []
    for item in raw_items:
        try:
            model = schema_cls.model_validate(item)
            validated.append((model, sha256_payload(item)))
        except ValidationError as exc:
            stats.failed += 1
            msg = str(exc)
            stats.errors.append(f"{entity_type}: {msg}")
            meta_repo.record_failure(
                run_id=run_id,
                raw_artifact_id=raw_artifact_id,
                source_system=source_system,
                entity_type=entity_type,
                source_natural_id=str(item.get("source_natural_id"))
                if item.get("source_natural_id") is not None
                else None,
                source_url=item.get("source_url"),
                error_class="ValidationError",
                error_message=msg,
                raw_payload=item,
            )
    return validated


def ingest_bundle_bytes(
    *,
    session: Session,
    raw_store: RawArtifactStore,
    raw_bytes: bytes,
    source_system: str,
    bundle_natural_id: str,
    run_type: str = "synthetic_test",
    source_url: str | None = None,
) -> LoadStats:
    """Archive raw bytes, validate entities, transform, and load idempotently."""
    meta_repo = IngestionMetaRepository(session)
    proc_repo = ProcurementRepository(session)

    run = meta_repo.create_run(
        run_type=run_type,
        source_system=source_system,
        entity_type="bundle",
    )
    artifact_ref = raw_store.put(
        ArtifactMetadata(
            run_id=run.id,
            source_system=source_system,
            entity_type="bundle",
            source_natural_id=bundle_natural_id,
            source_url=source_url,
            content_type="application/json",
            fetched_at_utc=datetime.now(tz=UTC),
            extension="json",
        ),
        raw_bytes,
    )
    stats = LoadStats(run_id=run.id, artifact_id=artifact_ref.artifact_id)
    bundle = json.loads(raw_bytes.decode("utf-8"))

    # Stage 1: Validate (quarantining invalid items without crashing valid rows)
    companies = _validate_list(
        bundle.get("companies", []), CompanyIn, "company", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    tenders = _validate_list(
        bundle.get("tenders", []), TenderIn, "tender", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    notices = _validate_list(
        bundle.get("tender_notices", []), TenderNoticeIn, "tender_notice", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    lots = _validate_list(
        bundle.get("tender_lots", []), TenderLotIn, "tender_lot", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    bids = _validate_list(
        bundle.get("tender_bids", []), TenderBidIn, "tender_bid", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    awards = _validate_list(
        bundle.get("tender_awards", []), TenderAwardIn, "tender_award", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    contracts = _validate_list(
        bundle.get("contracts", []), ContractIn, "contract", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )
    documents = _validate_list(
        bundle.get("tender_documents", []), TenderDocumentIn, "tender_document", source_system, run.id, artifact_ref.artifact_id, meta_repo, stats
    )

    company_ids: dict[str, UUID] = {}
    tender_ids: dict[str, UUID] = {}
    lot_ids: dict[tuple[str, str], UUID] = {}
    notice_ids: dict[str, UUID] = {}
    bid_ids: dict[str, UUID] = {}
    award_ids: dict[str, UUID] = {}
    contract_ids: dict[str, UUID] = {}

    # Stage 2 & 3: Transform + Load in FK-safe order
    for model, digest in companies:
        values = model.model_dump() | {
            "legal_name_normalized": normalize_text(model.legal_name_raw),
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_company(values)
        company_ids[model.source_natural_id] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in tenders:
        ca_nat = model.contracting_authority_natural_id
        ca_id = company_ids.get(ca_nat) if ca_nat else None
        if ca_nat and ca_id is None:
            found_ca = proc_repo.get_company_by_natural_id(model.source_system, ca_nat)
            ca_id = found_ca.id if found_ca else None
        data = model.model_dump(exclude={"contracting_authority_natural_id"}) | {
            "contracting_authority_id": ca_id,
            "title_normalized": normalize_text(model.title_raw),
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_tender(data)
        tender_ids[model.source_natural_id] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in notices:
        t_id = tender_ids.get(model.tender_natural_id) if model.tender_natural_id else None
        data = model.model_dump(exclude={"tender_natural_id"}) | {
            "tender_id": t_id,
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_notice(data)
        notice_ids[model.source_natural_id] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in lots:
        t_id = tender_ids[model.tender_natural_id]
        data = model.model_dump(exclude={"tender_natural_id"}) | {
            "tender_id": t_id,
            "title_normalized": normalize_text(model.title_raw),
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_lot(data)
        lot_ids[(model.tender_natural_id, model.source_natural_id)] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in bids:
        t_id = tender_ids[model.tender_natural_id]
        l_id = lot_ids.get((model.tender_natural_id, model.lot_natural_id)) if model.lot_natural_id else None
        b_id = company_ids.get(model.bidder_company_natural_id) if model.bidder_company_natural_id else None
        data = model.model_dump(
            exclude={"tender_natural_id", "lot_natural_id", "bidder_company_natural_id"}
        ) | {
            "tender_id": t_id,
            "lot_id": l_id,
            "bidder_company_id": b_id,
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_bid(data)
        bid_ids[model.source_natural_id] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in awards:
        t_id = tender_ids.get(model.tender_natural_id) if model.tender_natural_id else None
        l_id = (
            lot_ids.get((model.tender_natural_id, model.lot_natural_id))
            if model.tender_natural_id and model.lot_natural_id
            else None
        )
        wb_id = bid_ids.get(model.winning_bid_natural_id) if model.winning_bid_natural_id else None
        wc_id = company_ids.get(model.winning_company_natural_id) if model.winning_company_natural_id else None
        data = model.model_dump(
            exclude={
                "tender_natural_id",
                "lot_natural_id",
                "winning_bid_natural_id",
                "winning_company_natural_id",
            }
        ) | {
            "tender_id": t_id,
            "lot_id": l_id,
            "winning_bid_id": wb_id,
            "winning_company_id": wc_id,
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_award(data)
        award_ids[model.source_natural_id] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in contracts:
        t_id = tender_ids.get(model.tender_natural_id) if model.tender_natural_id else None
        l_id = (
            lot_ids.get((model.tender_natural_id, model.lot_natural_id))
            if model.tender_natural_id and model.lot_natural_id
            else None
        )
        a_id = award_ids.get(model.award_natural_id) if model.award_natural_id else None
        ca_id = (
            company_ids.get(model.contracting_authority_natural_id)
            if model.contracting_authority_natural_id
            else None
        )
        sup_id = (
            company_ids.get(model.supplier_company_natural_id)
            if model.supplier_company_natural_id
            else None
        )
        data = model.model_dump(
            exclude={
                "tender_natural_id",
                "lot_natural_id",
                "award_natural_id",
                "contracting_authority_natural_id",
                "supplier_company_natural_id",
            }
        ) | {
            "tender_id": t_id,
            "lot_id": l_id,
            "award_id": a_id,
            "contracting_authority_id": ca_id,
            "supplier_company_id": sup_id,
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_contract(data)
        contract_ids[model.source_natural_id] = res.entity_id
        _record_stat(stats, res.action)

    for model, digest in documents:
        t_id = tender_ids.get(model.tender_natural_id) if model.tender_natural_id else None
        n_id = notice_ids.get(model.notice_natural_id) if model.notice_natural_id else None
        c_id = contract_ids.get(model.contract_natural_id) if model.contract_natural_id else None
        data = model.model_dump(
            exclude={"tender_natural_id", "notice_natural_id", "contract_natural_id"}
        ) | {
            "tender_id": t_id,
            "notice_id": n_id,
            "contract_id": c_id,
            "payload_sha256": digest,
            "last_run_id": run.id,
            "raw_artifact_id": artifact_ref.artifact_id,
        }
        res = proc_repo.upsert_document(data)
        _record_stat(stats, res.action)

    total_ok = stats.inserted + stats.updated + stats.unchanged
    run_status = "PARTIAL" if stats.failed > 0 and total_ok > 0 else ("FAILED" if stats.failed > 0 else "SUCCEEDED")
    meta_repo.finish_run(
        run,
        status=run_status,
        records_fetched=total_ok + stats.failed,
        records_staged=total_ok,
        records_inserted=stats.inserted,
        records_updated=stats.updated,
        records_unchanged=stats.unchanged,
        records_failed=stats.failed,
        error_summary={"errors": stats.errors} if stats.errors else None,
    )
    if run_status == "SUCCEEDED":
        meta_repo.upsert_checkpoint(
            source_system=source_system,
            entity_type="bundle",
            last_run_id=run.id,
            last_successful_source_id=bundle_natural_id,
            last_successful_published_at_utc=datetime.now(tz=UTC),
        )
    return stats
