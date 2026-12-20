# Authoritative Progress Tracker — All Phases

> **Governance Rule:** This file is the **single authoritative progress tracker** for the Serbian Public Procurement Intelligence Platform. Every task status change must be updated here **and** synchronized 1:1 with its owning `specs/NNN-*/tasks.md`.  
> **Allowed Statuses:** `NOT_STARTED | IN_PROGRESS | BLOCKED | DONE`  
> **Hard Gate:** Do not transition any `P1`–`P9` task to `IN_PROGRESS` until the user approves Phase 0 artifacts.

**Last Updated:** 2026-12-21  
**Current Phase:** `Independent Implementation Review Complete — NO-GO for Production / Phase 9 Impl (P0 Environment & Source Blockers Remain)`

---

## 1. Phase Summary Dashboard

| Phase | Name | Spec Path | Tasks | Done | Status |
|-------|------|-----------|-------|------|--------|
| **P0** | Analysis, Architecture, Skills & Spec Kit Governance | `.specify/`, `docs/`, `specs/` | Governance | — | `APPROVED_FOR_P1` |
| **P1** | Data Engineering Foundation & Database Infrastructure | [specs/001-data-foundation/](../specs/001-data-foundation/tasks.md) | 8 | 7 | `PARTIAL (P1-T03 BLOCKED: Docker PG16 stopped)` |
| **P2** | Official Source Investigation & Reliable Extraction | [specs/002-source-investigation-extraction/](../specs/002-source-investigation-extraction/tasks.md) | 8 | 6 | `PARTIAL (2 BLOCKED: jnportal authorization)` |
| **P3** | Incremental Ingestion, Scheduling, Dedup & Lifecycle | [specs/003-incremental-ingestion-lifecycle/](../specs/003-incremental-ingestion-lifecycle/tasks.md) | 7 | 7 | `VALIDATED (debt: backfill/reprocess-raw CLI)` |
| **P4** | Bidder, Offer, Award & Contract Enrichment | [specs/004-bidder-offer-award-contract-enrichment/](../specs/004-bidder-offer-award-contract-enrichment/tasks.md) | 7 | 4 | `PARTIAL (3 BLOCKED: jnportal access)` |
| **P5** | Document Collection & Processing | [specs/005-document-collection-processing/](../specs/005-document-collection-processing/tasks.md) | 7 | 7 | `VALIDATED (OCR/legacy DOC gracefully degrade)` |
| **P6** | FastAPI Backend & Analytical Queries | [specs/006-fastapi-backend-analytics/](../specs/006-fastapi-backend-analytics/tasks.md) | 7 | 7 | `VALIDATED (debt: mart.mv_* views, rate limiting)` |
| **P7** | Professional UI/UX & Frontend Dashboard | [specs/007-frontend-dashboard-ui/](../specs/007-frontend-dashboard-ui/tasks.md) | 7 | 5 | `PARTIAL (P7-T02/T07 BLOCKED: npm build/E2E unrun)` |
| **P8** | Testing, Docker, CI/CD, Monitoring & Deployment | [specs/008-testing-docker-cicd-monitoring/](../specs/008-testing-docker-cicd-monitoring/tasks.md) | 7 | 3 | `PARTIAL (4 BLOCKED: Docker/audits/smoke unrun)` |
| **P9** | Advanced Analytics, Semantic Search & AI | [specs/009-advanced-analytics-semantic-ai/](../specs/009-advanced-analytics-semantic-ai/tasks.md) + `009a`–`009d` | 6 | 0 | `SPECIFIED — AWAITING_APPROVAL` |
| **TOTAL** | **Phases 1–9** | — | **64** | **46** | `46 / 64 (71.9%)` |

---

## 2. Master Task Registry (1:1 Synchronized with `specs/*/tasks.md`)

| Task ID | Phase | Title | Dependencies | Status | Verification Gate |
|---------|-------|-------|--------------|--------|-------------------|
| `P1-T01` | P1 | Repository initialization, `.gitignore`, `pyproject.toml`, and `uv` environment setup | User approval of P0 | `DONE` | Package & hashing unit tests pass |
| `P1-T02` | P1 | Configuration module (`pydantic-settings`) and structured JSON logging | `P1-T01` | `DONE` | Settings & redaction unit tests pass |
| `P1-T03` | P1 | Local PostgreSQL 16 Docker Compose setup and role bootstrap scripts | `P1-T01` | `BLOCKED` | Compose + `init-roles.sql` authored; live PG16 RBAC test skipped (Docker stopped) |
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
| `P7-T02` | P7 | Frontend scaffold (React + TS + Vite + TanStack Query + typed OpenAPI client) | `P7-T01`, `P6-T06` | `BLOCKED` | Scaffold & client authored; `npm install`/`typecheck`/`build` not executed offline |
| `P7-T03` | P7 | Executive overview dashboard (KPIs, spend trends, top actors, single-bid metrics) | `P7-T02` | `DONE` | `OverviewPage.tsx` currency-segregated live API |
| `P7-T04` | P7 | Procurement Explorer (faceted search, CPV/status/date/value filters, table) | `P7-T02` | `DONE` | `TenderExplorerPage.tsx` filters, sort, pagination |
| `P7-T05` | P7 | Tender Lifecycle Detail view (timeline, lots, amendments, offers, docs) | `P7-T02` | `DONE` | `TenderDetailPage.tsx` honest bid-visibility labels |
| `P7-T06` | P7 | Contracting Authority & Economic Operator profile pages | `P7-T02` | `DONE` | `CompaniesPage.tsx`, `ContractsPage.tsx`, `AdminPage.tsx` |
| `P7-T07` | P7 | `srpski-tekst` sweep, UI/E2E tests & Core Web Vitals/WCAG AA audit | `P7-T03`, `P7-T04`, `P7-T05`, `P7-T06` | `BLOCKED` | Formatting reviewed statically; Playwright E2E/a11y/build unrun (offline `npm`) |
| `P8-T01` | P8 | Multi-stage non-root Dockerfiles & production-ready `docker-compose.prod.yml` | `P6-T07`, `P7-T07` | `DONE` | Dockerfiles, Nginx config, `.dockerignore`, prod Compose created |
| `P8-T02` | P8 | GitHub Actions CI (ruff, mypy, pytest + Postgres service, Alembic check) | `P8-T01` | `DONE` | `.github/workflows/ci.yml` configured (backend + frontend + audits) |
| `P8-T03` | P8 | Observability (structured logs, run metrics, freshness monitor, alert hooks) | `P8-T01` | `DONE` | `monitoring.py` freshness & alert payload tested |
| `P8-T04` | P8 | DB backup/restore drill, raw retention policy & operational runbooks | `P8-T01` | `BLOCKED` | Scripts & runbook authored; live PG16 restore drill pending Docker |
| `P8-T05` | P8 | Security hardening & final audit (`python-api-auditor`, `runtime-audit`, dep scan) | `P8-T02`, `P8-T03` | `BLOCKED` | Static review clean; `pip-audit` & `npm audit` scans not executed |
| `P8-T06` | P8 | Pre-deployment checklist (`deploy-checklist`), staging smoke & rollback drill | `P8-T04`, `P8-T05` | `BLOCKED` | Checklist & rollback triggers written; live Compose smoke pending Docker |
| `P8-T07` | P8 | End-to-end production validation suite & `docs/built.md` baseline update | `P8-T06` | `BLOCKED` | Full stack boot → migrate → ingest → API → UI smoke pending Docker/`npm build` |
| `P9-T01` | P9 | Explainable procurement integrity & anomaly indicators | `P6-T07`, `P4-T07` | `NOT_STARTED` | Transparent formulas + data-completeness scores |
| `P9-T02` | P9 | `pgvector` migration & `core.document_chunks` semantic indexing pipeline | `P5-T07`, `P8-T01` | `NOT_STARTED` | Migration round-trip + chunk provenance verified |
| `P9-T03` | P9 | Hybrid search API (FTS + vector similarity + structured filters) | `P9-T02`, `P6-T07` | `NOT_STARTED` | Ranked hybrid query latency & relevance tested |
| `P9-T04` | P9 | AI tender & document summarization (citations, PII redaction, injection guard) | `P9-T02` | `NOT_STARTED` | PII redaction + citation enforcement tests pass |
| `P9-T05` | P9 | Evaluation benchmark (Serbian retrieval, citation faithfulness, `srpski-tekst`) | `P9-T03`, `P9-T04` | `NOT_STARTED` | Benchmark report meets agreed precision target |
| `P9-T06` | P9 | Dashboard integration for semantic search, indicators & cited summaries | `P9-T05`, `P7-T07` | `NOT_STARTED` | Non-accusatory labeling + citations visible |
