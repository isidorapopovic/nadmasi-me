"""Reproducible Phase 14 (`P14-T15`) benchmark over stored real procurement documents."""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

import psycopg
from dotenv import dotenv_values

from procurement_intel.ai.citation_verifier import answer_grounded_v2
from procurement_intel.documents.bundles import (
    chunk_layout_elements,
    classify_bundle_document,
    parse_layout_aware,
)
from procurement_intel.documents.requirements_v2 import extract_canonical_requirements
from procurement_intel.documents.resumable import IncrementalDocumentProcessor
from procurement_intel.search.retrieval_v2 import HybridRetrieverV2


def main() -> None:
    cfg = dotenv_values(".env")
    dsn = (
        cfg.get("API_DATABASE_URL")
        or cfg.get("DATABASE_URL")
        or "postgresql://postgres:postgres@127.0.0.1:5432/procurement_intel"
    ).replace("+psycopg", "")

    with psycopg.connect(dsn) as conn:
        docs = conn.execute(
            """
            SELECT d.id::text, d.tender_id::text, d.source_system, d.original_filename, d.mime_type,
                   string_agg(c.chunk_text, E'\n' ORDER BY c.chunk_index) AS full_text
            FROM core.tender_documents d
            JOIN core.document_chunks c ON c.document_id = d.id
            GROUP BY d.id, d.tender_id, d.source_system, d.original_filename, d.mime_type
            ORDER BY d.id
            """
        ).fetchall()
        existing_chunk_count = conn.execute("SELECT count(*) FROM core.document_chunks").fetchone()[0]
        existing_avg_len = conn.execute(
            "SELECT round(avg(length(chunk_text)), 1) FROM core.document_chunks"
        ).fetchone()[0]

    t0 = time.perf_counter()
    sem_chunks = []
    cat_counts: Counter[str] = Counter()
    loaded_docs = 0
    for doc_id, tender_id, _src, fname, mime, text in docs:
        if not text or not text.strip():
            continue
        loaded_docs += 1
        fmt = "xml" if "xml" in (mime or "") else ("html" if "html" in (mime or "") else "txt")
        cat = classify_bundle_document(fname or "", text)
        cat_counts[cat] += 1
        els = parse_layout_aware(text, content_format=fmt)
        ch = chunk_layout_elements(
            els,
            document_id=doc_id,
            procedure_id=tender_id or "unknown",
            document_category=cat,
        )
        sem_chunks.extend(ch)
    chunk_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    t1 = time.perf_counter()
    reqs = extract_canonical_requirements(sem_chunks)
    req_ms = round((time.perf_counter() - t1) * 1000.0, 2)
    req_by_cat = Counter(r.category for r in reqs)
    req_with_threshold = sum(1 for r in reqs if r.numeric_threshold is not None)
    req_with_deadline = sum(1 for r in reqs if r.applicable_deadline is not None)

    t2 = time.perf_counter()
    retriever = HybridRetrieverV2(sem_chunks)
    index_ms = round((time.perf_counter() - t2) * 1000.0, 2)

    queries = [
        "Serbia energy efficiency procurement deadline",
        "rok za podnosenje ponuda garancija",
        "World Bank consulting services Belgrade",
        "ISO 9001 certificate eligibility criteria",
        "Београд јавна набавка радови",
        "CPV 45000000 construction works EUR",
        "award criteria contract value",
        "submission deadline 2026",
        "financial capacity annual turnover",
        "technical specifications equipment",
    ]

    mode_stats = {}
    for mode in ("sparse", "dense", "hybrid", "hybrid_rerank"):
        latencies = []
        non_empty = 0
        top1_scores = []
        for q in queries:
            qs = time.perf_counter()
            res = retriever.search(q, mode=mode, limit=5)
            latencies.append((time.perf_counter() - qs) * 1000.0)
            if res["hits"]:
                non_empty += 1
                top1_scores.append(res["hits"][0]["final_score"])
        mode_stats[mode] = {
            "queries": len(queries),
            "non_empty_hits": non_empty,
            "zero_result_rate": round(1.0 - (non_empty / len(queries)), 3),
            "avg_latency_ms": round(sum(latencies) / len(latencies), 2),
            "p95_latency_ms": round(sorted(latencies)[int(0.95 * (len(latencies) - 1))], 2),
            "avg_top1_score": round(sum(top1_scores) / len(top1_scores), 4) if top1_scores else 0.0,
        }

    sample_proc = sem_chunks[0].procedure_id if sem_chunks else "none"
    qa_sample = answer_grounded_v2(
        question="What is the procurement scope and deadline?",
        procedure_id=sample_proc,
        chunks=[c for c in sem_chunks if c.procedure_id == sample_proc],
    )

    # Phase 14B resumable processing + unchanged re-embedding skip + peak memory telemetry
    doc_payloads = [
        {
            "document_id": doc_id,
            "procedure_id": tender_id or "unknown",
            "filename": fname or "",
            "mime_type": mime or "",
            "text": text or "",
        }
        for doc_id, tender_id, _src, fname, mime, text in docs
    ]
    ckpt_file = Path("docs/evidence/p14_resumable_checkpoint.json")
    if ckpt_file.exists():
        ckpt_file.unlink()
    proc = IncrementalDocumentProcessor(ckpt_file)
    _, pass1_partial = proc.process_documents(doc_payloads, max_docs=50)
    _, pass2_resume = proc.process_documents(doc_payloads)
    _, pass3_unchanged = proc.process_documents(doc_payloads)

    out = {
        "real_documents_processed": loaded_docs,
        "existing_fixed_chunks": existing_chunk_count,
        "existing_fixed_avg_chars": float(existing_avg_len or 0),
        "semantic_chunks_produced": len(sem_chunks),
        "semantic_avg_chars": round(sum(len(c.text_raw) for c in sem_chunks) / max(1, len(sem_chunks)), 1),
        "chunking_elapsed_ms": chunk_ms,
        "doc_categories": dict(cat_counts),
        "requirements_extracted_total": len(reqs),
        "requirements_with_numeric_threshold": req_with_threshold,
        "requirements_with_deadline": req_with_deadline,
        "requirements_by_category": dict(req_by_cat),
        "requirement_extraction_ms": req_ms,
        "hybrid_index_build_ms": index_ms,
        "embedding_model": retriever._embedder.model_version,
        "embedding_dimensions": retriever._embedder.dimensions,
        "embedding_license": IncrementalDocumentProcessor.model_license,
        "resumable_incremental_runs": {
            "pass1_partial_50_docs": pass1_partial.to_dict(),
            "pass2_resume_135_docs": pass2_resume.to_dict(),
            "pass3_unchanged_recheck": pass3_unchanged.to_dict(),
        },
        "retrieval_modes": mode_stats,
        "sample_grounded_qa": {
            "procedure_id": sample_proc,
            "abstained": qa_sample["abstained"],
            "citations_verified": len(qa_sample["citations"]),
            "confidence": qa_sample["confidence"],
            "query_class": qa_sample["query_class"],
        },
        "human_ground_truth_accuracy": "UNAVAILABLE_BLOCKED_HUMAN_REVIEW (0/100 verified ground-truth answers)",
    }
    Path("docs/evidence").mkdir(parents=True, exist_ok=True)
    Path("docs/evidence/P14-benchmark-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
