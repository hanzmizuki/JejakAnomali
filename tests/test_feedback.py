"""'Keputusan salah?' reports: consent required, personal data stripped
before saving, server re-scores the message itself."""
import json

import pytest
from fastapi.testclient import TestClient

from backend.api import routes_feedback
from backend.api.routes_feedback import redact
from backend.config import get_settings
from backend.main import app
from backend.security import RateLimiter

client = TestClient(app)


@pytest.fixture(autouse=True)
def _tmp_store(tmp_path, monkeypatch):
    monkeypatch.setattr(RateLimiter, "allow", lambda *a, **k: True)
    monkeypatch.setattr(get_settings(), "feedback_dir", str(tmp_path))
    yield tmp_path


def _saved(tmp):
    f = tmp / "feedback.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []


def test_needs_consent(_tmp_store):
    r = client.post("/api/v1/feedback", json={"message": "hai", "expected": "scam"})
    assert r.status_code == 422
    assert _saved(_tmp_store) == []


def test_rejects_bad_label(_tmp_store):
    r = client.post("/api/v1/feedback", json={"message": "hai", "expected": "maybe", "consent": True})
    assert r.status_code == 422


def test_saves_redacted_case_in_dataset_format(_tmp_store):
    msg = ("Ali, call 012-345 6789 atau 03-2178 8888, emel ali@gmail.com, IC 900101-14-5678, "
           "akaun 1234 5678 9012, TAC 482913. Klik https://tng-x.web.id/claim?p=SECRET#tok")
    r = client.post("/api/v1/feedback", json={"message": msg, "expected": "scam", "consent": True, "lang": "ms"})
    assert r.status_code == 200
    [rec] = _saved(_tmp_store)
    text = rec["text"]
    for leaked in ("012-345", "2178", "ali@gmail", "900101", "5678 9012", "482913", "SECRET", "tok"):
        assert leaked not in text, leaked
    assert "https://tng-x.web.id/claim" in text        # the link host/path is kept
    assert rec["label"] == "scam" and rec["category"] == "feedback"
    assert rec["got_level"] in routes_feedback.LEVELS
    assert set(rec) >= {"id", "label", "text", "lang"}  # loadable by tools/evaluate.py


def test_amounts_and_dates_survive_redaction():
    out = redact("Bayar RM2.50 sebelum 03/12/2026 jam 14:22")
    assert "RM2.50" in out and "03/12/2026" in out and "14:22" in out
