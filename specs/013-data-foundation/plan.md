# Implementation Plan: Phase 13 — Data Foundation, Database Safety & Real Procurement Corpus

**Spec:** [spec.md](./spec.md)

1. **`P13-T01` Structural Test DB Isolation:** Dedicated `docker-compose.test.yml` (`postgres:16-alpine` tmpfs on `127.0.0.1:5439`, roles `proc_test_migrator`/`proc_test_ingestor`/`proc_test_ro`) + regression test proving test credentials cannot connect to `procurement_intel` (`5432`).
2. **`P13-T02`–`P13-T05` Live Data Enrichment:** Upgrade `TedEuAdapter` (`PD>=20240101` recent-first, `buyer-name`, `winner-name`, `notice-type`, `links`) and `WorldBankProcurementAdapter` (`procnotices` + `Contract Award` + `projects`), persisting real `tenders`, `tender_notices`, `companies`, `tender_awards`, and `entity_resolution_candidates`.
3. **`P13-T06`–`P13-T09` Real Document Corpus, OCR Confidence Queue & Search Index:** Download ≥100 legally open TED Europa Serbia official XML/HTML/PDF documents, archive with SHA-256, parse via `defusedxml`/`pypdf`, chunk & index into `core.document_chunks`, add OCR confidence threshold + review queue, and verify live hybrid search hits.
4. **`P13-T10`–`P13-T13` Quality, Eval Enforcement, Ruff Cleanup & Verification:** Enforce non-empty `expected_answer`/`evidence_quotation`/`page_number` in `AnnotationStore.approve(...)`, link 100 candidate questions to real stored `core.tender_documents` (`human_approved: false`), fix functional Ruff warnings, run full suite on dedicated test PG16 (`5439`), and publish all Phase 13 reports.
