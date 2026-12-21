# Phase 13 — Actual Live PostgreSQL 16 Procurement Data Inventory (`P13-T10`)

**Date:** 2026-12-21  
**Database:** Live `procurement_intel` on PostgreSQL `16.14` (`127.0.0.1:5432`)

---

## 1. Phase 12 Baseline vs Phase 13 Verified Counts

| Table / Metric | Phase 12 Baseline | **Phase 13 Live PG16** | Delta |
|----------------|-------------------|------------------------|-------|
| `core.tenders` (Unique Procedures) | `100` | **`231`** | **`+131` (+131%)** |
| `core.tender_notices` | `0` | **`175`** | **`+175`** |
| `core.companies` (Total Registry) | `0` | **`166`** (`98` buyers + `68` suppliers) | **`+166`** |
| `core.tender_awards` | `0` | **`101`** (`100` WB + `1` TED) | **`+101`** |
| `core.tender_documents` (Real Stored Docs) | `0` | **`135`** (`35` TED XML/HTML + `100` WB HTML) | **`+135`** |
| `core.document_chunks` (Search Index) | `0` | **`576`** (`344` TED + `232` WB) | **`+576`** |
| `core.procurement_lifecycle_events` | `100` | **`372`** | **`+272`** |
| `core.entity_resolution_candidates` | `0` | **`19`** (manual review queue) | **`+19`** |
| `meta.raw_artifacts` (Immutable SHA-256) | `100` | **`409`** | **`+309`** |
| `core.contracts` / `core.tender_lots` | `0` | **`0`** | Upstream summary feeds omit separate lot/signed-contract tables |

---

## 2. Breakdown by Source & Year (`core.tenders`)

| Source System | Scope | Year | Count |
|---------------|-------|------|-------|
| `ted_europa_v3` | International (Serbia `SRB`) | 2017 | `3` |
| `ted_europa_v3` | International (Serbia `SRB`) | 2018 | `5` |
| `ted_europa_v3` | International (Serbia `SRB`) | 2019 | `16` |
| `ted_europa_v3` | International (Serbia `SRB`) | 2020 | `26` |
| `ted_europa_v3` | International (Serbia `SRB`) | **2024** | **`75`** |
| `world_bank_procnotices` | International (Serbia `RS`) | **2026** | **`106`** |
| **Serbian Domestic (`jnportal`)** | Domestic RS | 2021–2026 | **`0`** *(deferred — `BLOCKED_EXTERNAL`)* |

---

## 3. Reproducible Verification Query
```sql
SELECT 'core.tenders' AS tbl, count(*) FROM core.tenders
UNION ALL SELECT 'core.tender_notices', count(*) FROM core.tender_notices
UNION ALL SELECT 'core.companies', count(*) FROM core.companies
UNION ALL SELECT 'core.tender_awards', count(*) FROM core.tender_awards
UNION ALL SELECT 'core.tender_documents', count(*) FROM core.tender_documents
UNION ALL SELECT 'core.document_chunks', count(*) FROM core.document_chunks
UNION ALL SELECT 'core.procurement_lifecycle_events', count(*) FROM core.procurement_lifecycle_events
UNION ALL SELECT 'core.entity_resolution_candidates', count(*) FROM core.entity_resolution_candidates;
```
