# ADR-0002: Open-Data-First & Compliant Hybrid Extraction Strategy

**Status:** Proposed  
**Date:** 2026-12-20  
**Deciders:** Project Owner / Technical Lead  

## Context

Serbian public procurement data exists on two verified/identified official channels:
1. **National Open Data Portal (`data.gov.rs`)** — uData REST API + official Kancelarija za javne nabavke CSV/ZIP notice datasets (from 2013 onward, with daily current-year/month updates) and official codebooks (*Šifarnici*).
2. **Official Public Procurement Portal (`jnportal.ujn.gov.rs`)** — 7 target web pages covering notices, procedures, tender details, award decisions, contracts, and economic operators registry (exact technical behavior, APIs, ToS, and anti-bot controls are **UNVERIFIED — verify in Phase 2**).

We must ensure reliable lifecycle completeness while strictly respecting authorized data access, Terms of Use, licensing, and rate limits.

## Decision

Adopt an **Open-Data-First, Hybrid Verified Extraction Strategy** behind the `SourceExtractor` seam:
1. **Primary baseline:** Ingest official open data exports and codebooks from `data.gov.rs` first (lowest compliance risk, machine-readable, historical backfill from 2013).
2. **Secondary enrichment:** After Phase 2 verifies Terms of Use, `robots.txt`, and exact technical behavior (`P2-T01`–`P2-T02`), use plain `requests` against verified/permitted public endpoints for lifecycle fields absent from `data.gov.rs`.
3. **Playwright fallback (conditional only):** Introduce `Playwright` **only** if Phase 2 proves required public data is exclusively client-rendered AND permitted under portal access conditions without bypassing any anti-bot/CAPTCHA/auth controls.

## Options Considered

### Option A: Open Data (`data.gov.rs`) Only
| Dimension | Assessment |
|-----------|------------|
| Complexity | Low |
| Cost | Low |
| Completeness | Likely incomplete for full offers, documents, amendments, contracts (verify in P2) |
| Compliance | Highest |

**Pros:** Official open license, stable CSV/API, easy backfill.  
**Cons:** May omit granular lifecycle details visible on `jnportal.ujn.gov.rs`.

### Option B: Direct Browser Scraping (`Playwright`) of `jnportal.ujn.gov.rs` Only
| Dimension | Assessment |
|-----------|------------|
| Complexity | High |
| Cost | High (CPU/RAM, selector brittleness) |
| Completeness | High (if permitted) |
| Compliance | Higher risk (load, ToS, fragile against UI changes) |

**Pros:** Mirrors web UI directly.  
**Cons:** Fragile, slow for 10+ years of history, ignores official open data exports, higher operational risk.

### Option C: Open-Data-First + Verified Compliant Enrichment — *Recommended*
| Dimension | Assessment |
|-----------|------------|
| Complexity | Medium |
| Cost | Low–Medium |
| Completeness | High |
| Compliance | High (gated on `P2-T01` legal check) |

**Pros:** Maximizes legal/operational safety and historical completeness; avoids unnecessary Playwright usage; isolates portal changes behind adapters.  
**Cons:** Requires cross-source natural-key reconciliation (`P4-T06`) and two extractor adapters.

## Trade-off Analysis

Using `data.gov.rs` as the backbone dramatically reduces load on `jnportal.ujn.gov.rs` and eliminates guesswork for historical notices, while targeted verified enrichment closes lifecycle gaps (lots, awards, contracts, documents) cleanly once Phase 2 confirms what is actually published and permitted.

## Consequences

- **Easier:** Fast legal historical backfill; clean `SourceExtractor` seam; minimal Playwright maintenance burden.
- **Harder:** Must reconcile natural IDs across `data.gov.rs` and `jnportal.ujn.gov.rs` (tracked explicitly in `source_system` + `P4-T06`).
- **Revisit When:** Official OCDS API feed becomes publicly available from KJN/UJN (allowing direct migration to a single authoritative adapter).

## Action Items

1. [ ] Execute `P2-T01` (Terms of Use, `robots.txt`, licensing) and `P2-T02` (live technical reconnaissance) before coding any portal extractor.
2. [ ] Decide `requests` vs `Playwright` strictly from `P2-T02` evidence.
