# Phase 15 (`P15-T10`) — Reranking Model Comparison

**Strict Terminology Rule:** Deterministic heuristic reranking in `HybridRetrieverV2._rerank` is NEVER described as cross-encoder neural inference.

| Reranker | Type | License | Disk / CPU RAM | Measured Latency (30 `dev+val` queries) | Relevance Status |
|---|---|---|---|---|---|
| `HybridRetrieverV2._rerank` (Active) | Deterministic heuristic (RRF + heading overlap + token coverage + ID match) | MIT (in-repo) | 0 MB / <15 MB | `p50 = 187.65 ms`, `p95 = 312.24 ms` (under `tracemalloc`) | Operational only (`BLOCKED_HUMAN_REVIEW`) |
| `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | `PRETRAINED_CROSS_ENCODER` | Apache-2.0 | ~470 MB / ~700 MB | `SKIPPED_OPTIONAL_DEPENDENCY` | Not installed locally |
| `BAAI/bge-reranker-v2-m3` | `PRETRAINED_CROSS_ENCODER` | MIT | ~2,270 MB / ~3,200 MB | `SKIPPED_OPTIONAL_DEPENDENCY` | Not installed locally |

**Recommendation:** Keep learned cross-encoder reranking optional until (a) human-verified relevance labels exist and (b) `sentence-transformers` / `onnxruntime` CPU latency justifies the resource cost over deterministic reranking.
