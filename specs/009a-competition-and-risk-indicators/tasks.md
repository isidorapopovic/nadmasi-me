# Tasks: 009a — Competition, Risk, Buyer & Supplier Intelligence

### `P9A-T01` — SQL Materialized Views (`mart.mv_*`)
- **Status:** `NOT_STARTED` | **Depends on:** Live PG16 + authorized 2026 awards/bids export
- **Deliverables:** `alembic/versions/0004_intelligence_marts.py`
- **Acceptance:** Concurrent refresh passes; currency-segregated; exact formula metadata stored.

### `P9A-T02` — Explainable Risk Indicator Engine
- **Status:** `NOT_STARTED` | **Depends on:** `P9A-T01`
- **Deliverables:** `src/procurement_intel/analytics/risk_indicators.py`
- **Acceptance:** Missing denominators suppress flags; zero accusatory wording.

### `P9A-T03` — Intelligence API Endpoints & Golden Tests
- **Status:** `NOT_STARTED` | **Depends on:** `P9A-T02`
- **Deliverables:** FastAPI routes + `tests/integration/test_009a_intelligence.py`
- **Acceptance:** Hand-verified fixture assertions pass; `proc_api_ro` read-only enforced.
