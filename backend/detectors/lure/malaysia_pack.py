"""Malaysia scam pack: local patterns that generic detectors miss —
fake bank SMS wording, LHDN/PDRM impersonation, parcel delivery scams,
job offer scams, 'Macau scam' calls, and APK files over WhatsApp."""
from __future__ import annotations

import re

from backend.detectors.base import Finding, trim_snippet

_APK_RE = re.compile(r"\b[\w.-]+\.apk\b", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?:\+?6?01\d[-\s]?\d{3,4}[-\s]?\d{4})", re.IGNORECASE)
_BANK_SMS_RE = re.compile(
    r"(?:maybank|m2u|cimb|rhb|public bank|bank islam|bsn|ambank|hsbc|ocbc|uob)"
    r"[\s:.-]{0,3}(?:\+|no\.?\s)?\d{4,7}",
    re.IGNORECASE,
)
_WHATSAPP_SHARE_RE = re.compile(r"whatsapp|whatsapp.com|wa\.me", re.IGNORECASE)
_MACAU_RE = re.compile(r"macau scam|scam macau|telemarketer|pdrm\b|polis diraja", re.IGNORECASE)
_PARCEL_RE = re.compile(r"pakej|parcel|poslaju|custom\s?fee|cukai import|tuntutan", re.IGNORECASE)


class MalaysiaPackDetector:
    name = "malaysia_pack"
    category = "manipulation"

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        for m in _APK_RE.finditer(text):
            findings.append(
                Finding(
                    rule="my.apk_file",
                    category=self.category,
                    weight=18,
                    snippet=trim_snippet(m.group()),
                    offset=m.start(),
                    detail="APK app file sent by chat — phones never need this to 'verify'",
                )
            )
        # parcels with a payment ask are the classic delivery scam
        if _PARCEL_RE.search(text) and re.search(
            r"bayar|fee|payment|wang|rm\s?\d", text, re.IGNORECASE
        ):
            m = _PARCEL_RE.search(text)
            findings.append(
                Finding(
                    rule="my.parcel_payment",
                    category=self.category,
                    weight=14,
                    snippet=trim_snippet(text[m.start() : m.start() + 40]),
                    offset=m.start(),
                    detail="Parcel/customs fee request — common delivery scam pattern",
                )
            )
        for m in _BANK_SMS_RE.finditer(text):
            findings.append(
                Finding(
                    rule="my.bank_sms",
                    category=self.category,
                    weight=8,
                    snippet=trim_snippet(m.group()),
                    offset=m.start(),
                    detail="Bank-style SMS footer — real bank SMS never asks you to click links",
                )
            )
        for m in _MACAU_RE.finditer(text):
            findings.append(
                Finding(
                    rule="my.macau_style",
                    category=self.category,
                    weight=12,
                    snippet=trim_snippet(m.group()),
                    offset=m.start(),
                    detail="Mentions authorities/police in a pressure context (Macau-scam style)",
                )
            )
        # APK over WhatsApp is the flagship local attack
        if _APK_RE.search(text) and _WHATSAPP_SHARE_RE.search(text):
            m = _APK_RE.search(text)
            findings.append(
                Finding(
                    rule="my.apk_over_chat",
                    category=self.category,
                    weight=14,
                    snippet=trim_snippet(m.group()),
                    offset=m.start(),
                    detail="App file shared over WhatsApp — banking trojan delivery pattern",
                )
            )
        return findings
