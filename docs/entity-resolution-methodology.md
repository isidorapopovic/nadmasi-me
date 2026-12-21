# Phase 11 — Cross-Source Entity Resolution Methodology

**Implementation:** `src/procurement_intel/enrichment/entity_resolution.py`  
**Review Queue Table:** `core.entity_resolution_candidates`

---

## 1. Deterministic Scoring Rules

1. **Hard Conflict Block (`CONFLICT_NO_MERGE`, score `0.0`):**
   - Two records with **distinct non-null PIBs** or **distinct non-null MBs** are **NEVER** merged, even if their legal names are identical.
2. **Exact Official Identifier Match (`EXACT_ID_MATCH`, score `0.95–0.98`):**
   - Exact validated 9-digit Serbian PIB match (`0.98`) or 8-digit MB match (`0.95`).
3. **Ambiguous Multi-Script Name + Location Match (`QUEUE_FOR_REVIEW`, score `0.65–0.89`):**
   - Legal form suffixes (`DOO`, `AD`, `JP`, `JKP`, `PR`, `Ltd`, `Inc`, `GmbH`) are stripped after Serbian Cyrillic→Latin normalization (`normalize_text`).
   - Token Jaccard similarity (`* 0.80`) + normalized city match bonus (`+0.15`, capped at `0.89`).
   - Pairs scoring `>= 0.65` are inserted into `core.entity_resolution_candidates` with `status = 'PENDING_REVIEW'` and full `match_evidence_json` (`shared_tokens`, `name_token_jaccard`, `city_match`, `left_source`, `right_source`).
   - **No ambiguous pair is ever auto-merged.**

## 2. Manual Review Queue
- Pending candidates are exposed in `/api/v1/sources/live-metrics` and rendered in the Admin dashboard (`AdminPage.tsx`).
- Verified by `test_entity_resolution_conflicts_and_manual_review_queue` (confirms identical-name different-PIB hard block and Latin/Cyrillic cross-source review queueing).
