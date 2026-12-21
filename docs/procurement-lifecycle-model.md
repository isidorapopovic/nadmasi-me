# Phase 11 — Canonical Procurement Lifecycle Model

**Implementation:** `src/procurement_intel/analytics/lifecycle.py`  
**Table:** `core.procurement_lifecycle_events`

---

## 1. Canonical Stages

`PLANNING → PUBLISHED → AMENDED → SUBMISSION_CLOSED → EVALUATION → AWARDED → CONTRACT_SIGNED → CONTRACT_AMENDED → COMPLETED | CANCELLED`

## 2. Evidence-Only Reconstruction Rules
- **No Fabrication / No Inference:** Missing stages are NEVER invented as established facts. Every row in `core.procurement_lifecycle_events` requires an explicit database trigger:
  - `PUBLISHED`: observed `tender.published_date_local`
  - `AMENDED`: observed `CORRIGENDUM`/`AMENDMENT` notice or `core.tender_versions` (`version_number > 1`)
  - `SUBMISSION_CLOSED`: observed deadline strictly in the past (`< now_utc`, confidence `0.90`)
  - `EVALUATION`: explicit `status_code == 'EVALUATION'`
  - `AWARDED` / `CANCELLED`: observed `core.tender_awards` record or explicit `status_code`
  - `CONTRACT_SIGNED` / `CONTRACT_AMENDED`: observed `core.contracts` / `core.contract_amendments` records
  - `COMPLETED`: explicit `status_code == 'COMPLETED'`
- **Idempotency:** Each event is hashed with SHA-256 over `(tender_id, stage, event_date_utc, source_evidence_json)` with a `UNIQUE` constraint (`uq_lifecycle_events_sha256`).
- **Live Verification:** Reconstructed **100 observed `PUBLISHED` lifecycle events** across the 100 live ingested TED Europa & World Bank Serbia records (`0` duplicates on Pass 2).
