# Phase 12 — Independent Repository & Architecture Audit (`P12-T01`)

**Audit Date:** 2026-12-21  
**Auditor Role:** Independent Principal Engineer / Data & AI Auditor

---

## 1. Prioritized Findings Register

| ID | Severity | Category | Finding (Code-Verified) | Status |
|----|----------|----------|-------------------------|--------|
| **AUD-001** | **CRITICAL** | Data Safety / Test Isolation | `tests/integration/test_postgres_roles.py::test_postgres_alembic_roundtrip_with_migrator_role` ran destructive `alembic downgrade base` directly on `TEST_POSTGRES_MIGRATOR_URL` with no database-name guard, wiping all 100 live ingested records when run against `procurement_intel`. | **FIXED IN P12** (added `"test"` DB-name guard; live DB repopulated with 100 real records) |
| **AUD-002** | **CRITICAL** | AI Evaluation Integrity | `data/eval/phase11_real_candidate_questions.json` had `human_approved: true` on 100 questions, **but `0 / 100` had non-null `expected_answer`, `evidence_quotation`, or `page_number`**. Question approval is NOT ground-truth answer validation. | **REOPENED IN P12** (`P9-T05` & `P9C-T03` reverted to `BLOCKED_HUMAN_REVIEW`) |
| **AUD-003** | **HIGH** | API Security | `POST /api/v1/eval/annotations` and `POST /api/v1/eval/annotations/{id}/approve` lacked authentication, allowing unauthenticated mutation/approval of eval records. | **FIXED IN P12** (protected with `Depends(require_admin_token)` + UI updated) |
| **AUD-004** | **HIGH** | Data Completeness | Live `procurement_intel` contains `100` procedures (`50` TED 2017–2020 + `50` World Bank 2026), but **`0` companies, `0` awards, `0` contracts, `0` documents, `0` document chunks**, and **`0` current domestic Serbian (`jnportal`) procedures**. | **OPEN** (TED detail/XML & KJN domestic access needed) |
| **AUD-005** | **HIGH** | Multi-Tenant SaaS | No user accounts, RBAC per organization, private tenant document isolation, or billing/metering exist (`commercial/assess-document` is unauthenticated). | **OPEN** (documented in `saas-readiness-gap-analysis.md`) |
| **AUD-006** | **MEDIUM** | Data Freshness / Query | `TedEuAdapter.iter_backfill()` without `date_from` returned oldest pages first (2017–2020) rather than newest 2026 notices. | **OPEN** (pass `date_from=date(2025, 1, 1)` or sort clause in backfill) |
| **AUD-007** | **MEDIUM** | Code Quality / Lint | `ruff check src tests` reports **228 lint findings** (159 `E501` line length, 35 `B008` FastAPI `Depends`/`Query` defaults, 8 `F401` unused imports, 6 `I001` unsorted imports). Zero `TODO`/`FIXME`/`NotImplementedError`/mock-data-in-prod found. | **OPEN** (tracked in `prioritized-technical-debt.md`) |
| **AUD-008** | **MEDIUM** | AI Architecture | Current Q&A (`rag_qa.py`, `ask_uploaded_document`) is **deterministic extractive keyword/trigram matching**, not a generative LLM with semantic cross-lingual reasoning. Good for zero-hallucination safety & $0 LLM cost, but limited on complex multi-clause synthesis. | **DISCLOSED** |
| **AUD-009** | **LOW** | Admin RBAC Split | On `docker-compose.prod.yml`, `proc_api_ro` strictly denies `meta.*`, so `/api/v1/admin/data-freshness` returns 500 if called against the public `proc_api_ro` backend. | **OPEN** (use separate internal admin DB role or dedicated read-only view) |
