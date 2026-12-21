# Phase 15 (`P15-T08`, `P15-T09`) — Embedding Model & Vector Storage Comparison

**Implementation:** `src/procurement_intel/search/semantic_models.py`

## 1. Verified Model Catalog (Strict Separation of Baselines vs Pretrained Transformers)

| Model ID | Family | Dims | License | Disk Size | Est. CPU RAM | Prefix Required | Local Runtime Status |
|---|---|---|---|---|---|---|---|
| `local_multilingual_ngram_v2_d128` | `DETERMINISTIC_NGRAM_BASELINE` (NOT a pretrained LM) | 128 | MIT | 0 MB | ~15 MB | No | **Active Baseline (Verified)** |
| `intfloat/multilingual-e5-small` | `PRETRAINED_TRANSFORMER` | 384 | MIT | ~470 MB | ~750 MB | `query: ` / `passage: ` | `UNAVAILABLE_OPTIONAL_DEP` (`sentence_transformers` not installed) |
| `intfloat/multilingual-e5-base` | `PRETRAINED_TRANSFORMER` | 768 | MIT | ~1,110 MB | ~1,500 MB | `query: ` / `passage: ` | `UNAVAILABLE_OPTIONAL_DEP` |
| `BAAI/bge-m3` | `PRETRAINED_TRANSFORMER` | 1024 | MIT | ~2,270 MB | ~3,200 MB | No | `UNAVAILABLE_OPTIONAL_DEP` |

## 2. Vector Storage & `pgvector` Evaluation (`P15-T09`)

- **Live PostgreSQL `16.14` (`postgres:16-alpine`):** `pgvector_installed: false`, `pgvector_available: false`. Switching container image to `pgvector/pgvector:pg16` is required for native DB vector indexes.
- **Exact Vector Search Benchmark (`VectorModelStore` on `560` real chunks, 128-dim):**
  - Build time: `569.52 ms` | Storage footprint: **`315.0 KiB`**
  - Exact cosine search latency: **`p50 = 7.20 ms`**, **`p95 = 12.44 ms`**, **`p99 = 14.25 ms`**
  - **Architectural conclusion:** Exact search is `< 15 ms` at current corpus scale; ANN (HNSW/IVFFlat) is unnecessary until corpus exceeds ~50,000 chunks. `VectorModelStore` enforces strict model/dimension isolation and rejects incompatible vector dimensions.
