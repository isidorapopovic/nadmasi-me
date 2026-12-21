"""API contract tests for Phase 6 rate limiting & Phase 9 intelligence endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from procurement_intel.api import create_app
from procurement_intel.api.rate_limit import RateLimitPolicy, SlidingWindowRateLimiter
from procurement_intel.db import DatabaseSessionManager


@pytest.mark.integration
def test_api_rate_limiting_enforces_429_with_retry_after(db_manager: DatabaseSessionManager) -> None:
    limiter = SlidingWindowRateLimiter(
        default_policy=RateLimitPolicy(requests=2, window_seconds=60),
        enabled=True,
    )
    app = create_app(db_manager=db_manager, rate_limiter=limiter)
    client = TestClient(app)

    r1 = client.get("/api/v1/tenders")
    r2 = client.get("/api/v1/tenders")
    r3 = client.get("/api/v1/tenders")
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert int(r3.headers["Retry-After"]) >= 1
    assert r3.headers["X-RateLimit-Remaining"] == "0"
    # Health endpoint exempt from rate limit
    assert client.get("/api/v1/health").status_code == 200


@pytest.mark.integration
def test_phase9_intelligence_endpoints(db_manager: DatabaseSessionManager) -> None:
    app = create_app(db_manager=db_manager)
    client = TestClient(app)

    assert client.get("/api/v1/intelligence/competition").status_code == 200
    assert client.get("/api/v1/intelligence/price-bands?cpv_prefix=3020&currency=RSD").status_code == 200
    assert client.get("/api/v1/intelligence/competitors").status_code == 200
    assert client.get("/api/v1/search/hybrid?q=nabavka").status_code == 200
    qa_resp = client.get("/api/v1/ai/qa?question=Koji+su+uslovi+za+garanciju")
    assert qa_resp.status_code == 200
    assert "human_review_notice" in qa_resp.json()

    match_resp = client.post(
        "/api/v1/intelligence/match",
        json={"cpv_prefixes": ["3020"], "keywords": ["oprema"], "preferred_currency": "RSD"},
    )
    assert match_resp.status_code == 200
    assert "items" in match_resp.json()

    elig_resp = client.post(
        "/api/v1/ai/eligibility",
        json={
            "document_id": "doc-1",
            "document_text": "Obavezan uslov: ponuđač mora dostaviti ISO 9001 sertifikat.",
            "page_number": 2,
        },
    )
    assert elig_resp.status_code == 200
    assert elig_resp.json()["human_review_required"] is True
