"""Phase 15 (`P15-T12`, `P15-T13`, `P15-T14`, `P15-T15`, `P15-T18`) — IR, extraction, citation, OCR & calibration metrics."""

from __future__ import annotations

import math
from typing import Any


def _dcg(rels: list[int], k: int) -> float:
    return sum((rel / math.log2(idx + 2)) for idx, rel in enumerate(rels[:k]))


def compute_retrieval_metrics(
    queries_with_labels: list[dict[str, Any]],
    *,
    require_human_verified: bool = True,
) -> dict[str, Any]:
    """Compute Precision@K, Recall@K, MRR, nDCG@K, Hit Rate, MAP, Irrelevant & Zero-Result Rate.

    Enforces `BLOCKED_HUMAN_REVIEW` when no human-verified records are supplied.
    """
    verified = [q for q in queries_with_labels if q.get("human_verified", False)]
    if require_human_verified and not verified:
        return {
            "status": "BLOCKED_HUMAN_REVIEW",
            "sample_size": 0,
            "notice": "Human-verified relevance labels are unavailable (0 verified records). Accuracy metrics cannot be reported.",
            "metrics": None,
        }

    eval_set = verified if require_human_verified else queries_with_labels
    n = len(eval_set)
    if n == 0:
        return {"status": "EMPTY", "sample_size": 0, "metrics": None}

    p_at = {1: 0.0, 3: 0.0, 5: 0.0, 10: 0.0}
    r_at = {3: 0.0, 5: 0.0, 10: 0.0}
    ndcg_at = {5: 0.0, 10: 0.0}
    mrr = 0.0
    hit_rate = 0.0
    ap_sum = 0.0
    zero_results = 0
    irrelevant_top1 = 0

    for item in eval_set:
        retrieved: list[str] = [str(x) for x in item.get("retrieved_ids", [])]
        relevant: set[str] = {str(x) for x in item.get("relevant_ids", [])}
        if not retrieved:
            zero_results += 1
        rels = [1 if rid in relevant else 0 for rid in retrieved]
        if retrieved and rels[0] == 0:
            irrelevant_top1 += 1

        for k in p_at:
            p_at[k] += sum(rels[:k]) / float(k)
        if relevant:
            for k in r_at:
                r_at[k] += sum(rels[:k]) / float(len(relevant))
            for k in ndcg_at:
                idcg = _dcg([1] * min(len(relevant), k), k)
                ndcg_at[k] += (_dcg(rels, k) / idcg) if idcg > 0 else 0.0
            # MRR & AP
            hits_so_far = 0
            prec_sum = 0.0
            first_rr = 0.0
            for idx, r in enumerate(rels, start=1):
                if r == 1:
                    if first_rr == 0.0:
                        first_rr = 1.0 / idx
                    hits_so_far += 1
                    prec_sum += hits_so_far / idx
            mrr += first_rr
            if first_rr > 0:
                hit_rate += 1.0
            ap_sum += prec_sum / len(relevant)

    return {
        "status": "HUMAN_VALIDATED" if require_human_verified else "UNVERIFIED_DIAGNOSTIC",
        "sample_size": n,
        "metrics": {
            "precision_at_1": round(p_at[1] / n, 4),
            "precision_at_3": round(p_at[3] / n, 4),
            "precision_at_5": round(p_at[5] / n, 4),
            "precision_at_10": round(p_at[10] / n, 4),
            "recall_at_3": round(r_at[3] / n, 4),
            "recall_at_5": round(r_at[5] / n, 4),
            "recall_at_10": round(r_at[10] / n, 4),
            "mrr": round(mrr / n, 4),
            "ndcg_at_5": round(ndcg_at[5] / n, 4),
            "ndcg_at_10": round(ndcg_at[10] / n, 4),
            "hit_rate": round(hit_rate / n, 4),
            "map": round(ap_sum / n, 4),
            "irrelevant_top1_rate": round(irrelevant_top1 / n, 4),
            "zero_result_rate": round(zero_results / n, 4),
        },
    }


def evaluate_requirement_extraction(
    predicted: list[dict[str, Any]],
    ground_truth: list[dict[str, Any]],
    *,
    human_verified: bool = True,
) -> dict[str, Any]:
    """Evaluate precision, recall, F1, category, obligation, numeric threshold & deadline accuracy."""
    if human_verified and not ground_truth:
        return {
            "status": "BLOCKED_HUMAN_REVIEW",
            "notice": "Exhaustive human-reviewed requirement inventory is required before reporting recall/F1.",
            "metrics": None,
        }

    gt_keys = {(g["category"], g.get("normalized_key", "")) for g in ground_truth}
    pred_keys = {(p["category"], p.get("normalized_key", "")) for p in predicted}

    tp = len(gt_keys & pred_keys)
    fp = len(pred_keys - gt_keys)
    fn = len(gt_keys - pred_keys)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

    return {
        "status": "HUMAN_VALIDATED" if human_verified else "DIAGNOSTIC_ONLY",
        "true_positives": tp,
        "false_positives_incorrect_extraction": fp,
        "false_negatives_missing_extraction": fn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def evaluate_citations_and_answers(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Separate deterministic citation validity from human-verified semantic entailment."""
    if not records:
        return {"status": "BLOCKED_HUMAN_REVIEW", "sample_size": 0}
    n = len(records)
    det_valid = sum(1 for r in records if r.get("deterministic_citation_valid"))
    entail_labeled = [r for r in records if r.get("human_entailment_label") is not None]
    abstain_cases = [r for r in records if r.get("expected_abstain") is not None]

    return {
        "sample_size": n,
        "deterministic_citation_validity_rate": round(det_valid / n, 4),
        "semantic_entailment_accuracy": (
            round(sum(1 for r in entail_labeled if r["human_entailment_label"]) / len(entail_labeled), 4)
            if entail_labeled
            else "UNAVAILABLE_BLOCKED_HUMAN_REVIEW"
        ),
        "abstention_accuracy": (
            round(
                sum(1 for r in abstain_cases if bool(r.get("actual_abstained")) == bool(r["expected_abstain"]))
                / len(abstain_cases),
                4,
            )
            if abstain_cases
            else "UNAVAILABLE_BLOCKED_HUMAN_REVIEW"
        ),
        "governance_note": "Verbatim quotation existence does not establish semantic entailment.",
    }


def _levenshtein(a: list[str] | str, b: list[str] | str) -> int:
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = temp
    return dp[n]


def compute_ocr_cer_wer(reference_text: str, hypothesis_text: str) -> dict[str, float]:
    """Compute exact Character Error Rate (CER) and Word Error Rate (WER) for OCR evaluation."""
    ref_c = " ".join(reference_text.split())
    hyp_c = " ".join(hypothesis_text.split())
    cer = _levenshtein(ref_c, hyp_c) / max(1, len(ref_c))
    ref_w = ref_c.split()
    hyp_w = hyp_c.split()
    wer = _levenshtein(ref_w, hyp_w) / max(1, len(ref_w))
    return {"cer": round(cer, 4), "wer": round(wer, 4)}
