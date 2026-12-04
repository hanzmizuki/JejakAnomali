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

# ---- redaction: order matters (URLs first so their digits survive) ----------
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IC_RE = re.compile(r"(?<!\d)\d{6}-?\d{2}-?\d{4}(?!\d)")                 # MyKad 900101-14-5678
_PHONE_RE = re.compile(r"(?<![\w])(?:\+?6?0)1\d[-\s]?\d{3,4}[-\s]?\d{4}(?!\d)"
                       r"|(?<![\w])(?:\+?6?0)[3-9][-\s]?\d{3,4}[-\s]?\d{4}(?!\d)")
_LONG_NUM_RE = re.compile(r"(?<![\w.])\d(?:[\s-]?\d){7,}(?![\w])")       # account / card numbers
# TAC / OTP / PIN: 4-7 digits standing alone; not part of a date (03/12/2026),
# time, amount (RM2.50) or longer number. A full stop after it is fine.
_CODE_RE = re.compile(r"(?<![\w/:])(?<!\d[.,])\d{4,7}(?![\w/:])(?![.,]\d)")


def _strip_url(m: re.Match) -> str:
    # keep scheme + host + path (what detection needs); drop ?query and #fragment,
    # which often carry personal tokens (e.g. a real Money Packet id)
    url = m.group()
    cut = min((i for i in (url.find("?"), url.find("#")) if i != -1), default=-1)
    return url[:cut] + "?[…]" if cut != -1 else url


def redact(text: str) -> str:
    urls: list[str] = []

    def keep(m: re.Match) -> str:
        urls.append(_strip_url(m))
        return f"\x00{len(urls) - 1}\x00"

    out = _EMAIL_RE.sub("[EMEL]", text)        # before URLs: "gmail.com" looks like a link
    out = _URL_RE.sub(keep, out)
    out = _IC_RE.sub("[IC]", out)
    out = _PHONE_RE.sub("[TELEFON]", out)
    out = _LONG_NUM_RE.sub("[NOMBOR]", out)
    out = _CODE_RE.sub("[KOD]", out)
    return re.sub(r"\x00(\d+)\x00", lambda m: urls[int(m.group(1))], out)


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
