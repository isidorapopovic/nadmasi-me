# Feature Specification: Phase 4 — Bidder, Offer, Award & Contract Enrichment

**Spec ID:** `004-bidder-offer-award-contract-enrichment`  
**Phase:** Phase 4  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Expand the core procurement platform into full lifecycle intelligence by ingesting economic operators, submitted offers (including joint bids/consortiums and subcontractors where publicly published), award decisions, awarded contracts, and contract amendments — reconciled cleanly using validated Serbian PIB and MB identifiers.

## 2. Scope

### In Scope
- Alembic migration adding `economic_operators`, `offers`, `offer_bidders`, `award_decisions`, `contracts`, `contract_suppliers`, `contract_amendments` + corresponding `stg.*` tables (`P4-T01`).
- `/economic-operators-registry` extractor & Serbian PIB (ISO 7064 Mod 11,10) / MB validator & normalizer (`P4-T02`).
- `/odluke-o-dodeli-ugovora` award decisions extractor, parser, and core loader (`P4-T03`).
- `/contracts` contracts and contract amendments (annexes) extractor, parser, and core loader (`P4-T04`).
- Tender-detail bidder & offer enrichment (`/tender-eo/...` verified pattern from `P2-T02`) (`P4-T05`).
- Cross-entity reconciliation engine linking out-of-order/orphan awards and contracts back to procurements/lots and surfacing PIB/MB duplicate candidates (`P4-T06`).
- Financial, single-bidder, and identity DQ rules + integration test suite (`P4-T07`).

### Out of Scope (Non-Goals)
- Binary PDF parsing of award decision / contract PDFs (Phase 5).
- FastAPI serving or dashboard UI (Phases 6–7).
- Merging entities automatically on fuzzy name alone (explicitly prohibited by [ADR-0004](../../docs/adr/0004-serbian-identity-normalization-and-bilingual-handling.md)).

## 3. Data Visibility Caveat

Exact public exposure of non-winning offer prices, consortium member shares, subcontractor details, and contract annexes on `jnportal.ujn.gov.rs` is **`UNVERIFIED — verify in Phase 2`**. Phase 4 schemas model nullable optional fields so missing official disclosures remain honestly `NULL`.

## 4. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | Validate domestic (`RS`) PIB using ISO 7064 Mod 11,10 check digit and MB as 8 digits; never auto-merge on invalid PIB. | Must | Unit tests |
| FR-002 | Preserve distinction between `award_decisions` and `contracts` (and `framework_agreement` vs individual contract). | Must | Schema + integration tests |
| FR-003 | Support consortium/joint bids (`offer_bidders` with `LEAD`, `MEMBER`, `SUBCONTRACTOR` roles) and multi-supplier contracts (`contract_suppliers`). | Must | Integration tests |
| FR-004 | Store orphan awards/contracts safely (`procurement_id = NULL` + source key) and reconcile deterministically once parent procurement arrives. | Must | Reconciliation test |
| FR-005 | Track contract amendments (`previous_value`, `new_value`, `value_delta`, dates, reason) using `NUMERIC(18,2)`. | Must | Annex delta test |

## 5. Acceptance Criteria

- [ ] Full enrichment pipeline verified on real captured fixtures from `P2-T02` (never synthetic-only proof).
- [ ] All 7 tasks (`P4-T01`–`P4-T07`) pass verification and are marked `DONE` in `docs/progress-tracker.md`.
