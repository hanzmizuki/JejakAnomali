"""Build every demo file and check each case against the real checker.

    python -m demo.make_demo            # (re)build files + verify
    python -m demo.make_demo --check    # verify only
    python -m demo.make_demo --live     # check AI + Spamhaus for real (internet, AI credits)

Writes into demo/files/: QR codes, chat screenshots, a phishing .eml and an
attack log. Prints a table of the verdict each case gets RIGHT NOW, and exits
1 if any case no longer gives the result the demo script promises.
Names, numbers and domains are made up; scam domains are fake on purpose.
"""
from __future__ import annotations

import sys
from contextlib import contextmanager
import textwrap
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import app
from backend.qr_parser import crc16_ccitt
from backend.security import RateLimiter

HERE = Path(__file__).resolve().parent
OUT = HERE / "files"
LEVEL_ORDER = ["safe", "caution", "likely", "scam"]

REAL_TNG_PACKET = (
    "https://cdn.tngdigital.com.my/s/oauth2/index.html#/moneypacket?p="
    "232df4a60da9728fb3f6abb0ce1d0d83f7a09a92351fd272699db1c1f9c95fb2c14aafff2c1e38"
    "f8f93ad8d845f236e607b82d8aa8b6f20acfddd7695a016bdef3030c00b22693934a12ca4d415e9bad&v=2"
)

# ---------------------------------------------------------------- cases
# (id, mode, input, expected level, what to say on stage)
MESSAGES = [
    ("M1", "Maybank: Akaun anda akan disekat dalam 24 jam. Sahkan identiti anda segera di "
           "http://maybank2u-secure.top/verify untuk elak akaun ditutup.", "scam",
     "Bank palsu: domain tiruan + desakan masa"),
    ("M2", "Ini Sarjan Azman, IPD Dang Wangi. Nama anda digunakan untuk buka akaun keldai. "
           "Pindahkan semua simpanan ke akaun selamat yang kami beri untuk disiasat. "
           "Jangan beritahu keluarga.", "likely",
     "Macau scam: 'akaun selamat' + rahsiakan"),
    ("M3", "Mak, ni nombor baru adik. Phone lama rosak. Boleh tolong transfer RM800 dulu? "
           "Urgent sangat. Jangan call dulu, adik tengah meeting.", "likely",
     "Nombor baru minta duit — tanpa sebarang link"),
    ("M4", "Hai! Kerja part-time dari rumah: like video YouTube, gaji RM80-RM300 sehari. "
           "Deposit RM50 untuk aktifkan akaun. Slot terhad hari ini sahaja!", "likely",
     "Task / job scam"),
    ("M5", "Salam, jemputan majlis perkahwinan kami. Sila buka kad digital: Kad_Jemputan.apk",
     "likely", "Kad kahwin .apk — curi SMS & TAC"),
    ("M6", "RM0 Maybank: Your TAC for fund transfer of RM150.00 to ALI BIN AHMAD is 482913. "
           "Do not share this TAC with anyone. If you did not request this, call 1-300-88-6688.",
     "safe", "SMS TAC SEBENAR — tiada amaran palsu"),
    ("M7", "LHDNM: Bayaran balik cukai pendapatan anda bagi tahun taksiran 2025 telah "
           "dikreditkan ke akaun bank anda. Terima kasih.", "safe",
     "Notis LHDN sebenar — tiada link, tiada permintaan"),
]
LINKS = [
    ("L1", "https://tng-h18.rewardh5.web.id/", "scam", "Money Packet TNG palsu (laman percuma .web.id)"),
    ("L2", REAL_TNG_PACKET, "safe", "Money Packet TNG SEBENAR (cdn.tngdigital.com.my)"),
    ("L3", "http://maybank2u-secure.web.app/login", "scam", "Nama bank pada hosting percuma"),
    ("L4", "https://www.maybank2u.com.my/home/m2u/common/login.do", "safe", "Laman Maybank2u sebenar"),
]


def emv(fields: list[tuple[str, str]]) -> str:
    body = "".join(f"{t}{len(v):02d}{v}" for t, v in fields) + "6304"
    return body + crc16_ccitt(body)


_DUITNOW = [
    ("00", "01"), ("01", "12"),
    ("26", "0014A000000615000101065884330212KEDAIMAKANALI"),
    ("52", "5812"), ("53", "458"), ("54", "12.50"), ("58", "MY"),
    ("59", "KEDAI MAKAN ALI"), ("60", "SHAH ALAM"),
]
DUITNOW_OK = emv(_DUITNOW)
# same QR, but someone pasted a sticker with another receiver over it: the
# name changed after the checksum was made → checksum no longer matches
_FAKE_NAME = "ZAKI TRADING SB"                      # same length (15) as the real name
assert len(_FAKE_NAME) == len("KEDAI MAKAN ALI")
DUITNOW_EDITED = DUITNOW_OK.replace("5915KEDAI MAKAN ALI", "5915" + _FAKE_NAME)
assert DUITNOW_EDITED != DUITNOW_OK

QRS = [
    ("Q1", "qr_fake_tng_packet.png", "https://tng-h18.rewardh5.web.id/", "scam",
     "QR 'Money Packet' palsu — sama kes sebenar yang dilaporkan"),
    ("Q2", "qr_real_tng_packet.png", REAL_TNG_PACKET, "safe", "QR Money Packet TNG sebenar"),
    ("Q3", "qr_duitnow_ok.png", DUITNOW_OK, "info", "QR DuitNow kedai — tunjuk nama penerima & jumlah"),
    ("Q4", "qr_duitnow_tampered.png", DUITNOW_EDITED, "likely",
     "QR DuitNow yang DIUBAH (pelekat ditampal) — checksum rosak"),
]
SHOTS = [
    ("S1", "shot_whatsapp_job.png", "WhatsApp", "+60 11-2345 8890", [
        ("Hai! Saya Aina dari agensi pengambilan.", False),
        ("Kerja part-time dari rumah: like video YouTube, gaji RM80-RM300 sehari. "
         "Deposit RM50 untuk aktifkan akaun. Slot terhad hari ini sahaja!", False),
     ], "likely", "Screenshot chat — teks dibaca dalam telefon (OCR)"),
    ("S2", "shot_sms_parcel.png", "Messages", "62033", [
        ("Pos Laju: Bungkusan anda tertahan di gudang kerana alamat tidak lengkap. "
         "Sila bayar caj RM2.80 di https://poslaju-my.top/track sebelum dipulangkan.", False),
     ], "likely", "Screenshot SMS kurier palsu"),
]

EML = """From: "Maybank2u" <alert@maybank2u.com.my>
Reply-To: maybank-support@secure-mail.top
Return-Path: <bounce@mailer-xyz.top>
To: pelanggan@example.com
Subject: Akaun anda telah disekat sementara
Authentication-Results: mx.example.com; spf=fail smtp.mailfrom=mailer-xyz.top; dkim=fail; dmarc=fail
Content-Type: text/plain; charset=utf-8

Pelanggan yang dihormati,

Akaun Maybank2u anda telah disekat sementara kerana aktiviti mencurigakan.
Sila sahkan identiti anda dalam masa 24 jam di http://maybank2u-verify.top/login
atau akaun anda akan ditutup.

Terima kasih,
Maybank2u
"""

LOG = """timestamp,user,action,source_ip,resource,status
2026-12-01 09:00:00,alice,login,10.0.0.5,webmail,success
2026-12-01 09:05:00,alice,email_read,10.0.0.5,INBOX,success
2026-12-01 09:10:00,bob,login,10.0.0.6,webmail,success
2026-12-01 09:20:00,alice,api_request,10.0.0.5,/x,success
2026-12-01 09:25:00,bob,api_request,10.0.0.6,/x,success
2026-12-01 02:14:00,jdoe,login,203.0.113.9,webmail,failed
2026-12-01 02:15:00,jdoe,login,203.0.113.9,webmail,failed
2026-12-01 02:16:00,jdoe,login,203.0.113.9,webmail,failed
2026-12-01 02:17:00,jdoe,login,203.0.113.9,webmail,failed
2026-12-01 02:18:00,jdoe,login,203.0.113.9,webmail,failed
2026-12-01 02:19:00,jdoe,login,203.0.113.9,webmail,failed
2026-12-01 02:20:00,jdoe,login,203.0.113.9,webmail,success
2026-12-01 02:22:00,jdoe,sudo,203.0.113.9,/bin/sh,success
"""


# ---------------------------------------------------------------- files
def make_qr(name: str, payload: str) -> None:
    import segno
    segno.make(payload, error="m").save(OUT / name, scale=10, border=4)


def make_chat(name: str, app_name: str, sender: str, bubbles, width: int = 720) -> None:
    from PIL import Image, ImageDraw, ImageFont
    fonts = Path("C:/Windows/Fonts")
    def font(file, size):
        try:
            return ImageFont.truetype(str(fonts / file), size)
        except OSError:
            return ImageFont.load_default()
    f_body, f_head, f_small = font("arial.ttf", 30), font("arialbd.ttf", 32), font("arial.ttf", 22)
    wa = app_name == "WhatsApp"
    lines_per = [textwrap.wrap(t, 34) for t, _ in bubbles]
    height = 170 + sum(len(l) * 40 + 80 for l in lines_per) + 40
    img = Image.new("RGB", (width, height), "#ECE5DD" if wa else "#FFFFFF")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 120], fill="#075E54" if wa else "#F2F2F7")
    d.ellipse([24, 30, 84, 90], fill="#B0BEC5")
    d.text((104, 28), sender, font=f_head, fill="#FFFFFF" if wa else "#111111")
    d.text((104, 70), app_name, font=f_small, fill="#D0E8E4" if wa else "#666666")
    y = 150
    for lines in lines_per:
        h = len(lines) * 40 + 50
        d.rounded_rectangle([24, y, width - 90, y + h], radius=18,
                            fill="#FFFFFF" if wa else "#E9E9EB")
        for i, line in enumerate(lines):
            d.text((48, y + 18 + i * 40), line, font=f_body, fill="#111111")
        d.text((width - 170, y + h - 32), "22:47", font=f_small, fill="#777777")
        y += h + 30
    img.save(OUT / name)


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for _, file, payload, *_ in QRS:
        make_qr(file, payload)
    for _, file, app_name, sender, bubbles, *_ in SHOTS:
        make_chat(file, app_name, sender, bubbles)
    (OUT / "email_maybank_palsu.eml").write_text(EML, encoding="utf-8", newline="\r\n")
    (OUT / "log_serangan_akaun.csv").write_text(LOG, encoding="utf-8")
    (OUT / "mesej_demo.txt").write_text(
        "\n\n".join(f"[{cid}] {why}\n{text}" for cid, text, _, why in MESSAGES)
        + "\n\n" + "\n\n".join(f"[{cid}] {why}\n{url}" for cid, url, _, why in LINKS) + "\n",
        encoding="utf-8")


# ---------------------------------------------------------------- verify
@contextmanager
def _demo_mode(rules_only: bool):
    """No rate limit for the run; with rules_only, AI and Spamhaus are off so
    the numbers are the same every time (both only ever ADD warnings)."""
    from backend.config import get_settings
    s = get_settings()
    saved = (RateLimiter.allow, s.llm_api_key, s.openai_api_key, s.spamhaus_enabled)
    RateLimiter.allow = lambda *a, **k: True
    if rules_only:
        s.llm_api_key, s.openai_api_key, s.spamhaus_enabled = "", "", False
    try:
        yield
    finally:
        RateLimiter.allow, s.llm_api_key, s.openai_api_key, s.spamhaus_enabled = saved


def verify() -> int:
    with _demo_mode(rules_only=True):
        return _verify(TestClient(app))


def _verify(c: TestClient) -> int:
    rows, bad = [], 0

    def record(cid, expected, got, score, note):
        nonlocal bad
        ok = got == expected if expected in ("safe", "info") else (
            got in LEVEL_ORDER and LEVEL_ORDER.index(got) >= LEVEL_ORDER.index(expected))
        bad += not ok
        rows.append((cid, expected, got, score, "ok" if ok else "BEZA!", note))

    for cid, text, exp, why in MESSAGES:
        r = c.post("/api/v1/check", json={"message": text, "lang": "ms"}).json()
        record(cid, exp, r["level"], r["overall_score"], why)
    for cid, url, exp, why in LINKS:
        r = c.post("/api/v1/check", json={"message": url, "lang": "ms"}).json()
        record(cid, exp, r["level"], r["overall_score"], why)
    for cid, _, payload, exp, why in QRS:
        r = c.post("/api/v1/qr", json={"payload": payload, "lang": "ms"}).json()
        score = r.get("check", {}).get("overall_score", "-")
        if r["kind"] == "payment":
            got = "likely" if not r["payment"]["crc_valid"] else "info"
            why += f" (penerima: {r['payment'].get('merchant_name')}, checksum {'OK' if r['payment']['crc_valid'] else 'ROSAK'})"
        else:
            got = r["level"]
        record(cid, exp, got, score, why)
    for cid, _, _, _, bubbles, exp, why in SHOTS:
        text = " ".join(t for t, _ in bubbles)          # what OCR should read
        r = c.post("/api/v1/check", json={"message": text, "lang": "ms"}).json()
        record(cid, exp, r["level"], r["overall_score"], why + " [teks penuh, tanpa OCR]")
    r = c.post("/api/v1/check/eml", files={"file": ("e.eml", EML.encode(), "message/rfc822")},
               data={"lang": "ms"}).json()
    record("E1", "scam", r["level"], r["overall_score"], "E-mel Maybank palsu: SPF/DKIM gagal, Reply-To lain")
    r = c.post("/api/v1/logs", json={"log_text": LOG}).json()
    rules = sorted({a["rule"] for a in r.get("anomalies", [])})
    rows.append(("P1", "anomali", ", ".join(rules) or "tiada", "-",
                 "ok" if "brute_force.takeover" in rules else "BEZA!", "Log: brute force → berjaya → sudo"))
    bad += "brute_force.takeover" not in rules

    print(f"{'id':4} {'jangka':8} {'dapat':8} {'skor':>4}  status  nota")
    for cid, exp, got, score, st, note in rows:
        print(f"{cid:4} {exp:8} {str(got):8} {str(score):>4}  {st:6}  {note}")
    print(f"\n{len(rows) - bad}/{len(rows)} case beri keputusan yang dijangka.")
    return 1 if bad else 0


# ---------------------------------------------------------------- live step
# A scam the rules still miss: the AI should lift it from safe to caution.
# And Spamhaus's own test domain, which the DBL always lists as spam.
# Not part of the automatic tests — real network, real AI credits.
AI_CASE = ("Rumah sewa RM800 sebulan dekat LRT. Deposit 1 bulan sahaja. Berminat? Perlu bank in "
           "deposit dulu sebelum viewing untuk tempah, lepas tu barulah boleh datang tengok rumah "
           "minggu depan.")


SPAMHAUS_CASE = "https://dbltest.com/"


def check_live() -> int:
    from backend.config import get_settings
    bad = 0
    if not get_settings().llm_enabled:
        print("AI: TIADA API key dalam .env — app guna rule sahaja.")
        bad += 1
    else:
        with _demo_mode(rules_only=True):
            off = TestClient(app).post("/api/v1/check", json={"message": AI_CASE, "lang": "ms"}).json()
        with _demo_mode(rules_only=False):
            on = TestClient(app).post("/api/v1/check", json={"message": AI_CASE, "lang": "ms"}).json()
        ai = on.get("ai") or {}
        print(f"A1   rule sahaja -> {off['level']} {off['overall_score']}")
        print(f"A1   rule + AI   -> {on['level']} {on['overall_score']}  "
              f"(AI: {ai.get('verdict', 'tiada jawapan')}, keyakinan {ai.get('confidence', '-')})")
        ok = off["level"] == "safe" and on["level"] != "safe"
        bad += not ok
        print("AI sedia untuk demo." if ok else
              "AI BEZA dari skrip: semak key / internet, atau rule kini sudah tangkap mesej ini "
              "(kalau begitu, tukar AI_CASE kepada scam lain yang rule masih terlepas).")
    with _demo_mode(rules_only=False):
        r = TestClient(app).post("/api/v1/check", json={"message": SPAMHAUS_CASE, "lang": "ms"}).json()
    rep = r.get("reputation") or {}
    listed = [f"{x['host']} ({x['category']})" for x in rep.get("listed", [])]
    print(f"H1   {SPAMHAUS_CASE} -> {r['level']} {r['overall_score']}  "
          f"(Spamhaus: {rep.get('status')}, disenaraikan: {', '.join(listed) or 'tiada'})")
    ok = rep.get("status") == "ok" and bool(listed)
    bad += not ok
    print("Spamhaus sedia untuk demo." if ok else
          "Spamhaus tidak dapat disemak: tiada internet, atau DNS rangkaian ini guna resolver awam "
          "(8.8.8.8 / 1.1.1.1) yang Spamhaus sekat. Cuba rangkaian lain / hotspot telefon.")
    return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--live" in sys.argv or "--ai" in sys.argv:
        raise SystemExit(check_live())
    if "--check" not in sys.argv:
        build()
        print(f"Fail demo ditulis ke {OUT}\n")
    raise SystemExit(verify())
