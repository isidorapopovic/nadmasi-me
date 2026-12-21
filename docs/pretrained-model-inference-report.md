# Phase 15B (`P15B-T03`) — Pretrained Model Inference Report

**Model Executed:** `intfloat/multilingual-e5-small` (MIT license, 384 dimensions, CPU-only via `sentence-transformers==6.3.0`, `torch==2.11.0+cpu`)  
**Raw Evidence:** `docs/evidence/P15B-ml-summary.json`

## 1. Measured Runtime & Resource Profile

| Metric | Measured Value |
|---|---|
| Model ID & License | `intfloat/multilingual-e5-small` (`MIT`) |
| Embedding dimensions | **384** |
| Cold load time (incl. initial HF download) | `105,449.44 ms` |
| Process RSS before -> after load | `103.98 MiB` -> **`1,267.60 MiB`** (`+1,163.62 MiB`) |
| 5-query multilingual probe latency | `5,529.66 ms` (first-call JIT warmup) |
| Warm single-query dense search (`EXP-D`, 20 queries) | **`p50 = 50.85 ms`**, **`p95 = 65.71 ms`**, `avg = 59.88 ms` |

## 2. Live Multilingual & Cross-Script Semantic Probes

- **Serbian Latin vs Serbian Cyrillic** (`"Rok za podnošenje ponuda je 15.05.2027. Bankarska garancija 3%."` vs `"Рок за подношење понуда је 15.05.2027. Банкарска гаранција 3%."`): cosine similarity = **`0.9371`**
- **Serbian Latin vs English** (`"Submission deadline is 15.05.2027. Bid guarantee 3% required."`): cosine similarity = **`0.9018`**
- Input formatting enforced strictly via `format_model_input`: `"query: ..."` for queries, `"passage: ..."` for document chunks.
