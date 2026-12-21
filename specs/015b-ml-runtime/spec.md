# Spec 015B — ML Runtime, Semantic Retrieval Execution and Evaluation Blocker Remediation

## Objective
Resolve all technically controllable Phase 15 blockers (`P15-T08`, `P15-T10`, and the 3 skipped PostgreSQL tests) by deploying a reproducible CPU-only ML runtime, executing real pretrained multilingual embedding (`intfloat/multilingual-e5-small`) and cross-encoder reranking (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) inference across the real 135-document corpus, running previously skipped experiments `EXP-D`, `EXP-E`, and `EXP-G`, reconciling chunk inventory (`576` vs `560`), evaluating `pgvector`, running OCR preprocessing experiments, and preparing the first 30 `dev` questions for human review.

## Mandatory Constraints
- Preserve existing database records, deterministic baselines, and passing tests.
- Never fabricate relevance accuracy or auto-approve human annotations.
- Keep all 5 external `jnportal` tasks (`P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05`) and human-review gates (`P9-T05`, `P9C-T03`) explicitly `BLOCKED`.
- Support CPU-only execution without paid API dependencies.
