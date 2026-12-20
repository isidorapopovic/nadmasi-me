# ADR-0006: Staged Phase 9 Architecture Evolution & AI Traceability Gate

**Status:** Proposed (Awaiting User Approval)  
**Date:** 2026-12-21  
**Deciders:** Project Owner / Technical Lead  

## Context

Phase 9 introduces advanced analytics, full-text/semantic search, and AI capabilities alongside candidate enterprise tooling (S3/MinIO, dbt, Airflow/Prefect, distributed document workers). However, actual production telemetry (live 2026 volumes, OCR load, API P95 latency) is **not yet measured** because `jnportal.ujn.gov.rs/robots.txt` blocks automated scraping and Docker Desktop PG16 has not yet run live production workloads.

## Decision

1. **Keep infrastructure staged behind measured triggers:** Do **not** deploy MinIO, Airflow/Prefect, dbt, or distributed worker queues until live Phase 2–8 telemetry breaches the explicit thresholds in [docs/phase9-baseline-and-architecture.md](../phase9-baseline-and-architecture.md).
2. **Stay inside PostgreSQL 16 for Gold/Search Wave 1–2:** Use `mart` materialized views, PostgreSQL `TSVECTOR` (GIN), and `pgvector` inside the existing database before considering any external search/vector cluster.
3. **Mandate verifiable source traceability on all AI outputs:** Every answer, eligibility extraction, or risk flag must carry `(tender_id, document_id, page_number | sheet_name, quoted_excerpt)` and fail closed if grounding verification fails.

## Options Considered

| Option | Complexity | Cost | Risk |
|--------|------------|------|------|
| **A. Immediate Full Stack (MinIO + dbt + Airflow + Celery + Vector DB)** | Very High | High | Severe over-engineering on unmeasured workload |
| **B. Staged PG16-First Evolution + Trigger-Gated Infra — *Recommended*** | Low–Medium | Low | Minimal; existing seams allow smooth upgrades |

## Consequences

- **Easier:** Faster delivery of high-value analytics (`009a`) and FTS/hybrid search (`009b`); zero speculative infra bills.
- **Harder:** Requires recording real metrics once live 2026 authorized data arrives so trigger gates are evaluated objectively.
