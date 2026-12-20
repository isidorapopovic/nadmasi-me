"""Shared repository result types."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

UpsertAction = Literal["inserted", "updated", "unchanged"]


@dataclass(frozen=True)
class UpsertResult:
    """Outcome of a single idempotent upsert operation."""

    entity_id: UUID
    action: UpsertAction
    version_number: int | None = None
