"""Log parsing: CSV with header sniffing, plus per-line regex fallback for
common auth/API/firewall text formats. Emits LogEvent records and a parse
report (rows parsed / skipped / detected columns) so users see immediately
when their format wasn't recognized."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import datetime
from io import StringIO

MAX_FIELD = 4096  # csv field size cap (ReDoS/oversized-field protection)

# ---- text-line patterns (tried in order; first match wins) ----
_TS = r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?Z?|\d{2}/\b\w{3}\b/\d{4}:\d{2}:\d{2}:\d{2}|[A-Z][a-z]{2}\s+\d{1,2}\s\d{2}:\d{2}:\d{2})"
_LINE_PATTERNS: list[tuple[str, re.Pattern]] = [
    (
        "auth_generic",
        re.compile(
            _TS + r"\s+(?:(\w+)\s+)?(?:sshd|sudo|login|auth)\b.*?"
            r"(?:user|for|for user|user=|username=)\s*[= ]?([\w.-]+).*?"
            r"(?:from|ip=|src=|rhost=)\s*([\d.]+)",
            re.IGNORECASE,
        ),
    ),
    (
        "key_value",
        re.compile(
            _TS + r".*?\b(?:user|username|account)[\"'=:\s]+([\w.-]+).*?"
            r"\b(?:ip|source_ip|src_ip|client_ip|source)[\"'=:\s]+([\d.]+).*?"
            r"\b(?:action|event|event_type|operation|msg)[\"'=:\s]+([\w ._-]+?)(?:[,\]]|$)",
            re.IGNORECASE,
        ),
    ),
    (
        "apache_combined",
        re.compile(
            r"([\d.]+)\s+-\s+-\s+\[[^\]]+\]\s+\"(\w+)\s+(\S+)[^\"]*\"\s+(\d{3})",
        ),
    ),
]
_STATUS_RE = re.compile(r"\b(status|result|result_code|code)[\"'=:\s]+(success|failed|failure|fail|error|denied|ok|allowed|\d{3})", re.IGNORECASE)
_ACTION_WORD_RE = re.compile(
    r"\b(login|logon|logout|auth|authentication|sudo|privilege|role|grant|revoke|"
    r"password|reset|api|request|access|denied|blocked)\w*\b",
    re.IGNORECASE,
)

ACTION_ALIASES = {
    "logon": "login",
    "logon_success": "login_success",
    "authentication": "auth",
}


@dataclass
class LogEvent:
    ts: datetime | None
    user: str
    action: str
    source_ip: str
    resource: str
    status: str  # success | failed | "" (unknown)
    raw: str
    line_no: int


@dataclass
class ParseReport:
    total_lines: int = 0
    parsed: int = 0
    skipped: int = 0
    detected_columns: list[str] = field(default_factory=list)
    format: str = "text"  # csv | text


def _norm_action(a: str) -> str:
    a = a.strip().lower().replace(" ", "_")
    a = ACTION_ALIASES.get(a, a)
    if not a:
        return "unknown"
    return a[:40]


def _norm_status(s: str) -> str:
    s = s.strip().lower()
    if s in ("success", "ok", "allowed", "200", "204"):
        return "success"
    if s in ("failed", "failure", "fail", "error", "denied", "401", "403"):
        return "failed"
    if s.isdigit() and s.startswith("2"):
        return "success"
    if s.isdigit() and (s.startswith("4") or s.startswith("5")):
        return "failed"
    return s or ""


def _parse_ts(raw: str) -> datetime | None:
    raw = raw.replace(",", ".").rstrip("Z").strip()
    for fmt in (
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M",
        "%d/%b/%Y:%H:%M:%S",
        "%b %d %H:%M:%S",
    ):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


# ---- CSV column synonyms ----
_COL_SYNONYMS = {
    "ts": ["timestamp", "time", "date", "datetime", "ts", "event_time", "eventtime", "@timestamp"],
    "user": ["user", "username", "account", "actor", "user_id", "userid", "login"],
    "action": ["action", "event", "event_type", "eventtype", "operation", "activity", "msg", "message"],
    "ip": ["source_ip", "sourceip", "src_ip", "ip", "client_ip", "clientip", "ip_address", "src", "source", "remote_addr"],
    "resource": ["resource", "target", "endpoint", "path", "url", "object", "service"],
    "status": ["status", "result", "result_code", "outcome", "code", "response"],
}


def _sniff_columns(header: list[str]) -> dict[str, int] | None:
    """Map canonical names -> column indexes. Needs at least ts + user or ip."""
    lower = [h.strip().lower() for h in header]
    found: dict[str, int] = {}
    for canon, names in _COL_SYNONYMS.items():
        for i, h in enumerate(lower):
            if h in names and canon not in found:
                found[canon] = i
                break
    if ("ts" in found or "action" in found) and ("user" in found or "ip" in found):
        return found
    return None


def parse_log(text: str, max_rows: int = 50_000) -> tuple[list[LogEvent], ParseReport]:
    text = text.strip()
    if not text:
        return [], ParseReport()

    if _looks_like_csv(text):
        return _parse_csv(text, max_rows)
    return _parse_text(text, max_rows)


def _looks_like_csv(text: str) -> bool:
    first = text.splitlines()[0]
    return (first.count(",") >= 2) and (";" not in first.split(",")[0])


def _parse_csv(text: str, max_rows: int) -> tuple[list[LogEvent], ParseReport]:
    report = ParseReport(format="csv")
    events: list[LogEvent] = []
    csv.field_size_limit(MAX_FIELD)
    reader = csv.reader(StringIO(text, newline=""))
    rows = list(reader)
    report.total_lines = len(rows)

    header = rows[0] if rows else []
    cols = _sniff_columns(header) if header else None
    if cols:
        report.detected_columns = [
            header[cols[k]] for k in ("ts", "user", "action", "ip", "resource", "status") if k in cols
        ]
        data_rows = rows[1:]
    else:
        data_rows = rows

    for i, row in enumerate(data_rows, start=2):
        if len(events) >= max_rows:
            break
        if not row or not any(cell.strip() for cell in row):
            report.skipped += 1
            continue
        if cols is None:
            # headerless CSV: assume ts,user,action,ip[,resource][,status] by position
            if len(row) < 4:
                report.skipped += 1
                continue
            ts_raw, user, action, ip = row[0], row[1], row[2], row[3]
            resource = row[4] if len(row) > 4 else ""
            status = row[5] if len(row) > 5 else ""
        else:
            def g(k: str) -> str:
                idx = cols.get(k)
                return row[idx].strip() if idx is not None and idx < len(row) else ""
            ts_raw, user, action, ip = g("ts"), g("user"), g("action"), g("ip")
            resource, status = g("resource"), g("status")

        if not (user or ip) or not (action or ts_raw):
            report.skipped += 1
            continue
        events.append(
            LogEvent(
                ts=_parse_ts(ts_raw) if ts_raw else None,
                user=user.strip().lower() or "-",
                action=_norm_action(action),
                source_ip=ip.strip(),
                resource=resource.strip()[:120],
                status=_norm_status(status),
                raw=",".join(row)[:200],
                line_no=i,
            )
        )
    report.parsed = len(events)
    report.skipped = report.total_lines - report.parsed - (1 if cols else 0)
    report.skipped = max(report.skipped, 0)
    return events, report


def _parse_text(text: str, max_rows: int) -> tuple[list[LogEvent], ParseReport]:
    report = ParseReport(format="text")
    events: list[LogEvent] = []
    lines = text.splitlines()
    report.total_lines = len(lines)

    for i, line in enumerate(lines, start=1):
        if len(events) >= max_rows:
            break
        line = line.strip()
        if not line:
            report.skipped += 1
            continue
        matched = False
        for name, pat in _LINE_PATTERNS:
            m = pat.search(line)
            if not m:
                continue
            groups = m.groups()
            try:
                if name == "auth_generic":
                    ts_raw, user, ip = groups[0], groups[2] or "-", groups[3]
                    action = _action_from_line(line)
                    resource = ""
                elif name == "key_value":
                    ts_raw, user, ip, action = groups[0], groups[1], groups[2], groups[3]
                    resource = ""
                else:  # apache
                    ip, action, resource, status = groups
                    ts_raw, user = "", "-"
            except Exception:
                continue
            status = _STATUS_RE.search(line)
            status_val = _norm_status(status.group(2)) if status else ""
            if name == "apache_combined":
                status_val = _norm_status(status or "")
            if not user and name != "apache_combined":
                um = re.search(r"\b(?:user|for)\s+[= ]?([\w.-]+)", line, re.IGNORECASE)
                if um:
                    user = um.group(1).lower()
            if not ip and name != "apache_combined":
                ipm = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", line)
                if ipm:
                    ip = ipm.group(1)
            if not action:
                action = _action_from_line(line)
            if not (user and user != "-" or ip) or not action:
                continue
            events.append(
                LogEvent(
                    ts=_parse_ts(ts_raw) if ts_raw else None,
                    user=(user or "-").lower(),
                    action=_norm_action(action),
                    source_ip=ip,
                    resource=(resource or "").strip()[:120],
                    status=status_val,
                    raw=line[:200],
                    line_no=i,
                )
            )
            matched = True
            break
        if not matched:
            report.skipped += 1

    report.parsed = len(events)
    return events, report


def _action_from_line(line: str) -> str:
    m = _ACTION_WORD_RE.search(line)
    if m:
        return m.group(1)
    return "event"
