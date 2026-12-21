# Phase 14 — Document Intelligence Failure Analysis & Known Limitations

**Date:** 2026-12-21

## 1. Observed Defects Caught & Fixed During Phase 14

1. **Serbian/European Thousands Separator Parsing (`requirements_v2.py`):** Initial parser read `"200.000 EUR"` as `200.0` instead of `200000.0`. Fixed deterministically for single-dot 3-digit thousands groups and verified via `test_canonical_requirements_extraction_and_amendment_diff`.
2. **Filename Underscore & ASCII Transliteration (`bundles.py`):** `uputstvo_ponudjacima.pdf` initially fell back to `MAIN_TENDER_NOTICE` instead of `INSTRUCTIONS_TO_BIDDERS`. Fixed regex to support underscores and ASCII `dj`/`c` transliterations.
3. **Annotation CSV Export Schema Drift (`annotations.py`):** Adding `structural_locator`, `review_status`, and `revision_history` broke strict `csv.DictWriter` in Phase 10 regression test. Fixed with `extrasaction="ignore"`.

## 2. Remaining Document Intelligence Limitations

1. **Corpus Depth Gap:** All `135` stored real documents are international notices (`TED XML` + `World Bank HTML`). Full Serbian domestic tender specification packets (`Konkursna dokumentacija`, multi-sheet XLSX pricing schedules, scanned PDFs) remain externally blocked by `jnportal.ujn.gov.rs/robots.txt`.
2. **OCR Real-Document Accuracy Unmeasured:** Containerized Tesseract 5.5.0 (`srp`, `srp_latn`, `eng`) is verified executable (`356 ms`, `76.94%` confidence on synthetic fixture), but `0` real scanned procurement PDFs exist in the corpus. Low-resolution bitmap fonts can cause glyph confusion (`ISO 9001` -> `1808001`).
3. **Rule-Based Extraction Recall Limits:** Deterministic 14-category extraction guarantees zero hallucinated thresholds but can miss paraphrased obligations without explicit keyword anchors.
4. **Human Ground-Truth Gate (`BLOCKED_HUMAN_REVIEW`):** `100` candidate questions exist, `0` have human-reviewed ground-truth answers/quotations.
