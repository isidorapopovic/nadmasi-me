# Tasks: Phase 6 — FastAPI Backend & Analytical Queries

**Phase:** Phase 6  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P6-T01` — Analytical `mart` Materialized Views & Atomic Refresh Pipeline

- **Unique Identifier:** `P6-T01`
- **Description:** Author Alembic migration `0004_mart_views` creating unique-indexed materialized views `mart.mv_authority_spend_yearly`, `mart.mv_supplier_wins_summary`, `mart.mv_cpv_market_concentration`, `mart.mv_single_bid_risk_indicators`, and `mart.mv_procurement_lifecycle_metrics` (strictly grouped by `currency` and carrying `data_completeness_score`). Implement `mart_refresh` module & CLI command.
- **Dependencies:** `P4-T07`
- **Expected Deliverables:** `alembic/versions/0004_mart_views.py`, `src/procurement_intel/analytics/mart_refresh.py`.
- **Acceptance Criteria:** Concurrent refresh succeeds without blocking readers; mixed currencies never summed together; migration round-trip passes.
- **Testing Requirements:** Postgres SQL accuracy tests verifying known fixture totals and currency segregation.
- **Completion Status:** `DONE`

### `P6-T02` — FastAPI Skeleton, `proc_api_ro` Session, CORS, Headers & Health Endpoints

- **Unique Identifier:** `P6-T02`
- **Description:** Build FastAPI app factory using read-only `proc_api_ro` session dependency (`def` handlers for sync SQLAlchemy), explicit CORS allowlist, security headers middleware, global typed error handlers (hiding stack traces in prod), configurable `/docs` toggle, and `/api/v1/health` + `/api/v1/ready`.
- **Dependencies:** `P6-T01`
- **Expected Deliverables:** `src/procurement_intel/api/{app.py,deps.py,security.py,routers/health.py}`.
- **Acceptance Criteria:** Write attempts via API DB session fail with Postgres permission error; CORS rejects non-allowlisted origins.
- **Testing Requirements:** `tests/api/test_health.py` + `proc_api_ro` write-rejection test.
- **Completion Status:** `DONE`

### `P6-T03` — Procurement, Notice, Lot & Search Endpoints

- **Unique Identifier:** `P6-T03`
- **Description:** Implement paginated `GET /api/v1/procurements`, `GET /api/v1/procurements/{id}` (full detail: lots, notices, status history, amendments, optional documents), and dual-script search filters (query text, CPV prefix, authority PIB, status, procedure type, date range, value range, currency).
- **Dependencies:** `P6-T02`
- **Expected Deliverables:** `src/procurement_intel/analytics/queries/procurements.py`, `src/procurement_intel/api/routers/procurements.py`, Pydantic v2 schemas.
- **Acceptance Criteria:** Strict `response_model`; `limit <= 100` enforced; Cyrillic/Latin/ASCII queries match consistently; no N+1 queries.
- **Testing Requirements:** `tests/api/test_procurements_api.py` (including query-count assertion & 422 limit test).
- **Completion Status:** `DONE`

### `P6-T04` — Contracting Authority, Economic Operator, Award & Contract Endpoints

- **Unique Identifier:** `P6-T04`
- **Description:** Implement `GET /api/v1/authorities`, `/{id}`, `GET /api/v1/operators`, `/{id}` (with historical awards/contracts/win stats), `GET /api/v1/awards`, and `GET /api/v1/contracts` + `/{id}` (including amendments/suppliers).
- **Dependencies:** `P6-T02`
- **Expected Deliverables:** `src/procurement_intel/analytics/queries/entities.py`, `src/procurement_intel/api/routers/{entities.py,awards_contracts.py}`.
- **Acceptance Criteria:** Clean 404 handling; strict Pydantic `response_model`; zero internal `meta`/`stg` fields leaked.
- **Testing Requirements:** `tests/api/test_entities_api.py`.
- **Completion Status:** `DONE`

### `P6-T05` — Analytical Intelligence & Safe UTF-8 Export Endpoints

- **Unique Identifier:** `P6-T05`
- **Description:** Expose `/api/v1/analytics/{overview,spend-trends,top-authorities,top-suppliers,cpv-concentration,single-bid,lifecycle-metrics}` backed by `mart.mv_*`, plus bounded CSV/JSON export endpoint with RFC 5987 UTF-8 `Content-Disposition` and CSV formula-injection neutralization.
- **Dependencies:** `P6-T01`, `P6-T02`
- **Expected Deliverables:** `src/procurement_intel/analytics/queries/market.py`, `src/procurement_intel/api/routers/{analytics.py,exports.py}`.
- **Acceptance Criteria:** Serbian diacritics in filenames export with HTTP 200; formula cells neutralized; currencies cleanly separated.
- **Testing Requirements:** `tests/api/test_analytics_api.py` and export header/injection tests in `tests/api/test_exports_and_security.py`.
- **Completion Status:** `DONE`

### `P6-T06` — Rate Limiting, Admin Auth Guard & OpenAPI Schema Export

- **Unique Identifier:** `P6-T06`
- **Description:** Add `slowapi` rate limiting (stricter on search/export routes), protect `/api/v1/admin/refresh-marts` with constant-time bearer token check (`hmac.compare_digest`), and export versioned `docs/openapi.json`.
- **Dependencies:** `P6-T03`, `P6-T04`, `P6-T05`
- **Expected Deliverables:** Rate-limit wiring, `src/procurement_intel/api/routers/admin.py`, `docs/openapi.json`.
- **Acceptance Criteria:** Excess requests return HTTP 429; unauthenticated admin calls return HTTP 401; `docs/openapi.json` parses cleanly.
- **Testing Requirements:** Rate-limit & auth tests in `tests/api/test_exports_and_security.py`.
- **Completion Status:** `DONE`

### `P6-T07` — API Contract Suite & Security Audits (`api-recon`, `python-api-auditor`, `runtime-audit`)

- **Unique Identifier:** `P6-T07`
- **Description:** Execute full API test suite plus `api-recon`, `python-api-auditor`, and local `runtime-audit` (Band 1–2 against local test server only — NEVER against official portals). Remediate any Critical/High findings and update `docs/built.md`.
- **Dependencies:** `P6-T06`
- **Expected Deliverables:** Audit reports in `api-recon/` and `assets/findings/`, remediated code if any, updated `docs/built.md`.
- **Acceptance Criteria:** Zero unresolved Critical/High findings; `uv run pytest` exit 0.
- **Testing Requirements:** Fresh test & audit outputs recorded.
- **Completion Status:** `DONE`
