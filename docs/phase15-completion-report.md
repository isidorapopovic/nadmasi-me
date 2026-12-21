# Phase 15 — Completion Report: Ground Truth, Semantic Retrieval, AI Evaluation & Optimization

**Date:** 2026-12-21  
**Automated Verification:** **`88 passed, 3 skipped`** (`17.86s`) on structurally isolated ephemeral PG16 (`:5439`), **`Bandit=0`**, frontend **`tsc --noEmit && vite build` PASS** (`42` modules, `202.29 kB`, `2.96s`).

## 1. Executive Summary (Engineering Completion vs Accuracy Validation)

Phase 15 cleanly separates **completed evaluation & experimental engineering** from **human-review-blocked accuracy validation**:

- **Completed Independently (`14` tasks DONE):**
  - `P15-T01` Independent Phase 14 baseline verification (`231` tenders, `135` docs, `576` chunks, `pgvector` absent on Alpine PG16, exact 3 skipped pytest reasons documented) -> `docs/phase15-baseline-verification.md`.
  - `P15-T02` & `P15-T03` Audited all `100` Phase 11 candidates (`0` duplicates, `0` orphan docs) and generated governed candidate records (`UNVERIFIED`) -> `docs/evaluation-corpus-audit.md`, `data/eval/phase15_dataset_v1.json`.
  - `P15-T04` Upgraded Human Annotation Workspace (`annotations.py`, `commercial_routes.py`, `EvaluationPage.tsx`) to all **8 reviewer actions** (`APPROVE`, `CORRECT_ANSWER`, `CORRECT_EVIDENCE`, `CHANGE_LOCATOR`, `REJECT`, `MARK_UNANSWERABLE`, `FLAG_AMBIGUOUS`, `REQUEST_EXPERT_REVIEW`) with strict completeness gates & audit trail -> `docs/human-annotation-guide.md`.
  - `P15-T05` & `P15-T06` Procedure-grouped `dev` (`60`) / `val` (`20`) / `frozen_test` (`20`) splits with **`0` procedure leakage**, document SHA-256 checksums, and honest 18-category coverage gap report (`7` populated, `11` missing) -> `docs/evaluation-dataset-methodology.md`.
  - `P15-T07`, `P15-T09`, `P15-T11` Deterministic baselines + `VectorModelStore` exact cosine benchmark (`315.0 KiB`, `7.20 ms` p50) + Experiment Matrix A–J -> `docs/retrieval-experiment-results.md`, `docs/embedding-model-comparison.md`.
  - `P15-T16` Lightweight reproducible `ExperimentRegistry` exporting `docs/evidence/P15-experiment-registry.json` & `.csv`.
  - `P15-T17`, `P15-T18`, `P15-T19`, `P15-T20` Failure taxonomy, `dev+val` abstention threshold sweep, RSS (`126.27 MiB`) / peak-allocation (`6.169 MiB`) / p50-p95-p99 performance report, evidence-based model selection, and full verification suite.
- **Honestly Marked `BLOCKED` (`6` Phase 15 tasks):**
  - `P15-T08` (`BLOCKED_ENVIRONMENT` / `OPTIONAL_DEP`): Pretrained transformer catalog & E5 prefix adapter implemented, but `sentence_transformers`/`fastembed` not installed locally (`EXP-D`/`E` skipped).
  - `P15-T10` (`BLOCKED_ENVIRONMENT` / `OPTIONAL_DEP`): Cross-encoder catalog implemented, but `sentence_transformers` not installed locally (`EXP-G` skipped).
  - `P15-T12` (`BLOCKED_HUMAN_REVIEW`): IR metrics (`Precision@K`, `Recall@K`, `MRR`, `nDCG@K`, `MAP`) implemented & unit-tested, blocked on `0/100` human relevance labels.
  - `P15-T13` (`BLOCKED_HUMAN_REVIEW`): Extraction P/R/F1 harness implemented & unit-tested, blocked on exhaustive human requirement inventories.
  - `P15-T14` (`BLOCKED_HUMAN_REVIEW`): Deterministic citation validation verified, semantic entailment blocked on human labels.
  - `P15-T15` (`BLOCKED_DATA_AVAILABILITY`): Exact CER (`6.72%`) / WER (`40.0%`) measured on labeled synthetic fixture; real scanned procurement PDFs = `0`.

## 2. Preserved Master Governance Blockers (All 6 Unchanged)

- `BLOCKED_EXTERNAL`: `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` (`jnportal.ujn.gov.rs/robots.txt`).
- `BLOCKED_HUMAN_REVIEW`: `P9-T05` (and subtask `P9C-T03`, `0/100` human-verified ground truth).
