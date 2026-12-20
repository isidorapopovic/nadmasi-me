# Tasks: Phase 5 — Document Collection & Processing

**Phase:** Phase 5  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P5-T01` — Alembic Migration for `documents` & `document_extractions` + Storage Quota Config

- **Unique Identifier:** `P5-T01`
- **Description:** Add SQLAlchemy models and reversible Alembic migration `0003_documents_and_fts` creating `core.documents` and `core.document_extractions` (including `TSVECTOR` + GIN index). Extend `Settings` with `document_store_path`, `max_doc_bytes` (50 MB default), and `max_doc_quota_bytes` (20 GB default).
- **Dependencies:** `P3-T07`
- **Expected Deliverables:** `src/procurement_intel/db/models/core_documents.py`, `alembic/versions/0003_documents_and_fts.py`, `Settings` additions.
- **Acceptance Criteria:** Migration round-trip passes; GIN index verified on `search_tsv`; quota config validated.
- **Testing Requirements:** Migration round-trip + settings unit test.
- **Completion Status:** `DONE`

### `P5-T02` — Allowlisted, Size-Capped Binary Downloader with SHA-256 Dedup & Traversal Guards

- **Unique Identifier:** `P5-T02`
- **Description:** Implement `documents/safety.py` (magic-byte sniffing, allowed MIME list rejecting `.exe`/`.docm`/`.xlsm`, zip-ratio checker, `Path.resolve()` containment check) and `SafeDocumentDownloader` streaming bytes from verified allowlisted HTTPS URLs with quota checks and SHA-256 deduplication.
- **Dependencies:** `P5-T01`, `P2-T03`
- **Expected Deliverables:** `src/procurement_intel/documents/safety.py`, `src/procurement_intel/documents/downloader.py`.
- **Acceptance Criteria:** Oversized files, fake HTML-as-PDF, disallowed hosts, macro-enabled files, and traversal paths are blocked cleanly.
- **Testing Requirements:** Security unit tests (`tests/unit/test_document_safety.py`) + dedup integration test (`tests/integration/test_document_downloader.py`).
- **Completion Status:** `DONE`

### `P5-T03` — PDF Text & Table Extraction Pipeline (`pypdf` + `pdfplumber`)

- **Unique Identifier:** `P5-T03`
- **Description:** Implement `PdfParser` extracting metadata, page count, full text (`pypdf` + `pdfplumber`), and structured tables (`JSONB`), detecting script (`CYRILLIC`, `LATIN`, `MIXED`), normalizing `extracted_text_latn_norm`, and flagging low-text PDFs as OCR candidates.
- **Dependencies:** `P5-T02`
- **Expected Deliverables:** `src/procurement_intel/documents/protocol.py`, `src/procurement_intel/documents/pdf_parser.py`.
- **Acceptance Criteria:** Preserves Serbian diacritics/Cyrillic accurately; handles encrypted/corrupt PDFs without crashing; runs with per-file timeout.
- **Testing Requirements:** Unit tests in `tests/unit/test_pdf_parser.py` using native text, table, Serbian Cyrillic, and corrupt/encrypted fixtures.
- **Completion Status:** `DONE`

### `P5-T04` — Optional OCR Fallback (`pytesseract` + `pdf2image`)

- **Unique Identifier:** `P5-T04`
- **Description:** Implement `OcrPdfParser` converting scanned PDF pages to images and running Tesseract with Serbian Cyrillic + Latin packs (`srp+srp_latn`), gated behind an optional dependency & availability check with page-count cap.
- **Dependencies:** `P5-T03`
- **Expected Deliverables:** `src/procurement_intel/documents/ocr_parser.py`.
- **Acceptance Criteria:** When Tesseract binary is installed, scanned PDF yields text with `ocr_used = true`; when absent, gracefully skips with clear status log.
- **Testing Requirements:** Unit test mocking Tesseract absent + real/fixture OCR test when available.
- **Completion Status:** `DONE`

### `P5-T05` — DOCX & XLSX/CSV Tender Attachment Parsers

- **Unique Identifier:** `P5-T05`
- **Description:** Implement safe read-only `DocxParser` (using `python-docx` / `defusedxml` XML safety) and `XlsxParser` (dual-pass `openpyxl` reading cached values + formulas safely without macros, plus CSV encoding detection via Pandas). Guard all ZIP-based formats against zip bombs.
- **Dependencies:** `P5-T02`
- **Expected Deliverables:** `src/procurement_intel/documents/office_parsers.py`.
- **Acceptance Criteria:** Extracts text and tables cleanly; rejects zip-bomb archives and ignores macros; handles merged cells & Serbian UTF-8/Windows-1250 CSVs.
- **Testing Requirements:** `tests/unit/test_office_parsers.py` including zip-bomb ratio test.
- **Completion Status:** `DONE`

### `P5-T06` — PostgreSQL `tsvector` Full-Text Indexing & Batch Document CLI

- **Unique Identifier:** `P5-T06`
- **Description:** Implement `DocumentPipeline` populating `search_tsv` from `extracted_text_latn_norm` and expose CLI commands `docs-download` and `docs-extract` with batch-size limit and resume support.
- **Dependencies:** `P5-T03`, `P5-T05`
- **Expected Deliverables:** `src/procurement_intel/documents/pipeline.py`, CLI commands in `cli/main.py`.
- **Acceptance Criteria:** Repeated runs skip already-extracted SHA-256 documents; FTS matches Serbian Cyrillic, Latin, and ASCII queries quickly (`< 200 ms` on dev sample).
- **Testing Requirements:** `tests/integration/test_document_fts.py`.
- **Completion Status:** `DONE`

### `P5-T07` — Document Processing Security & Edge-Case Test Suite

- **Unique Identifier:** `P5-T07`
- **Description:** Consolidate end-to-end tests covering corrupt, encrypted, fake-PDF HTML, scanned, oversized, and traversal inputs plus Serbian diacritic verification, and update `docs/built.md`.
- **Dependencies:** `P5-T04`, `P5-T06`
- **Expected Deliverables:** Complete P5 test run + updated `docs/built.md`.
- **Acceptance Criteria:** Zero unhandled parser crashes; all security assertions pass; `uv run pytest -m "not live"`, `ruff`, and `mypy` green.
- **Testing Requirements:** Fresh verification command output logged.
- **Completion Status:** `DONE`
