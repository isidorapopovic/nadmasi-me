# Phase 15 (`P15-T07`, `P15-T11`, `P15-T12`) — Retrieval Experiment Results

**Runner:** `scripts/run_phase15_experiments.py`  
**Registry Artifacts:** `docs/evidence/P15-experiment-registry.json`, `docs/evidence/P15-experiment-registry.csv`  
**Dataset Split Evaluated:** `phase15-v1.0.0 (dev+val)` (`30` queries; `frozen_test` untouched)

## 1. Operational Experiment Matrix (A – J)

> **Governance Notice:** `result_availability_rate` measures non-empty retrieval output ONLY and is NEVER equivalent to retrieval relevance (`Precision@K`, `Recall@K`, `MRR`, `nDCG`). All human ground-truth relevance metrics are **`BLOCKED_HUMAN_REVIEW`** (`0` verified labels).

| Exp ID | Configuration | Status | Result Availability | Zero-Result Rate | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|---|---|---|---|
| `EXP-A-BM25` | BM25 sparse + exact ID boost | COMPLETED | `1.0000` | `0.0000` | `107.91` | `133.51` | `135.10` |
| `EXP-B-NGRAM` | Char n-gram baseline (`local_multilingual_ngram_v2_d128`) | COMPLETED | `1.0000` | `0.0000` | `105.50` | `154.24` | `163.52` |
| `EXP-C-HYBRID-RRF` | Deterministic Hybrid RRF (`k=60`) | COMPLETED | `1.0000` | `0.0000` | `132.40` | `195.64` | `195.97` |
| `EXP-D-PRETRAINED-E5-SMALL` | `intfloat/multilingual-e5-small` (384d) | `SKIPPED_OPTIONAL_DEPENDENCY` | N/A | N/A | N/A | N/A | N/A |
| `EXP-E-BM25-PLUS-E5-SMALL` | BM25 + `intfloat/multilingual-e5-small` | `SKIPPED_OPTIONAL_DEPENDENCY` | N/A | N/A | N/A | N/A | N/A |
| `EXP-F-HYBRID-DET-RERANK` | Hybrid RRF + Deterministic Heuristic Reranker | COMPLETED | `1.0000` | `0.0000` | `187.65` | `312.24` | `324.17` |
| `EXP-G-HYBRID-CROSS-ENCODER` | Hybrid + `mmarco-mMiniLMv2` Cross-Encoder | `SKIPPED_OPTIONAL_DEPENDENCY` | N/A | N/A | N/A | N/A | N/A |
| `EXP-H-FIXED-CHUNKS` | Phase 13 Fixed Chunking (`576` chunks) | COMPLETED | `1.0000` | `0.0000` | `98.37` | `220.16` | `266.09` |
| `EXP-I-NORMALIZED-Q` | Pre-normalized/transliterated Serbian queries | COMPLETED | `1.0000` | `0.0000` | `72.39` | `114.42` | `117.55` |
| `EXP-J-MULTI-QUERY` | Dual original + normalized query retrieval | COMPLETED | `1.0000` | `0.0000` | `145.70` | `200.61` | `217.19` |
