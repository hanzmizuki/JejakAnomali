"""Scoring + verdict-level tests."""
from __future__ import annotations

from backend.detectors.base import Finding
from backend.scoring import score_lure


def findings(*specs):
    return [Finding(rule=r, category=c, weight=w, snippet=s, offset=0)
            for (r, c, w, s) in specs]


def test_empty_findings_is_safe():
    s = score_lure([])
    assert s["overall_score"] == 0
    assert s["level"] == "safe"


def test_verdict_thresholds():
    # brute-force: construct a fixed score and check the band mapping
    s = score_lure([Finding("x", "spoofing", 30, "x", 0),
                    Finding("y", "manipulation", 40, "y", 0),
                    Finding("z", "links", 25, "z", 0)])
    assert s["overall_score"] >= 75
    assert s["level"] == "scam"


def test_category_caps():
    s = score_lure([Finding(f"m{i}", "manipulation", 18, "m", 0) for i in range(10)])
    assert s["categories"][1]["score"] <= 45  # manipulation cap


def test_overall_never_exceeds_100():
    fs = [Finding(f"f{i}", c, 30, "x", 0)
          for c in ("spoofing", "manipulation", "links") for i in range(5)]
    s = score_lure(fs)
    assert s["overall_score"] <= 100


def test_deterministic():
    fs = findings(("a", "spoofing", 10, "a"), ("b", "manipulation", 20, "b"))
    assert score_lure(fs) == score_lure(fs)


def test_cross_category_bonus():
    one = score_lure([Finding("a", "spoofing", 12, "a", 0)])
    two = score_lure([Finding("a", "spoofing", 12, "a", 0),
                      Finding("b", "manipulation", 12, "b", 0)])
    assert two["overall_score"] > one["overall_score"]  # corroboration raises it
