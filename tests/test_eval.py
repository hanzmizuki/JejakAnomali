"""Evaluation harness: precision / recall over the labelled corpus.
Fails CI if quality regresses below the floor."""
from __future__ import annotations

import io
import json
from contextlib import redirect_stdout

from fastapi.testclient import TestClient

from backend.detectors.lure import LURE_DETECTORS
from backend.main import app
from backend.scoring import score_lure
from tests.corpus.messages import SAFE_CASES, SCAM_CASES, LOG_CORPUS

client = TestClient(app)

LEVEL_ORDER = {"safe": 0, "caution": 1, "likely": 2, "scam": 3}
# corpus entries are scams, so they must reach at least "caution" (25+)
SCAM_FLOOR = 1


def _level_for(text: str) -> str:
    findings = []
    for d in LURE_DETECTORS:
        findings.extend(d().run(text))
    return score_lure(findings)["level"]


def test_precision_recall():
    tp = fp = fn = tn = 0
    misses = []

    for lang, text in SCAM_CASES:
        if LEVEL_ORDER[_level_for(text)] >= SCAM_FLOOR:
            tp += 1
        else:
            fn += 1
            misses.append(("MISSED", text[:70]))

    for lang, text in SAFE_CASES:
        if LEVEL_ORDER[_level_for(text)] >= SCAM_FLOOR:
            fp += 1
            misses.append(("FALSE-ALARM", text[:70]))
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0

    report = _format_report(tp, fp, fn, tn, precision, recall, misses)
    print(report)

    assert recall >= 0.90, f"recall {recall:.2f} below 0.90 — missed scams:\n" + \
        "\n".join(m[1] for m in misses if m[0] == "MISSED")
    assert precision >= 0.85, f"precision {precision:.2f} below 0.85 — false alarms:\n" + \
        "\n".join(m[1] for m in misses if m[0] == "FALSE-ALARM")
    assert tp >= 30 and tn >= 30, "corpus must have at least 30+30 labelled cases"


def test_log_detector_regression():
    for name, (expected_rules, log) in LOG_CORPUS.items():
        r = client.post("/api/v1/logs", json={"log_text": log})
        assert r.status_code == 200
        body = r.json()
        got_rules = {a["rule"] for a in body["anomalies"]}
        for rule in expected_rules:
            assert rule in got_rules, f"{name}: expected {rule} in {got_rules}"
        if not expected_rules:
            assert not got_rules, f"{name}: clean log produced {got_rules}"


def _format_report(tp, fp, fn, tn, precision, recall, misses):
    lines = [
        "=" * 56,
        "JejakAnomali evaluation — lure detector",
        "=" * 56,
        f"corpus: {tp + fn} scam + {fp + tn} safe (BM + EN)",
        f"true positives:  {tp:3d}   false positives: {fp:3d}",
        f"false negatives: {fn:3d}   true negatives:  {tn:3d}",
        f"precision: {precision:.2%}    recall: {recall:.2%}",
    ]
    if misses:
        lines.append("-" * 56)
        for kind, text in misses:
            lines.append(f"  {kind:12s} {text}")
    lines.append("=" * 56)
    return "\n".join(lines)


if __name__ == "__main__":
    # standalone runner that always prints the table (CI runs via pytest)
    buf = io.StringIO()
    with redirect_stdout(buf):
        test_precision_recall()
    print(buf.getvalue())
