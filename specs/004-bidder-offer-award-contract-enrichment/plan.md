# Implementation Plan: Phase 4 — Bidder, Offer, Award & Contract Enrichment

**Plan ID:** `004-bidder-offer-award-contract-enrichment`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Enrich the verified MVP procurement dataset with economic operators, offers/consortiums, award decisions, contracts, and annexes with deterministic PIB/MB reconciliation and financial DQ checks.

## 2. Architecture & Seams

- `transform.serbian_ids`: `validate_pib(pib: str) -> bool`, `validate_mb(mb: str) -> bool`, `normalize_operator_key(country, pib, mb, source_natural_id) -> IdentityKey`.
- `sources.{eo_registry,awards,contracts}`: plug into `SourceExtractor` seam and reuse `PoliteHttpClient` + `RawArtifactStore`.
- `transform.reconciliation.ReconciliationEngine`: resolves orphan FK links (`award → procurement/lot`, `contract → award/procurement/lot`) and generates duplicate-entity candidate reports without destructive auto-merges.

## 3. Tech Stack & Skills Applied

- **Stack:** SQLAlchemy 2.0, Alembic, Pydantic v2, `PoliteHttpClient`, Pandas (optional batch checks), Pytest.
- **Skills:** `domain-modeling`, `codebase-design`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Enforces `NUMERIC(18,2)` + currency/VAT basis, honest `NULL`s for undisclosed bid fields, safe entity resolution, and authorized access verified in `P2-T01`.

## 5. Target File Structure

```text
alembic/versions/0002_enrichment_tables.py
src/procurement_intel/
├── db/models/core_enrichment.py
├── sources/{eo_registry.py,awards.py,contracts.py}
├── transform/{serbian_ids.py,enrichment_loader.py,reconciliation.py}
└── quality/enrichment_rules.py
tests/
├── unit/test_serbian_ids.py
└── integration/{test_enrichment_migration.py,test_reconciliation.py,test_enrichment_pipeline.py}
```

## 6. Review Focus (Top 5 Failure Modes)

1. **Foreign economic operators without Serbian PIB/MB:** Handled via `(country_code, source_natural_id)` without failing domestic PIB regex.
2. **State-owned enterprise acting as both Authority and Bidder:** Stored cleanly in both roles without conflicting unique constraints.
3. **Award arrives before parent tender notice:** Stored safely as orphan (`procurement_id = NULL`), linked by `P4-T06` once parent lands.
4. **Cancelled or appealed award with no signed contract:** `decision_type='CANCEL'` recorded cleanly with `valid_offers_count` preserved; zero fabricated contract row.
5. **VAT-inclusive contract compared to VAT-exclusive estimate:** `DQ-FIN-003` prevents silent misleading ratio calculations.

## 7. Verification Strategy

Alembic round-trip (`0001 → 0002 → 0001 → 0002`), unit tests for PIB/MB check digits, captured-fixture enrichment tests, orphan reconciliation test, and financial DQ suite.
