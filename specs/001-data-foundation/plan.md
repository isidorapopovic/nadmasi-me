# Implementation Plan: Phase 1 — Data Engineering Foundation

**Plan ID:** `001-data-foundation`  
**Spec:** [spec.md](./spec.md)  
**Data Model:** [data-model.md](./data-model.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Constitution:** [.specify/memory/constitution.md](../../.specify/memory/constitution.md)  
**Status:** `IN_PROGRESS`  

---

## 1. Goal

Deliver a complete, tested Phase 1 data engineering foundation with all 12 initial procurement entities, Alembic migrations, Pydantic v2 validation, immutable raw storage, structured logging, environment configuration, transactional idempotent repositories, and an isolated synthetic-fixture pipeline test suite.

## 2. Target File Structure

```text
pyproject.toml
.gitignore
.env.example
docker-compose.yml
docker/postgres/init-roles.sql
alembic.ini
alembic/
├── env.py
└── versions/
    └── 0001_initial_foundation.py
src/procurement_intel/
├── __init__.py
├── errors.py
├── config/
│   ├── __init__.py
│   └── settings.py
├── logging/
│   ├── __init__.py
│   └── setup.py
├── hashing.py
├── storage/
│   ├── __init__.py
│   ├── protocol.py
│   └── local.py
├── db/
│   ├── __init__.py
│   ├── base.py
│   ├── schemas.py
│   ├── session.py
│   └── models/
│       ├── __init__.py
│       ├── meta.py
│       └── core.py
├── validation/
│   ├── __init__.py
│   └── schemas.py
├── repositories/
│   ├── __init__.py
│   ├── base.py
│   ├── meta.py
│   └── procurement.py
├── pipeline/
│   ├── __init__.py
│   └── loader.py          # separates validate -> transform -> load (no live scraping)
└── cli/
    ├── __init__.py
    └── main.py
tests/
├── conftest.py
├── fixtures/
│   └── synthetic/
│       └── synthetic_procurement_bundle.json
├── unit/
│   ├── test_settings.py
│   ├── test_logging.py
│   ├── test_hashing.py
│   ├── test_local_storage.py
│   └── test_validation_schemas.py
└── integration/
    ├── test_db_connectivity_and_migrations.py
    ├── test_constraints_and_cardinalities.py
    ├── test_repositories_and_idempotency.py
    ├── test_transactions_and_nulls.py
    ├── test_synthetic_pipeline.py
    └── test_postgres_roles.py   # runs automatically when PostgreSQL is reachable
```

## 3. Architectural Seams & Responsibilities

- **Extraction** *(stubbed in Phase 1 via local fixture reader only; live extractors in Phase 2)* → returns raw bytes + source metadata.
- **Raw Storage (`RawArtifactStore`)** → atomically writes bytes to `data/raw/...`, computes SHA-256, records `meta.raw_artifacts`.
- **Validation (`validation.schemas`)** → Pydantic v2 strict models rejecting invalid currencies, negative values, bad dates, naive timestamps, and unexpected fields; errors route to `meta.failed_ingestion_records`.
- **Transformation (`pipeline.loader`)** → maps validated Pydantic models into ORM payloads, computes canonical `payload_sha256`, preserves original Serbian text verbatim alongside optional normalized text, converts `Europe/Belgrade` dates cleanly.
- **Loading (`repositories.*`)** → transactional SQLAlchemy 2.0 repositories performing idempotent insert/update on `(source_system, source_natural_id)`, appending `core.tender_versions` only when `payload_sha256` changes, and rolling back atomically on error.

## 4. Constitution Check Gate

| Pillar | Status | How Complied |
|--------|--------|--------------|
| 1. MVP Simplicity | PASS | Pure Python + PostgreSQL 16 + SQLAlchemy 2.0 + Alembic + Pydantic v2 + local disk. |
| 2. Data Integrity | PASS | `NUMERIC(18,2)`, explicit `currency`/`vat_basis`, UTC `TIMESTAMPTZ`, Serbian text verbatim, honest `NULL`s. |
| 3. Idempotency | PASS | Natural keys + `payload_sha256` + version-on-change semantics. |
| 4. Modularity & Seams | PASS | Separate `config`, `logging`, `storage`, `validation`, `db`, `repositories`, `pipeline`, `cli`. |
| 5. Error Handling | PASS | Typed exception hierarchy + `meta.failed_ingestion_records` + JSON logs. |
| 6. Testing Standards | PASS | Labeled `synthetic_` fixture; full suite covers connectivity, migrations, FKs, dedup, rollback, nulls. |
| 7. Data Lineage | PASS | `meta.raw_artifacts` + `meta.ingestion_runs` + row-level `last_run_id`/`raw_artifact_id`. |
| 8. Security | PASS | Env vars only, `.env` gitignored, secret redaction in logs, parameterized SQL, least-privilege DB roles. |
| 9. Documentation | PASS | Specs, data model, tasks, tracker, and `docs/built.md` synchronized. |
| 10. Incremental Dev | PASS | Strictly Phase 1; zero scraping, API, frontend, or AI. |
| 11. Authorized Access | PASS | Zero external network requests. |

## 5. Verification Strategy

1. Unit & integration tests run via `pytest` (using PostgreSQL when `DATABASE_URL` points to a running Postgres 16 server, or isolated SQLite temp DB with `PRAGMA foreign_keys=ON` for local schema/repository/transaction verification when Docker is unavailable — explicitly reported).
2. Alembic `upgrade head → downgrade base → upgrade head` verified programmatically.
3. CLI smoke test: `health` and `db-check`.
