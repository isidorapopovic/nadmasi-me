"""Phase 11 integration & unit tests: TED/WB adapters, ER, lifecycle, DQ, pipeline & live API."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from procurement_intel.analytics.lifecycle import reconstruct_tender_lifecycle
from procurement_intel.api import create_app
from procurement_intel.db import DatabaseSessionManager
from procurement_intel.db.models.core import Company, Tender, TenderAward
from procurement_intel.enrichment.entity_resolution import (
    run_entity_resolution_scan,
    score_company_pair,
)
from procurement_intel.ingestion.phase11_pipeline import run_authorized_source_pipeline
from procurement_intel.quality.framework import run_data_quality_audit
from procurement_intel.repositories import IngestionMetaRepository
from procurement_intel.sources import (
    RawSourceRecord,
    SourceRegistry,
    WorldBankProcurementAdapter,
    build_ted_query,
)
from procurement_intel.storage import LocalRawArtifactStore


@pytest.mark.unit
def test_ted_query_builder_and_world_bank_adapter() -> None:
    q = build_ted_query(
        country_code="SRB",
        date_from=date(2026, 1, 1),
        date_to=date(2026, 12, 31),
        cpv_codes=["30200000", "45000000"],
    )
    assert "place-of-performance=SRB" in q
    assert "PD>=20260101" in q
    assert "PD<=20261231" in q
    assert "PC=30200000 OR PC=45000000" in q

    wb = WorldBankProcurementAdapter()
    rec = wb.parse_notice(
        {
            "id": "OP00999888",
            "notice_type": "Invitation for Bids",
            "noticedate": "15-Dec-2026",
            "notice_status": "Published",
            "project_ctry_name": "Serbia",
            "project_id": "P176543",
            "project_name": "Serbia Railway Modernization",
            "bid_description": "Procurement of Track Maintenance Equipment",
            "procurement_group": "GO",
            "procurement_method_code": "RFB",
        }
    )
    assert rec.source_system == "world_bank_procnotices"
    assert rec.source_natural_id == "OP00999888"
    assert rec.payload["published_date_local"] == "2026-12-15"
    assert rec.payload["data_category"] == "CURRENT_INTERNATIONAL"
    assert "CC-BY 4.0" in rec.payload["attribution"]
    assert SourceRegistry().get("world_bank_procnotices").classification == "VERIFIED_AUTHORIZED"


@pytest.mark.integration
def test_entity_resolution_conflicts_and_manual_review_queue(db_session: Session) -> None:
    run = IngestionMetaRepository(db_session).create_run(
        run_type="synthetic_test", source_system="synthetic_test", entity_type="company"
    )
    # Two companies with identical name but DIFFERENT PIBs -> hard conflict, NEVER merge
    c1 = Company(
        source_system="synthetic_test",
        source_natural_id="ER-1",
        payload_sha256="1" * 64,
        last_run_id=run.id,
        pib="100000019",
        legal_name_raw="Alfa Sistemi DOO",
        legal_name_normalized="alfa sistemi doo",
        is_contracting_authority=False,
        is_economic_operator=True,
    )
    c2 = Company(
        source_system="synthetic_test",
        source_natural_id="ER-2",
        payload_sha256="2" * 64,
        last_run_id=run.id,
        pib="100000027",
        legal_name_raw="Alfa Sistemi DOO",
        legal_name_normalized="alfa sistemi doo",
        is_contracting_authority=False,
        is_economic_operator=True,
    )
    # Ambiguous Latin vs Cyrillic without PIBs -> queued for manual review
    c3 = Company(
        source_system="ted_europa_v3",
        source_natural_id="ER-3",
        payload_sha256="3" * 64,
        last_run_id=run.id,
        legal_name_raw="Grad Beograd Direkcija",
        legal_name_normalized="grad beograd direkcija",
        city_raw="Beograd",
        is_contracting_authority=True,
        is_economic_operator=False,
    )
    c4 = Company(
        source_system="world_bank_procnotices",
        source_natural_id="ER-4",
        payload_sha256="4" * 64,
        last_run_id=run.id,
        legal_name_raw="Град Београд Дирекција",
        legal_name_normalized="grad beograd direkcija",
        city_raw="Beograd",
        is_contracting_authority=True,
        is_economic_operator=False,
    )
    db_session.add_all([c1, c2, c3, c4])
    db_session.flush()

    assert score_company_pair(c1, c2).decision == "CONFLICT_NO_MERGE"
    assert score_company_pair(c3, c4).decision == "QUEUE_FOR_REVIEW"
    stats = run_entity_resolution_scan(db_session)
    assert stats["hard_conflicts_blocked"] >= 1
    assert stats["candidates_queued"] >= 1


@pytest.mark.integration
def test_lifecycle_reconstruction_and_pipeline_idempotency(
    db_session: Session, raw_store: LocalRawArtifactStore
) -> None:
    recs = [
        (
            1,
            RawSourceRecord(
                source_system="ted_europa_v3",
                entity_type="tender",
                source_natural_id="TED-IDEMP-001",
                source_url="https://ted.europa.eu/en/notice/-/detail/TED-IDEMP-001",
                payload={
                    "source_natural_id": "TED-IDEMP-001",
                    "title_raw": "Procurement of Solar Panels Serbia",
                    "primary_cpv_code": "09331200",
                    "published_date_local": "2026-11-01",
                    "status_code": "PUBLISHED",
                    "currency": "EUR",
                    "vat_basis": "VAT_EXCLUDED",
                },
                fetched_at_utc=datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
            ),
        ),
        # Duplicate inside same batch must be deduplicated
        (
            1,
            RawSourceRecord(
                source_system="ted_europa_v3",
                entity_type="tender",
                source_natural_id="TED-IDEMP-001",
                source_url="https://ted.europa.eu/en/notice/-/detail/TED-IDEMP-001",
                payload={
                    "source_natural_id": "TED-IDEMP-001",
                    "title_raw": "Procurement of Solar Panels Serbia",
                    "primary_cpv_code": "09331200",
                    "published_date_local": "2026-11-01",
                    "status_code": "PUBLISHED",
                    "currency": "EUR",
                    "vat_basis": "VAT_EXCLUDED",
                },
                fetched_at_utc=datetime(2026, 11, 1, 10, 0, tzinfo=UTC),
            ),
        ),
    ]
    m1 = run_authorized_source_pipeline(
        session=db_session,
        raw_store=raw_store,
        source_system="ted_europa_v3",
        records_with_pages=recs,
        run_type="backfill",
    )
    assert m1.records_fetched == 2
    assert m1.unique_records == 1
    assert m1.duplicate_records == 1
    assert m1.failed == 0
    assert m1.dq_failed_checks == 0

    # Second run must be 100% idempotent (0 new inserts)
    m2 = run_authorized_source_pipeline(
        session=db_session,
        raw_store=raw_store,
        source_system="ted_europa_v3",
        records_with_pages=recs[:1],
        run_type="daily",
    )
    assert m2.inserted == 0
    assert m2.failed == 0

    # Lifecycle check: observed award adds AWARDED event idempotently
    run = IngestionMetaRepository(db_session).create_run(
        run_type="synthetic_test", source_system="ted_europa_v3", entity_type="award"
    )
    t = db_session.query(Tender).filter_by(source_natural_id="TED-IDEMP-001").one()
    db_session.add(
        TenderAward(
            source_system="ted_europa_v3",
            source_natural_id="TED-AW-1",
            payload_sha256="a" * 64,
            last_run_id=run.id,
            tender_id=t.id,
            awarded_value=Decimal("250000.00"),
            currency="EUR",
            vat_basis="VAT_EXCLUDED",
            decision_date_local=date(2026, 12, 1),
        )
    )
    db_session.flush()
    assert reconstruct_tender_lifecycle(db_session, t.id) >= 1
    assert reconstruct_tender_lifecycle(db_session, t.id) == 0  # idempotent

    dq = run_data_quality_audit(db_session, source_system="ted_europa_v3", persist=True)
    assert dq["failed_checks"] == 0


@pytest.mark.integration
def test_phase11_live_metrics_and_admin_dq_api(
    db_manager: DatabaseSessionManager, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_API_TOKEN", "p11-admin-token")
    app = create_app(db_manager=db_manager)
    client = TestClient(app)

    lm = client.get("/api/v1/sources/live-metrics")
    assert lm.status_code == 200
    body = lm.json()
    assert "totals" in body
    assert "scope_split" in body
    assert "entity_resolution_review_queue" in body

    assert client.get("/api/v1/admin/dq-coverage").status_code == 401
    dq_res = client.get(
        "/api/v1/admin/dq-coverage",
        headers={"Authorization": "Bearer p11-admin-token"},
    )
    assert dq_res.status_code == 200
    assert "checks" in dq_res.json()
