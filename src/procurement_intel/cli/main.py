"""Minimal Phase 1 CLI entrypoint (`health`, `db-check`, `migrate`)."""

from __future__ import annotations

import json
import signal
import sys
import threading
from pathlib import Path

import click
from alembic.config import Config

from alembic import command
from procurement_intel.config import load_settings
from procurement_intel.db import DatabaseSessionManager
from procurement_intel.ingestion import (
    BatchOrchestrator,
    ConcurrentExecutionError,
    RetryManager,
    recover_stale_runs,
)
from procurement_intel.ingestion.reprocess import reprocess_raw_artifacts, run_backfill
from procurement_intel.logging import configure_logging
from procurement_intel.sources import LocalExportAdapter
from procurement_intel.storage import LocalRawArtifactStore


@click.group()
def cli() -> None:
    """Serbian Public Procurement Intelligence Platform CLI (Phase 1)."""


@cli.command("health")
def health_cmd() -> None:
    """Report configuration, raw store writability, and database connectivity as JSON."""
    settings = load_settings()
    configure_logging(settings.log_level, json_output=settings.log_json)
    raw_path = Path(settings.raw_store_path)
    raw_path.mkdir(parents=True, exist_ok=True)

    db_ok = False
    error: str | None = None
    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        db_ok = manager.ping()
    except Exception as exc:  # pragma: no cover - runtime probe
        error = str(exc)
    finally:
        manager.dispose()

    payload = {
        "status": "ok" if db_ok else "degraded",
        "environment": settings.environment,
        "db_connected": db_ok,
        "raw_store_path": str(raw_path),
        "raw_store_exists": raw_path.exists(),
        "system_timezone": settings.system_timezone,
        "business_timezone": settings.business_timezone,
        "error": error,
    }
    click.echo(json.dumps(payload, ensure_ascii=False))
    if not db_ok:
        sys.exit(1)


@cli.command("db-check")
def db_check_cmd() -> None:
    """Check database connectivity and exit non-zero if unreachable."""
    settings = load_settings()
    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        connected = manager.ping()
        click.echo(json.dumps({"db_connected": connected}))
        if not connected:
            sys.exit(1)
    except Exception as exc:
        click.echo(json.dumps({"db_connected": False, "error": type(exc).__name__}))
        sys.exit(1)
    finally:
        manager.dispose()


@cli.command("migrate")
@click.option("--revision", default="head", show_default=True, help="Target Alembic revision.")
def migrate_cmd(revision: str) -> None:
    """Run Alembic migrations using DATABASE_MIGRATOR_URL / DATABASE_URL."""
    settings = load_settings()
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", settings.effective_migrator_url)
    command.upgrade(alembic_cfg, revision)
    click.echo(json.dumps({"migrated_to": revision}))


@cli.command("ingest-daily")
@click.option("--export-file", type=click.Path(exists=True, dir_okay=False), required=True)
@click.option("--source-system", default="official_export", show_default=True)
@click.option("--lookback-hours", default=48, show_default=True, type=int)
def ingest_daily_cmd(export_file: str, source_system: str, lookback_hours: int) -> None:
    """Run incremental discovery/ingestion batch with locking and graceful shutdown."""
    settings = load_settings()
    configure_logging(settings.log_level, json_output=settings.log_json)
    stop_event = threading.Event()

    def _handle_stop(_signum: int, _frame: object) -> None:
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_stop)

    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    adapter = LocalExportAdapter(export_file, source_system=source_system)
    try:
        with manager.session() as session:
            raw_store = LocalRawArtifactStore(
                settings.raw_store_path, session_getter=lambda: session
            )
            orchestrator = BatchOrchestrator(
                session=session,
                raw_store=raw_store,
                pg_engine=manager.engine if not settings.is_sqlite else None,
                lookback_hours=lookback_hours,
                dq_max_failure_rate=settings.dq_max_failure_rate,
                dq_max_consecutive_errors=settings.dq_max_consecutive_errors,
            )
            summary = orchestrator.run_discovery_batch(
                source_system=source_system,
                records=adapter.iter_records(),
                stop_event=stop_event,
            )
        click.echo(
            json.dumps(
                {
                    "run_id": str(summary.run_id),
                    "workflow": summary.workflow,
                    "status": summary.status,
                    "records_fetched": summary.records_fetched,
                    "records_inserted": summary.records_inserted,
                    "records_updated": summary.records_updated,
                    "records_unchanged": summary.records_unchanged,
                    "records_failed": summary.records_failed,
                    "checkpoint_advanced": summary.checkpoint_advanced,
                    "interrupted": summary.interrupted,
                }
            )
        )
        if summary.status in {"FAILED", "FAILED_DQ"}:
            sys.exit(1)
    except ConcurrentExecutionError as exc:
        click.echo(json.dumps({"status": "locked", "error": str(exc)}))
        sys.exit(2)
    finally:
        manager.dispose()


@cli.command("recover-runs")
@click.option("--max-age-minutes", default=120, show_default=True, type=int)
def recover_runs_cmd(max_age_minutes: int) -> None:
    """Mark stale orphaned RUNNING ingestion runs as FAILED without advancing checkpoints."""
    settings = load_settings()
    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        with manager.session() as session:
            recovered = recover_stale_runs(session, max_age_minutes=max_age_minutes)
        click.echo(json.dumps({"recovered_runs": recovered}))
    finally:
        manager.dispose()


@cli.command("replay-failed")
@click.option("--source-system", default=None)
@click.option("--max-retries", default=3, show_default=True, type=int)
def replay_failed_cmd(source_system: str | None, max_retries: int) -> None:
    """Inspect and mark eligible OPEN failed records count (safe dry status)."""
    settings = load_settings()
    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        with manager.session() as session:
            mgr = RetryManager(session, max_retries=max_retries)
            open_rows = mgr.get_open_failures(source_system=source_system)
        click.echo(json.dumps({"eligible_open_failures": len(open_rows)}))
    finally:
        manager.dispose()


@cli.command("backfill")
@click.option("--source", "source_system", default="official_export", show_default=True)
@click.option("--export-file", type=click.Path(exists=True, dir_okay=False), required=True)
@click.option("--from", "from_date", default=None, help="Inclusive start date YYYY-MM-DD.")
@click.option("--to", "to_date", default=None, help="Inclusive end date YYYY-MM-DD.")
@click.option("--dry-run", is_flag=True, default=False, help="Preview matched records without writing.")
def backfill_cmd(
    source_system: str,
    export_file: str,
    from_date: str | None,
    to_date: str | None,
    dry_run: bool,
) -> None:
    """Idempotently backfill historical procurement records within a date range."""
    from datetime import date as _date

    settings = load_settings()
    configure_logging(settings.log_level, json_output=settings.log_json)
    parsed_from = _date.fromisoformat(from_date) if from_date else None
    parsed_to = _date.fromisoformat(to_date) if to_date else None
    adapter = LocalExportAdapter(export_file, source_system=source_system)
    records = list(adapter.iter_records())

    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        with manager.session() as session:
            raw_store = LocalRawArtifactStore(
                settings.raw_store_path, session_getter=lambda: session
            )
            summary = run_backfill(
                session=session,
                raw_store=raw_store,
                source_system=source_system,
                records=records,
                from_date=parsed_from,
                to_date=parsed_to,
                dry_run=dry_run,
            )
        click.echo(
            json.dumps(
                {
                    "source_system": summary.source_system,
                    "from_date": summary.from_date.isoformat() if summary.from_date else None,
                    "to_date": summary.to_date.isoformat() if summary.to_date else None,
                    "dry_run": summary.dry_run,
                    "matched_records": summary.matched_records,
                    "processed_records": summary.processed_records,
                    "inserted": summary.inserted,
                    "updated": summary.updated,
                    "unchanged": summary.unchanged,
                    "failed": summary.failed,
                }
            )
        )
    finally:
        manager.dispose()


@cli.command("reprocess-raw")
@click.option("--source", "source_system", default=None, help="Filter by source system.")
@click.option("--batch-id", default=None, help="Filter by ingestion run UUID.")
@click.option("--failed-only", is_flag=True, default=False, help="Replay only OPEN failed records.")
@click.option("--dry-run", is_flag=True, default=False, help="Preview without modifying DB.")
def reprocess_raw_cmd(
    source_system: str | None,
    batch_id: str | None,
    failed_only: bool,
    dry_run: bool,
) -> None:
    """Reprocess immutable raw artifacts or failed records without destroying originals."""
    settings = load_settings()
    configure_logging(settings.log_level, json_output=settings.log_json)
    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        with manager.session() as session:
            raw_store = LocalRawArtifactStore(
                settings.raw_store_path, session_getter=lambda: session
            )
            summary = reprocess_raw_artifacts(
                session=session,
                raw_store=raw_store,
                source_system=source_system,
                batch_id=batch_id,
                failed_only=failed_only,
                dry_run=dry_run,
            )
        click.echo(
            json.dumps(
                {
                    "source_system": summary.source_system,
                    "batch_id": summary.batch_id,
                    "failed_only": summary.failed_only,
                    "dry_run": summary.dry_run,
                    "artifacts_found": summary.artifacts_found,
                    "reprocessed_ok": summary.reprocessed_ok,
                    "reprocessed_failed": summary.reprocessed_failed,
                }
            )
        )
    finally:
        manager.dispose()


@cli.command("ingest-live-authorized")
@click.option("--ted-pages", default=2, show_default=True, type=int)
@click.option("--ted-page-size", default=25, show_default=True, type=int)
@click.option("--wb-pages", default=2, show_default=True, type=int)
@click.option("--wb-page-size", default=25, show_default=True, type=int)
def ingest_live_authorized_cmd(
    ted_pages: int, ted_page_size: int, wb_pages: int, wb_page_size: int
) -> None:
    """Run orchestrated 10-step live ingestion from authorized TED Europa v3 & World Bank APIs."""
    from procurement_intel.ingestion.phase11_pipeline import ingest_live_ted_and_world_bank

    settings = load_settings()
    configure_logging(settings.log_level, json_output=settings.log_json)
    manager = DatabaseSessionManager(settings.database_url, echo=settings.database_echo)
    try:
        with manager.session() as session:
            raw_store = LocalRawArtifactStore(
                settings.raw_store_path, session_getter=lambda: session
            )
            result = ingest_live_ted_and_world_bank(
                session=session,
                raw_store=raw_store,
                ted_pages=ted_pages,
                ted_page_size=ted_page_size,
                wb_pages=wb_pages,
                wb_page_size=wb_page_size,
            )
        click.echo(json.dumps(result, ensure_ascii=False))
    finally:
        manager.dispose()


if __name__ == "__main__":
    cli()
