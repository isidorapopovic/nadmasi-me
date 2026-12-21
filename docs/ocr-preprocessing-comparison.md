# Phase 15B (`P15B-T11`) — OCR Preprocessing Comparison Report

**Runtime:** `nadmasi-backend-ocr:p14` (`tesseract 5.5.0`, `eng`, `osd`, `srp`, `srp_latn`)  
**Fixture:** Clearly labeled synthetic Serbian Latin + English fixture (`SYNTHETIC OCR TEST FIXTURE - JAVNA NABAVKA | Rok za podnosenje ponuda: 15.01.2027 - ISO 9001 | Bankarska garancija 3% procenjene vrednosti`)

> **Governance Warning:** These measurements are strictly on a **labeled synthetic fixture** because `0` authorized real scanned procurement PDFs exist in the current corpus. Synthetic fixture accuracy MUST NOT be reported as real procurement document OCR accuracy.

## 1. Measured Preprocessing Configurations (Tesseract 5.5.0)

| Configuration | PSM | Elapsed (ms) | Mean Conf | CER | WER | `ISO 9001` Preserved | Date Preserved |
|---|---|---|---|---|---|---|---|
| `baseline_raw_bitmap_psm3` (Phase 14 baseline) | `--psm 3` | `877.99` | `0.7694` | `0.0672` (`6.72%`) | `0.4000` (`40.0%`) | No (`1808001`) | Yes |
| `upscale_3x_grayscale_psm6` | `--psm 6` | `404.89` | `0.9294` | `0.0299` (`2.99%`) | `0.1500` (`15.0%`) | Yes | Yes |
| `upscale_3x_binarized_psm6` | `--psm 6` | `369.51` | `0.9358` | **`0.0075` (`0.75%`)** | `0.1000` (`10.0%`) | Yes | Yes |
| `upscale_3x_sharpen_psm6` | `--psm 6` | `436.62` | `0.8360` | **`0.0075` (`0.75%`)** | **`0.0500` (`5.0%`)** | Yes | Yes |
| `high_dpi_ttf_grayscale_psm6` (300-DPI clean scan) | `--psm 6` | **`297.37`** | **`0.9415`** | **`0.0000` (`0.0%`)** | **`0.0000` (`0.0%`)** | Yes | Yes |

## 2. Key Engineering Findings

1. **8x WER Reduction on Identical Low-DPI Source:** Upscaling `3x` + grayscale + sharpening + `--psm 6` reduced WER from `40.0%` down to `5.0%` (CER `6.72%` -> `0.75%`), halved latency (`878 ms` -> `437 ms`), and restored `ISO 9001` and `Rok`.
2. **Numerical Verification Policy:** Any page where Tesseract word confidence falls below `0.85` on numeric thresholds, dates, CPV/PIB codes, or ISO identifiers is flagged for mandatory human verification via `ocr_quality.py`.
3. **Real Scanned Documents Status:** `0` real scanned procurement PDFs evaluated (`BLOCKED_DATA_AVAILABILITY`).
