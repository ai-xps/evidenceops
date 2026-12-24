"""HTTP controls: correlation IDs, body size, rate limits, and latency counters."""

from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

from evidenceops.config import get_settings
from evidenceops.observability.metrics import inc, observe_latency

_RATE_WINDOWS: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_windows() -> None:
    """Clear in-memory rate-limit windows. Tests call this between cases."""

    _RATE_WINDOWS.clear()


def _client_key(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        # Hash the token so the raw credential never becomes a metrics label.
        return f"token:{hash(auth[7:])}"
    host = request.client.host if request.client else "unknown"
    return f"ip:{host}"


class OperationalControlsMiddleware(BaseHTTPMiddleware):
    """Reject oversized or over-rate requests and record latency SLIs."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        correlation_id = request.headers.get("x-correlation-id") or uuid.uuid4().hex
        request.state.correlation_id = correlation_id

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                size = int(content_length)
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "invalid content-length"})
            if size > settings.evidenceops_max_request_bytes:
                inc("http_rejected_body")
                return JSONResponse(status_code=413, content={"detail": "request body too large"})

        now = time.monotonic()
        window = _RATE_WINDOWS[_client_key(request)]
        cutoff = now - 60.0
        while window and window[0] < cutoff:
            window.popleft()
        if len(window) >= settings.evidenceops_rate_limit_per_minute:
            inc("http_rate_limited")
            return JSONResponse(status_code=429, content={"detail": "rate limit exceeded"})
        window.append(now)

        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        observe_latency(elapsed_ms)
        inc("http_requests")
        if response.status_code >= 500:
            inc("http_5xx")
        elif response.status_code >= 400:
            inc("http_4xx")
        response.headers["X-Correlation-ID"] = correlation_id
        return response
