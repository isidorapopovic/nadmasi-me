# Phase 13 — Source Coverage Report (`P13-T02`, `P13-T03`)

**Date:** 2026-12-21

| Source | Scope | License | Live Ingested Records | Notices | Companies | Awards | Stored Docs | Search Chunks |
|--------|-------|---------|-----------------------|---------|-----------|--------|-------------|---------------|
| **TED Europa Search API v3 (`ted_europa_v3`)** | International (Serbia `SRB`, 2017–2020 + **2024 recent-first**) | EU Commission Decision 2011/833/EU (commercial reuse permitted) | `125` procedures (`75` from `PD>=20240101` + `50` historical) | `75` | `196` links (deduped into registry) | `1` | `35` XML/HTML (`0` failed downloads) | `344` |
| **World Bank Procurement Notices (`world_bank_procnotices`)** | International (Serbia `RS`, **2026**, including `Contract Award`) | **CC-BY 4.0** (commercial reuse permitted) | `106` procedures (`100` Contract Awards enriched) | `100` | `170` links (deduped into registry) | `100` | `100` CC-BY 4.0 HTML docs | `232` |
| **Serbian Domestic (`jnportal.ujn.gov.rs`)** | Domestic RS | `robots.txt Disallow: /` | `0` | `0` | `0` | `0` | `0` | `0` |

### Documented Source Limitations
- World Bank `/v2/contractawards` returns `HTTP 404`; Contract Awards are officially published inside `/v2/procnotices?notice_type=Contract Award` (`1,777` Serbia awards available upstream, `100` ingested in this backfill).
- Neither TED Search API v3 nor World Bank `procnotices` publishes Serbian domestic PIB/MB tax IDs; company records are stored with deterministic source IDs and normalized names without fabricating PIBs.
