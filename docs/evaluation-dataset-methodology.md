# Phase 15 (`P15-T03`, `P15-T05`, `P15-T06`) — Evaluation Dataset Governance Methodology

**Implementation:** `src/procurement_intel/eval/governance.py`  
**Generated Artifact:** `data/eval/phase15_dataset_v1.json`

## 1. Procedure-Grouped Splitting (Zero Leakage)

- Records are split deterministically by SHA-256 hash of `procedure_id` into:
  - **`dev`:** `60` records (threshold exploration & error analysis)
  - **`val`:** `20` records (model/configuration selection)
  - **`frozen_test`:** `20` records (strictly held out — NEVER used for parameter tuning or threshold sweeps)
- **Verified procedure leakage across splits:** **`0`**.

## 2. Record Schema & Provenance

Every governed record stores: `question_id`, `question_text`, `language`, `script`, `procedure_id`, `document_id`, `document_version`, `document_sha256`, `expected_answer`, `supporting_quotation`, `structural_locator`, `relevant_chunk_ids`, `requirement_category`, `difficulty`, `answerability_status`, `abstention_justification`, `annotation_origin`, `human_review_status`, and `split`.

All `100` records remain `human_review_status: "UNVERIFIED"` until reviewed individually by a human annotator.
