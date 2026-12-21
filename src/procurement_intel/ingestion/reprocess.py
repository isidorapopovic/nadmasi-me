"""Phase 3 backfill and immutable raw-artifact reprocessing workflows."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.meta import FailedIngestionRecord, RawArtifact
from procurement_intel.extraction import extract_tender_detail, persist_extracted_tender
from procurement_intel.repositories.meta import IngestionMetaRepository
from procurement_intel.sources.protocol import RawSourceRecord
from procurement_intel.storage import LocalRawArtifactStore


@dataclass(frozen=True)
class BackfillSummary:
    source_system: str
    from_date: date | None
    to_date: date | None
    dry_run: bool
    matched_records: int
    processed_records: int
    inserted: int
    updated: int
    unchanged: int
    failed: int


@dataclass(frozen=True)
class ReprocessSummary:
    source_system: str | None
    batch_id: str | None
    failed_only: bool
    dry_run: bool
    artifacts_found: int
    reprocessed_ok: int
    reprocessed_failed: int


def _parse_record_date(payload: dict[str, Any]) -> date | None:
    for key in ("published_date_local", "published_date", "PublishDate", "datum_objave"):
        val = payload.get(key)
        if not val:
            continue
        if isinstance(val, date) and not isinstance(val, datetime):
            return val
        if isinstance(val, datetime):
            return val.date()
        text = str(val).strip()
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(text[:19], fmt).date()
            except ValueError:
                continue
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            continue
    return None


def run_backfill(
    *,
    session: Session,
    raw_store: LocalRawArtifactStore,
    source_system: str,
    records: list[RawSourceRecord],
    from_date: date | None = None,
    to_date: date | None = None,
    dry_run: bool = False,
) -> BackfillSummary:
    """Idempotently backfill historical records within an optional date window."""
    matched: list[RawSourceRecord] = []
    for rec in records:
        rec_date = _parse_record_date(rec.payload)
        if from_date and rec_date and rec_date < from_date:
            continue
        if to_date and rec_date and rec_date > to_date:
            continue
        matched.append(rec)

    if dry_run:
        return BackfillSummary(
            source_system=source_system,
            from_date=from_date,
            to_date=to_date,
            dry_run=True,
            matched_records=len(matched),
            processed_records=0,
            inserted=0,
            updated=0,
            unchanged=0,
            failed=0,
        )

    run_repo = IngestionMetaRepository(session)
    run = run_repo.create_run(
        run_type="backfill",
        source_system=source_system,
        entity_type="tender",
    )

    inserted = updated = unchanged = failed = 0
    for rec in matched:
        try:
            detail = extract_tender_detail(rec)
            result = persist_extracted_tender(
                session=session,
                raw_store=raw_store,
                extracted=detail,
                raw_payload=rec.payload,
                run_type="backfill",
            )
            inserted += result.inserted
            updated += result.updated
            unchanged += result.unchanged
            failed += result.failed
        except Exception:
            failed += 1

    status = "SUCCEEDED" if failed == 0 else ("PARTIAL" if (inserted + updated + unchanged) > 0 else "FAILED")
    run_repo.finish_run(
        run,
        status=status,
        records_fetched=len(matched),
        records_inserted=inserted,
        records_updated=updated,
        records_failed=failed,
    )
    return BackfillSummary(
        source_system=source_system,
        from_date=from_date,
        to_date=to_date,
        dry_run=False,
        matched_records=len(matched),
        processed_records=inserted + updated + unchanged,
        inserted=inserted,
        updated=updated,
        unchanged=unchanged,
        failed=failed,
    )


def reprocess_raw_artifacts(
    *,
    session: Session,
    raw_store: LocalRawArtifactStore,
    source_system: str | None = None,
    batch_id: str | None = None,
    failed_only: bool = False,
    dry_run: bool = False,
) -> ReprocessSummary:
    """Replay immutable raw artifacts from disk without modifying or deleting originals."""
    if failed_only:
        stmt = select(FailedIngestionRecord).where(FailedIngestionRecord.status == "OPEN")
        if source_system:
            stmt = stmt.where(FailedIngestionRecord.source_system == source_system)
        failed_rows = list(session.scalars(stmt))
        if dry_run:
            return ReprocessSummary(
                source_system=source_system,
                batch_id=batch_id,
                failed_only=True,
                dry_run=True,
                artifacts_found=len(failed_rows),
                reprocessed_ok=0,
                reprocessed_failed=0,
            )
        run_repo = IngestionMetaRepository(session)
        run = run_repo.create_run(
            run_type="reprocess",
            source_system=source_system or "all",
            entity_type="tender",
        )
        ok = err = 0
        for row in failed_rows:
            try:
                payload = row.raw_payload_json or {}
                if not payload and row.raw_artifact_id:
                    art = session.get(RawArtifact, row.raw_artifact_id)
                    if art and Path(art.storage_path).exists():
                        payload = json.loads(Path(art.storage_path).read_text(encoding="utf-8"))
                rec = RawSourceRecord(
                    source_system=row.source_system,
                    entity_type=row.entity_type,
                    source_natural_id=row.source_natural_id or str(row.id),
                    payload=payload,
                    source_url=None,
                    fetched_at_utc=datetime.now(UTC),
                )
                detail = extract_tender_detail(rec)
                persist_extracted_tender(
                    session=session,
                    raw_store=raw_store,
                    extracted=detail,
                    raw_payload=rec.payload,
                    run_type="reprocess",
                )
                row.status = "RESOLVED"
                row.resolved_at_utc = datetime.now(UTC)
                ok += 1
            except Exception:
                row.retry_count += 1
                err += 1
        run_repo.finish_run(
            run,
            status="SUCCEEDED" if err == 0 else "PARTIAL",
            records_fetched=len(failed_rows),
            records_inserted=ok,
            records_failed=err,
        )
        return ReprocessSummary(
            source_system=source_system,
            batch_id=batch_id,
            failed_only=True,
            dry_run=False,
            artifacts_found=len(failed_rows),
            reprocessed_ok=ok,
            reprocessed_failed=err,
        )

    stmt_art = select(RawArtifact)
    if source_system:
        stmt_art = stmt_art.where(RawArtifact.source_system == source_system)
    if batch_id:
        stmt_art = stmt_art.where(RawArtifact.run_id == UUID(batch_id))
    artifacts = list(session.scalars(stmt_art))

    if dry_run:
        return ReprocessSummary(
            source_system=source_system,
            batch_id=batch_id,
            failed_only=False,
            dry_run=True,
            artifacts_found=len(artifacts),
            reprocessed_ok=0,
            reprocessed_failed=0,
        )

    run_repo = IngestionMetaRepository(session)
    run = run_repo.create_run(
        run_type="reprocess",
        source_system=source_system or "all",
        entity_type="tender",
    )
    ok = err = 0
    for art in artifacts:
        try:
            path = Path(art.storage_path)
            if not path.is_absolute():
                path = raw_store._base_dir / path
            if not path.exists():
                err += 1
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                err += 1
                continue
            rec = RawSourceRecord(
                source_system=art.source_system,
                entity_type=art.entity_type,
                source_natural_id=art.source_natural_id,
                payload=payload,
                source_url=art.source_url,
                fetched_at_utc=art.fetched_at_utc,
            )
            detail = extract_tender_detail(rec)
            persist_extracted_tender(
                session=session,
                raw_store=raw_store,
                extracted=detail,
                raw_payload=rec.payload,
                run_type="reprocess",
            )
            ok += 1
        except Exception:
            err += 1
    run_repo.finish_run(
        run,
        status="SUCCEEDED" if err == 0 else ("PARTIAL" if ok > 0 else "FAILED"),
        records_fetched=len(artifacts),
        records_updated=ok,
        records_failed=err,
    )
    return ReprocessSummary(
        source_system=source_system,
        batch_id=batch_id,
        failed_only=False,
        dry_run=False,
        artifacts_found=len(artifacts),
        reprocessed_ok=ok,
        reprocessed_failed=err,
    )
