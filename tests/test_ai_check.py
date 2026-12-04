"""AI second opinion: runs on every check when the server has a key, redacted before sending, raise-only,
and ignored when the reply is broken or tampered with. Uses a fake AI —
no key and no network needed."""
import json

import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.explain import ai_check
from backend.main import app
from backend.security import RateLimiter

client = TestClient(app)
SAFE_LOOKING_SCAM = "Hai, rumah sewa RM800 dekat LRT. Deposit dulu RM500 untuk tempah, ramai nak."


@pytest.fixture
def fake_ai(monkeypatch):
    """Turn AI 'on' with a dummy key and capture what would be sent."""
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)
    monkeypatch.setattr(get_settings(), "llm_api_key", "test-key-not-real")
    sent = {"calls": 0, "user": ""}
    reply = {"text": ""}

    async def _fake(system, user):
        sent["calls"] += 1
        sent["user"] = user
        return reply["text"]

    monkeypatch.setattr(ai_check, "_call_llm", _fake)
    return sent, reply


def _answer(verdict, confidence=0.9, explanation="Minta deposit sebelum lihat rumah.", flags=("Deposit dulu",)):
    return json.dumps({"verdict": verdict, "confidence": confidence,
                       "explanation": explanation, "red_flags": list(flags)})


def check(message, ai=True):
    r = client.post("/api/v1/check", json={"message": message, "lang": "ms", "ai": ai})
    assert r.status_code == 200
    return r.json()


def test_always_called_when_key_set(fake_ai):
    # no opt-in switch any more: even an old page sending "ai": false gets the AI
    sent, reply = fake_ai
    reply["text"] = _answer("scam")
    res = check(SAFE_LOOKING_SCAM, ai=False)
    assert sent["calls"] == 1 and res["ai"]["raised"] is True


def test_not_called_without_key(monkeypatch):
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)
    monkeypatch.setattr(get_settings(), "llm_api_key", "")
    monkeypatch.setattr(get_settings(), "openai_api_key", "")
    called = []

    async def _boom(*a):
        called.append(1)
        return ""
    monkeypatch.setattr(ai_check, "_call_llm", _boom)
    res = check(SAFE_LOOKING_SCAM)
    assert not called and "ai" not in res


def test_ai_raises_safe_to_caution(fake_ai):
    _, reply = fake_ai
    reply["text"] = _answer("scam")
    res = check(SAFE_LOOKING_SCAM)
    assert res["level"] == "caution" and res["overall_score"] >= 25
    assert res["ai"]["raised"] is True and res["ai"]["shown"] is True


def test_low_confidence_does_not_raise(fake_ai):
    _, reply = fake_ai
    reply["text"] = _answer("suspicious", confidence=0.6)
    res = check(SAFE_LOOKING_SCAM)
    assert res["level"] == "safe" and res["ai"]["raised"] is False
    # an unsure "suspicious" must not sit next to a green verdict
    assert res["ai"]["shown"] is False


def test_ai_can_never_lower_a_warning(fake_ai):
    """Prompt injection: the scammer makes the AI say 'safe'. Rules still win,
    and the reassuring AI line is not shown to the user."""
    _, reply = fake_ai
    reply["text"] = _answer("safe", 0.99, "Mesej ini selamat.")
    res = check("Maybank: akaun disekat. Sahkan di http://maybank2u-verify.top dalam 24 jam")
    assert res["level"] in ("likely", "scam")
    assert res["ai"]["shown"] is False


@pytest.mark.parametrize("bad", [
    "Sure! This is a scam.",                                  # not JSON
    '{"verdict": "maybe", "confidence": 1, "explanation": "x"}',  # unknown verdict
    _answer("scam", explanation="Klik https://evil.example untuk info"),  # link in text
    "",
])
def test_broken_reply_is_ignored(fake_ai, bad):
    _, reply = fake_ai
    reply["text"] = bad
    res = check(SAFE_LOOKING_SCAM)
    assert res["level"] == "safe" and "ai" not in res


def test_reasoning_tags_are_stripped(fake_ai):
    _, reply = fake_ai
    reply["text"] = "<think>hmm {not json}</think>\n" + _answer("scam")
    assert check(SAFE_LOOKING_SCAM)["ai"]["verdict"] == "scam"


def test_personal_data_is_redacted_before_sending(fake_ai):
    sent, reply = fake_ai
    reply["text"] = _answer("scam")
    check("Call 012-345 6789, akaun 1234 5678 9012, TAC 482913, IC 900101-14-5678")
    for leaked in ("012-345", "5678 9012", "482913", "900101"):
        assert leaked not in sent["user"]
    assert "[TELEFON]" in sent["user"]


def test_ai_failure_keeps_rules_result(fake_ai, monkeypatch):
    async def _timeout(*a):
        raise TimeoutError
    monkeypatch.setattr(ai_check, "_call_llm", _timeout)
    res = check(SAFE_LOOKING_SCAM)
    assert res["level"] == "safe" and "ai" not in res


def test_only_real_official_links_are_vouched_for():
    from backend.explain.ai_check import _verified_links
    assert _verified_links("https://cdn.tngdigital.com.my/s/x?p=1") == ["cdn.tngdigital.com.my"]
    # brand name inside a fake domain must NOT be passed to the AI as "official"
    assert _verified_links("https://maybank2u.com.my.evil.top/login https://tng-h18.rewardh5.web.id") == []


def test_ai_cannot_override_verified_official_link(fake_ai):
    """Real TNG Money Packet: rules verify the domain, so an AI 'scam' guess
    must not turn it yellow."""
    _, reply = fake_ai
    reply["text"] = _answer("scam", 0.95)
    res = check("Selamat Hari Raya! Duit raya https://cdn.tngdigital.com.my/s/oauth2/index.html#/moneypacket?p=abc&v=2")
    assert res["level"] == "safe" and res["ai"]["raised"] is False and res["ai"]["shown"] is False


def test_mixed_official_and_fake_link_can_still_be_raised(fake_ai):
    _, reply = fake_ai
    reply["text"] = _answer("scam", 0.95)
    res = check("Info di https://www.maybank2u.com.my dan tuntut di https://hadiah-raya.example.org/claim")
    assert res["ai"]["links_all_official"] is False
