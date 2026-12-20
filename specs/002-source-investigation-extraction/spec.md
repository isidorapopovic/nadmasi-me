# Feature Specification: Phase 2 — Official Source Investigation & Reliable Data Extraction

**Spec ID:** `002-source-investigation-extraction`  
**Phase:** Phase 2  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Spec Kit Stage:** `Specify → Clarify → Plan → Tasks`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Verify legal/compliance conditions and exact technical behavior of Serbia's National Open Data Portal (`data.gov.rs`) and all 7 target `jnportal.ujn.gov.rs` URLs — **before** writing any portal-specific extractor code — then build reliable, polite, lineage-preserving extractors (`SourceExtractor`), Pydantic v2 staging parsers, and `stg → core` transformers for contracting authorities, procurements, notices, and lots.

## 2. Scope

### In Scope
- Legal/compliance audit: `robots.txt`, Terms of Use, Open Data licenses, attribution requirements (`P2-T01`).
- Read-only technical reconnaissance of `data.gov.rs` KJN datasets/codebooks and all 7 `jnportal.ujn.gov.rs` URLs (`P2-T02`), updating `specs/002-source-investigation-extraction/research.md` and confirming/amending `docs/data-model.md`.
- Polite HTTP client with domain allowlist (SSRF protection), identifiable `User-Agent`, token-bucket rate limiter (`<= 1 req/sec` default), and exponential backoff (`P2-T03`).
- `DataGovRsExtractor` for official codebooks (*Šifarnici*) and notice CSV/ZIP archives (`P2-T04`).
- Verified `JnPortalExtractor` (`requests` first; `Playwright` **only** if `P2-T02` proves JS-only rendering AND permitted access) (`P2-T05`).
- Pydantic v2 staging parsers, Serbian dual-script normalizer, quarantine routing, and `stg → core` transformer for authorities, procurements, notices, and lots (`P2-T06`, `P2-T07`).
- Bounded live smoke test (`<= 3` requests) and captured-payload parser regression tests (`P2-T08`).

### Out of Scope (Non-Goals)
- Incremental daily scheduling, watermarks, retries/resume, and cron jobs (Phase 3).
- Full offers, bidders, award decisions, contracts, and economic operators registry ingestion (Phase 4).
- Binary PDF/DOCX/XLSX downloads and parsing (Phase 5).
- Inventing API endpoints, JSON keys, or HTML selectors prior to `P2-T02`.
- Bypassing CAPTCHAs, anti-bot walls, or authenticated endpoints.

## 3. Hard Constraint: Investigation Before Implementation

Tasks `P2-T04`, `P2-T05`, `P2-T06`, and `P2-T07` **MUST NOT** start until `P2-T01` and `P2-T02` record concrete evidence in [research.md](./research.md) and freeze verified payload schemas.

## 4. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | Record `robots.txt`, Terms of Use, license text, and rate/access notes for `data.gov.rs` and `jnportal.ujn.gov.rs`. | Must | Signed `research.md` checklist |
| FR-002 | Document rendering mode, pagination, official export formats, encoding (`UTF-8` vs `Windows-1250`), and exact real field names for all 7 portal URLs + `data.gov.rs` datasets. | Must | Evidence archived in `research.md` + `tests/fixtures/captured/` |
| FR-003 | Outbound HTTP client rejects non-allowlisted domains, non-HTTPS URLs, cross-host redirects, and private IPs; respects `Retry-After` and `<= 1 req/sec`. | Must | Unit tests with mocked transports |
| FR-004 | Raw payloads saved immutably via `RawArtifactStore` prior to parsing. | Must | Integration test |
| FR-005 | Invalid rows route cleanly to `meta.quarantine_records` without aborting valid rows (unless DQ circuit breaker trips). | Must | Parser + DB test |
| FR-006 | Serbian Cyrillic/Latin normalizer preserves `*_raw` verbatim and writes accurate `*_latn_norm` search text (handling `lj`, `nj`, `dž` properly). | Must | Unit tests (`srpski-tekst` rules) |

## 5. Non-Functional Requirements

- **Politeness:** Default `<= 1 req/sec`, max 3 requests in automated `@pytest.mark.live` smoke test.
- **Honesty:** Synthetic fixtures **never** satisfy `P2-T08`. Only real captured payloads and bounded live smoke output prove real integration works.

## 6. Acceptance Criteria

- [ ] `research.md` completed with real verified findings for `data.gov.rs` and all 7 `jnportal.ujn.gov.rs` URLs (zero `UNVERIFIED` tags remaining for MVP fields).
- [ ] `docs/data-model.md` updated to replace `PROVISIONAL` tags with confirmed mappings (and an Alembic follow-up migration if needed).
- [ ] Bounded `@pytest.mark.live` smoke test succeeds and captured regression tests pass.
