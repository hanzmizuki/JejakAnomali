"""AI check through a Dify workflow (fake Dify server, no network)."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.explain import ai_check
from backend.main import app
from backend.security import RateLimiter

client = TestClient(app)
RENTAL = "Rumah sewa RM800 dekat LRT. Perlu bank in deposit dulu sebelum viewing untuk tempah."
ANSWER = json.dumps({"verdict": "scam", "confidence": 0.9,
                     "explanation": "Minta deposit sebelum lihat rumah.", "red_flags": ["Deposit dulu"]})


@pytest.fixture
def dify(monkeypatch):
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)
    monkeypatch.setattr(get_settings(), "dify_api_key", "app-test-not-real")
    seen = {"requests": [], "reply": {"data": {"status": "succeeded", "outputs": {"result": ANSWER}}},
            "code": 200}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["requests"].append(request)
        return httpx.Response(seen["code"], json=seen["reply"])

    real = httpx.AsyncClient
    monkeypatch.setattr(ai_check.httpx, "AsyncClient",
                        lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    yield seen
    monkeypatch.setattr(ai_check.httpx, "AsyncClient", real)


def check(msg):
    r = client.post("/api/v1/check", json={"message": msg, "lang": "ms"})
    assert r.status_code == 200
    return r.json()


def test_dify_key_alone_turns_ai_on(dify):
    assert get_settings().llm_enabled


def test_dify_answer_raises_verdict(dify):
    res = check(RENTAL)
    assert res["level"] == "caution" and res["ai"]["raised"] and res["ai"]["model"] == "dify"
    req = dify["requests"][0]
    assert req.url.path.endswith("/workflows/run")
    assert req.headers["authorization"] == "Bearer app-test-not-real"
    body = json.loads(req.content)
    assert body["response_mode"] == "blocking"
    assert set(body["inputs"]) == {"system_prompt", "message"}
    assert "<untrusted>" in body["inputs"]["message"]


def test_personal_data_redacted_before_dify(dify):
    check(RENTAL + " Call 012-3456789, akaun 1234567890123")
    sent = json.loads(dify["requests"][0].content)["inputs"]["message"]
    assert "012-3456789" not in sent and "1234567890123" not in sent


@pytest.mark.parametrize("reply,code", [
    ({"data": {"status": "failed", "error": "boom"}}, 200),
    ({"data": {"status": "succeeded", "outputs": {}}}, 200),
    ({"message": "invalid key"}, 401),
])
def test_dify_failure_keeps_rules_result(dify, reply, code):
    dify["reply"], dify["code"] = reply, code
    res = check(RENTAL)
    assert res["level"] == "safe" and "ai" not in res
