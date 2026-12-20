"""Protocol seam for immutable raw artifact archival storage."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class ArtifactMetadata:
    """Lineage metadata captured when storing a raw payload."""

    run_id: UUID
    source_system: str
    entity_type: str
    source_natural_id: str
    source_url: str | None
    content_type: str
    fetched_at_utc: datetime
    extension: str = "json"
    http_status: int | None = None
    encoding_detected: str = "utf-8"


@dataclass(frozen=True)
class ArtifactRef:
    """Reference returned after an artifact is safely persisted and verified."""

    artifact_id: UUID | None
    storage_path: str
    content_sha256: str
    byte_size: int
    deduplicated: bool


class RawArtifactStore(Protocol):
    """Abstract interface allowing local disk MVP or future S3/MinIO adapter."""

    def put(self, metadata: ArtifactMetadata, data: bytes) -> ArtifactRef: ...

    def get(self, storage_path: str) -> bytes: ...

    def exists_hash(self, source_system: str, entity_type: str, content_sha256: str) -> bool: ...
