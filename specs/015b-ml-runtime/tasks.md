# Tasks 015B — Phase 15B (`P15B-T01` – `P15B-T15`)

| ID | Task | Status | Evidence |
|---|---|---|---|
| `P15B-T01` | Blocker Classification | **DONE** | `docs/ml-runtime-architecture.md` |
| `P15B-T02` | Dedicated ML Runtime | **DONE** | `pyproject.toml` `[ml]` (`sentence-transformers==6.3.0`, `transformers==5.27.1`, `torch==2.11.0+cpu`) |
| `P15B-T03` | Pretrained Embedding Model Execution | **DONE** | `intfloat/multilingual-e5-small` (`384d`, sr-lat/cyr `0.9371`, `docs/pretrained-model-inference-report.md`) |
| `P15B-T04` | Real Corpus Embedding | **DONE** | `560/560` real chunks (`875 KiB`, `docs/evidence/p15b_e5_small_embeddings.json`, `docs/embedding-coverage-report.md`) |
| `P15B-T05` | Chunk Inventory Reconciliation | **DONE** | `576` fixed DB vs `560` semantic across exact same `135` docs (`docs/chunk-inventory-reconciliation.md`) |
| `P15B-T06` | Vector Storage and pgvector Evaluation | **DONE** | `docs/vector-storage-comparison.md` (`VectorModelStore` exact vs `pgvector/pgvector:pg16`) |
| `P15B-T07` | Learned Cross-Encoder Runtime | **DONE** | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (`docs/learned-reranker-report.md`) |
| `P15B-T08` | Previously Skipped Experiments (`EXP-D/E/G`) | **DONE** | `docs/evidence/P15B-experiment-registry.csv`, `docs/phase15b-experiment-results.md` |
| `P15B-T09` | Experimental Resource Benchmark | **DONE** | Cold/warm load, latency, RSS (`1,579.50 MiB`), throughput (`2.59 chunks/s`), `docs/phase15b-experiment-results.md` |
| `P15B-T10` | Skipped PostgreSQL Test Remediation | **DONE** | **`91 passed, 0 skipped`** (`33.15s`) on isolated PG16 (`:5439`) |
| `P15B-T11` | OCR Preprocessing Experiments | **DONE** | Synthetic WER `40.0%` -> `5.0%`, CER `6.72%` -> `0.75%` (`docs/ocr-preprocessing-comparison.md`) |
| `P15B-T12` | Human Annotation Preparation (`dev30`) | **DONE** | `data/eval/phase15b_dev30_workqueue.json` (`30` `UNVERIFIED`), `docs/human-review-workqueue.md` |
| `P15B-T13` | Evaluation Dataset Coverage | **DONE** | `11` missing categories & required doc types documented (`docs/human-review-workqueue.md`) |
| `P15B-T14` | Reproducible Deployment | **DONE** | 10-step command sequence (`docs/ml-runtime-architecture.md`) |
| `P15B-T15` | Final Verification | **DONE** | `91 passed, 0 skipped`, `Bandit=0`, frontend `tsc/vite=0`, `EXP-D`/`E`/`G` executed live |
