# Evidence: `P8-T06` — Staging Compose Build, Smoke Test & Restart/Recovery Validation

**Date:** 2026-12-21  
**Status:** `DONE`

---

## 1. Production Bug Found & Fixed During Staging Validation
- On initial `docker-compose.prod.yml` boot, `backend` returned `HTTP 502` because `pyproject.toml` omitted runtime packages (`fastapi`, `uvicorn[standard]`, `requests`, `openpyxl`, `pypdf`, `defusedxml`) needed by Phase 2/5/6/9 modules.
- **Fix:** Declared all required runtime packages in `pyproject.toml` and rebuilt `nadmasi-staging-backend`.

## 2. Staging Smoke Test Results (`docker-compose.prod.yml`, project `nadmasi-staging`)
- **Multi-stage non-root container builds:**
  - `nadmasi-staging-frontend` (`node:22-alpine` → `nginxinc/nginx-unprivileged:1.27-alpine`) — **BUILT & HEALTHY**
  - `nadmasi-staging-backend` (`python:3.12-slim` non-root `appuser`) — **BUILT & STARTED**
  - `nadmasi-staging-postgres` (`postgres:16-alpine`, internal network only — `5432` not published to host) — **HEALTHY**
- **Alembic migrations inside `ingestion` batch container:** `0001 -> 0002 -> 0003 -> 0004_phase9_intelligence` — **PASSED**
- **Live HTTP probes via Nginx (`http://127.0.0.1:8080`):**
  - `GET /api/v1/health` → `{"status":"ok","db_connected":true}` (**200**)
  - `GET /api/v1/analytics/overview` → **200**
  - `GET /api/v1/intelligence/competition` → **200**
  - `GET /api/v1/admin/data-freshness` (no Bearer token) → **401 Unauthorized**
- **RBAC boundary observation:** When authenticated to `/api/v1/admin/data-freshness`, `proc_api_ro` strictly denied access to `meta.*` (confirming least-privilege isolation). Operational admin endpoints require either a dedicated read-only view or explicit `GRANT SELECT ON meta.ingestion_runs, meta.ingestion_checkpoints` if exposed on the public API instance.
- **Restart / Recovery drill:** `docker compose -f docker-compose.prod.yml -p nadmasi-staging restart backend` → `GET /api/v1/health` returned `{"status":"ok","db_connected":true}` within 5 seconds.
- Disposable staging stack torn down cleanly (`down -v`).
