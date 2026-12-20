# Implementation Plan: Phase 6 — FastAPI Backend & Analytical Queries

**Plan ID:** `006-fastapi-backend-analytics`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Serve procurement lifecycle records, dual-script search, entity profiles, currency-safe analytical views, and safe UTF-8 exports via a hardened read-only FastAPI backend.

## 2. Architecture & Seams

- `analytics.mart_refresh`: builds/refreshes `mart.mv_*` views atomically (`REFRESH MATERIALIZED VIEW CONCURRENTLY` with unique indexes).
- `api.deps`: injects read-only SQLAlchemy session (`proc_api_ro`), pagination validator, and optional admin token guard.
- `api.routers.{health,procurements,entities,awards_contracts,analytics,exports,admin}`: thin routers delegating parameterized queries to `analytics.queries.*` modules (zero SQL inside routers).

## 3. Tech Stack & Skills Applied

- **Stack:** FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, `slowapi` (rate limiting), `httpx` / `TestClient`, Pytest.
- **Skills:** `system-design`, `api-recon`, `python-api-auditor`, `runtime-audit`, `srpski-tekst` (UTF-8 `Content-Disposition`), `engineering-code-review`, `verification-before-completion`, `context7-mcp`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Strict least-privilege `proc_api_ro`, bounded pagination, explicit `response_model`, CORS allowlist, zero SQL string concat.

## 5. Target File Structure

```text
alembic/versions/0004_mart_views.py
src/procurement_intel/
├── analytics/{mart_refresh.py,queries/procurements.py,queries/entities.py,queries/market.py}
└── api/{app.py,deps.py,schemas.py,security.py,routers/{health.py,procurements.py,entities.py,awards_contracts.py,analytics.py,exports.py,admin.py}}
docs/openapi.json
tests/api/{test_health.py,test_procurements_api.py,test_entities_api.py,test_analytics_api.py,test_exports_and_security.py}
```

## 6. Review Focus (Top 5 Failure Modes)

1. **N+1 ORM lazy loads on tender detail endpoint:** Use explicit `selectinload`/`joinedload` and assert bounded SQL query count.
2. **Unbounded pagination (`?limit=1000000`):** Pydantic `Query(ge=1, le=100)` rejects with HTTP 422.
3. **CSV formula injection in export downloads:** Prefix cell values starting with `=`, `+`, `-`, `@`, `\t`, `\r` safely.
4. **Serbian diacritics in `Content-Disposition` causing HTTP 500:** RFC 5987 `filename*=UTF-8''...` tested explicitly.
5. **Sync SQLAlchemy blocking async event loop:** Define DB-backed FastAPI endpoints as standard `def` (threadpool) rather than `async def` calling sync sessions (per `python-api-auditor`).

## 7. Verification Strategy

`uv run pytest tests/api`, export `docs/openapi.json`, then run `api-recon`, `python-api-auditor`, and `runtime-audit` against local FastAPI server.
