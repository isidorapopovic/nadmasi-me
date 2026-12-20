# Tasks: Phase 2 — Official Source Investigation & Reliable Data Extraction

**Phase:** Phase 2  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Research Template:** [research.md](./research.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P2-T01` — Compliance, Terms of Use, `robots.txt` & Licensing Verification

- **Unique Identifier:** `P2-T01`
- **Description:** Inspect and archive `robots.txt`, Terms of Use, and Open Data license terms for `data.gov.rs` and `jnportal.ujn.gov.rs`. Document allowed endpoints, attribution requirements, rate/load constraints, and any prohibited access patterns in `research.md`.
- **Dependencies:** `P1-T08`
- **Expected Deliverables:** Completed Section 1 of `specs/002-source-investigation-extraction/research.md` and archived legal/license notes.
- **Acceptance Criteria:** Explicit go/no-go decision recorded per host before any automated HTTP client runs; zero circumvention permitted.
- **Testing Requirements:** Manual primary-source review citing exact URLs and UTC check timestamp.
- **Completion Status:** `DONE`

### `P2-T02` — Live Read-Only Reconnaissance of `data.gov.rs` & All 7 `jnportal.ujn.gov.rs` URLs

- **Unique Identifier:** `P2-T02`
- **Description:** Using the native `browser` subagent and polite single HTTP probes, inspect `data.gov.rs` KJN datasets/codebooks and all 7 target `jnportal.ujn.gov.rs` URLs. Record exact schemas, encoding, rendering mode, pagination, official exports, and public visibility of lots/offers/awards/contracts/documents. Save small sanitized snapshots to `tests/fixtures/captured/` with `*.meta.json` sidecars. Update `docs/data-model.md` to confirm/adjust all `PROVISIONAL` tags and decide `requests` vs `Playwright`.
- **Dependencies:** `P2-T01`
- **Expected Deliverables:** Completed `research.md` (Sections 2–4), updated `docs/data-model.md`, sanitized fixtures in `tests/fixtures/captured/`.
- **Acceptance Criteria:** Every one of the 7 URLs has documented verified behavior and an explicit extractor decision; real payload schema frozen before `P2-T04`+.
- **Testing Requirements:** Validate captured fixtures parse as valid UTF-8/JSON/CSV and carry provenance sidecar metadata.
- **Completion Status:** `DONE`

### `P2-T03` — Polite HTTP Client, Rate-Limiter, Domain Allowlist & Retry Wrapper

- **Unique Identifier:** `P2-T03`
- **Description:** Build `PoliteHttpClient` around `requests.Session` with strict HTTPS domain allowlist, private-IP/SSRF blocking, disabled blind cross-origin redirects, identifiable `User-Agent`, token-bucket rate limiter (`<= 1 req/sec` default), `Retry-After` handling, exponential backoff with jitter on `TransientSourceError`, and typed exception mapping.
- **Dependencies:** `P2-T01`, `P1-T02`
- **Expected Deliverables:** `src/procurement_intel/sources/http_client.py`, `src/procurement_intel/sources/protocol.py`.
- **Acceptance Criteria:** Non-allowlisted URLs, `http://`, `file://`, and `169.254.169.254` / `127.0.0.1` blocked before network call; HTTP 429/503 trigger backoff respecting `Retry-After`.
- **Testing Requirements:** Unit tests in `tests/unit/test_http_client.py` with mocked HTTP responses (zero live calls).
- **Completion Status:** `DONE`

### `P2-T04` — Official Open Data (`data.gov.rs`) Catalog, Codebooks & Notice Extractor

- **Unique Identifier:** `P2-T04`
- **Description:** Implement `DataGovRsExtractor` calling the verified `data.gov.rs` uData API to discover KJN resources, fetch official codebooks (*Šifarnici*), and stream/archive CSV/ZIP notice files via `RawArtifactStore` with explicit encoding detection (`UTF-8` vs `Windows-1250`).
- **Dependencies:** `P2-T02`, `P2-T03`, `P1-T06`
- **Expected Deliverables:** `src/procurement_intel/sources/data_gov_rs.py`.
- **Acceptance Criteria:** Discovers real dataset URLs dynamically, archives raw bytes immutably, handles ZIP extraction safely (zip-bomb caps), and loads codebooks into `stg.stg_codebooks`.
- **Testing Requirements:** Unit & parser regression tests against captured `data.gov.rs` fixtures.
- **Completion Status:** `DONE`

### `P2-T05` — Verified `jnportal.ujn.gov.rs` Notice & Procedure Extractor Adapter

- **Unique Identifier:** `P2-T05`
- **Description:** Implement `JnPortalExtractor` strictly following the `P2-T02` verified decision (`requests` preferred; `Playwright` added **only** if `P2-T02` proved JS-only rendering AND permitted access). Extract notices, procedures, and tender detail metadata missing from `data.gov.rs`, archiving every raw response via `RawArtifactStore`. Halt cleanly if CAPTCHA/anti-bot/schema-drift is detected.
- **Dependencies:** `P2-T02`, `P2-T03`, `P1-T06`
- **Expected Deliverables:** `src/procurement_intel/sources/jnportal.py` (and optional ADR note if Playwright is added).
- **Acceptance Criteria:** Zero hardcoded unverified selectors/endpoints; every extracted field traces to `research.md`; respects rate limits and archives raw payloads.
- **Testing Requirements:** Parser regression tests on captured `jnportal` fixtures + schema-drift detection test.
- **Completion Status:** `BLOCKED`

### `P2-T06` — Pydantic v2 Staging Schemas, Parser Layer & Quarantine Routing

- **Unique Identifier:** `P2-T06`
- **Description:** Implement Pydantic v2 staging schemas matching the verified `P2-T02` payloads, canonical JSON SHA-256 hashing, `Decimal` monetary parsing, `Europe/Belgrade`→UTC date conversion, and `StagingLoader` inserting valid rows into `stg.*` while routing malformed records to `meta.quarantine_records`.
- **Dependencies:** `P2-T02`, `P1-T05`
- **Expected Deliverables:** `src/procurement_intel/transform/schemas.py`, `src/procurement_intel/ingestion/staging_loader.py`.
- **Acceptance Criteria:** Malformed rows never abort valid rows in the same batch; invalid numeric strings never silently become `0.00`; exact `raw_artifact_id` preserved.
- **Testing Requirements:** Unit + PostgreSQL integration tests covering valid, null-heavy, malformed, and schema-drift payloads.
- **Completion Status:** `DONE`

### `P2-T07` — Staging-to-Core Transformer & Serbian Dual-Script Normalizer

- **Unique Identifier:** `P2-T07`
- **Description:** Implement Serbian-aware transliteration/normalization utility (`transform/serbian_text.py`, handling `lj`/`nj`/`dž` and detecting mixed-script words per `srpski-tekst`) and `stg → core` transformer populating `core.cpv_codes`, `core.lookup_codes`, `core.contracting_authorities`, `core.procurements`, `core.notices`, and `core.procurement_lots`.
- **Dependencies:** `P2-T04`, `P2-T06`
- **Expected Deliverables:** `src/procurement_intel/transform/serbian_text.py`, `src/procurement_intel/transform/core_loader.py`.
- **Acceptance Criteria:** Original `*_raw` strings remain untouched; `*_latn_norm` supports Cyrillic/Latin/ASCII search; zero float conversions; all FK/lineage columns populated.
- **Testing Requirements:** TDD unit tests for Serbian transliteration/digraphs/mixed-script traps + Postgres integration tests verifying `stg → core` loads.
- **Completion Status:** `DONE`

### `P2-T08` — Bounded Live-Source Smoke Test & Captured Regression Suite

- **Unique Identifier:** `P2-T08`
- **Description:** Add opt-in `@pytest.mark.live` smoke tests executing `<= 3` polite read-only requests against verified `data.gov.rs` / `jnportal.ujn.gov.rs` targets, run the real end-to-end sample into local PostgreSQL, and verify all captured regression tests pass.
- **Dependencies:** `P2-T04`, `P2-T05`, `P2-T07`
- **Expected Deliverables:** `tests/live/test_live_smoke.py`, `tests/parsers/test_captured_fixtures.py`.
- **Acceptance Criteria:** Live smoke test passes against real official sources (NOT synthetic fixtures) with verified DB rows + raw artifacts registered; evidence saved in test output.
- **Testing Requirements:** Run `uv run pytest -m "not live"` and `uv run pytest -m live` (bounded `<= 3` reqs).
- **Completion Status:** `BLOCKED`
