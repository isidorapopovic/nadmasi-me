# Implementation Plan: Phase 3 — Incremental Ingestion, Scheduling, Deduplication & Lifecycle Updates

**Plan ID:** `003-incremental-ingestion-lifecycle`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Deliver unattended, idempotent, self-auditing daily incremental ingestion with lifecycle history tracking, quarantine replay, and DQ circuit breakers using OS-native scheduling.

## 2. Architecture & Seams

- `ingestion.watermarks.WatermarkManager`: `get_window(source, entity) -> TimeWindow`, `advance(source, entity, cursor, ts, run_id)` (runs inside the same transaction as `core` promotion).
- `transform.upserts.UpsertEngine`: bulk PostgreSQL `ON CONFLICT DO UPDATE` skipping rows whose `payload_sha256` matches current state.
- `transform.lifecycle.LifecycleTracker`: diffs existing vs incoming `(status_code, submission_deadline_at_utc, estimated_value)` and emits append-only `procurement_status_history` rows.
- `quality.runner.DataQualityRunner`: executes rules from [docs/data-quality-rules.md](../../docs/data-quality-rules.md), writes `meta.data_quality_checks`, returns `PromotionDecision(allow: bool, reason: str)`.
- `ingestion.orchestrator.BatchOrchestrator`: wraps `ingest-daily`, `backfill`, `reprocess-raw` with a file/advisory lock (`pg_try_advisory_lock`) preventing concurrent overlapping runs.

## 3. Tech Stack & Skills Applied

- **Stack:** Python, SQLAlchemy 2.0 PostgreSQL dialect (`pg_insert`), Pydantic v2, Pytest, Windows Task Scheduler / Linux cron templates.
- **Skills:** `codebase-design`, `test-driven-development`, `testing-strategy`, `systematic-debugging`, `verification-before-completion`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Specifically reinforces Idempotency (§3), Error Handling (§5), Data Lineage (§7), and MVP Simplicity (§1 — zero Airflow/Redis).

## 5. Target File Structure

```text
src/procurement_intel/
├── ingestion/{watermarks.py,retry.py,locks.py,orchestrator.py}
├── transform/{upserts.py,lifecycle.py}
├── quality/{rules.py,runner.py}
└── cli/main.py  (extend with ingest-daily, backfill, reprocess-raw, replay-quarantine)
deploy/scheduler/
├── windows-register-daily-task.ps1
└── linux-cron.example
tests/integration/
├── test_idempotency.py
├── test_lifecycle_tracking.py
├── test_dq_circuit_breaker.py
└── test_quarantine_replay.py
```

## 6. Review Focus (Top 5 Failure Modes)

1. **Overlapping daily batch executions:** PostgreSQL advisory lock exits gracefully without corrupting state if a prior job is still running.
2. **Watermark jumps past failed records:** Watermark updated strictly inside the final commit after DQ passes; midnight/timezone boundary applies a configurable overlap lookback buffer (e.g., `-2 days`) relying on SHA-256 idempotency to deduplicate.
3. **Out-of-order historical backfill overwriting newer status:** Only update `core.procurements` current snapshot if incoming source timestamp `>=` existing `source_updated_at_utc` (while still archiving history).
4. **Silent mass-null regression on upstream portal:** DQ rule `DQ-CMP-003` alerts/blocks if null rate spikes unexpectedly.
5. **Poison pill record retried infinitely:** `retry_count` cap moves unrecoverable rows to `IGNORED` / manual review after `max_retries`.

## 7. Verification Strategy

Run full `uv run pytest -m "not live"` including double-run idempotency, rollback, offline `reprocess-raw`, advisory lock contention, and DQ circuit-breaker tests.
