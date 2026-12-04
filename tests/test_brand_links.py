"""Fake e-wallet / bank links hidden behind short brand names, Money Packet
(angpow) phishing, and free website hosting — plus the real links that must
stay safe."""
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.security import RateLimiter

client = TestClient(app)

REAL_TNG_PACKET = (
    "https://cdn.tngdigital.com.my/s/oauth2/index.html#/moneypacket?p="
    "232df4a60da9728fb3f6abb0ce1d0d83f7a09a92351fd272699db1c1f9c95fb2c14aafff2c1e38"
    "f8f93ad8d845f236e607b82d8aa8b6f20acfddd7695a016bdef3030c00b22693934a12ca4d415e9bad&v=2"
)


@pytest.fixture(autouse=True)
def _no_rate_limit(monkeypatch):
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)


def check(text):
    r = client.post("/api/v1/check", json={"message": text, "lang": "ms"})
    assert r.status_code == 200
    return r.json()


def qr(payload):
    r = client.post("/api/v1/qr", json={"payload": payload, "lang": "ms"})
    assert r.status_code == 200
    return r.json()


def rules_of(result):
    return {x["rule"] for x in result["reasons"]}


# ---- fakes are caught ----
def test_fake_tng_money_packet_qr_is_scam():
    """The real-world case: a 'Touch 'n Go Money Packet' QR pointing to a
    free .web.id site."""
    r = qr("https://tng-h18.rewardh5.web.id/")
    res = r["check"]
    assert res["level"] == "scam"
    assert "links.free_hosting" in rules_of(res)


@pytest.mark.parametrize("url", [
    "https://tng-angpow.top/claim",
    "https://touchngo-reward.xyz/",
    "http://maybank2u-secure.web.app/login",
    "https://m2u-verify.pages.dev/",
])
def test_brand_on_throwaway_host_is_scam(url):
    assert check(url)["level"] == "scam"


def test_money_packet_path_off_official_site():
    res = check("Nih sedikit rezeki https://rewards-my.com/moneypacket?id=99")
    assert "spoofing.fake_money_packet" in rules_of(res)
    assert res["level"] == "scam"


def test_short_brand_alias_detected():
    res = check("Sila log masuk di https://rhb-update.com/")
    assert res["level"] in ("likely", "scam")


# ---- real links stay safe ----
@pytest.mark.parametrize("url", [
    REAL_TNG_PACKET,
    "https://www.tngdigital.com.my/",
    "https://www.maybank2u.com.my/home/m2u/common/login.do",
    "https://www.rhbgroup.com/",
    "https://www.hunting-gear.com/sale",       # contains 'tng' inside a word only
])
def test_official_links_not_flagged(url):
    res = check(url)
    assert res["level"] == "safe", (url, res["reasons"])


def test_real_tng_packet_via_qr_is_safe():
    assert qr(REAL_TNG_PACKET)["check"]["level"] == "safe"


# The checker page's "Link" mode posts the bare link to /api/v1/check.
@pytest.mark.parametrize("link", [
    "https://tng-h18.rewardh5.web.id/",
    "https://tng-h18.rewardh5.web.id",
    "tng-h18.rewardh5.web.id",
    "http://tng-h18.rewardh5.web.id/claim?id=1",
])
def test_fake_tng_link_mode_is_scam(link):
    res = check(link)
    assert res["level"] == "scam", (link, res["reasons"])
