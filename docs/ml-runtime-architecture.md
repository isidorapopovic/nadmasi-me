# Phase 15B (`P15B-T01`, `P15B-T02`, `P15B-T14`) — ML Runtime Architecture & Reproducible Deployment

## 1. Phase 15 Blocker Classification (`P15B-T01`)

| Blocker | Classification | Resolution in Phase 15B |
|---|---|---|
| `P15-T08` Pretrained multilingual embeddings | **Technically controllable / Environment-dependent** | **RESOLVED** — Installed CPU `sentence-transformers==6.3.0`, executed `intfloat/multilingual-e5-small` (`384d`) across all `560` real chunks. |
| `P15-T10` Learned cross-encoder reranking | **Technically controllable / Environment-dependent** | **RESOLVED** — Executed `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` in `EXP-G` (`653.51 ms` p50). |
| 3 Skipped PostgreSQL tests | **Technically controllable** | **RESOLVED** — Passed isolated `TEST_POSTGRES_RO_URL`, `TEST_POSTGRES_MIGRATOR_URL`, `TEST_ISOLATION_PROBE_APP_URL` -> **`91 passed, 0 skipped`**. |
| `P15-T12`, `T13`, `T14`, `P9-T05`, `P9C-T03` | **Human-review-dependent** | Remains **`BLOCKED_HUMAN_REVIEW`** (`0/100` human-verified ground truth; 30-question `dev` workqueue prepared). |
| `P15-T15` Real scanned OCR & 11 eval categories | **Data-availability-dependent** | Remains **`BLOCKED_DATA_AVAILABILITY`** (`0` real scanned PDFs; synthetic OCR WER reduced `40.0%` -> `5.0%`). |
| `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` | **External authorization-dependent** | Remains **`BLOCKED_EXTERNAL`** (`jnportal.ujn.gov.rs/robots.txt`). |

## 2. Selected Minimal CPU-Only ML Runtime (`P15B-T02`)

Declared as an optional dependency group `[project.optional-dependencies] ml` in `pyproject.toml` so the core deterministic platform runs with zero ML overhead when disabled:
- `sentence-transformers==6.3.0`
- `transformers==5.27.1`
- `tokenizers==0.23.3`
- `huggingface-hub==2.8.0`
- `torch==2.11.0+cpu`
- `psutil>=6.0.0`

## 3. Reproducible Deployment Command Sequence (`P15B-T14`)

```powershell
# 1. Start PostgreSQL 16
docker compose up -d postgres

# 2. Start deterministic core application (works WITHOUT optional ML runtime)
uvicorn procurement_intel.api.app:create_app --factory --host 127.0.0.1 --port 8000

# 3. Enable optional CPU ML runtime
pip install -e ".[ml]"

# 4-8. Download verified models, embed all 560 real chunks, run EXP-D / EXP-E / EXP-G
$env:PYTHONPATH = "src"
python scripts/run_phase15b_ml_pipeline.py

# 9. Run full zero-skip isolated PostgreSQL 16 verification suite
docker compose -f docker-compose.test.yml -p nadmasi-ephemeral-test up -d --wait
$env:TEST_DATABASE_URL = "postgresql+psycopg://proc_test_migrator:ephemeral_test_migrator_pw@127.0.0.1:5439/procurement_intel_ephemeral_test"
$env:TEST_ADMIN_DATABASE_URL = "postgresql+psycopg://test_admin:ephemeral_test_super_pw_only@127.0.0.1:5439/procurement_intel_ephemeral_test"
$env:TEST_RO_DATABASE_URL = "postgresql+psycopg://proc_test_ro:ephemeral_test_ro_pw@127.0.0.1:5439/procurement_intel_ephemeral_test"
$env:TEST_INGESTOR_DATABASE_URL = "postgresql+psycopg://proc_test_ingestor:ephemeral_test_ingestor_pw@127.0.0.1:5439/procurement_intel_ephemeral_test"
$env:TEST_POSTGRES_RO_URL = $env:TEST_RO_DATABASE_URL
$env:TEST_POSTGRES_MIGRATOR_URL = $env:TEST_DATABASE_URL
$env:TEST_ISOLATION_PROBE_APP_URL = "postgresql+psycopg://proc_test_migrator:ephemeral_test_migrator_pw@127.0.0.1:5432/procurement_intel"
pytest -rs -q
docker compose -f docker-compose.test.yml -p nadmasi-ephemeral-test down -v

# 10. Disable optional ML functionality
pip uninstall -y sentence-transformers transformers
# Core deterministic HybridRetrieverV2 & Commercial MVP remain 100% operational.
```
