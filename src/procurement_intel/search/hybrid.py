"""Phase 009b — Serbian Latin/Cyrillic normalization, incremental chunking & hybrid RRF search.

Supports:
- Configurable embedding providers (default: deterministic CPU-only multilingual char-trigram
  dense projection requiring zero paid APIs or external GPU).
- Incremental chunk indexing (skips unchanged SHA-256 chunks).
- Hybrid retrieval: lexical full-text scoring + cosine vector similarity + Reciprocal Rank Fusion
  (RRF), with structured metadata filters and graceful fallback if dense embeddings are unavailable.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Tender, TenderDocument
from procurement_intel.db.models.intelligence import DocumentChunk
from procurement_intel.pipeline.loader import normalize_text as _normalize_text


def normalize_serbian_text(text: str) -> str:
    return _normalize_text(text) or ""

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class EmbeddingProvider(Protocol):
    model_version: str
    dimensions: int

    def embed(self, text: str) -> list[float]: ...


class LocalTrigramEmbeddingProvider:
    """Deterministic CPU-only Serbian/multilingual character-trigram embedding provider."""

    def __init__(self, dimensions: int = 64) -> None:
        self.model_version = f"local_sr_trigram_v1_d{dimensions}"
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        norm = normalize_serbian_text(text)
        vec = [0.0] * self.dimensions
        if not norm:
            return vec
        padded = f" {norm} "
        for i in range(max(0, len(padded) - 2)):
            tri = padded[i : i + 3]
            digest = hashlib.blake2b(tri.encode("utf-8"), digest_size=4).digest()
            val = int.from_bytes(digest, "big")
            idx = val % self.dimensions
            sign = 1.0 if (val & 1) == 0 else -1.0
            vec[idx] += sign
        norm_sq = math.sqrt(sum(v * v for v in vec))
        if norm_sq > 0:
            vec = [round(v / norm_sq, 6) for v in vec]
        return vec


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def split_text_chunks(
    text: str, *, chunk_size: int = 600, overlap: int = 100
) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    if len(clean) <= chunk_size:
        return [clean]
    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(clean):
        chunks.append(clean[start : start + chunk_size].strip())
        if start + chunk_size >= len(clean):
            break
        start += step
    return chunks


def index_document_chunks(
    session: Session,
    *,
    document_id: UUID,
    text: str,
    page_number: int | None = None,
    sheet_name: str | None = None,
    document_version_id: UUID | None = None,
    provider: EmbeddingProvider | None = None,
    strategy: str = "fixed_overlap_v1",
) -> dict[str, int]:
    """Incrementally chunk and embed document text; skips unchanged content hashes."""
    embedder = provider or LocalTrigramEmbeddingProvider()
    pieces = split_text_chunks(text)
    inserted = skipped = updated = 0

    for idx, piece in enumerate(pieces):
        sha = hashlib.sha256(piece.encode("utf-8")).hexdigest()
        existing = session.scalar(
            select(DocumentChunk).where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.chunk_index == idx,
                DocumentChunk.chunking_strategy == strategy,
            )
        )
        if existing is not None and existing.content_sha256 == sha and existing.embedding_model_version == embedder.model_version:
            skipped += 1
            continue

        norm = normalize_serbian_text(piece)
        vec = embedder.embed(piece)
        if existing is None:
            session.add(
                DocumentChunk(
                    document_id=document_id,
                    document_version_id=document_version_id,
                    chunk_index=idx,
                    chunk_text=piece,
                    chunk_normalized=norm,
                    page_number=page_number,
                    sheet_name=sheet_name,
                    chunking_strategy=strategy,
                    embedding_model_version=embedder.model_version,
                    embedding_dimensions=embedder.dimensions,
                    embedding_vector_json=vec,
                    language_code="sr",
                    content_sha256=sha,
                    indexed_at_utc=datetime.now(UTC),
                )
            )
            inserted += 1
        else:
            existing.chunk_text = piece
            existing.chunk_normalized = norm
            existing.page_number = page_number
            existing.sheet_name = sheet_name
            existing.embedding_model_version = embedder.model_version
            existing.embedding_dimensions = embedder.dimensions
            existing.embedding_vector_json = vec
            existing.content_sha256 = sha
            existing.indexed_at_utc = datetime.now(UTC)
            updated += 1
    session.flush()
    return {"inserted": inserted, "updated": updated, "skipped": skipped}


@dataclass(frozen=True)
class HybridSearchHit:
    chunk_id: str
    document_id: str
    tender_id: str | None
    tender_title: str | None
    page_number: int | None
    sheet_name: str | None
    source_url: str | None
    snippet: str
    lexical_score: float
    semantic_score: float
    rrf_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _lexical_score(query_tokens: list[str], doc_norm: str) -> float:
    if not query_tokens or not doc_norm:
        return 0.0
    doc_tokens = _TOKEN_RE.findall(doc_norm)
    if not doc_tokens:
        return 0.0
    hits = sum(1 for qt in query_tokens if qt in doc_norm)
    exact_token_hits = sum(1 for qt in query_tokens if qt in doc_tokens)
    return round((hits * 0.5 + exact_token_hits * 0.5) / len(query_tokens), 6)


def hybrid_search_documents(
    session: Session,
    *,
    query: str,
    mode: str = "hybrid",  # "lexical" | "semantic" | "hybrid"
    cpv_prefix: str | None = None,
    status: str | None = None,
    currency: str | None = None,
    buyer_id: UUID | None = None,
    published_from: date | None = None,
    published_to: date | None = None,
    value_min: Decimal | None = None,
    value_max: Decimal | None = None,
    limit: int = 20,
    rrf_k: int = 60,
    provider: EmbeddingProvider | None = None,
) -> list[HybridSearchHit]:
    """Execute lexical, semantic, or RRF hybrid search across indexed document chunks."""
    q_norm = normalize_serbian_text(query)
    q_tokens = _TOKEN_RE.findall(q_norm)
    if not q_norm:
        return []

    embedder = provider or LocalTrigramEmbeddingProvider()
    q_vec: list[float] | None = None
    if mode in {"semantic", "hybrid"}:
        try:
            q_vec = embedder.embed(query)
        except Exception:
            q_vec = None  # Graceful fallback to lexical when embedding provider fails

    stmt = (
        select(DocumentChunk, TenderDocument, Tender)
        .join(TenderDocument, DocumentChunk.document_id == TenderDocument.id)
        .outerjoin(Tender, TenderDocument.tender_id == Tender.id)
    )
    if cpv_prefix:
        stmt = stmt.where(Tender.primary_cpv_code.like(f"{cpv_prefix}%"))
    if status:
        stmt = stmt.where(Tender.status_code == status)
    if currency:
        stmt = stmt.where(Tender.currency == currency)
    if buyer_id:
        stmt = stmt.where(Tender.contracting_authority_id == buyer_id)
    if published_from:
        stmt = stmt.where(Tender.published_date_local >= published_from)
    if published_to:
        stmt = stmt.where(Tender.published_date_local <= published_to)
    if value_min is not None:
        stmt = stmt.where(Tender.estimated_value >= value_min)
    if value_max is not None:
        stmt = stmt.where(Tender.estimated_value <= value_max)

    rows = list(session.execute(stmt).all())
    if not rows:
        return []

    scored: list[tuple[DocumentChunk, TenderDocument, Tender | None, float, float]] = []
    for chunk, doc, tender in rows:
        lex = _lexical_score(q_tokens, chunk.chunk_normalized)
        sem = (
            cosine_similarity(q_vec, chunk.embedding_vector_json)
            if (q_vec is not None and chunk.embedding_vector_json)
            else 0.0
        )
        if mode == "lexical" and lex <= 0.0:
            continue
        if mode == "semantic" and sem <= 0.0:
            continue
        if mode == "hybrid" and lex <= 0.0 and sem <= 0.05:
            continue
        scored.append((chunk, doc, tender, lex, sem))

    if not scored:
        return []

    # Compute RRF ranks
    lex_ranked = sorted(range(len(scored)), key=lambda i: scored[i][3], reverse=True)
    sem_ranked = sorted(range(len(scored)), key=lambda i: scored[i][4], reverse=True)
    lex_rank_map = {idx: r + 1 for r, idx in enumerate(lex_ranked)}
    sem_rank_map = {idx: r + 1 for r, idx in enumerate(sem_ranked)}

    results: list[HybridSearchHit] = []
    for i, (chunk, doc, tender, lex, sem) in enumerate(scored):
        if mode == "lexical":
            rrf = lex
        elif mode == "semantic":
            rrf = sem
        else:
            rrf = (1.0 / (rrf_k + lex_rank_map[i])) + (
                (1.0 / (rrf_k + sem_rank_map[i])) if q_vec is not None else 0.0
            )
        results.append(
            HybridSearchHit(
                chunk_id=str(chunk.id),
                document_id=str(doc.id),
                tender_id=str(tender.id) if tender else None,
                tender_title=tender.title_raw if tender else None,
                page_number=chunk.page_number,
                sheet_name=chunk.sheet_name,
                source_url=doc.source_url,
                snippet=chunk.chunk_text[:280],
                lexical_score=round(lex, 4),
                semantic_score=round(sem, 4),
                rrf_score=round(rrf, 6),
            )
        )

    results.sort(key=lambda h: h.rrf_score, reverse=True)
    return results[:limit]
