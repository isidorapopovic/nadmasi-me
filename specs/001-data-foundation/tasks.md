# Tasks: Phase 1 — Data Engineering Foundation

**Phase:** Phase 1  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P1-T01` — Repository Initialization, `.gitignore`, `pyproject.toml` & Package Layout

- **Unique Identifier:** `P1-T01`
- **Description:** Create `pyproject.toml` with approved MVP dependencies, `.gitignore` protecting `.env` / `data/raw/` / caches, `.env.example`, package layout (`src/procurement_intel/`), typed exception hierarchy (`errors.py`), and canonical SHA-256 hashing helpers (`hashing.py`). Leave `antigravity-skills/` untouched.
- **Dependencies:** User approval of Phase 0.
- **Expected Deliverables:** `pyproject.toml`, `.gitignore`, `.env.example`, `src/procurement_intel/{__init__.py,errors.py,hashing.py}`.
- **Acceptance Criteria:** Clean modular package structure importable with zero forbidden MVP dependencies (no Kafka/Spark/Airflow/Redis).
- **Testing Requirements:** `tests/unit/test_hashing.py` and import smoke check.
- **Completion Status:** `DONE`

### `P1-T02` — Configuration Module (`pydantic-settings`) & Structured JSON Logging

- **Unique Identifier:** `P1-T02`
- **Description:** Implement typed `Settings` loading database URLs, raw storage path, timezone defaults (`UTC` / `Europe/Belgrade`), and log level from environment variables, plus structured JSON logger attaching `run_id` context and redacting secrets/passwords/tokens.
- **Dependencies:** `P1-T01`
- **Expected Deliverables:** `src/procurement_intel/config/settings.py`, `src/procurement_intel/logging/setup.py`.
- **Acceptance Criteria:** Missing/invalid settings raise explicit `ValidationError`; logs parse as valid JSON; credentials never appear in output.
- **Testing Requirements:** `tests/unit/test_settings.py`, `tests/unit/test_logging.py`.
- **Completion Status:** `DONE`

### `P1-T03` — Local PostgreSQL 16 Docker Compose & Role Bootstrap Scripts

- **Unique Identifier:** `P1-T03`
- **Description:** Create `docker-compose.yml` running PostgreSQL 16 (`UTF-8`, `UTC`, healthcheck, localhost bind only) and `docker/postgres/init-roles.sql` bootstrapping `proc_migrator`, `proc_ingestor`, and `proc_api_ro` from environment variables.
- **Dependencies:** `P1-T01`
- **Expected Deliverables:** `docker-compose.yml`, `docker/postgres/init-roles.sql`.
- **Acceptance Criteria:** Valid Compose config and least-privilege SQL grants (`proc_api_ro` SELECT-only on `core`/`mart`).
- **Testing Requirements:** `tests/integration/test_postgres_roles.py` (executes against live Postgres when available; skips cleanly with reason when Docker daemon is unavailable).
- **Completion Status:** `BLOCKED` *(Compose & `init-roles.sql` authored; live PostgreSQL 16 + `proc_api_ro` RBAC test skipped because Docker Desktop daemon is stopped.)*

### `P1-T04` — SQLAlchemy 2.0 Engine, Session Management & All 12+1 Declarative Models

- **Unique Identifier:** `P1-T04`
- **Description:** Implement SQLAlchemy 2.0 typed declarative models covering all 12 required initial entities (`tenders`, `tender_notices`, `tender_lots`, `tender_documents`, `companies`, `tender_bids`, `tender_awards`, `contracts`, `tender_versions`, `ingestion_runs`, `ingestion_checkpoints`, `failed_ingestion_records`) plus `meta.raw_artifacts`, and configurable `SessionFactory` with transaction context manager and UTC enforcement.
- **Dependencies:** `P1-T02`, `P1-T03`
- **Expected Deliverables:** `src/procurement_intel/db/{base.py,schemas.py,session.py,models/meta.py,models/core.py}`.
- **Acceptance Criteria:** All monetary columns use `Numeric(18, 2)` (zero `Float`); distinct estimated/bid/awarded/final contract values; explicit PKs, FKs, UNIQUE, CHECK, indexes, and nullable fields.
- **Testing Requirements:** `tests/integration/test_constraints_and_cardinalities.py` and `tests/integration/test_transactions_and_nulls.py`.
- **Completion Status:** `DONE`

### `P1-T05` — Alembic Setup & Baseline Migration (`0001_initial_foundation`)

- **Unique Identifier:** `P1-T05`
- **Description:** Configure Alembic (`alembic.ini`, `alembic/env.py`) supporting configurable DSNs and multi-schema PostgreSQL (`meta`, `stg`, `core`, `mart`) as well as SQLite translation for isolated local checks. Author reversible migration `0001_initial_foundation.py` creating all Phase 1 tables, constraints, and indexes.
- **Dependencies:** `P1-T04`
- **Expected Deliverables:** `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial_foundation.py`.
- **Acceptance Criteria:** `upgrade head → downgrade base → upgrade head` round-trips cleanly with zero residual tables.
- **Testing Requirements:** `tests/integration/test_db_connectivity_and_migrations.py`.
- **Completion Status:** `DONE`

### `P1-T06` — Immutable Local `RawArtifactStore` & `meta.raw_artifacts` Registration

- **Unique Identifier:** `P1-T06`
- **Description:** Implement `RawArtifactStore` protocol and `LocalRawArtifactStore` storing bytes atomically (`temp → fsync → rename`) under `data/raw/{source}/{entity}/{YYYY}/{MM}/{DD}/{natural_id}_{sha256_prefix}.{ext}`, blocking path traversal, deduplicating identical SHA-256 content, refusing destructive overwrites, and registering metadata in `meta.raw_artifacts`.
- **Dependencies:** `P1-T05`
- **Expected Deliverables:** `src/procurement_intel/storage/{protocol.py,local.py}`.
- **Acceptance Criteria:** Atomic write, dedup, differing-content preservation, and traversal protection all pass.
- **Testing Requirements:** `tests/unit/test_local_storage.py`.
- **Completion Status:** `DONE`

### `P1-T07` — Pydantic v2 Validation Schemas, Repositories, Pipeline Loader & CLI

- **Unique Identifier:** `P1-T07`
- **Description:** Implement strict Pydantic v2 schemas (`validation/schemas.py`) for all initial entities (explicit validation errors, timezone awareness, distinct money values, Serbian text preservation), transactional idempotent repository abstractions (`repositories/`), separated validate→transform→load pipeline (`pipeline/loader.py`, zero live scraping), and CLI skeleton (`cli/main.py`: `health`, `db-check`, `migrate`).
- **Dependencies:** `P1-T05`, `P1-T06`
- **Expected Deliverables:** `src/procurement_intel/validation/schemas.py`, `src/procurement_intel/repositories/{base.py,meta.py,procurement.py}`, `src/procurement_intel/pipeline/loader.py`, `src/procurement_intel/cli/main.py`.
- **Acceptance Criteria:** Idempotent insert/update/unchanged detection; `tender_versions` appended only on content hash change; invalid records captured in `meta.failed_ingestion_records`; CLI works cleanly.
- **Testing Requirements:** `tests/unit/test_validation_schemas.py`, `tests/integration/test_repositories_and_idempotency.py`, `tests/integration/test_synthetic_pipeline.py`.
- **Completion Status:** `DONE`

### `P1-T08` — Synthetic Fixture, Automated Pytest Suite & Phase 1 Validation

- **Unique Identifier:** `P1-T08`
- **Description:** Create explicitly labeled synthetic fixture (`tests/fixtures/synthetic/synthetic_procurement_bundle.json`), run full automated Pytest suite verifying connectivity, migrations, FKs, duplicate prevention, insert/update idempotency, validation, rollback, and null handling, update `docs/built.md` and `docs/progress-tracker.md`, and stop before Phase 2.
- **Dependencies:** `P1-T07`
- **Expected Deliverables:** `tests/conftest.py`, `tests/fixtures/synthetic/synthetic_procurement_bundle.json`, `docs/built.md`, updated tracker.
- **Acceptance Criteria:** Full Pytest suite passes; synthetic fixture labeled `"_fixture_type": "SYNTHETIC"`; fresh verification output recorded.
- **Testing Requirements:** Fresh run of `python -m pytest -v`.
- **Completion Status:** `DONE`
