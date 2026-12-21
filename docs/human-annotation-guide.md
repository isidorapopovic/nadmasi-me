# Phase 15 (`P15-T04`) — Human Annotation Guide & Workspace Protocol

**Workspace:** `frontend/src/pages/EvaluationPage.tsx` + `POST /api/v1/eval/annotations/{id}/decision` (`src/procurement_intel/eval/annotations.py`)

## 1. Supported Individual Reviewer Actions

1. `APPROVE` — Marks record `human_approved = true` (`review_status = "APPROVED"`). Blocked by HTTP 422 if answerable record lacks `expected_answer`, `evidence_quotation`, or `page_number`/`structural_locator`.
2. `CORRECT_ANSWER` / `CORRECT_EVIDENCE` / `CHANGE_LOCATOR` — Updates fields without auto-approving (`review_status = "CORRECTED"`).
3. `REJECT` — Rejects candidate (`review_status = "REJECTED"`).
4. `MARK_UNANSWERABLE` — Sets `should_abstain = true` (`review_status = "UNANSWERABLE"`).
5. `FLAG_AMBIGUOUS` — Flags unclear question (`review_status = "AMBIGUOUS"`).
6. `REQUEST_EXPERT_REVIEW` — Escalates to procurement legal specialist (`review_status = "NEEDS_EXPERT"`).

## 2. Auditability & Governance

- Every action appends `{action, reviewer, timestamp_utc, comment}` to `revision_history`.
- Batch auto-approval is prohibited; Bearer admin token + explicit `reviewer_name` are required for every write.
