# Phase 15B (`P15B-T04`) — Real Corpus Embedding Coverage Report

**Artifact:** `docs/evidence/p15b_e5_small_embeddings.json`  
**Model:** `intfloat/multilingual-e5-small` (`384` dims, `MIT`)

| Metric | Measured Value |
|---|---|
| Active real procurement documents | **135** (`35` TED XML + `100` World Bank HTML) |
| Active semantic chunks embedded | **560 / 560 (`100.0%` coverage)** |
| Unique SHA-256 chunk vectors stored | **552** (`8` identical boilerplate chunks deduplicated by checksum) |
| CPU batch generation elapsed time (`batch_size=32`) | `216,061.16 ms` (`~3.6 min`) |
| CPU throughput | **`2.59 chunks/sec`** |
| Vector store estimated storage (`VectorModelStore`, 384d) | **`875.0 KiB`** |
| Separate from deterministic baseline (`local_multilingual_ngram_v2_d128`) | Yes (distinct `model_id`, `dimensions`, and cache file; zero mixing) |
