# Feature Specification: Phase 14 — Advanced Document Intelligence, Hybrid Retrieval & Evidence Extraction

**Spec ID:** `014-document-intelligence`  
**Phase:** Phase 14  
**Status:** `IN_PROGRESS`  
**Last Updated:** 2026-12-21  

## 1. Objective
Upgrade Nadmaši.me's document processing, retrieval, requirement extraction, citation validation, and review workspaces into an operational, evidence-grounded procurement document intelligence system:
- Containerized executable Serbian/English OCR runtime (`tesseract-ocr` + `srp`, `srp_latn`, `eng`) integrated with `ocr_quality.py`.
- Multi-document procurement bundles, layout-aware parsing with structural locators (`section:X`, `table:N`, `page:N`), and structure-aware semantic chunking.
- BM25 sparse retrieval + local multilingual dense retrieval + RRF hybrid fusion + deterministic reranking, benchmarked against the existing baseline.
- Canonical 14-category structured requirement extraction with deterministic numeric/date parsing, requirement-level amendment diffing, deterministic citation validation, and evidence-grounded Q&A v2 with contradiction detection.
- Upgraded `TenderAssessmentPage` (multi-document bundle workspace) and `EvaluationPage` (side-by-side human review with strict approval enforcement).

## 2. Hard Governance Constraints
- Keep `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` (`BLOCKED_EXTERNAL`) and `P9-T05`, `P9C-T03` (`BLOCKED_HUMAN_REVIEW`) blocked.
- Never fabricate ground-truth human annotations or treat short HTML/XML notices as full multi-document Serbian tender specifications.
- Preserve all 81 existing passing tests and live `procurement_intel` database records.
