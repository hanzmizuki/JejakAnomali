"""POST /api/v1/logs — Pro mode log anomaly detection + incident timeline."""
from __future__ import annotations

import csv
import io
import time

from fastapi import APIRouter, File, Form, Request, UploadFile

from backend.config import get_settings
from backend.detectors.logs import LOG_DETECTORS
from backend.explain.llm import llm_narrative
from backend.log_parser import LogEvent, parse_log
from backend.schemas import LogsResponse
from backend.security import RateLimiter, friendly_error_response
from backend.timeline import build_incidents

router = APIRouter()
_limiter = RateLimiter()


def _analyze_logs(log_text: str, lang: str) -> dict:
    settings = get_settings()
    started = time.perf_counter()

    events, report = parse_log(log_text, max_rows=settings.max_csv_rows)

    findings = []
    for det_cls in LOG_DETECTORS:
        findings.extend(det_cls().run(events))

    incidents = build_incidents(findings)

    stats = _stats(events, findings, incidents)

    anomaly_tpl_ms = {
        "brute_force": "Percubaan log masuk gagal berulang{takeover}",
        "privilege_spike": "Lonjakan aktiviti privilege",
        "impossible_travel": "Akses dari banyak IP / masa luar biasa",
        "rare_event": "Event luar biasa (statistik)",
    }
    anomalies = [
        {
            "type": f.category,
            "rule": f.rule,
            "severity": f.severity,
            "summary": f.summary,
            "label_ms": anomaly_tpl_ms.get(f.category, f.category).format(
                takeover=" — akaun berjaya diceroboh" if f.data.get("takeover") else ""
            ),
            "user": f.data.get("user"),
            "ip": f.data.get("ip"),
            "data": f.data,
            "evidence": [
                {"line": e.line_no, "raw": e.raw, "ts": e.ts.isoformat() if e.ts else None}
                for e in f.evidence[:8]
            ],
        }
        for f in sorted(findings, key=lambda f: -f.severity)
    ]

    narrative_fallback = _narrative_fallback(findings, incidents, lang)
    findings_summary = "; ".join(f"{f.rule}[sev {f.severity}]: {f.summary}" for f in findings[:12])
    log_digest = "\n".join(e.raw for e in events[:200])
    narrative = None  # computed by the async caller below

    duration_ms = int((time.perf_counter() - started) * 1000)
    return {
        "anomalies": anomalies,
        "incidents": incidents,
        "stats": stats,
        "narrative_fallback": narrative_fallback,
        "findings_summary": findings_summary,
        "log_digest": log_digest,
        "meta": {
            "duration_ms": duration_ms,
            "detectors": [d().name for d in LOG_DETECTORS],
            "lang": lang,
            "settings": {
                "llm_enabled": settings.llm_enabled,
                "max_log_bytes": settings.max_log_bytes,
                "max_csv_rows": settings.max_csv_rows,
            },
        },
        "parse_report": {
            "format": report.format,
            "total_lines": report.total_lines,
            "parsed": report.parsed,
            "skipped": report.skipped,
            "detected_columns": report.detected_columns,
        },
    }


def _narrative_fallback(findings, incidents, lang: str) -> str:
    if not findings:
        return ("No anomalies detected in this log. All detectors came back clean."
                if lang == "en" else
                "Tiada anomali dikesan dalam log ini. Semua pengesan bersih.")
    top = sorted(findings, key=lambda f: -f.severity)[:3]
    if lang == "en":
        head = (f"Analysis complete: {len(findings)} findings grouped into "
                f"{len(incidents)} incident(s). Top: ")
        return head + "; ".join(f.summary for f in top) + "."
    head = (f"Analisis selesai: {len(findings)} penemuan dikumpulkan kepada "
            f"{len(incidents)} insiden. Utama: ")
    return head + "; ".join(f.summary for f in top) + "."


def _stats(events: list[LogEvent], findings, incidents) -> dict:
    users = {e.user for e in events if e.user and e.user != "-"}
    ips = {e.source_ip for e in events if e.source_ip}
    failed = sum(1 for e in events if e.status == "failed")
    by_type: dict[str, int] = {}
    for f in findings:
        by_type[f.category] = by_type.get(f.category, 0) + 1
    return {
        "events_total": len(events),
        "unique_users": len(users),
        "unique_ips": len(ips),
        "failed_events": failed,
        "findings": len(findings),
        "incidents": len(incidents),
        "by_type": by_type,
    }


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/api/v1/logs", response_model=LogsResponse)
async def analyze_logs(request: Request, body: dict):
    settings = get_settings()
    lang = body.get("lang", "en") if isinstance(body, dict) else "en"
    if not _limiter.allow(_client_ip(request), settings.rate_limit_logs):
        return friendly_error_response(429, "rate_limited", lang)
    log_text = body.get("log_text", "") if isinstance(body, dict) else ""
    if not log_text.strip():
        return friendly_error_response(422, "empty_log", lang)
    if len(log_text.encode("utf-8")) > settings.max_log_bytes:
        return friendly_error_response(413, "payload_too_large", lang)

    want_ai = isinstance(body, dict) and body.get("ai") is True
    result = _analyze_logs(log_text, lang)
    fallback = result.pop("narrative_fallback")
    summary, digest = result.pop("findings_summary"), result.pop("log_digest")
    # AI wording only when the user asked for it (logs may hold private data)
    narrative = (await llm_narrative(summary, digest, lang, fallback, level="info")
                 if want_ai else {"text": fallback, "source": "fallback", "model": ""})
    return {**result, "narrative": narrative}


@router.post("/api/v1/logs/upload", response_model=LogsResponse)
async def upload_logs(request: Request, file: UploadFile = File(...),
                      lang: str = Form("en"), ai: bool = Form(False)):
    want_ai = ai
    settings = get_settings()
    if not _limiter.allow(_client_ip(request), settings.rate_limit_logs):
        return friendly_error_response(429, "rate_limited", lang)
    raw = await file.read()
    if len(raw) > settings.max_log_bytes:
        return friendly_error_response(413, "payload_too_large", lang)

    if (file.filename or "").lower().endswith(".csv"):
        # parse CSV rows then re-serialize to canonical CSV for the parser
        text = raw.decode("utf-8", errors="replace")
    else:
        text = raw.decode("utf-8", errors="replace")

    if not text.strip():
        return friendly_error_response(422, "empty_log", lang)

    result = _analyze_logs(text, lang)
    fallback = result.pop("narrative_fallback")
    summary, digest = result.pop("findings_summary"), result.pop("log_digest")
    # AI wording only when the user asked for it (logs may hold private data)
    narrative = (await llm_narrative(summary, digest, lang, fallback, level="info")
                 if want_ai else {"text": fallback, "source": "fallback", "model": ""})
    return {**result, "narrative": narrative}


@router.get("/api/v1/logs/sample")
async def sample_log():
    """Serve the built-in sample log for the Pro-mode demo button."""
    from backend.config import sample_data_path

    text = sample_data_path("sample_auth.log").read_text(encoding="utf-8")
    return {"log_text": text}
