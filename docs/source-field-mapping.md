# Source Field Mapping — Phase 2

**Last Updated:** 2026-12-20  
**Status Legend:**  
- **`VERIFIED (data.gov.rs)`** — Confirmed in live `sodl` CSV headers captured `2026-12-20`.  
- **`EXPORT-ADAPTED / PROVISIONAL`** — Mapped in `LocalExportAdapter` & Phase 1 DB schema; exact `jnportal.ujn.gov.rs` 2026 export column name **not invented** — configurable via `ColumnMappingProfile` once official export or authorized feed is supplied.

---

| # | Requested Field | Target DB Table.Column | Type | Status | Null vs Empty Semantics |
|---|----------------|------------------------|------|--------|-------------------------|
| 1 | Tender ID | `core.tenders.source_natural_id` | `VARCHAR(255)` | `EXPORT-ADAPTED / PROVISIONAL` | Required natural key |
| 2 | Reference number | `core.tenders.portal_reference_number` | `VARCHAR(128)` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 3 | Tender title | `core.tenders.title_raw` (+ `title_normalized`) | `TEXT` | `EXPORT-ADAPTED / PROVISIONAL` | Required verbatim Serbian text |
| 4 | Procurement plan title | `core.tenders.description_raw` *(or dedicated col in P2 migration if exposed)* | `TEXT` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 5 | Buyer name | `core.companies.legal_name_raw` (`is_contracting_authority=true`) | `TEXT` | `EXPORT-ADAPTED / PROVISIONAL` | Preserved verbatim |
| 6 | Buyer location | `core.companies.city_raw` / `address_raw` | `VARCHAR(128)` / `TEXT` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 7 | CPV code & description | `core.tenders.primary_cpv_code` (desc preserved in raw artifact) | `VARCHAR(16)` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 8 | Procurement type | `core.tenders.object_type_code` | `VARCHAR(32)` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 9 | Procedure type | `core.tenders.procedure_type_code` | `VARCHAR(64)` | **`VERIFIED (data.gov.rs)`** codebook `vrstapostupka-ujn-2015.csv` (`IdVrstaPostupka`, `Naziv`) | `NULL` if unavailable |
| 10 | Procurement technique | `core.tenders.is_framework_agreement` (+ raw metadata) | `BOOLEAN` | `EXPORT-ADAPTED / PROVISIONAL` | Default `false` only if confirmed |
| 11 | Estimated value | `core.tenders.estimated_value` | `NUMERIC(18,2)` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable (never `0`) |
| 12 | Currency | `core.tenders.currency` | `CHAR(3)` | `EXPORT-ADAPTED / PROVISIONAL` | ISO 4217 uppercase |
| 13 | Publication date | `core.tenders.published_date_local` | `DATE` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 14 | Submission deadline | `core.tenders.submission_deadline_local_date` / `submission_deadline_at_utc` | `DATE` / `TIMESTAMPTZ` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 15 | Tender status | `core.tenders.status_code` | `VARCHAR(64)` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 16 | Procurement lots | `core.tender_lots.*` (1:N) | Table | `EXPORT-ADAPTED / PROVISIONAL` | `None` (unavailable) vs `[]` (confirmed undivided) |
| 17 | Award criteria | `core.tender_awards.legal_basis_raw` (+ raw artifact) | `TEXT` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 18 | Notice identifiers | `core.tender_notices.source_natural_id`, `notice_number` | `VARCHAR` | `EXPORT-ADAPTED / PROVISIONAL` | 1:N with `core.tenders` |
| 19 | Notice types | `core.tender_notices.notice_type_code` | `VARCHAR(64)` | `EXPORT-ADAPTED / PROVISIONAL` | `NULL` if unavailable |
| 20 | Amendment information | `core.tender_notices` (`CORRIGENDUM`) + `core.tender_versions` | Table | `EXPORT-ADAPTED / PROVISIONAL` | `None` (unavailable) vs `[]` (confirmed none) |
| 21 | Document names, types, dates, links | `core.tender_documents.*` | Table | `EXPORT-ADAPTED / PROVISIONAL` | `None` (unavailable) vs `[]` (confirmed none) |
| 22 | Source URL | `*.source_url` (all core tables) | `TEXT` | `CORE-CONFIRMED` | `NULL` if absent |
| — | Authority category codebook | `data.gov.rs` `kategorija-ujn-2015.csv` | `IdKategorija,Naziv` | **`VERIFIED (data.gov.rs)`** | Reference lookup |
