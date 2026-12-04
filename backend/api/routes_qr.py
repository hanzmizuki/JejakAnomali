"""POST /api/v1/qr — analyse a decoded QR payload (decoding happens in the
browser; only the text arrives here)."""
from __future__ import annotations

from fastapi import APIRouter, Request

from backend.api.routes_check import _analyze, _client_ip, _limiter
from backend.config import get_settings
from backend.qr_parser import QRParseError, classify, parse_emv, payment_warnings
from backend.security import friendly_error_response

router = APIRouter()

MAX_QR_CHARS = 4096  # a QR code holds at most ~4.3k characters


@router.post("/api/v1/qr")
async def analyze_qr(request: Request, body: dict):
    settings = get_settings()
    lang = body.get("lang", "ms") if isinstance(body, dict) else "ms"
    if not _limiter.allow(_client_ip(request), settings.rate_limit_check):
        return friendly_error_response(429, "rate_limited", lang)
    payload = body.get("payload", "") if isinstance(body, dict) else ""
    if not isinstance(payload, str) or not payload.strip():
        return friendly_error_response(422, "empty_message", lang)
    if len(payload) > MAX_QR_CHARS:
        return friendly_error_response(413, "payload_too_large", lang)

    kind = classify(payload)
    result: dict = {"kind": kind, "payload": payload[:500]}

    if kind == "payment":
        try:
            info = parse_emv(payload.strip())
        except QRParseError:
            info = None
        if info is not None:
            warnings = payment_warnings(info, lang)
            result["payment"] = info
            result["warnings"] = warnings
            result["level"] = "likely" if not info["crc_valid"] else "info"
            return result
        kind = result["kind"] = "text"

    # URL or free text: run the normal scam checker on it
    check = await _analyze(payload, payload if kind == "url" else None, lang, None)
    result["check"] = check
    result["level"] = check["level"]
    return result
