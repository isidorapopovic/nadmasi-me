# Implementation Plan: Phase 2 — Official Source Investigation & Reliable Data Extraction

**Plan ID:** `002-source-investigation-extraction`  
**Spec:** [spec.md](./spec.md)  
**Research Template:** [research.md](./research.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Replace all `UNVERIFIED` source assumptions with verified official evidence from `data.gov.rs` and `jnportal.ujn.gov.rs`, and deliver polite, lineage-backed extractors plus staging→core transformers for authorities, procurements, notices, and lots.

## 2. Architecture & Seams

| Module / Seam | Role | Interface Summary |
|---------------|------|-------------------|
| `sources.http_client` | Polite allowlisted HTTP layer | `PoliteHttpClient.get(url, params=None) -> HttpResponse` (allowlist, rate-limit, retry, SSRF guard) |
| `sources.protocol.SourceExtractor` | Source adapter seam | `fetch_batch(window, cursor) -> Iterator[RawRecord]` |
| `sources.data_gov_rs` | Official Open Data CSV/ZIP/API adapter | Reads uData catalog API, downloads codebooks & notice files |
| `sources.jnportal` | Verified portal adapter | `requests` (preferred) or `Playwright` (only if `P2-T02` proves required & permitted) |
| `transform.serbian_text` | Dual-script text normalizer | `normalize_sr_latin(text) -> str`, `detect_mixed_script(text) -> list[str]` |
| `transform.parsers` | Pydantic v2 staging validation | `parse_record(raw: RawRecord) -> ValidatedRecord \| QuarantineEntry` |
| `transform.core_loader` | `stg → core` Phase 2 loader | Maps staging rows into `core.{contracting_authorities,procurements,notices,procurement_lots}` |

## 3. Tech Stack & Skills Applied

- **Stack:** `requests`, Pydantic v2, Pandas (for large CSV/ZIP chunked reading), optional `Playwright` (gated on `P2-T02`), PostgreSQL 16.
- **Skills:** `research`, `codebase-design`, `domain-modeling`, `srpski-tekst`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, native `browser` subagent (read-only recon in `P2-T02`), `context7-mcp`.

## 4. Constitution Check Gate

| Pillar | Status | Compliance |
|--------|--------|------------|
| 1. MVP Simplicity | PASS | `requests` + Pandas; Playwright added ONLY if proven necessary. |
| 2. Data Integrity | PASS | Encoding detection (`UTF-8` vs `Windows-1250`), `Decimal` money, raw text preserved. |
| 3. Idempotency | PASS | `stg` unique natural-key + SHA-256 hash; raw files immutable. |
| 4. Modularity & Seams | PASS | Portal specifics isolated behind `SourceExtractor`. |
| 5. Error Handling | PASS | Typed `TransientSourceError`, `RateLimitError`, `SchemaDriftError`, `PermanentParseError`. |
| 6. Testing Standards | PASS | Captured fixtures in `tests/fixtures/captured/`; live test gated with `@pytest.mark.live`. |
| 7. Data Lineage | PASS | Every payload archived before parsing with `source_url` & `fetched_at_utc`. |
| 8. Security | PASS | Strict HTTPS domain allowlist, no redirect following across hosts, private IP blocking. |
| 9. Documentation | PASS | `research.md` + `docs/data-model.md` updated from live evidence. |
| 10. Incremental Dev | PASS | Gated on `P2-T01`/`P2-T02` checkpoint before coding `P2-T04`–`P2-T07`. |
| 11. Authorized Access | PASS | ToS/`robots.txt` checked first; Open-Data-first; zero CAPTCHA/auth bypass. |

## 5. Review Focus (Top 5 Edge Cases / Failure Modes)

1. **Legacy `Windows-1250` / BOM CSV files on `data.gov.rs`:** Parser detects encoding explicitly and fails loudly on `U+FFFD` replacement characters rather than corrupting Serbian `čćđšž`.
2. **Historical CSV column drift across 2013–2026 archives:** Extractor stores raw CSV headers in `meta.raw_artifacts` and maps versioned schemas explicitly via `SchemaDriftError`.
3. **Portal returns HTTP 200 HTML maintenance/CAPTCHA page instead of data:** Content-type & structure check detects non-expected payload and halts without poisoning `stg`.
4. **Cross-origin redirect / SSRF vector inside portal pagination links:** HTTP client disables blind redirects and validates every next URL against allowlist.
5. **Serbian transliteration digraph traps (`konjunkcija`, `CILjEVI`, mixed-script words):** Dedicated TDD test suite covering `srpski-tekst` failure classes before promoting `*_latn_norm`.

## 6. Verification Strategy

- `uv run pytest -m "not live"` (unit + parser regression on captured fixtures + Postgres transform tests) → 0 failures.
- `uv run pytest -m live` (bounded `<= 3` requests, manual trigger after `P2-T01` sign-off) → passes with real response metadata logged.
