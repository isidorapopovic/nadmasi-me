# Phase 14 (`P14-T02`) — Containerized OCR Runtime Verification

**Verification Date:** 2026-12-21  
**Image Built & Executed:** `nadmasi-backend-ocr:p14` via `docker/Dockerfile.backend`

## 1. Containerized Runtime Components

Updated `docker/Dockerfile.backend` to install:
- `tesseract-ocr` (`5.5.0`)
- `tesseract-ocr-srp` (Serbian Cyrillic)
- `tesseract-ocr-srp-latn` (Serbian Latin)
- `tesseract-ocr-eng` (English)
- `poppler-utils` (PDF-to-image rasterization)
- Python bindings: `pytesseract==0.3.13`, `Pillow==13.0.0`

## 2. Live Container Execution Evidence

Command executed: `docker build -f docker/Dockerfile.backend -t nadmasi-backend-ocr:p14 .` followed by `docker run --rm nadmasi-backend-ocr:p14 python -c "..."` using a **clearly labeled synthetic Serbian Latin + English image fixture** integrated with `procurement_intel.documents.ocr_quality.evaluate_page_extraction_quality`.

| Field | Measured Result |
|---|---|
| Tesseract binary | `/usr/bin/tesseract` (`tesseract 5.5.0`) |
| Installed languages (`--list-langs`) | `eng`, `osd`, `srp`, `srp_latn` |
| Execution latency | `356.02 ms` |
| Mean word OCR confidence | `0.7694` (`76.94%`) |
| Quality gate (`ocr_quality.py`) | `origin: "OCR"`, `accepted: true`, `needs_human_review: false` |
| Extracted text (synthetic fixture) | `SYNTHETIC OCR TEST FIXTURE- JAVNANABAVKA ok za podnosenje ponuda: 15.01.2027 -1808001 Bankarska garancija 3% procenjene vrednosti` |

## 3. Honest Limitations

- No authorized real scanned Serbian procurement PDFs exist in the current 135-document corpus (`0` scanned PDFs); therefore this verification proves **executable containerized OCR runtime readiness**, not real-world scanned tender OCR accuracy.
- On low-resolution synthetic bitmap fonts, alphanumeric identifiers like `ISO 9001` can suffer glyph confusion (`1808001`), reinforcing why `ocr_quality.py` tracks page-level confidence and flags low-confidence pages for mandatory human review.
