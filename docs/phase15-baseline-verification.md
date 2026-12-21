# Phase 15 (`P15-T01`) — Independent Phase 14 Baseline Verification

**Verification Date:** 2026-12-21  
**Audit Script:** `scripts/audit_phase15_baseline.py` (`docs/evidence/P15-baseline-audit.json`)

## 1. Independently Verified Live Database Inventory (`procurement_intel`, PG 16.14)

| Entity | Phase 14 Reported | Phase 15 Independently Verified | Match? |
|---|---|---|---|
| `core.tenders` (unique procedures) | 231 | **231** | Exact |
| `core.tender_notices` | 175 | **175** | Exact |
| `core.companies` | 166 | **166** | Exact |
| `core.tender_awards` | 101 | **101** | Exact |
| `core.contracts` | 0 | **0** | Exact |
| `core.tender_documents` | 135 | **135** | Exact |
| `core.document_chunks` | 576 | **576** | Exact |
| `pgvector` extension | Noted as future | `installed: false`, `available: false` (stock `postgres:16-alpine`) | Verified gap |

## 2. Discrepancies & Environment Observations Discovered

1. **Annotation file location:** `data/eval/annotations.json` does not exist on disk yet (created on first API write); the 100 Phase 11 candidate questions reside in `data/eval/phase11_real_candidate_questions.json` (`127,152` bytes), which was audited and converted into `data/eval/phase15_dataset_v1.json`.
2. **Pretrained transformer packages:** `torch`, `sklearn`, `numpy`, `psutil` are installed locally, whereas `sentence_transformers`, `transformers`, `onnxruntime`, and `fastembed` are NOT installed locally (`SKIPPED_OPTIONAL_DEPENDENCY`).
3. **Exact 3 Skipped Pytest Tests Explained (`pytest -rs`):**
   - `tests/integration/test_phase13_isolation_ocr_and_eval.py:85` — `TEST_ISOLATION_PROBE_APP_URL not set.` (optional live app-DB cross-connection probe)
   - `tests/integration/test_postgres_roles.py:49` — `TEST_POSTGRES_RO_URL not set.` (alternate env var alias for `TEST_RO_DATABASE_URL`)
   - `tests/integration/test_postgres_roles.py:98` — `TEST_POSTGRES_MIGRATOR_URL not set.` (alternate env var alias for `TEST_DATABASE_URL`)
4. **Fresh Baseline + Phase 15 Regression Suite:** **`88 passed, 3 skipped in 17.86s`** on ephemeral PG16 (`:5439`), **`Bandit=0`**, frontend **`tsc --noEmit && vite build` PASS**.
