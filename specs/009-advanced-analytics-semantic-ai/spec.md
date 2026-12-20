# Feature Specification: Phase 9 — Advanced Analytics, Semantic Search & AI Capabilities

**Spec ID:** `009-advanced-analytics-semantic-ai`  
**Phase:** Phase 9 (Post-Core Extension)  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Layer explainable procurement integrity indicators, multilingual Serbian semantic/hybrid document search (`pgvector`), and citation-grounded AI tender summarization on top of the validated Phase 1–8 data foundation — while maintaining strict privacy (ZZPL PII redaction), prompt-injection defense, and transparent non-accusatory statistical labeling.

## 2. Scope

### In Scope
- Explainable procurement integrity & anomaly analytics (single-bidder clusters, repeat authority-supplier concentration, short submission windows, price-vs-estimate clustering, contract amendment value creep) (`P9-T01`).
- PostgreSQL `pgvector` migration + `core.document_chunks` semantic indexing pipeline (`P9-T02`).
- Hybrid search API (combining PostgreSQL FTS + `pgvector` similarity + structured metadata filters) (`P9-T03`).
- Citation-grounded AI tender & document summarization service with PII redaction gate and prompt-injection delimiting (`P9-T04`).
- Evaluation benchmark covering Serbian retrieval precision/recall, citation faithfulness, and `srpski-tekst` output quality (`P9-T05`).
- Frontend integration for semantic search, explainable indicators, and cited summaries (`P9-T06`).

### Out of Scope (Non-Goals)
- Automated accusations of corruption, fraud, or legal wrongdoing (all indicators are strictly statistical flags requiring human review, accompanied by data-completeness scores).
- Sending unredacted PII (JMBG, personal phone/email) to external LLM APIs.
- Heavy distributed vector databases (use PostgreSQL `pgvector` inside the existing database first).

## 3. Open Question

- Confirm Phase 9 embedding/LLM provider before `P9-T02` (local/self-hosted model vs external API with mandatory PII redaction).

## 4. Acceptance Criteria

- [ ] Every anomaly indicator exposes its exact formula, threshold, input data, and `data_completeness_score`.
- [ ] Every AI summary claim links to verified `(document_id, page_number)` citations; ungrounded claims rejected.
- [ ] Retrieval & citation benchmark meets agreed quality threshold; `srpski-tekst` passes on Serbian output.
- [ ] All 6 tasks (`P9-T01`–`P9-T06`) marked `DONE`.
