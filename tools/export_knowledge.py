"""Write the files to upload into the Dify knowledge base.

    python -m tools.export_knowledge          # -> docs/dify-knowledge/*.md

One short paragraph per example, so Dify's chunker keeps each one whole.
Only our own labelled examples and the official-domain list go out — never
user reports (data/feedback), which stay on the server.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from backend.rules import loader
from tools.evaluate import load_cases

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "dify-knowledge"
DATASETS = [ROOT / "tests" / "corpus" / "malaysia.jsonl"]   # holdout stays unseen


def _examples(label: str, title: str, lead: str) -> str:
    by_cat: dict[str, list[str]] = defaultdict(list)
    for c in load_cases(DATASETS):
        if c["label"] == label:
            by_cat[c["category"]].append(" ".join(c["text"].split()))
    parts = [f"# {title}\n\n{lead}\n"]
    for cat, texts in sorted(by_cat.items()):
        for t in texts:
            parts.append(f"## {label.upper()} example — type: {cat}\n{t}\n")
    return "\n".join(parts)


def _domains() -> str:
    cfg = loader.brands()
    lines = ["# Official Malaysian bank, e-wallet and government domains\n",
             "These are the REAL domains. A link on any other domain that uses one of these "
             "names (for example maybank2u-secure.top or tng-h18.rewardh5.web.id) is not official.\n"]
    for d in cfg.get("brands") or []:
        lines.append(f"- {d}")
    for name, doms in (cfg.get("aliases") or {}).items():
        lines.append(f"- {name}: {', '.join(doms)}")
    return "\n".join(lines) + "\n"


EXTERNAL = ROOT / "data_external"


def _calls(label: str, fname: str, n: int, title: str, lead: str) -> str:
    """Sample n short phone-call examples from the Kaggle call dataset (English).

    Optional: returns "" if the raw file is not in data_external/. Numbering and
    [placeholders] are stripped; near-duplicates (same first 40 chars) are skipped.
    """
    path = EXTERNAL / fname
    if not path.exists():
        return ""
    import random
    import re
    rows, seen = [], set()
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        t = re.sub(r"^\s*\d+\.\s*", "", raw)                  # "12.\t" prefix
        fill = {"greetings": "Hello", "title": "Mr", "name": "Lee", "company": "ABC",
                "product": "your medicine", "date": "Monday", "time": "10am", "number": "12345678"}
        t = re.sub(r"\[(\w+)\]", lambda m: fill.get(m.group(1).lower(), ""), t)
        t = " ".join(t.split())
        if not (60 <= len(t) <= 450) or t[:40].lower() in seen:
            continue
        seen.add(t[:40].lower())
        rows.append(t)
    random.Random(7).shuffle(rows)                             # fixed seed: same sample each run
    parts = [f"# {title}\n\n{lead}\n"]
    for t in rows[:n]:
        parts.append(f"## {label.upper()} example — type: phone call (English)\n{t}\n")
    return "\n".join(parts)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "scam_examples.md": _examples(
            "scam", "Malaysian scam messages (labelled examples)",
            "Real-world style scam messages seen in Malaysia, grouped by scam type."),
        "safe_examples.md": _examples(
            "safe", "Genuine messages that are NOT scams (labelled examples)",
            "Real bank notices, TAC SMS, family chats and alerts. Do not flag messages like these."),
        "official_domains.md": _domains(),
    }
    calls = [
        _calls("scam", "English_Scam.txt", 40, "Scam phone calls (English, Kaggle dataset)",
               "Typical scam call scripts: fake officials, prizes, tech support, fees to release money."),
        _calls("safe", "English_NonScam.txt", 25, "Genuine phone calls, NOT scams (English, Kaggle dataset)",
               "Normal calls from clinics, shops and utilities. They ask nothing risky."),
    ]
    if any(calls):
        files["call_examples.md"] = "\n\n".join(c for c in calls if c)
    # Dify's free plan uploads one file at a time, so also write everything as one file.
    files["all_knowledge.md"] = "\n\n".join(files.values())
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"wrote {OUT / name} ({len(text):,} chars)")


if __name__ == "__main__":
    main()
