# Phase 12 — Actual Live PostgreSQL 16 Database Inventory (`P12-T02`)

**Audit Date:** 2026-12-21  
**Database:** Live `procurement_intel` on PostgreSQL `16.14` (`procurement-intel-postgres`)  
**Rule:** Actual SQL `SELECT count(*)` values only — upstream API search totals are NOT reported as database records.

---

## 1. Exact Table Counts

| Schema.Table | Actual Live Row Count | Notes |
|--------------|----------------------|-------|
| `core.tenders` | **100** | 50 `ted_europa_v3` + 50 `world_bank_procnotices` |
| `core.procurement_lifecycle_events` | **100** | Observed `PUBLISHED` events (`1` per ingested procedure) |
| `core.tender_notices` | **0** | Not populated from summary search APIs |
| `core.tender_lots` | **0** | Not populated from summary search APIs |
| `core.tender_awards` | **0** | Not populated yet |
| `core.contracts` | **0** | Not populated yet |
| `core.contract_amendments` | **0** | Not populated yet |
| `core.companies` (buyers + suppliers) | **0** | Summary responses omit structured buyer/supplier PIB/MB |
| `core.tender_bids` / `core.offer_bidders` | **0** | Not publicly disclosed in summary feeds |
| `core.tender_documents` | **0** | Full tender PDFs not fetched in automated backfill |
| `core.extracted_requirements` / `core.document_chunks` | **0** | Populated on-demand during document upload/indexing |
| `core.entity_resolution_candidates` | **0** | `0` companies ingested to match |
| `meta.failed_ingestion_records` | **0** | `0` quarantined records |
| **Distinct CPV codes (`core.tenders`)** | **24** | All from `ted_europa_v3` (World Bank has `NULL` CPV) |
| **Evaluation questions (`phase11_real_candidate_questions.json`)** | **100** | **`0` with human-verified ground-truth answers/citations** |

---

## 2. Breakdown by Source, Year, Country & Currency

| Source System | Scope / Country | Year | Currency | Actual DB Count |
|---------------|-----------------|------|----------|-----------------|
| `ted_europa_v3` | International (Serbia `SRB`) | 2017 | `EUR` | **3** |
| `ted_europa_v3` | International (Serbia `SRB`) | 2018 | `EUR` | **5** |
| `ted_europa_v3` | International (Serbia `SRB`) | 2019 | `EUR` | **16** |
| `ted_europa_v3` | International (Serbia `SRB`) | 2020 | `EUR` | **26** |
| `world_bank_procnotices` | International (Serbia `RS`) | 2026 | `USD` | **50** |
| **Domestic RS (`jnportal` / `data.gov.rs`)** | Serbian Domestic | 2021–2026 | `RSD` | **0** |

---

## 3. Completeness, Uniqueness, Freshness & Referential Integrity
- **Completeness:** `title_raw`: 100% (`100/100`), `published_date_local`: 100% (`100/100`), `primary_cpv_code`: 50% (`50/100`), `estimated_value`: 0% (`0/100` — summary APIs omit value).
- **Uniqueness:** `0` duplicate `(source_system, source_natural_id)` pairs.
- **Freshness:** Latest successful run `2026-12-21` (fresh within 72h).
- **Referential Integrity:** 100% FK-valid across PostgreSQL 16 constraints.
