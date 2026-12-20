"""Alembic migration environment supporting multi-schema PostgreSQL & SQLite test DBs."""

from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context

from procurement_intel.config.settings import load_settings
from procurement_intel.db import Base
from procurement_intel.db import models as _models  # noqa: F401
from procurement_intel.db.schemas import SQLITE_SCHEMA_TRANSLATE_MAP
from procurement_intel.db.session import build_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _get_url() -> str:
    override_url = config.get_main_option("sqlalchemy.url")
    if override_url:
        return override_url
    if os.environ.get("DATABASE_MIGRATOR_URL") or os.environ.get("DATABASE_URL"):
        return load_settings(env_file=None).effective_migrator_url
    return load_settings().effective_migrator_url


def run_migrations_offline() -> None:
    url = _get_url()
    is_sqlite = url.startswith("sqlite://")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        include_schemas=not is_sqlite,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = _get_url()
    is_sqlite = url.startswith("sqlite://")
    connectable = build_engine(url)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=not is_sqlite,
            schema_translate_map=SQLITE_SCHEMA_TRANSLATE_MAP if is_sqlite else None,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
