# Tasks: 009b — Hybrid Search & Amendment Notifications

### `P9B-T01` — Amendment Diff & Notification Generator
- **Status:** `NOT_STARTED` | **Depends on:** Phase 3 (`core.tender_versions`)
- **Deliverables:** `src/procurement_intel/alerts/amendments.py` + unit/integration tests.

### `P9B-T02` — PostgreSQL `TSVECTOR` FTS + `pgvector` Chunk Migration
- **Status:** `NOT_STARTED` | **Depends on:** Phase 5 + live PG16 `pgvector` image
- **Deliverables:** Alembic migration + chunking pipeline preserving `page_number`/`sheet_name`.

### `P9B-T03` — Hybrid RRF Search Endpoint & Serbian Retrieval Benchmark
- **Status:** `NOT_STARTED` | **Depends on:** `P9B-T02`
- **Deliverables:** Search API + `tests/eval/test_hybrid_retrieval.py` (`Recall@10`, `MRR`).
