"""POST /api/v1/check — Simple mode scam triage (works for Pro too)."""
from __future__ import annotations

import asyncio
import re
import time

from fastapi import APIRouter, Request, UploadFile, File, Form

from backend.config import get_settings
from backend.detectors.base import Finding
from backend.detectors.lure import LURE_DETECTORS
from backend.eml_parser import parse_eml
from backend.explain import templates_en, templates_ms
from backend.explain.ai_check import ai_review, apply_ai
from backend.reputation import spamhaus
from backend.schemas import CheckResponse
from backend.scoring import score_lure
from backend.security import RateLimiter, friendly_error_response, escape_csv_cell

router = APIRouter()
_limiter = RateLimiter()

from backend.detectors.lure.links import _URL_RE


def _defang(url: str) -> str:
    return url.replace("http", "hxxp").replace("https", "hxxps").replace(".", "[.]")


# Spamhaus DBL listing → finding. "bad" listings set a floor; "abused-legit"
# (a real site that was hacked) only nudges the score, as Spamhaus advises.
_SPAMHAUS_RULES = {
    ("phish", "bad"): ("links.spamhaus_phish", 30, 80),
    ("malware", "bad"): ("links.spamhaus_malware", 30, 80),
    ("botnet", "bad"): ("links.spamhaus_malware", 30, 80),
    ("spam", "bad"): ("links.spamhaus_spam", 22, 55),
}
_SPAMHAUS_ABUSED = ("links.spamhaus_abused", 14, 30)


def _spamhaus_findings(rep: dict, message: str) -> list[Finding]:
    out: list[Finding] = []
    for hit in rep.get("listed", []):
        rule, weight, floor = _SPAMHAUS_RULES.get((hit["category"], hit["severity"]), _SPAMHAUS_ABUSED)
        offset = message.lower().find(hit["host"])
        out.append(Finding(rule, "links", weight, hit["host"], max(offset, 0),
                           f"Spamhaus DBL lists {hit['host']} ({hit['category']}, {hit['code']})",
                           {"floor": floor, "host": hit["host"], "category": hit["category"]}))
    return out


async def _no_ai() -> None:
    return None


async def _analyze(message: str, url: str | None, lang: str, eml_meta: dict | None,
                   use_ai: bool | None = None) -> dict:
    """Three layers, decided together:
      1. rules (always; the judge),
      2. Spamhaus DBL for link hostnames (when there is a link),
      3. AI second opinion (whenever the server has an AI key) — redacted,
         raise-only, ignored on error or timeout.
    2 and 3 run at the same time so the wait is the slower of the two."""
    settings = get_settings()
    started = time.perf_counter()
    if use_ai is None:
        use_ai = settings.llm_enabled

    urls: list[str] = [m.group() for m in _URL_RE.finditer(message)]
    if url:
        urls.append(url)

    findings: list[Finding] = []
    for det_cls in LURE_DETECTORS:
        findings.extend(det_cls().run(message, urls=urls))

    # .eml header signals become first-class findings
    if eml_meta:
        if eml_meta["auth_fail"]:
            findings.append(Finding("eml.auth_fail", "spoofing", 16,
                                    "Authentication-Results", 0,
                                    "SPF/DKIM/DMARC failed in e-mail headers"))
        if eml_meta["reply_mismatch"]:
            findings.append(Finding("eml.reply_mismatch", "spoofing", 14,
                                    "Reply-To != From", 0,
                                    "Replies would go to a different domain"))
        if eml_meta["display_mismatch"]:
            findings.append(Finding("eml.display_mismatch", "spoofing", 12,
                                    "Return-Path != From", 0,
                                    "Envelope sender differs from displayed From"))
        # headers are part of the analyzed text for keyword detectors
        header_text = "\n".join(f"{k}: {v}" for k, v in eml_meta["headers"].items())
        for det_cls in LURE_DETECTORS:
            findings.extend(det_cls().run(header_text, urls=urls))
        message_for_analysis = message + "\n" + header_text
    else:
        message_for_analysis = message

    reputation, opinion = await asyncio.gather(
        spamhaus.check_urls(urls),
        ai_review(message_for_analysis, lang) if use_ai else _no_ai(),
    )
    findings.extend(_spamhaus_findings(reputation, message))

    scoring = score_lure(findings)
    # AI can only raise "safe" -> "caution", never lower a warning
    ai_block = apply_ai(scoring, opinion) if use_ai else None

    tmpl = templates_ms if lang == "ms" else templates_en
    reasons = _top_reasons(findings, tmpl, lang)
    recommendations = (tmpl.recommendations_ms if lang == "ms"
                       else tmpl.recommendations_en)(scoring["level"])
    fallback = (tmpl.narrative_ms if lang == "ms" else tmpl.narrative_en)(scoring)

    narrative = {"text": fallback, "source": "fallback", "model": ""}

    links_table = [
        {
            "original": escape_csv_cell(u[:200]),
            "defanged": escape_csv_cell(_defang(u[:200])),
        }
        for u in dict.fromkeys(urls)  # dedupe, keep order
    ][:20]

    duration_ms = int((time.perf_counter() - started) * 1000)
    return {
        **scoring,
        "recommendations": recommendations,
        "narrative": narrative,
        "reasons": reasons,
        "links_table": links_table,
        **({"ai": ai_block} if ai_block else {}),
        "reputation": reputation,
        "meta": {
            "duration_ms": duration_ms,
            "detectors": [d().name for d in LURE_DETECTORS],
            "message_length": len(message),
            "eml": bool(eml_meta),
            "lang": lang,
            "settings": {
                "llm_enabled": settings.llm_enabled,
                "ai_used": bool(ai_block),
                "spamhaus": reputation["status"],
                "max_message_bytes": settings.max_message_bytes,
            },
        },
    }


def _top_reasons(findings: list[Finding], tmpl, lang: str) -> list[dict]:
    """Top 3 plain reasons: highest weight first, but at most one per rule
    (so the user sees three DIFFERENT problems, not the same one 3×)."""
    seen_rules: set[str] = set()
    chosen: list[Finding] = []
    for f in sorted(findings, key=lambda f: -f.weight):
        if f.weight <= 2:
            continue  # demoted cue (e.g. "TAC" inside a bank's own "don't share" notice)
        if f.rule in seen_rules:
            continue
        seen_rules.add(f.rule)
        chosen.append(f)
        if len(chosen) == 3:
            break
    reason_fn = tmpl.reason_ms if lang == "ms" else tmpl.reason_en
    return [reason_fn(f) for f in chosen]


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/api/v1/check", response_model=CheckResponse,
             response_model_exclude_none=True)
async def check(request: Request, body: dict):
    settings = get_settings()
    lang = body.get("lang", "ms") if isinstance(body, dict) else "ms"
    if not _limiter.allow(_client_ip(request), settings.rate_limit_check):
        return friendly_error_response(429, "rate_limited", lang)
    message = body.get("message", "") if isinstance(body, dict) else ""
    if not message or not message.strip():
        return friendly_error_response(422, "empty_message", lang)
    if len(message.encode("utf-8")) > settings.max_message_bytes:
        return friendly_error_response(413, "payload_too_large", lang)
    # AI runs whenever the server has a key; the old "ai" switch is ignored
    result = await _analyze(message, body.get("url"), lang, None)
    return result


@router.post("/api/v1/check/eml", response_model=CheckResponse,
             response_model_exclude_none=True)
async def check_eml(request: Request, file: UploadFile = File(...),
                    lang: str = Form("ms")):
    settings = get_settings()
    if not _limiter.allow(_client_ip(request), settings.rate_limit_check):
        return friendly_error_response(429, "rate_limited", lang)
    raw = await file.read()
    if len(raw) > settings.max_log_bytes:
        return friendly_error_response(413, "payload_too_large", lang)
    try:
        parsed = parse_eml(raw)
    except ValueError:
        return friendly_error_response(413, "payload_too_large", lang)
    result = await _analyze(parsed["text"], None, lang, parsed)
    return result
