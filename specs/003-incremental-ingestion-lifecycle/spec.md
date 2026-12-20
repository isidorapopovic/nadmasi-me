# Feature Specification: Phase 3 — Incremental Ingestion, Scheduling, Deduplication & Lifecycle Updates

**Spec ID:** `003-incremental-ingestion-lifecycle`  
**Phase:** Phase 3 (**Core MVP Milestone**)  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Turn the Phase 2 extractors into a resilient, fully idempotent, daily-scheduled incremental data platform that tracks watermarks safely, deduplicates via SHA-256 content hashes, records tender lifecycle history (status, deadline, and value changes + amendments), quarantines/replays failures, enforces Data Quality circuit breakers, and runs cleanly via OS-native scheduling (Windows Task Scheduler / Linux cron).

## 2. Scope

### In Scope
- Watermark manager (`meta.watermarks`) with atomic post-commit advancement (`P3-T01`).
- Idempotent `INSERT ... ON CONFLICT DO UPDATE` upsert engine with `payload_sha256` no-op detection (`P3-T02`).
- Append-only tender lifecycle tracker (`core.procurement_status_history` and `core.procurement_amendments`) (`P3-T03`).
- Retry queue, dead-letter quarantine replay CLI, and partial-failure resume (`P3-T04`).
- Automated Data Quality rule runner (`meta.data_quality_checks`) + batch promotion circuit breaker (`P3-T05`).
- Unified CLI commands (`ingest-daily`, `backfill`, `reprocess-raw`, `replay-quarantine`) and OS scheduler templates (`P3-T06`).
- End-to-end idempotency, lifecycle, and failure-recovery integration tests (`P3-T07`).

### Out of Scope (Non-Goals)
- Airflow, Prefect, Celery, Redis, or Kafka.
- Economic operator/offer/award/contract enrichment (Phase 4).
- Document binary downloads (Phase 5).

## 3. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | Watermarks advance **only** after atomic `stg → core` commit succeeds; failed/DQ-blocked runs leave watermarks unchanged. | Must | Postgres integration test |
| FR-002 | Running `ingest-daily` or `reprocess-raw` twice on identical inputs produces zero duplicates and zero spurious history rows. | Must | Double-run idempotency test |
| FR-003 | Changes to procurement status, submission deadline, or estimated value append a dated row to `core.procurement_status_history` preserving prior values. | Must | Lifecycle transition test |
| FR-004 | Batch DQ circuit breaker halts promotion when parse failure rate `> 10%` (for batches `>= 20` rows), `>= 50` consecutive errors, or `SchemaDriftError` occurs. | Must | Injected-failure test |
| FR-005 | `reprocess-raw` rebuilds `core` strictly from immutable `data/raw/` archives without external network calls. | Must | Offline replay test |
| FR-006 | Scheduler templates provided for both Windows Task Scheduler (PowerShell/XML) and Linux cron/systemd with locking against overlapping runs. | Should | Dry-run + syntax validation |

## 4. Acceptance Criteria

- [ ] Core MVP milestone achieved: daily incremental batch runs unattended with locking, logging, DQ gating, and zero duplicate rows.
- [ ] All 7 tasks (`P3-T01`–`P3-T07`) marked `DONE` with fresh Pytest integration evidence.
