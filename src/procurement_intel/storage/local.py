"""Immutable atomic local filesystem implementation of RawArtifactStore."""

from __future__ import annotations

import os
import re
import tempfile
from collections.abc import Callable
from datetime import UTC
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.meta import RawArtifact
from procurement_intel.errors import ArtifactConflictError, PathTraversalError, StorageError
from procurement_intel.hashing import sha256_bytes
from procurement_intel.storage.protocol import ArtifactMetadata, ArtifactRef

_SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _sanitize_segment(value: str, field_name: str) -> str:
    stripped = value.strip()
    if not stripped or ".." in stripped or "/" in stripped or "\\" in stripped:
        raise PathTraversalError(f"Unsafe path segment for {field_name}: {value!r}")
    if not _SAFE_SEGMENT_RE.match(stripped):
        raise PathTraversalError(f"Invalid characters in {field_name}: {value!r}")
    return stripped


class LocalRawArtifactStore:
    """Stores raw payloads immutably with atomic temp→fsync→rename writes.

    Directory layout:
        {base_dir}/{source_system}/{entity_type}/{YYYY}/{MM}/{DD}/{natural_id}_{sha12}.{ext}
    """

    def __init__(
        self,
        base_dir: Path | str,
        session_getter: Callable[[], Session] | None = None,
    ) -> None:
        self._base_dir = Path(base_dir).resolve()
        self._session_getter = session_getter

    @property
    def base_dir(self) -> Path:
        return self._base_dir

    def _resolve_contained(self, relative_path: Path) -> Path:
        candidate = (self._base_dir / relative_path).resolve()
        if not candidate.is_relative_to(self._base_dir):
            raise PathTraversalError(f"Resolved path escapes raw store root: {relative_path}")
        return candidate

    def _build_relative_path(self, metadata: ArtifactMetadata, digest: str) -> Path:
        source = _sanitize_segment(metadata.source_system, "source_system")
        entity = _sanitize_segment(metadata.entity_type, "entity_type")
        natural_id = _sanitize_segment(metadata.source_natural_id, "source_natural_id")
        ext = _sanitize_segment(metadata.extension.lstrip("."), "extension")

        ts = metadata.fetched_at_utc
        if ts.tzinfo is None:
            raise StorageError("fetched_at_utc must be timezone-aware (UTC)")
        ts_utc = ts.astimezone(UTC)
        filename = f"{natural_id}_{digest[:12]}.{ext}"
        return Path(
            source,
            entity,
            f"{ts_utc.year:04d}",
            f"{ts_utc.month:02d}",
            f"{ts_utc.day:02d}",
            filename,
        )

    def put(self, metadata: ArtifactMetadata, data: bytes) -> ArtifactRef:
        """Persist raw bytes atomically and deduplicate identical content hashes."""
        digest = sha256_bytes(data)
        byte_size = len(data)
        rel_path = self._build_relative_path(metadata, digest)
        target_path = self._resolve_contained(rel_path)

        deduplicated = False
        artifact_id = None

        # Check database manifest first if session is attached
        if self._session_getter is not None:
            session = self._session_getter()
            existing = session.execute(
                select(RawArtifact).where(
                    RawArtifact.source_system == metadata.source_system,
                    RawArtifact.entity_type == metadata.entity_type,
                    RawArtifact.content_sha256 == digest,
                )
            ).scalar_one_or_none()
            if existing is not None:
                return ArtifactRef(
                    artifact_id=existing.id,
                    storage_path=existing.storage_path,
                    content_sha256=existing.content_sha256,
                    byte_size=existing.byte_size,
                    deduplicated=True,
                )

        target_path.parent.mkdir(parents=True, exist_ok=True)
        if target_path.exists():
            existing_digest = sha256_bytes(target_path.read_bytes())
            if existing_digest != digest:
                raise ArtifactConflictError(
                    f"Existing artifact at {rel_path} has differing SHA-256"
                )
            deduplicated = True
        else:
            fd, tmp_name = tempfile.mkstemp(dir=target_path.parent, prefix=".tmp_", suffix=".part")
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(tmp_name, target_path)
            except Exception:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise

        posix_rel = rel_path.as_posix()
        if self._session_getter is not None:
            session = self._session_getter()
            record = RawArtifact(
                id=uuid4(),
                run_id=metadata.run_id,
                source_system=metadata.source_system,
                entity_type=metadata.entity_type,
                source_natural_id=metadata.source_natural_id,
                source_url=metadata.source_url,
                http_status=metadata.http_status,
                content_type=metadata.content_type,
                byte_size=byte_size,
                content_sha256=digest,
                storage_path=posix_rel,
                fetched_at_utc=metadata.fetched_at_utc.astimezone(UTC),
                encoding_detected=metadata.encoding_detected,
            )
            session.add(record)
            session.flush()
            artifact_id = record.id

        return ArtifactRef(
            artifact_id=artifact_id,
            storage_path=posix_rel,
            content_sha256=digest,
            byte_size=byte_size,
            deduplicated=deduplicated,
        )

    def get(self, storage_path: str) -> bytes:
        """Read bytes for a stored artifact path, blocking traversal."""
        if storage_path.startswith(("/", "\\")) or ":" in storage_path:
            raise PathTraversalError(f"Absolute paths are disallowed: {storage_path!r}")
        full_path = self._resolve_contained(Path(storage_path))
        if not full_path.is_file():
            raise StorageError(f"Raw artifact not found: {storage_path}")
        return full_path.read_bytes()

    def exists_hash(self, source_system: str, entity_type: str, content_sha256: str) -> bool:
        """Check whether an artifact with this content hash is already recorded."""
        if self._session_getter is None:
            return False
        session = self._session_getter()
        found = session.execute(
            select(RawArtifact.id).where(
                RawArtifact.source_system == source_system,
                RawArtifact.entity_type == entity_type,
                RawArtifact.content_sha256 == content_sha256,
            )
        ).scalar_one_or_none()
        return found is not None
