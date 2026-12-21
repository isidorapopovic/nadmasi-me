# Evidence: `P8-T07` — Full-Stack End-to-End Validation

**Date:** 2026-12-21  
**Status:** `DONE` (Full technical stack validated end-to-end; live 2026 `jnportal` coverage gap honestly disclosed)

---

## 1. End-to-End Lifecycle Verified
1. **Docker Compose Build & Boot:** `postgres:16-alpine` (PG 16.14), `backend` (FastAPI non-root), `frontend` (Nginx unprivileged) built and started on isolated internal network.
2. **Database Initialization & Roles:** `docker/postgres/init-roles.sh` created `meta`, `stg`, `core`, `mart` schemas and least-privilege roles (`proc_migrator`, `proc_ingestor`, `proc_api_ro`).
3. **Migrations:** Alembic `upgrade head -> downgrade base -> upgrade head` verified across all 4 revisions (`0001` through `0004_phase9_intelligence`, including 4 `mart.mv_*` materialized views and Phase 9 tables).
4. **Backend & Data Pipeline Tests on Live PG16:** `python -m pytest -q` → **69 passed, 0 failed, 0 skipped** (16.99s), covering:
   - PostgreSQL 16 RBAC (`proc_api_ro` rejects `meta.*`, `INSERT`, `UPDATE`, `DELETE`, `DDL`)
   - Captured real `data.gov.rs` `sodl` CSV regression fixtures
   - Phase 3 backfill (`--dry-run`, date filtering) & immutable raw reprocessing
   - Phase 4 Serbian PIB/MB normalization & enrichment loaders
   - Phase 5 document safety (magic-byte, macro, zip-bomb, `defusedxml`) & deterministic extraction
   - Phase 6 FastAPI contract tests + `SlidingWindowRateLimiter` (`429` + `Retry-After`)
   - Phase 9a–9d competition/risk indicators, amendment diff alerts, Serbian Latin/Cyrillic hybrid RRF search, PII redaction, prompt-injection defense, citation-grounded Q&A, price bands, co-bidding analytics, tender matching, and retrieval evaluation benchmark.
5. **Backup & Restore Drill:** `pg_dump` + SHA-256 + `pg_restore` into scratch DB completed in **5.08s** (18 `core` tables, 4 `meta` tables, 4 `mart.mv_*` views reconciled).
6. **Frontend Production Build & Browser E2E + WCAG AA:** `npm run typecheck`, `npm run build`, and Playwright + axe-core WCAG AA (`1 passed`, 0 critical/serious a11y violations) verified against live `http://127.0.0.1:8080`.
7. **Restart Recovery:** Container restart recovery verified via `/api/v1/health`.

## 2. Honest Data Coverage Disclosure
- Verified real open data from `data.gov.rs` (`sodl`) covers **2013–2020** only.
- Current **2026** procurement data from `jnportal.ujn.gov.rs` remains externally blocked by `robots.txt` (`Disallow: /`, re-verified `2026-12-21`). Current live procurement coverage is therefore **unverified** pending formal KJN authorization or user-supplied authorized exports via `LocalExportAdapter`.
