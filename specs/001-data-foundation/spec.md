# Feature Specification: Phase 1 — Data Engineering Foundation

**Spec ID:** `001-data-foundation`  
**Phase:** Phase 1  
**Status:** `IN_PROGRESS`  
**Spec Kit Stage:** `Specify → Plan → Tasks → Implement → Validate`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Establish a modular, production-ready Python 3.12+ and PostgreSQL 16+ data engineering foundation — covering environment configuration, structured JSON logging, immutable raw data storage, SQLAlchemy 2.0 models for all 12 initial procurement entities, Alembic migrations, Pydantic v2 validation schemas, transactional repository abstractions, and automated tests using a clearly labeled synthetic fixture.

## 2. Scope

### In Scope
1. Modular Python project structure (`src/procurement_intel/`).
2. Configurable PostgreSQL 16+ database connectivity (plus Docker Compose & least-privilege role bootstrap scripts).
3. SQLAlchemy 2.0 typed ORM models for all **12 required initial entities** (+ `meta.raw_artifacts` lineage manifest):
   - `core.tenders`
   - `core.tender_notices`
   - `core.tender_lots`
   - `core.tender_documents`
   - `core.companies` (supporting Contracting Authority, Economic Operator/Bidder, or both)
   - `core.tender_bids`
   - `core.tender_awards`
   - `core.contracts`
   - `core.tender_versions`
   - `meta.ingestion_runs`
   - `meta.ingestion_checkpoints`
   - `meta.failed_ingestion_records`
   - `meta.raw_artifacts` (lineage companion)
4. Alembic database migration (`0001_initial_foundation`) with full reversible `upgrade` / `downgrade`.
5. Pydantic v2 validation schemas explicitly distinguishing **estimated**, **submitted bid**, **awarded**, and **final contract** monetary values.
6. Immutable local raw data storage (`RawArtifactStore` protocol + `LocalRawArtifactStore`) with SHA-256 content hashing.
7. Structured JSON logging with `run_id` context and secret redaction.
8. Environment configuration via `pydantic-settings` (`.env.example` committed, `.env` gitignored).
9. Transactional, idempotent database repository abstractions separating extraction, validation, transformation, and loading.
10. Automated Pytest suite covering connectivity, migrations, foreign keys, duplicate prevention, insert/update idempotency, validation, transaction rollback, and null handling using an explicitly labeled synthetic fixture (`tests/fixtures/synthetic/`).

### Out of Scope (Non-Goals)
- Live web scraping or network calls to `data.gov.rs` or `jnportal.ujn.gov.rs` (Phase 2).
- Incremental scheduling / cron jobs / retry orchestrators (Phase 3).
- Binary document downloading or PDF/DOCX/XLSX parsing (Phase 5).
- FastAPI backend endpoints (Phase 6), Frontend UI (Phase 7), Docker production hardening/CI (Phase 8), AI/semantic search (Phase 9).
- Kafka, Spark, Kubernetes, Redis, Airflow, microservices.

## 3. Reconciliation Note (Phase 0 → Phase 1 Execution)

Phase 0 originally deferred `economic_operators`, `offers`, `award_decisions`, `contracts`, and `documents` tables to Phases 4–5. For Phase 1 implementation, all 12 core entities are promoted into the **initial Phase 1 schema** (`core.tenders`, `core.tender_notices`, `core.tender_lots`, `core.tender_documents`, `core.companies`, `core.tender_bids`, `core.tender_awards`, `core.contracts`, `core.tender_versions`, `meta.ingestion_runs`, `meta.ingestion_checkpoints`, `meta.failed_ingestion_records`) so the full procurement lifecycle schema, lineage, and value distinctions are locked and tested from day one. Source-specific identifiers remain adaptable (`PROVISIONAL — verify in Phase 2`).

## 4. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | Modular Python package with strict separation of `config`, `logging`, `storage`, `validation`, `db`, `repositories`, `pipeline`, and `cli`. | Must | Import & structure verification |
| FR-002 | Typed settings via `pydantic-settings`; secrets via env vars only; missing required config raises explicit `ValidationError`. | Must | Unit tests |
| FR-003 | SQLAlchemy 2.0 models cover all 12 required entities + `meta.raw_artifacts` with explicit PKs, FKs, UNIQUE constraints, indexes, CHECK constraints, and nullable fields. | Must | Metadata + constraint tests |
| FR-004 | Distinct monetary columns (`estimated_value`, `bid_value`, `awarded_value`, `final_contract_value`) use `NUMERIC(18,2)` (`Decimal`), never `FLOAT`, paired with ISO 4217 `currency` and `vat_basis`. | Must | Schema + Pydantic tests |
| FR-005 | Preserve original Serbian text (`*_raw`), `source_system`, `source_natural_id`, `source_url`, and UTC `TIMESTAMPTZ` ingestion timestamps. | Must | Round-trip DB tests |
| FR-006 | One tender supports multiple notices, lots, bids, awards, documents, and immutable versions. | Must | Cardinality integration tests |
| FR-007 | Atomic `LocalRawArtifactStore` writes content-addressed files with SHA-256 hashing and refuses path traversal or destructive overwrites. | Must | Storage unit + DB tests |
| FR-008 | Repository layer enforces transactional idempotent upserts, SHA-256 change detection, version appending, and rollback on failure. | Must | Repository integration tests |
| FR-009 | Explicit Pydantic v2 validation errors and failed-record capture in `meta.failed_ingestion_records`. | Must | Validation + pipeline tests |

## 5. Acceptance Criteria

- [ ] All 10 Phase 1 objectives implemented with zero live scraping, APIs, frontend, or AI.
- [ ] All 8 Phase 1 tasks (`P1-T01`–`P1-T08`) executed and updated in `docs/progress-tracker.md` and `specs/001-data-foundation/tasks.md`.
- [ ] All automated tests pass with fresh command output; synthetic fixture clearly labeled `SYNTHETIC`.
- [ ] `docs/built.md` created accurately reflecting actual implemented code.
- [ ] Clear documentation of local run instructions and any environment limitation (e.g., PostgreSQL container verification if Docker daemon is stopped).
