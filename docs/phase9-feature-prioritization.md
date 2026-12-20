# Phase 9 Feature Prioritization Matrix (11 Proposed Features)

**Status:** `PROPOSED — AWAITING USER APPROVAL (NO IMPLEMENTATION STARTED)`  
**Scoring Scale:** Business Value (`High / Med / Low`), Implementation Effort (`Low / Med / High`), Infrastructure Cost (`Low / Med / High`), Data Availability (`Ready / Export-Dependent / Blocked`).

---

| Priority | Feature | Business Value | Effort | Infra Cost | Data Availability | AI / Model Required? | Wave & Spec |
|----------|---------|----------------|--------|------------|-------------------|----------------------|-------------|
| **1** | **Procurement competition indicators** (single-bid share, bids/lot, cancellation rates) | **High** | **Low** | **Low** (SQL `mart`) | Export-Dependent (needs awards/bids) | **No** (deterministic SQL) | **Wave 1** (`009a`) |
| **2** | **Evidence-based procurement risk indicators** (short deadlines, amendment creep, repeat winner concentration — non-accusatory + completeness score) | **High** | **Low–Med** | **Low** (SQL `mart`) | Export-Dependent | **No** (explainable rules) | **Wave 1** (`009a`) |
| **3** | **Buyer intelligence** (spend trends, CPV profile, preferred procedure types, avg cycle time) | **High** | **Low** | **Low** (SQL `mart`) | Export-Dependent | **No** (SQL) | **Wave 1** (`009a`) |
| **4** | **Supplier intelligence** (win rates, top buyers, CPV portfolio, consortium frequency) | **High** | **Low** | **Low** (SQL `mart`) | Export-Dependent | **No** (SQL) | **Wave 1** (`009a`) |
| **5** | **Amendment notifications** (version diff alerts on watched tenders/deadlines/values) | **High** | **Low** | **Low** (existing `tender_versions`) | Ready (architecture built in P3) | **No** (deterministic diff) | **Wave 1** (`009b`) |
| **6** | **Full-text & semantic document search** (`TSVECTOR` + `pgvector` hybrid RRF) | **High** | **Med** | **Low–Med** (`pgvector` in PG16) | Export-Dependent (needs Phase 5 docs) | Multilingual embeddings | **Wave 2** (`009b`) |
| **7** | **Competitor analysis** (co-bidding matrix, head-to-head bid spreads, market share by CPV) | **High** | **Med** | **Low** (SQL `mart`) | Export-Dependent (needs disclosed bids) | **No** (SQL) | **Wave 2** (`009d`) |
| **8** | **Historical price analysis** (awarded/contracted vs estimated ratios, unit price bands per CPV, currency/VAT segregated) | **High** | **Med** | **Low** (SQL/Pandas) | Export-Dependent | **No** (statistics) | **Wave 2** (`009d`) |
| **9** | **Personalized tender matching** (saved buyer/CPV/value/keyword/semantic profiles + relevance ranking) | **Med–High** | **Med** | **Low–Med** | Ready (once live feed flows) | Hybrid FTS + embeddings | **Wave 2** (`009d`) |
| **10** | **Automatic eligibility requirement extraction** (upgrades Phase 5 deterministic regex with citation-grounded structured extraction) | **High** | **High** | **Med** (LLM API or local GPU) | Export-Dependent (needs PDFs/DOCX) | **Yes** (with strict citation verifier) | **Wave 3** (`009c`) |
| **11** | **Document question answering (RAG)** (traceable Q&A over tender docs with page/sheet citations + PII redaction) | **High** | **High** | **Med** (LLM API or local GPU) | Export-Dependent (needs PDFs/DOCX) | **Yes** (with grounding gate) | **Wave 3** (`009c`) |
| **12** | **Procurement demand forecasting** (time-series forecast of tender volume/spend by CPV & buyer) | **Med** | **High** | **Low–Med** | **Blocked / Low** (requires 3+ yrs clean continuous history; `data.gov.rs` stops at 2020) | Statistical / ML time-series | **Defer** (post-history backfill) |

> **Recommended Sequencing:** Start with **Wave 1** (100% deterministic, SQL/version-based, zero LLM cost, full explainability), unlock **Wave 2** once live 2026 authorized exports/docs flow, add **Wave 3** RAG/AI only after grounding benchmarks pass, and **defer Demand Forecasting** until 3+ years of continuous modern procurement history exist.
