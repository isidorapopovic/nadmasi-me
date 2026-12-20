# Data Quality Rules & Enforcement Policy

**Status:** Baseline Policy (Phase 0 — Thresholds tuned after Phase 2 real-data profiling)  
**Enforcement Points:** Pydantic v2 staging parser (`stg`), Automated DQ Runner (`meta.data_quality_checks`), PostgreSQL constraints (`core`).

---

## 1. Severity & Action Matrix

| Severity | Meaning | Pipeline Action |
|----------|---------|-----------------|
| `INFO` | Informational profiling metric (e.g., % optional field populated) | Log metric in `meta.data_quality_checks`; continue. |
| `WARN` | Known official-source quirk or soft anomaly (e.g., clerical date swap, missing optional PIB) | Flag record/metric; load into `core` **without silently altering** the official source value. |
| `QUARANTINE` | Individual record violates schema/validity rule | Store raw snippet + reason in `meta.quarantine_records`; skip promoting that record; continue batch if error rate below circuit breaker. |
| `BLOCK` | Systemic/batch-level defect (schema drift, high failure rate, PK corruption) | Halt `stg → core` promotion, mark run `FAILED_DQ`, preserve raw archives, alert operator. |

### Default Batch Circuit Breaker
- Abort promotion if **parse/quarantine failure rate > 10%** in a batch of `>= 20` records, **or** `>= 50` consecutive errors occur, **or** any `SchemaDriftError` triggers. (Configurable in `config`.)

---

## 2. Rule Catalog by Quality Dimension

### A. Completeness (`DQ-CMP-*`)
| Rule ID | Check | Severity |
|---------|-------|----------|
| `DQ-CMP-001` | Every `stg` and `core` record has non-empty `source_system`, `source_entity_type`, `source_natural_id`, `raw_artifact_id`, and `last_run_id`. | `QUARANTINE` (record) / `BLOCK` (missing lineage) |
| `DQ-CMP-002` | `core.procurements.title_raw` is non-null and trimmed length `>= 3`. | `QUARANTINE` |
| `DQ-CMP-003` | Track null-rate of `contracting_authority.pib`, `primary_cpv_code`, `estimated_value`, `published_date`, `contracted_value`. Alert if null-rate jumps `> 15` percentage points vs rolling 30-day baseline. | `WARN` |
| `DQ-CMP-004` | Official missing values remain `NULL` (reject placeholder sentinel conversion like `0.00` for missing estimate). | `INFO` / Parser rule |

### B. Validity & Format (`DQ-VAL-*`)
| Rule ID | Check | Severity |
|---------|-------|----------|
| `DQ-VAL-001` | **Serbian PIB check:** Domestic (`RS`) PIB matches `^\d{9}$` **and** passes ISO 7064 Mod 11,10 check-digit validation. Invalid PIBs are preserved in `*_raw` (if needed in `stg`), never used for automatic entity merging. | `WARN` (flag for review; never auto-merge invalid PIB) |
| `DQ-VAL-002` | **Serbian MB check:** Domestic (`RS`) Matični broj matches `^\d{8}$`. | `WARN` |
| `DQ-VAL-003` | **CPV/ORN check:** Matches `^\d{8}(-\d)?$` and exists in `core.cpv_codes` (unknown code logged as `WARN` until codebook refreshed). | `WARN` |
| `DQ-VAL-004` | **Currency:** Valid ISO 4217 uppercase 3-letter code (`RSD`, `EUR`, `USD`, etc.). | `QUARANTINE` |
| `DQ-VAL-005` | **Monetary range:** `estimated_value >= 0`, `contracted_value >= 0`, `offer_price >= 0` (exceptions for credit-note amendments explicitly documented). | `QUARANTINE` |
| `DQ-VAL-006` | **Encoding & Script Integrity:** Valid UTF-8 with no replacement char (`U+FFFD`) and no unexpected mixed Cyrillic+Latin glyphs inside a single Serbian word (per `srpski-tekst` principle). | `WARN` (raw preserved verbatim; flag for review) |
| `DQ-VAL-007` | **HTTP/Download Integrity (Phase 5):** Magic bytes match allowed document types (`PDF`, `DOCX`, `XLSX`, `DOC`, `XLS`, `CSV`, `ZIP`); reject HTML login/error pages masquerading as `.pdf`. | `QUARANTINE` |

### C. Uniqueness & Deduplication (`DQ-UNQ-*`)
| Rule ID | Check | Severity |
|---------|-------|----------|
| `DQ-UNQ-001` | Zero duplicate `(source_system, source_natural_id)` rows in `core.procurements`, `core.notices`, `core.contracts`, `core.award_decisions`. | `BLOCK` (DB constraint) |
| `DQ-UNQ-002` | Zero duplicate `(source_system, source_entity_type, source_natural_id, payload_sha256)` rows in `stg`. | `BLOCK` (DB constraint) |
| `DQ-UNQ-003` | Duplicate entity candidates sharing identical validated domestic `pib` across records are surfaced to the Phase 4 reconciliation report. | `WARN` |

### D. Referential Integrity (`DQ-REF-*`)
| Rule ID | Check | Severity |
|---------|-------|----------|
| `DQ-REF-001` | All PostgreSQL FK constraints satisfied on every committed transaction. | `BLOCK` |
| `DQ-REF-002` | Orphan notices/awards/contracts (where parent `procurement` is not yet ingested) are stored with `procurement_id = NULL` + source reference key and queued for `P4-T06` reconciliation; alert if orphan rate `> 20%` after backfill. | `WARN` |
| `DQ-REF-003` | Every `core` record links to an existing `meta.raw_artifacts.id` and `meta.ingestion_runs.id`. | `BLOCK` |

### E. Temporal Consistency (`DQ-TMP-*`)
| Rule ID | Check | Severity |
|---------|-------|----------|
| `DQ-TMP-001` | `published_date <= submission_deadline_local_date` (if both present). | `WARN` (preserve official data) |
| `DQ-TMP-002` | `award_decision.decision_date_local >= procurement.published_date`. | `WARN` |
| `DQ-TMP-003` | `contract.signed_date_local >= award_decision.decision_date_local`. | `WARN` |
| `DQ-TMP-004` | No implausible future dates (`> today + 5 years` for deadlines/end dates) or pre-2013 dates on current-portal records. | `WARN` |

### F. Financial Consistency (`DQ-FIN-*`)
| Rule ID | Check | Severity |
|---------|-------|----------|
| `DQ-FIN-001` | Flag `contracted_value > 1.5 * estimated_value` (same currency & VAT basis) or `contracted_value < 0.05 * estimated_value` as statistical outliers for analyst review. | `INFO` / `WARN` |
| `DQ-FIN-002` | When all lots have values in same currency & VAT basis, flag if `abs(sum(lot.estimated_value) - procurement.estimated_value) > 1%`. | `WARN` |
| `DQ-FIN-003` | Never compare or aggregate amounts with mismatched `currency` or incompatible `vat_basis` without explicit warning metadata. | `BLOCK` (in `mart` & API logic) |
| `DQ-FIN-004` | Flag contract amendments where cumulative `value_delta` exceeds statutory review thresholds (analytical indicator only, non-accusatory). | `INFO` |
