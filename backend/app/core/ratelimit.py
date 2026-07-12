"""In-process sliding-window rate limiting.

Keyed by (scope, client IP). Good enough for a single-instance deployment;
swap the backing store for Redis when running multiple replicas — the
dependency interface stays the same.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, Request

_WINDOWS: dict[str, deque[float]] = defaultdict(deque)


def check(key: str, limit: int, window_seconds: float, now: float | None = None) -> bool:
    """Record a hit for `key`; return False when the limit is exceeded."""
    now = time.monotonic() if now is None else now
    hits = _WINDOWS[key]
    while hits and now - hits[0] > window_seconds:
        hits.popleft()
    if len(hits) >= limit:
        return False
    hits.append(now)
    return True


def rate_limit(scope: str, limit: int, window_seconds: float):
    """FastAPI dependency: e.g. `dependencies=[rate_limit("login", 10, 300)]`."""

    async def dependency(request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        if not check(f"{scope}:{client}", limit, window_seconds):
            raise HTTPException(429, "Too many requests — please slow down and try again shortly.")

    return Depends(dependency)
