"""Phase 9 (`P9-T05`) — Reproducible Serbian retrieval & citation-grounded Q&A evaluation framework."""

from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy.orm import Session

from procurement_intel.search.hybrid import hybrid_search_documents


@dataclass(frozen=True)
class RetrievalCase:
    case_id: str
    query: str
    script: str  # "latin" | "cyrillic" | "latin_ascii"
    expected_document_id: str


@dataclass(frozen=True)
class RetrievalEvalMetrics:
    mode: str
    total_cases: int
    precision_at_k: float
    recall_at_k: float
    mrr: float
    ndcg_at_k: float
    zero_result_rate: float
    avg_latency_ms: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_retrieval_mode(
    session: Session,
    cases: list[RetrievalCase],
    *,
    mode: str,
    k: int = 5,
) -> RetrievalEvalMetrics:
    """Measure Precision@K, Recall@K, MRR, nDCG@K, zero-result rate, and latency."""
    if not cases:
        return RetrievalEvalMetrics(mode, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    prec_sum = rec_sum = mrr_sum = ndcg_sum = 0.0
    zero_results = 0
    latencies: list[float] = []

    for case in cases:
        t0 = time.perf_counter()
        hits = hybrid_search_documents(session, query=case.query, mode=mode, limit=k)
        latencies.append((time.perf_counter() - t0) * 1000.0)

        if not hits:
            zero_results += 1
            continue

        doc_ids = [h.document_id for h in hits]
        rel = [1 if d == case.expected_document_id else 0 for d in doc_ids]
        prec_sum += sum(rel) / k
        rec_sum += 1.0 if any(rel) else 0.0
        for rank, is_rel in enumerate(rel, start=1):
            if is_rel:
                mrr_sum += 1.0 / rank
                ndcg_sum += 1.0 / math.log2(rank + 1)
                break

    n = len(cases)
    return RetrievalEvalMetrics(
        mode=mode,
        total_cases=n,
        precision_at_k=round(prec_sum / n, 4),
        recall_at_k=round(rec_sum / n, 4),
        mrr=round(mrr_sum / n, 4),
        ndcg_at_k=round(ndcg_sum / n, 4),
        zero_result_rate=round(zero_results / n, 4),
        avg_latency_ms=round(sum(latencies) / n, 2),
    )
