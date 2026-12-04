"""Evaluate the dataset against the current detectors.

Usage:
  python dataset/eval.py           # chats + links through message detectors
  python dataset/eval.py --qr      # QR payloads through the QR pipeline
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.detectors.lure import LURE_DETECTORS
from backend.qr_parser import QRParseError, classify, parse_emv, payment_warnings
from backend.scoring import score_lure


def check_message(text: str) -> dict:
    findings = []
    for d in LURE_DETECTORS:
        findings.extend(d().run(text))
    return score_lure(findings)


def eval_messages() -> int:
    print("=" * 64)
    for name in ("scam_chats.jsonl", "links.jsonl"):
        print(f"--- {name} ---")
        tp = fp = fn = tn = 0
        rows = [json.loads(l) for l in open(Path(__file__).parent / name, encoding="utf-8") if l.strip()]
        for d in rows:
            s = check_message(d["text"])
            detected = s["overall_score"] >= 25
            if d["label"] == "scam":
                if detected: tp += 1
                else: fn += 1
            else:
                if detected: fp += 1
                else: tn += 1
            mark = "OK " if (detected == (d["label"] == "scam")) else "MISS"
            print(f"  {mark} [{d['label']:5s}] {s['overall_score']:3d} {s['level']:8s} {d['id']} {d['category']}")
        prec = tp / (tp + fp) if tp + fp else 0
        rec = tp / (tp + fn) if tp + fn else 0
        print(f"  -> scam: {tp}/{tp+fn} caught | safe: {fp}/{fp+tn} false-alarms | precision {prec:.0%} recall {rec:.0%}\n")
    return 0


def eval_qr() -> int:
    print("=" * 64)
    print("--- qr.jsonl (QR pipeline) ---")
    rows = [json.loads(l) for l in open(Path(__file__).parent / "qr.jsonl", encoding="utf-8") if l.strip()]
    for d in rows:
        p = d["text"]
        kind = classify(p)
        info, warns = None, []
        if kind == "payment":
            try:
                info = parse_emv(p)
                warns = [w["severity"] for w in payment_warnings(info, "en")]
            except QRParseError:
                warns = ["parse-error"]
        crc = str(info["crc_valid"]) if info else "-"
        print(f"  {d['id']:6s} [{d['label']:7s}] kind={kind:7s} crc={crc:5s} "
              f"merchant={(info or {}).get('merchant_name', '-'):24s} amount={(info or {}).get('amount', '-'):8s} warns={warns}")
    print("  (expected: qr-04 crc=False -> high; qr-05/08 personal/high preset amounts;")
    print("   qr-06/07 URL QRs fall through to the link checker — see GAPS.md)")
    return 0


if __name__ == "__main__":
    if "--qr" in sys.argv:
        sys.exit(eval_qr())
    sys.exit(eval_messages())
