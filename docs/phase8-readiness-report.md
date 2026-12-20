# Phase 8 Production Readiness, Security Review & Release Report

**Date:** 2026-12-21  
**Release Recommendation:** **`CONDITIONAL GO — Staging Ready / NOT Yet General Production`**

---

## 1. Security Review Findings

| Area | Status | Evidence / Notes |
|------|--------|------------------|
| **Credentials & Secrets** | **PASS** | Zero hardcoded credentials in source. `.env` and `*.pem`/`*.key` gitignored. JSON log formatter redacts DSN passwords & key/value secrets (`redact_secrets`). |
| **Database Permissions** | **CONFIGURED (PG live check pending)** | `docker/postgres/init-roles.sh` creates `proc_migrator` (DDL), `proc_ingestor` (RW), and `proc_api_ro` (SELECT-only on `core`/`mart`, zero access to `meta`/`stg`). Backend prod Compose connects strictly with `proc_api_ro`. |
| **API Authorization** | **PASS** | Admin endpoints (`/api/v1/admin/ingestion-status`, `/data-freshness`) enforce constant-time Bearer token check (`hmac.compare_digest`), fail-closed `HTTP 503` if `ADMIN_API_TOKEN` is unset, `401` missing, `403` wrong, `Cache-Control: no-store`. |
| **SQL Injection** | **PASS** | 100% parameterized SQLAlchemy 2.0 queries, explicit `_TENDER_SORT_COLUMNS` allowlist, tested with `' OR 1=1 --`. |
| **Security Headers & CORS** | **PASS** | `nosniff`, `DENY`, `no-referrer` on both FastAPI and Nginx. Explicit CORS origin allowlist (wildcards stripped). `/docs` disabled in `docker-compose.prod.yml`. |
| **Untrusted Documents** | **PASS** | Magic-byte sniffing (rejects HTML-as-PDF), macro extension & `vbaProject.bin` rejection, 50 MB cap, zip-bomb ratio check, `defusedxml` DOCX parsing, SHA-256 traversal-proof paths. |
| **Source Access & Data Reuse** | **PASS (Compliant)** | Strictly honors `jnportal.ujn.gov.rs/robots.txt` (`Disallow: /`) — zero automated portal scraping implemented. Uses authorized `data.gov.rs` `sodl` API & `LocalExportAdapter`. |
| **Container Hardening** | **PASS (Build test pending Docker)** | Multi-stage builds, non-root `appuser` (backend) and `nginx-unprivileged` (frontend), internal Docker network, DB port not exposed publicly in prod Compose. |
| **Dependency Vulnerability Scans** | **PENDING CI RUN** | `pip-audit` and `npm audit --audit-level=high` configured in `.github/workflows/ci.yml`; could not execute offline in this sandbox. |

---

## 2. Known Limitations (Honest Disclosure)

1. **Docker Desktop daemon not running locally:** Docker Compose builds, live PostgreSQL 16 migrations (`0001 → 0002 → 0003`), `proc_api_ro` RBAC test (`test_postgres_roles.py`), and live `pg_dump` / `restore-verify.sh` drill have **not** yet been executed against a running Postgres 16 container.
2. **Frontend `npm install` / `vite build` canceled offline:** Dependencies could not be installed in this sandbox environment; CI workflow runs `npm run typecheck && npm run build`.
3. **Live 2026 `jnportal.ujn.gov.rs` data:** Automated scraping is disallowed by `robots.txt`; real 2026 procurement data requires authorized export/API access from *Kancelarija za javne nabavke* (`LocalExportAdapter` is ready).
4. **Optional binaries absent locally:** Tesseract OCR (`srp+srp_latn`) and LibreOffice (`soffice`) are absent (both degrade gracefully without crashing ingestion).

---

## 3. Prioritized Remaining Tasks Before General Production Go-Live

1. **P0 — Start Docker Desktop & verify PostgreSQL 16 end-to-end:** Run `docker compose -f docker-compose.prod.yml up -d postgres`, run `alembic upgrade head → downgrade base → upgrade head`, run `TEST_DATABASE_URL` + `TEST_POSTGRES_RO_URL` pytest suite.
2. **P0 — Execute `restore-verify.sh` drill:** Capture real backup/restore checksum & row-count evidence.
3. **P0 — Run frontend `npm install && npm run typecheck && npm run build`:** Verify zero TS/Vite build issues and run live browser smoke test against Compose stack.
4. **P1 — Unblock live 2026 dataset:** Obtain official export/API feed from *Kancelarija za javne nabavke* and validate 10 active + 10 completed real tenders.
5. **P1 — Enable GitHub Actions CI & review `pip-audit` / `npm audit` output.**
6. **P2 — Optional OCR & legacy `.doc` container packages:** Add `tesseract-ocr` (`srp`, `srp-latn`) if scanned tender PDFs are in scope.
