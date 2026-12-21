# Evidence: `P1-T03` — Local PostgreSQL 16 Docker Compose & Role Bootstrap Validation

**Date:** 2026-12-21  
**Status:** `DONE` (All acceptance criteria verified against live PostgreSQL 16.14)

---

## 1. Environment & Root Cause Fixed
- **Docker Engine:** Docker Desktop 4.44.3 (`desktop-linux`, Engine 28.3.2, Compose v2.39.1-desktop.1)
- **PostgreSQL Image:** `postgres:16-alpine` (PostgreSQL `16.14`)
- **Bugs discovered and fixed during live verification:**
  1. `docker/postgres/init-roles.sh` had Windows CRLF line endings (`\r\n`), causing `env: can't execute 'bash\r'` inside Alpine. Fixed to LF (`#!/bin/sh`) and enforced via `.gitattributes` (`*.sh text eol=lf`).
  2. `psql` variable substitution (`:'migrator_pw'`) does not occur inside `DO $$ ... $$` blocks. Fixed using `set_config(...)` (with `\o /dev/null` so passwords are never printed to container logs) and `current_setting(...)`.
  3. `proc_migrator` lacked `CREATE` privilege on database/schemas (`public`, `meta`, `stg`, `core`, `mart`) required by Alembic. Fixed by granting `CREATE ON DATABASE` and `ALTER SCHEMA ... OWNER TO proc_migrator`.
  4. `alembic/versions/0001_initial_foundation.py` `downgrade()` dropped schemas via `DROP SCHEMA CASCADE`, stripping `proc_api_ro` schema `USAGE` grants on re-upgrade. Fixed to drop tables without dropping bootstrap schemas and idempotently re-apply `proc_ingestor` / `proc_api_ro` grants on upgrade.

---

## 2. Executed Commands & Observed Output

1. `docker compose config --quiet` → exit code `0`
2. `docker compose down -v && docker compose up -d postgres` → `procurement-intel-postgres` `Up (healthy)` on `127.0.0.1:5432->5432/tcp`
3. Alembic round-trip using `proc_migrator`:
   - `python -m alembic upgrade head` → `0001_initial_foundation -> 0002_enrichment_tables -> 0003_document_extractions` (PASS)
   - `python -m alembic downgrade base` → `0003 -> 0002 -> 0001 -> base` (PASS)
   - `python -m alembic upgrade head` → `base -> 0001 -> 0002 -> 0003` (PASS)
4. PostgreSQL RBAC & schema tests (`python -m pytest -v -m postgres`):
   - `test_postgres_version_timezone_and_schemas` — **PASSED** (PG 16.14, `TimeZone=UTC`, schemas `meta, stg, core, mart` verified)
   - `test_postgres_readonly_role_cannot_write_or_read_meta` — **PASSED** (`proc_api_ro` SELECT on `core.tenders` allowed; SELECT on `meta.ingestion_runs`, INSERT/UPDATE/DELETE on `core`, and DDL `CREATE TABLE` all rejected with `InsufficientPrivilege`)
   - `test_postgres_alembic_roundtrip_with_migrator_role` — **PASSED**
5. Full test suite against live PostgreSQL 16 (`python -m pytest -q`):
   - **Result:** `63 passed in 27.17s` (`0 failed`, `0 skipped`).
