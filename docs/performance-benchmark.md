# Phase 12 — Measured Performance Benchmark (`P12-T08`)

**Date:** 2026-12-21  
**Environment:** Local Windows host, live PostgreSQL `16.14` (`procurement-intel-postgres`), FastAPI TestClient (`n = 25` requests per endpoint, rate limiter disabled for pure latency measurement).

| Endpoint / Operation | Samples (`n`) | p50 (ms) | p95 (ms) | p99 (ms) |
|----------------------|--------------|----------|----------|----------|
| `GET /api/v1/health` | 25 | `25.31` | `36.49` | `36.67` |
| `GET /api/v1/tenders?page_size=25` | 25 | `36.75` | `56.12` | `79.10` |
| `GET /api/v1/analytics/overview` | 25 | `49.37` | `100.72` | `211.07` |
| `GET /api/v1/sources/live-metrics` | 25 | `70.97` | `117.91` | `121.45` |
| `GET /api/v1/intelligence/competition` | 25 | `35.63` | `54.90` | `60.65` |
| `POST /api/v1/commercial/assess-document` (~6 KB text) | 25 | `43.05` | `62.19` | `73.83` |
| `POST /api/v1/commercial/ask-document` (~6 KB text) | 25 | `21.09` | `25.69` | `31.97` |
| **10 Concurrent Document Assessments** (`ThreadPoolExecutor`, 10 workers) | 10 parallel | **Total wall time: `233.92 ms`** (~23.4 ms/doc) | — | — |

### Caveats (Honest Disclosure)
- Measurements were taken on the current baseline DB (`100` live procedures) and text-based tender documents (`~6 KB`). Large scanned PDFs (50–200 pages with Tesseract OCR) and multi-million-row procurement tables have **not** yet been load-tested and will require background worker execution for OCR.
