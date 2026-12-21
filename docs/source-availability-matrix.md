# Serbian Public Procurement — Authorized Source Availability Matrix

**Verification Date:** 2026-12-21 (UTC)  
**Compliance Basis:** Project Constitution §11 (`Official Open Data First`, strict adherence to `robots.txt` and Terms of Use; zero circumvention).

---

## 1. Live Policy Verification (`2026-12-21`)

| Target | Live Check Result (`2026-12-21`) | Policy Decision |
|--------|----------------------------------|-----------------|
| `https://jnportal.ujn.gov.rs/robots.txt` | `HTTP 200` (37 bytes): `user-agent: *` / `Allow: /$` / `Disallow: /` | **RESTRICTED** — automated crawling of all non-root routes remains disallowed. Zero automated scraping permitted. |
| `https://data.gov.rs/api/1/organizations/uprava-za-javne-nabavke/` | `HTTP 200` JSON (`Канцеларија за јавне набавке`, `datasets: 2`, `dataservices: 0`) | **VERIFIED_AUTHORIZED** (under `sodl`), but datasets currently cover **2013–2020 only** (`HISTORICAL_ONLY` for notices). |

---

## 2. Candidate Source Matrix

| Source Name | URL | Data Owner | Access Method | Restrictions & License | Auth Required | Historical Period | Update Freq | Supported Entities | Identifiers | Format | Completeness | Automated Ingestion? | Classification |
|-------------|-----|------------|---------------|------------------------|---------------|-------------------|-------------|--------------------|-------------|--------|--------------|----------------------|----------------|
| **Nacionalni portal otvorenih podataka — Šifarnici** | `https://data.gov.rs/api/1/datasets/58ac43d3cbe3c810aa69cd4c/` | Kancelarija za javne nabavke (KJN) | uData REST API v1 + CSV download | Serbian Open Data License (`sodl`); attribution required | No | 2015–present (reference codebooks) | Ad-hoc (last mod 2026-10-20) | Reference codebooks (municipalities, procedure types, authority categories, activities) | `IdVrstaPostupka`, `IdKategorija`, etc. | CSV (`utf-8-sig`) | Complete for legacy codebooks | **YES** (`DataGovRsAdapter`) | **`VERIFIED_AUTHORIZED`** |
| **Nacionalni portal otvorenih podataka — Podaci iz oglasa JN** | `https://data.gov.rs/api/1/datasets/58ac73dbcbe3c810aa69cd4d/` | Kancelarija za javne nabavke (KJN) | uData REST API v1 + ZIP/CSV/XLSX | Serbian Open Data License (`sodl`) | No | **2013–2020 only** | Frozen at 2020 (legacy portal) | Notices, contracting authorities, basic award/contract summaries (legacy schema) | Legacy notice ID, PIB (partial) | ZIP/CSV, XLSX | High for 2013–2020; **0% for 2021–2026** | **YES** (historical only) | **`HISTORICAL_ONLY`** |
| **Portal javnih nabavki (`jnportal.ujn.gov.rs`)** | `https://jnportal.ujn.gov.rs/` | Kancelarija za javne nabavke (KJN) | Web portal (`/oglasi-svi`, `/postupci-svi`, `/odluke-o-dodeli-ugovora`, `/contracts`, `/economic-operators-registry`) | `robots.txt`: `Allow: /$` / `Disallow: /`. Automated crawling prohibited. | Public UI (no public API) | 2020–2026 (current) | Real-time | Full lifecycle: notices, procedures, lots, documents, bids, awards, contracts, amendments, operators | Portal ID, Reference No., PIB, MB | Web UI (no documented public API) | Authoritative 100% | **NO** (prohibited by `robots.txt`) | **`RESTRICTED`** / **`AUTHORIZATION_REQUIRED`** |
| **User-Supplied Authorized Exports (`LocalExportAdapter`)** | Local filesystem / authorized KJN export delivery | User / KJN authorized export | Local CSV / XLSX / JSON ingestion | Governed by user's authorized export agreement / `sodl` | Local file access | Any period exported | On-demand / batch | Tenders, notices, lots, documents, bids, awards, contracts, amendments, companies | Portal ID, PIB, MB, CPV | CSV, XLSX, JSON | Depends on export schema | **YES** (`LocalExportAdapter`) | **`VERIFIED_AUTHORIZED`** |
| **TED (Tenders Electronic Daily — EU Search API v3)** | `https://api.ted.europa.eu/v3/notices/search` | Publications Office of the EU | REST Search API v3 (`POST`) | EU Reuse Policy (Commission Decision 2011/833/EU) — **commercial reuse permitted** with attribution | No | Current 2026 (**1,172 SRB notices verified 2026-12-21**) | Daily | EU/IPA-funded & cross-border notices with `place-of-performance=SRB` | TED Notice Number (`ND`), CPV (`PC`) | JSON | Supplemental for RS (EU/IPA projects) | **YES** (`TedEuAdapter`) | **`VERIFIED_AUTHORIZED`** |
| **World Bank Projects & Procurement API** | `https://search.worldbank.org/api/v2/projects` | World Bank Group | Open REST API (`GET`) | **CC-BY 4.0** — **commercial reuse permitted** with attribution | No | Historical–2026 | Regular | World Bank-funded procurement projects & contract awards in Serbia | Project ID, Country `RS` | JSON | Supplemental for WB-financed RS projects | Permitted | **`VERIFIED_AUTHORIZED`** *(supplemental)* |
| **Open Contracting Data Standard (OCDS) for Serbia** | `https://data.open-contracting.org/` | Open Contracting Partnership / civil society | Bulk JSON/CSV | Open license where published | No | Not natively published by KJN for 2021–2026 | N/A | N/A — no official live KJN OCDS feed exists as of 2026-12-21 | N/A | N/A | Unavailable for current RS live data | **NO** | **`UNAVAILABLE`** |
| **KJN Official Publications & Annual Reports** | `https://www.ujn.gov.rs/` | Kancelarija za javne nabavke (KJN) | Static PDF/DOCX reports | Public government publications | No | Annual / semi-annual | Semi-annual | Macro aggregate statistics only (no tender-level records) | None | PDF | Aggregate only | Not suitable for tender-level ingestion | **`HISTORICAL_ONLY`** |

---

## 3. Impact on Master Tasks

| Task ID | Status | Classification | Exact Unmet Criterion |
|---------|--------|----------------|-----------------------|
| `P2-T05` | `BLOCKED` | `BLOCKED_EXTERNAL` | Live automated `jnportal.ujn.gov.rs` notice/procedure extractor disallowed by `robots.txt`. Multi-source `LocalExportAdapter` + `DataGovRsAdapter` are implemented and verified. |
| `P2-T08` | `BLOCKED` | `BLOCKED_EXTERNAL` | Bounded smoke test of **10 active + 10 completed 2026 real tenders** requires authorized KJN API/export feed (2 real `data.gov.rs` CSVs verified). |
| `P4-T03` | `BLOCKED` | `BLOCKED_EXTERNAL` | Live `/odluke-o-dodeli-ugovora` automated extraction disallowed by `robots.txt`; export-compatible award loader & schema verified. |
| `P4-T04` | `BLOCKED` | `BLOCKED_EXTERNAL` | Live `/contracts` automated extraction disallowed by `robots.txt`; export-compatible contract & amendment loader verified. |
| `P4-T05` | `BLOCKED` | `BLOCKED_EXTERNAL` | Live tender-detail bidder/offer automated extraction disallowed by `robots.txt`; `OfferBidder` consortium & bid-visibility logic verified. |

See [data-access-request-ujn.md](./data-access-request-ujn.md) for the formal Serbian and English data-access request drafts prepared for *Kancelarija za javne nabavke*.
