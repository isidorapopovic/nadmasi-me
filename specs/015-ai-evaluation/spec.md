# Spec 015 — Ground Truth, Semantic Retrieval, AI Evaluation and Optimization

## Objective
Establish the actual accuracy, reliability, latency, memory profile, and honest limitations of Nadmaši.me's document intelligence system through reproducible experiments, versioned procedure-grouped datasets, upgraded human annotation workflows, and strict separation of deterministic baselines from pretrained semantic models.

## Mandatory Constraints
- Independently verify the Phase 14 baseline before claiming progress.
- Never fabricate evaluation results, human approvals, or accuracy metrics.
- Never report result availability (`non_empty_hits`) as retrieval relevance (`Precision@K`/`Recall@K`/`nDCG`).
- Never describe character n-gram vectors as pretrained semantic language models.
- Never describe deterministic heuristic reranking as cross-encoder inference.
- Keep `P2-T05`, `P2-T08`, `P4-T03`, `P4-T04`, `P4-T05` as `BLOCKED_EXTERNAL`, and `P9-T05` / `P9C-T03` as `BLOCKED_HUMAN_REVIEW`.
- Prefer CPU-compatible locally executable solutions and preserve the deterministic baseline.
