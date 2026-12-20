# Phase 9 Baseline Analysis & Target Medallion Architecture

**Date:** 2026-12-21  
**Status:** `PROPOSED — AWAITING USER APPROVAL (NO IMPLEMENTATION STARTED)`  

---

## 1. Actual Measured Baseline (Honest Telemetry Audit)

| Metric | Measured Value (Current Workspace) | Production Telemetry Status |
|--------|------------------------------------|-----------------------------|
| **Backend codebase** | `68` Python files / `6,202` LOC | Measured |
| **Test suite** | `24` test files; `60 passed, 1 skipped, 0 failed` (`25.95s` SQLite) | Measured |
| **Frontend codebase** | `11` TypeScript/CSS/HTML files (`React + Vite`) | Measured (`npm build` pending network) |
| **OpenAPI surface** | `18` endpoints (`docs/openapi.json`, `70,142` B) | Measured |
| **Captured official data** | `4` files / `1,840` B (`data.gov.rs` `sodl` CSV codebooks) | Measured |
| **Synthetic test data** | `1` bundle / `8,421` B (`SYNTHETIC` only) | Measured |
| **Live 2026 ingestion volume** | `0` live tenders ingested (`jnportal` `robots.txt Disallow: /`) | **NOT YET MEASURED** |
| **Daily ingestion duration (PG16)** | N/A | **NOT YET MEASURED** |
| **API P95 query latency (PG16)** | N/A | **NOT YET MEASURED** |
| **Document/OCR workload volume** | N/A (0 live PDFs downloaded) | **NOT YET MEASURED** |
| **Operating cost & SLA reliability** | \$0 local dev | **NOT YET MEASURED** |

> **Architectural Verdict:** Because **zero live 2026 volume, latency, or OCR bottlenecks have been measured yet**, introducing MinIO/S3, dbt, Prefect/Airflow, or distributed document workers *today* would add operational complexity and cost with zero measured return. Below is the target **evolution architecture** paired with **explicit quantitative triggers** justifying when each component turns on.

---

## 2. Target Medallion Architecture (Bronze → Silver → Gold)

```mermaid
flowchart LR
    subgraph Bronze["Bronze Layer (Immutable Raw)"]
        RAW_LOC["MVP: Local Raw Store\n(data/raw/ + data/documents/)"]
        RAW_S3["Scale-Up Trigger: S3 / MinIO\n(> 200 GB or multi-host workers)"]
        META[("meta schema\ningestion_runs, raw_artifacts,\ncheckpoints, failed_records")]
    end

    subgraph Silver["Silver Layer (Validated & Versioned)"]
        STG[("stg schema\nraw JSONB + hashes")]
        CORE[("core schema\n3NF lifecycle, tender_versions,\ndocument_extractions, field_provenance")]
        DBT_S["Scale-Up Trigger: dbt-postgres\n(> 15 SQL models / team analysts)"]
    end

    subgraph Gold["Gold Layer (Analytical Marts & Search)"]
        MART[("mart schema\nspend, supplier, buyer,\ncompetition & risk indicators")]
        FTS["PostgreSQL TSVECTOR (GIN)\nCyrillic + Latin FTS"]
        VEC["PostgreSQL pgvector\nchunk embeddings + citations"]
    end

    subgraph Orch["Orchestration & Workers"]
        CRON["MVP: OS Cron / Task Scheduler\n(07:00 Europe/Belgrade)"]
        PREF["Scale-Up Trigger: Prefect / Airflow\n(> 15 interdependent DAGs)"]
        WORK["Optional Trigger: Doc/OCR Workers\n(nightly OCR > 2h window)"]
    end

    CRON --> RAW_LOC
    PREF -. trigger .-> RAW_S3
    RAW_LOC --> META
    RAW_LOC --> STG
    STG --> CORE
    DBT_S -. trigger .-> MART
    CORE --> MART
    CORE --> FTS
    CORE --> VEC
    WORK -. trigger .-> CORE
```

---

## 3. Infrastructure Introduction Gates (No Premature Infra)

| Component | Current MVP (Phases 1–8) | Target Role (Phase 9+) | Quantitative Trigger Required to Introduce |
|-----------|--------------------------|------------------------|--------------------------------------------|
| **Bronze: S3 / MinIO** | Local disk (`RawArtifactStore` seam) | Immutable versioned object store for raw JSON & tender PDFs/DOCX/XLSX | Archive exceeds `> 200 GB` OR multi-host workers need shared storage |
| **Silver/Gold: `dbt-postgres`** | Python/SQLAlchemy transforms | SQL lineage DAGs, schema tests, incremental `mart` models | `> 15` interdependent SQL marts OR dedicated analytics engineers join |
| **Orchestration: Prefect / Airflow** | OS Task Scheduler / cron + `BatchOrchestrator` | Visual DAG retries, SLA alerts, cross-source backfill graph | `> 15` scheduled jobs with cross-DAG dependencies OR multi-owner SLAs |
| **Historical Versioning** | **`core.tender_versions` & `core.document_versions` (already built)** | Full bitemporal SCD-2 snapshots if point-in-time regulatory audits needed | Legal/audit requirement for full historical replay by arbitrary past date |
| **Analytical Data Marts** | Live parameterized SQL in `analytics/service.py` | Materialized views (`mart.mv_*`) refreshed concurrently post-batch | API P95 analytical query latency exceeds `> 1.5 s` |
| **Full-Text Search** | `ILIKE` on normalized Latin columns | PostgreSQL `TSVECTOR` + GIN index over tenders & extracted documents | Search latency exceeds `> 300 ms` OR multi-word ranking needed |
| **Semantic Search (`pgvector`)** | Deferred | Multilingual Serbian Cyrillic/Latin chunk embeddings inside existing PG16 | Approved Wave 2 spec (`009b`/`009c`) + live document corpus available |
| **Distributed Doc/OCR Workers** | Sequential local adapters | Bounded parallel worker pool (Celery/Redis or subprocess queue) | Nightly PDF/OCR extraction exceeds `> 2 h` processing window |

---

## 4. Non-Negotiable AI Traceability & Safety Rules

1. Every AI-extracted field, answer, or summary **must** cite `(tender_id, document_id, page_number | sheet_name, source_url, quoted_excerpt)`.
2. Zero ungrounded generation: post-check rejects any price, bidder identity, PIB/MB, or eligibility claim not backed by an exact retrieved record/chunk.
3. Statistical risk indicators are **non-accusatory**, publish exact formulas + thresholds, and display `data_completeness_score` so missing official disclosures never appear as "risk."
4. Mandatory PII redaction (JMBG, personal emails, phone numbers) before calling any external LLM API (per [docs/security-requirements.md](./security-requirements.md)).
