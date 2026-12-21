# Tasks: 009c — Document Q&A & Automatic Eligibility Extraction

### `P9C-T01` — Serbian PII Redactor (JMBG, Emails, Phones)
- **Status:** `NOT_STARTED` | **Depends on:** Approval of `009c`
- **Deliverables:** `src/procurement_intel/ai/pii_redactor.py` + unit tests.

### `P9C-T02` — Citation-Grounded Q&A & Grounding Verifier
- **Status:** `NOT_STARTED` | **Depends on:** `P9B-T03`, `P9C-T01`
- **Deliverables:** `src/procurement_intel/ai/rag_qa.py` + prompt-injection canary tests.

### `P9C-T03` — Structured Eligibility Extraction & Human Eval Benchmark
- **Status:** `BLOCKED` (`REOPENED — BLOCKED_HUMAN_REVIEW` in Phase 12 audit: `0/100` ground-truth answers/quotations/pages populated) | **Depends on:** `P9C-T02`
- **Deliverables:** `docs/ai-evaluation-results.md` + `data/eval/phase11_real_candidate_questions.json`.
