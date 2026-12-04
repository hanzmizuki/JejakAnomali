"""POST /api/v1/feedback — "Keputusan salah?" reports.

Only sent when the user ticks the consent box. Personal data is stripped
BEFORE anything touches disk, and each report is one JSON line in the same
format as tests/corpus/*.jsonl, so a maintainer can review it and move good
cases into the evaluation dataset (python -m tools.evaluate data/feedback/feedback.jsonl).
"""
from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Request

from backend.api.routes_check import _client_ip
from backend.config import get_settings
from backend.privacy import redact
from backend.detectors.lure import LURE_DETECTORS
from backend.detectors.lure.links import _URL_RE
from backend.scoring import score_lure
from backend.security import RateLimiter, friendly_error_response

router = APIRouter()
_limiter = RateLimiter()
_lock = threading.Lock()

MAX_CHARS = 4000
MAX_FILE_BYTES = 5_000_000          # stop accepting when the file is this big
FEEDBACK_LIMIT_PER_MIN = 5
LEVELS = {"safe", "caution", "likely", "scam"}

def _feedback_file() -> Path:
    return Path(get_settings().feedback_dir) / "feedback.jsonl"


@router.post("/api/v1/feedback")
async def feedback(request: Request, body: dict):
    lang = body.get("lang", "ms") if isinstance(body, dict) else "ms"
    if not _limiter.allow(_client_ip(request), FEEDBACK_LIMIT_PER_MIN):
        return friendly_error_response(429, "rate_limited", lang)
    if not isinstance(body, dict) or body.get("consent") is not True:
        return friendly_error_response(422, "empty_message", lang)
    message = body.get("message")
    expected = body.get("expected")
    if not isinstance(message, str) or not message.strip() or expected not in ("scam", "safe"):
        return friendly_error_response(422, "empty_message", lang)
    if len(message) > MAX_CHARS:
        return friendly_error_response(413, "payload_too_large", lang)

    # re-score on the server: never trust a level sent by the browser
    urls = [m.group() for m in _URL_RE.finditer(message)]
    findings = [f for d in LURE_DETECTORS for f in d().run(message, urls=urls)]
    scored = score_lure(findings)
    clean = redact(message)

    record = {
        "id": f"fb-{uuid.uuid4().hex[:10]}",
        "label": expected,
        "category": "feedback",
        "lang": lang if lang in ("ms", "en") else "ms",
        "text": clean,
        "got_level": scored["level"],
        "got_score": scored["overall_score"],
        "rules": sorted({f.rule for f in findings if f.weight > 2}),
        "date": datetime.now(timezone.utc).date().isoformat(),   # day only, no time / IP
    }
    path = _feedback_file()
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > MAX_FILE_BYTES:
            return friendly_error_response(503, "rate_limited", lang)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"ok": True, "id": record["id"], "stored_text": clean}
