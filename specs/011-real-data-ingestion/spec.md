# Feature Specification: Phase 11 — Real Data Ingestion, Data Quality & Procurement Lifecycle

**Spec ID:** `011-real-data-ingestion`  
**Phase:** Phase 11  
**Status:** `IN_PROGRESS`  
**Last Updated:** 2026-12-21  

## 1. Objective
Populate Nadmaši.me with real, legally authorized procurement data from verified open APIs (**TED Europa Search API v3** and **World Bank Procurement Notices / Projects API**), reconstruct canonical procurement lifecycles, perform explainable cross-source entity resolution with a manual review queue, enforce automated data quality checks, expose real database metrics in the administrative dashboard, and construct a 100-question candidate evaluation corpus grounded in real ingested documents.

## 2. Hard Constraints
- Zero circumvention of `robots.txt`, authentication, or rate limits (`jnportal.ujn.gov.rs` remains restricted; `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` stay `BLOCKED_EXTERNAL`).
- Zero fabrication of procurement data, coverage metrics, or human evaluation approvals (`P9-T05` / `P9C-T03` stay `BLOCKED_HUMAN_REVIEW`).
- Clearly distinguish Serbian domestic procurement from international procurement involving Serbia (`CURRENT_INTERNATIONAL` vs `HISTORICAL` vs `USER_PROVIDED`).
- Non-destructive migrations only; preserve all 74 existing passing tests.

## 3. Definition of Done
- Authorized real procurement notices from TED Europa v3 and World Bank (Serbia) are ingested into live PostgreSQL 16.14, validated, deduplicated, lifecycle-reconstructed, entity-resolved, and exposed via the live FastAPI backend and frontend dashboard.
