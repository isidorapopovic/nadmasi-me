# Phase 2 Research & Source Investigation Report

**Date:** 2026-12-20 (UTC)  
**Status:** `VERIFIED FINDINGS + COMPLIANCE BLOCKER RECORDED`  
**Zero-Fabrication Rule:** Every claim below comes directly from live HTTP responses on `2026-12-20`. No unverified endpoints or HTML selectors have been invented.

---

## 1. Compliance & Access Investigation (`P2-T01`)

| Host | `robots.txt` Status & Content | License / Terms | Automated Collection Decision |
|------|-------------------------------|-----------------|-------------------------------|
| **`https://jnportal.ujn.gov.rs/`** | **HTTP 200 (`text/plain`, 37 bytes):**<br>`user-agent: *`<br>`Allow: /$`<br>`Disallow: /` | Portal requires legal/technical Terms of Use compliance. Automated crawling of non-root paths is **disallowed** by `robots.txt`. | **BLOCKED for automated scraping.** Only homepage `/$` is allowed by `robots.txt`. Per Constitution §11 and user directive, **no scraping/crawling** of `/oglasi-svi`, `/postupci-svi`, or `/tender-eo/*` is implemented. Use supported official exports instead. |
| **`https://data.gov.rs/`** | **HTTP 404** (no `robots.txt` restricting API access) | Official Serbian Open Data License (**`sodl`**) declared on both KJN datasets. | **PERMITTED.** Official uData REST API (`https://data.gov.rs/api/1/...`) is publicly documented and returns `HTTP 200 JSON`. |

### Additional Reconnaissance Note (Browser Subagent)
- Interactive Chrome DevTools inspection via the `browser` subagent could not connect because Chrome remote debugging (`chrome://inspect/#remote-debugging`, `DevToolsActivePort`) was not enabled on this host.
- Initial polite HTTP GET checks confirmed `HTTP 200 text/html; charset=utf-8` on:
  - `/oglasi-svi` (`83,242` bytes, `<title>Огласи о јавној набавци</title>`)
  - `/postupci-svi` (`85,381` bytes, `<title>Поступци јавних набавки</title>`)
  - `/tender-eo/411933` (`285,342` bytes, `<title>Portal javnih nabavki</title>`)
- **No further requests or DOM/XHR scraping** were performed against `jnportal.ujn.gov.rs` once `robots.txt Disallow: /` was observed.

---

## 2. Official Authorized Structured Interface: `data.gov.rs` (`P2-T02`)

Verified live endpoint:
- `GET https://data.gov.rs/api/1/organizations/uprava-za-javne-nabavke/` → **`HTTP 200`**
  - Organization name: **Канцеларија за јавне набавке**
  - Datasets count: **2**

### Dataset 1: `shifarnitsi` (*Шифарници*)
- **ID:** `58ac43d3cbe3c810aa69cd4c` | **License:** `sodl` | **Last Modified:** `2026-10-20T11:42:49+00:00`
- **Format:** 8 official CSV files (`utf-8-sig`, comma-delimited, CRLF):
  1. `opstina-ujn-2015.csv` (Општине, 4,587 B)
  2. `obliksvojine-ujn-2015.csv` (Облик својине, 235 B)
  3. `mesto-ujn-2015.csv` (Место, 152,857 B)
  4. `vrstapostupka-ujn-2015.csv` (Врсте поступака, 558 B) — **captured & verified** (`IdVrstaPostupka,Naziv`)
  5. `vrstapostupka-ujn-2015-1-.csv` (Врсте поступака duplicate, 558 B)
  6. `organizovanje-ujn-2015.csv` (Облик организовања наручиоца, 1,607 B)
  7. `kategorija-ujn-2015.csv` (Категорија наручилаца, 335 B) — **captured & verified** (`IdKategorija,Naziv`)
  8. `delatnost-ujn-2015.csv` (Делатност наручиоца, 52,405 B)

### Dataset 2: `podatsi-iz-oglasa-javnikh-nabavki-sa-portala-javnikh-nabavki`
- **ID:** `58ac73dbcbe3c810aa69cd4d` | **License:** `sodl` | **Last Modified:** `2026-10-22T08:40:45+00:00`
- **Format:** ZIP/CSV (2013–2017), CSV (2018: 38.2 MB), XLSX (2019: 13.4 MB, 2020: 10.5 MB), plus current-month link pointing to legacy `https://portal.ujn.gov.rs/OpenD/OpenData_2020.xlsx`.
- **Critical Data Coverage Gap:** Published open data on `data.gov.rs` stops at **2020** (legacy portal). Files for **2021–2026** are **not** currently published under `uprava-za-javne-nabavke` on `data.gov.rs`.

---

## 3. Portal Matrix (`jnportal.ujn.gov.rs`)

| Target URL | HTTP Status | `robots.txt` Permitted? | Technical Details | Adapter Decision |
|------------|-------------|-------------------------|-------------------|------------------|
| `https://jnportal.ujn.gov.rs/` | 200 | Yes (`Allow: /$`) | Portal homepage | Compliance reference only |
| `https://jnportal.ujn.gov.rs/oglasi-svi` | 200 | **NO (`Disallow: /`)** | 83 KB HTML shell; JS/XHR/export details **unverified** due to `robots.txt` stop | **Export-based adapter** (`LocalExportAdapter`) + `data.gov.rs` |
| `https://jnportal.ujn.gov.rs/postupci-svi` | 200 | **NO (`Disallow: /`)** | 85 KB HTML shell; JS/XHR/export details **unverified** due to `robots.txt` stop | **Export-based adapter** (`LocalExportAdapter`) |
| `https://jnportal.ujn.gov.rs/tender-eo/411933` | 200 | **NO (`Disallow: /`)** | 285 KB HTML shell; exact tabs/fields **unverified** due to `robots.txt` stop | **Export-based adapter** (`LocalExportAdapter`) |

### Filter Expression Note
The user provided example filter `["PublishDate", ">=", "2026-12-20"]` (DevExtreme-style filter array syntax). Because `robots.txt` prohibits automated querying of `jnportal.ujn.gov.rs`, we **did not probe or guess** any XHR endpoint accepting this parameter. Instead, `extraction/listing.py` models this filter structure safely and validates/serializes it for use if official API authorization is later granted or when filtering locally imported exports.

---

## 4. Captured Official Fixtures (`tests/fixtures/captured/`)

| File | Source | License | Bytes | Encoding | Verified Headers |
|------|--------|---------|-------|----------|------------------|
| `kategorija-ujn-2015.csv` (+ `.meta.json`) | `data.gov.rs` (`shifarnitsi`) | `sodl` | 335 | `utf-8-sig` | `IdKategorija,Naziv` |
| `vrstapostupka-ujn-2015.csv` (+ `.meta.json`) | `data.gov.rs` (`shifarnitsi`) | `sodl` | 558 | `utf-8-sig` | `IdVrstaPostupka,Naziv` |

---

## 5. Honest Blocker & Path Forward for 10 Active + 10 Completed Live Tenders

Because:
1. `jnportal.ujn.gov.rs/robots.txt` explicitly declares `Disallow: /`,
2. Chrome remote debugging was unavailable to visually verify interactive manual export buttons, and
3. `data.gov.rs` currently stops at 2020 legacy archives,

**Automated live collection of 10 active + 10 completed 2026 tenders directly from `jnportal.ujn.gov.rs` was NOT executed.**  
Instead, we deliver:
1. A **verified `data.gov.rs` Open Data adapter** (authorized `sodl` API + CSV/XLSX reader).
2. A **supported export-based ingestion adapter (`LocalExportAdapter`)** accepting user-exported CSV/XLSX/JSON files with configurable column mapping (zero changes needed to DB or business logic).
3. Full **separated extraction modules** (`listing`, `tender_detail`, `notices`, `lots`, `documents`) integrated with the Phase 1 database, distinguishing `None` (unavailable) from `[]` (confirmed empty).
4. **Actionable unblock option for the user:** Request official API/data-feed authorization from Kancelarija za javne nabavke (or provide a manually exported CSV/XLSX/JSON sample of 10 active + 10 completed tenders into `LocalExportAdapter`), and/or enable Chrome remote debugging (`chrome://inspect/#remote-debugging`) if interactive manual visual inspection is desired.
