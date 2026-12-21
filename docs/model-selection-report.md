# Phase 15 (`P15-T20`) — Model Selection Report

**Selected Current Production Baseline:** `HybridRetrieverV2` (`mode="hybrid_rerank"`, `local_multilingual_ngram_v2_d128`, 128-dim MIT CPU-only, deterministic pairwise reranker) + `answer_grounded_v2` (`DETERMINISTIC_EXTRACTIVE_ONLY`).

## Justification (Evidence-Based, Zero Hype)
1. **Zero external API cost & zero data egress** for confidential customer tender bundles.
2. **Low resource footprint:** `126.27 MiB` process RSS, `315.0 KiB` vector storage (`560` chunks), `7.20 ms` p50 exact cosine search, `0` re-embedded chunks on unchanged re-runs.
3. **Why NOT switching to a pretrained transformer or cross-encoder yet:**
   - Optional packages (`sentence_transformers`, `fastembed`) are not installed in the current local CPU runtime (`EXP-D`, `EXP-E`, `EXP-G` logged as `SKIPPED_OPTIONAL_DEPENDENCY`).
   - More importantly, **`0/100` human-verified ground-truth relevance labels exist** (`BLOCKED_HUMAN_REVIEW`), so declaring a heavier pretrained model superior without measured relevance gains would violate Phase 15 governance.
4. **Upgrade Path:** Once human annotators verify `phase15_dataset_v1.json` (`dev`/`val`), install `fastembed` or `sentence-transformers`, run `EXP-D`/`EXP-E` (`intfloat/multilingual-e5-small`, MIT, 384d) and `EXP-G` (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, Apache-2.0) on `val`, and promote only if `nDCG@10` / `MRR` gains justify the ~750 MB RAM & CPU latency overhead.
