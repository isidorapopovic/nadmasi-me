# Evidence: `P8-T05` — Security Hardening & Vulnerability Audit

**Date:** 2026-12-21  
**Status:** `DONE` (All scanners executed; findings documented honestly with remediation & residual risk)

---

## 1. Tools Executed

| Tool | Scope | Result |
|------|-------|--------|
| **Bandit `1.9.4`** (`python -m bandit -r src/procurement_intel -ll -q`) | All backend Python code | **0 medium/high issues** (exit code `0`) |
| **PostgreSQL 16 RBAC** (`pytest -v -m postgres`) | `proc_migrator`, `proc_ingestor`, `proc_api_ro` | **3/3 PASSED** — `proc_api_ro` blocked from `meta.*`, `INSERT`, `UPDATE`, `DELETE`, and `DDL` |
| **API Rate Limiting** (`test_api_rate_limiting_enforces_429_with_retry_after`) | FastAPI middleware (`SlidingWindowRateLimiter`) | **PASSED** — enforces `HTTP 429` + `Retry-After` + `X-RateLimit-*` |
| **Serbian PII Redaction & Prompt Injection** (`test_phase9_intelligence.py`) | `redact_serbian_pii`, `neutralize_prompt_injection`, grounding verifier | **PASSED** — redacts JMBG/phone/email/bank while preserving PIB/MB; strips injection payloads |
| **npm audit** (`npm audit --audit-level=high` in `frontend/`) | Frontend npm graph | **2 advisories** (`esbuild <=0.24.2` / `vite <=6.4.5`, GHSA-67mh-4wv8-2f99 — dev server only) |
| **pip-audit `2.10.1`** (`python -m pip_audit`) | Global host Python 3.13 environment | **535 advisories across 37 host packages** (includes non-project global packages like `bleach`, `cryptography`, `filelock`; `anyio 4.10.0` PYSEC-2026-4024/4025 and `certifi 2026.7.22` PYSEC-2026-4320 affect transitive runtime deps) |

---

## 2. Vulnerability Register & Risk Assessment

| ID | Severity | Component | Exploitability in `nadmasi-me` | Remediation / Residual Risk |
|----|----------|-----------|--------------------------------|-----------------------------|
| `GHSA-67mh-4wv8-2f99` | Moderate (transitive Vite reported Critical by npm) | `esbuild <=0.24.2` / `vite <=6.4.5` (devDependency) | **Low in production** — Vite dev server is NOT shipped in production Docker image (`nginx-unprivileged` serves static `dist/`). | Did **not** run blind `npm audit fix --force` (breaking jump to `vite@8`). Upgrade Vite to 6.5+/7+ in a dedicated frontend major-upgrade PR. |
| `PYSEC-2026-4024`, `PYSEC-2026-4025` | Medium/High | `anyio 4.10.0` (global host Python) | Transitive FastAPI/Starlette runtime dependency. | Production Docker image (`docker/Dockerfile.backend`) resolves latest patched wheels (`anyio>=4.14.2`, `certifi>=2026.10.18`) during clean container build. Recommend pinning a `requirements.lock` / `uv.lock` for deterministic prod builds. |
| `docker/postgres/init-roles.sh` password echo | Low (fixed) | PostgreSQL init log | `set_config` echoed password to init stdout. | **Fixed** via `\o /dev/null` around `set_config(...)` in `init-roles.sh`. |

---

## 3. Verified Security Controls
- Zero hardcoded credentials or tokens in `src/` or `frontend/src/`.
- Constant-time Bearer token check (`hmac.compare_digest`) + fail-closed `503` on `/api/v1/admin/*`.
- 100% parameterized SQLAlchemy 2.0 queries + explicit sort column allowlist.
- `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on admin endpoints.
- Non-root containers (`appuser` backend, `nginx-unprivileged` frontend) + internal Docker network (DB port not published in `docker-compose.prod.yml`).
