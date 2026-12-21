# Phase 10 — Alternative Legally Accessible Serbian & European Procurement Data Sources

**Verification Date:** 2026-12-21  
**Compliance Rule:** Strictly honors `robots.txt`, Terms of Use, open-data licenses, and commercial reuse permissions. Zero circumvention.

---

## 1. Executive Summary

While `jnportal.ujn.gov.rs` remains restricted for automated crawling (`robots.txt` = `Allow: /$` / `Disallow: /`, re-verified `2026-12-21`) and `data.gov.rs` KJN notice archives stop at 2020, **three legally authorized commercial-ready data channels** are verified for Nadmaši.me:

1. **Authorized International Open APIs (Commercial Reuse Permitted):**
   - **EU TED Search API v3** (`https://api.ted.europa.eu/v3/notices/search`) — EU Commission Decision 2011/833/EU (commercial reuse permitted with attribution). Covers EU/IPA-funded & cross-border notices referencing Serbia (`SRB`).
   - **World Bank Procurement & Projects API** (`https://search.worldbank.org/api/v2/projects`) — **CC-BY 4.0** (commercial reuse permitted with attribution). Covers World Bank-financed procurement projects and contract awards in Serbia (`RS`).
2. **User-Supplied & Official Bulk Exports (`LocalExportAdapter`):**
   - Supports **CSV, XLSX, JSON, XML** (`defusedxml`), and **PDF** tender documentation uploads with ingestion manifests, SHA-256 deduplication, and quarantine tracking.
3. **Document-Based Commercial MVP (Zero Portal Scraping Dependency):**
   - Companies upload tender documentation directly (PDF/DOCX/XLSX/TXT) for immediate eligibility extraction, required-document checklists, company-profile gap analysis, deadline/disqualification risk flags, citation-grounded Q&A, and exportable assessment reports.

---

## 2. Detailed Alternative Source Comparison

| Source | Owner | Endpoint / Access | License & Commercial Reuse | Auth / Cost | Coverage for Serbia | Freshness | Automated Adapter? |
|--------|-------|-------------------|----------------------------|-------------|---------------------|-----------|--------------------|
| **TED Europa Search API v3** | Publications Office of the EU | `POST https://api.ted.europa.eu/v3/notices/search` | EU Reuse Policy (Commission Decision 2011/833/EU) — **Commercial reuse PERMITTED** with attribution | None (free) | EU/IPA-funded & cross-border notices (`place-of-performance=SRB`) | Daily (current 2026) | **YES** (`TedEuAdapter`) |
| **World Bank Projects & Procurement API** | World Bank Group | `GET https://search.worldbank.org/api/v2/projects` | **CC-BY 4.0** — **Commercial reuse PERMITTED** with attribution | None (free) | World Bank-funded infrastructure, digitization & public-sector procurements in Serbia (`RS`) | Regular (current 2026) | **YES** (`WorldBankAdapter`) |
| **data.gov.rs — KJN Šifarnici** | Kancelarija za javne nabavke | `https://data.gov.rs/api/1/datasets/58ac43d3cbe3c810aa69cd4c/` | Serbian Open Data License (`sodl`) — **Commercial reuse PERMITTED** with attribution | None (free) | Reference codebooks (municipalities, procedure types, categories) | Ad-hoc | **YES** (`DataGovRsAdapter`) |
| **data.gov.rs — KJN Notices (2013–2020)** | Kancelarija za javne nabavke | `https://data.gov.rs/api/1/datasets/58ac73dbcbe3c810aa69cd4d/` | `sodl` — **Commercial reuse PERMITTED** | None (free) | **Historical only (2013–2020)** | Frozen at 2020 | **YES** (`HISTORICAL_ONLY`) |
| **User-Supplied Authorized Exports** | Customer / KJN Export | Admin upload API / CLI (`CSV`, `XLSX`, `JSON`, `XML`, `PDF`) | Customer-authorized | Admin Bearer token | Any period/tenders supplied | On-demand | **YES** (`LocalExportAdapter`) |
| **Licensed Commercial RS Providers** *(eKapija, Tenderi.rs, Checkpoint.rs)* | Private RS data aggregators | Commercial B2B licensing / data feed contract | Proprietary B2B data license (negotiated) | Paid B2B contract | Current domestic RS tenders | Daily | **NO** (requires commercial contract approval — not auto-purchased) |
| **EBRD Procurement Notices** | European Bank for Reconstruction & Development | `https://www.ebrd.com/work-with-us/procurement/notices.html` | Public web notices (check ToU before automating) | Free web | EBRD-financed RS infrastructure projects | Regular | **NO** (`AUTHORIZATION_REQUIRED` / unverified API) |

---

## 3. Data Provenance & Separation Rules

Every imported record carries explicit `source_system`, `source_natural_id`, `source_url`, `payload_sha256`, and `data_category`:
- `HISTORICAL` (`data.gov.rs` 2013–2020)
- `CURRENT_INTERNATIONAL` (`ted_europa_v3`, `world_bank_rs`)
- `USER_PROVIDED` (`official_export`, `admin_upload`, `commercial_mvp_upload`)
- `SYNTHETIC` (isolated automated tests only — never mixed into production datasets)
