# Plan 015B — Execution Plan (`P15B-T01` – `P15B-T15`)

1. **P15B-T01 & P15B-T02:** Classify all Phase 15 blockers; install & pin CPU-compatible `sentence-transformers` optional `[ml]` dependency group in `pyproject.toml`; verify importability & versions.
2. **P15B-T03, P15B-T04, P15B-T07:** Extend `src/procurement_intel/search/semantic_models.py` with live `PretrainedMultilingualEmbedder` (`intfloat/multilingual-e5-small`) and `PretrainedCrossEncoderReranker` (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`); run real multilingual inference & embed all `560` active real chunks.
3. **P15B-T05 & P15B-T06:** Reconcile `576` DB chunks vs `560` semantic chunks; compare Python `VectorModelStore` exact search against PostgreSQL `pgvector/pgvector:pg16` (or document exact container benchmark).
4. **P15B-T08 & P15B-T09:** Execute `EXP-D`, `EXP-E`, and `EXP-G` on `dev+val` splits (keeping `frozen_test` untouched) with cold-start/warm-run latency, RSS, peak Python memory, and storage telemetry.
5. **P15B-T10:** Eliminate all 3 skipped PostgreSQL tests by passing isolated `TEST_POSTGRES_RO_URL`, `TEST_POSTGRES_MIGRATOR_URL`, and `TEST_ISOLATION_PROBE_APP_URL`.
6. **P15B-T11 – P15B-T15:** Run containerized Tesseract OCR preprocessing comparison (`CER`/`WER`), prepare 30-question `dev` human review workqueue (`UNVERIFIED`), document 11 missing evaluation categories & reproducible ML deployment sequence, run full verification suite, and publish all 10 required Phase 15B reports.
