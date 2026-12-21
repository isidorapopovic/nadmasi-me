"""Phase 13 tests: structural DB isolation (AUD-001), OCR quality gate & strict eval approval."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import text

from procurement_intel.db import build_engine
from procurement_intel.documents.ocr_quality import (
    evaluate_page_extraction_quality,
    tesseract_availability,
)
from procurement_intel.eval.annotations import AnnotationStore


@pytest.mark.unit
def test_ocr_confidence_gating_and_review_queue() -> None:
    avail = tesseract_availability()
    assert "tesseract_installed" in avail

    native = evaluate_page_extraction_quality(
        page_number=1, text="Konkursna dokumentacija za javnu nabavku", used_ocr=False
    )
    assert native.origin == "NATIVE"
    assert native.accepted is True
    assert native.needs_human_review is False

    low_ocr = evaluate_page_extraction_quality(
        page_number=2, text="skenirani tekst", used_ocr=True, ocr_confidence=0.42
    )
    assert low_ocr.origin == "OCR"
    assert low_ocr.accepted is False
    assert low_ocr.needs_human_review is True

    good_ocr = evaluate_page_extraction_quality(
        page_number=3, text="Јавна набавка радова", used_ocr=True, ocr_confidence=0.88
    )
    assert good_ocr.accepted is True
    assert good_ocr.needs_human_review is False

    empty = evaluate_page_extraction_quality(page_number=4, text="   ", used_ocr=True)
    assert empty.origin == "FAILED"
    assert empty.needs_human_review is True


@pytest.mark.unit
def test_strict_human_approval_rejects_missing_ground_truth(tmp_path: Path) -> None:
    store = AnnotationStore(tmp_path / "strict_eval.json")
    rec = store.add(
        question="Koji je rok za podnošenje ponuda?",
        script="latin",
        expected_answer="",
        document_id="doc-1",
        page_number=None,
        evidence_quotation="",
        reviewer_name="Reviewer",
    )
    with pytest.raises(ValueError, match="Cannot approve answerable annotation"):
        store.approve(rec.id, reviewer_name="Reviewer")

    # Unanswerable question with explicit should_abstain=True is allowed to be approved
    abstain_rec = store.add(
        question="Koji je JMBG direktora?",
        script="latin",
        expected_answer="",
        document_id="doc-1",
        page_number=None,
        evidence_quotation="",
        reviewer_name="Reviewer",
        should_abstain=True,
    )
    approved = store.approve(abstain_rec.id, reviewer_name="Reviewer")
    assert approved.human_approved is True


@pytest.mark.postgres
@pytest.mark.integration
def test_structural_isolation_test_credentials_cannot_access_app_db() -> None:
    """Reproduces AUD-001 safely: proves ephemeral test credentials are rejected by app DB (5432)."""
    app_host_url = os.environ.get("TEST_ISOLATION_PROBE_APP_URL")
    if not app_host_url:
        pytest.skip("TEST_ISOLATION_PROBE_APP_URL not set.")
    engine = build_engine(app_host_url)
    try:
        with pytest.raises(Exception):
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
    finally:
        engine.dispose()
