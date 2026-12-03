"""Manipulation cues: weighted keyword packs (BM + EN) across urgency,
authority, credential/payment asks, fear, secrecy and reward categories."""
from __future__ import annotations

import re

from backend.detectors.base import Finding, trim_snippet
from backend.rules import loader


class ManipulationDetector:
    name = "manipulation"
    category = "manipulation"

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        lowered = text.lower()
        packs = loader.all_keyword_packs()

        for cat, entries in packs.items():
            for entry in entries.values():
                phrase = entry["phrase"].lower()
                weight = int(entry["weight"])
                start = 0
                while True:
                    idx = lowered.find(phrase, start)
                    if idx == -1:
                        break
                    findings.append(
                        Finding(
                            rule=f"manipulation.{cat}",
                            category=self.category,
                            weight=weight,
                            snippet=trim_snippet(text[idx : idx + len(phrase)]),
                            offset=idx,
                            detail=entry.get("detail", ""),
                            data={"subcategory": cat, "phrase": phrase},
                        )
                    )
                    start = idx + len(phrase)
        return findings
