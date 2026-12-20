# ADR-0004: Serbian Entity Identity Resolution & Dual-Script Handling

**Status:** Proposed  
**Date:** 2026-12-20  
**Deciders:** Project Owner / Technical Lead  

## Context

Serbian public procurement records use both **Cyrillic** and **Latin** scripts (often inconsistently across authorities, years, and documents), include Serbian diacritics (`č`, `ć`, `đ`, `š`, `ž`) and digraphs (`lj`, `nj`, `dž`), report values in multiple currencies (`RSD`, `EUR`, etc.) with varying VAT inclusion rules, and operate in `Europe/Belgrade` local business time. Naive text casing, ASCII folding, float currency storage, or name-based entity merging causes silent duplicates and broken search.

## Decision

1. **Dual-column text preservation:** Store verbatim official text (`*_raw`) untouched alongside deterministic normalized Latin/lowercase search text (`*_latn_norm`) generated via Serbian-aware transliteration (handling digraphs `lj`/`nj`/`dž` correctly; flagging mixed Cyrillic+Latin glyphs inside single words per `srpski-tekst`).
2. **Primary entity resolution keys:** Match domestic (`RS`) Contracting Authorities and Economic Operators primarily on **validated 9-digit PIB** (ISO 7064 Mod 11,10 check digit) and secondarily on **8-digit MB**. Never auto-merge entities on fuzzy name alone or on invalid PIBs.
3. **Financial precision & currency safety:** Store all amounts as `NUMERIC(18,2)` with explicit ISO 4217 `currency` and `vat_basis` (`VAT_EXCLUDED | VAT_INCLUDED | UNKNOWN`). Never sum mixed currencies in `mart` or API responses.
4. **Temporal convention:** Store audit/event timestamps as UTC `TIMESTAMPTZ` and preserve official local dates as `DATE` (`Europe/Belgrade` semantics).

## Options Considered

### Option A: Single Normalized Text Column + Fuzzy Name Deduplication
- **Pros:** Fewer columns.
- **Cons:** Destroys legal entity names; creates false merges (e.g., municipal enterprises with similar names); breaks audit fidelity.

### Option B: Dual-Script Columns + Validated PIB/MB Keys + Explicit Currency/VAT — *Recommended*
- **Pros:** Preserves legal accuracy; makes search work seamlessly across Cyrillic, Latin, and ASCII queries; eliminates rounding and currency-mixing bugs.
- **Cons:** Slightly wider tables and a dedicated Serbian normalization utility module with thorough unit tests.

## Trade-off Analysis

In procurement intelligence, falsely merging two companies or silently mixing RSD/EUR invalidates analytical trust. Option B eliminates both failure modes cheaply at schema design time.

## Consequences

- **Easier:** Reliable cross-year spend analysis, accurate supplier profiles, deterministic Cyrillic/Latin search.
- **Harder:** Foreign economic operators lacking Serbian PIB/MB require separate fallback keying (`country_code + source_natural_id`) reviewed during `P4-T06`.
- **Revisit When:** Integrating external APR corporate ownership or cross-border EU registries requiring LEI/VAT-EU identifiers.

## Action Items

1. [ ] Build Serbian transliteration, mixed-script detector, and PIB/MB check-digit utilities with TDD in Phases 2 & 4.
2. [ ] Validate historical `data.gov.rs` encoding (`UTF-8` vs `Windows-1250`) in `P2-T02`.
