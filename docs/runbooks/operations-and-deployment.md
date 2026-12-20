# Operations, Deployment & Recovery Runbook

**Platform:** Serbian Public Procurement Intelligence Platform  
**Deployment Model:** Single-host Docker Compose (PostgreSQL 16 + FastAPI backend + Nginx frontend + batch ingestion profile)  
**No Kubernetes / Kafka / Airflow required.**

---

## 1. Deployment Procedure

```bash
# 1. Prepare environment secrets (NEVER commit .env)
cp .env.example .env
# Edit .env with strong unique passwords for POSTGRES_PASSWORD, PROC_MIGRATOR_PASSWORD,
# PROC_INGESTOR_PASSWORD, PROC_API_RO_PASSWORD, and ADMIN_API_TOKEN.

# 2. Boot PostgreSQL and verify health
docker compose -f docker-compose.prod.yml up -d postgres

# 3. Run Alembic schema migrations as proc_migrator
docker compose -f docker-compose.prod.yml --profile batch run --rm ingestion \
  python -m procurement_intel.cli.main migrate --revision head

# 4. Boot read-only FastAPI backend and Nginx frontend (127.0.0.1:8080)
docker compose -f docker-compose.prod.yml up -d backend frontend

# 5. Verify health endpoint
curl -sf http://127.0.0.1:8080/api/v1/health
```

## 2. Backup & Restore Drill

```bash
# Backup (run daily before or after 07:00 Europe/Belgrade batch)
DATABASE_BACKUP_URL="postgresql://postgres:<PW>@127.0.0.1:5432/procurement_intel" \
  bash deploy/backup/backup-postgres.sh

# Restore verification into a scratch database (REQUIRED before release)
RESTORE_TEST_DATABASE_URL="postgresql://postgres:<PW>@127.0.0.1:5432/procurement_restore_test" \
  bash deploy/backup/restore-verify.sh backups/procurement_intel_<TS>.dump
```

## 3. Daily Pipeline Failure & Recovery

1. **Stale `RUNNING` batch after crash/restart:**
   `python -m procurement_intel.cli.main recover-runs --max-age-minutes 120`
   Marks orphaned runs `FAILED` **without** advancing checkpoints.
2. **Inspect failed records:**
   `python -m procurement_intel.cli.main replay-failed --max-retries 3`
   or query `GET /api/v1/admin/ingestion-status` with `Authorization: Bearer <ADMIN_API_TOKEN>`.
3. **Re-run safe incremental batch:**
   `python -m procurement_intel.cli.main ingest-daily --export-file <path> --lookback-hours 48`
   (Lock prevents overlapping execution; SHA-256 prevents duplicates.)

## 4. Incident Severity & Escalation

| Level | Condition | Response |
|-------|-----------|----------|
| **SEV1** | Database/API down or data corruption | Immediate rollback or restore from latest verified `.dump` |
| **SEV2** | Daily batch `FAILED` / `FAILED_DQ` > 24h | Inspect `meta.ingestion_runs` + `meta.failed_ingestion_records`; halt promotion if schema drift |
| **SEV3** | Document parse failures / OCR unavailable | Confirm tender ingestion unaffected; queue docs for retry |
| **SEV4** | Minor UI formatting or non-blocking warning | Fix in next scheduled release |

## 5. Rollback Triggers

- `/api/v1/health` returns non-200 or `db_connected: false` for > 2 minutes.
- Alembic migration fails or introduces schema mismatch (`alembic downgrade -1`).
- Unauthorized access detected on `/api/v1/admin/*` (rotate `ADMIN_API_TOKEN` immediately).
