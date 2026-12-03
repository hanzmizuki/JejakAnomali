"""Plugin-style detector protocol.

A detector is a class with:
  - ``name``: short machine id
  - ``category``: scoring category it feeds
  - ``run(input) -> list[Finding]``

Adding a detector = adding one file + registering it in the package
``__init__.py`` DETECTORS list.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class Finding:
    """One matched rule with the evidence needed to explain it."""

    rule: str                      # machine id, e.g. "link.tld_suspicious"
    category: str                  # spoofing | manipulation | links | ...
    weight: int                    # points contributed before capping
    snippet: str                   # exact matched text (trimmed)
    offset: int                    # character offset of the match in the input
    detail: str = ""               # extra context, e.g. "brand=maybank2u.com.my dist=1"
    data: dict = field(default_factory=dict)  # machine-readable extras


@runtime_checkable
class Detector(Protocol):
    name: str
    category: str

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]: ...


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def trim_snippet(match: str, limit: int = 80) -> str:
    snippet = match.strip()
    return snippet if len(snippet) <= limit else snippet[: limit - 1] + "…"
