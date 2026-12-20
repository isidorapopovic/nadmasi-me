# Implementation Plan: Phase 9 — Advanced Analytics, Semantic Search & AI Capabilities

**Plan ID:** `009-advanced-analytics-semantic-ai`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Add explainable statistical integrity indicators, `pgvector` hybrid search, and citation-grounded, PII-safe Serbian AI summarization without introducing external vector DB infrastructure.

## 2. Architecture & Seams

- `analytics.integrity_indicators`: deterministic SQL/Pandas statistical indicator calculations with explicit explanations + completeness scores.
- `ai.embeddings.EmbeddingProvider` seam: pluggable adapter (local multilingual sentence-transformers / approved external API).
- `ai.pii_redactor.redact_pii(text: str) -> RedactedText`: strips JMBG, emails, phone numbers, and flagged personal patterns prior to external LLM calls.
- `ai.summarizer.TenderSummarizer`: delimited untrusted-document prompt → structured JSON summary with mandatory `(document_id, page_number)` citations verified against retrieved chunks.

## 3. Skills Applied

`research`, `system-design`, `srpski-tekst`, `python-api-auditor` (LLM-and-integration checks), `test-driven-development`, `verification-before-completion`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Uses existing PostgreSQL via `pgvector` (no Pinecone/Qdrant bloat), strict PII & prompt-injection defenses (§8 & §11), honest explainable indicators (§2).

## 5. Target File Structure

```text
alembic/versions/0005_pgvector_document_chunks.py
src/procurement_intel/
├── analytics/integrity_indicators.py
├── ai/{chunking.py,embeddings.py,hybrid_search.py,pii_redactor.py,summarizer.py}
└── api/routers/ai.py
tests/
├── unit/{test_pii_redactor.py,test_chunking.py,test_integrity_indicators.py}
└── eval/test_serbian_retrieval_benchmark.py
```

## 6. Review Focus (Top 5 Failure Modes)

1. **Prompt injection embedded inside tender PDF text:** Delimited data tags, zero tool-execution rights, strict structured Pydantic output validation.
2. **PII (JMBG/email/phone) leaked to external LLM API:** Mandatory pre-call redactor tested on realistic Serbian formats.
3. **Hallucinated citations:** Post-check verifies every cited `(document_id, page_number)` exists in the retrieved chunk set before returning.
4. **False-positive risk flags caused by missing portal data:** Every indicator displays `data_completeness_score` and suppresses flags when denominator data is missing.
5. **Cross-script semantic mismatch:** Multilingual embedding model benchmarked specifically on Serbian Cyrillic ↔ Latin query/document pairs.

## 7. Verification Strategy

Unit tests (PII, chunking, indicator math), `pgvector` migration round-trip, Serbian retrieval & citation faithfulness benchmark, `srpski-tekst` output check, and `python-api-auditor` LLM checks.
