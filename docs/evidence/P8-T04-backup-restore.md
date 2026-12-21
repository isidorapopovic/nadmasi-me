# Evidence: `P8-T04` — PostgreSQL 16 Backup & Restore Verification Drill

**Date:** 2026-12-21  
**Status:** `DONE` (Verified against isolated PostgreSQL 16.14 container)

---

## 1. Drill Executed
Executed inside isolated `procurement-intel-postgres` (`postgres:16-alpine`, PostgreSQL `16.14`):
1. `pg_dump --format=custom --no-owner --no-privileges -U postgres -d procurement_intel -f /tmp/drill_backup.dump`
2. `sha256sum /tmp/drill_backup.dump > /tmp/drill_backup.dump.sha256 && sha256sum -c /tmp/drill_backup.dump.sha256` → **`/tmp/drill_backup.dump: OK`**
3. Created isolated scratch database `procurement_restore_drill` with `pgcrypto`, `pg_trgm`, and schemas `meta`, `stg`, `core`, `mart`.
4. `pg_restore --clean --if-exists --no-owner --no-privileges -U postgres -d procurement_restore_drill /tmp/drill_backup.dump` → **exit code `0`**
5. Verified restored schemas, tables, and materialized views:
   - `core`: **18 tables** restored cleanly
   - `meta`: **4 tables** restored cleanly
   - `mart` materialized views restored: `mv_buyer_intelligence`, `mv_cpv_competition`, `mv_procurement_trends`, `mv_supplier_intelligence` (4/4)
6. Dropped scratch database `procurement_restore_drill` and removed temporary dump files.

## 2. Measured Recovery Time (Tested Dataset)
- **End-to-end dump + SHA-256 verify + restore + table/view reconciliation:** **`5,076 ms` (~5.1 s)** on the local baseline schema dataset.
- **Limitation Disclosure:** This measurement applies strictly to the tested schema/baseline dataset and does **not** claim production-scale RTO for multi-gigabyte datasets.

## 3. Script Remediation
- Fixed CRLF line endings (`\r\n` → `\n`) in `deploy/backup/backup-postgres.sh` and `deploy/backup/restore-verify.sh` and enforced LF via `.gitattributes`.
