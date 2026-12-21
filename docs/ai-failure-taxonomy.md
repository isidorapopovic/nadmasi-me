# Phase 15 (`P15-T17`) — AI Failure Taxonomy & Prioritized Remediation Backlog

| Priority | Failure Category | Observed / Known Cause | Representative Example / Impact | Remediation |
|---|---|---|---|---|
| **P0** | Missing human ground truth (`BLOCKED_HUMAN_REVIEW`) | `0/100` human-verified answers/quotations | Cannot measure true `Precision@K`, `Recall@K`, `F1`, or entailment | Complete human annotation of `phase15_dataset_v1.json` (`dev`/`val`/`frozen_test`) via `EvaluationPage.tsx` |
| **P0** | Corpus depth & 11 missing eval categories | `135` docs are international notices (`TED XML` + `WB HTML`) | `0` examples for `contract_guarantees`, `financial_requirements`, `certifications`, `multi_document_reasoning` | Ingest authorized domestic Serbian tender packets (user uploads or official API access) |
| **P1** | OCR alphanumeric glyph confusion | Low-DPI bitmap font (`CER 6.72%`, `WER 40.0%`) | `ISO 9001` read as `1808001` | Enforce 300-DPI PDF rasterization (`poppler-utils`) + confidence review gate |
| **P1** | Rule-based extraction recall limits | Deterministic regex misses paraphrased obligations | Paraphrased financial/technical clauses omitted | Add supervised/LLM-assisted candidate extraction strictly behind human verification & deterministic validator |
| **P2** | Semantic synonym gap in n-gram baseline | `local_multilingual_ngram_v2_d128` is lexical/subword, not a pretrained LM | Conceptual paraphrases without shared 3/4-grams rank lower | Install `sentence-transformers` / `fastembed` (`intfloat/multilingual-e5-small`) and benchmark on human-verified `val` split |
| **P2** | Native `pgvector` unavailable on `postgres:16-alpine` | Stock Alpine PG16 lacks `vector` extension | Exact vector search runs in Python (`315 KiB`, `7.2 ms` p50) | Migrate to `pgvector/pgvector:pg16` when corpus exceeds ~10,000 chunks |
