"""Measure how well the checker does on labelled messages.

    python -m tools.evaluate                      # default Malaysian dataset
    python -m tools.evaluate my_cases.jsonl -v    # your own file(s), show every case
    python -m tools.evaluate --json report.json   # also save the numbers

Each line of a dataset file is one JSON object:
    {"id": "bank-01", "label": "scam" | "safe", "category": "bank",
     "lang": "ms", "text": "..."}

A message counts as FLAGGED when the verdict is anything but "safe"
(the user sees yellow, orange or red). So:
  recall    = scams flagged / all scams          (how many scams we catch)
  precision = scams flagged / everything flagged (how often a warning is right)
The rules run directly (no network, no LLM), exactly like /api/v1/check.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from backend.detectors.lure import LURE_DETECTORS
from backend.detectors.lure.links import _URL_RE
from backend.scoring import score_lure

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET = ROOT / "tests" / "corpus" / "malaysia.jsonl"
LEVELS = ("safe", "caution", "likely", "scam")


@dataclass
class CaseResult:
    id: str
    label: str
    category: str
    text: str
    level: str
    score: int
    rules: list[str] = field(default_factory=list)

    @property
    def flagged(self) -> bool:
        return self.level != "safe"

    @property
    def correct(self) -> bool:
        return self.flagged == (self.label == "scam")


def load_cases(paths: list[Path]) -> list[dict]:
    cases: list[dict] = []
    seen: set[str] = set()
    for path in paths:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path.name}:{n}: not valid JSON ({exc.msg})")
            if case.get("label") not in ("scam", "safe") or not case.get("text"):
                raise SystemExit(f"{path.name}:{n}: needs label scam/safe and text")
            case.setdefault("id", f"{path.stem}-{n}")
            if case["id"] in seen:
                raise SystemExit(f"{path.name}:{n}: duplicate id {case['id']}")
            seen.add(case["id"])
            case.setdefault("category", "other")
            cases.append(case)
    return cases


def run_case(case: dict) -> CaseResult:
    text = case["text"]
    urls = [m.group() for m in _URL_RE.finditer(text)]
    findings = []
    for det in LURE_DETECTORS:
        findings.extend(det().run(text, urls=urls))
    scored = score_lure(findings)
    rules = sorted({f.rule for f in findings if f.weight > 2})
    return CaseResult(case["id"], case["label"], case["category"], text,
                      scored["level"], scored["overall_score"], rules)


def summarize(results: list[CaseResult]) -> dict:
    tp = sum(r.label == "scam" and r.flagged for r in results)
    fn = sum(r.label == "scam" and not r.flagged for r in results)
    fp = sum(r.label == "safe" and r.flagged for r in results)
    tn = sum(r.label == "safe" and not r.flagged for r in results)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    per_cat: dict[str, dict] = defaultdict(lambda: {"scam": 0, "caught": 0, "safe": 0, "false_alarm": 0})
    levels = {lab: {lv: 0 for lv in LEVELS} for lab in ("scam", "safe")}
    for r in results:
        c = per_cat[r.category]
        c[r.label] += 1
        if r.label == "scam" and r.flagged:
            c["caught"] += 1
        if r.label == "safe" and r.flagged:
            c["false_alarm"] += 1
        levels[r.label][r.level] += 1

    return {
        "total": len(results), "tp": tp, "fn": fn, "fp": fp, "tn": tn,
        "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
        "accuracy": round((tp + tn) / len(results), 4) if results else 0.0,
        # scams that reach orange/red, not just yellow: "strongly warned"
        "strong_recall": round((levels["scam"]["likely"] + levels["scam"]["scam"]) / max(1, tp + fn), 4),
        "levels": levels,
        "categories": dict(sorted(per_cat.items())),
        "missed": [r.__dict__ for r in results if r.label == "scam" and not r.flagged],
        "false_alarms": [r.__dict__ for r in results if r.label == "safe" and r.flagged],
    }


def _pct(x: float) -> str:
    return f"{x * 100:5.1f}%"


def print_report(s: dict, results: list[CaseResult], verbose: bool) -> None:
    line = "=" * 64
    print(line)
    print(" JejakAnomali — evaluation report")
    print(line)
    print(f" messages : {s['total']}  ({s['tp'] + s['fn']} scam, {s['fp'] + s['tn']} safe)")
    print(f" recall   : {_pct(s['recall'])}   scams caught ({s['tp']}/{s['tp'] + s['fn']})")
    print(f" precision: {_pct(s['precision'])}   warnings that were right")
    print(f" F1       : {_pct(s['f1'])}   accuracy: {_pct(s['accuracy'])}")
    print(f" strong   : {_pct(s['strong_recall'])}   scams shown orange/red, not just yellow")
    print()
    print(" verdict spread      safe  caution  likely  scam")
    for lab in ("scam", "safe"):
        lv = s["levels"][lab]
        print(f"   {lab:16s} {lv['safe']:5d} {lv['caution']:8d} {lv['likely']:7d} {lv['scam']:5d}")
    print()
    print(" category          scams caught   safe  false alarms")
    for cat, c in s["categories"].items():
        caught = f"{c['caught']}/{c['scam']}" if c["scam"] else "-"
        alarms = f"{c['false_alarm']}/{c['safe']}" if c["safe"] else "-"
        print(f"   {cat:16s} {caught:>11s} {alarms:>19s}")

    def show(title: str, items: list[dict]) -> None:
        if not items:
            return
        print()
        print(f" {title} ({len(items)})")
        for r in items:
            print(f"   [{r['id']}] {r['level']} {r['score']:3d}  {r['text'][:72]}")
            if r["rules"]:
                print(f"       rules: {', '.join(r['rules'])}")

    show("MISSED SCAMS — shown as safe", s["missed"])
    show("FALSE ALARMS — real messages that got a warning", s["false_alarms"])
    if verbose:
        print()
        print(" all cases")
        for r in results:
            mark = "ok " if r.correct else "BAD"
            print(f"   {mark} [{r.id}] {r.label:4s} -> {r.level:7s} {r.score:3d}  {', '.join(r.rules)}")
    print(line)


def run_with_ai(cases: list[dict], workers: int = 4) -> list[CaseResult]:
    """Rules + the optional AI second opinion (needs LLM_API_KEY in .env).
    Uses API credits: one call per message."""
    import asyncio

    from backend.explain.ai_check import ai_review, apply_ai

    sem = asyncio.Semaphore(workers)

    async def one(case: dict) -> CaseResult:
        r = run_case(case)
        async with sem:
            opinion = await ai_review(case["text"], case.get("lang", "ms"))
        scoring = {"level": r.level, "overall_score": r.score, "label_ms": "", "label_en": "", "icon": ""}
        block = apply_ai(scoring, opinion)
        if block is None:
            r.rules.append("ai:failed")
        else:
            r.rules.append(f"ai:{block['verdict']}@{block['confidence']}" + (" RAISED" if block["raised"] else ""))
        r.level, r.score = scoring["level"], scoring["overall_score"]
        return r

    async def all_cases() -> list[CaseResult]:
        return list(await asyncio.gather(*(one(c) for c in cases)))

    return asyncio.run(all_cases())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datasets", nargs="*", type=Path, help="JSONL files (default: tests/corpus/malaysia.jsonl)")
    ap.add_argument("-v", "--verbose", action="store_true", help="list every case")
    ap.add_argument("--ai", action="store_true", help="also ask the AI second opinion (uses API credits)")
    ap.add_argument("--json", type=Path, help="write the summary as JSON to this file")
    ap.add_argument("--min-recall", type=float, default=0.0, help="exit 1 if recall is below this (0-1)")
    ap.add_argument("--min-precision", type=float, default=0.0, help="exit 1 if precision is below this (0-1)")
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cases = load_cases(args.datasets or [DEFAULT_DATASET])
    if args.ai:
        from backend.config import get_settings
        if not get_settings().llm_enabled:
            raise SystemExit("--ai needs LLM_API_KEY in .env")
        print(f" asking the AI about {len(cases)} messages…")
        results = run_with_ai(cases)
    else:
        results = [run_case(c) for c in cases]
    summary = summarize(results)
    print_report(summary, results, args.verbose)
    if args.json:
        args.json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f" saved {args.json}")
    ok = summary["recall"] >= args.min_recall and summary["precision"] >= args.min_precision
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
