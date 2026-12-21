# Phase 11 — Data Source Coverage Report

**Date:** 2026-12-21  
**Database:** Live PostgreSQL `16.14` (`procurement-intel-postgres`)

---

## 1. Authorized Real Sources Ingested Live (`2026-12-21`)

| Source System | Scope | License | Available Upstream (Serbia) | Live Ingested (Pass 1) | Idempotency Pass 2 | Raw Artifacts Preserved |
|---------------|-------|---------|----------------------------|------------------------|--------------------|-------------------------|
| **`ted_europa_v3`** (TED Europa Search API v3) | `INTERNATIONAL_INVOLVING_SERBIA` | EU Commission Decision 2011/833/EU (commercial reuse permitted) | `1,172` SRB notices verified | **50 fetched → 50 unique → 50 inserted** (`0` failed, `0` retries, `2,889 ms`) | `25 fetched → 0 inserted, 25 unchanged` (`1,425 ms`) | Yes (`data/raw/ted_europa_v3/...` + `meta.raw_artifacts`) |
| **`world_bank_procnotices`** (World Bank API v2) | `INTERNATIONAL_INVOLVING_SERBIA` | **CC-BY 4.0** (commercial reuse permitted) | `2,209` Serbia notices verified (`106` projects; `/v2/contractawards` returns HTTP 404) | **50 fetched → 50 unique → 50 inserted** (`0` failed, `0` retries, `1,711 ms`) | `25 fetched → 0 inserted, 25 unchanged` (`910 ms`) | Yes (`data/raw/world_bank_procnotices/...` + `meta.raw_artifacts`) |

---

## 2. Domestic vs International Scope Separation

- **International Procurement Involving Serbia (`CURRENT_INTERNATIONAL`):** **100 real live procedures** currently populated in PostgreSQL 16.14 (`50` TED Europa SRB + `50` World Bank Serbia), exposed via `/api/v1/tenders`, `/api/v1/analytics/overview`, and `/api/v1/sources/live-metrics`.
- **Serbian Domestic Procurement (`SERBIAN_DOMESTIC`):**
  - `data.gov.rs` KJN datasets (`sodl`): historical **2013–2020 only** (`HISTORICAL_ONLY`).
  - `jnportal.ujn.gov.rs`: **RESTRICTED** (`robots.txt Disallow: /`, re-verified `2026-12-21`). Automated scraping is NOT implemented; `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` remain `BLOCKED_EXTERNAL`.
  - User-supplied domestic exports (`CSV`/`XLSX`/`JSON`/`XML`/`PDF`) are fully supported via `LocalExportAdapter` and `/api/v1/admin/uploads/export`.
