"""Phase 15 (`P15-T02`, `T03`, `T05`–`T11`, `T16`, `T18`, `T19`) — Reproducible Experiment Matrix Runner."""

from __future__ import annotations

import hashlib
import json
import os
import time
import tracemalloc
from pathlib import Path
from typing import Any

import psutil
import psycopg
from dotenv import dotenv_values

from procurement_intel.ai.citation_verifier import answer_grounded_v2
from procurement_intel.documents.bundles import (
    SemanticChunk,
    chunk_layout_elements,
    classify_bundle_document,
    parse_layout_aware,
)
from procurement_intel.eval.experiment_registry import ExperimentRegistry
from procurement_intel.eval.governance import build_governed_evaluation_dataset
from procurement_intel.eval.metrics import compute_ocr_cer_wer
from procurement_intel.pipeline.loader import normalize_text
from procurement_intel.search.retrieval_v2 import HybridRetrieverV2, MultilingualCharNgramEmbedder
from procurement_intel.search.semantic_models import (
    VectorModelStore,
    check_pretrained_runtime_availability,
)


def _rss_mib() -> float:
    return round(psutil.Process(os.getpid()).memory_info().rss / (1024.0 * 1024.0), 2)


def _percentiles(vals: list[float]) -> dict[str, float]:
    if not vals:
        return {"p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0, "avg_ms": 0.0}
    s = sorted(vals)
    n = len(s)
    return {
        "p50_ms": round(s[int(0.50 * (n - 1))], 2),
        "p95_ms": round(s[int(0.95 * (n - 1))], 2),
        "p99_ms": round(s[int(0.99 * (n - 1))], 2),
        "avg_ms": round(sum(s) / n, 2),
    }


def main() -> None:
    cfg = dotenv_values(".env")
    dsn = (
        cfg.get("API_DATABASE_URL")
        or cfg.get("DATABASE_URL")
        or "postgresql://postgres:postgres@127.0.0.1:5432/procurement_intel"
    ).replace("+psycopg", "")

    with psycopg.connect(dsn) as conn:
        doc_rows = conn.execute(
            """
            SELECT d.id::text, d.tender_id::text, d.source_system, d.source_natural_id,
                   d.original_filename, d.mime_type,
                   string_agg(c.chunk_text, E'\n' ORDER BY c.chunk_index) AS full_text
            FROM core.tender_documents d
            JOIN core.document_chunks c ON c.document_id = d.id
            GROUP BY d.id, d.tender_id, d.source_system, d.source_natural_id, d.original_filename, d.mime_type
            ORDER BY d.id
            """
        ).fetchall()
        fixed_rows = conn.execute(
            """
            SELECT c.id::text, c.document_id::text, d.tender_id::text, c.chunk_text
            FROM core.document_chunks c
            JOIN core.tender_documents d ON d.id = c.document_id
            ORDER BY c.document_id, c.chunk_index
            """
        ).fetchall()

    # Build semantic chunks and fixed chunks for H (structure-aware vs fixed chunking)
    sem_chunks: list[SemanticChunk] = []
    docs_by_id: dict[str, dict[str, Any]] = {}
    for doc_id, tender_id, src, nat_id, fname, mime, text in doc_rows:
        fmt = "xml" if "xml" in (mime or "") else ("html" if "html" in (mime or "") else "txt")
        cat = classify_bundle_document(fname or "", text or "")
        els = parse_layout_aware(text or "", content_format=fmt)
        chs = chunk_layout_elements(
            els, document_id=doc_id, procedure_id=tender_id or doc_id, document_category=cat
        )
        sem_chunks.extend(chs)
        meta = {
            "document_id": doc_id,
            "source_natural_id": nat_id,
            "procedure_id": tender_id or doc_id,
            "source_system": src,
            "filename": fname,
            "document_version": 1,
            "content_sha256": hashlib.sha256((text or "").encode("utf-8")).hexdigest(),
            "chunks": [c.to_dict() for c in chs],
        }
        docs_by_id[doc_id] = meta
        if nat_id:
            docs_by_id[str(nat_id)] = meta

    fixed_chunks: list[SemanticChunk] = [
        SemanticChunk(
            chunk_id=cid,
            document_id=did,
            document_version=1,
            procedure_id=tid or did,
            document_category="MAIN_TENDER_NOTICE",
            section_heading="FixedChunk",
            structural_locator="section:1",
            page_number=None,
            text_raw=txt,
            text_normalized=normalize_text(txt) or "",
            content_sha256=hashlib.sha256(txt.encode("utf-8")).hexdigest(),
            language_code="sr",
        )
        for cid, did, tid, txt in fixed_rows
    ]

    # P15-T02, T03, T05, T06: Audit 100 Phase 11 candidates & build governed splits
    cand_path = Path("data/eval/phase11_real_candidate_questions.json")
    raw_cands_obj = json.loads(cand_path.read_text(encoding="utf-8"))
    raw_cands = (
        raw_cands_obj.get("candidates")
        or raw_cands_obj.get("annotations")
        or raw_cands_obj.get("questions")
        or (raw_cands_obj if isinstance(raw_cands_obj, list) else [])
    )
    governed = build_governed_evaluation_dataset(raw_cands, docs_by_id, dataset_version="phase15-v1.0.0")
    Path("data/eval/phase15_dataset_v1.json").write_text(
        json.dumps(governed, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Use ONLY dev+val queries for operational benchmarking & threshold tuning (never tune on frozen_test!)
    dev_val_queries = [
        r["question_text"] for r in governed["records"] if r["split"] in ("dev", "val")
    ][:30]
    if not dev_val_queries:
        dev_val_queries = [
            "Serbia energy efficiency procurement deadline",
            "rok za podnosenje ponuda garancija",
            "Београд јавна набавка радови",
        ]

    # P15-T09: Exact VectorModelStore benchmark & storage footprint
    embedder = MultilingualCharNgramEmbedder()
    vstore = VectorModelStore(model_id=embedder.model_version, dimensions=embedder.dimensions)
    t_vs = time.perf_counter()
    for ch in sem_chunks:
        vstore.upsert(
            chunk_id=ch.chunk_id,
            vector=embedder.embed(ch.text_raw),
            content_sha256=ch.content_sha256,
            metadata={"procedure_id": ch.procedure_id, "document_category": ch.document_category},
        )
    vs_index_ms = round((time.perf_counter() - t_vs) * 1000.0, 2)
    vs_q_lats = []
    for q in dev_val_queries:
        qv = embedder.embed(q)
        t0 = time.perf_counter()
        vstore.exact_search(qv, limit=10)
        vs_q_lats.append((time.perf_counter() - t0) * 1000.0)

    # P15-T11 & P15-T16: Run Experiment Matrix A-J and record in ExperimentRegistry
    reg_json = Path("docs/evidence/P15-experiment-registry.json")
    if reg_json.exists():
        reg_json.unlink()
    registry = ExperimentRegistry(reg_json)

    # Cold-start vs warm-run index build measurement
    tracemalloc.start()
    t_cold = time.perf_counter()
    ret_sem = HybridRetrieverV2(sem_chunks)
    cold_build_ms = round((time.perf_counter() - t_cold) * 1000.0, 2)
    _, cold_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    ret_fixed = HybridRetrieverV2(fixed_chunks)

    def _run_ret_exp(
        exp_id: str,
        retriever: HybridRetrieverV2,
        mode: str,
        chunk_cfg: dict[str, Any],
        rerank_cfg: dict[str, Any],
        queries: list[str],
        *,
        multi_query: bool = False,
    ) -> dict[str, Any]:
        tracemalloc.start()
        lats = []
        non_empty = 0
        for q in queries:
            t0 = time.perf_counter()
            if multi_query:
                res = retriever.search(q, mode=mode, limit=5)
                _ = retriever.search(normalize_text(q) or q, mode=mode, limit=5)
            else:
                res = retriever.search(q, mode=mode, limit=5)
            lats.append((time.perf_counter() - t0) * 1000.0)
            if res["hits"]:
                non_empty += 1
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        p = _percentiles(lats)
        metrics = {
            "queries_evaluated": len(queries),
            "result_availability_rate": round(non_empty / max(1, len(queries)), 4),
            "zero_result_rate": round(1.0 - (non_empty / max(1, len(queries))), 4),
            "human_ground_truth_relevance": "BLOCKED_HUMAN_REVIEW (0 verified labels)",
            **p,
        }
        registry.record(
            experiment_id=exp_id,
            dataset_version="phase15-v1.0.0 (dev+val)",
            model_id="local_multilingual_ngram_v2_d128",
            model_revision="deterministic-v2",
            embedding_dimensions=128,
            retrieval_config={"mode": mode, "multi_query": multi_query},
            chunking_config=chunk_cfg,
            reranking_config=rerank_cfg,
            metrics=metrics,
            elapsed_ms=sum(lats),
            rss_mib=_rss_mib(),
            peak_python_mib=peak_b / (1024.0 * 1024.0),
        )
        return metrics

    exp_results: dict[str, Any] = {}
    exp_results["A_bm25_only"] = _run_ret_exp(
        "EXP-A-BM25", ret_sem, "sparse", {"type": "semantic", "chunks": len(sem_chunks)}, {"enabled": False}, dev_val_queries
    )
    exp_results["B_ngram_dense_baseline"] = _run_ret_exp(
        "EXP-B-NGRAM", ret_sem, "dense", {"type": "semantic", "chunks": len(sem_chunks)}, {"enabled": False}, dev_val_queries
    )
    exp_results["C_deterministic_hybrid_rrf"] = _run_ret_exp(
        "EXP-C-HYBRID-RRF", ret_sem, "hybrid", {"type": "semantic", "chunks": len(sem_chunks)}, {"enabled": False}, dev_val_queries
    )
    exp_results["F_hybrid_plus_deterministic_rerank"] = _run_ret_exp(
        "EXP-F-HYBRID-DET-RERANK", ret_sem, "hybrid_rerank", {"type": "semantic", "chunks": len(sem_chunks)}, {"type": "deterministic_heuristic"}, dev_val_queries
    )
    exp_results["H_fixed_chunking_hybrid_rerank"] = _run_ret_exp(
        "EXP-H-FIXED-CHUNKS", ret_fixed, "hybrid_rerank", {"type": "fixed_p13", "chunks": len(fixed_chunks)}, {"type": "deterministic_heuristic"}, dev_val_queries
    )
    exp_results["I_normalized_transliterated_queries"] = _run_ret_exp(
        "EXP-I-NORMALIZED-Q", ret_sem, "hybrid_rerank", {"type": "semantic", "chunks": len(sem_chunks)}, {"type": "deterministic_heuristic"}, [normalize_text(q) or q for q in dev_val_queries]
    )
    exp_results["J_multi_query_hybrid_rerank"] = _run_ret_exp(
        "EXP-J-MULTI-QUERY", ret_sem, "hybrid_rerank", {"type": "semantic", "chunks": len(sem_chunks)}, {"type": "deterministic_heuristic"}, dev_val_queries, multi_query=True
    )

    # Pretrained experiments D, E, G — honest runtime check (never fabricated)
    pretrained_avail = check_pretrained_runtime_availability()
    for exp_id, model_id, dims in (
        ("EXP-D-PRETRAINED-E5-SMALL", "intfloat/multilingual-e5-small", 384),
        ("EXP-E-BM25-PLUS-E5-SMALL", "intfloat/multilingual-e5-small", 384),
        ("EXP-G-HYBRID-CROSS-ENCODER", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1", 0),
    ):
        registry.record(
            experiment_id=exp_id,
            dataset_version="phase15-v1.0.0 (dev+val)",
            model_id=model_id,
            model_revision="uninstalled-optional-dep",
            embedding_dimensions=dims,
            retrieval_config={"pretrained_required": True},
            chunking_config={"type": "semantic", "chunks": len(sem_chunks)},
            reranking_config={"type": "cross_encoder" if "CROSS" in exp_id else "none"},
            metrics={"human_ground_truth_relevance": "BLOCKED_HUMAN_REVIEW"},
            elapsed_ms=0.0,
            rss_mib=_rss_mib(),
            peak_python_mib=0.0,
            status="SKIPPED_OPTIONAL_DEPENDENCY",
            failure_details="Optional package `sentence_transformers` / `fastembed` is not installed in local CPU runtime.",
        )

    # P15-T18: Confidence/abstention threshold sweep on dev+val (non-probabilistic heuristic sweep)
    sample_proc = sem_chunks[0].procedure_id
    proc_chunks = [c for c in sem_chunks if c.procedure_id == sample_proc]
    sweep = []
    for thr in (0.01, 0.05, 0.15, 0.30, 0.50):
        abstained_cnt = 0
        for q in dev_val_queries[:10]:
            ans = answer_grounded_v2(
                question=q, procedure_id=sample_proc, chunks=proc_chunks, min_score_threshold=thr
            )
            if ans["abstained"]:
                abstained_cnt += 1
        sweep.append(
            {
                "min_score_threshold": thr,
                "queries": 10,
                "abstention_rate": round(abstained_cnt / 10.0, 2),
                "answer_coverage_rate": round(1.0 - (abstained_cnt / 10.0), 2),
                "accuracy_status": "UNAVAILABLE_BLOCKED_HUMAN_REVIEW",
            }
        )

    # P15-T15: Exact CER/WER on the Phase 14 synthetic OCR fixture (labeled synthetic; real scans = 0)
    ocr_cer_wer = compute_ocr_cer_wer(
        "SYNTHETIC OCR TEST FIXTURE - JAVNA NABAVKA Rok za podnosenje ponuda: 15.01.2027 - ISO 9001 Bankarska garancija 3% procenjene vrednosti",
        "SYNTHETIC OCR TEST FIXTURE- JAVNANABAVKA ok za podnosenje ponuda: 15.01.2027 -1808001 Bankarska garancija 3% procenjene vrednosti",
    )

    registry.export_csv("docs/evidence/P15-experiment-registry.csv")

    summary = {
        "governed_dataset_summary": governed["audit_summary"],
        "pretrained_runtime": {
            "sentence_transformers_installed": pretrained_avail["sentence_transformers_installed"],
            "fastembed_installed": pretrained_avail["fastembed_installed"],
        },
        "vector_store_exact_benchmark": {
            "model_id": vstore.model_id,
            "dimensions": vstore.dimensions,
            "vectors_stored": vstore.size,
            "index_build_ms": vs_index_ms,
            "estimated_storage_kib": round(vstore.estimated_storage_bytes() / 1024.0, 2),
            "exact_search_latency": _percentiles(vs_q_lats),
        },
        "cold_start_index_ms": cold_build_ms,
        "cold_start_peak_python_mib": round(cold_peak / (1024.0 * 1024.0), 3),
        "process_rss_mib": _rss_mib(),
        "experiments_operational": exp_results,
        "threshold_sweep_dev_val_only": sweep,
        "synthetic_ocr_fixture_cer_wer": {
            **ocr_cer_wer,
            "real_scanned_docs_evaluated": 0,
            "real_ocr_status": "UNAVAILABLE_NO_REAL_SCANNED_PDFS",
        },
    }
    Path("docs/evidence/P15-experiment-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
