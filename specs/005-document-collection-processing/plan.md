# Implementation Plan: Phase 5 — Document Collection & Processing

**Plan ID:** `005-document-collection-processing`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Build a secure, quota-aware document collection and text/table extraction pipeline turning official procurement attachments into searchable PostgreSQL full-text records.

## 2. Architecture & Seams

- `documents.downloader.SafeDocumentDownloader`: allowlisted HTTPS streaming download → magic-byte sniff → SHA-256 dedup → atomic disk write → `core.documents`.
- `documents.protocol.DocumentParser`: `extract(path: Path, mime_type: str) -> ExtractionResult` implemented by `PdfParser`, `OcrPdfParser` (optional), `DocxParser`, `XlsxParser`.
- `documents.pipeline.DocumentPipeline`: bounded-timeout orchestration writing `core.document_extractions` + `search_tsv`.

## 3. Tech Stack & Skills Applied

- **Stack:** `pypdf`, `pdfplumber`, optional `pytesseract` + `pdf2image` (`srp` + `srp_latn`), `python-docx`, `defusedxml`, `openpyxl`, `pandas`, PostgreSQL `TSVECTOR` + GIN.
- **Skills:** `pdf`, `docx`, `xlsx`, `srpski-tekst`, `codebase-design`, `test-driven-development`, `verification-before-completion`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Strict untrusted-file security (§8), immutable SHA-256 storage (§7), graceful failure isolation (`ENCRYPTED`/`FAILED` without crashing batch, §5).

## 5. Target File Structure

```text
alembic/versions/0003_documents_and_fts.py
src/procurement_intel/
├── db/models/core_documents.py
└── documents/{protocol.py,downloader.py,safety.py,pdf_parser.py,ocr_parser.py,office_parsers.py,pipeline.py}
tests/
├── unit/{test_document_safety.py,test_pdf_parser.py,test_office_parsers.py}
└── integration/{test_document_downloader.py,test_document_fts.py}
```

## 6. Review Focus (Top 5 Failure Modes)

1. **HTML error/login page saved with `.pdf` extension:** Magic-byte check rejects before saving as PDF and marks `SKIPPED_TYPE`.
2. **Zip bomb in `.docx`/`.xlsx`/`.zip`:** Streaming uncompressed-size counter & ratio limit (`<= 100:1`) abort before RAM/disk exhaustion.
3. **Password-protected/encrypted PDF:** Caught cleanly and recorded as `extraction_status = 'ENCRYPTED'`.
4. **Malformed remote filename (`../../etc/passwd` or Serbian characters):** Stored strictly by SHA-256 path; original filename sanitized for metadata display only.
5. **Tesseract not installed on dev machine:** OCR step degrades cleanly with warning log instead of crashing native PDF extraction.

## 7. Verification Strategy

Unit/security tests covering traversal, zip bomb, fake-PDF, encrypted PDF, Cyrillic/Latin extraction, plus Postgres FTS query test.
