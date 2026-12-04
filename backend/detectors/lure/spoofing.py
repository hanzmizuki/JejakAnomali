"""Spoofing signals: typosquat domains, punycode, free-mail impersonation,
display-name vs return-path mismatch. Works on plain text: any email-ish
pattern or bare domain/URL found in the message is checked against the
brand watchlist via Levenshtein distance."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from backend.detectors.base import Finding, trim_snippet
from backend.rules import loader

# Domain-ish token inside any context (bare, in URL, or in email address)
_DOMAIN_RE = re.compile(
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"(?:xn--[a-z0-9-]{2,59}|[a-z]{2,24})",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", re.IGNORECASE)

# Real domains never exceed 253 chars (RFC 1035); longer "domain-ish"
# regex matches are hostile padding — skip them before expensive
# Levenshtein comparisons (ReDoS-flavoured DoS defence).
MAX_DOMAIN_LEN = 253

# Brand words that scammers love to put in display names / sender names
_BRAND_NAME_RE_CACHE: dict[str, re.Pattern] = {}


class SpoofingDetector:
    name = "spoofing"
    category = "spoofing"

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        brands = loader.brands()
        max_dist = int(brands["typosquat_max_distance"])
        brand_list = [b.lower() for b in brands["brands"]]
        free_mail = {d.lower() for d in brands["free_mail"]}

        candidates: list[tuple[int, str]] = []  # (offset, domain)
        for m in _DOMAIN_RE.finditer(text):
            token = m.group().lower()
            if len(token) <= MAX_DOMAIN_LEN:  # RFC 1035 caps a domain at 253
                candidates.append((m.start(), token))
        for u in urls or []:
            # strip sentence punctuation that URL regexes capture at the end
            # ("...visit www.maybank2u.com.my." would otherwise keep the dot
            # and fail the official-domain check)
            u = u.rstrip(".,;:!?'\"")
            host = urlsplit(u if "://" in u else "http://" + u).hostname or ""
            if host and len(host) <= MAX_DOMAIN_LEN:
                # position unknown for separately-supplied URLs; mark -1
                candidates.append((-1, host.lower()))

        seen_domains: set[str] = set()
        for offset, domain in candidates:
            if domain in seen_domains or domain in brand_list or domain in free_mail:
                # exact free-mail domains are legal; check name impersonation though
                if domain not in brand_list and domain not in free_mail:
                    continue
                if domain in seen_domains:
                    continue
            seen_domains.add(domain)

            # 1. punycode
            if "xn--" in domain:
                findings.append(
                    Finding(
                        rule="spoofing.punycode",
                        category=self.category,
                        weight=18,
                        snippet=trim_snippet(domain),
                        offset=max(offset, 0),
                        detail="Punycode domain (possible homoglyph)",
                    )
                )
                continue

            if domain in brand_list:
                continue  # exact known-good brand domain: no spoof

            # 2. typosquat: close to a watched brand but not equal
            best_brand, best_dist = _closest_brand(domain, brand_list, max_dist)
            if best_brand is not None and 1 <= best_dist <= max_dist:
                findings.append(
                    Finding(
                        rule="spoofing.typosquat",
                        category=self.category,
                        weight=16,
                        snippet=trim_snippet(domain),
                        offset=max(offset, 0),
                        detail=f"Looks like {best_brand} (edit distance {best_dist})",
                        data={"brand": best_brand, "distance": best_dist},
                    )
                )
            else:
                # 2b. brand embedding: unknown domain CONTAINS a watched brand
                # label as a segment ("maybank2u-secure.top") — the classic
                # lookalike pattern that plain edit distance misses.
                # also catches 1-char typos in the embedded label (paypa1)
                embedded = _embedded_brand(domain, brand_list)
                if embedded is None:
                    embedded = _fuzzy_embedded_brand(domain, brand_list)
                if embedded is None:
                    embedded = _alias_brand(domain, brands.get("aliases") or {})
                if embedded:
                    findings.append(
                        Finding(
                            rule="spoofing.brand_embedded",
                            category=self.category,
                            weight=14,
                            snippet=trim_snippet(domain),
                            offset=max(offset, 0),
                            detail=f"Uses the name of {embedded} inside a different domain",
                            data={"brand": embedded},
                        )
                    )

        # 3. fake e-wallet "Money Packet" / angpow links: real ones live only on
        # the e-wallet's own domain, anything else is a phishing page
        findings.extend(_fake_money_packets(text, urls or [], brands.get("money_packet") or {}))

        # 4. free-mail used with a corporate display name (e.g. "Maybank
        # Support <support.secure@gmail.com>")
        for m in _EMAIL_RE.finditer(text):
            domain = m.group(1).lower()
            if domain in free_mail:
                context = text[max(0, m.start() - 60) : m.start()]
                impersonated = _brand_in_context(context, brand_list)
                if impersonated:
                    findings.append(
                        Finding(
                            rule="spoofing.freemail_impersonation",
                            category=self.category,
                            weight=12,
                            snippet=trim_snippet(m.group()),
                            offset=m.start(),
                            detail=f"Free-mail address claiming to be {impersonated}",
                        )
                    )
        return findings


def _closest_brand(
    domain: str, brand_list: list[str], max_dist: int
) -> tuple[str | None, int]:
    """Levenshtein distance 1..max_dist to the closest watched brand."""
    best: tuple[str | None, int] = (None, max_dist + 1)
    for brand in brand_list:
        d = _levenshtein(domain, brand)
        if d < best[1]:
            best = (brand, d)
    if best[0] is not None and best[1] <= max_dist and best[1] >= 1:
        return best
    return None, 0


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(
                min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            )
        prev = cur
    return prev[-1]


def _embedded_brand(domain: str, brand_list: list[str]) -> str | None:
    """A watched brand appears as a segment of a NON-matching domain.
    'maybank2u.com.my' itself matches exactly, so it never gets here."""
    labels = domain.replace("-", ".").split(".")
    labels = {l for l in labels if len(l) >= 5}
    if not labels:
        return None
    for brand in brand_list:
        if domain == brand:
            continue  # exact match handled earlier
        # 'www.maybank2u.com.my' embeds maybank2u.com.my — same site, skip
        if domain.endswith("." + brand) or brand.endswith("." + domain):
            continue
        brand_labels = {b for b in brand.replace("-", ".").split(".") if len(b) >= 5}
        if brand_labels & labels:
            return brand
    return None


def _fuzzy_embedded_brand(domain: str, brand_list: list[str]) -> str | None:
    """Catches a 1-char typo INSIDE an embedded brand label:
    'paypa1-secure.tk' embeds 'paypal' at edit distance 1."""
    labels = [l for l in domain.replace("-", ".").split(".") if len(l) >= 5]
    if not labels:
        return None
    for brand in brand_list:
        if domain == brand:
            continue
        for bl in brand.replace("-", ".").split("."):
            if len(bl) < 5:
                continue
            for dl in labels:
                # 'www.maybank2u.com.my' has label 'maybank2u' at distance 0
                # from the brand label — but the full domain is subdomain-of
                # a watched brand, which _embedded_brand already skipped.
                if _levenshtein(dl, bl) == 1:
                    return brand
    return None


def _brand_in_context(context: str, brand_list: list[str]) -> str | None:
    for brand in brand_list:
        label = brand.split(".")[0].lower()
        if len(label) < 5:
            continue
        if label in context.lower():
            return brand
    return None


def _is_official(host: str, officials: list[str]) -> bool:
    host = host.lower().rstrip(".")
    return any(host == o or host.endswith("." + o) for o in officials)


def _alias_brand(domain: str, aliases: dict[str, list[str]]) -> str | None:
    """Short brand names hidden in a fake domain: 'tng-h18.rewardh5.web.id'
    uses 'tng' (Touch 'n Go) but is not tngdigital.com.my. Labels are split on
    dots and hyphens; aliases of 4+ letters also match as a label prefix
    ('maybankverify'), 3-letter ones must be a whole label to avoid noise."""
    labels = [l for l in re.split(r"[.\-_]", domain.lower()) if l]
    for alias, officials in aliases.items():
        if _is_official(domain, officials):
            continue
        a = alias.lower()
        for label in labels:
            if label == a or (len(a) >= 4 and label.startswith(a)):
                return officials[0]
    return None


# scheme / www links only: linear-time (no nested quantifiers over dots)
_URLISH_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]{1,2048}", re.IGNORECASE)


def _fake_money_packets(text: str, urls: list[str], cfg: dict) -> list[Finding]:
    officials = [o.lower() for o in cfg.get("official") or []]
    words = [w.lower() for w in cfg.get("words") or []]
    if not officials or not words:
        return []
    # cheap gate: nothing to do unless a money-packet word appears at all
    haystack = (text + " " + " ".join(urls)).lower()
    if not any(w in haystack for w in words):
        return []
    out: list[Finding] = []
    seen: set[str] = set()
    cands = [(m.start(), m.group()) for m in _URLISH_RE.finditer(text)] + [(-1, u) for u in urls]
    for offset, url in cands:
        url = url.rstrip(".,;:!?")
        try:
            parts = urlsplit(url if "://" in url else "http://" + url)
        except ValueError:
            continue
        host = (parts.hostname or "").lower()
        if not host or host in seen or len(host) > MAX_DOMAIN_LEN:
            continue
        rest = (parts.path + "?" + parts.query + "#" + parts.fragment).lower()
        if any(w in rest or w in host for w in words) and not _is_official(host, officials):
            seen.add(host)
            out.append(Finding(
                rule="spoofing.fake_money_packet",
                category="spoofing",
                weight=24,
                snippet=trim_snippet(host),
                offset=max(offset, 0),
                detail=f"Money Packet / angpow link on {host}, not the official e-wallet site",
                data={"host": host, "official": officials[0], "floor": 80},
            ))
    return out
