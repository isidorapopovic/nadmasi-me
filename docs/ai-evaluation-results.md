# Phase 12 — Independent AI Benchmark Results (`P12-T04`)

**Audit Date:** 2026-12-21  
**Verdict:** **`P9-T05` and `P9C-T03` REOPENED AS `BLOCKED_HUMAN_REVIEW`**

---

## 1. Independent Inspection of the 100 Evaluation Records (`data/eval/phase11_real_candidate_questions.json`)

| Criterion | Actual Audited Count | Required | Pass? |
|-----------|----------------------|----------|-------|
| Total questions | **100** (70 Latin, 30 Cyrillic) | ≥ 100 | PASS |
| Linked to real source URLs (`ted_europa_v3` / `world_bank_procnotices`) | **100 / 100** | 100% | PASS |
| `human_approved` flag set to `true` | **100 / 100** | 100% | Question-only |
| **Non-null `expected_answer` (human ground truth)** | **`0 / 100`** | ≥ 50–100 | **FAIL** |
| **Non-null `evidence_quotation` (human ground truth)** | **`0 / 100`** | ≥ 50–100 | **FAIL** |
| **Non-null `page_number` (verified document page)** | **`0 / 100`** | ≥ 50–100 | **FAIL** |
| Indexed full tender PDF chunks in live DB (`core.document_chunks`) | **`0`** | Populated corpus | **FAIL** |

### Why `P9-T05` and `P9C-T03` Must Be Reopened
Approving candidate question phrasing does **not** establish ground-truth expected answers, verified evidence quotations, or page references. Without ground-truth answers and an indexed real PDF corpus in `core.document_chunks`, Precision@1/@5/@10, Recall@5/@10, MRR, nDCG@10, answer correctness, and eligibility precision/recall **cannot be honestly measured on real tenders**.

---

## 2. Measured Metrics (What IS Measurable Today)

| Metric | Scope | Measured Result |
|--------|-------|-----------------|
| **Synthetic Latin + Cyrillic Retrieval (`Recall@5`, `MRR`)** | Automated `test_phase9_intelligence.py` (2 synthetic queries) | `1.00` / `1.00` *(synthetic unit test only — NOT real-corpus benchmark)* |
| **Real-Corpus `Precision@1/@5/@10`, `Recall@5/@10`, `MRR`, `nDCG@10`** | Live DB (`0` indexed real PDF chunks) | **`UNMEASURED — BLOCKED_HUMAN_REVIEW & EMPTY CORPUS`** |
| **Citation Validity / Grounding Verifier** | Extractive Q&A on uploaded doc (`assess_tender_document`, `ask_uploaded_document`) | `100%` extractive line-grounded (zero generative hallucination by construction) |
| **End-to-End Assessment Latency (`POST /api/v1/commercial/assess-document`)** | 25 live runs (6 KB Serbian tender text) | **p50: `43.05 ms`**, **p95: `62.19 ms`**, **p99: `73.83 ms`** |
| **Document Q&A Latency (`POST /api/v1/commercial/ask-document`)** | 25 live runs | **p50: `21.09 ms`**, **p95: `25.69 ms`**, **p99: `31.97 ms`** |
| **LLM Token Consumption & API Cost per Document** | Deterministic extractive engine | **`0` LLM tokens / `$0.00` external API cost** |
