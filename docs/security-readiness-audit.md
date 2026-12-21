# Phase 12 — Independent Security & Privacy Readiness Audit (`P12-T07`)

**Audit Date:** 2026-12-21

| Security Domain | Status | Independent Audit Finding |
|-----------------|--------|---------------------------|
| **Admin Auth (`/api/v1/admin/*`, `/api/v1/eval/annotations`)** | **PASS (fixed in P12)** | Constant-time Bearer check (`hmac.compare_digest`), fail-closed `503` if `ADMIN_API_TOKEN` unset. Fixed `AUD-003` by adding `require_admin_token` to `POST /eval/annotations` and `POST /eval/annotations/{id}/approve`. |
| **Customer / Tenant Auth & Isolation** | **MISSING (Blocker for Multi-Tenant SaaS)** | No user accounts, JWT/OAuth login, organization RBAC, or tenant-scoped document isolation exist. `/api/v1/commercial/*` is unauthenticated. |
| **Database Permissions (PG16)** | **PASS** | `proc_api_ro` strictly blocked from `meta.*`, `INSERT`, `UPDATE`, `DELETE`, `DDL` (verified live). `mart.refresh_all_marts()` uses `SECURITY DEFINER` so `proc_ingestor` refreshes marts without DDL ownership. |
| **Test DB Safety** | **PASS (fixed in P12)** | Fixed `AUD-001` by blocking `alembic downgrade base` unless `"test"` is in the DB name. |
| **File Upload Safety** | **PASS** | Magic-byte sniffing, HTML-as-PDF rejection, macro extension & `vbaProject.bin` rejection, zip-bomb ratio check, `defusedxml`, 20 MB API / 50 MB parser cap. |
| **Prompt Injection & Serbian PII** | **PASS** | Redacts JMBG, phone, email, RS bank accounts (preserves PIB/MB); neutralizes prompt injection patterns before Q&A/eligibility processing. |
| **Rate Limiting & Security Headers** | **PASS** | `SlidingWindowRateLimiter` (`429` + `Retry-After`), `nosniff`, `DENY`, `no-referrer`, `no-store` on admin routes. Note: in-memory limiter is single-process only (not shared across multiple replicas). |
| **Static Analysis & Dependencies** | **PARTIAL** | Bandit: **0** medium/high issues. `npm audit`: 2 dev-only (`esbuild`/`vite` GHSA-67mh-4wv8-2f99). `pip-audit`: host env has unrelated advisories; production Docker build resolves patched wheels (`anyio 4.16.0`), but a pinned lockfile (`uv.lock`) is still needed. |
| **Data Deletion & Retention (ZZPL)** | **MISSING** | Uploaded commercial docs are processed in-memory (not persisted — low privacy risk), but there is no customer account deletion or automated raw-artifact retention purge job yet. |

### Must-Fix Before Onboarding External Paying Customers
1. Add customer authentication (JWT/OIDC) and organization-scoped authorization on `/api/v1/commercial/*`.
2. Pin backend dependencies via a lockfile and upgrade Vite (`frontend`) to eliminate `esbuild` advisory.
3. Add persistent audit logging of customer document assessments and data-deletion endpoints.
