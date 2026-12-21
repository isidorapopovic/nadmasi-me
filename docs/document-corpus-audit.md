# Phase 14 (`P14-T01`) — Document Corpus Audit

**Verification Date:** 2026-12-21  
**Database Audited:** `procurement_intel` (PostgreSQL `16.14` on `127.0.0.1:5432`)

## 1. Independently Verified Baseline Counts

| Metric | Phase 13 Reported | Phase 14 Verified |
|---|---|---|
| Stored real procurement documents (`core.tender_documents`) | 135 | **135** |
| Indexed document chunks (`core.document_chunks`) | 576 | **576** (avg `549.1` chars) |
| TED Europa v3 XML notices (`application/xml`) | 35 | **35** |
| World Bank Serbia notices (`text/html`) | 100 | **100** |
| Unverified evaluation candidates (`data/eval/annotations.json`) | 100 | **100** (`0` human-approved) |

## 2. Corpus Classification Breakdown

- **Format & Source:** `35` TED Europa XML notices + `100` World Bank HTML procurement notices (`0` native PDFs, `0` scanned PDFs, `0` DOCX/XLSX pricing schedules).
- **Document Length:** Minimum `494` chars, median `1,019` chars, maximum `14,320` chars.
- **Script & Language Coverage:** `21` documents contain Serbian Cyrillic characters; remainder are English and Serbian Latin.
- **Structural & Content Signals (measured across 135 stored documents):**
  - Table markers (`<table>` / pipe rows): `1` document
  - Eligibility terminology: `27` documents
  - Technical specification terminology: `46` documents
  - Financial terminology: `131` documents
  - Award criteria terminology: `124` documents
  - Bundle classification (`classify_bundle_document`): `133` `MAIN_TENDER_NOTICE`, `2` `AMENDMENT`

## 3. Suitability Verdict & Honest Gaps

- **Suitable for:** Testing structured XML/HTML parsing, layout-aware locators, multilingual retrieval indexing, and baseline notice-level requirement extraction.
- **NOT equivalent to full tender specification packets:** Short international HTML/XML notices lack full Serbian domestic `Konkursna dokumentacija` annexes, multi-page technical bills of quantities (XLSX), and scanned PDF bid-guarantee forms.
- **Missing categories:** `INSTRUCTIONS_TO_BIDDERS`, `PRICING_SCHEDULE`, `DRAFT_CONTRACT`, `MANDATORY_FORMS`, `ANNEX`, and real scanned Serbian PDFs (blocked externally by `jnportal.ujn.gov.rs/robots.txt`; commercial users upload their own packets via `/api/v1/commercial/assess-bundle`).
