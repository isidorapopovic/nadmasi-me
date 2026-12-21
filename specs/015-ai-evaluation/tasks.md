# Tasks 015 — Phase 15 (`P15-T01` – `P15-T20`)

| ID | Task | Status | Evidence / Blocker |
|---|---|---|---|
| `P15-T01` | Phase 14 Independent Verification | **DONE** | `docs/phase15-baseline-verification.md`, `docs/evidence/P15-baseline-audit.json` |
| `P15-T02` | Evaluation Corpus Audit | **DONE** | `docs/evaluation-corpus-audit.md` (`100` candidates audited) |
| `P15-T03` | Ground-Truth Candidate Preparation | **DONE** | `data/eval/phase15_dataset_v1.json` (`100` `UNVERIFIED` candidates) |
| `P15-T04` | Human Annotation Workspace | **DONE** | `annotations.py`, `commercial_routes.py`, `EvaluationPage.tsx` (8 actions), `docs/human-annotation-guide.md` |
| `P15-T05` | Evaluation Dataset Governance | **DONE** | `src/procurement_intel/eval/governance.py` (`dev=60`/`val=20`/`frozen_test=20`, `0` leakage) |
| `P15-T06` | Expanded Evaluation Categories | **DONE** | `18`-category mapping (`7` populated, `11` honest corpus gaps reported) |
| `P15-T07` | Deterministic Retrieval Baselines | **DONE** | `EXP-A`, `B`, `C`, `F`, `H`, `I`, `J` recorded in `docs/evidence/P15-experiment-registry.csv` |
| `P15-T08` | Pretrained Multilingual Semantic Embeddings | **BLOCKED_ENVIRONMENT** | Adapter & E5 prefixing built (`semantic_models.py`); `sentence_transformers`/`fastembed` not installed locally |
| `P15-T09` | Vector Storage Evaluation | **DONE** | `VectorModelStore` exact benchmark (`315 KiB`, `7.20 ms` p50), `pgvector` Alpine gap documented |
| `P15-T10` | Learned Reranking | **BLOCKED_ENVIRONMENT** | Cross-encoder catalog built (`docs/reranking-model-comparison.md`); `sentence_transformers` not installed locally |
| `P15-T11` | Retrieval Experiment Matrix | **DONE** | `scripts/run_phase15_experiments.py`, `docs/retrieval-experiment-results.md` |
| `P15-T12` | Retrieval Evaluation Metrics | **BLOCKED_HUMAN_REVIEW** | `compute_retrieval_metrics` implemented & unit-tested; `0/100` human relevance labels |
| `P15-T13` | Requirement Extraction Evaluation | **BLOCKED_HUMAN_REVIEW** | `evaluate_requirement_extraction` implemented & unit-tested; no exhaustive human requirement labels |
| `P15-T14` | Citation and Answer Evaluation | **BLOCKED_HUMAN_REVIEW** | Deterministic validity verified; semantic entailment blocked on human labels (`docs/citation-evaluation.md`) |
| `P15-T15` | OCR Evaluation | **BLOCKED_DATA_AVAILABILITY** | Synthetic CER `6.72%` / WER `40.0%` measured; `0` real scanned procurement PDFs (`docs/ocr-evaluation.md`) |
| `P15-T16` | Experiment Tracking | **DONE** | `src/procurement_intel/eval/experiment_registry.py` (`P15-experiment-registry.json` & `.csv`) |
| `P15-T17` | AI Failure Taxonomy | **DONE** | `docs/ai-failure-taxonomy.md` |
| `P15-T18` | Confidence and Abstention Optimization | **DONE (Operational Sweep)** | `docs/confidence-calibration.md` (`dev+val` sweep; final accuracy `BLOCKED_HUMAN_REVIEW`) |
| `P15-T19` | Performance and Resource Benchmark | **DONE** | `docs/phase15-performance-report.md` (RSS `126.27 MiB`, peak `6.169 MiB`, p50/p95/p99) |
| `P15-T20` | Model Selection and Final Verification | **DONE** | `docs/model-selection-report.md`, `88 passed, 3 skipped`, `Bandit=0`, frontend `tsc/vite=0` |
