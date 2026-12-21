# Phase 15B (`P15B-T07`) — Learned Cross-Encoder Runtime Report

**Model Executed:** `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (Apache-2.0 license, CPU-only via `sentence-transformers==6.3.0`)  
**Raw Evidence:** `docs/evidence/P15B-ml-summary.json`, `docs/evidence/P15B-experiment-registry.csv`

| Metric | Measured Value |
|---|---|
| Model ID & License | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (`Apache-2.0`) |
| Cold load time (incl. initial HF download) | `80,673.60 ms` |
| Process RSS before -> after load | `629.76 MiB` -> **`1,579.50 MiB`** (`+949.74 MiB`) |
| `EXP-G` batch reranking latency (top-10 passages, 20 `dev+val` queries) | **`p50 = 653.51 ms`**, **`p95 = 712.12 ms`**, `avg = 640.25 ms` |
| Relevance improvement over deterministic reranker | **`UNAVAILABLE — BLOCKED_HUMAN_REVIEW`** (`0` verified labels) |

**Operational Decision:** Keep `PretrainedCrossEncoderReranker` **configurable and optional**. Because CPU latency is `~653 ms/query` and total RSS reaches `1.58 GiB` alongside `e5-small`, the deterministic reranker remains the default until human-verified `val` metrics prove a justified `nDCG@10` gain.
