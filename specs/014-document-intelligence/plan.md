# Implementation Plan: Phase 14 — Advanced Document Intelligence, Hybrid Retrieval & Evidence Extraction

**Spec:** [spec.md](./spec.md)

1. **`P14-T01` Corpus Audit:** Inspect all 135 stored real documents & 576 chunks; document exact format/length/content profile and honest gap vs full multi-document Serbian tender specification packets.
2. **`P14-T02` Containerized OCR Runtime:** Add `tesseract-ocr`, `tesseract-ocr-srp`, `tesseract-ocr-srp-latn`, `tesseract-ocr-eng`, `poppler-utils`, `pytesseract`, and `Pillow` to `docker/Dockerfile.backend`; build image and execute real OCR inside container on clearly labeled Serbian Latin/Cyrillic/English test fixture.
3. **`P14-T03`–`P14-T05` Bundles, Layout Parsing & Structure-Aware Chunking:** Implement `src/procurement_intel/documents/bundles.py` supporting 11 document categories, structural locators (`section:X`/`table:N`/`page:N`), and structure-aware chunking benchmarked against fixed chunking.
4. **`P14-T06`–`P14-T08` BM25 + Multilingual Dense + Hybrid RRF + Reranking:** Implement `src/procurement_intel/search/retrieval_v2.py` with exact identifier boosting, local 128-dim multilingual embeddings, RRF fusion, pairwise reranking, and abstention threshold.
5. **`P14-T09`–`P14-T12` 14-Category Requirements, Amendment Diffs, Citation Verifier & Grounded Q&A v2:** Implement `src/procurement_intel/documents/requirements_v2.py` and `src/procurement_intel/ai/citation_verifier.py`.
6. **`P14-T13`–`P14-T16` Workspaces, Live Corpus Extraction/Benchmark & Full Verification:** Upgrade `TenderAssessmentPage.tsx` & `EvaluationPage.tsx`, run real extraction & retrieval benchmark over the 135 live docs, execute full isolated PG16 tests (`5439`) + container OCR test + frontend build + Bandit, and publish all 14 required deliverables.
