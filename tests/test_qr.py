"""QR payload parsing (EMVCo / DuitNow) and the /api/v1/qr endpoint."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app
from backend.qr_parser import classify, crc16_ccitt, parse_emv, parse_tlv

client = TestClient(app)


def tlv(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def make_payload(name="KEDAI RUNCIT ALI", city="SHAH ALAM", amount=None, dynamic=False) -> str:
    body = (
        tlv("00", "01")
        + tlv("01", "12" if dynamic else "11")
        + tlv("26", tlv("00", "A0000006150001") + tlv("01", "890000123456"))
        + tlv("52", "5411")
        + tlv("53", "458")
        + (tlv("54", amount) if amount else "")
        + tlv("58", "MY")
        + tlv("59", name)
        + tlv("60", city)
        + "6304"
    )
    return body + crc16_ccitt(body)


def test_crc_known_vector():
    # CRC-16/CCITT-FALSE check value for "123456789"
    assert crc16_ccitt("123456789") == "29B1"


def test_parse_valid_duitnow():
    info = parse_emv(make_payload(amount="25.00", dynamic=True))
    assert info["merchant_name"] == "KEDAI RUNCIT ALI"
    assert info["merchant_city"] == "SHAH ALAM"
    assert info["amount"] == "25.00"
    assert info["currency_code"] == "MYR"
    assert info["crc_valid"] is True
    assert info["is_duitnow"] is True
    assert info["static"] is False


def test_tampered_name_breaks_crc():
    good = make_payload()
    bad = good.replace("KEDAI RUNCIT ALI", "KEDAI RUNCIT AL1")
    assert parse_emv(bad)["crc_valid"] is False


def test_tlv_rejects_truncated():
    import pytest
    from backend.qr_parser import QRParseError
    with pytest.raises(QRParseError):
        parse_tlv("0002")


def test_classify():
    assert classify(make_payload()) == "payment"
    assert classify("https://maybank2u-verify.top/login") == "url"
    assert classify("Hello there") == "text"


def test_api_payment_qr():
    r = client.post("/api/v1/qr", json={"payload": make_payload(), "lang": "ms"})
    body = r.json()
    assert r.status_code == 200
    assert body["kind"] == "payment"
    assert body["payment"]["merchant_name"] == "KEDAI RUNCIT ALI"
    assert any("KEDAI RUNCIT ALI" in w["text"] for w in body["warnings"])
    assert body["level"] == "info"


def test_api_tampered_qr_is_flagged():
    bad = make_payload().replace("SHAH ALAM", "SHAH ALAN")
    body = client.post("/api/v1/qr", json={"payload": bad, "lang": "en"}).json()
    assert body["level"] == "likely"
    assert any(w["severity"] == "high" for w in body["warnings"])


def test_api_url_qr_runs_checker():
    body = client.post("/api/v1/qr", json={"payload": "http://maybank2u-verify.top/login",
                                           "lang": "ms"}).json()
    assert body["kind"] == "url"
    assert body["level"] in ("likely", "scam")


def test_api_qr_empty_and_too_long():
    assert client.post("/api/v1/qr", json={"payload": " "}).status_code == 422
    assert client.post("/api/v1/qr", json={"payload": "x" * 5000}).status_code == 413
