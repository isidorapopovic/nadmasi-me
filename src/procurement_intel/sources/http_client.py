"""Polite, allowlisted, SSRF-safe HTTP client respecting robots.txt and rate limits."""

from __future__ import annotations

import ipaddress
import random
import socket
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from procurement_intel.errors import (
    ProcurementIntelError,
    RateLimitError,
    TransientSourceError,
)


class DisallowedHostError(ProcurementIntelError):
    """Raised when an outbound URL violates HTTPS allowlist or SSRF rules."""


class RobotDisallowedError(ProcurementIntelError):
    """Raised when robots.txt explicitly disallows automated access to a path."""


@dataclass(frozen=True)
class HttpResponse:
    url: str
    status_code: int
    headers: dict[str, str]
    content: bytes


def _is_private_or_reserved_host(hostname: str) -> bool:
    try:
        ip = ipaddress.ip_address(hostname)
        return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return True
        except ValueError:
            continue
    return False


class PoliteHttpClient:
    """HTTPS-only client enforcing allowlist, robots.txt, rate cap, and backoff."""

    DEFAULT_ALLOWLIST: tuple[str, ...] = ("data.gov.rs", "jnportal.ujn.gov.rs")

    def __init__(
        self,
        *,
        allowed_hosts: tuple[str, ...] = DEFAULT_ALLOWLIST,
        user_agent: str = "SerbianProcurementIntel/0.2 (+authorized-open-data-research)",
        min_interval_seconds: float = 1.0,
        timeout_seconds: float = 15.0,
        max_retries: int = 2,
        respect_robots_txt: bool = True,
        session: requests.Session | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
        resolve_dns_check: bool = True,
    ) -> None:
        self._allowed_hosts = tuple(h.lower() for h in allowed_hosts)
        self._user_agent = user_agent
        self._min_interval = max(0.0, min_interval_seconds)
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._respect_robots = respect_robots_txt
        self._session = session or requests.Session()
        self._clock = clock
        self._sleeper = sleeper
        self._resolve_dns_check = resolve_dns_check
        self._last_request_at: float | None = None
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    def validate_url(self, url: str) -> str:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise DisallowedHostError(f"Only HTTPS URLs are permitted, got: {url!r}")
        hostname = (parsed.hostname or "").lower()
        if not hostname:
            raise DisallowedHostError(f"Missing hostname in URL: {url!r}")
        if hostname not in self._allowed_hosts:
            raise DisallowedHostError(
                f"Host {hostname!r} not in allowlist {self._allowed_hosts}"
            )
        if self._resolve_dns_check and _is_private_or_reserved_host(hostname):
            raise DisallowedHostError(f"Refusing private/reserved IP for host {hostname!r}")
        return url

    def _check_robots(self, url: str) -> None:
        if not self._respect_robots:
            return
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.hostname}"
        if origin not in self._robots_cache:
            robots_url = f"{origin}/robots.txt"
            try:
                resp = self._session.get(
                    robots_url,
                    headers={"User-Agent": self._user_agent},
                    timeout=self._timeout,
                    allow_redirects=False,
                )
            except requests.RequestException:
                self._robots_cache[origin] = None
            else:
                if resp.status_code == 200:
                    parser = RobotFileParser()
                    parser.parse(resp.text.splitlines())
                    self._robots_cache[origin] = parser
                else:
                    self._robots_cache[origin] = None

        cached = self._robots_cache.get(origin)
        if cached is not None and not cached.can_fetch(self._user_agent, url):
            raise RobotDisallowedError(f"robots.txt disallows automated access to {url}")

    def _wait_rate_limit(self) -> None:
        if self._min_interval <= 0:
            return
        now = self._clock()
        if self._last_request_at is not None:
            elapsed = now - self._last_request_at
            if elapsed < self._min_interval:
                self._sleeper(self._min_interval - elapsed)
        self._last_request_at = self._clock()

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        skip_robots: bool = False,
    ) -> HttpResponse:
        self.validate_url(url)
        if not skip_robots:
            self._check_robots(url)

        attempt = 0
        while True:
            self._wait_rate_limit()
            try:
                resp = self._session.get(
                    url,
                    params=params,
                    headers={"User-Agent": self._user_agent},
                    timeout=self._timeout,
                    allow_redirects=False,
                )
            except requests.RequestException as exc:
                if attempt >= self._max_retries:
                    raise TransientSourceError(f"Request failed for {url}: {exc}") from exc
                delay = (2**attempt) + random.uniform(0.0, 0.25)
                self._sleeper(delay)
                attempt += 1
                continue

            if resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                if attempt >= self._max_retries:
                    raise RateLimitError(f"HTTP 429 rate limited on {url} (Retry-After={retry_after})")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else (2**attempt)
                self._sleeper(delay)
                attempt += 1
                continue

            if resp.status_code in {500, 502, 503, 504}:
                if attempt >= self._max_retries:
                    raise TransientSourceError(f"HTTP {resp.status_code} on {url}")
                delay = (2**attempt) + random.uniform(0.0, 0.25)
                self._sleeper(delay)
                attempt += 1
                continue

            if resp.status_code in {301, 302, 303, 307, 308}:
                location = resp.headers.get("Location", "")
                raise DisallowedHostError(
                    f"Blocked automatic redirect ({resp.status_code}) from {url} to {location!r}"
                )

            return HttpResponse(
                url=url,
                status_code=resp.status_code,
                headers={k.lower(): v for k, v in resp.headers.items()},
                content=resp.content,
            )
