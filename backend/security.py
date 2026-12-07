"""HTTP hardening: security headers, per-IP rate limiting, payload size
limits, and strict CORS. Also CSV formula-injection escaping for exports."""
from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

CSP = (
    "default-src 'self'; "
    # 'wasm-unsafe-eval' lets the vendored OCR engine compile WebAssembly;
    # it does NOT allow eval() of JavaScript strings.
    "script-src 'self' 'wasm-unsafe-eval'; "
    "worker-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data: blob:; "
    "font-src 'self'; "
    # data: lets the OCR core stream-compile its embedded WebAssembly;
    # it cannot reach any other host.
    "connect-src 'self' data:; "
    "frame-ancestors 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "object-src 'none'"
)

FRIENDLY_ERROR = {
    "ms": "Maaf, ada masalah. Cuba lagi.",
    "en": "Sorry, something went wrong. Please try again.",
}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["X-Frame-Options"] = "DENY"
        # pages must revalidate so a redesign is never mixed with a stale cached page
        path = request.url.path
        # (scripts/styles too: otherwise a cached old .js keeps loading after a deploy)
        if path == "/" or path.endswith((".html", ".js", ".css", ".json")):
            response.headers["Cache-Control"] = "no-cache"
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        return response


class RateLimiter:
    """Simple fixed-window in-memory limiter. Stateless across restarts,
    good enough for a single-process triage tool."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, window_s: int = 60) -> bool:
        now = time.monotonic()
        dq = self._hits[key]
        while dq and now - dq[0] > window_s:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True

    def reset(self) -> None:
        self._hits.clear()


class SizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized bodies with 413 before they reach the analyzers."""

    def __init__(self, app, max_body_bytes: int, friendly: dict[str, str]) -> None:
        super().__init__(app)
        self.max_body_bytes = max_body_bytes
        self.friendly = friendly

    async def dispatch(self, request: Request, call_next):
        cl = request.headers.get("content-length")
        if cl and cl.isdigit() and int(cl) > self.max_body_bytes:
            lang = "en"
            accept = request.headers.get("accept-language", "").lower()
            if accept.startswith("ms") or "ms" in request.url.path:
                lang = "ms"
            return JSONResponse(
                status_code=413,
                content={
                    "error": "payload_too_large",
                    "message": self.friendly[lang],
                    "limit_bytes": self.max_body_bytes,
                },
            )
        return await call_next(request)


def escape_csv_cell(value: str) -> str:
    """Neutralize CSV formula injection (=, +, -, @ prefixes)."""
    if value and value[0] in ("=", "+", "-", "@"):
        return "'" + value
    return value


# Specific, actionable messages for errors the user can fix themselves.
ERROR_MESSAGES = {
    "empty_message": {
        "ms": "Mesej kosong. Tampal mesej yang ingin disemak dahulu.",
        "en": "The message is empty. Paste the message you want to check first.",
    },
    "payload_too_large": {
        "ms": "Mesej atau fail terlalu besar. Cuba bahagian yang lebih pendek.",
        "en": "The message or file is too large. Try a shorter part.",
    },
    "rate_limited": {
        "ms": "Terlalu banyak semakan. Tunggu sebentar dan cuba lagi.",
        "en": "Too many checks. Please wait a moment and try again.",
    },
}


def friendly_error_response(status: int, error: str, lang: str = "ms") -> JSONResponse:
    msgs = ERROR_MESSAGES.get(error, FRIENDLY_ERROR)
    return JSONResponse(
        status_code=status,
        content={"error": error, "message": msgs.get(lang, msgs["en"])},
        headers={"Retry-After": "30"} if status == 429 else {},
    )
