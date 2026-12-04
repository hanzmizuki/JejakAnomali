"""Manipulation cues: weighted keyword packs (BM + EN) across urgency,
authority, credential/payment asks, fear, secrecy and reward categories."""
from __future__ import annotations

import re
from functools import lru_cache

from backend.detectors.base import Finding, trim_snippet
from backend.rules import loader

# Genuine bank/OTP SMS carry a "don't share this" warning. When that is
# present and nothing actually asks for the code, a bare mention of
# TAC/OTP/PIN is the bank's own notice, not a credential ask.
_SAFETY_NOTICE_RE = re.compile(
    r"do not share|don'?t share|never share|will never ask|never ask"
    r"|jangan (?:sesekali )?(?:(?:ber)?kongsi|beri(?:kan)?|bagi(?:kan)?|dedahkan)"
    r"|tidak akan (?:me)?minta|takkan minta|jangan sesekali",
    re.IGNORECASE,
)
# "jangan beri nombor kad/PIN/TAC" is a warning about those secrets, so a
# bare mention of them is the bank's/authority's own notice, not an ask
_CODE_WORDS = {"tac", "otp", "pin", "pin code",
               "nombor kad", "no kad", "card number", "cvv", "cvc",
               "kad kredit", "credit card", "kad debit", "debit card"}
_DEMOTED_WEIGHT = 2


@lru_cache(maxsize=512)
def _phrase_re(phrase: str) -> re.Pattern:
    """Whole-word match: 'tac' must not fire inside 'contact', nor 'pin'
    inside 'pinjaman'. Letters/digits on either side block the match."""
    # optional plural ("gift cards", "passwords") still counts as the word
    return re.compile(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?:e?s)?(?![a-z0-9])")


class ManipulationDetector:
    name = "manipulation"
    category = "manipulation"

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        lowered = text.lower()
        packs = loader.all_keyword_packs()
        safety_notice = bool(_SAFETY_NOTICE_RE.search(text))

        for cat, entries in packs.items():
            for entry in entries.values():
                phrase = entry["phrase"].lower()
                weight = int(entry["weight"])
                if safety_notice and cat == "credential" and phrase in _CODE_WORDS:
                    weight = _DEMOTED_WEIGHT
                for m in _phrase_re(phrase).finditer(lowered):
                    idx = m.start()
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
        return findings
