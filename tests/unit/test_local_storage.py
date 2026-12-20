"""Unit tests for atomic LocalRawArtifactStore safety and deduplication."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

from procurement_intel.errors import PathTraversalError, StorageError
from procurement_intel.storage import ArtifactMetadata, LocalRawArtifactStore


def _meta(natural_id: str = "SYN-001", source: str = "synthetic_test") -> ArtifactMetadata:
    return ArtifactMetadata(
        run_id=uuid4(),
        source_system=source,
        entity_type="tender",
        source_natural_id=natural_id,
        source_url=None,
        content_type="application/json",
        fetched_at_utc=datetime(2026, 12, 20, 10, 0, tzinfo=UTC),
    )


@pytest.mark.unit
def test_atomic_put_and_get_round_trip(tmp_path: Path) -> None:
    store = LocalRawArtifactStore(tmp_path / "raw")
    data = '{"naziv":"Јавна набавка"}'.encode()
    ref = store.put(_meta(), data)
    assert not ref.deduplicated
    assert ref.byte_size == len(data)
    assert store.get(ref.storage_path) == data


@pytest.mark.unit
def test_identical_bytes_deduplicate_without_overwrite(tmp_path: Path) -> None:
    store = LocalRawArtifactStore(tmp_path / "raw")
    data = b'{"id":1}'
    ref1 = store.put(_meta(), data)
    ref2 = store.put(_meta(), data)
    assert ref1.storage_path == ref2.storage_path
    assert ref2.deduplicated is True


@pytest.mark.unit
def test_different_bytes_same_natural_id_keep_both_files(tmp_path: Path) -> None:
    store = LocalRawArtifactStore(tmp_path / "raw")
    ref1 = store.put(_meta(), b'{"v":1}')
    ref2 = store.put(_meta(), b'{"v":2}')
    assert ref1.storage_path != ref2.storage_path
    assert store.get(ref1.storage_path) == b'{"v":1}'
    assert store.get(ref2.storage_path) == b'{"v":2}'


@pytest.mark.unit
def test_blocks_path_traversal_on_put_and_get(tmp_path: Path) -> None:
    store = LocalRawArtifactStore(tmp_path / "raw")
    with pytest.raises(PathTraversalError):
        store.put(_meta(natural_id="../../etc/passwd"), b"{}")
    with pytest.raises(PathTraversalError):
        store.get("../../secret.txt")


@pytest.mark.unit
def test_rejects_naive_timestamp(tmp_path: Path) -> None:
    store = LocalRawArtifactStore(tmp_path / "raw")
    bad_meta = ArtifactMetadata(
        run_id=uuid4(),
        source_system="synthetic_test",
        entity_type="tender",
        source_natural_id="SYN-002",
        source_url=None,
        content_type="application/json",
        fetched_at_utc=datetime(2026, 12, 20, 10, 0),  # naive
    )
    with pytest.raises(StorageError, match="timezone-aware"):
        store.put(bad_meta, b"{}")
