#!/usr/bin/env bash
set -euo pipefail

DUMP_FILE="${1:?Usage: restore-verify.sh <dump-file>}"
: "${RESTORE_TEST_DATABASE_URL:?Set RESTORE_TEST_DATABASE_URL pointing to a scratch DB}"

if [ -f "${DUMP_FILE}.sha256" ]; then
  sha256sum -c "${DUMP_FILE}.sha256"
fi

pg_restore --clean --if-exists --no-owner --no-privileges --dbname="$RESTORE_TEST_DATABASE_URL" "$DUMP_FILE"
psql "$RESTORE_TEST_DATABASE_URL" -v ON_ERROR_STOP=1 -c "
SELECT table_schema, table_name,
       (xpath('/row/cnt/text()', query_to_xml(format('SELECT count(*) AS cnt FROM %I.%I', table_schema, table_name), false, true, '')))[1]::text::int AS row_count
FROM information_schema.tables
WHERE table_schema IN ('meta', 'core')
ORDER BY table_schema, table_name;
"
echo "Restore verification complete for ${DUMP_FILE}"
