# Tasks: Phase 3 — Incremental Ingestion, Scheduling, Deduplication & Lifecycle Updates

**Phase:** Phase 3  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P3-T01` — Watermark Manager & Incremental Window Resolution

- **Unique Identifier:** `P3-T01`
- **Description:** Implement `WatermarkManager` reading/updating `meta.watermarks` with configurable overlap lookback window (default 48h to catch late-indexed official updates). Advance watermarks strictly inside the atomic `stg → core` commit transaction.
- **Dependencies:** `P2-T07`
- **Expected Deliverables:** `src/procurement_intel/ingestion/watermarks.py`.
- **Acceptance Criteria:** Rollback leaves watermark untouched; overlap window handles empty initial state cleanly (triggers configurable initial start date).
- **Testing Requirements:** Unit + PostgreSQL integration tests for initial run, incremental advance, overlap buffer, and rollback safety.
- **Completion Status:** `DONE`

### `P3-T02` — Idempotent Upsert Engine & Payload SHA-256 Change Detector

- **Unique Identifier:** `P3-T02`
- **Description:** Implement PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` upsert engine skipping no-op writes when `payload_sha256` matches and protecting newer `core` records against older out-of-order backfill rows.
- **Dependencies:** `P2-T07`, `P3-T01`
- **Expected Deliverables:** `src/procurement_intel/transform/upserts.py`.
- **Acceptance Criteria:** Running transform twice yields zero duplicate rows, zero unnecessary row version churn, and exact counts (`inserted`, `updated`, `unchanged`).
- **Testing Requirements:** Double-run idempotency test + out-of-order timestamp test in `tests/integration/test_idempotency.py`.
- **Completion Status:** `DONE`

### `P3-T03` — Tender Lifecycle Change Tracker

- **Unique Identifier:** `P3-T03`
- **Description:** Implement `LifecycleTracker` recording append-only transitions in `core.procurement_status_history` whenever status, submission deadline, or estimated value changes, and loading verified amendment records into `core.procurement_amendments`.
- **Dependencies:** `P3-T02`
- **Expected Deliverables:** `src/procurement_intel/transform/lifecycle.py`.
- **Acceptance Criteria:** Re-ingesting identical procurement state adds zero history rows; genuine status/deadline/value change appends exactly 1 row with `old_*`, `new_*`, `run_id`, and `raw_artifact_id`.
- **Testing Requirements:** Integration tests in `tests/integration/test_lifecycle_tracking.py`.
- **Completion Status:** `DONE`

### `P3-T04` — Failed-Item Retry Queue, Quarantine Replay CLI & Partial-Failure Resume

- **Unique Identifier:** `P3-T04`
- **Description:** Implement bounded retry tracking (`retry_count`, `max_retries`) for transient failures, `replay-quarantine` CLI command allowing re-parsing of `OPEN` rows in `meta.quarantine_records` after parser fixes, and checkpoint resume across paginated batches.
- **Dependencies:** `P2-T06`, `P3-T01`
- **Expected Deliverables:** `src/procurement_intel/ingestion/retry.py`, `replay-quarantine` CLI command.
- **Acceptance Criteria:** Fixed parser replays quarantined row cleanly to `RESOLVED`; poison pills stop retrying after `max_retries`.
- **Testing Requirements:** Tests in `tests/integration/test_quarantine_replay.py`.
- **Completion Status:** `DONE`

### `P3-T05` — Automated Data Quality Rule Runner & Batch Circuit Breaker

- **Unique Identifier:** `P3-T05`
- **Description:** Implement executable DQ rules from [docs/data-quality-rules.md](../../docs/data-quality-rules.md) (`DQ-CMP-*`, `DQ-VAL-*`, `DQ-UNQ-*`, `DQ-REF-*`, `DQ-TMP-*`), persist outcomes in `meta.data_quality_checks`, and block `stg → core` promotion when error rate exceeds configured circuit-breaker thresholds.
- **Dependencies:** `P3-T02`
- **Expected Deliverables:** `src/procurement_intel/quality/rules.py`, `src/procurement_intel/quality/runner.py`.
- **Acceptance Criteria:** Injecting `>10%` malformed rows sets `meta.ingestion_runs.status = 'FAILED_DQ'`, leaves `core` and `meta.watermarks` unchanged, and logs detailed failure report.
- **Testing Requirements:** Tests in `tests/integration/test_dq_circuit_breaker.py`.
- **Completion Status:** `DONE`

### `P3-T06` — Daily Batch CLI Orchestrator & OS Scheduler Templates

- **Unique Identifier:** `P3-T06`
- **Description:** Implement `BatchOrchestrator` with PostgreSQL advisory lock (`pg_try_advisory_lock`) preventing overlapping runs. Add CLI commands `ingest-daily`, `backfill --start --end`, `reprocess-raw`. Provide ready-to-use Windows Task Scheduler PowerShell script and Linux cron example.
- **Dependencies:** `P3-T03`, `P3-T04`, `P3-T05`
- **Expected Deliverables:** `src/procurement_intel/ingestion/{locks.py,orchestrator.py}`, CLI updates, `deploy/scheduler/windows-register-daily-task.ps1`, `deploy/scheduler/linux-cron.example`.
- **Acceptance Criteria:** Overlapping run exits cleanly with `LOCKED` log instead of racing; `reprocess-raw` operates with zero network access; scheduler templates pass syntax checks.
- **Testing Requirements:** Advisory-lock contention test + offline `reprocess-raw` test + dry-run CLI test.
- **Completion Status:** `DONE`

### `P3-T07` — End-to-End Idempotency, Lifecycle & Failure-Recovery Integration Suite

- **Unique Identifier:** `P3-T07`
- **Description:** Run comprehensive end-to-end validation covering full Phase 1–3 pipeline: initial backfill, incremental day-2 update with amendment & status change, duplicate re-run, injected DQ failure rollback, quarantine replay, and offline rebuild from `data/raw/`. Update `docs/built.md`.
- **Dependencies:** `P3-T06`
- **Expected Deliverables:** `tests/integration/test_phase3_e2e.py`, updated `docs/built.md`.
- **Acceptance Criteria:** Full `uv run pytest -m "not live"`, `ruff`, and `mypy` pass with exit 0 (**Core MVP Gate achieved**).
- **Testing Requirements:** Fresh verification command outputs logged.
- **Completion Status:** `DONE`
