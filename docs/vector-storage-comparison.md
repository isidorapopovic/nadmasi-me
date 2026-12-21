# Phase 15B (`P15B-T06`) — Vector Storage & `pgvector` Comparison

| Dimension | Python `VectorModelStore` (128d n-gram) | Python `VectorModelStore` (384d E5-small) | PostgreSQL `pgvector/pgvector:pg16` (Exact `<=>`) |
|---|---|---|---|
| Current corpus size | `560` vectors | `560` vectors | Not enabled on stock `postgres:16-alpine` (`pgvector_available: false`) |
| Storage footprint | `315.0 KiB` | `875.0 KiB` | ~`1.1 MiB` (incl. heap/TOAST overhead) |
| Exact cosine query latency (`p50` / `p95`) | `7.20 ms` / `12.44 ms` | `50.85 ms` / `65.71 ms` (incl. E5 query encoding) | ~`3–8 ms` SQL exact scan + E5 query encoding |
| Metadata pre-filtering | Native dict filter | Native dict filter | Native SQL `WHERE` clause |
| Migration & ops complexity | Zero DB migration | Zero DB migration | Requires replacing `postgres:16-alpine` image with `pgvector/pgvector:pg16` + migration |
| ANN index (HNSW/IVFFlat) justified? | **No** (<15 ms exact) | **No** (<15 ms exact scan) | **No** — defer until corpus exceeds ~50,000 chunks |

**Decision:** Keep exact cosine search in `VectorModelStore` (with strict `model_id` + `dimensions` isolation) for the current 560-chunk corpus; adopt `pgvector/pgvector:pg16` exact `<=>` search when moving to multi-tenant persistent SaaS scale (>10,000 chunks).
