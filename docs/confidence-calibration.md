# Phase 15 (`P15-T18`) — Confidence & Abstention Optimization

**Sweep Split:** `phase15-v1.0.0 (dev+val)` ONLY (`frozen_test` untouched)  
**Raw Evidence:** `docs/evidence/P15-experiment-summary.json`

## 1. Heuristic Threshold Sweep (`min_score_threshold`)

> **Calibration Warning:** `HybridRetrieverV2` and `answer_grounded_v2` emit **uncalibrated heuristic scores** (`confidence_is_not_verified_accuracy: true`). They MUST NOT be presented as calibrated probabilities of correctness.

| `min_score_threshold` | Queries (`dev+val`) | Answer Coverage Rate | Abstention Rate | Accuracy Status |
|---|---|---|---|---|
| `0.01` | 10 | `1.00` | `0.00` | `UNAVAILABLE_BLOCKED_HUMAN_REVIEW` |
| `0.05` (current default) | 10 | `1.00` | `0.00` | `UNAVAILABLE_BLOCKED_HUMAN_REVIEW` |
| `0.15` | 10 | `1.00` | `0.00` | `UNAVAILABLE_BLOCKED_HUMAN_REVIEW` |
| `0.30` | 10 | `1.00` | `0.00` | `UNAVAILABLE_BLOCKED_HUMAN_REVIEW` |
| `0.50` | 10 | `0.20` | `0.80` | `UNAVAILABLE_BLOCKED_HUMAN_REVIEW` |

## 2. Escalation Policy
- Any response with `confidence < 0.70` or `len(contradictions) > 0` sets `review_recommendation = "HUMAN_REVIEW_REQUIRED"`.
- Final optimal threshold selection (`Precision`/`Abstention` Pareto frontier) remains blocked until human-verified `val` labels are completed.
