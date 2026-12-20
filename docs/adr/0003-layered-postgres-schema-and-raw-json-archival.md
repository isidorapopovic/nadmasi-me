# ADR-0003: Layered PostgreSQL Schemas & Immutable Raw JSON Archival

**Status:** Proposed  
**Date:** 2026-12-20  
**Deciders:** Project Owner / Technical Lead  

## Context

Public procurement portals evolve their fields, occasionally publish clerical corrections, and require strong auditability and lineage so downstream analytics can trace every reported contract value back to its exact official source snapshot. We must guarantee idempotency and safe replay after parser bug fixes without re-scraping portals.

## Decision

Store every fetched payload immutably on local disk (`data/raw/{source}/{entity}/{YYYY}/{MM}/{DD}/{natural_id}_{sha256_prefix}.{ext}`) registered in `meta.raw_artifacts`, and organize PostgreSQL 16+ into **four dedicated schemas**:
- `meta` (runs, artifact manifests, watermarks, quarantine, DQ checks)
- `stg` (replayable JSONB staging + `payload_sha256`)
- `core` (normalized 3NF lifecycle tables + append-only status/amendment history)
- `mart` (materialized analytical views)

## Options Considered

### Option A: Direct-to-Core Overwrite Tables (No Raw Archive)
| Dimension | Assessment |
|-----------|------------|
| Complexity | Low |
| Cost | Low |
| Auditability / Replay | Very Poor (parser bugs lose source data permanently) |
| Risk | High |

### Option B: Cloud Data Lakehouse (S3 + Parquet + Iceberg/Delta + dbt)
| Dimension | Assessment |
|-----------|------------|
| Complexity | High |
| Cost | Medium–High |
| Auditability / Replay | Excellent |
| MVP Fit | Poor (violates MVP simplicity constraint) |

### Option C: Immutable Local Raw Archive + 4-Schema PostgreSQL ELT — *Recommended*
| Dimension | Assessment |
|-----------|------------|
| Complexity | Low–Medium |
| Cost | Low |
| Auditability / Replay | Excellent (full lineage + re-transform without re-fetching) |
| MVP Fit | Excellent |

## Trade-off Analysis

Option C achieves lakehouse-grade lineage, quarantine safety, and replayability using zero extra infrastructure beyond local disk and PostgreSQL schemas. Putting `RawArtifactStore` behind a protocol seam ensures a painless move to S3/MinIO later.

## Consequences

- **Easier:** Bug-fix replays (`reprocess-raw`), clear RBAC (`proc_api_ro` sees only `core`+`mart`), safe schema evolution, zero silent history loss.
- **Harder:** Slightly more disk usage for raw files and staging JSONB (mitigated by SHA-256 deduplication and retention/compression policies in Phase 8).
- **Revisit When:** Raw + document storage exceeds comfortable single-host disk/backup capacity (e.g., `> 200 GB`), triggering migration of `RawArtifactStore` adapter to S3/MinIO.

## Action Items

1. [ ] Implement 4-schema Alembic migration in `P1-T05`.
2. [ ] Implement atomic `LocalRawArtifactStore` with SHA-256 hashing in `P1-T06`.
