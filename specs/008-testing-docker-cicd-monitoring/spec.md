# Feature Specification: Phase 8 — Testing, Docker, CI/CD, Monitoring & Deployment

**Spec ID:** `008-testing-docker-cicd-monitoring`  
**Phase:** Phase 8  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Harden the complete platform (pipeline worker, PostgreSQL, FastAPI, frontend) for reliable, repeatable, observable, single-node production deployment using multi-stage non-root Docker containers, automated CI/CD checks, freshness & failure monitoring, verified backup/restore drills, operational runbooks, and final security audits.

## 2. Scope

### In Scope
- Multi-stage non-root Dockerfiles and production-hardened `docker-compose.yml` (`P8-T01`).
- GitHub Actions CI workflow (ruff, mypy, pytest + Postgres 16 service container, Alembic round-trip, frontend typecheck/build) (`P8-T02`).
- Lightweight observability: structured logs, run summary metrics, data freshness monitor, and failure alert webhook/email hook (`P8-T03`).
- Automated `pg_dump` + raw-archive backup, tested restore drill, retention policy, and runbooks (`P8-T04`).
- Full security hardening: pinned dependencies, vulnerability scan (`pip-audit`/`npm audit`), `python-api-auditor`, staging `runtime-audit` (`P8-T05`).
- Pre-deployment checklist (`deploy-checklist`), staging smoke test, and rollback rehearsal (`P8-T06`).
- Final E2E validation suite and `docs/built.md` production baseline (`P8-T07`).

### Out of Scope (Non-Goals)
- Kubernetes / Helm / multi-region HA clusters (explicitly forbidden unless new ADR justifies).
- Heavy Prometheus+Grafana+ELK stacks unless specifically requested; keep monitoring lightweight first.

## 3. Acceptance Criteria

- [ ] Clean-checkout CI passes with zero errors.
- [ ] Backup restore drill verified row-count and checksum match against source DB.
- [ ] Zero unresolved Critical/High security vulnerabilities.
- [ ] All 7 tasks (`P8-T01`–`P8-T07`) marked `DONE`.
