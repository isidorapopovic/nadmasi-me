"""Integration tests for Phase 5 document versioning, dedup, and failure isolation."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models import (
    DocumentExtraction,
    DocumentVersion,
    ExtractedRequirement,
    Tender,
    TenderDocument,
)
from procurement_intel.documents import process_document_bytes
from procurement_intel.hashing import sha256_bytes
from procurement_intel.repositories import IngestionMetaRepository


@pytest.mark.integration
def test_document_versioning_dedup_and_failure_isolation(
    db_session: Session, tmp_path: Path
) -> None:
    meta = IngestionMetaRepository(db_session)
    run = meta.create_run(run_type="synthetic_test", source_system="syn", entity_type="doc")
    tender = Tender(
        id=uuid4(),
        source_system="syn",
        source_natural_id="T-DOC-1",
        title_raw="Tender sa dokumentacijom",
        payload_sha256=sha256_bytes(b"t"),
        last_run_id=run.id,
    )
    doc = TenderDocument(
        id=uuid4(),
        tender_id=tender.id,
        original_filename="uslovi.txt",
        source_system="syn",
        source_natural_id="DOC-1",
        payload_sha256=sha256_bytes(b"d"),
        last_run_id=run.id,
    )
    db_session.add_all([tender, doc])
    db_session.flush()

    v1_bytes = "Kriterijum za dodelu: ekonomski najpovoljnija ponuda.\nLicenca: obavezno.".encode()
    r1 = process_document_bytes(
        session=db_session, document=doc, data=v1_bytes, storage_root=tmp_path / "docs"
    )
    assert r1.status == "SUCCEEDED"
    assert r1.version_number == 1
    assert r1.deduplicated is False
    assert r1.requirements_found >= 2

    # Same bytes -> deduplicated, still version 1
    r2 = process_document_bytes(
        session=db_session, document=doc, data=v1_bytes, storage_root=tmp_path / "docs"
    )
    assert r2.deduplicated is True
    assert r2.version_number == 1

    # Updated bytes -> version 2
    v2_bytes = (v1_bytes.decode() + "\nRok isporuke: 15 radnih dana.").encode()
    r3 = process_document_bytes(
        session=db_session, document=doc, data=v2_bytes, storage_root=tmp_path / "docs"
    )
    assert r3.deduplicated is False
    assert r3.version_number == 2

    ver_count = db_session.execute(select(func.count(DocumentVersion.id))).scalar_one()
    req_count = db_session.execute(select(func.count(ExtractedRequirement.id))).scalar_one()
    assert ver_count == 2
    assert req_count >= 3

    # Corrupt/unsafe HTML-as-PDF MUST NOT crash or delete parent tender!
    bad_doc = TenderDocument(
        id=uuid4(),
        tender_id=tender.id,
        original_filename="fake.pdf",
        source_system="syn",
        source_natural_id="DOC-BAD",
        payload_sha256=sha256_bytes(b"bad"),
        last_run_id=run.id,
    )
    db_session.add(bad_doc)
    db_session.flush()
    r_bad = process_document_bytes(
        session=db_session,
        document=bad_doc,
        data=b"<!DOCTYPE html><html>403 Forbidden</html>",
        storage_root=tmp_path / "docs",
    )
    assert r_bad.status == "UNSUPPORTED"
    assert db_session.get(Tender, tender.id) is not None
    assert db_session.execute(select(func.count(DocumentExtraction.id))).scalar_one() == 4
