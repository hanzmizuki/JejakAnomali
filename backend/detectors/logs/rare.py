"""Rare-event detection: action types whose count is a z-score outlier
(|z| > 2.5) vs. the log's own action frequency baseline."""
from __future__ import annotations

from collections import Counter

from backend.detectors.logs.brute_force import LogFinding
from backend.log_parser import LogEvent

Z_THRESHOLD = 2.5
MIN_TOTAL_ACTIONS = 10  # need a real baseline before calling anything rare


class RareEventDetector:
    name = "rare_event"
    category = "rare_event"

    def run(self, events: list[LogEvent]) -> list[LogFinding]:
        findings: list[LogFinding] = []
        counts = Counter(e.action for e in events if e.action and e.action != "event")
        total = sum(counts.values())
        if total < MIN_TOTAL_ACTIONS:
            return findings

        values = list(counts.values())
        mean = sum(values) / len(values)
        var = sum((v - mean) ** 2 for v in values) / len(values)
        std = var**0.5
        if std == 0:
            return findings

        for action, count in counts.items():
            z = (count - mean) / std
            if z > Z_THRESHOLD:
                # unexpectedly FREQUENT action — e.g. a burst of resets
                evs = [e for e in events if e.action == action][:15]
                findings.append(
                    LogFinding(
                        rule="rare.frequent_burst",
                        category=self.category,
                        severity=min(10, 4 + int(z)),
                        summary=(
                            f"Action '{action}' fired {count}× — "
                            f"{z:+.1f}σ above the log's average ({mean:.1f})"
                        ),
                        evidence=evs,
                        data={"action": action, "count": count, "z": round(z, 2),
                              "mean": round(mean, 2)},
                    )
                )
            elif z < -Z_THRESHOLD and count == 1:
                # vanishingly rare action type — worth eyeballing
                evs = [e for e in events if e.action == action][:5]
                if evs and evs[0].status == "failed" or any(k in action for k in ("delete", "export", "reset", "grant")):
                    findings.append(
                        LogFinding(
                            rule="rare.unique_action",
                            category=self.category,
                            severity=3,
                            summary=(
                                f"Action '{action}' appears only once in the whole log "
                                "(normally absent)"
                            ),
                            evidence=evs,
                            data={"action": action, "count": 1, "z": round(z, 2)},
                        )
                    )
        return findings
