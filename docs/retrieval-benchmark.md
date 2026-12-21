# Phase 14 (`P14-T15`) — Retrieval & Extraction Benchmark Report

**Script:** `scripts/benchmark_phase14.py`  
**Raw Evidence:** `docs/evidence/P14-benchmark-results.json`  
**Corpus:** `135` real stored procurement documents (`35` TED Europa XML + `100` World Bank HTML) in `procurement_intel`.

## 1. Operational Latency & Coverage Measurements (10 Bilingual Queries)

| Retrieval Mode | Queries | Non-Empty Hits | Zero-Result Rate | Avg Latency (ms) | p95 Latency (ms) |
|---|---|---|---|---|---|
| `sparse` (BM25 + ID boost) | 10 | 10 | `0.000` | `15.92` | `20.22` |
| `dense` (`local_multilingual_ngram_v2_d128`) | 10 | 10 | `0.000` | `15.76` | `20.19` |
| `hybrid` (RRF) | 10 | 10 | `0.000` | `14.23` | `15.91` |
| `hybrid_rerank` (RRF + Pairwise Reranker) | 10 | 10 | `0.000` | `15.91` | `20.18` |

- **Semantic Chunking:** `560` chunks (avg `564.4` chars) vs `576` Phase 13 fixed chunks (avg `549.1` chars).
- **14-Category Requirement Extraction:** `158` structured requirements extracted (`14` numeric thresholds, `4` deadlines).
- **Embedding Model & License:** `local_multilingual_ngram_v2_d128` (`128` dimensions, `MIT (in-repo deterministic CPU-only)`).

## 1b. Resumable Processing, Unchanged Re-Embedding Guard & Peak Memory (`tracemalloc`)

Measured across all `135` stored real procurement documents (`docs/evidence/P14-benchmark-results.json`):

| Run | Docs Seen | Processed | Skipped Unchanged | Chunks | Embeddings Computed | Embeddings Reused | Peak Memory (MiB) |
|---|---|---|---|---|---|---|---|
| Pass 1 (Simulated Interrupt at 50 docs) | 50 | 50 | 0 | 250 | 249 | 1 | `2.263` |
| Pass 2 (Resume to 135 docs) | 135 | 85 | 50 | 560 | 303 | 257 | `4.979` |
| Pass 3 (Unchanged Re-Run) | 135 | **0** | **135** | 560 | **0** | **560** | `4.979` |

## 2. Accuracy Metrics Governance (Honest Status)

| Metric | Status |
|---|---|
| `Precision@K`, `Recall@K`, `MRR`, `nDCG` | **UNAVAILABLE (`BLOCKED_HUMAN_REVIEW`)** — `0/100` human-verified ground-truth answers |
| Requirement extraction precision/recall | **UNAVAILABLE (`BLOCKED_HUMAN_REVIEW`)** — no human-labeled requirement ground truth |
| Numerical threshold & deadline accuracy | **UNAVAILABLE (`BLOCKED_HUMAN_REVIEW`)** — unit-tested on deterministic cases only |

Per project constitution and Phase 14 rules, no accuracy percentages are derived from unverified AI-generated annotations, and `P9-T05` / `P9C-T03` remain `BLOCKED_HUMAN_REVIEW`.
