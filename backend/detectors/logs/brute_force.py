"""Brute-force detection: bursts of failed auth per user/IP within a time
window, optionally followed by a success — the classic account-takeover
signature. Falls back to count-based thresholds when timestamps are absent."""
from __future__ import annotations

from dataclasses import dataclass

from backend.log_parser import LogEvent

WINDOW_MINUTES = 10
FAIL_THRESHOLD = 5          # failed auths in window per user/IP
TAKEOVER_SUCCESS_WEIGHT = 10


@dataclass
class LogFinding:
    rule: str
    category: str           # detector id (used as the anomaly "type")
    severity: int           # 1..10
    summary: str            # plain BM/EN decided at the explain layer
    evidence: list[LogEvent]
    data: dict


def _is_failed_auth(e: LogEvent) -> bool:
    return e.status == "failed" and (
        "login" in e.action or "auth" in e.action or "logon" in e.action
    )


def _is_success_auth(e: LogEvent) -> bool:
    return e.status == "success" and (
        "login" in e.action or "auth" in e.action or "logon" in e.action
    )


class BruteForceDetector:
    name = "brute_force"
    category = "brute_force"

    def run(self, events: list[LogEvent]) -> list[LogFinding]:
        findings: list[LogFinding] = []
        if not events:
            return findings

        # group failed auths by (user, ip)
        groups: dict[tuple[str, str], list[LogEvent]] = {}
        for e in events:
            if _is_failed_auth(e):
                key = (e.user, e.source_ip or "-")
                groups.setdefault(key, []).append(e)

        for (user, ip), fails in groups.items():
            if len(fails) < FAIL_THRESHOLD:
                continue
            # split into time-windowed bursts when timestamps exist
            bursts = _split_windows(fails)
            for burst in bursts:
                if len(burst) < FAIL_THRESHOLD:
                    continue
                window = _window_minutes(burst)
                # look for a successful login by the same user afterwards
                later_success = [
                    s for s in events
                    if s.user == user and _is_success_auth(s)
                    and _after(s, burst[-1])
                ]
                sev = min(10, 5 + len(burst) // 10 + (3 if later_success else 0))
                findings.append(
                    LogFinding(
                        rule="brute_force.burst",
                        category=self.category,
                        severity=sev,
                        summary=(
                            f"{len(burst)} failed logins for '{user}' from "
                            f"{ip or 'unknown IP'}"
                            + (f" in ~{window:.0f} min" if window else "")
                            + (
                                f", then a successful login at {later_success[0].ts:%H:%M}"
                                if later_success and later_success[0].ts
                                else ""
                            )
                        ),
                        evidence=burst[:20] + later_success[:1],
                        data={
                            "user": user,
                            "ip": ip,
                            "failed_count": len(burst),
                            "window_minutes": round(window, 1),
                            "followed_by_success": bool(later_success),
                            "takeover": bool(later_success),
                        },
                    )
                )
                if later_success:
                    # the takeover itself is its own (higher-severity) finding
                    findings.append(
                        LogFinding(
                            rule="brute_force.takeover",
                            category=self.category,
                            severity=min(10, sev + 2),
                            summary=(
                                f"Brute-force on '{user}' from {ip} succeeded — "
                                "failed burst followed by a successful login"
                            ),
                            evidence=burst[:10] + later_success[:1],
                            data={
                                "user": user,
                                "ip": ip,
                                "failed_count": len(burst),
                                "success_ts": later_success[0].ts.isoformat()
                                if later_success[0].ts
                                else None,
                                "takeover": True,
                            },
                        )
                    )
        return findings


def _split_windows(fails: list[LogEvent]) -> list[list[LogEvent]]:
    """Split a group into bursts separated by > WINDOW_MINUTES gaps."""
    timed = sorted([f for f in fails if f.ts], key=lambda e: e.ts)
    untimed = [f for f in fails if not f.ts]
    if not timed:
        return [untimed] if untimed else []
    bursts: list[list[LogEvent]] = [[timed[0]]]
    for prev, cur in zip(timed, timed[1:]):
        gap = (cur.ts - prev.ts).total_seconds() / 60
        if gap > WINDOW_MINUTES:
            bursts.append([])
        bursts[-1].append(cur)
    if untimed:
        bursts.append(untimed)
    return bursts


def _window_minutes(burst: list[LogEvent]) -> float:
    timed = [e for e in burst if e.ts]
    if len(timed) < 2:
        return 0.0
    return (timed[-1].ts - timed[0].ts).total_seconds() / 60


def _after(s: LogEvent, last_fail: LogEvent) -> bool:
    if s.ts is None or last_fail.ts is None:
        return s.line_no > last_fail.line_no
    return s.ts >= last_fail.ts
