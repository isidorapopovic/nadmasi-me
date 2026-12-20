# Security & Authorized Access Requirements

**Status:** Baseline Security Policy (Phase 0 — Awaiting Approval)  
**Compliance Basis:** [Constitution §8 & §11](../.specify/memory/constitution.md), OWASP API Security Top 10 (2023), Serbian Personal Data Protection Law (ZZPL) principles.

---

## 1. Authorized External Data Access & Scraper Ethics

- **Open-Data-First:** Exhaust official open data downloads/APIs (`data.gov.rs`) before automating direct portal collection.
- **Pre-Collection Gate (`P2-T01`):** Record `robots.txt`, Terms of Use, Open Data license terms, and attribution requirements before running any scheduled extractor.
- **Allowlisted Outbound Hosts Only:** Outbound HTTP clients and document downloaders accept **only** HTTPS URLs matching an explicit allowlist (`data.gov.rs`, `jnportal.ujn.gov.rs`, plus specific subdomains confirmed in `P2-T02`). Reject redirects to non-allowlisted hosts, `file://`, `http://localhost`, `127.0.0.1`, `169.254.169.254`, and RFC1918 private IPs (SSRF defense).
- **Rate Limiting & Identity:** Default `<= 1 req/sec` per host; exponential backoff with jitter on HTTP 429/503; honor `Retry-After`; send an honest, identifiable `User-Agent`.
- **Zero Circumvention:** Never solve, wait out, or bypass CAPTCHAs, anti-bot challenges, login gates, or IP blocks. Stop immediately and escalate if encountered.

---

## 2. Secrets & Configuration Hygiene

- All secrets (`DATABASE_URL`, future API/admin tokens, optional LLM keys) are read via `pydantic-settings` from environment variables or an untracked `.env` file.
- `.env`, `*.pem`, `*.key`, `data/raw/`, and downloaded document binaries are **gitignored**.
- Commit `.env.example` with safe placeholder values only.
- Structured JSON logs redact passwords, tokens, authorization headers, and raw DB connection strings.

---

## 3. PostgreSQL Least-Privilege Roles

| Role | Privileges | Used By |
|------|------------|---------|
| `proc_migrator` | DDL (`CREATE`, `ALTER`, `DROP`) on `meta`, `stg`, `core`, `mart` | Alembic migrations (`P1-T05`+) |
| `proc_ingestor` | `SELECT`, `INSERT`, `UPDATE` on `meta`, `stg`, `core`; `REFRESH` on `mart`; no DDL | Batch ingestion CLI / cron job |
| `proc_api_ro` | `USAGE` + `SELECT` **only** on `core` and `mart`; **no** write privileges, **no** access to `meta`/`stg` | FastAPI backend (`Phase 6`+) |

- Enforce SSL/TLS (`sslmode=require` or `verify-full`) for non-local database deployments.
- All SQL uses SQLAlchemy bound parameters exclusively — zero string-concatenated or f-string SQL.

---

## 4. Untrusted Document Handling (Phase 5)

Official tender attachments originate from external contracting authorities and bidders and must be treated as **untrusted inputs**:
1. **Size & Quota Caps:** Configurable max single file size (default: `50 MB`) and total archive quota (default: `20 GB` configurable). Stream downloads in chunks and abort if `Content-Length` or bytes read exceeds cap.
2. **Type Verification:** Verify both file extension and magic bytes (`%PDF`, OOXML ZIP signatures, etc.); reject executables, scripts, HTML error pages, and macro-enabled files (`.docm`, `.xlsm`, `.exe`, `.js`) by default.
3. **Path Traversal Defense:** Never trust remote filenames. Save files strictly under SHA-256-derived paths inside `data/documents/`, verifying `resolved_path.is_relative_to(base_dir.resolve())`.
4. **Decompression & XML Safety:** Guard `.zip`/`.docx`/`.xlsx` against zip bombs (max uncompressed size & compression ratio cap) and parse XML exclusively via `defusedxml` (no XXE).
5. **Parser Isolation:** Run PDF/OCR/office extraction with strict per-document CPU/wall-clock timeouts so malformed files fail cleanly to `extraction_status = 'FAILED'` instead of stalling batches.

---

## 5. FastAPI Backend Security (Phase 6 & Phase 8)

- **Strict Pydantic v2 Validation:** Explicit query/path parameter types, regex/enum bounds, max page size (`limit <= 100`), explicit `response_model` on every endpoint (prevents BOPLA/over-exposure).
- **CORS & Security Headers:** Explicit origin allowlist (never `allow_origins=["*"]` with `allow_credentials=True`). Add `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and HSTS behind TLS reverse proxy.
- **Rate Limiting:** Apply per-IP rate limiting (e.g., `slowapi`) on all public endpoints and stricter caps on search/export endpoints.
- **Operational Endpoints:** Any manual trigger/refresh/quarantine-admin endpoint requires strong token/auth verification (`hmac.compare_digest` or JWT) — never exposed publicly without auth.
- **UTF-8 Export Safety:** Use RFC 5987 `filename*=UTF-8''...` in `Content-Disposition` headers for Serbian diacritics, preventing HTTP 500 header encoding errors (per `srpski-tekst`).
- **Disable Docs in Hardened Prod (Configurable):** Control `/docs` and `/openapi.json` visibility via env flag in production if internal-only.
- **Mandatory Security Audits:** Run `api-recon` + `python-api-auditor` + `runtime-audit` (local/staging only) before Phase 6 and Phase 8 exit gates.

---

## 6. AI, Prompt Injection & Personal Data Protection (Phase 9)

- **Untrusted Text Delimiting:** Tender descriptions and extracted PDF text are untrusted third-party inputs. Wrap them in explicit data delimiters inside LLM prompts; forbid LLM outputs from executing SQL, shell commands, or arbitrary tool calls.
- **PII Minimization:** Before sending any document text to an external LLM API, run a PII detection/redaction check (personal emails, phone numbers, JMBG patterns — Serbian 13-digit national ID) unless running a fully local model.
- **Grounded Citations:** AI summaries must cite exact `(document_id, page_number)` chunks; no ungrounded claims or automated accusations of corruption/fraud.

---

## 7. Container & Supply-Chain Security (Phase 8)

- Pin Python and npm dependencies with lockfiles (`uv.lock`, `package-lock.json`).
- Multi-stage Docker builds running as dedicated **non-root** user; minimal base images.
- Run dependency vulnerability scanning (e.g., `pip-audit` / `trivy`) in CI.
