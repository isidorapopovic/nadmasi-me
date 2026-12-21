# Implementation Plan: Phase 11 — Real Data Ingestion, Data Quality & Procurement Lifecycle

**Spec:** [spec.md](./spec.md)  
**Architecture Decision:** Retain existing PostgreSQL 16 + Python modular monolith + OS-native scheduler (Constitution §1 — no Airflow/Kafka/Redis).

## 1. Schema Extension (Non-Destructive Migration `0005_phase11_lifecycle_and_er`)
- `core.procurement_lifecycle_events` — canonical lifecycle stage timeline with observed dates, source evidence JSON, confidence, and SHA-256 deduplication.
- `core.entity_resolution_candidates` — explainable company match candidates with confidence score, matching evidence JSON, and manual review queue status (`PENDING_REVIEW`, `APPROVED_MERGE`, `REJECTED`).
- `meta.data_quality_reports` — persistent per-run DQ execution summaries and actionable failure metrics.

## 2. Ingestion & Enrichment Pipeline (10 Steps)
1. Source discovery (`TedEuAdapter` paginated backfill + `WorldBankProcurementAdapter`)
2. Data extraction with exponential backoff + jitter & checkpoint resume
3. Immutable raw storage (`LocalRawArtifactStore` + `meta.raw_artifacts`)
4. Pydantic v2 schema validation & quarantine routing
5. Canonical normalization (Serbian Latin/Cyrillic + ISO currency)
6. Deterministic cross-source entity resolution (auto-link exact PIB/MB; queue ambiguous matches)
7. Deduplication (`source_system`, `source_natural_id`, `payload_sha256`)
8. Transactional PostgreSQL 16 loading
9. Automated Data Quality verification (`meta.data_quality_reports`)
10. Materialized view analytics refresh (`mart.mv_*`)

## 3. UI, Corpus & Verification
- Expose live DB DQ/coverage/ER queue metrics via `/api/v1/admin/dq-coverage` and `AdminPage.tsx`.
- Generate 100 unverified candidate evaluation questions linked to real ingested TED/WB notices (`data/eval/phase11_real_candidate_questions.json`).
- Execute live ingestion into PostgreSQL 16.14, run full pytest + idempotency + frontend build + Bandit, and publish all required Phase 11 reports.
