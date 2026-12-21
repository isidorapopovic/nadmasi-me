# Phase 15 (`P15-T13`) — Requirement Extraction Evaluation

**Evaluator:** `evaluate_requirement_extraction(...)` in `src/procurement_intel/eval/metrics.py`

## 1. Operational Extraction Inventory (135 Stored Real Documents)

- **Total extracted requirements (`requirements_v2.py`):** `158` (`14` with deterministic numeric thresholds, `4` with explicit dates).
- **Category breakdown:** `professional_experience` (97), `personnel_requirements` (27), `submission_deadlines` (11), `certifications` (6), `equipment_requirements` (6), `registration_requirements` (5), `technical_capacity` (3), `performance_guarantees` (2), `financial_capacity` (1).

## 2. Precision, Recall & F1 Status

- **Status:** **`BLOCKED_HUMAN_REVIEW`**
- **Reason:** No exhaustive human-reviewed requirement inventory exists yet for representative procurement documents. Per Phase 15 governance rules, extraction precision, recall, F1, numeric threshold accuracy, and deadline accuracy cannot be claimed until human annotators label exhaustive ground truth.
- **Unit Verification:** `evaluate_requirement_extraction` is unit-tested (`test_metrics_enforce_human_review_gate_and_compute_exact_ir_scores`) and explicitly separates false positives (incorrect extractions) from false negatives (missed mandatory requirements).
