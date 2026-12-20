#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/procurement_intel_${TIMESTAMP}.dump"

mkdir -p "$BACKUP_DIR"
: "${DATABASE_BACKUP_URL:?Set DATABASE_BACKUP_URL}"

pg_dump --format=custom --no-owner --no-privileges --dbname="$DATABASE_BACKUP_URL" --file="$OUT_FILE"
sha256sum "$OUT_FILE" > "${OUT_FILE}.sha256"
echo "Backup created: ${OUT_FILE}"
