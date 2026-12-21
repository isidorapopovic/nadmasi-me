"""Phase 13 (`P13-T02`–`P13-T09`) — Real multi-entity procurement & document corpus ingestion.

Populates live PostgreSQL 16 with real authorized data from:
1. TED Europa Search API v3 (2024–2026 recent-first Serbia notices, buyers, winners, XML/HTML docs)
2. World Bank Procurement Notices & Contract Awards API (Serbia notices, buyers, winners, CC-BY 4.0 HTML docs)

Persists real rows across:
- `core.tenders`, `core.tender_notices`, `core.companies` (buyers + suppliers),
  `core.tender_awards`, `core.tender_documents` (with SHA-256 archived raw files),
  `core.document_chunks` (indexed for live hybrid search), `core.procurement_lifecycle_events`,
  `core.entity_resolution_candidates`, and `meta.data_quality_reports`.
"""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.analytics.lifecycle import reconstruct_all_lifecycles
from procurement_intel.analytics.risk_indicators import refresh_intelligence_marts
from procurement_intel.db.models.core import (
    Company,
    Tender,
    TenderAward,
    TenderDocument,
    TenderNotice,
)
from procurement_intel.enrichment.entity_resolution import run_entity_resolution_scan
from procurement_intel.extraction import extract_tender_detail, persist_extracted_tender
from procurement_intel.pipeline.loader import normalize_text
from procurement_intel.quality.framework import run_data_quality_audit
from procurement_intel.repositories.meta import IngestionMetaRepository
from procurement_intel.search.hybrid import index_document_chunks
from procurement_intel.sources import (
    RawSourceRecord,
    SourceRegistry,
    TedEuAdapter,
    WorldBankProcurementAdapter,
)
from procurement_intel.storage import ArtifactMetadata, LocalRawArtifactStore

_XML_TAG_RE = re.compile(r"<[^>]+>")


def _upsert_company(
    session: Session,
    *,
    source_system: str,
    legal_name_raw: str,
    run_id: UUID,
    is_buyer: bool,
    is_supplier: bool,
    country_code: str = "RS",
) -> Company:
    clean_name = legal_name_raw.strip()[:250]
    norm = (normalize_text(clean_name) or clean_name.lower())[:250]
    nat_id = f"org-{hashlib.sha256(f'{source_system}:{norm}'.encode()).hexdigest()[:16]}"
    existing = session.scalar(
        select(Company).where(
            Company.source_system == source_system,
            Company.source_natural_id == nat_id,
        )
    )
    if existing is not None:
        if is_buyer:
            existing.is_contracting_authority = True
        if is_supplier:
            existing.is_economic_operator = True
        existing.last_seen_at_utc = datetime.now(tz=UTC)
        return existing

    comp = Company(
        source_system=source_system,
        source_natural_id=nat_id,
        payload_sha256=hashlib.sha256(clean_name.encode("utf-8")).hexdigest(),
        last_run_id=run_id,
        legal_name_raw=clean_name,
        legal_name_normalized=norm,
        is_contracting_authority=is_buyer,
        is_economic_operator=is_supplier,
        country_code=country_code[:2].upper(),
    )
    session.add(comp)
    session.flush()
    return comp


def _upsert_notice(
    session: Session,
    *,
    tender: Tender,
    rec: RawSourceRecord,
    run_id: UUID,
) -> bool:
    nat_id = f"notice-{rec.source_natural_id}"
    exists = session.scalar(
        select(TenderNotice).where(
            TenderNotice.source_system == rec.source_system,
            TenderNotice.source_natural_id == nat_id,
        )
    )
    if exists is not None:
        return False
    session.add(
        TenderNotice(
            source_system=rec.source_system,
            source_natural_id=nat_id,
            source_url=rec.source_url,
            payload_sha256=hashlib.sha256(nat_id.encode("utf-8")).hexdigest(),
            last_run_id=run_id,
            tender_id=tender.id,
            notice_type_code=str(rec.payload.get("notice_type_code") or "CALL_FOR_TENDERS"),
            notice_number=str(rec.payload.get("portal_reference_number") or rec.source_natural_id)[:120],
            title_raw=tender.title_raw,
            published_date_local=tender.published_date_local,
        )
    )
    session.flush()
    return True


def _store_and_index_document(
    session: Session,
    *,
    raw_store: LocalRawArtifactStore,
    tender: Tender,
    source_system: str,
    doc_nat_id: str,
    filename: str,
    source_url: str | None,
    mime_type: str,
    doc_bytes: bytes,
    plain_text: str,
    run_id: UUID,
    category: str = "NOTICE_PDF",
) -> tuple[bool, int]:
    sha = hashlib.sha256(doc_bytes).hexdigest()
    art = raw_store.put(
        ArtifactMetadata(
            run_id=run_id,
            source_system=source_system,
            entity_type="document",
            source_natural_id=doc_nat_id,
            source_url=source_url,
            content_type=mime_type,
            fetched_at_utc=datetime.now(tz=UTC),
        ),
        doc_bytes,
    )
    existing = session.scalar(
        select(TenderDocument).where(
            TenderDocument.source_system == source_system,
            TenderDocument.source_natural_id == doc_nat_id,
        )
    )
    created_doc = False
    if existing is None:
        doc = TenderDocument(
            source_system=source_system,
            source_natural_id=doc_nat_id,
            source_url=source_url,
            payload_sha256=sha,
            last_run_id=run_id,
            raw_artifact_id=art.artifact_id,
            tender_id=tender.id,
            document_category=category,
            original_filename=filename[:250],
            mime_type=mime_type[:120],
            byte_size=len(doc_bytes),
            content_sha256=sha,
            download_status="DOWNLOADED",
        )
        session.add(doc)
        session.flush()
        created_doc = True
    else:
        doc = existing

    chunks_indexed = 0
    if plain_text.strip():
        stats = index_document_chunks(
            session,
            document_id=doc.id,
            text=plain_text[:12000],
            page_number=1,
        )
        chunks_indexed = stats["inserted"] + stats["updated"]
    return created_doc, chunks_indexed


def ingest_phase13_enriched_corpus(
    *,
    session: Session,
    raw_store: LocalRawArtifactStore,
    ted_pages: int = 3,
    ted_page_size: int = 25,
    ted_doc_downloads: int = 35,
    wb_award_pages: int = 4,
    wb_page_size: int = 25,
) -> dict[str, Any]:
    """Execute Phase 13 live ingestion populating procedures, notices, companies, awards, docs & chunks."""
    SourceRegistry().assert_permitted("ted_europa_v3")
    SourceRegistry().assert_permitted("world_bank_procnotices")
    meta_repo = IngestionMetaRepository(session)
    http = requests.Session()
    http.headers["User-Agent"] = "nadmasi-me-p13-corpus/1.0 (+https://nadmasi.me)"

    summary: dict[str, Any] = {
        "ted_2024_2026": {"fetched": 0, "inserted_tenders": 0, "notices": 0, "companies": 0, "awards": 0, "docs_downloaded": 0, "docs_failed": 0, "chunks_indexed": 0},
        "world_bank_awards": {"fetched": 0, "inserted_tenders": 0, "notices": 0, "companies": 0, "awards": 0, "docs_stored": 0, "chunks_indexed": 0},
    }

    # 1. TED Europa 2024–2026 Serbia recent-first backfill
    ted_run = meta_repo.create_run(run_type="backfill", source_system="ted_europa_v3", entity_type="tender")
    ted = TedEuAdapter(session=http)
    ted_recs = list(
        ted.iter_backfill(
            country_code="SRB",
            date_from=date(2024, 1, 1),
            page_size=ted_page_size,
            max_pages=ted_pages,
        )
    )
    summary["ted_2024_2026"]["fetched"] = len(ted_recs)
    docs_attempted = 0
    for _pg, rec in ted_recs:
        extracted = extract_tender_detail(rec)
        res = persist_extracted_tender(
            session=session,
            raw_store=raw_store,
            extracted=extracted,
            raw_payload=rec.payload,
            run_type="backfill",
        )
        summary["ted_2024_2026"]["inserted_tenders"] += res.inserted
        if not res.tender_id:
            continue
        tender = session.get(Tender, res.tender_id)
        if tender is None:
            continue

        if _upsert_notice(session, tender=tender, rec=rec, run_id=ted_run.id):
            summary["ted_2024_2026"]["notices"] += 1

        # Buyers & Winners
        for bname in rec.payload.get("buyer_names") or []:
            comp = _upsert_company(
                session,
                source_system="ted_europa_v3",
                legal_name_raw=bname,
                run_id=ted_run.id,
                is_buyer=True,
                is_supplier=False,
            )
            if tender.contracting_authority_id is None:
                tender.contracting_authority_id = comp.id
            summary["ted_2024_2026"]["companies"] += 1

        for wname in rec.payload.get("winner_names") or []:
            wcomp = _upsert_company(
                session,
                source_system="ted_europa_v3",
                legal_name_raw=wname,
                run_id=ted_run.id,
                is_buyer=False,
                is_supplier=True,
            )
            summary["ted_2024_2026"]["companies"] += 1
            aw_nat = f"ted-aw-{rec.source_natural_id}-{wcomp.source_natural_id}"
            if not session.scalar(
                select(TenderAward).where(
                    TenderAward.source_system == "ted_europa_v3",
                    TenderAward.source_natural_id == aw_nat,
                )
            ):
                session.add(
                    TenderAward(
                        source_system="ted_europa_v3",
                        source_natural_id=aw_nat,
                        payload_sha256=hashlib.sha256(aw_nat.encode()).hexdigest(),
                        last_run_id=ted_run.id,
                        tender_id=tender.id,
                        winning_company_id=wcomp.id,
                        currency="EUR",
                        vat_basis="VAT_EXCLUDED",
                        decision_date_local=tender.published_date_local,
                    )
                )
                summary["ted_2024_2026"]["awards"] += 1

        # Download real TED official XML/HTML document
        doc_url = rec.payload.get("document_download_url")
        if doc_url and docs_attempted < ted_doc_downloads:
            docs_attempted += 1
            try:
                r = http.get(doc_url, timeout=12)
                if r.status_code == 200 and r.content:
                    mime = str(rec.payload.get("document_mime_type") or "application/xml")
                    ext = "xml" if "xml" in mime else ("pdf" if "pdf" in mime else "html")
                    plain = " ".join(_XML_TAG_RE.sub(" ", r.text).split())
                    created_doc, ch_cnt = _store_and_index_document(
                        session,
                        raw_store=raw_store,
                        tender=tender,
                        source_system="ted_europa_v3",
                        doc_nat_id=f"ted-doc-{rec.source_natural_id}",
                        filename=f"ted_{rec.source_natural_id}.{ext}",
                        source_url=doc_url,
                        mime_type=mime,
                        doc_bytes=r.content,
                        plain_text=plain,
                        run_id=ted_run.id,
                        category="NOTICE_PDF",
                    )
                    if created_doc:
                        summary["ted_2024_2026"]["docs_downloaded"] += 1
                    summary["ted_2024_2026"]["chunks_indexed"] += ch_cnt
                else:
                    summary["ted_2024_2026"]["docs_failed"] += 1
            except Exception:
                summary["ted_2024_2026"]["docs_failed"] += 1

    meta_repo.finish_run(
        ted_run,
        status="SUCCEEDED",
        records_fetched=len(ted_recs),
        records_inserted=summary["ted_2024_2026"]["inserted_tenders"],
    )

    # 2. World Bank Serbia Contract Awards (real CC-BY 4.0 full HTML award documents + suppliers + awards)
    wb_run = meta_repo.create_run(
        run_type="backfill", source_system="world_bank_procnotices", entity_type="tender"
    )
    wb = WorldBankProcurementAdapter(session=http)
    wb_recs = list(
        wb.iter_serbia_notices(
            notice_type="Contract Award",
            rows=wb_page_size,
            max_pages=wb_award_pages,
        )
    )
    summary["world_bank_awards"]["fetched"] = len(wb_recs)
    for _pg, rec in wb_recs:
        extracted = extract_tender_detail(rec)
        res = persist_extracted_tender(
            session=session,
            raw_store=raw_store,
            extracted=extracted,
            raw_payload=rec.payload,
            run_type="backfill",
        )
        summary["world_bank_awards"]["inserted_tenders"] += res.inserted
        if not res.tender_id:
            continue
        tender = session.get(Tender, res.tender_id)
        if tender is None:
            continue

        if _upsert_notice(session, tender=tender, rec=rec, run_id=wb_run.id):
            summary["world_bank_awards"]["notices"] += 1

        for bname in rec.payload.get("buyer_names") or []:
            comp = _upsert_company(
                session,
                source_system="world_bank_procnotices",
                legal_name_raw=bname,
                run_id=wb_run.id,
                is_buyer=True,
                is_supplier=False,
            )
            if tender.contracting_authority_id is None:
                tender.contracting_authority_id = comp.id
            summary["world_bank_awards"]["companies"] += 1

        winner_company: Company | None = None
        for wname in rec.payload.get("winner_names") or []:
            winner_company = _upsert_company(
                session,
                source_system="world_bank_procnotices",
                legal_name_raw=wname,
                run_id=wb_run.id,
                is_buyer=False,
                is_supplier=True,
            )
            summary["world_bank_awards"]["companies"] += 1

        aw_nat = f"wb-aw-{rec.source_natural_id}"
        if not session.scalar(
            select(TenderAward).where(
                TenderAward.source_system == "world_bank_procnotices",
                TenderAward.source_natural_id == aw_nat,
            )
        ):
            aw_val = (
                Decimal(str(rec.payload["awarded_value"]))
                if rec.payload.get("awarded_value")
                else None
            )
            session.add(
                TenderAward(
                    source_system="world_bank_procnotices",
                    source_natural_id=aw_nat,
                    payload_sha256=hashlib.sha256(aw_nat.encode()).hexdigest(),
                    last_run_id=wb_run.id,
                    tender_id=tender.id,
                    winning_company_id=winner_company.id if winner_company else None,
                    awarded_value=aw_val,
                    currency=str(rec.payload.get("currency") or "USD"),
                    vat_basis="UNKNOWN",
                    decision_date_local=tender.published_date_local,
                )
            )
            summary["world_bank_awards"]["awards"] += 1

        # Store full official World Bank CC-BY 4.0 notice document + chunk index
        doc_html = rec.payload.get("notice_document_html") or ""
        doc_text = rec.payload.get("notice_document_text") or ""
        if doc_html and doc_text:
            created_doc, ch_cnt = _store_and_index_document(
                session,
                raw_store=raw_store,
                tender=tender,
                source_system="world_bank_procnotices",
                doc_nat_id=f"wb-doc-{rec.source_natural_id}",
                filename=f"wb_award_{rec.source_natural_id}.html",
                source_url=rec.source_url,
                mime_type="text/html",
                doc_bytes=doc_html.encode("utf-8"),
                plain_text=doc_text,
                run_id=wb_run.id,
                category="AWARD_DECISION",
            )
            if created_doc:
                summary["world_bank_awards"]["docs_stored"] += 1
            summary["world_bank_awards"]["chunks_indexed"] += ch_cnt

    meta_repo.finish_run(
        wb_run,
        status="SUCCEEDED",
        records_fetched=len(wb_recs),
        records_inserted=summary["world_bank_awards"]["inserted_tenders"],
    )

    session.flush()
    summary["entity_resolution"] = run_entity_resolution_scan(session)
    summary["lifecycle"] = reconstruct_all_lifecycles(session)
    summary["dq"] = run_data_quality_audit(session, source_system="all", persist=True)
    summary["marts"] = refresh_intelligence_marts(session)
    return summary
