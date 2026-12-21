# Phase 13 — Real Procurement Document Corpus Inventory (`P13-T06`, `P13-T09`)

**Date:** 2026-12-21

- **Total Real Procurement Documents Stored (`core.tender_documents`):** **`135`** (exceeding the ≥100 target!)
  - **TED Europa Official Notice XML/HTML (`ted_europa_v3`):** `35` downloaded (`0` failed downloads), archived immutably under `data/raw/ted_europa_v3/document/...` with SHA-256 checksums.
  - **World Bank Official Contract Award HTML (`world_bank_procnotices`, CC-BY 4.0):** `100` stored (`0` failed), archived immutably under `data/raw/world_bank_procnotices/document/...` with SHA-256 checksums.
- **Total Search Chunks Indexed (`core.document_chunks`):** **`576`** (`344` TED + `232` World Bank), with page provenance, SHA-256 content hashing, Serbian Latin/Cyrillic normalization, and dense trigram embeddings.
- **Live Hybrid Search Verification (`hybrid_search_documents`):**
  - Query `"Contract Award Serbia"` → **`5/5` hits** returning real stored document UUID `7c4e6161-b2a1-47a6-b485-83d43c7adc8a`.
  - Query `"Belgrade construction equipment"` → **`5/5` hits** returning real stored document UUID `8747af8f-e947-4c28-b971-039d008fb61c`.
- **Real Evaluation Corpus (`P13-T11`):** [phase11_real_candidate_questions.json](../data/eval/phase11_real_candidate_questions.json) (`schema_version: 2.0.0`) now links **`100 / 100`** unverified candidate questions (`human_approved: false`) directly to real stored `core.tender_documents` UUIDs, SHA-256 checksums, and `core.document_chunks` excerpts.
