"""Unit tests for PoliteHttpClient SSRF, robots.txt, redirect, and retry guards."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
import requests

from procurement_intel.errors import RateLimitError
from procurement_intel.sources import (
    DisallowedHostError,
    PoliteHttpClient,
    RobotDisallowedError,
)


def _mock_resp(status: int, text: str = "", headers: dict[str, str] | None = None) -> MagicMock:
    r = MagicMock(spec=requests.Response)
    r.status_code = status
    r.text = text
    r.content = text.encode("utf-8")
    r.headers = headers or {}
    return r


@pytest.mark.unit
def test_blocks_non_https_and_non_allowlisted_hosts() -> None:
    client = PoliteHttpClient(resolve_dns_check=False)
    with pytest.raises(DisallowedHostError):
        client.validate_url("http://data.gov.rs/api/1/datasets/")
    with pytest.raises(DisallowedHostError):
        client.validate_url("https://evil.example.com/data")
    with pytest.raises(DisallowedHostError):
        client.validate_url("https://169.254.169.254/latest/meta-data/")
    with pytest.raises(DisallowedHostError):
        client.validate_url("file:///etc/passwd")


@pytest.mark.unit
def test_enforces_robots_txt_disallow_like_jnportal() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_resp(200, "user-agent: *\nAllow: /$\nDisallow: /\n")
    client = PoliteHttpClient(
        session=session,
        min_interval_seconds=0,
        resolve_dns_check=False,
    )
    with pytest.raises(RobotDisallowedError):
        client.get("https://jnportal.ujn.gov.rs/oglasi-svi")
    # Only robots.txt was requested; target path was NEVER fetched.
    assert session.get.call_count == 1
    assert session.get.call_args.args[0] == "https://jnportal.ujn.gov.rs/robots.txt"


@pytest.mark.unit
def test_blocks_automatic_redirects() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_resp(302, headers={"Location": "https://other.example/x"})
    client = PoliteHttpClient(
        session=session,
        min_interval_seconds=0,
        resolve_dns_check=False,
        respect_robots_txt=False,
    )
    with pytest.raises(DisallowedHostError, match="redirect"):
        client.get("https://data.gov.rs/api/1/datasets/")


@pytest.mark.unit
def test_retries_and_raises_on_persistent_429() -> None:
    slept: list[float] = []
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_resp(429, headers={"Retry-After": "1"})
    client = PoliteHttpClient(
        session=session,
        min_interval_seconds=0,
        max_retries=1,
        respect_robots_txt=False,
        resolve_dns_check=False,
        sleeper=slept.append,
    )
    with pytest.raises(RateLimitError):
        client.get("https://data.gov.rs/api/1/datasets/")
    assert slept == [1.0]
    assert session.get.call_count == 2
