# Phase 15 (`P15-T15`) — OCR Evaluation Report

**Evaluator:** `compute_ocr_cer_wer(...)` in `src/procurement_intel/eval/metrics.py`  
**Container Runtime:** `nadmasi-backend-ocr:p14` (`tesseract 5.5.0`, `eng`, `osd`, `srp`, `srp_latn`)

## 1. Synthetic Fixture Measurement (Clearly Labeled Synthetic)

| Metric | Measured Value | Notes |
|---|---|---|
| Character Error Rate (`CER`) | **`0.0672` (`6.72%`)** | Low-resolution Pillow default bitmap font |
| Word Error Rate (`WER`) | **`0.4000` (`40.0%`)** | Driven by `ISO 9001` -> `1808001` and `Rok` -> `ok` |
| Tesseract mean word confidence | `0.7694` | `356.02 ms` execution time |
| Low-confidence gate (`ocr_quality.py`) | Active | Flags pages below threshold for mandatory human review |

## 2. Real Scanned Procurement Document Evaluation

- **Real scanned procurement PDFs evaluated:** **`0`**
- **Status:** **`BLOCKED_DATA_AVAILABILITY`** (`UNAVAILABLE_NO_REAL_SCANNED_PDFS`)
- **Action Required:** Acquire authorized real scanned Serbian Latin/Cyrillic tender PDFs and human-transcribed ground-truth pages before claiming real-document CER/WER, date accuracy, or table OCR accuracy.
