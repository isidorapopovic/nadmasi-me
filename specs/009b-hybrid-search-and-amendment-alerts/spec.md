# Feature Specification: 009b — Hybrid Search & Amendment Notifications

**Spec ID:** `009b-hybrid-search-and-amendment-alerts`  
**Wave:** Wave 1 (`Amendment alerts`) + Wave 2 (`Hybrid FTS + pgvector`)  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  

## 1. Objective
Deliver (a) deterministic amendment/version-change notifications built on `core.tender_versions`, and (b) hybrid document & tender search combining PostgreSQL `TSVECTOR` (GIN) full-text search with `pgvector` multilingual semantic similarity via Reciprocal Rank Fusion (RRF).

## 2. Requirements
- **FR-001:** Watchlist subscriptions track tenders, CPV prefixes, or buyers and emit structured diff alerts whenever `core.tender_versions` records a status, deadline, or value change.
- **FR-002:** Hybrid search combines structured filters (CPV, buyer, date, status, currency), `TSVECTOR` FTS, and `pgvector` cosine similarity without external vector clusters.
- **FR-003:** Every search hit returns `(tender_id, document_id, page_number | sheet_name, source_url, snippet)`.

## 3. Evaluation Requirements
- Curated benchmark of ≥ 50 Serbian queries (Cyrillic, Latin with/without diacritics).
- Hybrid `Recall@10` and `MRR` must meet or exceed FTS-only baseline before shipping semantic layer.
