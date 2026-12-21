"""Phase 14B — Resumable document processing & unchanged-document re-embedding skip guard.

Guarantees:
- Immutable source documents (read-only access to raw content; never mutates source inputs).
- Resumable checkpointing persisted to disk by (document_id, content_sha256).
- Zero unnecessary re-embedding when (chunk.content_sha256, model_version) is unchanged.
- CPU-only peak memory (MiB via tracemalloc) and latency (ms) telemetry.
"""

from __future__ import annotations

import hashlib
import json
import time
import tracemalloc
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from procurement_intel.documents.bundles import (
    SemanticChunk,
    chunk_layout_elements,
    classify_bundle_document,
    parse_layout_aware,
)
from procurement_intel.search.retrieval_v2 import MultilingualCharNgramEmbedder


@dataclass(frozen=True)
class ProcessingRunMetrics:
    documents_seen: int
    documents_processed: int
    documents_skipped_unchanged: int
    chunks_total: int
    embeddings_computed: int
    embeddings_reused_from_cache: int
    model_version: str
    embedding_dimensions: int
    model_license: str
    elapsed_ms: float
    peak_memory_mib: float
    checkpoint_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class IncrementalDocumentProcessor:
    """Resumable, content-addressed processor that skips unchanged documents & chunks."""

    model_license = "MIT (in-repo deterministic CPU-only)"

    def __init__(self, checkpoint_path: Path | str) -> None:
        self._checkpoint_path = Path(checkpoint_path)
        self._embedder = MultilingualCharNgramEmbedder()

    def _load_state(self) -> dict[str, Any]:
        if not self._checkpoint_path.exists():
            return {"schema_version": "1.0.0", "documents": {}, "chunk_embeddings": {}}
        return json.loads(self._checkpoint_path.read_text(encoding="utf-8"))

    def _save_state(self, state: dict[str, Any]) -> None:
        self._checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        state["updated_at_utc"] = datetime.now(tz=UTC).isoformat()
        self._checkpoint_path.write_text(
            json.dumps(state, ensure_ascii=False), encoding="utf-8"
        )

    def process_documents(
        self,
        documents: list[dict[str, Any]],
        *,
        max_docs: int | None = None,
    ) -> tuple[list[SemanticChunk], ProcessingRunMetrics]:
        """Process documents incrementally; supports interruption/resume via `max_docs`."""
        tracemalloc.start()
        t0 = time.perf_counter()

        state = self._load_state()
        doc_index: dict[str, Any] = state.setdefault("documents", {})
        emb_cache: dict[str, list[float]] = state.setdefault("chunk_embeddings", {})

        model_ver = self._embedder.model_version
        all_chunks: list[SemanticChunk] = []
        docs_processed = 0
        docs_skipped = 0
        emb_computed = 0
        emb_reused = 0

        subset = documents[:max_docs] if max_docs is not None else documents
        for item in subset:
            doc_id = str(item["document_id"])
            proc_id = str(item.get("procedure_id") or "unknown")
            filename = str(item.get("filename") or "")
            mime = str(item.get("mime_type") or "")
            text = str(item.get("text") or "")
            if not text.strip():
                continue

            doc_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            prev = doc_index.get(doc_id)
            fmt = "xml" if "xml" in mime else ("html" if "html" in mime else "txt")
            cat = classify_bundle_document(filename, text)
            els = parse_layout_aware(text, content_format=fmt)
            chunks = chunk_layout_elements(
                els, document_id=doc_id, procedure_id=proc_id, document_category=cat
            )
            all_chunks.extend(chunks)

            if prev and prev.get("content_sha256") == doc_sha and prev.get("model_version") == model_ver:
                docs_skipped += 1
            else:
                docs_processed += 1

            for ch in chunks:
                cache_key = f"{model_ver}:{ch.content_sha256}"
                if cache_key in emb_cache:
                    emb_reused += 1
                else:
                    emb_cache[cache_key] = self._embedder.embed(ch.text_raw)
                    emb_computed += 1

            doc_index[doc_id] = {
                "content_sha256": doc_sha,
                "model_version": model_ver,
                "chunk_count": len(chunks),
                "category": cat,
                "processed_at_utc": datetime.now(tz=UTC).isoformat(),
            }

        self._save_state(state)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        metrics = ProcessingRunMetrics(
            documents_seen=len(subset),
            documents_processed=docs_processed,
            documents_skipped_unchanged=docs_skipped,
            chunks_total=len(all_chunks),
            embeddings_computed=emb_computed,
            embeddings_reused_from_cache=emb_reused,
            model_version=model_ver,
            embedding_dimensions=self._embedder.dimensions,
            model_license=self.model_license,
            elapsed_ms=elapsed_ms,
            peak_memory_mib=round(peak_bytes / (1024.0 * 1024.0), 3),
            checkpoint_path=str(self._checkpoint_path),
        )
        return all_chunks, metrics
