"""Phase 14 (`P14-T06`, `P14-T07`, `P14-T08`) — BM25 sparse, multilingual dense, RRF hybrid & reranking."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any

from procurement_intel.documents.bundles import SemanticChunk
from procurement_intel.pipeline.loader import normalize_text

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_IDENTIFIER_RE = re.compile(r"\b(?:\d{8}|\d{9}|iso\s*\d{4,5}|\d{1,2}\.\d{1,2}\.\d{4}|eur|usd|rsd)\b", re.I)


class MultilingualCharNgramEmbedder:
    """Local CPU-only 128-dim multilingual embedder (Serbian Latin/Cyrillic + English).

    Zero paid API dependencies; deterministic versioned vectors suitable for pgvector or JSON storage.
    """

    model_version = "local_multilingual_ngram_v2_d128"
    dimensions = 128

    def embed(self, text: str) -> list[float]:
        norm = normalize_text(text) or ""
        vec = [0.0] * self.dimensions
        if not norm:
            return vec
        # Combine word tokens + 3-char & 4-char n-grams for Serbian inflectional resilience
        features = _TOKEN_RE.findall(norm)
        padded = f" {norm} "
        for n in (3, 4):
            for i in range(max(0, len(padded) - n + 1)):
                features.append(padded[i : i + n])
        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=4).digest()
            val = int.from_bytes(digest, "big")
            idx = val % self.dimensions
            sign = 1.0 if (val & 1) == 0 else -1.0
            vec[idx] += sign
        mag = math.sqrt(sum(v * v for v in vec))
        return [round(v / mag, 6) for v in vec] if mag > 0 else vec


def cosine_sim(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na > 0 and nb > 0 else 0.0


@dataclass(frozen=True)
class RankedChunkHit:
    chunk_id: str
    document_id: str
    procedure_id: str
    document_category: str
    section_heading: str
    structural_locator: str
    page_number: int | None
    snippet: str
    bm25_score: float
    dense_score: float
    rrf_score: float
    rerank_score: float
    final_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class HybridRetrieverV2:
    """In-memory / DB-backed BM25 + Multilingual Dense + RRF + Pairwise Reranker."""

    def __init__(self, chunks: list[SemanticChunk], *, k1: float = 1.5, b: float = 0.75) -> None:
        self._chunks = chunks
        self._k1 = k1
        self._b = b
        self._embedder = MultilingualCharNgramEmbedder()

        self._doc_tokens: list[list[str]] = [_TOKEN_RE.findall(c.text_normalized) for c in chunks]
        self._doc_tf: list[Counter[str]] = [Counter(toks) for toks in self._doc_tokens]
        self._avgdl = (
            sum(len(t) for t in self._doc_tokens) / len(self._doc_tokens)
            if self._doc_tokens
            else 1.0
        )
        df: Counter[str] = Counter()
        for tf in self._doc_tf:
            for tok in tf:
                df[tok] += 1
        n_docs = max(1, len(chunks))
        self._idf: dict[str, float] = {
            tok: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5)) for tok, freq in df.items()
        }
        self._vectors: list[list[float]] = [self._embedder.embed(c.text_raw) for c in chunks]

    def _bm25(self, q_tokens: list[str], q_ids: set[str], idx: int) -> float:
        tf = self._doc_tf[idx]
        dl = len(self._doc_tokens[idx]) or 1
        score = 0.0
        for tok in q_tokens:
            f = tf.get(tok, 0)
            if f == 0:
                continue
            idf = self._idf.get(tok, 0.5)
            score += idf * (f * (self._k1 + 1.0)) / (f + self._k1 * (1.0 - self._b + self._b * dl / self._avgdl))
        # Exact procurement identifier boost (CPV, PIB, ISO, dates, currencies)
        if q_ids:
            doc_norm = self._chunks[idx].text_normalized
            for ident in q_ids:
                if ident in doc_norm:
                    score += 1.5
        return round(score, 6)

    def _rerank(self, q_tokens: list[str], q_ids: set[str], chunk: SemanticChunk, rrf: float) -> float:
        """Deterministic pairwise reranker combining heading alignment, exact IDs & coverage."""
        if not q_tokens:
            return rrf
        heading_norm = normalize_text(chunk.section_heading) or ""
        heading_overlap = sum(1 for t in q_tokens if t in heading_norm) / len(q_tokens)
        body_coverage = sum(1 for t in set(q_tokens) if t in chunk.text_normalized) / len(set(q_tokens))
        id_bonus = 0.25 if any(i in chunk.text_normalized for i in q_ids) else 0.0
        return round(rrf * 10.0 + body_coverage * 0.6 + heading_overlap * 0.3 + id_bonus, 6)

    def search(
        self,
        query: str,
        *,
        mode: str = "hybrid_rerank",  # "sparse" | "dense" | "hybrid" | "hybrid_rerank"
        procedure_id: str | None = None,
        document_category: str | None = None,
        language_code: str | None = None,
        min_score_threshold: float = 0.01,
        limit: int = 10,
        rrf_k: int = 60,
    ) -> dict[str, Any]:
        q_norm = normalize_text(query) or ""
        q_tokens = _TOKEN_RE.findall(q_norm)
        q_ids = {m.group(0).lower().replace(" ", "") for m in _IDENTIFIER_RE.finditer(q_norm)}
        if not q_tokens:
            return {"query": query, "mode": mode, "insufficient_evidence": True, "hits": []}

        q_vec = self._embedder.embed(query)
        candidates: list[tuple[int, float, float]] = []
        for idx, ch in enumerate(self._chunks):
            if procedure_id and ch.procedure_id != procedure_id:
                continue
            if document_category and ch.document_category != document_category:
                continue
            if language_code and ch.language_code != language_code:
                continue
            bm = self._bm25(q_tokens, q_ids, idx)
            dn = cosine_sim(q_vec, self._vectors[idx])
            candidates.append((idx, bm, dn))

        if not candidates:
            return {"query": query, "mode": mode, "insufficient_evidence": True, "hits": []}

        bm_ranks = {
            c[0]: r + 1 for r, c in enumerate(sorted(candidates, key=lambda x: x[1], reverse=True))
        }
        dn_ranks = {
            c[0]: r + 1 for r, c in enumerate(sorted(candidates, key=lambda x: x[2], reverse=True))
        }

        hits: list[RankedChunkHit] = []
        for idx, bm, dn in candidates:
            ch = self._chunks[idx]
            rrf = round((1.0 / (rrf_k + bm_ranks[idx])) + (1.0 / (rrf_k + dn_ranks[idx])), 6)
            rr = self._rerank(q_tokens, q_ids, ch, rrf)
            if mode == "sparse":
                final = bm
            elif mode == "dense":
                final = dn
            elif mode == "hybrid":
                final = rrf
            else:
                final = rr
            if final < min_score_threshold:
                continue
            hits.append(
                RankedChunkHit(
                    chunk_id=ch.chunk_id,
                    document_id=ch.document_id,
                    procedure_id=ch.procedure_id,
                    document_category=ch.document_category,
                    section_heading=ch.section_heading,
                    structural_locator=ch.structural_locator,
                    page_number=ch.page_number,
                    snippet=ch.text_raw[:320],
                    bm25_score=round(bm, 4),
                    dense_score=round(dn, 4),
                    rrf_score=rrf,
                    rerank_score=rr,
                    final_score=round(final, 6),
                )
            )

        hits.sort(key=lambda h: h.final_score, reverse=True)
        top_hits = hits[:limit]
        return {
            "query": query,
            "mode": mode,
            "model_version": self._embedder.model_version,
            "insufficient_evidence": len(top_hits) == 0,
            "hits": [h.to_dict() for h in top_hits],
        }
