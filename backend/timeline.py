"""Timeline builder: correlates log findings into INCIDENTS bucketed by
(user, overlapping time window). Each incident gets start/end, involved
users & IPs, an ordered event sequence, severity (max of members) and a
template summary paragraph; optionally enriched by the LLM pass."""
from __future__ import annotations

from collections import defaultdict

from backend.detectors.logs.brute_force import LogFinding
from backend.log_parser import LogEvent

MERGE_GAP_MINUTES = 30  # findings for the same user this close merge into one incident


def build_incidents(findings: list[LogFinding]) -> list[dict]:
    by_actor: dict[str, list[tuple[int, LogFinding]]] = defaultdict(list)
    for idx, f in enumerate(findings):
        # rare-event findings belong to the whole log, not one actor —
        # attribute them to the user of their strongest evidence, if any
        actor = f.data.get("user")
        if not actor and f.evidence and f.rule != "rare.frequent_burst":
            actor = f.evidence[0].user
        if actor in (None, "-", "unknown"):
            continue
        by_actor[actor].append((idx, f))

    incidents: list[dict] = []
    for actor, items in by_user_sorted(by_actor):
        # order by first evidence timestamp when available
        def start_key(item):
            f = item[1]
            ts = _first_ts(f)
            return ts.timestamp() if ts else 1e18 + item[0]

        items = sorted(items, key=start_key)
        clusters: list[list[tuple[int, LogFinding]]] = []
        for item in items:
            if clusters and _gap_minutes(clusters[-1][-1][1], item[1]) <= MERGE_GAP_MINUTES:
                clusters[-1].append(item)
            else:
                clusters.append([item])

        for cluster in clusters:
            incidents.append(_to_incident(actor, cluster))

    incidents.sort(key=lambda inc: -(inc["severity"]))
    return incidents


def by_user_sorted(by_actor):
    return sorted(by_actor.items(), key=lambda kv: kv[0])


def _to_incident(actor: str, cluster: list[tuple[int, LogFinding]]) -> dict:
    fs = [f for _, f in cluster]
    all_events: list[LogEvent] = []
    for f in fs:
        for e in f.evidence:
            if e not in all_events:
                all_events.append(e)
    timed = sorted([e for e in all_events if e.ts], key=lambda e: e.ts)
    untimed = [e for e in all_events if not e.ts]
    ordered = timed + untimed if timed else untimed

    start = timed[0].ts if timed else None
    end = timed[-1].ts if timed else None
    severity = max(f.severity for f in fs)
    users = sorted({e.user for e in all_events if e.user and e.user != "-"} or {actor})
    ips = sorted({e.source_ip for e in all_events if e.source_ip})

    return {
        "id": f"INC-{len(actor) % 97:02d}-{severity}{len(cluster)}",
        "actor": actor,
        "start": start.isoformat() if start else None,
        "end": end.isoformat() if end else None,
        "users": users,
        "ips": ips,
        "severity": severity,
        "types": sorted({f.category for f in fs}),
        "summary": _summary(actor, fs, start, end),
        "events": [
            {
                "ts": e.ts.isoformat() if e.ts else None,
                "user": e.user,
                "action": e.action,
                "ip": e.source_ip,
                "status": e.status,
                "resource": e.resource,
                "raw": e.raw,
                "line": e.line_no,
            }
            for e in ordered[:60]
        ],
        "findings": [
            {"rule": f.rule, "type": f.category, "severity": f.severity,
             "summary": f.summary, "data": _jsonable(f.data)}
            for f in fs
        ],
    }


def _summary(actor: str, fs: list[LogFinding], start, end) -> str:
    parts = [f.summary for f in fs]
    span = ""
    if start and end:
        span = f"Between {start:%H:%M} and {end:%H:%M}, "
    elif start:
        span = f"At {start:%H:%M}, "
    return span + "user " + actor + ": " + "; ".join(parts[:3]) + (
        f" (+{len(parts) - 3} more)" if len(parts) > 3 else ""
    )


def _gap_minutes(a: LogFinding, b: LogFinding) -> float:
    ta, tb = _first_ts(a), _first_ts(b)
    if ta is None or tb is None:
        return 1e9  # never merge when times unknown
    return abs((tb - ta).total_seconds()) / 60


def _first_ts(f: LogFinding):
    for e in f.evidence:
        if e.ts:
            return e.ts
    return None


def _jsonable(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        try:
            import json

            json.dumps(v)
            out[k] = v
        except (TypeError, ValueError):
            out[k] = str(v)
    return out
