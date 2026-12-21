# Phase 15 (`P15-T14`, `P15-T15`) — Citation Evaluation & OCR Evaluation

## 1. Citation & Answer Evaluation (`P15-T14`)

**Evaluator:** `evaluate_citations_and_answers(...)` in `src/procurement_intel/eval/metrics.py`

- **Deterministic Citation Validity (`validate_citation`):** Verified operationally (`3/3` citations verified in live sample Q&A; fabricated quotations, cross-procedure references, and superseded amendment documents deterministically rejected in unit tests).
- **Semantic Evidence Entailment & Answer Correctness:** **`UNAVAILABLE_BLOCKED_HUMAN_REVIEW`** (`0` human entailment labels).
- **Governance Separation:** A verbatim quotation existing in a chunk proves *evidence existence* only; it does NOT establish *semantic entailment*.

---

## 2. OCR Evaluation (`P15-T15`)

**Evaluator:** `compute_ocr_cer_wer(...)` in `src/procurement_intel/eval/metrics.py`

| Evaluation Tier | Sample Count | CER | WER | Status |
|---|---|---|---|---|
| **Synthetic Fixture (`nadmasi-backend-ocr:p14`, Pillow default bitmap font)** | 1 labeled synthetic image | **`0.0672` (`6.72%`)** | **`0.4000` (`40.0%`)** | `TESTED` (Runtime & metric pipeline verified) |
| **Real Scanned Procurement PDFs (Serbian Latin/Cyrillic)** | **0** | `UNAVAILABLE` | `UNAVAILABLE` | **`BLOCKED_DATA_AVAILABILITY`** (`0` authorized real scanned PDFs in corpus) |

Observed synthetic errors (`ISO 9001` -> `1808001`, `Rok` -> `ok`) confirm that low-DPI bitmap text causes high WER on alphanumeric codes and reinforce mandatory confidence gating + human review.
