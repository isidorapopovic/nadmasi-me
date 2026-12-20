# Project Constitution — Serbian Public Procurement Intelligence Platform

**Version:** 1.0.0  
**Status:** Proposed (Awaiting User Approval — Phase 0)  
**Effective Date:** 2026-12-20  
**Governance Model:** Spec Kit (`Specify → Clarify → Plan → Tasks → Implement → Validate`)

> This Constitution defines non-negotiable engineering, data, security, compliance, and delivery rules for all phases (Phase 1 through Phase 9). Every specification (`spec.md`), implementation plan (`plan.md`), and task breakdown (`tasks.md`) must pass the **Constitution Check Gate** before implementation begins. Amendments require an Architecture Decision Record (ADR) under `docs/adr/` and explicit user sign-off.

---

## 1. Engineering Principles (MVP Simplicity First)

1. **Approved MVP Stack Only:**
   - Python **3.12+** (local runtime verified: 3.13; `uv` available with 3.12/3.14)
   - PostgreSQL **16+**
   - SQLAlchemy **2.0** (typed ORM & Core)
   - Alembic (versioned schema migrations)
   - Pydantic **v2** (configuration & data validation; no deprecated v1 `@validator`/`Config` syntax)
   - `requests` or `Playwright` — strictly based on verified source behavior and permitted access in Phase 2
   - Pandas where tabular transformation or CSV/Excel normalization genuinely benefits from it
   - Pytest (unit, integration, migration, and contract tests)
   - Local raw JSON/file archival storage (`data/raw/`)
   - Configurable daily batch scheduling (OS-native Windows Task Scheduler or Linux cron/systemd)
2. **Forbidden in MVP Without Explicit Approval + ADR:**
   - **No** Kafka, Spark, Kubernetes, Redis, Airflow, microservices, or distributed compute/storage infrastructure during Phases 1–8 unless a documented quantitative threshold is breached and approved via a new ADR.
3. **Architecture for Evolution:** Keep modules decoupled behind clean seams so local storage, batch scheduling, or synchronous extractors can be replaced later without rewriting domain logic.
4. **No Speculative Generality:** Do not build abstractions, plugin registries, or multi-tenant layers until at least two real adapters or an approved phase requirement demand them.

---

## 2. Data Integrity Requirements

1. **ACID Transactions:** All relational writes occur inside explicit SQLAlchemy transactions with clean rollback on failure. No partial-batch corruption is permitted in `core`.
2. **Financial Precision:** Store all monetary values as PostgreSQL `NUMERIC(18,2)` (Python `Decimal`) — **never** `FLOAT` or `REAL`. Always store an explicit ISO 4217 currency code (`RSD`, `EUR`, etc.) and, where known from source, a VAT basis indicator (`VAT_EXCLUDED`, `VAT_INCLUDED`, `UNKNOWN`).
3. **Temporal Integrity:** Store all system/audit timestamps in UTC (`TIMESTAMPTZ`). Preserve official business dates (`publication_date`, `submission_deadline`, `award_date`, `contract_signed_date`) with their original `Europe/Belgrade` semantics (as `DATE` or timezone-aware `TIMESTAMPTZ`).
4. **Serbian Dual-Script & Encoding Rules:**
   - UTF-8 everywhere (database encoding, HTTP decoding checks, raw archives, API JSON, exports).
   - Preserve original official Serbian text verbatim (Cyrillic or Latin as published) in `*_raw` / canonical source columns.
   - Generate separate normalized Latin/ASCII search columns (`*_normalized`) using explicit Serbian transliteration rules (handling digraphs `lj`/`nj`/`dž` accurately and avoiding 1:1 naive replacement traps). Never mutate official legal names in place.
5. **Explicit Nullability & Honesty:** Missing official source fields are stored as `NULL` (never invented defaults such as `0`, `""`, or `"N/A"`). Zero value (`0.00`) is distinct from unknown value (`NULL`).
6. **Foreign Key & Domain Constraints:** Enforce PostgreSQL foreign keys, `CHECK` constraints (e.g., non-negative values where applicable, valid ISO currency length), and enum/lookup integrity in `core`.

---

## 3. Idempotency

1. **Safe Re-Execution:** Running any extraction, staging load, transformation, document extraction, or mart refresh command twice against the same inputs **must** produce identical database state and zero duplicate rows.
2. **Natural Keys:** Every entity loaded from an external source defines a deterministic natural key tuple `(source_system, source_entity_type, source_natural_id)` with a PostgreSQL `UNIQUE` constraint.
3. **Content Hashing:** Compute `SHA-256` digests (`payload_sha256` / `content_sha256`) on canonical serialized raw payloads and downloaded binaries. Unchanged payloads are recorded as no-ops without creating spurious history rows.
4. **Upsert Semantics:** Promote from `stg` to `core` exclusively using PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` (or merge-on-diff) inside atomic transactions.
5. **Replayability:** Every `core` transformation must be reproducible solely from immutable raw archives under `data/raw/` without re-contacting external portals.

---

## 4. Modularity & Seams

1. **Deep Modules:** Follow `codebase-design` principles — put substantial behavior behind small, explicit interfaces placed at real seams.
2. **Core Architectural Seams:**
   - `SourceExtractor` — hides HTTP/Open Data CSV/ZIP/Playwright fetching details behind a small batch/page interface.
   - `RawArtifactStore` — hides filesystem layout and atomic writes (MVP: local disk; future: S3/MinIO).
   - `StagingLoader` — validates and loads raw artifacts into `stg` tables and routes invalid items to `meta.quarantine_records`.
   - `DomainRepository` / `Transformer` — maps validated staging records into normalized `core` tables and status history.
   - `DocumentParser` — hides PDF/DOCX/XLSX/OCR libraries behind a single text + table + metadata extraction contract.
3. **Dependency Injection:** Pass database sessions, HTTP clients, clocks, and storage paths into modules rather than hardcoding globals or instantiating live network clients inside transformers.
4. **Strict Layer Boundaries:** Extractors never write directly to `core`. API routers never execute raw portal requests or mutate `core` data.

---

## 5. Error Handling & Resilience

1. **Typed Exception Hierarchy:** Distinguish failure classes explicitly:
   - `TransientSourceError` (timeouts, HTTP 500/502/503/504, connection resets) → retry with exponential backoff + jitter.
   - `RateLimitError` (HTTP 429, explicit `Retry-After`) → respect `Retry-After` header, slow down, or abort batch gracefully.
   - `SchemaDriftError` (missing required columns, unexpected payload structure change) → halt promotion, alert operator, preserve raw artifact.
   - `DataQualityError` (threshold breach across batch) → block `stg → core` promotion, record metrics in `meta.data_quality_checks`.
   - `PermanentParseError` (single malformed row/file) → isolate record in `meta.quarantine_records`; continue batch unless failure ratio exceeds threshold.
2. **No Silent Failures:** Never swallow exceptions with bare `except:` blocks or silently substitute defaults on parse failures.
3. **Circuit Breakers:** If a single batch encounters a parse/DQ failure rate above the configured threshold (default: `10%` or `50` consecutive errors), stop promotion from `stg` to `core`, mark run `FAILED_DQ` in `meta.ingestion_runs`, and preserve raw artifacts for inspection.
4. **Structured Logging:** Emit structured JSON logs carrying `run_id`, `source_system`, `entity_type`, `phase`, `duration_ms`, and `error_class`. Never log secrets, tokens, or full PII dumps.

---

## 6. Testing Standards

1. **Test-Driven Development (TDD):** New business logic, parsers, validators, normalizers, and bug fixes follow the Red → Green → Refactor cycle (`test-driven-development` skill).
2. **Testing at Seams:** Write focused unit tests, real PostgreSQL integration tests (covering migrations up/down, constraints, upserts, and queries), and FastAPI contract tests (`testing-strategy` skill).
3. **Strict Fixture Separation:**
   - `tests/fixtures/synthetic/` — explicitly prefixed `synthetic_*`, labeled synthetic in file headers. Permitted for isolated unit, schema, idempotency, and edge-case tests.
   - `tests/fixtures/captured/` — sanitized real payloads captured during Phase 2 verified reconnaissance, used for parser regression tests.
   - **Hard Rule:** Passing tests on synthetic fixtures is **never** accepted as proof that live official source integration works.
4. **Evidence Before Completion:** No task or phase may be marked `DONE` without running the full verification command and inspecting fresh exit code and test output (`verification-before-completion` skill).

---

## 7. Data Lineage & Auditability

1. **Immutable Raw Archive:** Store fetched payloads and binary files immutably under:
   `data/raw/{source_system}/{entity_type}/{YYYY}/{MM}/{DD}/{natural_id}_{sha256_prefix}.{ext}`
   Write atomically (temp file → fsync → rename) and never overwrite an existing file with different bytes.
2. **Manifest Registration:** Record every ingestion execution in `meta.ingestion_runs` and every archived artifact in `meta.raw_artifacts` with: `source_url`, `fetched_at_utc`, `http_status`, `content_type`, `byte_size`, `content_sha256`, `parser_version`, and `run_id`.
3. **Row-Level Back-Links:** Every `stg` and `core` record stores `last_run_id`, `raw_artifact_id` (or link table), `first_seen_at_utc`, and `last_seen_at_utc`.
4. **Lifecycle History:** Status and key field changes on procurements, awards, and contracts append records to `core.procurement_status_history` / `core.procurement_amendments` / `core.contract_amendments` rather than erasing historical state.

---

## 8. Security

1. **Secrets Hygiene:** Zero hardcoded credentials, API keys, or DB passwords in code or committed configs. Use `pydantic-settings` reading from environment variables or an untracked `.env` file (`.env.example` committed with placeholders only).
2. **Database Least Privilege:** Separate PostgreSQL roles:
   - `proc_migrator` — DDL migrations only (Alembic).
   - `proc_ingestor` — read/write to `meta`, `stg`, `core`, refresh `mart`.
   - `proc_api_ro` — `SELECT` only on `core` and `mart` (used by FastAPI).
3. **Query & Input Safety:** Parameterized SQLAlchemy queries exclusively (zero f-string SQL). Strict Pydantic validation on all inputs and API payloads (`extra="forbid"` where appropriate).
4. **SSRF & Domain Allowlist:** Outbound fetchers and document downloaders accept URLs **only** from an explicit HTTPS allowlist (`data.gov.rs`, `jnportal.ujn.gov.rs`, and verified official subdomains discovered in Phase 2), disable blind cross-origin redirects, and block private/link-local IP ranges.
5. **Untrusted Document Safety:** Enforce maximum download size, magic-byte/MIME validation, `Path.resolve()` containment against path traversal, zip-bomb decompression limits, `defusedxml` for XML parsing, and subprocess/parser timeouts.
6. **API & AI Security:** FastAPI endpoints enforce explicit `response_model`, bounded pagination, explicit CORS allowlist, rate limiting, and auth guards on operational endpoints. Phase 9 LLM integrations enforce prompt-injection delimiting and PII redaction gates before external calls.

---

## 9. Documentation Requirements

1. **Single Authoritative Progress Tracker:** `docs/progress-tracker.md` is the canonical source of truth for status across all 9 phases and must stay 1:1 synchronized with `specs/*/tasks.md`.
2. **Spec Kit Artifacts:** Every phase maintains `spec.md`, `plan.md`, and `tasks.md` under `specs/NNN-phase-name/`.
3. **Domain Glossary:** `GLOSSARY.md` defines canonical Serbian and English domain terms without implementation clutter.
4. **ADRs:** Material, hard-to-reverse trade-offs are recorded under `docs/adr/NNNN-title.md` with explicit alternatives, consequences, and revisit triggers.
5. **Zero Fabrication:** Unverified portal behaviors, schemas, endpoints, or HTML selectors must be tagged `UNVERIFIED — verify in Phase 2` or `PROVISIONAL — confirm against live payload in Phase 2`. Never document guesses as facts.
6. **Built Record:** Once implementation starts (Phase 1+), maintain `docs/built.md` recording only what actually exists in code.

---

## 10. Incremental Development & Approval Gates

1. **Phase Gate Discipline:** Execute strictly one phase at a time following:
   `Specify → Clarify → Plan → Tasks → Implement → Validate → User Approval`
2. **No Scope Bleed:** Do not implement Phase N+1 features while executing Phase N. Defer newly discovered ideas to the appropriate phase spec or backlog.
3. **Small Vertical Slices:** Break tasks into reviewable, independently testable units with clear dependencies and acceptance criteria.

---

## 11. Compliance with Authorized Data Access & Reuse

1. **Official Open Data First:** Prefer official machine-readable exports and documented public APIs (e.g., Serbia's National Open Data Portal `data.gov.rs` uData REST API and Kancelarija za javne nabavke CSV/ZIP datasets) before considering direct portal HTML/browser collection.
2. **Verify Before Automating:** Before running automated collection against any host in Phase 2, inspect and record: `robots.txt`, Terms of Use, Open Data license (attribution/share-alike/reuse clauses), and rate/load guidance.
3. **Respectful Collection:**
   - Default conservative rate limit: `<= 1 req/sec` per host (configurable, reduced immediately on HTTP 429/503 or latency spikes).
   - Identifiable, honest `User-Agent` string including project name and contact reference.
   - Off-peak scheduling for daily incremental jobs and full backfills.
4. **Strict Prohibition on Circumvention:** Never bypass CAPTCHAs, anti-bot challenges, login walls, authentication tokens, IP blocks, or access-control boundaries. If a target resource is gated by any of these, stop automated access, document the restriction, and escalate to authorized/official alternatives.
5. **Attribution & Data Protection:** Preserve official source attribution in datasets, API metadata, and UI screens. Handle any personal data (e.g., contact person names, emails, or sole-proprietor details inside documents/notices) in accordance with Serbian Personal Data Protection Law (ZZPL) principles — minimize exposure, restrict retention where appropriate, and redact before external AI processing.
