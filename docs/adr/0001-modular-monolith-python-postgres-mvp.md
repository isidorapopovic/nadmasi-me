# ADR-0001: Modular Monolith with Python & PostgreSQL for MVP

**Status:** Proposed  
**Date:** 2026-12-20  
**Deciders:** Project Owner / Technical Lead  

## Context

We are building a Serbian Public Procurement Intelligence Platform covering notices, procedures, lots, amendments, documents, bidders, offers, award decisions, and contracts. Early-stage data volumes for a single national portal (tens to low hundreds of thousands of notices/contracts per year) are modest, while schema discovery and data quality verification are the dominant engineering risks. The user explicitly prohibited unnecessary distributed infrastructure during MVP.

## Decision

Build the MVP (Phases 1–3, extensible through Phase 9) as a **Python 3.12+ modular monolith** backed by a **single-node PostgreSQL 16+ database**, **SQLAlchemy 2.0 + Alembic + Pydantic v2**, **local immutable raw JSON/file storage**, and **OS-native daily batch scheduling** (Windows Task Scheduler or Linux cron/systemd).

## Options Considered

### Option A: Modular Monolith (Python + PostgreSQL + Local Raw Store + OS Cron) — *Recommended*
| Dimension | Assessment |
|-----------|------------|
| Complexity | Low |
| Cost | Low (runs locally or on a single modest VM) |
| Scalability | Sufficient for 10+ years of Serbian procurement relational volume |
| Team familiarity | High (standard Python data engineering stack) |

**Pros:** Fastest path to real verified data; trivial local debugging and ACID transactions; zero distributed failure modes; clean seams allow future upgrades.  
**Cons:** Single-node failure domain; manual scaling if OCR/LLM workloads surge; OS scheduler lacks a built-in DAG UI.

### Option B: Distributed Stack (Kafka + Spark + Airflow + Kubernetes + Microservices)
| Dimension | Assessment |
|-----------|------------|
| Complexity | Very High |
| Cost | High (infra + operational burden) |
| Scalability | Massive (grossly oversized for national portal batch data) |
| Team familiarity | Medium / high ops overhead |

**Pros:** Built for streaming high-velocity big data and large multi-team orgs.  
**Cons:** Months of plumbing before ingesting a single real tender; violates MVP simplicity constraint; offers zero advantage over PostgreSQL batch ELT at this volume.

## Trade-off Analysis

The bottleneck in public procurement intelligence is **source verification, entity resolution, Serbian dual-script normalization, and document parsing quality** — not compute throughput. Choosing Option A minimizes incidental complexity so engineering effort goes straight into verified data fidelity and testable seams (`RawArtifactStore`, `SourceExtractor`, `DocumentParser`).

## Consequences

- **Easier:** Local setup via `uv` + Docker PostgreSQL; atomic transactions; fast Pytest integration tests; zero orchestration overhead.
- **Harder:** High-throughput OCR/AI jobs in Phases 5/9 may require careful batching or worker concurrency limits.
- **Revisit When:** Any quantitative trigger in `docs/architecture.md §6` is hit (e.g., `> 500 GB` tabular data, `> 15` interdependent DAGs, `> 200 req/s` API load, `>= 99.9%` HA SLA).

## Action Items

1. [ ] Approve ADR-0001 alongside Phase 0 governance package.
2. [ ] Implement Phase 1 package structure (`src/procurement_intel/`) and PostgreSQL 16 Docker Compose setup.
