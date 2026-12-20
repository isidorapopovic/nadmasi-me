# Feature Specification: Phase 5 — Document Collection & Processing

**Spec ID:** `005-document-collection-processing`  
**Phase:** Phase 5  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Safely collect, deduplicate, archive, parse, and full-text index official procurement documents (tender specifications, notices, award decisions, contracts, annexes, Q&A) in PDF, DOCX, and XLSX/CSV formats — supporting Serbian Cyrillic and Latin scripts and optional OCR for scanned PDFs.

## 2. Scope

### In Scope
- Alembic migration for `core.documents` and `core.document_extractions` + configurable disk quota & max file size (`P5-T01`).
- Allowlisted, streaming, size-capped binary downloader with magic-byte validation, SHA-256 deduplication, and path-traversal guards (`P5-T02`).
- PDF text and table extraction (`pypdf` + `pdfplumber`) preserving script fidelity (`P5-T03`).
- Optional OCR fallback (`pytesseract` + `pdf2image` with Serbian Cyrillic/Latin packs) for scanned PDFs (`P5-T04`).
- Safe read-only DOCX & XLSX/CSV attachment parsers (`python-docx`, `defusedxml`, `openpyxl` dual-pass, `pandas`) with zip-bomb limits (`P5-T05`).
- PostgreSQL `tsvector` full-text search index (GIN) + batch document processing CLI (`P5-T06`).
- Security & edge-case test suite (malformed/encrypted/scanned PDFs, fake-PDF HTML, zip bombs, path traversal, Serbian diacritics) (`P5-T07`).

### Out of Scope (Non-Goals)
- Vector embeddings / RAG / LLM summarization (Phase 9).
- S3/object storage migration (remains behind `RawArtifactStore`/storage seam for later).
- Executing macros or embedded scripts inside downloaded office documents.

## 3. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | Stream downloads with max file size (default `50 MB`), total archive quota (default `20 GB`), HTTPS allowlist, and magic-byte validation. | Must | Security unit tests |
| FR-002 | Save binaries strictly under SHA-256-derived paths inside `data/documents/`, never trusting remote filenames. | Must | Path-traversal test |
| FR-003 | Deduplicate identical document bytes across notices/procedures via `content_sha256`. | Must | Integration test |
| FR-004 | Extract text, page count, and structured tables from native PDFs, DOCX, and XLSX with per-file timeout. | Must | Parser tests |
| FR-005 | Detect low-text/scanned PDFs and route cleanly to optional OCR (`ocr_used = true`) or graceful `SKIPPED` if Tesseract is not installed. | Should | OCR test |
| FR-006 | Index normalized Serbian Latin/Cyrillic text in PostgreSQL `TSVECTOR` (GIN) linked back to `core.documents` and `core.procurements`. | Must | FTS latency & recall test |

## 4. Acceptance Criteria

- [ ] All security tests (zip bomb, path traversal, macro rejection, fake HTML-as-PDF) pass.
- [ ] Serbian Cyrillic (`čćđšž` / `љњџ`) extraction preserves text integrity without mojibake.
- [ ] All 7 tasks (`P5-T01`–`P5-T07`) marked `DONE`.
