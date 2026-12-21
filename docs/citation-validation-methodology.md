# Phase 14 (`P14-T11`, `P14-T12`) — Citation Validation & Grounded Q&A Methodology

**Implementation:** `src/procurement_intel/ai/citation_verifier.py`

## 1. Deterministic Citation Validation (`validate_citation`)

Every citation emitted by `answer_grounded_v2` must pass 7 deterministic checks:
1. Referenced `chunk_id` exists in the indexed corpus.
2. `document_id` matches the chunk's parent document.
3. `document_version` matches the chunk's version.
4. `procedure_id` matches the queried procurement procedure (prevents cross-tender leakage).
5. `structural_locator` matches the chunk's locator (`page:N`, `section:N`, `table:T:row:R`).
6. Cited `document_id` is NOT in `superseded_document_ids` (confirmed amendment supersession guard).
7. Verbatim quotation appears in the chunk's original text (`evidence_exists = True`, explicitly distinguished from semantic entailment).

## 2. Evidence-Grounded Q&A v2 (`answer_grounded_v2`)

- **Prompt-Injection Defense:** Rejects English and Serbian injection patterns before retrieval (`query_class = "REJECTED_INJECTION"`, `abstained = True`).
- **Query Classification:** `DEADLINE`, `FINANCIAL`, `ELIGIBILITY`, `AWARD`, `AMENDMENT`, `GENERAL`.
- **Contradiction Detection:** Flags conflicting dates or percentage thresholds across distinct documents in a bundle and lowers confidence + recommends human review.
- **PII Redaction:** Applies `redact_serbian_pii` (ZZPL-compliant JMBG/phone/email/bank redaction while preserving public 9-digit PIB & 8-digit MB).
- **Zero Paid LLM Dependency:** Runs 100% locally on CPU, preserving extractive Q&A as a deterministic zero-hallucination baseline.
