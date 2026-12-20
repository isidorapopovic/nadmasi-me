#!/usr/bin/env bash
set -euo pipefail

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  -v migrator_pw="$PROC_MIGRATOR_PASSWORD" \
  -v ingestor_pw="$PROC_INGESTOR_PASSWORD" \
  -v api_ro_pw="$PROC_API_RO_PASSWORD" <<'EOSQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE SCHEMA IF NOT EXISTS meta;
CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS mart;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_migrator') THEN
        EXECUTE format('CREATE ROLE proc_migrator LOGIN PASSWORD %L', :'migrator_pw');
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_ingestor') THEN
        EXECUTE format('CREATE ROLE proc_ingestor LOGIN PASSWORD %L', :'ingestor_pw');
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_api_ro') THEN
        EXECUTE format('CREATE ROLE proc_api_ro LOGIN PASSWORD %L', :'api_ro_pw');
    END IF;
END
$$;

-- proc_migrator: DDL owner for migrations
GRANT ALL PRIVILEGES ON SCHEMA meta, stg, core, mart TO proc_migrator;
ALTER DEFAULT PRIVILEGES FOR ROLE proc_migrator IN SCHEMA meta, stg, core, mart
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO proc_ingestor;
ALTER DEFAULT PRIVILEGES FOR ROLE proc_migrator IN SCHEMA meta, stg, core, mart
    GRANT USAGE, SELECT ON SEQUENCES TO proc_ingestor;
ALTER DEFAULT PRIVILEGES FOR ROLE proc_migrator IN SCHEMA core, mart
    GRANT SELECT ON TABLES TO proc_api_ro;

-- proc_ingestor: read/write operational & core data, no DDL
GRANT USAGE ON SCHEMA meta, stg, core, mart TO proc_ingestor;

-- proc_api_ro: strictly read-only on core and mart (NO access to meta or stg)
REVOKE ALL ON SCHEMA meta, stg FROM proc_api_ro;
GRANT USAGE ON SCHEMA core, mart TO proc_api_ro;
EOSQL
