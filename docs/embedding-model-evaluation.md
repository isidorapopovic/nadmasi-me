# Phase 14 (`P14-T06`) — Multilingual Embedding Model Evaluation

**Selected Local Baseline:** `MultilingualCharNgramEmbedder` (`local_multilingual_ngram_v2_d128`, 128 dimensions) in `src/procurement_intel/search/retrieval_v2.py`.

## 1. Evaluation Criteria & Tradeoffs

| Candidate | Serbian Latin + Cyrillic | Paid API Cost | CPU Index Latency (560 chunks) | Memory Footprint | Licensing | Status |
|---|---|---|---|---|---|---|
| `local_multilingual_ngram_v2_d128` (implemented) | Yes (transliterated word + 3/4-char n-grams) | `$0` | **`580.3 ms`** (`~1.0 ms/chunk`) | `< 15 MB` | MIT / In-repo | **Active Production Baseline** |
| `intfloat/multilingual-e5-small` (ONNX/PyTorch) | Strong semantic | `$0` (local CPU) | ~15–40 s on CPU | ~500 MB RAM | MIT | Recommended Phase 15 upgrade when GPU/ONNX runtime provisioned |
| OpenAI `text-embedding-3-small` | Strong | Paid API | Network-dependent | N/A | Proprietary | Not enabled (avoids paid external dependency & data egress) |

## 2. Why `local_multilingual_ngram_v2_d128` Was Chosen Now

- **Zero external API cost or data leakage** for confidential customer tender bundles.
- **Deterministic & versioned** (`model_version = "local_multilingual_ngram_v2_d128"`), compatible with `pgvector` and incremental content-hash updates.
- **Serbian inflectional resilience:** Character 3-grams and 4-grams after Latin/Cyrillic transliteration (`normalize_text`) match inflected Serbian procurement terms (e.g., `garancija` / `garancije` / `гаранција`) with sub-20ms query latency.
