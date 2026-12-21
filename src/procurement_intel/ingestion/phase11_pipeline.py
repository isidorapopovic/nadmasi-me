"""Phase 11 (`P11-T07`, `P11-T08`) — 10-step orchestrated real-data ingestion pipeline.

Architecture Decision: Uses existing PostgreSQL 16 + Python modular monolith + OS scheduler
(Constitution §1 — zero Airflow/Kafka/Redis overhead).
Steps:
  1. Source discovery (authorized registry check)
  2. Extraction (TED Europa v3 / World Bank with retries & checkpoints)
  3. Immutable raw storage (`LocalRawArtifactStore`)
  4. Pydantic v2 schema validation & quarantine
  5. Canonical normalization
  6. Entity resolution scan (non-destructive manual review queue)
  7. Deduplication (`source_system`, `source_natural_id`, `payload_sha256`)
  8. Transactional DB loading
  9. Lifecycle reconstruction & automated DQ audit (`meta.data_quality_reports`)
  10. Analytics materialized view refresh (`mart.mv_*`)
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from procurement_intel.analytics.lifecycle import reconstruct_all_lifecycles
from procurement_intel.analytics.risk_indicators import refresh_intelligence_marts
from procurement_intel.enrichment.entity_resolution import run_entity_resolution_scan
from procurement_intel.extraction import extract_tender_detail, persist_extracted_tender
from procurement_intel.quality.framework import run_data_quality_audit
from procurement_intel.repositories.meta import IngestionMetaRepository
from procurement_intel.sources import (
    RawSourceRecord,
    SourceRegistry,
    TedEuAdapter,
    WorldBankProcurementAdapter,
)
from procurement_intel.storage import LocalRawArtifactStore


@dataclass(frozen=True)
class PipelineExecutionMetrics:
    run_id: str
    source_system: str
    duration_ms: int
    records_fetched: int
    unique_records: int
    duplicate_records: int
    inserted: int
    updated: int
    unchanged: int
    failed: int
    retries: int
    last_page_checkpoint: int
    lifecycle_events_created: int
    er_candidates_queued: int
    dq_passed_checks: int
    dq_failed_checks: int
    marts_refreshed: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_authorized_source_pipeline(
    *,
    session: Session,
    raw_store: LocalRawArtifactStore,
    source_system: str,
    records_with_pages: list[tuple[int, RawSourceRecord]],
    retry_count: int = 0,
    run_type: str = "daily",
) -> PipelineExecutionMetrics:
    """Execute the 10-step orchestrated pipeline for an authorized source batch."""
    SourceRegistry().assert_permitted(source_system)
    t0 = time.perf_counter()

    meta_repo = IngestionMetaRepository(session)
    run = meta_repo.create_run(
        run_type=run_type,
        source_system=source_system,
        entity_type="tender",
    )

    seen_ids: set[str] = set()
    inserted = updated = unchanged = failed = dup_count = 0
    last_page = 0
    last_nat_id: str | None = None

    for page_no, rec in records_with_pages:
        last_page = max(last_page, page_no)
        if rec.source_natural_id in seen_ids:
            dup_count += 1
            continue
        seen_ids.add(rec.source_natural_id)
        try:
            extracted = extract_tender_detail(rec)
            res = persist_extracted_tender(
                session=session,
                raw_store=raw_store,
                extracted=extracted,
                raw_payload=rec.payload,
                run_type=run_type,
            )
            inserted += res.inserted
            updated += res.updated
            unchanged += res.unchanged
            failed += res.failed
            last_nat_id = rec.source_natural_id
        except Exception:
            failed += 1

    status = "SUCCEEDED" if failed == 0 else ("PARTIAL" if (inserted + updated + unchanged) > 0 else "FAILED")
    meta_repo.finish_run(
        run,
        status=status,
        records_fetched=len(records_with_pages),
        records_inserted=inserted,
        records_updated=updated,
        records_unchanged=unchanged,
        records_failed=failed,
    )
    if status in {"SUCCEEDED", "PARTIAL"} and last_nat_id:
        meta_repo.upsert_checkpoint(
            source_system=source_system,
            entity_type="tender",
            last_run_id=run.id,
            last_successful_cursor=f"page:{last_page}",
            last_successful_source_id=last_nat_id,
            last_successful_published_at_utc=datetime.now(tz=UTC),
        )

    er_stats = run_entity_resolution_scan(session)
    lc_stats = reconstruct_all_lifecycles(session)
    dq_report = run_data_quality_audit(session, source_system=source_system, run_id=run.id, persist=True)
    mart_stats = refresh_intelligence_marts(session)

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    return PipelineExecutionMetrics(
        run_id=str(run.id),
        source_system=source_system,
        duration_ms=elapsed_ms,
        records_fetched=len(records_with_pages),
        unique_records=len(seen_ids),
        duplicate_records=dup_count,
        inserted=inserted,
        updated=updated,
        unchanged=unchanged,
        failed=failed,
        retries=retry_count,
        last_page_checkpoint=last_page,
        lifecycle_events_created=lc_stats["events_created"],
        er_candidates_queued=er_stats["candidates_queued"],
        dq_passed_checks=dq_report["passed_checks"],
        dq_failed_checks=dq_report["failed_checks"],
        marts_refreshed=mart_stats["refreshed_views"],
    )


def ingest_live_ted_and_world_bank(
    *,
    session: Session,
    raw_store: LocalRawArtifactStore,
    ted_pages: int = 2,
    ted_page_size: int = 25,
    wb_pages: int = 2,
    wb_page_size: int = 25,
) -> dict[str, Any]:
    """Live ingestion from authorized TED Europa v3 and World Bank Serbia APIs."""
    ted = TedEuAdapter()
    ted_records = list(ted.iter_backfill(country_code="SRB", page_size=ted_page_size, max_pages=ted_pages))
    ted_metrics = run_authorized_source_pipeline(
        session=session,
        raw_store=raw_store,
        source_system="ted_europa_v3",
        records_with_pages=ted_records,
        retry_count=ted.retry_count,
        run_type="backfill",
    )

    wb = WorldBankProcurementAdapter()
    wb_records = list(wb.iter_serbia_notices(rows=wb_page_size, max_pages=wb_pages))
    wb_metrics = run_authorized_source_pipeline(
        session=session,
        raw_store=raw_store,
        source_system="world_bank_procnotices",
        records_with_pages=wb_records,
        retry_count=wb.retry_count,
        run_type="backfill",
    )

    return {
        "ted_europa_v3": ted_metrics.to_dict(),
        "world_bank_procnotices": wb_metrics.to_dict(),
    }
