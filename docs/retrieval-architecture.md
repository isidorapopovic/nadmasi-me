# Phase 14 (`P14-T07`, `P14-T08`) — Hybrid Retrieval & Reranking Architecture

**Implementation:** `HybridRetrieverV2` in `src/procurement_intel/search/retrieval_v2.py`

## 1. Four-Stage Retrieval Pipeline

1. **Sparse Retrieval (`mode="sparse"`):** BM25 (`k1=1.5`, `b=0.75`) over Serbian Latin/Cyrillic normalized text plus `+1.5` exact-identifier boost for 8-digit CPV codes, 9-digit PIBs, ISO standards (`ISO 9001`/`27001`), dates (`DD.MM.YYYY`), and currency codes (`EUR`, `USD`, `RSD`).
2. **Dense Retrieval (`mode="dense"`):** Cosine similarity over 128-dim `local_multilingual_ngram_v2_d128` vectors.
3. **Hybrid Fusion (`mode="hybrid"`):** Reciprocal Rank Fusion (`1 / (60 + rank_bm25) + 1 / (60 + rank_dense)`).
4. **Deterministic Pairwise Reranking (`mode="hybrid_rerank"`):** Combines RRF score with section heading overlap (`+0.3`), unique query-token body coverage (`+0.6`), and exact identifier match bonus (`+0.25`).

## 2. Metadata Filtering & Abstention Threshold

- Supports filtering by `procedure_id`, `document_category`, and `language_code`.
- Enforces `min_score_threshold`: returns `insufficient_evidence: true` and `hits: []` when no chunk clears the relevance floor.
