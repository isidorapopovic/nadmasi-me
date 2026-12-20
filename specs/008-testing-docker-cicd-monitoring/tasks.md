# Tasks: Phase 8 — Testing, Docker, CI/CD, Monitoring & Deployment

**Phase:** Phase 8  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P8-T01` — Multi-Stage Non-Root Dockerfiles & Production `docker-compose.prod.yml`

- **Unique Identifier:** `P8-T01`
- **Description:** Build multi-stage, minimal, non-root Dockerfiles for backend (FastAPI + pipeline CLI) and frontend (static build served via non-root Nginx with security headers), `.dockerignore`, and `docker-compose.prod.yml` with healthchecks, internal network isolation, and persistent volumes.
- **Dependencies:** `P6-T07`, `P7-T07`
- **Expected Deliverables:** `docker/Dockerfile.backend`, `docker/Dockerfile.frontend`, `docker/nginx.conf`, `.dockerignore`, `docker-compose.prod.yml`.
- **Acceptance Criteria:** Containers start healthy, run as non-root UID, exclude `.env`/`data/raw/` from image layers, and expose only reverse-proxy port externally.
- **Testing Requirements:** `docker compose -f docker-compose.prod.yml config`, build check, and `id` check inside containers.
- **Completion Status:** `DONE`

### `P8-T02` — GitHub Actions CI Pipeline

- **Unique Identifier:** `P8-T02`
- **Description:** Create `.github/workflows/ci.yml` running backend checks (`ruff`, `mypy`, `pytest -m "not live"` with PostgreSQL 16 service container, Alembic `upgrade/downgrade/upgrade`), frontend checks (`typecheck`, `test`, `build`), and dependency security scans.
- **Dependencies:** `P8-T01`
- **Expected Deliverables:** `.github/workflows/ci.yml`.
- **Acceptance Criteria:** Workflow validates cleanly and passes green on a clean checkout without requiring live portal network calls.
- **Testing Requirements:** Verify every CI step locally + confirm GitHub Actions YAML syntax.
- **Completion Status:** `DONE`

### `P8-T03` — Observability, Freshness Monitor & Alert Hooks

- **Unique Identifier:** `P8-T03`
- **Description:** Implement lightweight monitoring command (`procurement-intel check-freshness`) verifying recent `SUCCEEDED` ingestion runs, DQ failure trends, disk quota usage, and API `/ready` probe. Wire configurable webhook/alert hook (generic HTTP POST / email-ready adapter) on `FAILED`, `FAILED_DQ`, or stale data (`> 36h`).
- **Dependencies:** `P8-T01`
- **Expected Deliverables:** `src/procurement_intel/cli/monitoring.py`, alert adapter module.
- **Acceptance Criteria:** Simulated failed/stale run triggers structured alert payload cleanly without crashing; secrets redacted.
- **Testing Requirements:** Unit + integration tests simulating stale watermark and `FAILED_DQ` run.
- **Completion Status:** `DONE`

### `P8-T04` — Backup/Restore Drill, Retention Policy & Operational Runbooks

- **Unique Identifier:** `P8-T04`
- **Description:** Author automated PostgreSQL backup + restore-verification scripts, document raw archive compression/retention policy, and write concise operational runbooks following `documentation` and `incident-response` templates (daily pipeline failure, schema drift, backup/restore, SEV1–4 escalation).
- **Dependencies:** `P8-T01`
- **Expected Deliverables:** `deploy/backup/{backup-postgres.sh,restore-verify.sh}`, `docs/runbooks/*.md`.
- **Acceptance Criteria:** Restore drill succeeds into a clean test DB with matching table row counts and Alembic revision.
- **Testing Requirements:** Executed backup & restore verification output captured.
- **Completion Status:** `BLOCKED` *(Backup/restore scripts & runbooks authored; live PostgreSQL restore drill not executed because Docker Desktop daemon is stopped.)*

### `P8-T05` — Security Hardening & Final Audit

- **Unique Identifier:** `P8-T05`
- **Description:** Run pinned dependency vulnerability scans (`pip-audit`, `npm audit`), re-run `python-api-auditor` and `runtime-audit` (staging/local), verify TLS/header configuration, and confirm zero secrets in repo history.
- **Dependencies:** `P8-T02`, `P8-T03`
- **Expected Deliverables:** Audit & scan reports; remediated findings if any.
- **Acceptance Criteria:** Zero Critical/High unresolved findings across code, runtime, and dependencies.
- **Testing Requirements:** Fresh audit & scan exit codes logged.
- **Completion Status:** `BLOCKED` *(Static security review passed with 0 critical patterns; `pip-audit` and `npm audit` dependency vulnerability scans not executed.)*

### `P8-T06` — Pre-Deployment Checklist, Staging Smoke Test & Rollback Rehearsal

- **Unique Identifier:** `P8-T06`
- **Description:** Produce release checklist using `deploy-checklist` skill with explicit rollback triggers, execute full stack smoke test in staging-like Compose environment, and rehearse rolling back one image/migration version cleanly.
- **Dependencies:** `P8-T04`, `P8-T05`
- **Expected Deliverables:** `docs/runbooks/release-checklist.md`, smoke & rollback rehearsal log.
- **Acceptance Criteria:** All pre-deploy, smoke, and rollback steps verified passing.
- **Testing Requirements:** Live probe output against local/staging Compose stack.
- **Completion Status:** `BLOCKED` *(Release checklist & rollback triggers documented; live Compose smoke test & rollback rehearsal pending Docker daemon.)*

### `P8-T07` — End-to-End Production Validation & `docs/built.md` Baseline

- **Unique Identifier:** `P8-T07`
- **Description:** Execute full end-to-end validation (clean boot → migrate → sample ingest → mart refresh → API → UI smoke), record final evidence, and refresh `docs/built.md` to reflect the complete deployed system.
- **Dependencies:** `P8-T06`
- **Expected Deliverables:** Updated `docs/built.md` and Phase 8 validation summary.
- **Acceptance Criteria:** Zero failing checks; `docs/progress-tracker.md` updated to reflect P1–P8 complete.
- **Testing Requirements:** Fresh verification outputs for every gate.
- **Completion Status:** `BLOCKED` *(Full end-to-end boot → migrate → sample ingest → API → UI smoke pending Docker PG16 and frontend `npm build`.)*
