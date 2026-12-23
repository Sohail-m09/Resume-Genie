"""
Speed limits: at most N requests per minute for each session and
for each network address.

Example: the coach allows 20 questions per minute per session.
The 21st gets "Too many requests. Please wait a moment."

The counters live in memory. They reset when the server restarts and
are not shared between several server processes. For a bigger
deployment, move them to a shared store such as Redis.
"""

import math
import threading
import time
from collections import deque

from fastapi import Depends, HTTPException, Request

from backend.services.session_dependency import require_session_id

WINDOW_SECONDS = 60.0
MAX_TRACKED_KEYS = 10_000


class RateLimiter:
    """Allow at most max_calls per window for each key."""

    def __init__(
        self,
        max_calls: int,
        window: float = WINDOW_SECONDS,
        clock=time.monotonic,
        max_keys: int = MAX_TRACKED_KEYS,
    ):
        self._max_calls = max_calls
        self._window = window
        self._clock = clock
        self._max_keys = max_keys
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> float:
        """Return 0 if the call is allowed, otherwise seconds to wait."""
        with self._lock:
            now = self._clock()
            hits = self._hits.get(key)

            if hits is None:
                if len(self._hits) >= self._max_keys:
                    self._prune(now)

                hits = self._hits[key] = deque()

            while hits and now - hits[0] >= self._window:
                hits.popleft()

            if len(hits) >= self._max_calls:
                return self._window - (now - hits[0])

            hits.append(now)
            return 0.0

    def _prune(self, now: float) -> None:
        """Forget idle keys so memory cannot grow without limit."""
        idle = [
            key
            for key, hits in self._hits.items()
            if not hits or now - hits[-1] >= self._window
        ]

        for key in idle:
            del self._hits[key]

        if len(self._hits) >= self._max_keys:
            oldest = min(self._hits, key=lambda k: self._hits[k][-1])
            del self._hits[oldest]


def make_rate_limit(
    per_session: int,
    per_ip: int,
    window: float = WINDOW_SECONDS,
    clock=time.monotonic,
):
    """
    Build a FastAPI dependency with two limits:
    one per session, and a higher one per network address
    (so creating new session IDs does not bypass the limit).
    """
    session_limiter = RateLimiter(per_session, window, clock)
    ip_limiter = RateLimiter(per_ip, window, clock)

    def dependency(
        request: Request,
        session_id: str = Depends(require_session_id),
    ) -> None:
        address = request.client.host if request.client else "unknown"

        wait = session_limiter.check(session_id)

        if wait == 0:
            wait = ip_limiter.check(address)

        if wait > 0:
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please wait a moment and try again.",
                headers={"Retry-After": str(max(1, math.ceil(wait)))},
            )

    return dependency


# Limits per minute, for the endpoints that cost money or time.
coach_limit = make_rate_limit(per_session=20, per_ip=60)
genie_limit = make_rate_limit(per_session=5, per_ip=15)
cover_letter_limit = make_rate_limit(per_session=5, per_ip=15)
resume_upload_limit = make_rate_limit(per_session=10, per_ip=30)
job_upload_limit = make_rate_limit(per_session=15, per_ip=45)