"""Minimal Phase 1 CLI entrypoint (`health`, `db-check`, `migrate`)."""

from __future__ import annotations

import json
import signal
import sys
import threading
from pathlib import Path

import click
from alembic import command
from alembic.config import Config

from procurement_intel.config import load_settings
from procurement_intel.db import DatabaseSessionManager
from procurement_intel.ingestion import (
    BatchOrchestrator,
    ConcurrentExecutionError,
    RetryManager,
    recover_stale_runs,
)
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


if __name__ == "__main__":
    cli()
