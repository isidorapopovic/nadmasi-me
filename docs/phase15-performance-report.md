# Phase 15 (`P15-T19`) — Performance & Resource Benchmark Report

**Environment:** Windows local CPU, Python `3.13.3`, `135` stored real documents (`560` semantic chunks / `576` fixed chunks)  
**Raw Evidence:** `docs/evidence/P15-experiment-summary.json`, `docs/evidence/P15-experiment-registry.csv`

## 1. Memory, Storage & Cold-Start vs Warm-Run Measurements

| Metric | Measured Value |
|---|---|
| Process RSS (`psutil`) | **`126.27 MiB`** |
| Cold-start `HybridRetrieverV2` index build (under `tracemalloc`) | `7,338.05 ms` (standalone warm build: `580.3 ms`) |
| Cold-start peak Python allocation (`tracemalloc`) | **`6.169 MiB`** |
| Incremental 3-pass resumable peak Python allocation | **`4.979 MiB`** (`0` re-embeds on Pass 3) |
| `VectorModelStore` exact index build (`560` x 128d) | `569.52 ms` |
| `VectorModelStore` estimated storage footprint | **`315.0 KiB`** |
| `VectorModelStore` exact cosine query latency (`30` queries) | **`p50 = 7.20 ms`**, **`p95 = 12.44 ms`**, **`p99 = 14.25 ms`** |

## 2. Query Latency Comparison (`30` `dev+val` Queries, under `tracemalloc`)

| Experiment | p50 (ms) | p95 (ms) | p99 (ms) | Avg (ms) |
|---|---|---|---|---|
| `EXP-A-BM25` | `107.91` | `133.51` | `135.10` | `111.76` |
| `EXP-B-NGRAM` | `105.50` | `154.24` | `163.52` | `109.88` |
| `EXP-C-HYBRID-RRF` | `132.40` | `195.64` | `195.97` | `133.44` |
| `EXP-F-HYBRID-DET-RERANK` | `187.65` | `312.24` | `324.17` | `184.38` |
| `EXP-H-FIXED-CHUNKS` | `98.37` | `220.16` | `266.09` | `120.68` |
| `EXP-I-NORMALIZED-Q` | `72.39` | `114.42` | `117.55` | `78.11` |
| `EXP-J-MULTI-QUERY` | `145.70` | `200.61` | `217.19` | `152.90` |
