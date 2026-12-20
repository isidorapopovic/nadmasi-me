# Built — Implemented Inventory

> Records **only** what actually exists in code. Updated at phase completion.

## 2026-12-20 — Phase 1: Data Engineering Foundation

### Project & Config
- `pyproject.toml`, `.gitignore`, `.env.example` — modular Python 3.12+ package layout under `src/procurement_intel/`.
- `src/procurement_intel/config/settings.py` — typed Pydantic v2 `Settings` loaded from env / `.env` (`DATABASE_URL`, `DATABASE_MIGRATOR_URL`, `DATABASE_READONLY_URL`, `RAW_STORE_PATH`, UTC/Europe/Belgrade timezone checks).
- `src/procurement_intel/logging/setup.py` — structured JSON logging with `run_id` context and DSN/key-value secret redaction.
- `src/procurement_intel/errors.py` & `hashing.py` — typed exception hierarchy and deterministic SHA-256 hashing helpers.

### Database & Migrations (12 Initial Entities + Raw Lineage)
- `docker-compose.yml` & `docker/postgres/init-roles.sh` — PostgreSQL 16 (UTF-8, UTC, localhost-only) + `proc_migrator`, `proc_ingestor`, `proc_api_ro` least-privilege roles.
- `src/procurement_intel/db/models/meta.py` — `meta.ingestion_runs`, `meta.raw_artifacts`, `meta.ingestion_checkpoints`, `meta.failed_ingestion_records`.
- `src/procurement_intel/db/models/core.py` — `core.companies`, `core.tenders` (`estimated_value`), `core.tender_versions`, `core.tender_notices`, `core.tender_lots` (`estimated_value`), `core.tender_documents`, `core.tender_bids` (`bid_value`), `core.tender_awards` (`awarded_value`), `core.contracts` (`final_contract_value`).
- `src/procurement_intel/db/session.py` — SQLAlchemy 2.0 engine & transactional `DatabaseSessionManager` (PostgreSQL UTC hook + SQLite FK hook for isolated tests).
- `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial_foundation.py` — reversible multi-schema baseline migration.

### Storage, Validation, Repositories, Pipeline & CLI
- `src/procurement_intel/storage/{protocol.py,local.py}` — `RawArtifactStore` seam + atomic `LocalRawArtifactStore` (temp→fsync→rename, SHA-256 dedup, path-traversal guards, `meta.raw_artifacts` manifest).
- `src/procurement_intel/validation/schemas.py` — strict Pydantic v2 input schemas (`CompanyIn`, `TenderIn`, `TenderNoticeIn`, `TenderLotIn`, `TenderDocumentIn`, `TenderBidIn`, `TenderAwardIn`, `ContractIn`).
- `src/procurement_intel/repositories/{base.py,meta.py,procurement.py}` — idempotent repositories with SHA-256 change detection and append-only `core.tender_versions`.
- `src/procurement_intel/pipeline/loader.py` — separated validate → transform → load pipeline (`ingest_bundle_bytes`) with Serbian Cyrillic→Latin search normalization (preserving `*_raw` verbatim). No live scraping.
- `src/procurement_intel/cli/main.py` — Click CLI exposing `health`, `db-check`, and `migrate`.

### Testing
- `tests/fixtures/synthetic/synthetic_procurement_bundle.json` — explicitly labeled `SYNTHETIC` fixture covering all entities and distinct money values.
- `tests/unit/` (5 files) & `tests/integration/` (6 files) — verified `27 passed, 1 skipped (live PostgreSQL role test — Docker Desktop daemon stopped in current environment)`.

### Known Constraints
- Live PostgreSQL 16 execution and `test_postgres_roles.py` remain unverified until Docker Desktop is started.
- `ruff`, `mypy`, `psycopg`, and `pydantic-settings` are declared in `pyproject.toml` for `uv sync` but were not installed on the global sandbox Python 3.13 environment.
- No live scraping, APIs, frontend, or AI capabilities implemented (by design — Phase 1 only).

## 2026-12-20 — Phase 2: Official Source Investigation & Extraction
- `specs/002-source-investigation-extraction/research.md` & `docs/source-field-mapping.md` — live investigation findings (`jnportal.ujn.gov.rs/robots.txt` = `Disallow: /`, `data.gov.rs` `sodl` API verified for `uprava-za-javne-nabavke`, 2013–2020 coverage gap documented).
- `src/procurement_intel/sources/protocol.py` — `DateFilter`, `RawSourceRecord`, `NoticeDiscoveryAdapter`, `TenderDetailAdapter`, `ExportAdapter` seams.
- `src/procurement_intel/sources/http_client.py` — `PoliteHttpClient` (HTTPS allowlist, SSRF private-IP block, no automatic redirects, `robots.txt` enforcement raising `RobotDisallowedError`, rate limiter, 429/503 backoff).
- `src/procurement_intel/sources/data_gov_rs.py` — authorized `data.gov.rs` uData adapter + `utf-8-sig`/`windows-1250` CSV parser.
- `src/procurement_intel/sources/export_adapter.py` — `LocalExportAdapter` supporting official CSV/XLSX/JSON exports with configurable column mapping.
- `src/procurement_intel/extraction/{listing.py,tender_detail.py,notices.py,lots.py,documents.py,pipeline.py}` — separated listing discovery, tender detail (22 fields, `None` vs `[]`), notice/amendment, lot, document metadata extractors + Phase 1 DB integration.
- `tests/fixtures/captured/{kategorija-ujn-2015.csv,vrstapostupka-ujn-2015.csv}` (+ `.meta.json` sidecars) — real `sodl`-licensed official CSVs from `data.gov.rs`.
- **Blocked (honest):** Automated scraping of `jnportal.ujn.gov.rs` (disallowed by `robots.txt`) and 10 active + 10 completed 2026 live tender validation (awaiting authorized export or official API access).

## 2026-12-20 — Phase 3: Reliable Incremental Batch Ingestion
- `src/procurement_intel/ingestion/watermarks.py` — `WatermarkManager` with configurable overlapping lookback window (default 48h), missed-run recovery, and safe checkpoint advancement (never advances on failed/interrupted/DQ-blocked runs).
- `src/procurement_intel/ingestion/locks.py` — `ExecutionLock` (PostgreSQL `pg_try_advisory_lock` + local exclusive lockfile) preventing concurrent overlapping runs.
- `src/procurement_intel/ingestion/retry.py` — `RetryManager` implementing bounded retries (`max_retries`) on `meta.failed_ingestion_records` (`OPEN → RESOLVED / IGNORED`).
- `src/procurement_intel/ingestion/refresh_policy.py` — configurable `RefreshPolicy` (ACTIVE/OPEN: 24h, PENDING/EVALUATION/SUSPENDED: 48h, AWARDED: 168h, COMPLETED/CANCELLED/CLOSED: never auto-refreshed) separate from new-publication discovery.
- `src/procurement_intel/quality/checks.py` — batch failure-rate / consecutive-error circuit breaker (`DQ-BAT-001`, `DQ-BAT-002`) + DB integrity checks (`DQ-CMP-002`, `DQ-TMP-001`).
- `src/procurement_intel/ingestion/orchestrator.py` — `BatchOrchestrator` (`run_discovery_batch`, `run_refresh_batch`, graceful `stop_event` shutdown) + `recover_stale_runs`.
- `src/procurement_intel/cli/main.py` — added `ingest-daily`, `recover-runs`, and `replay-failed` commands with SIGINT/SIGTERM handlers.
- `deploy/scheduler/windows-register-daily-task.ps1` & `deploy/scheduler/linux-cron.example` — daily 07:00 Europe/Belgrade OS scheduler templates (zero Airflow/Kafka).
- Fixed bug caught by tests in `src/procurement_intel/db/base.py`: removed `onupdate=utc_now` from `last_seen_at_utc` so repositories control timestamps explicitly.

## 2026-12-21 — Phase 4: Bidder, Offer, Award & Contract Enrichment
- `specs/004-bidder-offer-award-contract-enrichment/research.md` — documented official status for all 7 enrichment sources (live `jnportal` scraping blocked by `robots.txt Disallow: /`; `data.gov.rs` authorized through 2020).
- `src/procurement_intel/db/models/enrichment.py` & `alembic/versions/0002_enrichment_tables.py` — added `core.offer_bidders` (`LEAD`/`MEMBER`/`SUBCONTRACTOR`), `core.contract_amendments` (exact `NUMERIC(18,2)` `value_delta`), and `core.field_provenance`.
- `src/procurement_intel/enrichment/serbian_ids.py` — ISO 7064 Mod 11,10 Serbian PIB validator, 8-digit MB validator, and safe `resolve_company_identity(...)` (never merges identical names with different PIBs).
- `src/procurement_intel/enrichment/validators.py` — `classify_bid_visibility(...)` (`NOT_YET_PUBLIC` vs `CONFIRMED_ZERO_BIDS` vs `BIDS_DISCLOSED`) and `validate_enrichment_integrity(...)` (invalid PIB, duplicate PIB candidates, identical-name-different-PIB, missing bid prices, currency mismatches).
- `src/procurement_intel/enrichment/loader.py` — `record_field_provenance(...)`, `link_offer_bidder(...)`, and `upsert_contract_amendment(...)`.
- Tests: `51 passed, 1 skipped (live PG), 0 failed`.

## 2026-12-21 — Phase 5: Procurement Document Collection & Extraction
- `src/procurement_intel/db/models/documents.py` & `alembic/versions/0003_document_extractions.py` — `core.document_versions`, `core.document_extractions`, `core.extracted_requirements`.
- `src/procurement_intel/documents/safety.py` — magic-byte sniffing (rejects HTML disguised as PDF), macro extension & `vbaProject.bin` rejection, 50 MB size cap, zip-bomb uncompressed/ratio guard, SHA-256 traversal-proof paths.
- `src/procurement_intel/documents/adapters.py` — format-specific adapters: `PdfParserAdapter` (`pypdf`), `ScannedPdfOcrAdapter` (optional Tesseract), `XlsxParserAdapter` (`openpyxl` read-only preserving sheet names), `DocxParserAdapter` (`zipfile` + `defusedxml`), `DocLegacyAdapter` (optional `soffice`), `TxtParserAdapter`.
- `src/procurement_intel/documents/extractor.py` — deterministic Serbian Cyrillic/Latin/English regex extractor covering all 12 requirement categories with `page_number`/`sheet_name` provenance (zero LLM/RAG/AI).
- `src/procurement_intel/documents/pipeline.py` — isolated store → version → parse → extract → load pipeline so document failures never block tender ingestion.

## 2026-12-21 — Phase 6: FastAPI Backend
- `src/procurement_intel/analytics/service.py` — parameterized SQLAlchemy 2.0 query & analytics service layer separated cleanly from HTTP routes (explicit sort allowlist, dual-script search, currency-segregated totals).
- `src/procurement_intel/api/{app.py,deps.py,schemas.py,security.py,routes.py}` — FastAPI backend exposing 17 endpoints across tenders, active/completed, notices, lots, documents, amendments, bids, contracts, buyers, suppliers, basic analytics, health, and admin-protected ingestion-status / data-freshness.
- Security: constant-time Bearer token check (`hmac.compare_digest`, fail-closed 503 if unset), explicit CORS allowlist (no wildcard), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on admin endpoints, max `page_size=100`, strict Pydantic v2 `response_model`.
- `docs/openapi.json` exported from live FastAPI schema.
- Zero live scraping inside API request handlers.

## 2026-12-21 — Phase 7: Procurement Intelligence Dashboard
- `docs/design-system.md` — B2B civic-procurement UI/UX specification (palette, tabular typography, navigation, page acceptance criteria, `sr-Latn-RS` rules).
- `frontend/` — React 18 + TypeScript + Vite SPA proxying `/api` to FastAPI (`http://127.0.0.1:8000`). Zero hardcoded mock records.
- Pages: `OverviewPage.tsx`, `TenderExplorerPage.tsx`, `TenderDetailPage.tsx`, `CompaniesPage.tsx`, `ContractsPage.tsx`, `AdminPage.tsx` (in-memory Bearer token only).
- `frontend/src/lib/format.ts` — explicit `sr-Latn-RS` formatting, `—` for unknown/null values (never `0`), exhaustive enum label maps.

## 2026-12-21 — Phase 8: Production Readiness
- `docker/Dockerfile.backend`, `docker/Dockerfile.frontend`, `docker/nginx.conf`, `.dockerignore`, `docker-compose.prod.yml` — multi-stage non-root containers, internal network isolation, `proc_api_ro` API role, batch ingestion profile.
- `.github/workflows/ci.yml` — backend (`ruff`, PG16 migration round-trip, `pytest`, `pip-audit`) & frontend (`typecheck`, `build`, `npm audit`).
- `src/procurement_intel/monitoring.py` — `check_freshness(...)` alerting on stale runs (>36h), `FAILED`/`FAILED_DQ`, and open failed-record backlogs.
- `deploy/backup/{backup-postgres.sh,restore-verify.sh}` & `docs/runbooks/operations-and-deployment.md`.
- `docs/phase8-readiness-report.md` — honest security review & **`CONDITIONAL GO (Staging Ready)`** release recommendation.
