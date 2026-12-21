#!/bin/sh
set -eu

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  -v db_name="$POSTGRES_DB" \
  -v migrator_pw="$PROC_TEST_MIGRATOR_PASSWORD" \
  -v ingestor_pw="$PROC_TEST_INGESTOR_PASSWORD" \
  -v api_ro_pw="$PROC_TEST_RO_PASSWORD" <<'EOSQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE SCHEMA IF NOT EXISTS meta;
CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS mart;

\o /dev/null
SELECT set_config('app.migrator_pw', :'migrator_pw', false);
SELECT set_config('app.ingestor_pw', :'ingestor_pw', false);
SELECT set_config('app.api_ro_pw', :'api_ro_pw', false);
\o

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_test_migrator') THEN
        EXECUTE format('CREATE ROLE proc_test_migrator LOGIN PASSWORD %L', current_setting('app.migrator_pw'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_test_ingestor') THEN
        EXECUTE format('CREATE ROLE proc_test_ingestor LOGIN PASSWORD %L', current_setting('app.ingestor_pw'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_test_ro') THEN
        EXECUTE format('CREATE ROLE proc_test_ro LOGIN PASSWORD %L', current_setting('app.api_ro_pw'));
    END IF;
    -- Also create app-named aliases inside the isolated test container ONLY for migration grant compatibility
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_ingestor') THEN
        CREATE ROLE proc_ingestor NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_api_ro') THEN
        CREATE ROLE proc_api_ro NOLOGIN;
    END IF;
END
$$;

GRANT proc_ingestor TO proc_test_ingestor;
GRANT proc_api_ro TO proc_test_ro;
GRANT ALL ON DATABASE :"db_name" TO proc_test_migrator;
GRANT ALL ON SCHEMA public TO proc_test_migrator;
ALTER SCHEMA meta OWNER TO proc_test_migrator;
ALTER SCHEMA stg OWNER TO proc_test_migrator;
ALTER SCHEMA core OWNER TO proc_test_migrator;
ALTER SCHEMA mart OWNER TO proc_test_migrator;
GRANT USAGE ON SCHEMA meta, stg, core, mart TO proc_test_ingestor;
REVOKE ALL ON SCHEMA meta, stg FROM proc_test_ro;
GRANT USAGE ON SCHEMA core, mart TO proc_test_ro;
EOSQL
