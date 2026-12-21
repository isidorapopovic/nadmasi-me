# Phase 12 — AI Failure Analysis & Improvement Backlog (`P12-T05`)

**Audit Date:** 2026-12-21

---

## 1. Categorized Failure Modes Identified in Current Implementation

| Failure Category | Current Risk | Root Cause in Code |
|------------------|--------------|--------------------|
| **Missing Mandatory Eligibility Requirements** | **HIGH** | `documents/extractor.py` and `commercial/assessment.py` rely on fixed regex keywords (`ISO`, `član 111`, `bankarska garancija`). Unusually phrased or domain-specific Serbian legal clauses (e.g., *reference o izvršenim radovima u poslednje 3 godine*, *licenca IKS*) are missed. |
| **Incorrect / Unparsed Financial Thresholds** | **HIGH** | Regex matches keyword lines (`godišnji prihod`) but does NOT parse numeric RSD/EUR minimum turnover thresholds or compare them against company revenue. |
| **Deadlines Across Multi-Line / Complex Phrasing** | **MEDIUM** | `_DATE_RE` detects dates only when a deadline keyword and date appear on the **same line**. Multi-line tables or relative deadlines (*"15 dana od dana objave"*) are missed (`DEADLINE_NOT_DETECTED`). |
| **Poorly Scanned PDFs** | **HIGH** | Tesseract (`srp`/`srp_latn`) is absent in local/default Docker runtime (`OCR_UNAVAILABLE`), returning empty text for image-only scanned PDFs. |
| **Tables, Annexes & Multi-Document Tenders** | **HIGH** | `TenderAssessmentPage.tsx` accepts only a single uploaded file at a time; complex Serbian tenders ship as 3–10 separate files (KD + Predmer XLSX + Model ugovora + Izmene). Cross-document contradiction & amendment reconciliation is not yet supported. |
| **Conflicting Requirements / Amendments** | **MEDIUM** | No cross-document conflict detector when an Amendment (*Izmena konkursne dokumentacije*) overrides an earlier deadline or technical requirement. |
| **Serbian Inflection / Morphology** | **MEDIUM** | `normalize_text` handles Cyrillic→Latin and diacritics cleanly, but token-matching does not lemmatize Serbian cases (e.g., *garancija / garancije / garancijom* partially covered only by stem regex). |
| **Invalid Citations / Unsupported Conclusions / Prompt Injection** | **LOW** | Strong by design: extractive-only answers + `neutralize_prompt_injection` + `redact_serbian_pii` + `verify_answer_grounding`. |

---

## 2. Prioritized AI Improvement Backlog
1. **P0 — Multi-File Tender Bundle Upload & Cross-Document Indexing:** Allow uploading a ZIP or multiple PDF/DOCX/XLSX files per tender assessment, preserving filename + page/sheet citations.
2. **P0 — Human-Annotated Ground-Truth Benchmark (50–100 Real Serbian PDFs):** Populate `expected_answer`, `evidence_quotation`, and `page_number` in `phase11_real_candidate_questions.json` before claiming verified AI precision/recall.
3. **P1 — Numeric Financial & Experience Threshold Parser:** Extract minimum revenue (RSD/EUR), years of experience, and reference counts, and compare directly against company profile.
4. **P1 — Install `tesseract-ocr` (`srp`, `srp-latn`) + `pdf2image` in Backend Docker Image:** Enable real OCR for scanned Serbian tender PDFs.
5. **P2 — Optional Hybrid LLM Synthesis Layer (Behind Strict PII Redaction + Grounding Verifier):** Add configurable LLM provider for complex multi-clause Q&A once human benchmark passes baseline.
