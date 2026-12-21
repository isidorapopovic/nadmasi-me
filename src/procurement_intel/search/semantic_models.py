"""Phase 15 (`P15-T08`, `P15-T09`, `P15-T10`) — Pretrained semantic adapters & multi-model vector store.

Strict governance:
- NEVER describes character n-gram vectors as pretrained semantic language models.
- NEVER describes deterministic heuristic reranking as cross-encoder inference.
- NEVER mixes incompatible embedding dimensions or model versions in the same vector index.
"""

from __future__ import annotations

import importlib.util
from dataclasses import asdict, dataclass
from typing import Any

from procurement_intel.search.retrieval_v2 import cosine_sim


@dataclass(frozen=True)
class ModelCatalogEntry:
    model_id: str
    family: str  # "PRETRAINED_TRANSFORMER" | "PRETRAINED_CROSS_ENCODER" | "DETERMINISTIC_NGRAM_BASELINE"
    dimensions: int | None
    license_spdx: str
    approx_size_mb: int
    approx_cpu_ram_mb: int
    serbian_latin_cyrillic_support: bool
    requires_prefix: bool
    query_prefix: str
    passage_prefix: str
    optional_package: str | None


SEMANTIC_MODEL_CATALOG: dict[str, ModelCatalogEntry] = {
    "local_multilingual_ngram_v2_d128": ModelCatalogEntry(
        model_id="local_multilingual_ngram_v2_d128",
        family="DETERMINISTIC_NGRAM_BASELINE",
        dimensions=128,
        license_spdx="MIT",
        approx_size_mb=0,
        approx_cpu_ram_mb=15,
        serbian_latin_cyrillic_support=True,
        requires_prefix=False,
        query_prefix="",
        passage_prefix="",
        optional_package=None,
    ),
    "intfloat/multilingual-e5-small": ModelCatalogEntry(
        model_id="intfloat/multilingual-e5-small",
        family="PRETRAINED_TRANSFORMER",
        dimensions=384,
        license_spdx="MIT",
        approx_size_mb=470,
        approx_cpu_ram_mb=750,
        serbian_latin_cyrillic_support=True,
        requires_prefix=True,
        query_prefix="query: ",
        passage_prefix="passage: ",
        optional_package="sentence_transformers",
    ),
    "intfloat/multilingual-e5-base": ModelCatalogEntry(
        model_id="intfloat/multilingual-e5-base",
        family="PRETRAINED_TRANSFORMER",
        dimensions=768,
        license_spdx="MIT",
        approx_size_mb=1110,
        approx_cpu_ram_mb=1500,
        serbian_latin_cyrillic_support=True,
        requires_prefix=True,
        query_prefix="query: ",
        passage_prefix="passage: ",
        optional_package="sentence_transformers",
    ),
    "BAAI/bge-m3": ModelCatalogEntry(
        model_id="BAAI/bge-m3",
        family="PRETRAINED_TRANSFORMER",
        dimensions=1024,
        license_spdx="MIT",
        approx_size_mb=2270,
        approx_cpu_ram_mb=3200,
        serbian_latin_cyrillic_support=True,
        requires_prefix=False,
        query_prefix="",
        passage_prefix="",
        optional_package="sentence_transformers",
    ),
    "BAAI/bge-reranker-v2-m3": ModelCatalogEntry(
        model_id="BAAI/bge-reranker-v2-m3",
        family="PRETRAINED_CROSS_ENCODER",
        dimensions=None,
        license_spdx="MIT",
        approx_size_mb=2270,
        approx_cpu_ram_mb=3200,
        serbian_latin_cyrillic_support=True,
        requires_prefix=False,
        query_prefix="",
        passage_prefix="",
        optional_package="sentence_transformers",
    ),
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1": ModelCatalogEntry(
        model_id="cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        family="PRETRAINED_CROSS_ENCODER",
        dimensions=None,
        license_spdx="Apache-2.0",
        approx_size_mb=470,
        approx_cpu_ram_mb=700,
        serbian_latin_cyrillic_support=True,
        requires_prefix=False,
        query_prefix="",
        passage_prefix="",
        optional_package="sentence_transformers",
    ),
}


def check_pretrained_runtime_availability() -> dict[str, Any]:
    st_ok = importlib.util.find_spec("sentence_transformers") is not None
    fe_ok = importlib.util.find_spec("fastembed") is not None
    return {
        "sentence_transformers_installed": st_ok,
        "fastembed_installed": fe_ok,
        "pretrained_transformer_inference_available": st_ok or fe_ok,
        "catalog": {k: asdict(v) for k, v in SEMANTIC_MODEL_CATALOG.items()},
    }


def format_model_input(model_id: str, text: str, *, is_query: bool) -> str:
    """Apply model-specific E5 prefixing (`query: ` / `passage: `) when required."""
    entry = SEMANTIC_MODEL_CATALOG.get(model_id)
    if entry and entry.requires_prefix:
        return f"{entry.query_prefix if is_query else entry.passage_prefix}{text}"
    return text


class VectorModelStore:
    """Model-versioned exact vector store preventing incompatible dimension/model mixing (`P15-T09`)."""

    def __init__(self, *, model_id: str, dimensions: int) -> None:
        self.model_id = model_id
        self.dimensions = dimensions
        self._vectors: dict[str, dict[str, Any]] = {}

    def upsert(
        self,
        *,
        chunk_id: str,
        vector: list[float],
        content_sha256: str,
        metadata: dict[str, Any],
    ) -> bool:
        """Insert or update vector; skips unchanged checksum, rejects dimension mismatch."""
        if len(vector) != self.dimensions:
            raise ValueError(
                f"Dimension mismatch for {self.model_id}: expected {self.dimensions}, got {len(vector)}"
            )
        prev = self._vectors.get(chunk_id)
        if prev and prev["content_sha256"] == content_sha256:
            return False  # Cache hit — unchanged
        self._vectors[chunk_id] = {
            "vector": vector,
            "content_sha256": content_sha256,
            "metadata": metadata,
        }
        return True

    def invalidate(self, chunk_id: str) -> None:
        self._vectors.pop(chunk_id, None)

    def exact_search(
        self,
        query_vector: list[float],
        *,
        filters: dict[str, Any] | None = None,
        limit: int = 10,
    ) -> list[tuple[str, float]]:
        """Exact cosine similarity search with metadata pre-filtering (baseline before ANN)."""
        if len(query_vector) != self.dimensions:
            raise ValueError(
                f"Query vector dimension mismatch for {self.model_id}: expected {self.dimensions}, got {len(query_vector)}"
            )
        scored: list[tuple[str, float]] = []
        for cid, entry in self._vectors.items():
            if filters:
                meta = entry["metadata"]
                if any(meta.get(k) != v for k, v in filters.items()):
                    continue
            scored.append((cid, cosine_sim(query_vector, entry["vector"])))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:limit]

    @property
    def size(self) -> int:
        return len(self._vectors)

    def estimated_storage_bytes(self) -> int:
        # 4 bytes per float32 value + ~64 bytes key/checksum overhead per chunk
        return self.size * (self.dimensions * 4 + 64)


class PretrainedMultilingualEmbedder:
    """Real CPU-compatible pretrained multilingual transformer embedder (`P15B-T03`, `P15B-T04`).

    Strictly separate from `MultilingualCharNgramEmbedder` deterministic baseline.
    """

    def __init__(self, model_id: str = "intfloat/multilingual-e5-small", *, device: str = "cpu") -> None:
        from sentence_transformers import SentenceTransformer

        self.model_id = model_id
        self.device = device
        self._model = SentenceTransformer(model_id, device=device)
        dim = self._model.get_sentence_embedding_dimension()
        self.dimensions = int(dim) if dim is not None else 384

    def embed_query(self, text: str) -> list[float]:
        formatted = format_model_input(self.model_id, text, is_query=True)
        vec = self._model.encode(formatted, normalize_embeddings=True, show_progress_bar=False)
        return [float(x) for x in vec.tolist()]

    def embed_passages(self, texts: list[str], *, batch_size: int = 32) -> list[list[float]]:
        formatted = [format_model_input(self.model_id, t, is_query=False) for t in texts]
        vecs = self._model.encode(
            formatted,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [[float(x) for x in row] for row in vecs.tolist()]


class PretrainedCrossEncoderReranker:
    """Real CPU-compatible pretrained multilingual cross-encoder reranker (`P15B-T07`).

    Strictly optional and separate from `HybridRetrieverV2._rerank` deterministic heuristic reranker.
    """

    def __init__(
        self,
        model_id: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
        *,
        device: str = "cpu",
    ) -> None:
        from sentence_transformers import CrossEncoder

        self.model_id = model_id
        self.device = device
        self._model = CrossEncoder(model_id, device=device)

    def score_pairs(self, query: str, passages: list[str], *, batch_size: int = 16) -> list[float]:
        if not passages:
            return []
        pairs = [(query, p) for p in passages]
        scores = self._model.predict(pairs, batch_size=batch_size, show_progress_bar=False)
        return [float(x) for x in scores.tolist()]
