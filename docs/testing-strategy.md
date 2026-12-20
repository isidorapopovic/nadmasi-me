# Testing Strategy

**Skills Applied:** `testing-strategy`, `test-driven-development`, `verification-before-completion`  
**Framework:** `pytest` (+ PostgreSQL 16 integration container/DB, FastAPI `TestClient`/`httpx`, frontend test runner in Phase 7)

---

## 1. Testing Pyramid & Layer Matrix

```text
          /   E2E & Runtime Audits   \     Few — real stack & staging smoke tests
         /   PostgreSQL & API Integr. \    Moderate — real DB migrations, upserts, HTTP contracts
        /     Unit & Parser Tests      \   Many — fast, pure logic, zero network
```

| Layer | What Is Tested | Dependencies Allowed | Target |
|-------|----------------|----------------------|--------|
| **Unit Tests** (`tests/unit/`) | PIB/MB/CPV validators, Serbian Cyrillic↔Latin transliteration, `Decimal` money parsing, date/timezone conversion, SHA-256 canonical hashing, rate-limiter backoff math, path-traversal guards, DQ rules. | Zero DB, zero network. | Fast (`< 5s`), high branch coverage (`>= 90%` on validators/normalizers). |
| **Parser Regression Tests** (`tests/parsers/`) | Parsing real captured payloads (`data.gov.rs` CSV rows, verified `jnportal` payloads, malformed/edge rows, PDF/DOCX/XLSX fixtures). | Local fixtures only. | Every schema change adds a captured regression fixture. |
| **PostgreSQL Integration Tests** (`tests/integration/`) | Alembic `upgrade head → downgrade base → upgrade head` round-trips, FK/CHECK constraints, `INSERT ... ON CONFLICT` idempotency (run twice = identical state), watermark rollback on failure, quarantine isolation, `mart` view SQL correctness, RBAC (`proc_api_ro` cannot `INSERT/UPDATE/DELETE`). | Ephemeral PostgreSQL 16 test DB (Docker Compose / CI service container). **Never** substitute SQLite for PostgreSQL-specific tests (`JSONB`, `ON CONFLICT`, `TIMESTAMPTZ`, `TSVECTOR`, `pg_trgm`, `pgvector`). | Mandatory gate for Phases 1, 3, 4, 5, 6, 9. |
| **API Contract Tests** (`tests/api/`) | FastAPI endpoints, strict Pydantic `response_model` serialization, pagination caps, filter combinations, UTF-8 Serbian search & `Content-Disposition` export headers, error codes (400/404/422/429). | FastAPI `TestClient` + seeded Postgres test DB. | Phase 6 & 8 gate. |
| **Live Source Smoke Tests** (`tests/live/`, opt-in marker `@pytest.mark.live`) | Bounded, polite (`<= 3` requests) read-only verification against real `data.gov.rs` / verified `jnportal.ujn.gov.rs` endpoints. **Never** run automatically on every CI commit; triggered manually or on scheduled canary. | Real network (only after `P2-T01` compliance approval). | Proves real source integration works. |
| **Security Audits** | Static (`python-api-auditor`, `api-recon`) + Dynamic (`runtime-audit` against `local`/`staging` FastAPI ONLY) + Phase 5 malicious file tests (zip bomb, path traversal, HTML-disguised-as-PDF). | Local/staging only. | Mandatory gate for Phases 5, 6, 8. |
| **Frontend Tests** (Phase 7) | Component tests, filter/pagination interaction tests, Playwright E2E against local stack, `srpski-tekst` sweep, WCAG AA & Core Web Vitals (`web-perf`). | Local stack. | Phase 7 & 8 gate. |

---

## 2. Hard Fixture Policy (Synthetic vs Captured)

| Directory | Contents | Labeling Rule | What It Proves | What It NEVER Proves |
|-----------|----------|---------------|----------------|----------------------|
| `tests/fixtures/synthetic/` | Hand-crafted mock JSON/CSV/PDF fixtures for isolated logic & edge cases. | Filename MUST start with `synthetic_` and include `"_fixture_type": "SYNTHETIC"` (or comment header). | Internal pipeline logic, idempotency, quarantine handling, error paths, edge cases. | **NEVER** accepted as proof that real `data.gov.rs` or `jnportal.ujn.gov.rs` integration works. |
| `tests/fixtures/captured/` | Real, small, sanitized snapshots captured during Phase 2 verified reconnaissance (committed only if public license permits & PII minimized). | Metadata sidecar (`*.meta.json`) recording `source_url`, `captured_at_utc`, `sha256`, `license`. | Real-world field parsing and regression protection against schema drift. | Ongoing live availability (verified separately via `@pytest.mark.live`). |

---

## 3. Mandatory Cross-Phase Verification Tests

1. **Double-Run Idempotency Test:** Run `stg → core` twice on identical fixture batch → assert row counts identical across all tables and zero extra `procurement_status_history` rows created.
2. **Rollback & Watermark Safety Test:** Inject a failure mid-batch (above circuit breaker threshold) → assert `core` unchanged, `meta.watermarks` unchanged, `meta.ingestion_runs.status == 'FAILED_DQ'`, and raw artifacts intact.
3. **Replayability Test:** Drop and recreate `core` tables (via Alembic), re-run transform strictly from `data/raw/` → assert exact row-level match.
4. **Serbian Dual-Script Search Test:** Verify searches for Latin without diacritics (`"beogradski vodovod"`, `"izgradnja puteva"`), Latin with diacritics (`"čišćenje"`), and Cyrillic (`"Београдски водовод"`, `"чишћење"`) resolve identically through normalized search columns without corrupting raw legal names.
5. **Currency Safety Test:** Assert analytical endpoints refuse or clearly segregate `RSD` vs `EUR` totals rather than summing mixed currencies.

---

## 4. Verification Gate Before Claiming Completion

Per `verification-before-completion`, every task marked `DONE` requires fresh output in the session showing:
- Exact command executed (e.g., `uv run pytest`, `uv run alembic upgrade head && uv run alembic downgrade base && uv run alembic upgrade head`, `uv run ruff check .`, `uv run mypy src`).
- Exit code `0` and failure count `0` (plus any skipped tests explicitly explained, e.g., `@pytest.mark.live`).
