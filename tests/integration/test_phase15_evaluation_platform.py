"""Phase 15 (`P15-T20`) — Dataset governance, IR/extraction/citation/OCR metrics, registry & vector store tests."""

from __future__ import annotations

import pytest

from procurement_intel.eval.annotations import AnnotationStore
from procurement_intel.eval.experiment_registry import ExperimentRegistry
from procurement_intel.eval.governance import build_governed_evaluation_dataset
from procurement_intel.eval.metrics import (
    compute_ocr_cer_wer,
    compute_retrieval_metrics,
    evaluate_citations_and_answers,
    evaluate_requirement_extraction,
)
from procurement_intel.search.semantic_models import (
    VectorModelStore,
    format_model_input,
)


def test_governed_dataset_splits_without_procedure_leakage() -> None:
    docs = {
        f"doc-{i}": {
            "document_id": f"doc-{i}",
            "procedure_id": f"proc-{i}",
            "content_sha256": f"{i:064x}",
            "chunks": [{"chunk_id": f"c-{i}", "text_raw": f"Rok za ponude {i}.05.2027", "structural_locator": "section:1"}],
        }
        for i in range(1, 11)
    }
    raw = [
        {"id": f"Q{i}", "question": f"Koji je rok za podnošenje ponuda za nabavku {i}?", "document_id": f"doc-{i}", "script": "latin"}
        for i in range(1, 11)
    ] + [
        # Duplicate question should be removed with change_history
        {"id": "Q-DUP", "question": "Koji je rok za podnošenje ponuda za nabavku 1?", "document_id": "doc-1", "script": "latin"},
        # Orphan doc should be removed
        {"id": "Q-ORPHAN", "question": "Pitanje bez dokumenta u bazi?", "document_id": "missing-doc", "script": "latin"},
    ]
    ds = build_governed_evaluation_dataset(raw, docs)
    assert ds["audit_summary"]["retained_governed_records"] == 10
    assert ds["audit_summary"]["removed_or_revised_count"] == 2
    assert ds["audit_summary"]["procedure_leakage_across_splits"] == 0
    assert all(r["human_review_status"] == "UNVERIFIED" for r in ds["records"])
    assert set(ds["audit_summary"]["split_counts"].keys()) == {"dev", "val", "frozen_test"}


def test_metrics_enforce_human_review_gate_and_compute_exact_ir_scores() -> None:
    # Unverified records MUST return BLOCKED_HUMAN_REVIEW
    blocked = compute_retrieval_metrics(
        [{"retrieved_ids": ["c1"], "relevant_ids": ["c1"], "human_verified": False}],
        require_human_verified=True,
    )
    assert blocked["status"] == "BLOCKED_HUMAN_REVIEW"
    assert blocked["metrics"] is None

    # Verified records compute exact Precision@1, MRR, nDCG@5
    verified = compute_retrieval_metrics(
        [
            {"retrieved_ids": ["c1", "c2"], "relevant_ids": ["c1"], "human_verified": True},
            {"retrieved_ids": ["c3", "c2"], "relevant_ids": ["c2"], "human_verified": True},
        ],
        require_human_verified=True,
    )
    assert verified["status"] == "HUMAN_VALIDATED"
    assert verified["metrics"]["precision_at_1"] == 0.5
    assert verified["metrics"]["mrr"] == 0.75
    assert verified["metrics"]["hit_rate"] == 1.0

    # Requirement extraction P/R/F1 distinguishes FP vs FN
    req_eval = evaluate_requirement_extraction(
        predicted=[{"category": "certifications", "normalized_key": "iso 9001"}, {"category": "bid_guarantees", "normalized_key": "5%"}],
        ground_truth=[{"category": "certifications", "normalized_key": "iso 9001"}, {"category": "submission_deadlines", "normalized_key": "2027-01-15"}],
        human_verified=True,
    )
    assert req_eval["true_positives"] == 1
    assert req_eval["false_positives_incorrect_extraction"] == 1
    assert req_eval["false_negatives_missing_extraction"] == 1
    assert req_eval["f1"] == 0.5

    # Citation evaluation separates deterministic validity from semantic entailment
    cit_eval = evaluate_citations_and_answers(
        [{"deterministic_citation_valid": True, "human_entailment_label": None, "expected_abstain": None}]
    )
    assert cit_eval["deterministic_citation_validity_rate"] == 1.0
    assert cit_eval["semantic_entailment_accuracy"] == "UNAVAILABLE_BLOCKED_HUMAN_REVIEW"

    # OCR CER/WER exact check
    ocr = compute_ocr_cer_wer("ISO 9001 rok", "ISO 9001 rok")
    assert ocr == {"cer": 0.0, "wer": 0.0}


def test_vector_model_store_rejects_dimension_mismatch_and_e5_prefixing() -> None:
    assert format_model_input("intfloat/multilingual-e5-small", "garancija", is_query=True) == "query: garancija"
    assert format_model_input("intfloat/multilingual-e5-small", "garancija", is_query=False) == "passage: garancija"

    store = VectorModelStore(model_id="test-d4", dimensions=4)
    assert store.upsert(chunk_id="c1", vector=[1.0, 0.0, 0.0, 0.0], content_sha256="a" * 64, metadata={"cat": "A"}) is True
    # Unchanged checksum returns False (cache skip)
    assert store.upsert(chunk_id="c1", vector=[1.0, 0.0, 0.0, 0.0], content_sha256="a" * 64, metadata={"cat": "A"}) is False
    # Incompatible dimension rejected
    with pytest.raises(ValueError, match="Dimension mismatch"):
        store.upsert(chunk_id="c2", vector=[1.0, 0.0], content_sha256="b" * 64, metadata={})

    hits = store.exact_search([1.0, 0.0, 0.0, 0.0], filters={"cat": "A"}, limit=5)
    assert hits and hits[0][0] == "c1"


def test_annotation_workspace_8_actions_and_experiment_registry(tmp_path) -> None:
    store = AnnotationStore(tmp_path / "anns.json")
    rec = store.add(
        question="Da li postoji bankarska garancija?",
        script="latin",
        expected_answer="",
        document_id="doc-1",
        page_number=None,
        evidence_quotation="",
        reviewer_name="Alice",
    )
    # Incomplete record cannot be approved
    with pytest.raises(ValueError):
        store.apply_review_decision(rec.id, action="APPROVE", reviewer_name="Alice")

    # Flag ambiguous, request expert, mark unanswerable, then approve abstention
    r1 = store.apply_review_decision(rec.id, action="FLAG_AMBIGUOUS", reviewer_name="Alice", comment="Nejasno")
    assert r1.review_status == "AMBIGUOUS"
    r2 = store.apply_review_decision(rec.id, action="REQUEST_EXPERT_REVIEW", reviewer_name="Alice")
    assert r2.review_status == "NEEDS_EXPERT"
    r3 = store.apply_review_decision(rec.id, action="MARK_UNANSWERABLE", reviewer_name="Bob")
    assert r3.should_abstain is True and r3.review_status == "UNANSWERABLE"
    r4 = store.apply_review_decision(rec.id, action="APPROVE", reviewer_name="Bob")
    assert r4.human_approved is True and len(r4.revision_history or []) == 4

    # Experiment registry JSON + CSV export
    reg = ExperimentRegistry(tmp_path / "exp.json")
    reg.record(
        experiment_id="EXP-TEST",
        dataset_version="phase15-v1.0.0",
        model_id="local_multilingual_ngram_v2_d128",
        model_revision="v2",
        embedding_dimensions=128,
        retrieval_config={"mode": "sparse"},
        chunking_config={"type": "semantic"},
        reranking_config={"enabled": False},
        metrics={"p50_ms": 12.0},
        elapsed_ms=12.0,
        rss_mib=45.0,
        peak_python_mib=1.2,
    )
    csv_out = reg.export_csv(tmp_path / "exp.csv")
    assert "EXP-TEST" in csv_out
    assert (tmp_path / "exp.csv").exists()
