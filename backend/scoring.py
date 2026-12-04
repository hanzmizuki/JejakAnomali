"""Scoring: weighted findings → capped category scores → 0–100 overall risk
and a verdict level. Pure function of the findings — never the LLM's business."""
from __future__ import annotations

from backend.detectors.base import Finding

CATEGORY_CAPS = {
    "spoofing": 35,
    "manipulation": 45,
    "links": 30,
}

CATEGORY_LABELS = {
    "spoofing": "Penyamaran / Impersonation",
    "manipulation": "Manipulasi / Pressure",
    "links": "Anomali pautan / Link tricks",
}

VERDICTS = [
    (0, "safe", "Nampak selamat", "Looks safe", "🟢"),
    (25, "caution", "Berhati-hati", "Be careful", "🟡"),
    (50, "likely", "Berkemungkinan penipuan", "Likely a scam", "🟠"),
    (75, "scam", "Penipuan! Jangan klik", "Scam! Don't click", "🔴"),
]


def score_lure(findings: list[Finding]) -> dict:
    category_scores = {c: 0 for c in CATEGORY_CAPS}
    category_findings: dict[str, list[Finding]] = {c: [] for c in CATEGORY_CAPS}

    for f in findings:
        cat = f.category if f.category in CATEGORY_CAPS else "manipulation"
        category_findings[cat].append(f)

    for cat, cap in CATEGORY_CAPS.items():
        # diminishing returns after the first two matched rules: scammers
        # stack cues, so rule #1 and #2 count fully, then 60%, 40%, 30%…
        ordered = sorted(category_findings[cat], key=lambda f: -f.weight)
        total = 0.0
        factors = (1.0, 1.0, 0.5, 0.35, 0.25, 0.2, 0.18, 0.16)
        for i, f in enumerate(ordered):
            total += f.weight * (factors[i] if i < len(factors) else 0.15)
        category_scores[cat] = round(min(total, cap))

    # small cross-category corroboration bonus: multiple categories agreeing
    active_cats = sum(1 for s in category_scores.values() if s >= 10)
    bonus = (0, 0, 8, 14)[min(active_cats, 3)]

    overall = min(100, round(sum(category_scores.values()) + bonus))
    # Some single signals are strong enough on their own that the verdict
    # must never read "safe": an APK by chat, a lookalike bank domain, a
    # request to forward a verification code. A floor lifts the overall
    # score to at least that band, whatever the additive weights say.
    floor = _floor_for(findings)
    overall = min(100, max(overall, floor))
    level, label_ms, label_en, icon = _verdict_for(overall)

    return {
        "overall_score": overall,
        "level": level,
        "label_ms": label_ms,
        "label_en": label_en,
        "icon": icon,
        "categories": [
            {
                "name": cat,
                "label": CATEGORY_LABELS[cat],
                "score": category_scores[cat],
                "findings": [
                    {
                        "rule": f.rule,
                        "weight": f.weight,
                        "snippet": f.snippet,
                        "offset": f.offset,
                        "detail": f.detail,
                    }
                    for f in sorted(category_findings[cat], key=lambda x: -x.weight)
                ],
            }
            for cat in CATEGORY_CAPS
        ],
    }


# Rules whose mere presence sets a minimum overall score. Detectors may also
# attach a per-finding floor via ``Finding.data["floor"]`` for context-
# dependent cases (e.g. a job lure only becomes "likely" with 2+ signals).
RULE_FLOORS = {
    "spoofing.typosquat": 50,
    "spoofing.brand_embedded": 50,
    "spoofing.punycode": 50,
}


# A brand name on a throw-away host (free hosting or a scam-favoured ending)
# is near-certain phishing: real banks and e-wallets never do this.
_IMPERSONATION = {"spoofing.typosquat", "spoofing.brand_embedded", "spoofing.punycode"}
_THROWAWAY_HOST = {"links.free_hosting", "links.tld_suspicious"}


def _floor_for(findings: list[Finding]) -> int:
    floor = 0
    for f in findings:
        floor = max(floor, RULE_FLOORS.get(f.rule, 0), int(f.data.get("floor", 0) or 0))
    rules = {f.rule for f in findings}
    if rules & _IMPERSONATION and rules & _THROWAWAY_HOST:
        floor = max(floor, 80)
    return floor


def _verdict_for(score: int) -> tuple[str, str, str, str]:
    result = VERDICTS[0][1:]
    for threshold, level, ms, en, icon in VERDICTS:
        if score >= threshold:
            result = (level, ms, en, icon)
    return result
