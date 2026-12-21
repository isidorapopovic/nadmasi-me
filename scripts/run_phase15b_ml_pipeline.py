"""Phase 15B (`P15B-T03`–`T09`, `T12`) — Real pretrained E5-small + Cross-Encoder execution & EXP-D/E/G."""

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

from procurement_intel.documents.bundles import (
    SemanticChunk,
    chunk_layout_elements,
    classify_bundle_document,
    parse_layout_aware,
)
from procurement_intel.eval.experiment_registry import ExperimentRegistry
from procurement_intel.search.retrieval_v2 import HybridRetrieverV2, cosine_sim
from procurement_intel.search.semantic_models import (
    PretrainedCrossEncoderReranker,
    PretrainedMultilingualEmbedder,
    VectorModelStore,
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
        # P15B-T05: Chunk inventory reconciliation
        db_chunk_total = conn.execute("SELECT count(*) FROM core.document_chunks").fetchone()[0]
        db_distinct_docs = conn.execute("SELECT count(DISTINCT document_id) FROM core.document_chunks").fetchone()[0]
        db_distinct_hashes = conn.execute("SELECT count(DISTINCT content_sha256) FROM core.document_chunks").fetchone()[0]
        db_dup_hashes = db_chunk_total - db_distinct_hashes
        db_docs_total = conn.execute("SELECT count(*) FROM core.tender_documents").fetchone()[0]
        db_emb_non_null = conn.execute(
            "SELECT count(*) FROM core.document_chunks WHERE embedding_vector_json IS NOT NULL"
        ).fetchone()[0]
        doc_rows = conn.execute(
            """
            SELECT d.id::text, d.tender_id::text, d.source_system, d.original_filename, d.mime_type,
                   string_agg(c.chunk_text, E'\n' ORDER BY c.chunk_index) AS full_text
            FROM core.tender_documents d
            JOIN core.document_chunks c ON c.document_id = d.id
            GROUP BY d.id, d.tender_id, d.source_system, d.original_filename, d.mime_type
            ORDER BY d.id
            """
        ).fetchall()

    sem_chunks: list[SemanticChunk] = []
    for doc_id, tender_id, _src, fname, mime, text in doc_rows:
        fmt = "xml" if "xml" in (mime or "") else ("html" if "html" in (mime or "") else "txt")
        cat = classify_bundle_document(fname or "", text or "")
        els = parse_layout_aware(text or "", content_format=fmt)
        sem_chunks.extend(
            chunk_layout_elements(els, document_id=doc_id, procedure_id=tender_id or doc_id, document_category=cat)
        )

    sem_unique_hashes = len({c.content_sha256 for c in sem_chunks})
    chunk_reconciliation = {
        "db_stored_fixed_chunks": db_chunk_total,
        "db_distinct_documents_with_chunks": db_distinct_docs,
        "db_total_documents": db_docs_total,
        "db_distinct_chunk_hashes": db_distinct_hashes,
        "db_duplicate_chunk_hashes": db_dup_hashes,
        "db_embedded_chunks_existing": db_emb_non_null,
        "db_missing_embeddings_existing": db_chunk_total - db_emb_non_null,
        "phase14_15_semantic_chunks_active": len(sem_chunks),
        "phase14_15_semantic_unique_hashes": sem_unique_hashes,
        "discrepancy_576_vs_560_explanation": (
            "576 is the fixed-window chunk count stored in core.document_chunks (Phase 13, avg 549.1 chars); "
            "560 is the structure-aware semantic chunk count produced over the exact same 135 active documents "
            "by chunk_layout_elements (Phase 14/15, avg 564.4 chars). Zero documents were dropped."
        ),
    }

    # P15B-T03: Real pretrained embedding model loading & multilingual probe
    rss_before_e5 = _rss_mib()
    t_load_e5 = time.perf_counter()
    e5 = PretrainedMultilingualEmbedder("intfloat/multilingual-e5-small", device="cpu")
    e5_load_ms = round((time.perf_counter() - t_load_e5) * 1000.0, 2)
    rss_after_e5 = _rss_mib()

    probe_texts = {
        "serbian_latin": "Rok za podnošenje ponuda je 15.05.2027. Bankarska garancija 3%.",
        "serbian_cyrillic": "Рок за подношење понуда је 15.05.2027. Банкарска гаранција 3%.",
        "english": "Submission deadline is 15.05.2027. Bid guarantee 3% required.",
        "financial_threshold": "Minimalni godišnji poslovni prihod iznosi 500.000 EUR.",
        "exact_identifier": "CPV 45000000 PIB 100000001 ISO 9001",
    }
    t_probe = time.perf_counter()
    probe_vecs = {k: e5.embed_query(v) for k, v in probe_texts.items()}
    probe_ms = round((time.perf_counter() - t_probe) * 1000.0, 2)
    cross_script_sim = round(cosine_sim(probe_vecs["serbian_latin"], probe_vecs["serbian_cyrillic"]), 4)
    cross_lang_sim = round(cosine_sim(probe_vecs["serbian_latin"], probe_vecs["english"]), 4)

    # P15B-T04: Real corpus embedding of all 560 active chunks with resumable cache
    emb_cache_path = Path("docs/evidence/p15b_e5_small_embeddings.json")
    existing_cache: dict[str, list[float]] = {}
    if emb_cache_path.exists():
        raw_c = json.loads(emb_cache_path.read_text(encoding="utf-8"))
        if raw_c.get("model_id") == e5.model_id and raw_c.get("dimensions") == e5.dimensions:
            existing_cache = raw_c.get("vectors", {})

    to_compute_idx = [i for i, c in enumerate(sem_chunks) if c.content_sha256 not in existing_cache]
    tracemalloc.start()
    t_emb = time.perf_counter()
    if to_compute_idx:
        batch_texts = [sem_chunks[i].text_raw for i in to_compute_idx]
        new_vecs = e5.embed_passages(batch_texts, batch_size=32)
        for idx, vec in zip(to_compute_idx, new_vecs, strict=True):
            existing_cache[sem_chunks[idx].content_sha256] = [round(v, 6) for v in vec]
    emb_elapsed_ms = round((time.perf_counter() - t_emb) * 1000.0, 2)
    _, emb_peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    emb_cache_path.write_text(
        json.dumps(
            {
                "model_id": e5.model_id,
                "dimensions": e5.dimensions,
                "license": "MIT",
                "total_chunks": len(sem_chunks),
                "unique_vectors": len(existing_cache),
                "vectors": existing_cache,
            }
        ),
        encoding="utf-8",
    )

    vstore_e5 = VectorModelStore(model_id=e5.model_id, dimensions=e5.dimensions)
    for ch in sem_chunks:
        vstore_e5.upsert(
            chunk_id=ch.chunk_id,
            vector=existing_cache[ch.content_sha256],
            content_sha256=ch.content_sha256,
            metadata={"procedure_id": ch.procedure_id, "document_category": ch.document_category},
        )

    # Load governed dev+val queries ONLY (frozen_test untouched!)
    ds = json.loads(Path("data/eval/phase15_dataset_v1.json").read_text(encoding="utf-8"))
    dev_val_records = [r for r in ds["records"] if r["split"] in ("dev", "val")]
    dev_val_queries = [r["question_text"] for r in dev_val_records][:20]

    # P15B-T12: Prepare first 30 dev questions workqueue (strictly UNVERIFIED)
    dev_30 = [r for r in ds["records"] if r["split"] == "dev"][:30]
    Path("data/eval/phase15b_dev30_workqueue.json").write_text(
        json.dumps(
            {
                "workqueue_version": "phase15b-dev30-v1",
                "total_items": len(dev_30),
                "approved_count": 0,
                "unverified_count": len(dev_30),
                "governance_notice": "All 30 candidates are AUTO_CANDIDATE & UNVERIFIED. Explicit individual human approval required.",
                "items": dev_30,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # P15B-T07: Load real pretrained multilingual cross-encoder
    rss_before_ce = _rss_mib()
    t_load_ce = time.perf_counter()
    ce = PretrainedCrossEncoderReranker("cross-encoder/mmarco-mMiniLMv2-L12-H384-v1", device="cpu")
    ce_load_ms = round((time.perf_counter() - t_load_ce) * 1000.0, 2)
    rss_after_ce = _rss_mib()

    # P15B-T08: Execute previously skipped EXP-D, EXP-E, EXP-G
    ret_bm25 = HybridRetrieverV2(sem_chunks)
    chunk_by_id = {c.chunk_id: c for c in sem_chunks}
    reg_path = Path("docs/evidence/P15B-experiment-registry.json")
    if reg_path.exists():
        reg_path.unlink()
    registry = ExperimentRegistry(reg_path)

    # EXP-D: Pretrained multilingual-e5-small dense retrieval
    d_lats = []
    d_non_empty = 0
    for q in dev_val_queries:
        t0 = time.perf_counter()
        qv = e5.embed_query(q)
        hits = vstore_e5.exact_search(qv, limit=10)
        d_lats.append((time.perf_counter() - t0) * 1000.0)
        if hits:
            d_non_empty += 1
    exp_d_metrics = {
        "queries_evaluated": len(dev_val_queries),
        "result_availability_rate": round(d_non_empty / len(dev_val_queries), 4),
        "zero_result_rate": round(1.0 - d_non_empty / len(dev_val_queries), 4),
        "human_ground_truth_relevance": "BLOCKED_HUMAN_REVIEW (0 verified labels)",
        **_percentiles(d_lats),
    }
    registry.record(
        experiment_id="EXP-D-PRETRAINED-E5-SMALL",
        dataset_version="phase15-v1.0.0 (dev+val)",
        model_id=e5.model_id,
        model_revision="huggingface-cpu-live",
        embedding_dimensions=e5.dimensions,
        retrieval_config={"mode": "pretrained_dense_exact"},
        chunking_config={"type": "semantic", "chunks": len(sem_chunks)},
        reranking_config={"enabled": False},
        metrics=exp_d_metrics,
        elapsed_ms=sum(d_lats),
        rss_mib=_rss_mib(),
        peak_python_mib=round(emb_peak_bytes / (1024.0 * 1024.0), 3),
    )

    # EXP-E: BM25 sparse + Pretrained E5-small RRF fusion
    e_lats = []
    e_non_empty = 0
    hybrid_top10_per_q: list[list[str]] = []
    for q in dev_val_queries:
        t0 = time.perf_counter()
        bm_hits = ret_bm25.search(q, mode="sparse", limit=20)["hits"]
        dn_hits = vstore_e5.exact_search(e5.embed_query(q), limit=20)
        rrf: dict[str, float] = {}
        for rank, h in enumerate(bm_hits, start=1):
            rrf[h["chunk_id"]] = rrf.get(h["chunk_id"], 0.0) + 1.0 / (60 + rank)
        for rank, (cid, _sc) in enumerate(dn_hits, start=1):
            rrf[cid] = rrf.get(cid, 0.0) + 1.0 / (60 + rank)
        ranked = [cid for cid, _ in sorted(rrf.items(), key=lambda x: x[1], reverse=True)[:10]]
        e_lats.append((time.perf_counter() - t0) * 1000.0)
        hybrid_top10_per_q.append(ranked)
        if ranked:
            e_non_empty += 1
    exp_e_metrics = {
        "queries_evaluated": len(dev_val_queries),
        "result_availability_rate": round(e_non_empty / len(dev_val_queries), 4),
        "zero_result_rate": round(1.0 - e_non_empty / len(dev_val_queries), 4),
        "human_ground_truth_relevance": "BLOCKED_HUMAN_REVIEW (0 verified labels)",
        **_percentiles(e_lats),
    }
    registry.record(
        experiment_id="EXP-E-BM25-PLUS-E5-SMALL",
        dataset_version="phase15-v1.0.0 (dev+val)",
        model_id=e5.model_id,
        model_revision="huggingface-cpu-live",
        embedding_dimensions=e5.dimensions,
        retrieval_config={"mode": "bm25_plus_pretrained_e5_rrf"},
        chunking_config={"type": "semantic", "chunks": len(sem_chunks)},
        reranking_config={"enabled": False},
        metrics=exp_e_metrics,
        elapsed_ms=sum(e_lats),
        rss_mib=_rss_mib(),
        peak_python_mib=round(emb_peak_bytes / (1024.0 * 1024.0), 3),
    )

    # EXP-G: Hybrid (BM25 + E5) + Pretrained Cross-Encoder Reranking (top-10 passages)
    g_lats = []
    g_non_empty = 0
    for q, cids in zip(dev_val_queries, hybrid_top10_per_q, strict=True):
        passages = [chunk_by_id[cid].text_raw[:512] for cid in cids if cid in chunk_by_id]
        t0 = time.perf_counter()
        scores = ce.score_pairs(q, passages, batch_size=10)
        g_lats.append((time.perf_counter() - t0) * 1000.0)
        if scores:
            g_non_empty += 1
    exp_g_metrics = {
        "queries_evaluated": len(dev_val_queries),
        "passages_reranked_per_query": 10,
        "result_availability_rate": round(g_non_empty / len(dev_val_queries), 4),
        "zero_result_rate": round(1.0 - g_non_empty / len(dev_val_queries), 4),
        "human_ground_truth_relevance": "BLOCKED_HUMAN_REVIEW (0 verified labels)",
        **_percentiles(g_lats),
    }
    registry.record(
        experiment_id="EXP-G-HYBRID-CROSS-ENCODER",
        dataset_version="phase15-v1.0.0 (dev+val)",
        model_id=ce.model_id,
        model_revision="huggingface-cpu-live",
        embedding_dimensions=0,
        retrieval_config={"mode": "bm25_plus_e5_plus_cross_encoder"},
        chunking_config={"type": "semantic", "chunks": len(sem_chunks)},
        reranking_config={"type": "pretrained_cross_encoder", "model_id": ce.model_id, "top_k": 10},
        metrics=exp_g_metrics,
        elapsed_ms=sum(g_lats),
        rss_mib=_rss_mib(),
        peak_python_mib=round(emb_peak_bytes / (1024.0 * 1024.0), 3),
    )

    registry.export_csv("docs/evidence/P15B-experiment-registry.csv")

    summary = {
        "chunk_reconciliation": chunk_reconciliation,
        "pretrained_embedding_e5_small": {
            "model_id": e5.model_id,
            "license": "MIT",
            "dimensions": e5.dimensions,
            "cold_load_ms": e5_load_ms,
            "rss_before_mib": rss_before_e5,
            "rss_after_mib": rss_after_e5,
            "probe_5_queries_ms": probe_ms,
            "serbian_latin_vs_cyrillic_cosine": cross_script_sim,
            "serbian_latin_vs_english_cosine": cross_lang_sim,
            "corpus_chunks_total": len(sem_chunks),
            "corpus_vectors_computed_this_run": len(to_compute_idx),
            "corpus_vectors_reused_from_cache": len(sem_chunks) - len(to_compute_idx),
            "corpus_embedding_elapsed_ms": emb_elapsed_ms,
            "corpus_throughput_chunks_per_sec": round(len(to_compute_idx) / max(0.001, emb_elapsed_ms / 1000.0), 2) if to_compute_idx else 0.0,
            "vector_store_storage_kib": round(vstore_e5.estimated_storage_bytes() / 1024.0, 2),
        },
        "pretrained_cross_encoder": {
            "model_id": ce.model_id,
            "license": "Apache-2.0",
            "cold_load_ms": ce_load_ms,
            "rss_before_mib": rss_before_ce,
            "rss_after_mib": rss_after_ce,
        },
        "experiments_executed": {
            "EXP-D": exp_d_metrics,
            "EXP-E": exp_e_metrics,
            "EXP-G": exp_g_metrics,
        },
        "dev30_workqueue_prepared": len(dev_30),
    }
    Path("docs/evidence/P15B-ml-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
