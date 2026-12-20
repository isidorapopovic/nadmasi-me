# Data Model — PostgreSQL 16+ Layered Architecture

**Status:** Provisional Design (Phase 0 — Awaiting Approval)  
**Target Engine:** PostgreSQL **16+** (`UTF-8`, UTC `TIMESTAMPTZ`, `NUMERIC(18,2)`)  
**Alignment:** Serbian Public Procurement lifecycle concepts + conceptual OCDS alignment  

> **Honesty Tag Legend:**  
> - **`CORE-CONFIRMED`**: Structural, lineage, operational, or legally standardized Serbian fields (e.g., PIB 9-digit, MB 8-digit, CPV 8-digit, `NUMERIC(18,2)` money, SHA-256 lineage).  
> - **`PROVISIONAL — verify in Phase 2`**: Portal-specific natural IDs, enum values, optional metadata columns, and exact offer/bidder visibility rules. These **must** be validated against real `data.gov.rs` and `jnportal.ujn.gov.rs` payloads in Task `P2-T02` before Alembic migrations freeze them.

---

## 1. Schema Layer Overview

| Schema | Purpose | Writer Role | Reader Role(s) |
|--------|---------|-------------|----------------|
| `meta` | Ingestion runs, immutable raw artifact manifests, watermarks, quarantine, DQ checks | `proc_ingestor` | `proc_ingestor` (admin ops) |
| `stg` | Replayable JSONB staging records validated by Pydantic v2 prior to promotion | `proc_ingestor` | `proc_ingestor` |
| `core` | Normalized 3NF procurement lifecycle tables, entity identities, append-only history, documents | `proc_ingestor` | `proc_ingestor`, `proc_api_ro` |
| `mart` | Pre-aggregated materialized views / summary tables for fast analytical API & dashboard queries | `proc_ingestor` | `proc_ingestor`, `proc_api_ro` |

---

## 2. Entity-Relationship Overview (Core Lifecycle)

```mermaid
erDiagram
    CONTRACTING_AUTHORITIES ||--o{ PROCUREMENTS : conducts
    PROCUREMENTS ||--o{ PROCUREMENT_LOTS : divides_into
    PROCUREMENTS ||--o{ NOTICES : publishes
    PROCUREMENTS ||--o{ PROCUREMENT_AMENDMENTS : modifies
    PROCUREMENTS ||--o{ PROCUREMENT_STATUS_HISTORY : tracks
    PROCUREMENTS ||--o{ OFFERS : receives
    PROCUREMENT_LOTS ||--o{ OFFERS : receives_for_lot
    OFFERS ||--o{ OFFER_BIDDERS : submitted_by
    ECONOMIC_OPERATORS ||--o{ OFFER_BIDDERS : participates_as
    PROCUREMENTS ||--o{ AWARD_DECISIONS : results_in
    PROCUREMENT_LOTS ||--o{ AWARD_DECISIONS : awarded_per_lot
    AWARD_DECISIONS ||--o{ CONTRACTS : leads_to
    CONTRACTS ||--o{ CONTRACT_SUPPLIERS : signed_with
    ECONOMIC_OPERATORS ||--o{ CONTRACT_SUPPLIERS : supplies
    CONTRACTS ||--o{ CONTRACT_AMENDMENTS : amended_by
    PROCUREMENTS ||--o{ DOCUMENTS : attaches
    DOCUMENTS ||--o{ DOCUMENT_EXTRACTIONS : parsed_into
    CPV_CODES ||--o{ PROCUREMENTS : classifies
```

---

## 3. Schema 1: `meta` (Lineage, Operations & Data Quality) — `CORE-CONFIRMED`

| Table | Key Columns | Constraints / Notes |
|-------|-------------|---------------------|
| `meta.ingestion_runs` | `id` (UUID PK), `run_type` (`daily`, `backfill`, `reprocess`, `enrichment`, `documents`, `mart_refresh`), `source_system`, `entity_type`, `status` (`RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `FAILED_DQ`), `window_start`, `window_end`, `started_at_utc`, `finished_at_utc`, `records_fetched`, `records_staged`, `records_upserted`, `records_quarantined`, `error_summary` (JSONB), `parser_version`, `git_commit` | Audit spine of every batch run. |
| `meta.raw_artifacts` | `id` (UUID PK), `run_id` (FK), `source_system`, `entity_type`, `source_natural_id`, `source_url`, `http_status`, `content_type`, `byte_size`, `content_sha256` (CHAR(64)), `storage_path`, `fetched_at_utc`, `encoding_detected` | `UNIQUE(source_system, entity_type, content_sha256)` or indexed lookup to avoid duplicate storage. |
| `meta.watermarks` | `source_system` (PK part), `entity_type` (PK part), `last_successful_cursor`, `last_successful_published_at_utc`, `last_run_id` (FK), `updated_at_utc` | Advanced **only** after atomic `stg → core` commit succeeds. |
| `meta.quarantine_records` | `id` (BIGSERIAL PK), `run_id` (FK), `raw_artifact_id` (FK nullable), `source_system`, `entity_type`, `source_natural_id`, `error_class`, `error_message`, `raw_snippet` (JSONB), `status` (`OPEN`, `RETRIED`, `RESOLVED`, `IGNORED`), `retry_count`, `created_at_utc`, `resolved_at_utc` | Isolates bad records without crashing valid batch rows. |
| `meta.data_quality_checks` | `id` (BIGSERIAL PK), `run_id` (FK), `rule_id`, `dimension` (`completeness`, `validity`, `uniqueness`, `referential`, `temporal`, `financial`), `severity` (`INFO`, `WARN`, `BLOCK`), `checked_count`, `failed_count`, `failure_rate`, `passed` (BOOLEAN), `details` (JSONB), `executed_at_utc` | Feeds batch circuit breaker & monitoring dashboard. |

---

## 4. Schema 2: `stg` (Replayable Staging) — `CORE-CONFIRMED` Structure

Common envelope for all staging tables (`stg.stg_notices`, `stg.stg_procedures`, `stg.stg_awards`, `stg.stg_contracts`, `stg.stg_economic_operators`, `stg.stg_documents`, `stg.stg_codebooks`):

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGSERIAL PK | Staging row ID |
| `run_id` | UUID FK → `meta.ingestion_runs` | Originating batch run |
| `raw_artifact_id` | UUID FK → `meta.raw_artifacts` | Immutable raw file link |
| `source_system` | VARCHAR(64) NOT NULL | e.g., `data_gov_rs`, `jnportal` |
| `source_entity_type` | VARCHAR(64) NOT NULL | e.g., `notice`, `procedure`, `award`, `contract` |
| `source_natural_id` | VARCHAR(255) NOT NULL | Natural identifier from source payload |
| `payload_jsonb` | JSONB NOT NULL | Parsed raw structure preserving original field names |
| `payload_sha256` | CHAR(64) NOT NULL | Canonical JSON SHA-256 for diff/no-op detection |
| `source_updated_at_utc` | TIMESTAMPTZ NULL | Source modification timestamp if provided |
| `ingested_at_utc` | TIMESTAMPTZ NOT NULL | Ingestion timestamp |
| `promotion_status` | VARCHAR(24) NOT NULL | `PENDING`, `PROMOTED`, `UNCHANGED`, `QUARANTINED`, `FAILED` |

Index: `UNIQUE(source_system, source_entity_type, source_natural_id, payload_sha256)` ensures exact replay idempotency.

---

## 5. Schema 3: `core` (Normalized Lifecycle Entities)

### 5.1 Reference Tables (Phase 1)

| Table | Key Columns | Tag |
|-------|-------------|-----|
| `core.cpv_codes` | `cpv_code` (VARCHAR(10) PK, e.g. `45000000-7`), `code_8digit`, `parent_code`, `level` (SMALLINT), `label_sr_raw`, `label_sr_latn`, `label_en`, `is_active` | `CORE-CONFIRMED` |
| `core.lookup_codes` | `id` (SERIAL PK), `domain` (`procedure_type`, `notice_type`, `procurement_status`, `contract_type`, `object_type`, `vat_basis`), `source_system`, `source_code`, `label_sr_raw`, `label_sr_latn`, `label_en`, `ocds_mapping` (nullable), `UNIQUE(domain, source_system, source_code)` | `CORE-CONFIRMED` container / values `PROVISIONAL` |

### 5.2 Actors (Phase 1 & Phase 4)

| Table | Key Columns | Tag |
|-------|-------------|-----|
| `core.contracting_authorities` | `id` (UUID PK), `source_system`, `source_natural_id`, `pib` (CHAR(9), indexed, nullable if missing), `mb` (CHAR(8), indexed, nullable), `legal_name_raw`, `legal_name_latn_norm`, `authority_type_code`, `city`, `municipality`, `region`, `address_raw`, `country_code` (default `RS`), `last_run_id`, `raw_artifact_id`, `first_seen_at_utc`, `last_seen_at_utc` | Core keys `CORE-CONFIRMED`; extra portal attributes `PROVISIONAL` |
| `core.economic_operators` | `id` (UUID PK), `source_system`, `source_natural_id`, `pib` (CHAR(9), indexed), `mb` (CHAR(8), indexed), `legal_name_raw`, `legal_name_latn_norm`, `country_code`, `city`, `address_raw`, `registry_status` (`PROVISIONAL`), `registered_at` (`PROVISIONAL`), `is_domestic` (BOOLEAN), `last_run_id`, `raw_artifact_id`, `first_seen_at_utc`, `last_seen_at_utc` | Core keys `CORE-CONFIRMED`; registry fields `PROVISIONAL` |

*Resolution Rule:* Match entities primarily on validated `(country_code = 'RS', pib)` and secondarily on `mb`. Preserve ambiguous entities separately until reconciliation (`P4-T06`) rather than risking false merges.

### 5.3 Procurements, Lots, Notices & Lifecycle (Phase 1–3)

| Table | Key Columns | Tag |
|-------|-------------|-----|
| `core.procurements` | `id` (UUID PK), `source_system`, `source_natural_id` (`UNIQUE(source_system, source_natural_id)`), `ocid` (nullable, future OCDS alignment), `portal_reference_number` (`PROVISIONAL`), `contracting_authority_id` (FK), `title_raw`, `title_latn_norm`, `description_raw`, `primary_cpv_code` (FK nullable), `object_type_code` (`goods`, `works`, `services`), `procedure_type_code`, `status_code`, `estimated_value` (`NUMERIC(18,2)`), `currency` (CHAR(3), default `RSD`), `vat_basis` (`VAT_EXCLUDED`, `VAT_INCLUDED`, `UNKNOWN`), `is_divided_into_lots` (BOOLEAN), `is_framework_agreement` (BOOLEAN), `published_date` (DATE), `submission_deadline_at_utc` (TIMESTAMPTZ), `submission_deadline_local_date` (DATE), `source_url`, `payload_sha256`, `last_run_id`, `raw_artifact_id`, `first_seen_at_utc`, `last_seen_at_utc` | Structural & money fields `CORE-CONFIRMED`; portal refs & exact flags `PROVISIONAL` |
| `core.procurement_lots` | `id` (UUID PK), `procurement_id` (FK), `source_system`, `source_natural_id`, `lot_number`, `title_raw`, `title_latn_norm`, `cpv_code` (FK nullable), `estimated_value` (`NUMERIC(18,2)`), `currency` (CHAR(3)), `vat_basis`, `status_code`, `last_run_id`, `raw_artifact_id` | `PROVISIONAL` field availability |
| `core.notices` | `id` (UUID PK), `procurement_id` (FK nullable for orphan safety prior to reconciliation), `source_system`, `source_natural_id` (`UNIQUE(source_system, source_natural_id)`), `notice_type_code`, `notice_number` (`PROVISIONAL`), `title_raw`, `published_at_utc`, `published_date_local`, `source_url`, `payload_sha256`, `last_run_id`, `raw_artifact_id` | `CORE-CONFIRMED` envelope; portal numbering `PROVISIONAL` |
| `core.procurement_amendments` | `id` (UUID PK), `procurement_id` (FK), `notice_id` (FK nullable), `source_system`, `source_natural_id`, `amendment_type`, `reason_raw`, `previous_deadline_at_utc`, `new_deadline_at_utc`, `previous_estimated_value`, `new_estimated_value`, `published_date_local`, `last_run_id`, `raw_artifact_id` | `PROVISIONAL — verify in Phase 2` |
| `core.procurement_status_history` | `id` (BIGSERIAL PK), `procurement_id` (FK), `old_status_code`, `new_status_code`, `old_deadline_at_utc`, `new_deadline_at_utc`, `old_estimated_value`, `new_estimated_value`, `observed_at_utc`, `run_id` (FK), `raw_artifact_id` (FK) | `CORE-CONFIRMED` append-only audit log |

### 5.4 Competition, Offers, Awards & Contracts (Phase 4 — `PROVISIONAL` until Phase 2 confirms public exposure)

| Table | Key Columns | Notes |
|-------|-------------|-------|
| `core.offers` | `id` (UUID PK), `procurement_id` (FK), `lot_id` (FK nullable), `source_system`, `source_natural_id`, `offer_price` (`NUMERIC(18,2)`), `currency` (CHAR(3)), `vat_basis`, `is_joint_bid` (BOOLEAN), `rank` (SMALLINT nullable), `status_code` (`SUBMITTED`, `ACCEPTED`, `REJECTED`, `WITHDRAWN`, `AWARDED`), `rejection_reason_raw`, `submitted_at_utc`, `last_run_id`, `raw_artifact_id` | `PROVISIONAL` — confirm whether non-winning bid prices are publicly published. |
| `core.offer_bidders` | `id` (UUID PK), `offer_id` (FK), `economic_operator_id` (FK), `role` (`LEAD`, `MEMBER`, `SUBCONTRACTOR`), `share_percent` (`NUMERIC(5,2)` nullable), `UNIQUE(offer_id, economic_operator_id, role)` | Supports consortiums & subcontractors cleanly. |
| `core.award_decisions` | `id` (UUID PK), `procurement_id` (FK nullable until reconciled), `lot_id` (FK nullable), `winning_offer_id` (FK nullable), `source_system`, `source_natural_id`, `decision_number`, `decision_date_local`, `decision_type` (`AWARD`, `CANCEL`, `SUSPEND`), `awarded_value` (`NUMERIC(18,2)`), `currency`, `vat_basis`, `total_offers_count` (INT nullable), `valid_offers_count` (INT nullable), `legal_basis_raw`, `source_url`, `last_run_id`, `raw_artifact_id` | Crucial for single-bidder and competition metrics. |
| `core.contracts` | `id` (UUID PK), `procurement_id` (FK nullable until reconciled), `lot_id` (FK nullable), `award_decision_id` (FK nullable), `contracting_authority_id` (FK nullable), `source_system`, `source_natural_id`, `contract_number`, `contract_type` (`CONTRACT`, `FRAMEWORK_AGREEMENT`), `signed_date_local`, `effective_from_date`, `effective_to_date`, `contracted_value` (`NUMERIC(18,2)`), `currency`, `vat_basis`, `status_code`, `source_url`, `last_run_id`, `raw_artifact_id` | Distinct from `award_decisions` per `GLOSSARY.md`. |
| `core.contract_suppliers` | `id` (UUID PK), `contract_id` (FK), `economic_operator_id` (FK), `role` (`CONTRACTOR`, `CONSORTIUM_MEMBER`, `SUBCONTRACTOR`), `UNIQUE(contract_id, economic_operator_id, role)` | Supports multi-supplier framework agreements & consortium contracts. |
| `core.contract_amendments` | `id` (UUID PK), `contract_id` (FK), `source_system`, `source_natural_id`, `annex_number`, `signed_date_local`, `previous_value` (`NUMERIC(18,2)`), `new_value` (`NUMERIC(18,2)`), `value_delta` (`NUMERIC(18,2)`), `previous_end_date`, `new_end_date`, `reason_raw`, `last_run_id`, `raw_artifact_id` | Tracks post-award value creep & extensions. |

### 5.5 Documents & Extractions (Phase 5) & AI Chunks (Phase 9)

| Table | Key Columns | Phase |
|-------|-------------|-------|
| `core.documents` | `id` (UUID PK), `procurement_id` (FK nullable), `notice_id` (FK nullable), `contract_id` (FK nullable), `award_decision_id` (FK nullable), `source_system`, `source_natural_id`, `document_category` (`TENDER_DOCS`, `NOTICE_PDF`, `AWARD_DECISION`, `CONTRACT`, `AMENDMENT`, `Q_AND_A`, `OTHER`), `original_filename`, `mime_type`, `source_url`, `local_storage_path`, `byte_size`, `content_sha256` (CHAR(64)), `download_status` (`PENDING`, `DOWNLOADED`, `SKIPPED_QUOTA`, `SKIPPED_TYPE`, `FAILED`, `FORBIDDEN`), `last_run_id`, `raw_artifact_id` | Phase 5 |
| `core.document_extractions` | `id` (UUID PK), `document_id` (FK), `extractor_engine` (`pypdf`, `pdfplumber`, `tesseract`, `python-docx`, `openpyxl`, `pandas`), `extractor_version`, `page_count`, `ocr_used` (BOOLEAN), `script_detected` (`CYRILLIC`, `LATIN`, `MIXED`, `UNKNOWN`), `extracted_text_raw`, `extracted_text_latn_norm`, `search_tsv` (`TSVECTOR`, GIN-indexed), `extracted_tables_jsonb`, `extraction_status` (`SUCCEEDED`, `PARTIAL`, `ENCRYPTED`, `FAILED`), `extracted_at_utc` | Phase 5 |
| `core.document_chunks` | `id` (UUID PK), `document_extraction_id` (FK), `chunk_index`, `page_number`, `chunk_text`, `token_count`, `embedding` (`VECTOR(dim)` — added via `pgvector` migration only in Phase 9), `embedding_model`, `created_at_utc` | Phase 9 (Deferred) |

---

## 6. Schema 4: `mart` (Analytical Read Models — Phase 6)

Materialized views refreshed atomically (`REFRESH MATERIALIZED VIEW CONCURRENTLY`) after daily batch commits:
1. `mart.mv_authority_spend_yearly` — total estimated vs contracted value, procedure counts, cancellation rate, single-bid rate per authority × year × currency.
2. `mart.mv_supplier_wins_summary` — contract counts, total awarded value, unique authorities served, primary CPVs per economic operator × year × currency.
3. `mart.mv_cpv_market_concentration` — top-N supplier share / HHI concentration index per 2-digit/4-digit CPV × year.
4. `mart.mv_single_bid_risk_indicators` — explainable statistical indicators (single bid, short deadline window, high contract amendment delta) with explicit `data_completeness_score` so missing data is never misinterpreted as risk.
5. `mart.mv_procurement_lifecycle_metrics` — median days notice→deadline, deadline→award, award→contract per procedure type & authority.

---

## 7. Indexing & Integrity Baseline

- B-tree unique indexes on every `(source_system, source_natural_id)` natural key.
- B-tree indexes on all FK columns, `published_date`, `submission_deadline_at_utc`, `status_code`, `primary_cpv_code`, `pib`, and `mb`.
- PostgreSQL `pg_trgm` GIN indexes on `title_latn_norm`, `legal_name_latn_norm` for fast Cyrillic/Latin-insensitive fuzzy search.
- `CHECK` constraints: `estimated_value >= 0`, `contracted_value >= 0`, `char_length(currency) = 3`, `char_length(payload_sha256) = 64`.
- **No cross-currency aggregation without explicit conversion rate:** `mart` views always group by `currency` (never sum `RSD` and `EUR` together blindly).
