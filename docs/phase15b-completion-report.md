# Phase 15B — Completion Report: ML Runtime, Semantic Retrieval Execution & Blocker Remediation

**Date:** 2026-12-21  
**Automated Verification:** **`91 passed, 0 skipped`** (`33.15s`) on structurally isolated ephemeral PG16 (`:5439`), **`Bandit=0`**, frontend **`tsc --noEmit && vite build` PASS**.

## 1. Technically Controllable Blockers RESOLVED in Phase 15B

1. **Pretrained Multilingual Embeddings (`P15-T08` -> RESOLVED):** Installed pinned CPU-only `[ml]` group (`sentence-transformers==6.3.0`, `transformers==5.27.1`, `torch==2.11.0+cpu`), loaded `intfloat/multilingual-e5-small` (`384d`, MIT), verified Serbian Latin/Cyrillic cosine similarity **`0.9371`** and Latin/English **`0.9018`**, embedded **`560/560` active real chunks (`100%` coverage)** into `docs/evidence/p15b_e5_small_embeddings.json` (`875.0 KiB`, `2.59 chunks/sec`), and executed **`EXP-D`** (`50.85 ms` p50) and **`EXP-E`** (`83.78 ms` p50).
2. **Learned Cross-Encoder Reranking (`P15-T10` -> RESOLVED):** Loaded `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (Apache-2.0) and executed **`EXP-G`** (`653.51 ms` p50, `1,579.50 MiB` RSS) as an optional, configurable reranker alongside the preserved deterministic baseline.
3. **All 3 Skipped PostgreSQL Tests (`P15B-T10` -> RESOLVED):** Executed `TEST_POSTGRES_RO_URL`, `TEST_POSTGRES_MIGRATOR_URL`, and `TEST_ISOLATION_PROBE_APP_URL` -> **`91 passed, 0 skipped`** (proving ephemeral test credentials cannot access `procurement_intel` on `:5432`).
4. **Chunk Inventory Reconciled (`P15B-T05` -> DONE):** Verified `576` fixed DB chunks (`135` docs, `568` unique hashes) vs `560` structure-aware semantic chunks (`135` docs, `552` unique hashes, `0` documents dropped).
5. **OCR Preprocessing Verified (`P15B-T11` -> DONE):** Containerized Tesseract `5.5.0` preprocessing (`upscale_3x_sharpen_psm6`) reduced synthetic fixture WER from `40.0%` to **`5.0%`** (CER `6.72%` -> `0.75%`) and restored `ISO 9001` (`0` real scanned PDFs remain `BLOCKED_DATA_AVAILABILITY`).
6. **30-Question `dev` Review Workqueue Prepared (`P15B-T12` -> DONE):** `data/eval/phase15b_dev30_workqueue.json` (`30/30` `UNVERIFIED`).

## 2. Preserved External & Human-Review Blockers (Unchanged)

- **External (`BLOCKED_EXTERNAL`):** `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` (`jnportal.ujn.gov.rs/robots.txt`).
- **Human Review (`BLOCKED_HUMAN_REVIEW`):** `P9-T05`, `P9C-T03`, `P15-T12`, `P15-T13`, `P15-T14` (`0/100` human-verified ground truth).
- **Data Availability (`BLOCKED_DATA_AVAILABILITY`):** `P15-T15` (`0` authorized real scanned procurement PDFs).
