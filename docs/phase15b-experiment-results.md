# Phase 15B (`P15B-T08`, `P15B-T09`) — Previously Skipped Experiments (`EXP-D`, `EXP-E`, `EXP-G`) Results

**Runner:** `scripts/run_phase15b_ml_pipeline.py`  
**Registry Artifacts:** `docs/evidence/P15B-experiment-registry.json`, `docs/evidence/P15B-experiment-registry.csv`  
**Split Evaluated:** `phase15-v1.0.0 (dev+val)` (`20` queries; `frozen_test` untouched)

## 1. Executed Pretrained Experiments (`EXP-D`, `EXP-E`, `EXP-G`)

> **Governance Rule:** `result_availability_rate` measures non-empty retrieval output ONLY — NEVER retrieval relevance. All human relevance metrics (`Precision@K`, `Recall@K`, `MRR`, `nDCG`) remain **`BLOCKED_HUMAN_REVIEW`** (`0` verified labels).

| Exp ID | Model / Pipeline | Status | Result Availability | Zero-Result Rate | p50 (ms) | p95 (ms) | Avg (ms) | Process RSS (MiB) |
|---|---|---|---|---|---|---|---|---|
| `EXP-D-PRETRAINED-E5-SMALL` | `intfloat/multilingual-e5-small` (384d exact cosine) | **COMPLETED** | `1.0000` | `0.0000` | **`50.85`** | **`65.71`** | `59.88` | `1,579.50` |
| `EXP-E-BM25-PLUS-E5-SMALL` | BM25 sparse + `intfloat/multilingual-e5-small` RRF | **COMPLETED** | `1.0000` | `0.0000` | **`83.78`** | **`130.78`** | `91.72` | `1,579.50` |
| `EXP-G-HYBRID-CROSS-ENCODER` | BM25 + E5 + `mmarco-mMiniLMv2` Cross-Encoder (top-10) | **COMPLETED** | `1.0000` | `0.0000` | **`653.51`** | **`712.12`** | `640.25` | `1,579.50` |

## 2. Cold-Start vs Warm-Run Resource Summary

- `intfloat/multilingual-e5-small`: Cold load `105.45 s` (first HF download), RSS `103.98` -> `1,267.60 MiB`, corpus embedding `2.59 chunks/sec` (`560` chunks in `216.06 s`), vector storage `875.0 KiB`, warm query `50.85 ms` p50.
- `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`: Cold load `80.67 s` (first HF download), RSS `629.76` -> `1,579.50 MiB`, warm top-10 rerank `653.51 ms` p50.
