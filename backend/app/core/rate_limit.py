"""Lightweight in-memory rate limiter for sensitive endpoints."""
import time
from collections import defaultdict

from fastapi import HTTPException, Request

_BUCKETS: dict[str, list[float]] = defaultdict(list)
_WINDOW_SECONDS = 60
_MAX_REQUESTS = 20


async def enforce_rate_limit(request: Request, scope: str, limit: int = _MAX_REQUESTS) -> None:
    """Sliding-window limiter keyed by client IP and scope."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"{scope}:{client_ip}"
    now = time.time()
    bucket = [ts for ts in _BUCKETS[key] if now - ts < _WINDOW_SECONDS]
    if len(bucket) >= limit:
        raise HTTPException(status_code=429, detail="Too many requests. Please retry later.")
    bucket.append(now)
    _BUCKETS[key] = bucket
