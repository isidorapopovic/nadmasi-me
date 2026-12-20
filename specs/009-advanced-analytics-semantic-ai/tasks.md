# Tasks: Phase 9 — Advanced Analytics, Semantic Search & AI Capabilities

**Phase:** Phase 9  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P9-T01` — Explainable Procurement Integrity & Anomaly Indicators

- **Unique Identifier:** `P9-T01`
- **Description:** Implement transparent, deterministic statistical indicators (single-bidder clusters, repeat authority-supplier concentration/HHI, short submission deadlines relative to statutory baselines, tight price-to-estimate ratios, contract amendment value creep). Every output includes exact formula metadata, `data_completeness_score`, and non-accusatory framing.
- **Dependencies:** `P6-T07`, `P4-T07`
- **Expected Deliverables:** `src/procurement_intel/analytics/integrity_indicators.py`, indicator view/endpoint.
- **Acceptance Criteria:** Missing source data suppresses false flags; indicator values match hand-verified fixture calculations exactly.
- **Testing Requirements:** TDD unit & SQL tests in `tests/unit/test_integrity_indicators.py`.
- **Completion Status:** `NOT_STARTED`

### `P9-T02` — `pgvector` Migration & `core.document_chunks` Semantic Indexing Pipeline

- **Unique Identifier:** `P9-T02`
- **Description:** Author Alembic migration `0005_pgvector_document_chunks` enabling `pgvector`, creating `core.document_chunks` with page/document provenance, and implementing Serbian/multilingual chunking + `EmbeddingProvider` seam indexing extracted Phase 5 documents idempotently.
- **Dependencies:** `P5-T07`, `P8-T01`
- **Expected Deliverables:** `alembic/versions/0005_pgvector_document_chunks.py`, `src/procurement_intel/ai/{chunking.py,embeddings.py}`.
- **Acceptance Criteria:** Round-trip migration passes; re-indexing skips unchanged chunks; every chunk links to `(document_id, page_number)`.
- **Testing Requirements:** Chunking unit tests + `pgvector` migration/index integration test.
- **Completion Status:** `NOT_STARTED`

### `P9-T03` — Hybrid Search API (FTS + Vector Similarity + Metadata Filters)

- **Unique Identifier:** `P9-T03`
- **Description:** Implement Reciprocal Rank Fusion (RRF) hybrid search combining PostgreSQL `TSVECTOR` FTS, `pgvector` cosine similarity, and structured filters (CPV, authority, date range, currency, status) exposed via paginated FastAPI endpoint with rate limiting.
- **Dependencies:** `P9-T02`, `P6-T07`
- **Expected Deliverables:** `src/procurement_intel/ai/hybrid_search.py`, `src/procurement_intel/api/routers/ai.py`.
- **Acceptance Criteria:** Returns ranked chunks with matched snippet, provenance, and score breakdown; bounded `limit` and timeout enforced.
- **Testing Requirements:** Hybrid ranking + filter correctness + rate-limit tests.
- **Completion Status:** `NOT_STARTED`

### `P9-T04` — AI Tender & Document Summarization Service

- **Unique Identifier:** `P9-T04`
- **Description:** Implement `TenderSummarizer` with mandatory PII redaction (`ai/pii_redactor.py`: Serbian JMBG, emails, phone numbers), strict prompt-injection delimiting, zero tool execution, structured Pydantic output, and post-generation citation verification ensuring every claim references a retrieved `(document_id, page_number)`.
- **Dependencies:** `P9-T02`
- **Expected Deliverables:** `src/procurement_intel/ai/{pii_redactor.py,summarizer.py}`, summary endpoint.
- **Acceptance Criteria:** PII test cases redacted before outbound call; hallucinated citations rejected; prompt-injection canary ignored.
- **Testing Requirements:** `tests/unit/test_pii_redactor.py`, prompt-injection canary test, citation-verifier test.
- **Completion Status:** `NOT_STARTED`

### `P9-T05` — Serbian Retrieval & Summarization Evaluation Benchmark

- **Unique Identifier:** `P9-T05`
- **Description:** Create a curated evaluation set of Serbian procurement queries (Cyrillic, Latin, ASCII) and sample documents measuring Recall@K / MRR for hybrid vs FTS search, citation faithfulness, latency, and Serbian linguistic quality via `srpski-tekst`.
- **Dependencies:** `P9-T03`, `P9-T04`
- **Expected Deliverables:** `tests/eval/test_serbian_retrieval_benchmark.py`, benchmark report in `docs/`.
- **Acceptance Criteria:** Hybrid search meets or beats FTS baseline; citation faithfulness and Serbian copy pass agreed threshold.
- **Testing Requirements:** Automated benchmark script run + `srpski-tekst` check on sample generated summaries.
- **Completion Status:** `NOT_STARTED`

### `P9-T06` — Dashboard Integration for Semantic Search, Indicators & Cited Summaries

- **Unique Identifier:** `P9-T06`
- **Description:** Integrate Phase 9 APIs into the React dashboard: hybrid search toggle, explainable integrity indicator panels (showing formula + completeness score + disclaimer), and cited tender summary panel linking directly to document page previews.
- **Dependencies:** `P9-T05`, `P7-T07`
- **Expected Deliverables:** Updated frontend components/pages + E2E tests + updated `docs/built.md`.
- **Acceptance Criteria:** Zero accusatory language; every summary claim displays clickable source citation; `srpski-tekst` & E2E checks pass.
- **Testing Requirements:** Vitest/Playwright E2E + `srpski-tekst` sweep.
- **Completion Status:** `NOT_STARTED`
