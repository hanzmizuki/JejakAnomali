"""Link anomalies: href vs link-text mismatch, IP-literal hosts, shorteners,
suspicious TLDs, encoded/stacked redirects. Extracts URLs from text plus any
separately supplied URL. URLs are only *parsed* — never visited or resolved."""
from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit

from backend.detectors.base import Finding, trim_snippet
from backend.rules import loader

# http(s) URLs, www. links, and bare domains with a path — SMS scams
# usually say "visit maybank2u-verify.top" with no scheme at all
_URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s<>\"')\]]+"
    r"|(?:[a-z0-9-]+\.)+(?:xn--[a-z0-9-]{2,59}|[a-z]{2,12})"
    r"(?:/[^\s<>\"')\]]*)?",
    re.IGNORECASE,
)
_IP_HOST_RE = re.compile(
    r"^(?:\d{1,3}\.){3}\d{1,3}$|^\[?[0-9a-f:]{2,40}\]?$", re.IGNORECASE
)
# markdown / HTML style [text](url) or <a href=...>text</a> pairs
_MD_LINK_RE = re.compile(r"\[([^\]]{1,60})\]\((https?://[^\s)]+)\)", re.IGNORECASE)
_HTML_LINK_RE = re.compile(
    r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.IGNORECASE | re.DOTALL
)


class LinkDetector:
    name = "links"
    category = "links"

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        tld_data = loader.tlds()
        bad_tlds = {t.lower() for t in tld_data["suspicious_tlds"]}
        shorteners = {s.lower() for s in tld_data["shorteners"]}
        free_hosts = [h.lower() for h in tld_data.get("free_hosting") or []]

        # collect (offset, url, link_text or None)
        found: list[tuple[int, str, str | None]] = []
        for m in _URL_RE.finditer(text):
            found.append((m.start(), m.group().rstrip(".,;:!?"), None))
        for m in _MD_LINK_RE.finditer(text):
            found.append((m.start(), m.group(2), m.group(1)))
        for m in _HTML_LINK_RE.finditer(text):
            found.append((m.start(), m.group(1), re.sub("<[^>]+>", "", m.group(2))))
        for u in urls or []:
            if u.strip():
                found.append((-1, u.strip(), None))

        seen: set[str] = set()
        for offset, url, link_text in found:
            normalized = url.lower().rstrip("/")
            # dedupe the same destination however it was found (bare URL,
            # markdown or HTML form) — keep the variant that has link text
            bare_key = (normalized, "")
            text_key = (normalized, (link_text or "").lower())
            if bare_key in seen or text_key in seen:
                # upgrade: if this row has text and earlier one didn't, re-check
                if not link_text or text_key in seen:
                    continue
                seen.discard(bare_key)
            seen.add(text_key if link_text else bare_key)

            try:
                parts = urlsplit(url if "://" in url else "http://" + url)
            except ValueError:
                continue
            host = (parts.hostname or "").lower()
            if not host:
                continue
            path = parts.path or ""

            # 1. IP-literal host
            if _IP_HOST_RE.match(host):
                findings.append(
                    Finding(
                        rule="links.ip_literal",
                        category=self.category,
                        weight=14,
                        snippet=trim_snippet(url),
                        offset=max(offset, 0),
                        detail="Link uses a raw IP address instead of a name",
                    )
                )

            # 2. shortener
            if host in shorteners or any(
                host == s or host.endswith("." + s) for s in shorteners
            ):
                findings.append(
                    Finding(
                        rule="links.shortener",
                        category=self.category,
                        weight=10,
                        snippet=trim_snippet(url),
                        offset=max(offset, 0),
                        detail=f"Shortened link ({host}) hides the real destination",
                    )
                )

            # 3. suspicious TLD
            tld = host.rsplit(".", 1)[-1] if "." in host else ""
            if tld in bad_tlds:
                findings.append(
                    Finding(
                        rule="links.tld_suspicious",
                        category=self.category,
                        weight=12,
                        snippet=trim_snippet(url),
                        offset=max(offset, 0),
                        detail=f"Unusual domain ending .{tld} often used in scams",
                    )
                )

            # 3b. free website / sub-domain hosting (anyone can create one)
            hosting = next((h for h in free_hosts if host == h or host.endswith("." + h)), None)
            if hosting and host != hosting:
                findings.append(
                    Finding(
                        rule="links.free_hosting",
                        category=self.category,
                        weight=12,
                        snippet=trim_snippet(url),
                        offset=max(offset, 0),
                        detail=f"Free website on {hosting} — anyone can make one",
                        data={"hosting": hosting},
                    )
                )

            # 4. href vs visible link-text mismatch
            if link_text:
                text_host = _host_from_textish(link_text)
                if text_host and host and text_host != host and "." in text_host:
                    findings.append(
                        Finding(
                            rule="links.text_mismatch",
                            category=self.category,
                            weight=12,
                            snippet=trim_snippet(url),
                            offset=max(offset, 0),
                            detail=f"Shows {text_host} but goes to {host}",
                            data={"shown": text_host, "actual": host},
                        )
                    )

            # 5. encoded / stacked redirects
            if "http" in unquote(path).lower() and path.count("http") >= 1 and (
                "%68" in path.lower() or re.search(r"https?%3a|http[s]?://", path, re.IGNORECASE)
            ):
                if re.search(r"(?:https?%3a%2f%2f|https?://)", path, re.IGNORECASE) and (
                    path.lower().count("http") >= 2 or "%2f%2f" in path.lower()
                ):
                    findings.append(
                        Finding(
                            rule="links.stacked_redirect",
                            category=self.category,
                            weight=10,
                            snippet=trim_snippet(url),
                            offset=max(offset, 0),
                            detail="Link contains another link inside (redirect chain)",
                        )
                    )

        return findings


def _host_from_textish(text: str) -> str | None:
    """Extract a host-like token from visible link text, e.g. 'Maybank login'."""
    m = re.search(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", text.lower())
    return m.group() if m else None
