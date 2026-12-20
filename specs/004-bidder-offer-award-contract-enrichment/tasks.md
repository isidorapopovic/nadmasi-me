# Tasks: Phase 4 — Bidder, Offer, Award & Contract Enrichment

**Phase:** Phase 4  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P4-T01` — Alembic Migration for Operators, Offers, Awards, Contracts & Amendments

- **Unique Identifier:** `P4-T01`
- **Description:** Author SQLAlchemy models and reversible Alembic migration `0002_enrichment_tables` creating `stg.{stg_awards,stg_contracts,stg_economic_operators}` and `core.{economic_operators,offers,offer_bidders,award_decisions,contracts,contract_suppliers,contract_amendments}` with lineage FKs, `NUMERIC(18,2)` money, VAT basis, and role grants (`proc_api_ro` SELECT-only on `core`).
- **Dependencies:** `P3-T07`, `P2-T02`
- **Expected Deliverables:** `src/procurement_intel/db/models/core_enrichment.py`, `alembic/versions/0002_enrichment_tables.py`.
- **Acceptance Criteria:** Round-trip `0001 → 0002 → 0001 → 0002` succeeds; all new tables enforce natural-key uniqueness and FK/CHECK rules.
- **Testing Requirements:** `tests/integration/test_enrichment_migration.py`.
- **Completion Status:** `DONE`

### `P4-T02` — Economic Operators Registry Extractor & Serbian PIB/MB Identity Normalizer

- **Unique Identifier:** `P4-T02`
- **Description:** Implement `transform/serbian_ids.py` (9-digit PIB ISO 7064 Mod 11,10 validator, 8-digit MB validator, foreign fallback key) and verified `/economic-operators-registry` extractor + core loader (honoring `P2-T02` findings).
- **Dependencies:** `P4-T01`, `P2-T03`
- **Expected Deliverables:** `src/procurement_intel/transform/serbian_ids.py`, `src/procurement_intel/sources/eo_registry.py`.
- **Acceptance Criteria:** Valid/invalid PIB edge cases handled accurately; raw legal names untouched; invalid PIBs flagged (`WARN`), never auto-merged.
- **Testing Requirements:** TDD unit tests in `tests/unit/test_serbian_ids.py` + captured registry fixture test.
- **Completion Status:** `DONE`

### `P4-T03` — Award Decisions Extractor, Parser & Core Loader

- **Unique Identifier:** `P4-T03`
- **Description:** Implement verified extractor, Pydantic v2 schema, and idempotent core loader for `/odluke-o-dodeli-ugovora` capturing award/cancel/suspend decisions, dates, awarded values, VAT basis, and offer counts (with orphan-safe nullable `procurement_id`).
- **Dependencies:** `P4-T01`, `P4-T02`
- **Expected Deliverables:** `src/procurement_intel/sources/awards.py`, award loader in `src/procurement_intel/transform/enrichment_loader.py`.
- **Acceptance Criteria:** Handles awarded, cancelled, and out-of-order decisions cleanly; raw payloads archived via `RawArtifactStore`.
- **Testing Requirements:** Captured award fixture regression + Postgres idempotency tests.
- **Completion Status:** `BLOCKED`

### `P4-T04` — Contracts & Contract Amendments Extractor, Parser & Core Loader

- **Unique Identifier:** `P4-T04`
- **Description:** Implement verified extractor, Pydantic v2 schema, and loader for `/contracts` and contract annexes (`core.contracts`, `core.contract_suppliers`, `core.contract_amendments`), computing `value_delta` accurately in `Decimal`.
- **Dependencies:** `P4-T01`, `P4-T03`
- **Expected Deliverables:** `src/procurement_intel/sources/contracts.py`, contract loader logic.
- **Acceptance Criteria:** Distinguishes individual contracts vs framework agreements; multi-supplier contracts preserved; `value_delta` exact to 2 decimals.
- **Testing Requirements:** Captured contract & annex delta integration tests.
- **Completion Status:** `BLOCKED`

### `P4-T05` — Tender Detail Bidder & Offer Enrichment

- **Unique Identifier:** `P4-T05`
- **Description:** Extend verified tender detail extraction (per `P2-T02` findings on `/tender-eo/411933`) to ingest submitted offers, ranks, statuses, rejection reasons (if public), consortium members (`LEAD`, `MEMBER`), and subcontractors (`SUBCONTRACTOR`) into `core.offers` and `core.offer_bidders`.
- **Dependencies:** `P4-T01`, `P2-T05`
- **Expected Deliverables:** Tender offer enrichment logic inside `sources/jnportal.py` and `transform/enrichment_loader.py`.
- **Acceptance Criteria:** Undisclosed fields remain `NULL`; consortium roles linked accurately to `core.economic_operators`; re-runs produce zero duplicates.
- **Testing Requirements:** Captured tender-detail offer & joint-bid fixture tests.
- **Completion Status:** `BLOCKED`

### `P4-T06` — Cross-Entity Reconciliation Engine

- **Unique Identifier:** `P4-T06`
- **Description:** Build `ReconciliationEngine` linking orphan `notices`, `award_decisions`, and `contracts` to parent `procurements`/`lots` when natural references match, and emitting a non-destructive duplicate-candidate report for entities sharing validated domestic `pib` or `mb`.
- **Dependencies:** `P4-T03`, `P4-T04`, `P4-T05`
- **Expected Deliverables:** `src/procurement_intel/transform/reconciliation.py`, CLI `reconcile` subcommand.
- **Acceptance Criteria:** Out-of-order award/contract links cleanly on reconciliation pass; zero fuzzy name auto-merges performed; ambiguous cases logged for review.
- **Testing Requirements:** `tests/integration/test_reconciliation.py`.
- **Completion Status:** `DONE`

### `P4-T07` — Enrichment DQ Rules & Phase 4 Integration Test Suite

- **Unique Identifier:** `P4-T07`
- **Description:** Add Phase 4 DQ rules (`DQ-FIN-001`–`004`, `DQ-TMP-002`–`003`, `DQ-UNQ-003`, single-bidder validation, PIB/MB audit metrics) to `quality/`, run full Phase 4 integration test suite, and update `docs/built.md`.
- **Dependencies:** `P4-T06`
- **Expected Deliverables:** `src/procurement_intel/quality/enrichment_rules.py`, `tests/integration/test_enrichment_pipeline.py`, updated `docs/built.md`.
- **Acceptance Criteria:** Mixed-currency comparisons blocked (`DQ-FIN-003`); full test suite green with exit 0.
- **Testing Requirements:** Fresh run of `uv run pytest -m "not live"`, `ruff`, and `mypy`.
- **Completion Status:** `DONE`
