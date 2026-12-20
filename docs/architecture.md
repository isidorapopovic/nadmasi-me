# System Architecture — Serbian Public Procurement Intelligence Platform

**Status:** Proposed (Phase 0 — Awaiting Approval)  
**Style:** Modular Monolith + Layered Batch ELT + Clean Adapter Seams  
**Last Updated:** 2026-12-20  

---

## 1. Architectural Principles & Constraints

- **Simple, boring, reliable MVP:** One Python codebase (`src/procurement_intel/`), one PostgreSQL 16+ database, one local immutable raw file store (`data/raw/`), and OS-native daily batch scheduling.
- **No distributed bloat in MVP:** Kafka, Spark, Kubernetes, Redis, Airflow, and microservices are explicitly excluded unless a quantitative evolution trigger (Section 6) is met and approved via ADR.
- **Reproducible by construction:** Official raw responses and open data files are archived immutably before parsing so every database row can be rebuilt or re-transformed after parser fixes without re-querying external portals.
- **Honest separation of facts vs assumptions:** All `jnportal.ujn.gov.rs` endpoints, pagination rules, and schemas are treated as `UNVERIFIED — verify in Phase 2`. The architecture isolates source-specific logic behind the `SourceExtractor` seam so Phase 2 findings drop in cleanly.

---

## 2. High-Level Component & Data Flow Architecture

```mermaid
flowchart LR
    subgraph Sources["Official External Sources (Read-Only, Rate-Limited)"]
        OD["data.gov.rs\nOpen Data API & CSV/ZIP\n(KJN Oglasi & Šifarnici)"]
        JP["jnportal.ujn.gov.rs\nNotices / Procedures / Awards\nContracts / EO Registry\n(UNVERIFIED until Phase 2)"]
    end

    subgraph Ingestion["Python Modular Monolith (Batch CLI)"]
        EX["SourceExtractor Adapters\n(requests / Open Data / Playwright*)"]
        RAW["RawArtifactStore\n(data/raw/... + SHA-256)"]
        STG["StagingLoader\n(Pydantic v2 + Quarantine)"]
        TR["Domain Transformer\n(Idempotent Upsert + Lifecycle)"]
        DQ["Data Quality Runner\n(Circuit Breaker)"]
        DOC["DocumentPipeline (Phase 5)\n(PDF / DOCX / XLSX / OCR)"]
    end

    subgraph PG["PostgreSQL 16+ (4 Schemas)"]
        META[("meta\nruns, artifacts, watermarks,\nquarantine, dq_checks")]
        STGS[("stg\nraw JSONB + hashes")]
        CORE[("core\n3NF procurement lifecycle\n+ status history")]
        MART[("mart\nmaterialized views\n(Phase 6)")]
    end

    subgraph Serving["Serving & Analytics (Phases 6–9)"]
        API["FastAPI Backend\n(proc_api_ro, read-only)"]
        UI["Frontend Dashboard\n(React + TS + Vite)"]
        AI["Semantic Search & AI\n(pgvector + citations, P9)"]
    end

    OD --> EX
    JP --> EX
    EX --> RAW
    RAW --> META
    RAW --> STG
    STG --> STGS
    STG --> META
    STGS --> DQ
    DQ --> TR
    TR --> CORE
    TR --> META
    CORE --> DOC
    DOC --> CORE
    CORE --> MART
    MART --> API
    CORE --> API
    API --> UI
    CORE --> AI
    AI --> API
```

*\*Playwright adapter is implemented **only** if Phase 2 verification proves official APIs/Open Data/plain HTTP cannot lawfully and reliably retrieve required public fields.*

### ASCII Fallback Overview

```text
[data.gov.rs CSV/API] + [jnportal.ujn.gov.rs (verified P2)]
        │ (rate-limited, allowlisted, identifiable User-Agent)
        ▼
[SourceExtractor] ──▶ [RawArtifactStore: data/raw/ + meta.raw_artifacts]
        │
        ▼
[StagingLoader + Pydantic v2] ──(invalid)──▶ [meta.quarantine_records]
        │ (valid)
        ▼
[stg.* JSONB tables] ──▶ [DQ Circuit Breaker] ──▶ [core.* 3NF + history]
                                                         │
                         [Phase 5: DocumentPipeline] ────┤
                                                         ▼
                                                   [mart.* views]
                                                         │
                                                         ▼
                                         [FastAPI (proc_api_ro)] ──▶ [UI / Phase 9 AI]
```

---

## 3. Target Python Package Structure (Implemented Starting Phase 1)

```text
src/procurement_intel/
├── config/          # pydantic-settings environment config, allowlists, thresholds
├── logging/         # structured JSON logging with run_id context
├── db/              # SQLAlchemy 2.0 engine, session factories, base models, schema constants
├── storage/         # RawArtifactStore protocol + LocalRawArtifactStore adapter
├── sources/         # SourceExtractor protocol + HTTP client/rate-limiter + Open Data / Portal adapters
├── ingestion/       # Watermark manager, StagingLoader, retry queue, batch orchestrator
├── transform/       # Pydantic v2 staging schemas, Serbian normalizers, core upserts, reconciliation
├── quality/         # DQ rule definitions, PIB/MB/CPV validators, batch circuit breaker
├── documents/       # (Phase 5) allowlisted downloader + PDF/DOCX/XLSX/OCR parsers
├── analytics/       # (Phase 6/9) mart refresh, SQL query modules, Phase 9 hybrid search & AI
├── api/             # (Phase 6) FastAPI app, dependencies, routers, Pydantic response models
└── cli/             # Typer/Click/argparse CLI entrypoint (`procurement-intel`)
```

---

## 4. Deep Modules & Architectural Seams

Following the `codebase-design` skill, each boundary sits at a **real seam** enabling independent unit testing and future replacement without rewriting domain logic:

| Seam / Protocol | Module Interface | MVP Adapter | Future Replacement Trigger |
|-----------------|------------------|-------------|----------------------------|
| `RawArtifactStore` | `put(source, entity, natural_id, payload_bytes, metadata) -> ArtifactRef`, `get(artifact_id) -> bytes`, `exists(sha256) -> bool` | `LocalRawArtifactStore` (`data/raw/` atomic temp→fsync→rename) | S3 / MinIO when raw + document archive exceeds single-disk backup comfort (e.g., > 200 GB). |
| `SourceExtractor` | `fetch_batch(window: TimeWindow, cursor: str \| None) -> Iterator[RawRecord]` | `DataGovRsExtractor` + verified `JnPortalExtractor` | Additional official registries (e.g., APR, Treasury) or official OCDS feed. |
| `DocumentParser` | `extract(path: Path, mime_type: str) -> ExtractionResult` | Local `pypdf`/`pdfplumber` + optional `pytesseract` + `python-docx`/`openpyxl` | External worker queue only if OCR throughput exceeds nightly window. |
| `BatchOrchestrator` | `run_daily(as_of_date) -> RunSummary`, `backfill(start, end) -> RunSummary`, `reprocess(run_id) -> RunSummary` | CLI invoked by Windows Task Scheduler / Linux cron | Prefect/Airflow only if DAG count exceeds ~15 interdependent jobs. |

---

## 5. Non-Functional Requirements & Scale Estimates

| Dimension | Planning Estimate / Target | Rationale |
|-----------|---------------------------|-----------|
| **Expected Annual Volume** | Tens of thousands to low hundreds of thousands of notices/contracts/year (exact count to be measured in Phase 2 against `data.gov.rs`). | Single-node PostgreSQL 16+ easily handles 10M+ relational rows with proper B-tree/GIN indexes. |
| **Database Storage (5-Year Horizon)** | Estimated `< 20 GB` relational (`meta` + `stg` + `core` + `mart`) excluding binary PDFs/documents. | Document binaries dominate storage; Phase 5 enforces configurable disk quotas and SHA-256 dedup. |
| **Daily Batch Runtime Budget** | `< 30 min` for daily incremental sync (excluding initial historical backfill and heavy OCR). | Off-peak scheduling respects public portal capacity. |
| **Portal Politeness** | Default `<= 1 req/sec` per host; exponential backoff on HTTP 429/503; configurable cap. | Avoids placing undue load on public government infrastructure. |
| **API Read Latency (Phase 6)** | P95 `< 300 ms` for paginated list/detail queries; `< 1.5 s` for complex `mart`/analytical queries. | Achieved with indexed `core` + materialized `mart` views. |
| **RPO / RTO (Phase 8)** | Daily automated `pg_dump` + checksummed raw archive backup (`RPO <= 24h`, `RTO <= 2h`). | Reproducible from `data/raw/` even after total DB loss. |
| **Availability** | Single-node deployment; read-only API stays up even if a nightly batch fails. | Batch isolation: failed runs never corrupt committed `core` or `mart` views. |

---

## 6. Deferred Technologies & Explicit Evolution Triggers

| Excluded in MVP | Allowed **Only** When (Requires New ADR + User Approval) |
|-----------------|----------------------------------------------------------|
| **Apache Kafka** | Multiple independent real-time event consumers require sub-second streaming ingestion from a streaming official API (currently none verified). |
| **Apache Spark** | Dataset exceeds single-node PostgreSQL/Pandas memory comfortably (`> 500 GB` tabular) or full-history transforms take `> 4 hours`. |
| **Kubernetes** | HA multi-AZ SLA (`>= 99.9%`), multi-team microservices, or autoscaling dozens of stateless workers. |
| **Redis** | Measured API read load exceeds PostgreSQL + `mart` capacity (`> 200 req/s` sustained) or distributed rate-limiting across multiple API replicas is needed. |
| **Apache Airflow** | `> 15` interdependent DAGs requiring cross-DAG backfills, SLA alerting UI, and multi-owner scheduling beyond OS cron/Task Scheduler + `meta.ingestion_runs`. |
| **Microservices** | Distinct teams with independent deployment cadences or isolated regulatory/scaling boundaries (e.g., GPU-backed OCR/LLM service in Phase 9+). |
