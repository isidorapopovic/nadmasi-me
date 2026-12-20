"""Database schema name constants."""

META_SCHEMA = "meta"
STG_SCHEMA = "stg"
CORE_SCHEMA = "core"
MART_SCHEMA = "mart"

ALL_SCHEMAS = (META_SCHEMA, STG_SCHEMA, CORE_SCHEMA, MART_SCHEMA)

SQLITE_SCHEMA_TRANSLATE_MAP: dict[str | None, str | None] = {
    META_SCHEMA: None,
    STG_SCHEMA: None,
    CORE_SCHEMA: None,
    MART_SCHEMA: None,
}
