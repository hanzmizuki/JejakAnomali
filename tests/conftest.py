"""Tests never touch the network: no AI key and no Spamhaus DNS by default.
Tests that need either turn it on themselves with a fake (see
test_ai_check.py and test_spamhaus.py)."""
import pytest

from backend.config import get_settings


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "llm_api_key", "")
    monkeypatch.setattr(s, "openai_api_key", "")
    monkeypatch.setattr(s, "spamhaus_enabled", False)
    monkeypatch.setattr(s, "dify_api_key", "")
