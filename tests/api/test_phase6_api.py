"""Integration & security tests for Phase 6 FastAPI backend."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from procurement_intel.api import create_app
from procurement_intel.db import DatabaseSessionManager
from procurement_intel.pipeline import ingest_bundle_bytes
from procurement_intel.storage import LocalRawArtifactStore


@pytest.fixture()
def api_client(
    tmp_path: Path,
    synthetic_bundle_bytes: bytes,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[TestClient, DatabaseSessionManager]:
    monkeypatch.setenv("ADMIN_API_TOKEN", "test-admin-secret-token")
    api_db_url = f"sqlite:///{(tmp_path / 'api_isolated.db').as_posix()}"
    alembic_cfg = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", api_db_url)
    command.upgrade(alembic_cfg, "head")

    manager = DatabaseSessionManager(api_db_url)
    with manager.session() as session:
        raw_store = LocalRawArtifactStore(tmp_path / "api_raw", session_getter=lambda: session)
        ingest_bundle_bytes(
            session=session,
            raw_store=raw_store,
            raw_bytes=synthetic_bundle_bytes,
            source_system="synthetic_test",
            bundle_natural_id="API-BUNDLE-1",
        )
    app = create_app(db_manager=manager, cors_origins=["http://localhost:5173"])
    client = TestClient(app)
    return client, manager


@pytest.mark.integration
def test_health_openapi_and_security_headers(api_client: tuple[TestClient, DatabaseSessionManager]) -> None:
    client, manager = api_client
    try:
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.json() == {"status": "ok", "db_connected": True}
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["x-frame-options"] == "DENY"

        oas = client.get("/openapi.json")
        assert oas.status_code == 200
        assert "/api/v1/tenders" in oas.json()["paths"]
    finally:
        manager.dispose()


@pytest.mark.integration
def test_tender_endpoints_filters_pagination_and_404(
    api_client: tuple[TestClient, DatabaseSessionManager],
) -> None:
    client, manager = api_client
    try:
        # Listing & dual-script search (Latin query matching Cyrillic title_raw!)
        r = client.get("/api/v1/tenders", params={"search": "vodovodne", "page_size": 10})
        assert r.status_code == 200
        body = r.json()
        assert body["total"] >= 1
        tender_id = body["items"][0]["id"]

        # Max page_size cap enforced (422)
        assert client.get("/api/v1/tenders", params={"page_size": 500}).status_code == 422
        # SQL injection attempt harmlessly returns 0 rows
        r_sqli = client.get("/api/v1/tenders", params={"search": "' OR 1=1 --"})
        assert r_sqli.status_code == 200
        assert r_sqli.json()["total"] == 0

        # Active & completed endpoints
        assert client.get("/api/v1/tenders/completed").status_code == 200
        assert client.get("/api/v1/tenders/active").status_code == 200

        # Detail & nested sub-resources
        assert client.get(f"/api/v1/tenders/{tender_id}").status_code == 200
        assert len(client.get(f"/api/v1/tenders/{tender_id}/notices").json()) == 2
        assert len(client.get(f"/api/v1/tenders/{tender_id}/lots").json()) == 2
        assert len(client.get(f"/api/v1/tenders/{tender_id}/documents").json()) == 2
        assert len(client.get(f"/api/v1/tenders/{tender_id}/bids").json()) == 3
        amend = client.get(f"/api/v1/tenders/{tender_id}/amendments").json()
        assert len(amend["versions"]) >= 1
        assert len(amend["corrigenda"]) == 1

        # Clean 404
        assert client.get(f"/api/v1/tenders/{uuid4()}").status_code == 404
    finally:
        manager.dispose()


@pytest.mark.integration
def test_contracts_companies_and_analytics(
    api_client: tuple[TestClient, DatabaseSessionManager],
) -> None:
    client, manager = api_client
    try:
        assert client.get("/api/v1/contracts").json()["total"] >= 1
        buyers = client.get("/api/v1/buyers").json()
        assert buyers["total"] >= 1
        assert client.get(f"/api/v1/buyers/{buyers['items'][0]['id']}").status_code == 200

        suppliers = client.get("/api/v1/suppliers").json()
        assert suppliers["total"] >= 2
        assert client.get(f"/api/v1/suppliers/{suppliers['items'][0]['id']}").status_code == 200

        analytics = client.get("/api/v1/analytics/overview").json()
        assert analytics["total_tenders"] >= 1
        assert any(c["currency"] == "RSD" for c in analytics["estimated_by_currency"])
        assert any(c["currency"] == "RSD" for c in analytics["contracted_by_currency"])
    finally:
        manager.dispose()


@pytest.mark.integration
def test_admin_endpoints_enforce_auth(
    api_client: tuple[TestClient, DatabaseSessionManager],
) -> None:
    client, manager = api_client
    try:
        assert client.get("/api/v1/admin/ingestion-status").status_code == 401
        assert (
            client.get(
                "/api/v1/admin/ingestion-status",
                headers={"Authorization": "Bearer wrong-token"},
            ).status_code
            == 403
        )
        ok = client.get(
            "/api/v1/admin/ingestion-status",
            headers={"Authorization": "Bearer test-admin-secret-token"},
        )
        assert ok.status_code == 200
        assert ok.headers["cache-control"] == "no-store"

        fresh = client.get(
            "/api/v1/admin/data-freshness",
            headers={"Authorization": "Bearer test-admin-secret-token"},
        )
        assert fresh.status_code == 200
        assert fresh.json()["last_successful_run_utc"] is not None
    finally:
        manager.dispose()
