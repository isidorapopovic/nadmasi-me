# Plan: 009a — Competition, Risk, Buyer & Supplier Intelligence

- **Architecture:** Add Alembic migration creating `mart.mv_competition_indicators`, `mart.mv_risk_indicators`, `mart.mv_buyer_intelligence`, and `mart.mv_supplier_intelligence` (unique-indexed for `REFRESH MATERIALIZED VIEW CONCURRENTLY`). Migrate to `dbt-postgres` **only** once > 15 SQL models exist.
- **API:** Add read-only endpoints under `/api/v1/intelligence/{competition,risk-indicators,buyers/{id},suppliers/{id}}` using `proc_api_ro`.
- **Verification:** Golden SQL accuracy fixture tests + currency-segregation tests + missing-denominator suppression tests.
