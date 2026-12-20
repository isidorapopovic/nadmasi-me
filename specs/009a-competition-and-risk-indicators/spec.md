# Feature Specification: 009a — Competition, Risk, Buyer & Supplier Intelligence

**Spec ID:** `009a-competition-and-risk-indicators`  
**Wave:** Wave 1 (Highest ROI — Zero LLM Cost)  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  

## 1. Objective
Provide deterministic, explainable, non-accusatory SQL `mart` views and API endpoints for: (a) procurement competition indicators, (b) evidence-based risk indicators with `data_completeness_score`, (c) buyer intelligence profiles, and (d) supplier intelligence profiles.

## 2. Requirements
- **FR-001:** Compute single-bidder share, average bids per lot, cancellation rate, and HHI concentration per CPV × year × **currency** (never mix currencies).
- **FR-002:** Expose exact formula, threshold, input record IDs, and `data_completeness_score` (0.0–1.0) on every risk indicator (`short_deadline`, `single_bid`, `amendment_value_creep`, `repeat_winner_share`).
- **FR-003:** Suppress any flag when required denominator data is missing (`NOT_YET_PUBLIC` bids must never trigger `single_bid`).
- **FR-004:** Buyer & supplier intelligence summaries expose spend trends, win rates, procedure mix, and top counterparties using `core.companies` resolved strictly by validated PIB/MB.

## 3. Acceptance & Evaluation Criteria
- Hand-verified SQL fixture calculations match `mart` outputs to `0.01` precision.
- Missing-bid active tenders return `NULL` / suppressed indicator, never `single_bid = true`.
- UI copy reviewed via `srpski-tekst` to ensure neutral, non-accusatory Serbian phrasing.
