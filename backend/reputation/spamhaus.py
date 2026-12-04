"""Spamhaus Domain Blocklist (DBL) lookup for hostnames found in links.

How it works (docs.spamhaus.com, DBL FAQ):
  * one DNS A query per hostname:  <host>.dbl.spamhaus.org
    (or, with a free/paid DQS key:  <host>.<key>.dbl.dq.spamhaus.net)
  * NXDOMAIN = not listed; 127.0.1.x = listed (the code says why)
  * the zone is wildcarded, so the full hostname is queried as-is
  * 127.255.255.x are ERRORS (e.g. .254 = query came via a public resolver
    such as 8.8.8.8) and never mean "listed" — or "clean"

Only the hostname leaves the server (never the message), and only when a
message contains a link. Before trusting any answer we resolve Spamhaus's
own test point (test.dbl.spamhaus.org → 127.0.1.2): if that fails, the
lookup is reported as "unavailable" instead of silently passing as clean.
Free use is for low-volume, non-commercial projects; set SPAMHAUS_DQS_KEY
for a Data Query Service account.
"""
from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
import time

from backend.config import get_settings

MAX_HOSTS = 5
_CACHE_TTL = 30 * 60          # seconds; DBL answers change slowly
_PROBE_TTL = 10 * 60
_cache: dict[str, tuple[float, list[str]]] = {}
_probe: dict[str, tuple[float, bool]] = {}

# DBL return codes → (category, severity). 2–99: "inherently bad";
# 102–199: legit site that was abused — Spamhaus: "only for scoring".
CODES = {
    "127.0.1.2": ("spam", "bad"),
    "127.0.1.4": ("phish", "bad"),
    "127.0.1.5": ("malware", "bad"),
    "127.0.1.6": ("botnet", "bad"),
    "127.0.1.102": ("spam", "abused"),
    "127.0.1.103": ("redirector", "abused"),
    "127.0.1.104": ("phish", "abused"),
    "127.0.1.105": ("malware", "abused"),
    "127.0.1.106": ("botnet", "abused"),
}

_HOST_RE = re.compile(r"^(?:[a-z][a-z0-9+.-]*://)?([^/?#:@\s]+)", re.I)
_LABEL_RE = re.compile(r"^[a-z0-9_-]{1,63}$")


def zone() -> str:
    key = get_settings().spamhaus_dqs_key.strip()
    return f"{key}.dbl.dq.spamhaus.net" if key else "dbl.spamhaus.org"


def host_of(url: str) -> str | None:
    m = _HOST_RE.match(url.strip())
    if not m:
        return None
    host = m.group(1).lower().rstrip(".")
    try:
        host = host.encode("idna").decode("ascii")   # punycode for IDN hosts
    except UnicodeError:
        return None
    labels = host.split(".")
    if len(labels) < 2 or not all(_LABEL_RE.match(l) for l in labels):
        return None
    try:
        ipaddress.ip_address(host)
        return None              # DBL forbids IP queries (127.0.1.255)
    except ValueError:
        return host


async def _resolve(name: str, timeout: float) -> list[str] | None:
    """A records for name; [] = NXDOMAIN/no answer; None = lookup failed."""
    loop = asyncio.get_running_loop()
    try:
        infos = await asyncio.wait_for(
            loop.getaddrinfo(name, None, family=socket.AF_INET, type=socket.SOCK_STREAM),
            timeout)
    except socket.gaierror:
        return []
    except (asyncio.TimeoutError, OSError):
        return None
    return sorted({info[4][0] for info in infos})


async def _zone_works(z: str, timeout: float) -> bool:
    hit = _probe.get(z)
    if hit and time.monotonic() - hit[0] < _PROBE_TTL:
        return hit[1]
    answer = await _resolve(f"test.{z}", timeout)
    ok = bool(answer) and "127.0.1.2" in answer
    _probe[z] = (time.monotonic(), ok)
    return ok


async def _lookup(host: str, z: str, timeout: float) -> list[str] | None:
    hit = _cache.get(host)
    if hit and time.monotonic() - hit[0] < _CACHE_TTL:
        return hit[1]
    answer = await _resolve(f"{host}.{z}", timeout)
    if answer is None:
        return None
    if any(a.startswith("127.255.255.") or a == "127.0.1.255" for a in answer):
        return None                                   # error code, not a listing
    codes = [a for a in answer if a in CODES]         # discard anything unexpected
    _cache[host] = (time.monotonic(), codes)
    return codes


async def check_urls(urls: list[str]) -> dict:
    """{"status": off|none|ok|unavailable, "source", "checked": [hosts],
        "listed": [{"host", "code", "category", "severity"}]}"""
    s = get_settings()
    hosts: list[str] = []
    for u in urls:
        h = host_of(u)
        if h and h not in hosts:
            hosts.append(h)
    base = {"source": "Spamhaus DBL", "checked": hosts[:MAX_HOSTS], "listed": []}
    if not s.spamhaus_enabled:
        return {**base, "status": "off", "checked": []}
    if not hosts:
        return {**base, "status": "none"}
    z, timeout = zone(), s.spamhaus_timeout_seconds
    if not await _zone_works(z, timeout):
        return {**base, "status": "unavailable"}
    answers = await asyncio.gather(*(_lookup(h, z, timeout) for h in base["checked"]))
    if any(a is None for a in answers):
        base["status"] = "unavailable" if all(a is None for a in answers) else "ok"
    else:
        base["status"] = "ok"
    for host, codes in zip(base["checked"], answers):
        for code in codes or []:
            category, severity = CODES[code]
            base["listed"].append({"host": host, "code": code, "category": category, "severity": severity})
    return base
