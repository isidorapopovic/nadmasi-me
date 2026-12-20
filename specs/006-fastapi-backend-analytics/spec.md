# Feature Specification: Phase 6 — FastAPI Backend & Analytical Queries

**Spec ID:** `006-fastapi-backend-analytics`  
**Phase:** Phase 6  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Expose the curated procurement lifecycle (`core`) and pre-aggregated analytical read models (`mart`) through a fast, strictly typed, read-only, rate-limited FastAPI REST API with OpenAPI specification, Serbian-safe CSV/JSON exports, and full static + dynamic security audit clearance.

## 2. Scope

### In Scope
- Analytical `mart` materialized views and concurrent refresh pipeline (`P6-T01`).
- FastAPI app skeleton using **read-only DB role `proc_api_ro`**, explicit CORS allowlist, security headers, structured request logging, and `/health` + `/ready` endpoints (`P6-T02`).
- Procurement, notice, lot, and dual-script search endpoints with strict Pydantic v2 `response_model` and pagination caps (`limit <= 100`) (`P6-T03`).
- Contracting authority, economic operator, award decision, and contract detail + history endpoints (`P6-T04`).
- Analytical intelligence & UTF-8 CSV/JSON export endpoints with RFC 5987 `Content-Disposition` (`P6-T05`).
- Per-IP rate limiting, auth guard for operational/admin endpoints, and exported `openapi.json` schema for Phase 7 frontend generation (`P6-T06`).
- Contract tests + `api-recon` + `python-api-auditor` + `runtime-audit` (local target only) (`P6-T07`).

### Out of Scope (Non-Goals)
- Direct portal scraping inside API request handlers.
- Vector/semantic search endpoints (Phase 9).
- Frontend UI (Phase 7).

## 3. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | API connects exclusively with PostgreSQL role `proc_api_ro` (`SELECT` only on `core` & `mart`). | Must | DB permission test |
| FR-002 | Every collection endpoint enforces bounded pagination (`default 25`, `max 100`). | Must | API contract test |
| FR-003 | Every route declares explicit Pydantic v2 `response_model` and strict input validation (`extra="forbid"` where applicable). | Must | `api-recon` + OpenAPI test |
| FR-004 | Analytical totals always segregate by `currency` (never silently sum `RSD` + `EUR`). | Must | Analytics endpoint test |
| FR-005 | Exports handle Serbian diacritics in filenames (`filename*=UTF-8''...`) without HTTP 500 errors and neutralize CSV formula injection (`=`, `+`, `-`, `@`). | Must | Export security test |
| FR-006 | Operational endpoints (e.g., manual mart refresh) require explicit admin bearer token verified via `hmac.compare_digest`. | Must | 401/403 auth tests |

## 4. Non-Functional Requirements

- P95 latency `< 300 ms` for paginated list/detail queries; `< 1.5 s` for `mart` analytical queries.
- Zero unresolved Critical/High findings from `python-api-auditor` and `runtime-audit`.

## 5. Acceptance Criteria

- [ ] `openapi.json` exported cleanly for Phase 7 client codegen.
- [ ] `api-recon`, `python-api-auditor`, and local `runtime-audit` reports clean (0 Critical/High).
- [ ] All 7 tasks (`P6-T01`–`P6-T07`) marked `DONE`.
