#!/bin/sh
set -eu

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" \
  -v db_name="$POSTGRES_DB" \
  -v migrator_pw="$PROC_MIGRATOR_PASSWORD" \
  -v ingestor_pw="$PROC_INGESTOR_PASSWORD" \
  -v api_ro_pw="$PROC_API_RO_PASSWORD" <<'EOSQL'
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
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_migrator') THEN
        EXECUTE format('CREATE ROLE proc_migrator LOGIN PASSWORD %L', current_setting('app.migrator_pw'));
    ELSE
        EXECUTE format('ALTER ROLE proc_migrator WITH LOGIN PASSWORD %L', current_setting('app.migrator_pw'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_ingestor') THEN
        EXECUTE format('CREATE ROLE proc_ingestor LOGIN PASSWORD %L', current_setting('app.ingestor_pw'));
    ELSE
        EXECUTE format('ALTER ROLE proc_ingestor WITH LOGIN PASSWORD %L', current_setting('app.ingestor_pw'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'proc_api_ro') THEN
        EXECUTE format('CREATE ROLE proc_api_ro LOGIN PASSWORD %L', current_setting('app.api_ro_pw'));
    ELSE
        EXECUTE format('ALTER ROLE proc_api_ro WITH LOGIN PASSWORD %L', current_setting('app.api_ro_pw'));
    END IF;
END
$$;

-- proc_migrator: DDL owner for migrations (including public.alembic_version & schemas)
GRANT CREATE ON DATABASE :"db_name" TO proc_migrator;
GRANT USAGE, CREATE ON SCHEMA public TO proc_migrator;
ALTER SCHEMA meta OWNER TO proc_migrator;
ALTER SCHEMA stg OWNER TO proc_migrator;
ALTER SCHEMA core OWNER TO proc_migrator;
ALTER SCHEMA mart OWNER TO proc_migrator;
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
REVOKE CREATE ON SCHEMA public FROM proc_api_ro;
GRANT USAGE ON SCHEMA core, mart TO proc_api_ro;
EOSQL
