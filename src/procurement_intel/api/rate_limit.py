"""Configurable proxy-aware sliding-window API rate limiter (zero Redis)."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass

from fastapi import Request


@dataclass(frozen=True)
class RateLimitPolicy:
    requests: int
    window_seconds: int


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter with endpoint policies."""

    def __init__(
        self,
        *,
        default_policy: RateLimitPolicy = RateLimitPolicy(requests=120, window_seconds=60),
        endpoint_policies: dict[str, RateLimitPolicy] | None = None,
        trust_proxy_headers: bool = False,
        enabled: bool = True,
    ) -> None:
        self.default_policy = default_policy
        self.endpoint_policies = endpoint_policies or {
            "/api/v1/admin/": RateLimitPolicy(requests=30, window_seconds=60),
            "/api/v1/ai/": RateLimitPolicy(requests=20, window_seconds=60),
            "/api/v1/search/": RateLimitPolicy(requests=60, window_seconds=60),
        }
        self.trust_proxy_headers = trust_proxy_headers
        self.enabled = enabled
        self._lock = threading.Lock()
        self._buckets: dict[tuple[str, str], deque[float]] = {}

    def _client_id(self, request: Request) -> str:
        if self.trust_proxy_headers:
            xff = request.headers.get("x-forwarded-for")
            if xff:
                first = xff.split(",")[0].strip()
                if first:
                    return first
        return request.client.host if request.client else "unknown"

    def _policy_for_path(self, path: str) -> tuple[str, RateLimitPolicy]:
        for prefix, policy in self.endpoint_policies.items():
            if path.startswith(prefix):
                return prefix, policy
        return "default", self.default_policy

    def check(self, request: Request) -> tuple[bool, int, int, int]:
        """Return (allowed, limit, remaining, retry_after_seconds)."""
        if not self.enabled or request.url.path == "/api/v1/health":
            return True, self.default_policy.requests, self.default_policy.requests, 0

        bucket_name, policy = self._policy_for_path(request.url.path)
        key = (self._client_id(request), bucket_name)
        now = time.monotonic()
        cutoff = now - policy.window_seconds

        with self._lock:
            q = self._buckets.setdefault(key, deque())
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= policy.requests:
                retry_after = max(1, math.ceil(q[0] + policy.window_seconds - now))
                return False, policy.requests, 0, retry_after
            q.append(now)
            remaining = max(0, policy.requests - len(q))
            return True, policy.requests, remaining, 0
