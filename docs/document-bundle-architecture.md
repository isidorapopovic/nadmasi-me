# Phase 14 (`P14-T03`, `P14-T04`) — Document Bundle & Layout-Aware Parsing Architecture

**Implementation:** `src/procurement_intel/documents/bundles.py`  
**API Endpoint:** `POST /api/v1/commercial/assess-bundle`

## 1. Multi-Document Procurement Bundles

- A `ProcurementBundle` binds multiple uploaded or ingested `BundleDocument` objects strictly to a single canonical `procedure_id` (`bundle_id`, `procedure_id`, `documents[]`).
- **Anti-merge guard:** Documents are NEVER merged across procedures based on filename similarity alone.
- **11 Supported Document Categories (`BundleDocCategory`):**
  `MAIN_TENDER_NOTICE`, `INSTRUCTIONS_TO_BIDDERS`, `ELIGIBILITY_CRITERIA`, `TECHNICAL_SPECIFICATIONS`, `FINANCIAL_REQUIREMENTS`, `PRICING_SCHEDULE`, `DRAFT_CONTRACT`, `MANDATORY_FORMS`, `ANNEX`, `CLARIFICATION`, `AMENDMENT`.
- Each document records `version_number`, `content_sha256`, `content_format`, `elements`, and `chunks`.

## 2. Layout-Aware Parsing (`parse_layout_aware`)

- Extracts typed `LayoutElement` records: `HEADING`, `PARAGRAPH`, `LIST_ITEM`, `TABLE_ROW`, `FOOTNOTE`.
- Preserves HTML `<table>` rows (`<tr>`/`<td>`) and Markdown/pipe-delimited tables as structured `TABLE_ROW` elements (`Cell 1 | Cell 2 | Cell 3`).
- **Honest Structural Locators (No Invented Page Numbers):**
  - Paginated formats (`pdf`): `page:<N>` with `page_number = N`.
  - Non-paginated formats (`xml`, `html`, `txt`): `section:<N>` or `table:<T>:row:<R>` with `page_number = None`.
