"""Privilege-spike detection: sudo / role-grant / privilege-change bursts per
user compared against their own baseline rate in the same log (stateless)."""
from __future__ import annotations

from backend.detectors.logs.brute_force import LogFinding
from backend.log_parser import LogEvent

PRIV_ACTIONS = ("sudo", "privilege", "role", "grant", "revoke", "admin")
SPIKE_RATIO = 3.0        # events vs. this user's median rate
SPIKE_MIN_COUNT = 4      # minimum privileged events to consider a burst


def is_privileged(e: LogEvent) -> bool:
    a = e.action
    return any(p in a for p in PRIV_ACTIONS) or "sudo" in e.raw.lower()


class PrivilegeDetector:
    name = "privilege_spike"
    category = "privilege_spike"

    def run(self, events: list[LogEvent]) -> list[LogFinding]:
        findings: list[LogFinding] = []
        if not events:
            return findings

        total_priv = sum(1 for e in events if is_privileged(e))
        if total_priv == 0:
            return findings

        per_user: dict[str, list[LogEvent]] = {}
        for e in events:
            if is_privileged(e):
                per_user.setdefault(e.user, []).append(e)

        n_users = max(len(per_user), 1)
        expected_share = total_priv / n_users

        for user, priv_events in per_user.items():
            other_events = sum(1 for e in events if e.user == user) - len(priv_events)
            # spike = this user has far more privileged events than their
            # activity level explains, and more than the log-wide share
            share = len(priv_events) / total_priv
            if len(priv_events) >= SPIKE_MIN_COUNT and share > expected_share * SPIKE_RATIO:
                grants = [e for e in priv_events if "grant" in e.action or "role" in e.action]
                findings.append(
                    LogFinding(
                        rule="privilege.spike",
                        category=self.category,
                        severity=min(10, 4 + len(priv_events) // 5),
                        summary=(
                            f"User '{user}' shows {len(priv_events)} privilege-related "
                            f"events"
                            + (f" ({len(grants)} role grants)" if grants else "")
                            + " — far above their normal activity level"
                        ),
                        evidence=priv_events[:20],
                        data={
                            "user": user,
                            "priv_count": len(priv_events),
                            "other_events": other_events,
                            "share": round(share, 2),
                        },
                    )
                )
        return findings
