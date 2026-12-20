# Data Model: Phase 1 — Initial Foundation (12 Entities + Raw Artifact Lineage)

> **Adaptability Note:** All portal-specific identifiers (`source_natural_id`, `portal_reference_number`, `notice_number`, `decision_number`, `contract_number`, and exact enum code sets) are **PROVISIONAL — verify against live official payloads in Phase 2**. Natural keys use `(source_system, source_natural_id)` with `VARCHAR(255)` so any official ID format fits without schema breakage.

---

## 1. Schemas

- **`meta`**: Operational lineage, run auditing, checkpoints, failed records, raw artifact manifest.
- **`core`**: Normalized Serbian public procurement lifecycle entities.
- **`stg` & `mart`**: Empty schemas created by migration `0001_initial_foundation` for Phases 2 & 6.

*(Note: On SQLite isolated test runs where PostgreSQL schemas are unsupported, tables use `schema_translate_map={"meta": None, "core": None, "stg": None, "mart": None}` so identical ORM definitions run seamlessly. On PostgreSQL 16, true schemas `meta.*`, `core.*`, `stg.*`, `mart.*` are created.)*

---

## 2. Entity & Table Inventory

### A. `meta` Schema (Operational & Lineage)

| Entity | Table | Primary Key | Key Foreign Keys & Uniqueness | Purpose |
|--------|-------|-------------|-------------------------------|---------|
| **Ingestion runs** | `meta.ingestion_runs` | `id` (UUID) | Check on `status` (`RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `FAILED_DQ`) | Audit record of every batch/load execution and record counters. |
| **Raw artifacts** *(lineage companion)* | `meta.raw_artifacts` | `id` (UUID) | `run_id → meta.ingestion_runs.id`; `UNIQUE(source_system, entity_type, content_sha256)` | Immutable archive manifest linking disk files to DB rows. |
| **Ingestion checkpoints** | `meta.ingestion_checkpoints` | `(source_system, entity_type)` composite PK | `last_run_id → meta.ingestion_runs.id` | Tracks last committed cursor/timestamp for incremental ingestion. |
| **Failed ingestion records** | `meta.failed_ingestion_records` | `id` (INTEGER/BIGINT auto) | `run_id → meta.ingestion_runs.id`, `raw_artifact_id → meta.raw_artifacts.id` | Quarantines invalid/failed rows with error class, message, and raw payload. |

### B. `core` Schema (Procurement Lifecycle)

| Entity | Table | Primary Key | Cardinality & Key Constraints | Value Field Distinction |
|--------|-------|-------------|-------------------------------|-------------------------|
| **Companies** | `core.companies` | `id` (UUID) | `UNIQUE(source_system, source_natural_id)`; indexed `pib` (CHAR/VARCHAR 9), `mb` (VARCHAR 8); `is_contracting_authority`, `is_economic_operator` booleans | N/A |
| **Tenders** | `core.tenders` | `id` (UUID) | `UNIQUE(source_system, source_natural_id)`; `contracting_authority_id → core.companies.id` | **`estimated_value`** (`NUMERIC(18,2)`) |
| **Tender versions** | `core.tender_versions` | `id` (UUID) | `tender_id → core.tenders.id` (1:N, CASCADE); `UNIQUE(tender_id, version_number)`; `UNIQUE(tender_id, payload_sha256)` | Snapshot of `estimated_value` at version time |
| **Tender notices** | `core.tender_notices` | `id` (UUID) | `tender_id → core.tenders.id` (N:1, nullable for orphan safety); `UNIQUE(source_system, source_natural_id)` | N/A |
| **Tender lots** | `core.tender_lots` | `id` (UUID) | `tender_id → core.tenders.id` (1:N, CASCADE); `UNIQUE(tender_id, source_natural_id)` | **`estimated_value`** per lot (`NUMERIC(18,2)`) |
| **Tender documents** | `core.tender_documents` | `id` (UUID) | `tender_id`, `notice_id`, `contract_id` nullable FKs; `UNIQUE(source_system, source_natural_id)`; indexed `content_sha256` | N/A |
| **Tender bids** | `core.tender_bids` | `id` (UUID) | `tender_id → core.tenders.id` (1:N), `lot_id → core.tender_lots.id` (nullable), `bidder_company_id → core.companies.id`; `UNIQUE(source_system, source_natural_id)` | **`bid_value`** (`NUMERIC(18,2)`) |
| **Tender awards** | `core.tender_awards` | `id` (UUID) | `tender_id` (nullable), `lot_id` (nullable), `winning_bid_id → core.tender_bids.id` (nullable), `winning_company_id → core.companies.id` (nullable); `UNIQUE(source_system, source_natural_id)` | **`awarded_value`** (`NUMERIC(18,2)`) |
| **Contracts** | `core.contracts` | `id` (UUID) | `tender_id` (nullable), `lot_id` (nullable), `award_id → core.tender_awards.id` (nullable), `contracting_authority_id → core.companies.id` (nullable), `supplier_company_id → core.companies.id` (nullable); `UNIQUE(source_system, source_natural_id)` | **`final_contract_value`** (`NUMERIC(18,2)`) |

---

## 3. Universal Lineage, Serbian Text & Temporal Columns

Every `core` lifecycle entity carries:
- `source_system VARCHAR(64) NOT NULL`
- `source_natural_id VARCHAR(255) NOT NULL`
- `source_url TEXT NULL`
- `payload_sha256 CHAR(64) NOT NULL`
- `last_run_id UUID NOT NULL FK → meta.ingestion_runs.id`
- `raw_artifact_id UUID NULL FK → meta.raw_artifacts.id`
- `first_seen_at_utc TIMESTAMPTZ NOT NULL`
- `last_seen_at_utc TIMESTAMPTZ NOT NULL`

All monetary fields pair with:
- `currency CHAR(3) NOT NULL DEFAULT 'RSD'` (CHECK length = 3, uppercase ISO 4217)
- `vat_basis VARCHAR(16) NOT NULL DEFAULT 'UNKNOWN'` (`VAT_EXCLUDED | VAT_INCLUDED | UNKNOWN`)
- `CHECK (<value_col> IS NULL OR <value_col> >= 0)`

Original Serbian text is preserved verbatim in `*_raw` columns (`UTF-8`); optional normalized search fields live separately in `*_normalized`.
