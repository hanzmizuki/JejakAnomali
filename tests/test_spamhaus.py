"""Spamhaus DBL lookup with a fake DNS: listed codes become findings with
floors, error answers never count as listed or clean, IPs are skipped."""
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import app
from backend.reputation import spamhaus
from backend.security import RateLimiter

client = TestClient(app)
ZONE = "dbl.spamhaus.org"


@pytest.fixture
def dns(monkeypatch):
    """Fake resolver: answers[name] -> list of A records, None = failure."""
    monkeypatch.setattr(get_settings(), "spamhaus_enabled", True)
    monkeypatch.setattr(get_settings(), "spamhaus_dqs_key", "")
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)
    spamhaus._cache.clear()
    spamhaus._probe.clear()
    answers = {f"test.{ZONE}": ["127.0.1.2"]}
    asked: list[str] = []

    async def _fake(name, timeout):
        asked.append(name)
        return answers.get(name, [])

    monkeypatch.setattr(spamhaus, "_resolve", _fake)
    yield answers, asked
    spamhaus._cache.clear()
    spamhaus._probe.clear()


def check(message):
    r = client.post("/api/v1/check", json={"message": message, "lang": "ms"})
    assert r.status_code == 200
    return r.json()


def test_host_of():
    assert spamhaus.host_of("https://Login.Example.COM/x?y=1") == "login.example.com"
    assert spamhaus.host_of("http://203.0.113.9/pay") is None          # DBL forbids IPs
    assert spamhaus.host_of("https://user@evil.example:8443/") is None  # odd form: skip, rules handle it
    assert spamhaus.host_of("localhost") is None


def test_phishing_listing_sets_scam_floor(dns):
    answers, _ = dns
    answers[f"login-secure.example.{ZONE}"] = ["127.0.1.4"]
    res = check("Sila log masuk di https://login-secure.example/akaun")
    assert res["reputation"]["status"] == "ok"
    assert res["reputation"]["listed"][0]["category"] == "phish"
    assert res["level"] == "scam" and res["overall_score"] >= 80
    assert any(r["rule"] == "links.spamhaus_phish" for r in res["reasons"])


def test_spam_listing_is_at_least_likely(dns):
    answers, _ = dns
    answers[f"promo.example.{ZONE}"] = ["127.0.1.2"]
    res = check("Tengok ni https://promo.example/")
    assert res["level"] in ("likely", "scam")


def test_abused_legit_only_nudges(dns):
    answers, _ = dns
    answers[f"hacked-blog.example.{ZONE}"] = ["127.0.1.102"]
    res = check("Baca artikel ni https://hacked-blog.example/post")
    assert res["level"] == "caution"


def test_not_listed_changes_nothing(dns):
    res = check("Jumpa esok di https://kedai.example/menu")
    assert res["reputation"]["status"] == "ok" and res["reputation"]["listed"] == []
    assert res["level"] == "safe"


def test_error_code_is_not_a_listing(dns):
    # .254 = query came through a public resolver: neither listed nor clean
    answers, _ = dns
    answers[f"kedai.example.{ZONE}"] = ["127.255.255.254"]
    res = check("Jumpa esok di https://kedai.example/menu")
    assert res["reputation"]["listed"] == [] and res["reputation"]["status"] == "unavailable"
    assert res["level"] == "safe"


def test_broken_probe_means_unavailable(dns):
    answers, asked = dns
    answers[f"test.{ZONE}"] = None
    answers[f"evil.example.{ZONE}"] = ["127.0.1.4"]   # must NOT be trusted
    res = check("Klik https://evil.example/")
    assert res["reputation"]["status"] == "unavailable" and res["reputation"]["listed"] == []
    assert f"evil.example.{ZONE}" not in asked


def test_no_link_no_lookup(dns):
    _, asked = dns
    res = check("Jom makan tengah hari esok?")
    assert res["reputation"]["status"] == "none" and asked == []


def test_answers_are_cached(dns):
    _, asked = dns
    check("Lihat https://kedai.example/")
    check("Lihat https://kedai.example/lagi")
    assert asked.count(f"kedai.example.{ZONE}") == 1


def test_dqs_key_changes_zone(monkeypatch):
    monkeypatch.setattr(get_settings(), "spamhaus_dqs_key", "abc123")
    assert spamhaus.zone() == "abc123.dbl.dq.spamhaus.net"


def test_off_by_default_in_tests(monkeypatch):
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)
    res = check("Lihat https://kedai.example/")
    assert res["reputation"]["status"] == "off"
