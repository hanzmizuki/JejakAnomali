"""Personal-data redaction, used before anything leaves the request:
saving a "Keputusan salah?" report, or sending a message to the optional AI
reviewer. Links keep their host + path (detection needs them) but lose the
?query / #fragment, which often carries personal tokens."""
from __future__ import annotations

import re

from backend.detectors.lure.links import _URL_RE

# ---- redaction: order matters (URLs first so their digits survive) ----------
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IC_RE = re.compile(r"(?<!\d)\d{6}-?\d{2}-?\d{4}(?!\d)")                 # MyKad 900101-14-5678
_PHONE_RE = re.compile(r"(?<![\w])(?:\+?6?0)1\d[-\s]?\d{3,4}[-\s]?\d{4}(?!\d)"
                       r"|(?<![\w])(?:\+?6?0)[3-9][-\s]?\d{3,4}[-\s]?\d{4}(?!\d)")
_LONG_NUM_RE = re.compile(r"(?<![\w.])\d(?:[\s-]?\d){7,}(?![\w])")       # account / card numbers
# TAC / OTP / PIN: 4-7 digits standing alone; not part of a date (03/12/2026),
# time, amount (RM2.50) or longer number. A full stop after it is fine.
_CODE_RE = re.compile(r"(?<![\w/:])(?<!\d[.,])\d{4,7}(?![\w/:])(?![.,]\d)")


def _strip_url(m: re.Match) -> str:
    # keep scheme + host + path (what detection needs); drop ?query and #fragment,
    # which often carry personal tokens (e.g. a real Money Packet id)
    url = m.group()
    cut = min((i for i in (url.find("?"), url.find("#")) if i != -1), default=-1)
    return url[:cut] + "?[…]" if cut != -1 else url


def redact(text: str) -> str:
    urls: list[str] = []

    def keep(m: re.Match) -> str:
        urls.append(_strip_url(m))
        return f"\x00{len(urls) - 1}\x00"

    out = _EMAIL_RE.sub("[EMEL]", text)        # before URLs: "gmail.com" looks like a link
    out = _URL_RE.sub(keep, out)
    out = _IC_RE.sub("[IC]", out)
    out = _PHONE_RE.sub("[TELEFON]", out)
    out = _LONG_NUM_RE.sub("[NOMBOR]", out)
    out = _CODE_RE.sub("[KOD]", out)
    return re.sub(r"\x00(\d+)\x00", lambda m: urls[int(m.group(1))], out)
