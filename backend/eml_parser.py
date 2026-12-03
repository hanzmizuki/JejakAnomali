"""Safe .eml parsing with the stdlib email package (policy.default).
Attachments are NEVER saved or executed; HTML parts are stripped to text;
Authentication-Results / Reply-To vs From mismatches are extracted as
header signals."""
from __future__ import annotations

import re
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr

# words that mark forged authentication results
_AUTH_FAIL_RE = re.compile(
    r"(?:spf|dkim|dmarc)\s*=\s*(?:fail|softfail|none|temperror)", re.IGNORECASE
)
_HTML_STRIP_RE = re.compile(r"<[^>]+>")


def parse_eml(raw: bytes, max_bytes: int = 5_000_000) -> dict:
    """Returns {text, headers, auth_fail, reply_mismatch}."""
    if len(raw) > max_bytes:
        raise ValueError("eml file too large")
    msg = BytesParser(policy=policy.default).parsebytes(raw)

    headers = {}
    for key in ("From", "Reply-To", "To", "Subject", "Date",
                "Return-Path", "Authentication-Results", "X-Mailer"):
        v = msg.get(key)
        if v:
            headers[key] = str(v)

    body_parts: list[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = (part.get_content_disposition() or "").lower()
            if disp == "attachment" or part.get_filename():
                continue  # attachments ignored entirely — never saved
            if ctype == "text/plain":
                body_parts.append(part.get_content())
            elif ctype == "text/html":
                html = part.get_content()
                text = _HTML_STRIP_RE.sub(" ", html)
                text = re.sub(r"\s{2,}", " ", text)
                body_parts.append(text.strip())
    else:
        try:
            content = msg.get_content()
        except Exception:
            content = ""
        if msg.get_content_type() == "text/html":
            content = re.sub(r"\s{2,}", " ", _HTML_STRIP_RE.sub(" ", content))
        body_parts.append(str(content))

    auth_results = headers.get("Authentication-Results", "")
    auth_fail = bool(_AUTH_FAIL_RE.search(auth_results))

    reply_mismatch = False
    if "Reply-To" in headers and "From" in headers:
        _, reply_domain = parseaddr(headers["Reply-To"])[1].rpartition("@")[0:3][0], \
            parseaddr(headers["Reply-To"])[1].partition("@")[2]
        _, from_domain = parseaddr(headers["From"])[1].partition("@")[0], \
            parseaddr(headers["From"])[1].partition("@")[2]
        reply_mismatch = bool(reply_domain and from_domain and reply_domain != from_domain)

    display_mismatch = False
    if "Return-Path" in headers and "From" in headers:
        rp_domain = parseaddr(headers["Return-Path"])[1].partition("@")[2].lower()
        from_domain = parseaddr(headers["From"])[1].partition("@")[2].lower()
        display_mismatch = bool(rp_domain and from_domain and rp_domain != from_domain)

    return {
        "text": "\n".join(p for p in body_parts if p).strip(),
        "headers": headers,
        "auth_fail": auth_fail,
        "reply_mismatch": reply_mismatch,
        "display_mismatch": display_mismatch,
    }
