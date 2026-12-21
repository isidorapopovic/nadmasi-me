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


## 2026-12-21 — Full Remediation, Staging Validation & Phase 9 (009a–009d)
- **PostgreSQL 16 & Docker (`P1-T03`, `P8-T04`, `P8-T06`, `P8-T07`):** Fixed `docker/postgres/init-roles.sh` (LF, `set_config` silent password binding, `proc_migrator` ownership), `.gitattributes`, `alembic/versions/0001_initial_foundation.py` grant preservation, and missing runtime dependencies in `pyproject.toml`. Verified live PG 16.14 RBAC, Alembic `0001`–`0004` round-trips, `pg_dump`/`pg_restore` drill (5.08s), and `docker-compose.prod.yml` staging boot & restart recovery.
- **Technical Debt & Multi-Source Registry (P3, P6):** Added `src/procurement_intel/sources/registry.py`, `src/procurement_intel/ingestion/reprocess.py` (`backfill` & `reprocess-raw` CLI subcommands), `src/procurement_intel/api/rate_limit.py` (`SlidingWindowRateLimiter` with HTTP `429` + `Retry-After`), and `alembic/versions/0004_phase9_intelligence.py` (`mart.mv_*` views + Phase 9 tables).
- **Phase 9 (`009a`–`009d`):**
  - `src/procurement_intel/analytics/risk_indicators.py` — explainable non-accusatory risk indicators with `NOT_YET_PUBLIC` suppression & HHI concentration.
  - `src/procurement_intel/alerts/amendments.py` — deduplicated amendment diff events & watchlist subscription matching.
  - `src/procurement_intel/search/hybrid.py` — incremental `core.document_chunks` indexing & Serbian Latin/Cyrillic hybrid RRF search.
  - `src/procurement_intel/ai/{pii_redactor.py,rag_qa.py}` — Serbian ZZPL PII redaction (JMBG/phone/email/bank; preserves PIB/MB), prompt-injection defense, post-generation grounding verifier, citation-grounded Q&A, and eligibility extraction.
  - `src/procurement_intel/analytics/{price_analysis.py,competitors.py}` & `src/procurement_intel/matching/engine.py` — currency/VAT-safe price bands, observed competitor/consortium analytics, and explainable tender matching.
  - `src/procurement_intel/api/intelligence_routes.py`, `src/procurement_intel/eval/benchmark.py`, `frontend/src/pages/IntelligencePage.tsx`, `frontend/e2e/app.spec.ts`.
- **Verification:** `69 passed, 0 failed, 0 skipped` on live PG 16.14; Vite strict build passed; Playwright E2E + axe-core WCAG AA (`1 passed`, 0 critical/serious violations) against live Docker staging stack; Bandit `0` med/high issues.


## 2026-12-21 — Phase 10 & Phase 11: Commercial MVP, Real Authorized Data Ingestion, ER, Lifecycle & DQ
- **Phase 10:** `TedEuAdapter`, `LocalExportAdapter` XML/PDF/manifest support, `AnnotationStore` + 100-question template + `EvaluationPage.tsx`, document-based Commercial MVP (`commercial/assessment.py`, `TenderAssessmentPage.tsx`, `/api/v1/commercial/*`).
- **Phase 11:**
  - `alembic/versions/0005_phase11_lifecycle_and_er.py` & `src/procurement_intel/db/models/lifecycle.py` (`core.procurement_lifecycle_events`, `core.entity_resolution_candidates`, `meta.data_quality_reports`, `mart.refresh_all_marts()`).
  - `src/procurement_intel/sources/ted_eu.py` (paginated backfill, date/CPV query builder, exponential backoff + jitter) & `src/procurement_intel/sources/world_bank.py` (`WorldBankProcurementAdapter`, CC-BY 4.0).
  - `src/procurement_intel/enrichment/entity_resolution.py`, `src/procurement_intel/analytics/lifecycle.py`, `src/procurement_intel/quality/framework.py`, `src/procurement_intel/ingestion/phase11_pipeline.py` + `ingest-live-authorized` CLI.
  - **Live Populated DB (`procurement_intel` on PG 16.14):** `100` real authorized international procurement procedures involving Serbia (`50` TED Europa v3 + `50` World Bank Serbia), `100` lifecycle events, `4/4` `mart.mv_*` views refreshed, `6/6` DQ checks passed, `0` duplicates on idempotent Pass 2, and `100` unverified real-document evaluation candidates in `data/eval/phase11_real_candidate_questions.json`.
  - Live DQ/coverage/ER dashboard exposed via `/api/v1/sources/live-metrics`, `/api/v1/admin/dq-coverage`, and `AdminPage.tsx`.


## 2026-12-21 — Phase 13: Structural Test Isolation & Real Multi-Entity Corpus
- **Structural Test Isolation (`P13-T01`):** `docker-compose.test.yml` + `docker/postgres/init-test-roles.sh` (ephemeral tmpfs PG16 on `127.0.0.1:5439` with separate `proc_test_*` credentials verified unable to connect to `procurement_intel` on `5432`).
- **Real Populated Corpus (`P13-T02`–`P13-T09`):** `src/procurement_intel/ingestion/phase13_enrichment.py` + `src/procurement_intel/documents/ocr_quality.py`. Live `procurement_intel` (PG 16.14) now holds: **`231` procedures**, **`175` notices**, **`166` companies** (`98` buyers, `68` suppliers), **`101` awards**, **`135` real stored documents** (`35` TED XML/HTML + `100` WB CC-BY 4.0 HTML), **`576` indexed search chunks**, **`372` lifecycle events**, **`19` ER review candidates**, and **`409` immutable raw artifacts**.
- **Strict Eval Gate & Ruff Cleanup (`P13-T11`, `P13-T12`):** `AnnotationStore.approve(...)` rejects answerable records missing ground truth; `100` candidates in `data/eval/phase11_real_candidate_questions.json` linked 1:1 to real stored & indexed documents (`human_approved: false`); `38` functional Ruff warnings fixed.


---

## Phase 14 — Advanced Document Intelligence & Hybrid Retrieval (Verified 2026-12-21)

- **Containerized Serbian OCR Runtime (`docker/Dockerfile.backend`):** `tesseract-ocr 5.5.0` with `srp` (Cyrillic), `srp_latn` (Latin), `eng`, `poppler-utils`, `pytesseract`, and `Pillow` integrated with `ocr_quality.py` (verified live in `nadmasi-backend-ocr:p14`).
- **Multi-Document Bundles & Layout-Aware Parsing (`src/procurement_intel/documents/bundles.py`):** 11-category bundle classification, HTML/pipe table & heading extraction using honest structural locators (`section:*`, `table:*`, `page:*`), and structure-aware semantic chunking (`560` chunks across `135` real docs).
- **Hybrid Retrieval v2 (`src/procurement_intel/search/retrieval_v2.py`):** Local CPU-only 128-dim `local_multilingual_ngram_v2_d128` embeddings + BM25 with CPV/PIB/ISO/date boost + RRF + deterministic pairwise reranker (`14–16 ms` avg query latency).
- **14-Category Structured Requirements & Amendment Diff (`src/procurement_intel/documents/requirements_v2.py`):** Deterministic European currency/threshold/deadline extraction (`158` requirements across `135` real docs) + `diff_requirement_sets` distinguishing confirmed amendments from unconfirmed newer documents.
- **Deterministic Citation Verification & Grounded Q&A v2 (`src/procurement_intel/ai/citation_verifier.py`):** 7-check citation validator, cross-document contradiction detection, prompt-injection defense, and Serbian ZZPL PII redaction.
- **Upgraded Workspaces:** Multi-document bundle workspace (`POST /api/v1/commercial/assess-bundle`, `TenderAssessmentPage.tsx`) and human review approve/reject/correct workflow with audit trail (`POST /api/v1/eval/annotations/{id}/decision`, `EvaluationPage.tsx`).
- **Verification:** `83 passed, 3 skipped` on structurally isolated ephemeral PG16 (`:5439`), `Bandit=0`, `tsc --noEmit && vite build` passing (`42` modules).


---

## Phase 15 — AI Evaluation Governance, Experiment Registry & Semantic Model Adapters (Verified 2026-12-21)

- **Evaluation Dataset Governance (`src/procurement_intel/eval/governance.py`):** Procedure-grouped `dev`/`val`/`frozen_test` splits (`0` procedure leakage), document SHA-256 tracking, 18-category coverage auditing (`data/eval/phase15_dataset_v1.json`).
- **Evaluation Metrics Suite (`src/procurement_intel/eval/metrics.py`):** `Precision@1/@3/@5/@10`, `Recall@3/@5/@10`, `MRR`, `nDCG@5/@10`, `MAP`, requirement extraction P/R/F1, deterministic citation validity vs semantic entailment separation, and exact OCR CER/WER — enforcing `BLOCKED_HUMAN_REVIEW` when verified ground truth is absent.
- **Reproducible Experiment Registry (`src/procurement_intel/eval/experiment_registry.py`):** Lightweight JSON + CSV experiment tracking (`docs/evidence/P15-experiment-registry.json` & `.csv`) with git commit, hardware, RSS, peak Python memory, and latency percentiles.
- **Semantic Model Catalog & `VectorModelStore` (`src/procurement_intel/search/semantic_models.py`):** Strict separation of `DETERMINISTIC_NGRAM_BASELINE` from `PRETRAINED_TRANSFORMER` / `PRETRAINED_CROSS_ENCODER`, E5 `query: `/`passage: ` prefixing, and dimension-enforced exact cosine search (`315 KiB`, `7.20 ms` p50 on `560` real chunks).
- **Upgraded 8-Action Human Annotation Workspace (`annotations.py`, `commercial_routes.py`, `EvaluationPage.tsx`):** Supports `APPROVE`, `CORRECT_ANSWER`, `CORRECT_EVIDENCE`, `CHANGE_LOCATOR`, `REJECT`, `MARK_UNANSWERABLE`, `FLAG_AMBIGUOUS`, and `REQUEST_EXPERT_REVIEW`.
- **Verification:** `88 passed, 3 skipped` on structurally isolated ephemeral PG16 (`:5439`), `Bandit=0`, frontend `tsc --noEmit && vite build` passing (`42` modules).


---

## Phase 15B — Live CPU ML Runtime, Pretrained Semantic Retrieval & Zero-Skip PG Verification (Verified 2026-12-21)

- **Optional CPU ML Runtime (`pyproject.toml` `[ml]`):** Pinned `sentence-transformers==6.3.0`, `transformers==5.27.1`, `tokenizers==0.23.3`, `huggingface-hub==2.8.0`, `torch==2.11.0+cpu`; core deterministic platform continues functioning with ML disabled.
- **Live Pretrained Models (`src/procurement_intel/search/semantic_models.py`, `scripts/run_phase15b_ml_pipeline.py`):**
  - `PretrainedMultilingualEmbedder` (`intfloat/multilingual-e5-small`, 384d, MIT) embedded `560/560` real chunks (`875 KiB`, `docs/evidence/p15b_e5_small_embeddings.json`, sr Latin/Cyrillic cosine `0.9371`).
  - `PretrainedCrossEncoderReranker` (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, Apache-2.0) executed in `EXP-G` (`653.51 ms` p50, optional).
- **Executed Experiments & Workqueue:** `EXP-D` (`50.85 ms` p50), `EXP-E` (`83.78 ms` p50), `EXP-G` (`653.51 ms` p50) recorded in `docs/evidence/P15B-experiment-registry.csv`; `30` `dev` candidates staged in `data/eval/phase15b_dev30_workqueue.json` (`UNVERIFIED`).
- **Verification:** **`91 passed, 0 skipped`** (`33.15s`) on structurally isolated ephemeral PG16 (`:5439`), `Bandit=0`, frontend `tsc --noEmit && vite build` passing.
