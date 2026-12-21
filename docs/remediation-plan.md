# NADMASI.ME — Full Project Remediation & Implementation Plan

**Created:** 2026-12-21  
**Baseline Verified Against Repository:** `nadmasi-me` (`git status`: uncommitted user changes in `.gitignore` and `docker-compose.yml` — preserved)  
**Baseline Test Run:** `python -m pytest -q` → **60 passed, 1 skipped** (`tests/integration/test_postgres_roles.py` — live PG16 pending), **0 failed**.

---

## 1. Current Verified Project State

| Phase | Master Tasks | Done | Blocked | Not Started | Verified State |
|-------|-------------|------|---------|-------------|----------------|
| P1 | 8 | 7 | 1 (`P1-T03`) | 0 | Core models, migrations, storage, CLI, tests pass on SQLite; live PG16 RBAC pending |
| P2 | 8 | 6 | 2 (`P2-T05`, `P2-T08`) | 0 | `data.gov.rs` adapter & `LocalExportAdapter` pass; `jnportal` `robots.txt` blocks automated crawling |
| P3 | 7 | 7 | 0 | 0 | Validated; debt: `backfill` and `reprocess-raw` CLI subcommands |
| P4 | 7 | 4 | 3 (`P4-T03`, `P4-T04`, `P4-T05`) | 0 | Models/loaders/validators pass; live `jnportal` extraction blocked |
| P5 | 7 | 7 | 0 | 0 | Validated; debt: optional Tesseract OCR (`srp`/`srp_latn`) & `soffice` unavailable locally |
| P6 | 7 | 7 | 0 | 0 | Validated (17 endpoints); debt: `mart.mv_*` views & API rate limiting |
| P7 | 7 | 5 | 2 (`P7-T02`, `P7-T07`) | 0 | SPA pages authored; `npm install`/`typecheck`/`build`/Playwright E2E/a11y unrun |
| P8 | 7 | 3 | 4 (`P8-T04`–`P8-T07`) | 0 | Dockerfiles, CI, monitoring, runbooks authored; live Docker/audit/restore/E2E unrun |
| P9 | 6 | 0 | 0 | 6 (`P9-T01`–`P9-T06`) | Specified (+ 12 subtasks `009a`–`009d`); now approved for implementation |
| **TOTAL** | **64** | **46 (71.9%)** | **12** | **6** | **60 pytest passed, 1 skipped** |

---

## 2. Root Causes of Blockers

1. **Docker Desktop / PostgreSQL 16 (`P1-T03`, `P8-T04`, `P8-T06`, `P8-T07`)**: Previously unverified because Docker daemon was stopped or inaccessible inside restricted environment. Requires host Docker diagnostics and live PG16 container boot.
2. **Frontend Dependency Installation & Browser Verification (`P7-T02`, `P7-T07`, `P8-T05`, `P8-T07`)**: `npm install` / `typecheck` / `build` / `npm audit` / Playwright E2E were never executed in offline sandbox.
3. **External Source Policy (`P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05`)**: `https://jnportal.ujn.gov.rs/robots.txt` disallows automated crawling (`Disallow: /`). Requires independent re-verification, comprehensive authorized source matrix, multi-source ingestion registry, and formal data-access request draft if no authorized 2026 machine-readable feed exists.
4. **Technical Debt (`P3`, `P5`, `P6`)**: Missing `backfill` / `reprocess-raw` CLI commands, optional OCR/DOC binaries, `mart.mv_*` materialized views, and API rate limiting.
5. **Phase 9 Implementation (`P9-T01`–`P9-T06`, `P9A`–`P9D`)**: Previously gated on approval; now authorized for full implementation with deterministic golden tests, hybrid FTS + `pgvector` search, Serbian PII redaction + citation-grounded RAG Q&A, matching/price/competitor intelligence, evaluation benchmark, and dashboard integration.

---

## 3. Dependency-Aware Implementation Order

1. **Stage 1 (`P1-T03`)**: Diagnose Docker/PostgreSQL 16 on host, boot PG16, run Alembic `upgrade -> downgrade -> upgrade`, run `test_postgres_roles.py` and full pytest against PG16, write `docs/evidence/P1-T03-postgresql-validation.md`.
2. **Stage 2 (`P7-T02`, `P7-T07`)**: Install frontend dependencies (`npm install` / lockfile), run `typecheck`, `build`, unit tests, Playwright E2E, axe-core accessibility, `srpski-tekst` review, and Lighthouse/performance check; write `docs/evidence/P7-T02-frontend-validation.md` and `docs/evidence/P7-T07-frontend-quality.md`.
3. **Stage 3 (`P2-T05`, `P2-T08`, `P4-T03..05`)**: Re-verify `jnportal.ujn.gov.rs/robots.txt` and research authorized Serbian procurement sources (`data.gov.rs`, TED/EU, Open Contracting, UJN publications); author `docs/source-availability-matrix.md`; extend multi-source registry & adapters; draft formal SR/EN data-access request if live 2026 source remains restricted.
4. **Stage 4 (Technical Debt — P3, P5, P6)**:
   - P3: Implement `backfill` and `reprocess-raw` CLI subcommands with `--dry-run`, `--source`, `--from`/`--to`, `--batch-id`, `--failed-only`.
   - P5: Verify/document Tesseract (`srp`/`srp_latn`) & LibreOffice headless, add timeout/confidence/metadata checks and safe error reporting.
   - P6: Implement `mart.mv_*` materialized views + refresh tracking (shared with `009a`), and configurable in-memory/proxy-aware API rate limiting with `429` + `Retry-After`.
5. **Stage 5 (Phase 8 — `P8-T04`..`P8-T07`)**: Execute real `pg_dump` + `restore-verify.sh` drill, run `pip-audit`/`npm audit`/Bandit/Ruff security checks, validate prod Compose build/startup/rollback, run full-stack E2E smoke test, write `docs/evidence/P8-T04..07-*.md`.
6. **Stage 6 (Phase 9 — `009a`..`009d`)**:
   - `009a` (`P9-T01`): Competition & explainable risk indicator engine + SQL `mart.mv_*` views + API + golden tests.
   - `009b` (`P9-T02`, `P9-T03`): Amendment diff/alert subscriptions + `pgvector` `core.document_chunks` migration + hybrid FTS + vector RRF search with Serbian Latin/Cyrillic normalization.
   - `009c` (`P9-T04`): Serbian PII redactor (JMBG, phone, email, address, bank account) + citation-grounded Q&A with grounding verifier & prompt-injection defense + structured eligibility extraction.
   - `009d`: Historical price bands (currency/VAT-safe), competitor co-bidding/win-share analytics, personalized tender matching engine.
7. **Stage 7 (`P9-T05`, `P9-T06`)**: Reproducible Serbian retrieval/Q&A evaluation framework (explicitly marking human-review gates) + Frontend dashboard integration for all Phase 9 views.
8. **Stage 8 (Monitoring & CI/CD)**: Operational metrics exposure, updated `.github/workflows/ci.yml` with PG16/RBAC/Playwright/a11y/security gates.
9. **Stage 9 (Final Verification & Reconciliation)**: Run full verification suite, reconcile `docs/progress-tracker.md`, `specs/*/tasks.md`, `docs/built.md`, and write `docs/final-completion-report.md`.

---

## 4. Reusable Existing Code & Key Risks

- **Reuse**: `DatabaseSessionManager`, SQLAlchemy 2.0 `meta`/`core` models, `LocalRawArtifactStore`, `PoliteHttpClient`, `LocalExportAdapter`, `DataGovRsAdapter`, `BatchOrchestrator`, `WatermarkManager`, `RetryManager`, `serbian_ids.py`, `documents/{safety,adapters,extractor,pipeline}.py`, `analytics/service.py`, `api/{app,routes,schemas,security}.py`, `monitoring.py`, React SPA `frontend/src/`.
- **Risks**: External `jnportal.ujn.gov.rs` `robots.txt` restriction is outside our control (`BLOCKED_EXTERNAL`); human evaluation sign-off for `P9-T05` requires human reviewer (`BLOCKED_HUMAN_REVIEW`); local Docker/network availability governs live PG16/npm execution.
