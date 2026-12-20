# Implementation Plan: Phase 8 — Testing, Docker, CI/CD, Monitoring & Deployment

**Plan ID:** `008-testing-docker-cicd-monitoring`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Package, test, secure, monitor, back up, and verify the entire Serbian Public Procurement Intelligence Platform for dependable single-host production operation.

## 2. Target File Structure

```text
docker/
├── Dockerfile.backend        # multi-stage non-root (pipeline CLI + FastAPI)
├── Dockerfile.frontend       # multi-stage build → minimal static/Nginx non-root
└── nginx.conf                # security headers, gzip, API proxy
docker-compose.prod.yml
.github/workflows/ci.yml
deploy/backup/
├── backup-postgres.sh
└── restore-verify.sh
docs/runbooks/
├── daily-pipeline-failure.md
├── schema-drift-response.md
└── backup-and-restore.md
```

## 3. Skills Applied

`deploy-checklist`, `incident-response`, `documentation`, `python-api-auditor`, `runtime-audit`, `engineering-code-review`, `verification-before-completion`, `built-md`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Still single-node Docker Compose — zero Kubernetes/Kafka/Airflow bloat.

## 5. Review Focus (Top 5 Failure Modes)

1. **Docker container running as `root` or leaking `.env` into image layers:** Verified with `.dockerignore` and `docker run --rm ... id`.
2. **Untested backups that fail at restore time:** Automated `restore-verify.sh` restores into a scratch DB and compares row counts + latest revision.
3. **Silent nightly cron failure going unnoticed:** Freshness check alerts if no `SUCCEEDED` daily run exists in the last `36h`.
4. **Unpinned transitive vulnerabilities:** CI runs `pip-audit` and `npm audit --audit-level=high`.
5. **Migration rollback breaks live API:** Staging rehearsal validates backward-compatible deploy/rollback steps before production.

## 6. Verification Strategy

Fresh CI run, Docker build + non-root check, backup/restore drill log, security scan reports, staging smoke test, and `docs/built.md` update.
