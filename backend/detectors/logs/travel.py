"""Impossible travel: same user seen from many distinct IPs in a short window,
plus off-hours access detection. Uses the log's own per-user IP set as the
baseline (stateless)."""
from __future__ import annotations

from collections import defaultdict

from backend.detectors.logs.brute_force import LogFinding
from backend.log_parser import LogEvent

DISTINCT_IP_THRESHOLD = 3
WINDOW_MINUTES = 60
OFF_HOURS = (range(0, 7),)  # 00:00–06:59 local; nested for future weekday rules


class TravelDetector:
    name = "impossible_travel"
    category = "impossible_travel"

    def run(self, events: list[LogEvent]) -> list[LogFinding]:
        findings: list[LogFinding] = []

        by_user: dict[str, list[LogEvent]] = defaultdict(list)
        for e in events:
            if e.user and e.user != "-":
                by_user[e.user].append(e)

        for user, evs in by_user.items():
            ips = sorted({e.source_ip for e in evs if e.source_ip})
            timed = sorted([e for e in evs if e.ts], key=lambda e: e.ts)

            # 1. many distinct IPs in a short window
            if len(timed) >= DISTINCT_IP_THRESHOLD and len(ips) >= DISTINCT_IP_THRESHOLD:
                w_ips = self._ips_in_window(timed, WINDOW_MINUTES)
                if len(w_ips) >= DISTINCT_IP_THRESHOLD:
                    win_events = [e for e in timed if e.source_ip in w_ips][:25]
                    findings.append(
                        LogFinding(
                            rule="travel.multi_ip",
                            category=self.category,
                            severity=min(10, 4 + len(w_ips)),
                            summary=(
                                f"User '{user}' appeared from {len(w_ips)} different IPs "
                                f"within {WINDOW_MINUTES} minutes "
                                f"({', '.join(sorted(w_ips)[:5])})"
                            ),
                            evidence=win_events,
                            data={
                                "user": user,
                                "ips": sorted(w_ips),
                                "window_minutes": WINDOW_MINUTES,
                            },
                        )
                    )
            elif len(ips) >= DISTINCT_IP_THRESHOLD:
                # no timestamps: report the spread itself at lower severity
                findings.append(
                    LogFinding(
                        rule="travel.multi_ip",
                        category=self.category,
                        severity=5,
                        summary=(
                            f"User '{user}' used {len(ips)} different IPs "
                            f"({', '.join(ips[:5])})"
                        ),
                        evidence=[e for e in evs if e.source_ip][:20],
                        data={"user": user, "ips": ips, "window_minutes": None},
                    )
                )

            # 2. off-hours access
            off = [e for e in timed if e.ts and self._is_off_hours(e.ts)]
            if off:
                usual = self._usual_hours(timed)
                baseline = (
                    f"outside their usual {usual[0]:02d}:00–{usual[1]:02d}:59"
                    if usual else "with no normal-hours activity in this log"
                )
                findings.append(
                    LogFinding(
                        rule="travel.off_hours",
                        category=self.category,
                        severity=min(10, 3 + len(off) // 5),
                        summary=(
                            f"User '{user}' was active at unusual hours "
                            f"({off[0].ts:%H:%M}–{off[-1].ts:%H:%M}) {baseline}"
                        ),
                        evidence=off[:15],
                        data={
                            "user": user,
                            "first": off[0].ts.isoformat(),
                            "last": off[-1].ts.isoformat(),
                            "usual": list(usual) if usual else None,
                        },
                    )
                )
        return findings

    @staticmethod
    def _ips_in_window(timed: list[LogEvent], minutes: int) -> set[str]:
        """Max distinct IPs inside any sliding `minutes` window."""
        best: set[str] = set()
        lo = 0
        cur: set[str] = set()
        for hi, e in enumerate(timed):
            cur.add(e.source_ip)
            while (e.ts - timed[lo].ts).total_seconds() / 60 > minutes:
                cur.discard(timed[lo].source_ip)
                lo += 1
            if len(cur) > len(best):
                best = set(cur)
        return {ip for ip in best if ip}

    @staticmethod
    def _is_off_hours(ts) -> bool:
        return any(ts.hour in rng for rng in OFF_HOURS)

    @staticmethod
    def _usual_hours(timed: list[LogEvent]) -> tuple[int, int] | None:
        # Baseline from normal-hours activity only: computing it from the
        # off-hours events being judged produced inverted windows such as
        # "07:00–06:00" (midpoint 03 clamped to max(7, 0)..min(23, 6)).
        hours = sorted(
            e.ts.hour for e in timed
            if not any(e.ts.hour in rng for rng in OFF_HOURS)
        )
        if not hours:
            return None
        return (hours[0], hours[-1])
