# Phase 14 (`P14-T09`, `P14-T10`) — Structured Requirement Extraction Schema & Amendment Intelligence

**Implementation:** `src/procurement_intel/documents/requirements_v2.py`

## 1. Canonical 14-Category Requirement Schema (`CanonicalRequirement`)

Categories:
`legal_eligibility`, `registration_requirements`, `financial_capacity`, `technical_capacity`, `professional_experience`, `certifications`, `personnel_requirements`, `equipment_requirements`, `required_documents`, `bid_guarantees`, `performance_guarantees`, `submission_deadlines`, `contract_obligations`, `award_criteria`.

Fields per record:
- `requirement_id`, `procedure_id`, `category`, `original_text`, `normalized_text`
- `obligation`: `MANDATORY | OPTIONAL | UNKNOWN` (never fabricated if unclear)
- Deterministic numeric parser: `numeric_threshold`, `unit` (`amount | percent`), `currency` (`EUR | RSD | USD`), handling European thousands separators (`200.000 EUR` -> `200000.0`)
- `applicable_lot`, `applicable_deadline`, `evidence_quotation`, `document_id`, `document_version`, `structural_locator`, `page_number`, `extraction_method`, `confidence`, `human_review_status`

## 2. Live Extraction Results on 135 Real Documents

Measured via `scripts/benchmark_phase14.py` (`272.16 ms` total):
- **Total extracted requirements:** `158` (`14` with numeric thresholds, `4` with explicit dates)
- **By category:** `professional_experience` (97), `personnel_requirements` (27), `submission_deadlines` (11), `certifications` (6), `equipment_requirements` (6), `registration_requirements` (5), `technical_capacity` (3), `performance_guarantees` (2), `financial_capacity` (1).

## 3. Amendment Diffing (`diff_requirement_sets`)

- Compares versioned requirement sets without overwriting originals.
- Emits `ADDED`, `REMOVED`, `MODIFIED_THRESHOLD`, `MODIFIED_DEADLINE`, `MODIFIED_TEXT`.
- Explicitly labels `relationship_status`: `CONFIRMED_AMENDMENT` vs `UNCONFIRMED_NEWER_DOCUMENT`.
