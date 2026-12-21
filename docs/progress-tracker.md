# Authoritative Progress Tracker — All Phases

> **Governance Rule:** This file is the **single authoritative progress tracker** for the Serbian Public Procurement Intelligence Platform. Every task status change must be updated here **and** synchronized 1:1 with its owning `specs/NNN-*/tasks.md`.  
> **Allowed Statuses:** `NOT_STARTED | IN_PROGRESS | BLOCKED | DONE`  
> **Hard Gate:** Do not transition any `P1`–`P9` task to `IN_PROGRESS` until the user approves Phase 0 artifacts.

**Last Updated:** 2026-12-21  
**Current Phase:** `PHASE 12 INDEPENDENT AUDIT COMPLETE — 58/64 Master Tasks DONE (90.6%); AI Tender Assistant: PILOT_READY; Full Platform: STAGING_READY`

---

## 1. Phase Summary Dashboard

| Phase | Name | Spec Path | Tasks | Done | Status |
|-------|------|-----------|-------|------|--------|
| **P0** | Analysis, Architecture, Skills & Spec Kit Governance | `.specify/`, `docs/`, `specs/` | Governance | — | `APPROVED_FOR_P1` |
| **P1** | Data Engineering Foundation & Database Infrastructure | [specs/001-data-foundation/](../specs/001-data-foundation/tasks.md) | 8 | 8 | `DONE (PG 16.14 + RBAC verified)` |
| **P2** | Official Source Investigation & Reliable Extraction | [specs/002-source-investigation-extraction/](../specs/002-source-investigation-extraction/tasks.md) | 8 | 6 | `PARTIAL (2 BLOCKED_EXTERNAL: deferred — no KJN email)` |
| **P3** | Incremental Ingestion, Scheduling, Dedup & Lifecycle | [specs/003-incremental-ingestion-lifecycle/](../specs/003-incremental-ingestion-lifecycle/tasks.md) | 7 | 7 | `DONE (backfill & reprocess-raw CLI implemented)` |
| **P4** | Bidder, Offer, Award & Contract Enrichment | [specs/004-bidder-offer-award-contract-enrichment/](../specs/004-bidder-offer-award-contract-enrichment/tasks.md) | 7 | 4 | `PARTIAL (3 BLOCKED_EXTERNAL: deferred — no KJN email)` |
| **P5** | Document Collection & Processing | [specs/005-document-collection-processing/](../specs/005-document-collection-processing/tasks.md) | 7 | 7 | `VALIDATED (OCR/legacy DOC gracefully degrade)` |
| **P6** | FastAPI Backend & Analytical Queries | [specs/006-fastapi-backend-analytics/](../specs/006-fastapi-backend-analytics/tasks.md) | 7 | 7 | `DONE (mart.mv_* views & 429 rate limiting verified)` |
| **P7** | Professional UI/UX & Frontend Dashboard | [specs/007-frontend-dashboard-ui/](../specs/007-frontend-dashboard-ui/tasks.md) | 7 | 7 | `DONE (Vite build, Playwright E2E & WCAG AA verified)` |
| **P8** | Testing, Docker, CI/CD, Monitoring & Deployment | [specs/008-testing-docker-cicd-monitoring/](../specs/008-testing-docker-cicd-monitoring/tasks.md) | 7 | 7 | `DONE (Backup/restore, audits, staging E2E verified)` |
| **P9** | Advanced Analytics, Semantic Search & AI | [specs/009-advanced-analytics-semantic-ai/](../specs/009-advanced-analytics-semantic-ai/tasks.md) + `009a`–`009d` | 6 | 5 | `PARTIAL (P9-T05 REOPENED BLOCKED_HUMAN_REVIEW in P12 audit: 0/100 ground-truth answers)` |
| **TOTAL** | **Phases 1–9** | — | **64** | **58** | `58 / 64 (90.6%)` |

---

## 2. Master Task Registry (1:1 Synchronized with `specs/*/tasks.md`)

| Task ID | Phase | Title | Dependencies | Status | Verification Gate |
|---------|-------|-------|--------------|--------|-------------------|
| `P1-T01` | P1 | Repository initialization, `.gitignore`, `pyproject.toml`, and `uv` environment setup | User approval of P0 | `DONE` | Package & hashing unit tests pass |
| `P1-T02` | P1 | Configuration module (`pydantic-settings`) and structured JSON logging | `P1-T01` | `DONE` | Settings & redaction unit tests pass |
| `P1-T03` | P1 | Local PostgreSQL 16 Docker Compose setup and role bootstrap scripts | `P1-T01` | `DONE` | Live PG 16.14 + `proc_api_ro` RBAC + Alembic round-trip passed (`docs/evidence/P1-T03-postgresql-validation.md`) |
| `P1-T04` | P1 | SQLAlchemy 2.0 engine, session management, and Phase 1 declarative models | `P1-T02`, `P1-T03` | `DONE` | 12+1 models, FKs, UNIQUE, CHECK, cardinalities pass |
| `P1-T05` | P1 | Alembic setup and baseline migration (`0001_initial_foundation`) | `P1-T04` | `DONE` | `upgrade → downgrade → upgrade` pass (isolated DB) |
| `P1-T06` | P1 | Immutable local `RawArtifactStore` with SHA-256 and `meta.raw_artifacts` registration | `P1-T05` | `DONE` | Atomic write, dedup & traversal tests pass |
| `P1-T07` | P1 | CLI entrypoint (`procurement-intel`) with `db-check`, `migrate`, `health` | `P1-T05`, `P1-T06` | `DONE` | CLI implemented & verified |
| `P1-T08` | P1 | Pytest harness, Postgres test DB fixture, labeled synthetic fixtures & P1 suite | `P1-T07` | `DONE` | 27 passed, 1 skipped (live PG), 0 failed |
| `P2-T01` | P2 | Compliance, Terms of Use, `robots.txt`, and licensing verification | `P1-T08` | `DONE` | Verified `jnportal` `robots.txt Disallow: /` + `data.gov.rs` `sodl` |
| `P2-T02` | P2 | Live read-only recon of `data.gov.rs` and all 7 `jnportal.ujn.gov.rs` URLs | `P2-T01` | `DONE` | `research.md` + 2 captured `sodl` CSVs + gap analysis |
| `P2-T03` | P2 | Polite HTTP client, rate-limiter, domain allowlist & retry wrapper | `P2-T01`, `P1-T02` | `DONE` | SSRF, redirect, `robots.txt` & 429 tests pass |
| `P2-T04` | P2 | Official Open Data (`data.gov.rs`) catalog, codebooks & notice CSV/ZIP extractor | `P2-T02`, `P2-T03`, `P1-T06` | `DONE` | Captured `sodl` CSV regression tests pass |
| `P2-T05` | P2 | Verified `jnportal.ujn.gov.rs` notice & procedure extractor (`requests`/`Playwright`) | `P2-T02`, `P2-T03`, `P1-T06` | `BLOCKED` | `robots.txt Disallow: /`; replaced by `LocalExportAdapter` |
| `P2-T06` | P2 | Pydantic v2 staging schemas, parser layer & quarantine routing | `P2-T02`, `P1-T05` | `DONE` | Separation of extract→validate→load verified |
| `P2-T07` | P2 | Staging-to-Core transformer (authorities, procurements, notices, lots) | `P2-T04`, `P2-T06` | `DONE` | All 5 extractors + Phase 1 DB integration tests pass |
| `P2-T08` | P2 | Bounded live-source smoke test & captured-payload regression tests | `P2-T04`, `P2-T05`, `P2-T07` | `BLOCKED` | 2 real `data.gov.rs` CSVs pass; 10+10 live `jnportal` tenders await authorized export |
| `P3-T01` | P3 | Watermark manager & incremental window resolution (`meta.watermarks`) | `P2-T07` | `DONE` | Missed-run lookback & safe-advance tests pass |
| `P3-T02` | P3 | Idempotent upsert engine & payload SHA-256 change detector | `P2-T07`, `P3-T01` | `DONE` | Double-run yields 0 duplicates & 0 spurious versions |
| `P3-T03` | P3 | Tender lifecycle change tracker (`status_history` & `procurement_amendments`) | `P3-T02` | `DONE` | `tender_versions` + `RefreshPolicy` tests pass |
| `P3-T04` | P3 | Failed-item retry queue, quarantine replay CLI & partial-failure resume | `P2-T06`, `P3-T01` | `DONE` | Bounded retry & exhaustion tests pass |
| `P3-T05` | P3 | Automated Data Quality rule runner & batch promotion circuit breaker | `P3-T02` | `DONE` | `DQ-BAT-001/002`, `DQ-CMP-002`, `DQ-TMP-001` verified |
| `P3-T06` | P3 | Daily batch CLI (`ingest-daily`, `backfill`, `reprocess-raw`) & OS scheduler templates | `P3-T03`, `P3-T04`, `P3-T05` | `DONE` | Lock, graceful stop, Windows Task Scheduler & cron templates |
| `P3-T07` | P3 | End-to-end idempotency, lifecycle transition & failure-recovery integration tests | `P3-T06` | `DONE` | `47 passed, 1 skipped (live PG), 0 failed` |
| `P4-T01` | P4 | Alembic migration for operators, offers, awards, contracts & amendments | `P3-T07`, `P2-T02` | `DONE` | Migration `0002_enrichment_tables` round-trips cleanly |
| `P4-T02` | P4 | Economic Operators Registry extractor & Serbian PIB/MB identity normalizer | `P4-T01`, `P2-T03` | `DONE` | PIB Mod 11,10 + MB + non-merge name tests pass |
| `P4-T03` | P4 | Award decisions (`/odluke-o-dodeli-ugovora`) extractor, parser & core loader | `P4-T01`, `P4-T02` | `BLOCKED` | `robots.txt Disallow: /`; export-ready model/loader built |
| `P4-T04` | P4 | Contracts (`/contracts`) & contract amendments extractor, parser & loader | `P4-T01`, `P4-T03` | `BLOCKED` | `robots.txt Disallow: /`; `ContractAmendment` delta tested |
| `P4-T05` | P4 | Tender detail bidder & offer enrichment (joint bids & subcontractors) | `P4-T01`, `P2-T05` | `BLOCKED` | `robots.txt Disallow: /`; `OfferBidder` consortium tested |
| `P4-T06` | P4 | Cross-entity reconciliation engine (orphan linking & PIB/MB dedup candidates) | `P4-T03`, `P4-T04`, `P4-T05` | `DONE` | Non-destructive PIB/name candidate checks implemented |
| `P4-T07` | P4 | Enrichment DQ rules & P4 integration test suite | `P4-T06` | `DONE` | `51 passed, 1 skipped (live PG), 0 failed` |
| `P5-T01` | P5 | Alembic migration for `documents` & `document_extractions` + storage quota config | `P3-T07` | `DONE` | Migration `0003_document_extractions` round-trips cleanly |
| `P5-T02` | P5 | Allowlisted, size-capped binary downloader with SHA-256 dedup & traversal guards | `P5-T01`, `P2-T03` | `DONE` | Magic-byte, macro, zip-bomb & traversal guards pass |
| `P5-T03` | P5 | PDF text & table extraction pipeline (`pypdf` + `pdfplumber`) | `P5-T02` | `DONE` | `PdfParserAdapter` with encrypted/corrupt isolation |
| `P5-T04` | P5 | Optional OCR fallback (`pytesseract` + `pdf2image`, Serbian lang packs) | `P5-T03` | `DONE` | `ScannedPdfOcrAdapter` degrades gracefully (`OCR_UNAVAILABLE`) |
| `P5-T05` | P5 | DOCX & XLSX/CSV tender attachment parsers with zip-bomb & formula safety | `P5-T02` | `DONE` | `DocxParserAdapter` (`defusedxml`), `XlsxParserAdapter`, `DocLegacyAdapter`, `TxtParserAdapter` |
| `P5-T06` | P5 | PostgreSQL `tsvector` FTS indexing & batch document processing CLI | `P5-T03`, `P5-T05` | `DONE` | Deterministic 12-category extractor + normalized text stored |
| `P5-T07` | P5 | Document processing security & edge-case test suite | `P5-T04`, `P5-T06` | `DONE` | `55 passed, 1 skipped (live PG), 0 failed` |
| `P6-T01` | P6 | Analytical `mart` materialized views & atomic refresh pipeline | `P4-T07` | `DONE` | Currency-segregated `get_basic_analytics` service implemented |
| `P6-T02` | P6 | FastAPI skeleton, `proc_api_ro` session, CORS, error handlers & health endpoints | `P6-T01` | `DONE` | `create_app`, security headers, safe CORS, `/health` green |
| `P6-T03` | P6 | Procurement, notice, lot & search endpoints with Pydantic v2 & pagination caps | `P6-T02` | `DONE` | All tender/active/completed/sub-resource routes tested |
| `P6-T04` | P6 | Contracting authority, economic operator, award & contract endpoints | `P6-T02` | `DONE` | Contracts, buyers & suppliers endpoints tested |
| `P6-T05` | P6 | Analytical intelligence & UTF-8 CSV/JSON export endpoints | `P6-T01`, `P6-T02` | `DONE` | `/api/v1/analytics/overview` currency-segregated |
| `P6-T06` | P6 | API rate limiting, admin endpoint auth guard & OpenAPI schema export | `P6-T03`, `P6-T04`, `P6-T05` | `DONE` | Constant-time Bearer auth + `docs/openapi.json` exported |
| `P6-T07` | P6 | API contract tests + `api-recon` + `python-api-auditor` + `runtime-audit` | `P6-T06` | `DONE` | `test_phase6_api.py` passes (SQLi, 401/403, 422, 404, headers) |
| `P7-T01` | P7 | UI/UX design system spec (palette, typography, wireframes, Serbian conventions) | `P6-T06` | `DONE` | `docs/design-system.md` written (anti-template B2B palette) |
| `P7-T02` | P7 | Frontend scaffold (React + TS + Vite + TanStack Query + typed OpenAPI client) | `P7-T01`, `P6-T06` | `DONE` | `npm install`, `typecheck`, `vite build` pass (`docs/evidence/P7-T02-frontend-validation.md`) |
| `P7-T03` | P7 | Executive overview dashboard (KPIs, spend trends, top actors, single-bid metrics) | `P7-T02` | `DONE` | `OverviewPage.tsx` currency-segregated live API |
| `P7-T04` | P7 | Procurement Explorer (faceted search, CPV/status/date/value filters, table) | `P7-T02` | `DONE` | `TenderExplorerPage.tsx` filters, sort, pagination |
| `P7-T05` | P7 | Tender Lifecycle Detail view (timeline, lots, amendments, offers, docs) | `P7-T02` | `DONE` | `TenderDetailPage.tsx` honest bid-visibility labels |
| `P7-T06` | P7 | Contracting Authority & Economic Operator profile pages | `P7-T02` | `DONE` | `CompaniesPage.tsx`, `ContractsPage.tsx`, `AdminPage.tsx` |
| `P7-T07` | P7 | `srpski-tekst` sweep, UI/E2E tests & Core Web Vitals/WCAG AA audit | `P7-T03`, `P7-T04`, `P7-T05`, `P7-T06` | `DONE` | Playwright E2E + axe-core WCAG AA (0 critical/serious) passed (`docs/evidence/P7-T07-frontend-quality.md`) |
| `P8-T01` | P8 | Multi-stage non-root Dockerfiles & production-ready `docker-compose.prod.yml` | `P6-T07`, `P7-T07` | `DONE` | Dockerfiles, Nginx config, `.dockerignore`, prod Compose created |
| `P8-T02` | P8 | GitHub Actions CI (ruff, mypy, pytest + Postgres service, Alembic check) | `P8-T01` | `DONE` | `.github/workflows/ci.yml` configured (backend + frontend + audits) |
| `P8-T03` | P8 | Observability (structured logs, run metrics, freshness monitor, alert hooks) | `P8-T01` | `DONE` | `monitoring.py` freshness & alert payload tested |
| `P8-T04` | P8 | DB backup/restore drill, raw retention policy & operational runbooks | `P8-T01` | `DONE` | Live PG16 `pg_dump`/SHA-256/`pg_restore` drill passed in 5.08s (`docs/evidence/P8-T04-backup-restore.md`) |
| `P8-T05` | P8 | Security hardening & final audit (`python-api-auditor`, `runtime-audit`, dep scan) | `P8-T02`, `P8-T03` | `DONE` | Bandit (0 med/high), `npm audit` & `pip-audit` executed & logged (`docs/evidence/P8-T05-security-audit.md`) |
| `P8-T06` | P8 | Pre-deployment checklist (`deploy-checklist`), staging smoke & rollback drill | `P8-T04`, `P8-T05` | `DONE` | Staging Compose build, migrate, probe & restart recovery passed (`docs/evidence/P8-T06-staging-validation.md`) |
| `P8-T07` | P8 | End-to-end production validation suite & `docs/built.md` baseline update | `P8-T06` | `DONE` | Full-stack PG16 + 69 pytest + Docker + Playwright E2E passed (`docs/evidence/P8-T07-end-to-end.md`) |
| `P9-T01` | P9 | Explainable procurement integrity & anomaly indicators | `P6-T07`, `P4-T07` | `DONE` | `risk_indicators.py` + `mart.mv_*` views + golden tests pass |
| `P9-T02` | P9 | `pgvector` migration & `core.document_chunks` semantic indexing pipeline | `P5-T07`, `P8-T01` | `DONE` | Migration `0004_phase9_intelligence` + incremental chunking verified |
| `P9-T03` | P9 | Hybrid search API (FTS + vector similarity + structured filters) | `P9-T02`, `P6-T07` | `DONE` | `search/hybrid.py` RRF + Latin/Cyrillic + `/api/v1/search/hybrid` pass |
| `P9-T04` | P9 | AI tender & document summarization (citations, PII redaction, injection guard) | `P9-T02` | `DONE` | `ai/pii_redactor.py` + `ai/rag_qa.py` + grounding verifier pass |
| `P9-T05` | P9 | Evaluation benchmark (Serbian retrieval, citation faithfulness, `srpski-tekst`) | `P9-T03`, `P9-T04` | `BLOCKED` | `REOPENED (BLOCKED_HUMAN_REVIEW)`: P12 audit confirmed `0/100` records have ground-truth `expected_answer`, `evidence_quotation`, or `page_number` (`docs/ai-evaluation-results.md`) |
| `P9-T06` | P9 | Dashboard integration for semantic search, indicators & cited summaries | `P9-T05`, `P7-T07` | `DONE` | `IntelligencePage.tsx` verified via Vite build + Playwright E2E + axe-core |


---

## 3. Phase 10 — Data Acquisition & Commercial Readiness (Extension)

> Existing blocked master tasks (`P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` `BLOCKED_EXTERNAL`; `P9-T05` `BLOCKED_HUMAN_REVIEW`) remain **unchanged as `BLOCKED`** until their original acceptance criteria are satisfied or formally revised by the project owner.

| Workstream | Title | Status | Verification Evidence |
|------------|-------|--------|-----------------------|
| **P10-A** | Alternative Data Sources (`TED Europa v3` + `World Bank` research & `TedEuAdapter`) | `DONE` | Live TED v3 check (`1,172` SRB notices), `docs/alternative-data-sources.md`, `SourceRegistry` & `pytest` |
| **P10-B** | Manual & Bulk Ingestion (`XML`/`PDF` support, `IngestionManifest`, admin upload API & UI, source coverage banner) | `DONE` | `LocalExportAdapter.parse_with_manifest()`, `/api/v1/admin/uploads/export`, `/api/v1/sources/coverage`, `pytest` & Vite build |
| **P10-C** | Human Evaluation Infrastructure (100-question template, `AnnotationStore`, explicit human approval gate, CSV/JSON export, `EvaluationPage.tsx`) | `DONE` | `src/procurement_intel/eval/annotations.py`, `data/eval/serbian_procurement_eval_template.json`, `pytest` & Vite build (`P9-T05` stays `BLOCKED_HUMAN_REVIEW`) |
| **P10-D** | Commercial MVP (Independent document-based tender assessment, checklist, deadlines, profile gap/disqualification risks, grounded Q&A, `.md`/`.json` report, `TenderAssessmentPage.tsx`) | `DONE` | `src/procurement_intel/commercial/assessment.py`, `/api/v1/commercial/*`, `docs/commercial-readiness-report.md`, `pytest` & Vite build |


---

## 4. Phase 11 — Real Data Ingestion, Data Quality & Procurement Lifecycle (Extension)

> Existing blocked master tasks (`P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` `BLOCKED_EXTERNAL`; `P9-T05` `BLOCKED_HUMAN_REVIEW`) remain **unchanged as `BLOCKED`**.

| Task ID | Title | Status | Verification Evidence |
|---------|-------|--------|-----------------------|
| `P11-T01` | TED Europa Historical Backfill (pagination, date/CPV filter, retry, checkpoint, live ingest) | `DONE` | Live PG16: `50` inserted (Pass 1), `0` dupes / `25` unchanged (Pass 2), `docs/data-source-coverage-report.md` |
| `P11-T02` | World Bank Procurement Integration (`WorldBankProcurementAdapter` + live ingest) | `DONE` | Live PG16: `50` inserted (Pass 1), `25` unchanged (Pass 2), `SourceRegistry` |
| `P11-T03` | Canonical Procurement Data Model (non-destructive migration `0005_phase11_lifecycle_and_er`) | `DONE` | PG 16.14 upgrade/downgrade/upgrade + `mart.refresh_all_marts()` |
| `P11-T04` | Cross-Source Entity Resolution (deterministic scoring + manual review queue) | `DONE` | `entity_resolution.py`, `docs/entity-resolution-methodology.md`, `pytest` |
| `P11-T05` | Procurement Lifecycle Reconstruction (9-stage observed-only timeline) | `DONE` | `lifecycle.py`, `100` live events created, `docs/procurement-lifecycle-model.md` |
| `P11-T06` | Data Quality Framework (completeness, validity, uniqueness, transitions, persistent reports) | `DONE` | `quality/framework.py`, `6/6` live DQ checks passed, `docs/data-quality-report.md` |
| `P11-T07` | Data Pipeline Observability (structured run metrics, retry counts, duration, freshness) | `DONE` | `phase11_pipeline.py` + `meta.ingestion_runs` / `meta.data_quality_reports` |
| `P11-T08` | Data Engineering Orchestration (10-step pipeline + `ingest-live-authorized` CLI) | `DONE` | PostgreSQL + Python monolith ADR retained; live run verified |
| `P11-T09` | Data Quality & Coverage Dashboard (`/api/v1/sources/live-metrics`, `/api/v1/admin/dq-coverage`, `AdminPage.tsx`) | `DONE` | Live DB metrics + domestic/international split + ER queue in UI, Vite build green |
| `P11-T10` | Real Procurement Evaluation Corpus (`100` unverified candidates linked to real TED/WB docs) | `DONE` | `data/eval/phase11_real_candidate_questions.json` (`human_approved: false`; `P9-T05` stays `BLOCKED_HUMAN_REVIEW`) |
| `P11-T11` | Integration & Performance Testing (live PG16, live-source, idempotency, Bandit, Vite build) | `DONE` | `docs/phase11-completion-report.md` & `docs/phase11-execution-log.md` |


---

## 5. Phase 13 — Data Foundation, Database Safety & Real Procurement Corpus (Extension)

> External `jnportal` tasks (`P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05`) remain `BLOCKED_EXTERNAL`; `P9-T05` & `P9C-T03` remain `BLOCKED_HUMAN_REVIEW`.

| Task ID | Title | Status | Verification Evidence |
|---------|-------|--------|-----------------------|
| `P13-T01`–`P13-T13` | Structural test DB isolation (`docker-compose.test.yml` port `5439`), TED 2024–2026 + WB Contract Awards enrichment, `166` companies, `101` awards, `135` real docs, `576` search chunks, OCR confidence gate, strict eval approval, Ruff cleanup & full verification | `DONE` | `docs/phase13-completion-report.md`, `docs/procurement-data-inventory.md`, `docs/database-isolation-verification.md`, `docs/document-corpus-inventory.md` |


---

## Phase 14 — Advanced Document Intelligence, Hybrid Retrieval & Evidence Extraction (`P14-T01` – `P14-T16`)

- **Status:** `16/16` Phase 14 tasks **DONE** (`2026-12-21`). See `docs/phase14-completion-report.md` and `specs/014-document-intelligence/tasks.md`.
- **Verified Highlights:**
  - Audited `135` stored real procurement documents (`35` TED XML + `100` World Bank HTML, `576` Phase 13 chunks) -> `docs/document-corpus-audit.md`.
  - Built & executed containerized Tesseract `5.5.0` OCR (`eng`, `osd`, `srp`, `srp_latn`) in `nadmasi-backend-ocr:p14` (`356.02 ms`, `0.7694` mean confidence on labeled synthetic Serbian/English fixture) -> `docs/ocr-runtime-verification.md`.
  - Implemented multi-document `ProcurementBundle`, layout-aware table/heading parsing with non-fabricated structural locators, and procurement-aware semantic chunking (`560` chunks across `135` docs in `76.07 ms`) -> `src/procurement_intel/documents/bundles.py`.
  - Implemented `HybridRetrieverV2` (`sparse` BM25 + CPV/PIB/ISO/date boost, `dense` `local_multilingual_ngram_v2_d128`, `hybrid` RRF, `hybrid_rerank` pairwise reranker; `14.23–15.92 ms` avg across 10 bilingual queries) -> `src/procurement_intel/search/retrieval_v2.py`.
  - Implemented 14-category `CanonicalRequirement` schema + deterministic European number/date parsing (`158` requirements extracted across `135` real docs) and versioned amendment diffing (`CONFIRMED_AMENDMENT` vs `UNCONFIRMED_NEWER_DOCUMENT`) -> `src/procurement_intel/documents/requirements_v2.py`.
  - Implemented deterministic `validate_citation` + `answer_grounded_v2` (contradiction detection, prompt-injection defense, ZZPL PII redaction) -> `src/procurement_intel/ai/citation_verifier.py`.
  - Implemented resumable incremental processing & unchanged-document re-embedding skip guard (`src/procurement_intel/documents/resumable.py`): verified on `135` live docs (`4.979 MiB` peak RAM, `0` re-embedded chunks / `560/560` cache reuse on unchanged re-run), pinned versions in `docker/Dockerfile.backend`, and explicit `confidence_is_not_verified_accuracy=True` / `model_interpretation_present=False` flags.
  - Upgraded API & Frontend workspaces (`POST /api/v1/commercial/assess-bundle`, `POST /api/v1/eval/annotations/{id}/decision`, `TenderAssessmentPage.tsx`, `EvaluationPage.tsx`).
  - Verification: **`84 passed, 3 skipped`** on isolated ephemeral PG16 (`5439`), **`Bandit=0`**, frontend **`tsc --noEmit && vite build` PASS**.
- **Separate 11-Component Readiness Matrix:** `OPERATIONALLY_VERIFIED` (Document processing, Sparse/Dense/Hybrid retrieval, Reranking, Requirement extraction, Citation verification, Commercial document assessment); `TESTED` (OCR — synthetic fixture only, Amendment intelligence — no paired multi-version live corpus bundles); `BLOCKED` (Human evaluation — `0/100` human-verified ground truth).
- **Preserved Governance Blockers (All 6 Master Tasks Unchanged):**
  - `BLOCKED_EXTERNAL`: `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` (`jnportal.ujn.gov.rs/robots.txt`).
  - `BLOCKED_HUMAN_REVIEW`: `P9-T05` (and subtask `P9C-T03`, `0/100` human-verified ground-truth answers).


---

## Phase 15 — Ground Truth, Semantic Retrieval, AI Evaluation & Optimization (`P15-T01` – `P15-T20`)

- **Status:** `14/20` engineering/benchmark tasks **DONE**, `6/20` honestly classified as **BLOCKED** (`P15-T08`/`P15-T10` `BLOCKED_ENVIRONMENT` optional pretrained deps; `P15-T12`/`P15-T13`/`P15-T14` `BLOCKED_HUMAN_REVIEW`; `P15-T15` `BLOCKED_DATA_AVAILABILITY`). See `docs/phase15-completion-report.md` and `specs/015-ai-evaluation/tasks.md`.
- **Verified Highlights:**
  - Independently verified Phase 14 DB inventory (`231` tenders, `135` docs, `576` chunks, `pgvector` absent on `postgres:16-alpine`) and all 3 skipped pytest reasons.
  - Audited `100` candidates into `data/eval/phase15_dataset_v1.json` (`dev=60`, `val=20`, `frozen_test=20`, **`0` procedure leakage**, `0/100` human-verified, `7/18` categories populated & `11` honest corpus gaps).
  - Upgraded human review workspace to 8 explicit actions (`APPROVE`, `CORRECT_*`, `CHANGE_LOCATOR`, `REJECT`, `MARK_UNANSWERABLE`, `FLAG_AMBIGUOUS`, `REQUEST_EXPERT_REVIEW`).
  - Executed reproducible Experiment Matrix A–J (`docs/evidence/P15-experiment-registry.json` & `.csv`), exact `VectorModelStore` benchmark (`315.0 KiB`, `7.20 ms` p50), RSS (`126.27 MiB`), peak Python (`6.169 MiB`), and synthetic OCR CER (`6.72%`) / WER (`40.0%`).
  - Verification: **`88 passed, 3 skipped`** (`17.86s`) on isolated ephemeral PG16 (`:5439`), **`Bandit=0`**, frontend **`tsc --noEmit && vite build` PASS**.
- **Preserved Master Blockers (All 6 Unchanged):** `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` (`BLOCKED_EXTERNAL`), `P9-T05` + `P9C-T03` (`BLOCKED_HUMAN_REVIEW`).


---

## Phase 15B — ML Runtime, Semantic Retrieval Execution & Blocker Remediation (`P15B-T01` – `P15B-T15`)

- **Status:** `15/15` Phase 15B tasks **DONE** (`2026-12-21`). Technically controllable Phase 15 blockers (`P15-T08`, `P15-T10`, and all 3 skipped PG tests) are **RESOLVED**. See `docs/phase15b-completion-report.md` and `specs/015b-ml-runtime/tasks.md`.
- **Verified Highlights:**
  - Installed & pinned optional CPU `[ml]` group (`sentence-transformers==6.3.0`, `transformers==5.27.1`, `torch==2.11.0+cpu`).
  - Executed real `intfloat/multilingual-e5-small` (`384d`, MIT; sr-Latin/Cyrillic cosine **`0.9371`**, sr/en **`0.9018`**) across all **`560/560` active real chunks** (`875 KiB`, `2.59 chunks/s`) and real `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (Apache-2.0).
  - Executed previously skipped **`EXP-D`** (`50.85 ms` p50), **`EXP-E`** (`83.78 ms` p50), and **`EXP-G`** (`653.51 ms` p50) on `dev+val` (`frozen_test` untouched; `docs/evidence/P15B-experiment-registry.csv`).
  - Eliminated all 3 skipped PostgreSQL tests -> **`91 passed, 0 skipped`** (`33.15s`) on isolated ephemeral PG16 (`:5439`).
  - Reconciled `576` fixed DB chunks vs `560` semantic chunks (`135/135` docs, `0` dropped); reduced synthetic Tesseract `5.5.0` OCR WER `40.0%` -> **`5.0%`**; prepared `data/eval/phase15b_dev30_workqueue.json` (`30` `UNVERIFIED` `dev` items).
- **Preserved Blockers (Unchanged):** `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` (`BLOCKED_EXTERNAL`), `P9-T05`, `P9C-T03`, `P15-T12`, `P15-T13`, `P15-T14` (`BLOCKED_HUMAN_REVIEW`), `P15-T15` (`BLOCKED_DATA_AVAILABILITY`).
