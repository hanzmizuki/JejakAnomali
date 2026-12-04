"""QR payload parser. The browser decodes the QR image (jsQR) and sends only
the decoded text here; images never reach the server.

Payment QRs in Malaysia (DuitNow QR) follow the EMVCo Merchant-Presented
QR spec: a flat string of TLV fields (2-digit tag, 2-digit length, value)
ending in a CRC-16 checksum (tag 63). We parse it to show *who* the money
would go to, whether an amount is preset, and whether the checksum is
valid — a broken checksum means the code was edited after it was made."""
from __future__ import annotations

import re

_URL_RE = re.compile(r"^(?:https?://|www\.)\S+$|^[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/\S*)?$", re.I)

# Tags we surface (EMVCo MPM). 26–51 are merchant-account templates.
_NAMES = {
    "00": "payload_format",
    "01": "initiation",       # 11 = static (reusable), 12 = dynamic (one-off)
    "52": "merchant_category",
    "53": "currency",         # ISO 4217 numeric; 458 = MYR
    "54": "amount",
    "58": "country",
    "59": "merchant_name",
    "60": "merchant_city",
    "62": "additional",
    "63": "crc",
}
_ADDITIONAL = {"01": "bill_number", "02": "mobile", "03": "store", "05": "reference",
               "07": "terminal", "08": "purpose"}
_CURRENCY = {"458": "MYR", "702": "SGD", "360": "IDR", "764": "THB", "156": "CNY", "840": "USD"}


class QRParseError(ValueError):
    pass


def parse_tlv(data: str) -> list[tuple[str, str]]:
    """Split an EMVCo TLV string into (tag, value) pairs. Raises on malformed input."""
    out: list[tuple[str, str]] = []
    i = 0
    while i < len(data):
        if i + 4 > len(data):
            raise QRParseError("truncated TLV header")
        tag, ln = data[i:i + 2], data[i + 2:i + 4]
        if not (tag.isdigit() and ln.isdigit()):
            raise QRParseError(f"bad TLV at {i}")
        n = int(ln)
        val = data[i + 4:i + 4 + n]
        if len(val) != n:
            raise QRParseError("truncated TLV value")
        out.append((tag, val))
        i += 4 + n
    return out


def crc16_ccitt(data: str) -> str:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) as 4 upper-case hex digits."""
    crc = 0xFFFF
    for b in data.encode("utf-8"):
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def parse_emv(payload: str) -> dict:
    fields = parse_tlv(payload)
    tags = dict(fields)
    if tags.get("00") != "01":
        raise QRParseError("not an EMVCo payload")

    info: dict = {}
    for tag, val in fields:
        if tag in _NAMES and tag not in ("62", "63"):
            info[_NAMES[tag]] = val

    # merchant account templates (26–51): keep the scheme id (sub-tag 00)
    schemes = []
    for tag, val in fields:
        if tag.isdigit() and 26 <= int(tag) <= 51:
            try:
                sub = dict(parse_tlv(val))
            except QRParseError:
                sub = {}
            schemes.append(sub.get("00", ""))
    info["schemes"] = schemes
    joined = " ".join(schemes).upper()
    info["is_duitnow"] = any(k in joined for k in ("DUITNOW", "PAYNET", "A000000615"))

    if "62" in tags:
        try:
            info["additional"] = {
                _ADDITIONAL.get(t, t): v for t, v in parse_tlv(tags["62"])
            }
        except QRParseError:
            info["additional"] = {}

    # checksum: computed over everything up to and including "6304"
    crc_given = tags.get("63", "")
    idx = payload.rfind("6304")
    crc_calc = crc16_ccitt(payload[: idx + 4]) if idx != -1 else ""
    info["crc_valid"] = bool(crc_given) and crc_given.upper() == crc_calc
    info["static"] = info.get("initiation") == "11"
    info["currency_code"] = _CURRENCY.get(info.get("currency", ""), info.get("currency", ""))
    return info


def classify(payload: str) -> str:
    p = payload.strip()
    if p.startswith("000201"):
        return "payment"
    if _URL_RE.match(p):
        return "url"
    return "text"


def payment_warnings(info: dict, lang: str) -> list[dict]:
    """Plain-language notes about a payment QR. severity: high | medium | info."""
    ms = lang == "ms"
    w: list[dict] = []
    if not info.get("crc_valid"):
        w.append({"severity": "high", "text": (
            "Kod QR ini rosak atau telah diubah (checksum tidak sah). Jangan bayar."
            if ms else "This QR is corrupted or was edited (invalid checksum). Do not pay.")})
    name = info.get("merchant_name") or ("(tiada nama)" if ms else "(no name)")
    w.append({"severity": "medium", "text": (
        f"Wang akan dihantar kepada: {name}. Pastikan nama ini betul sebelum bayar."
        if ms else f"Money will go to: {name}. Make sure this name is right before paying.")})
    if info.get("amount"):
        cur = info.get("currency_code") or ""
        w.append({"severity": "medium", "text": (
            f"Jumlah sudah ditetapkan: {cur} {info['amount']}."
            if ms else f"The amount is preset: {cur} {info['amount']}.")})
    if info.get("currency_code") and info["currency_code"] != "MYR":
        w.append({"severity": "medium", "text": (
            f"Mata wang bukan Ringgit ({info['currency_code']}) — luar biasa untuk QR tempatan."
            if ms else f"Currency is not Ringgit ({info['currency_code']}) — unusual for a local QR.")})
    w.append({"severity": "info", "text": (
        "Imbas QR untuk BAYAR menghantar wang KELUAR. Anda tidak boleh 'terima' bayaran "
        "atau refund dengan mengimbas QR orang lain."
        if ms else "Scanning a QR to PAY sends money OUT. You can never 'receive' a payment "
        "or refund by scanning someone else's QR.")})
    return w
