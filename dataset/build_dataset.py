"""Build the JejakAnomali scam dataset.

Sources / grounding:
- MyCERT incident notes and NSRC reporting on the WhatsApp OTP-takeover
  ("kod tersilap hantar") script and Macau-scam call scripts.
- Published researcher analyses of Touch 'n Go eWallet QR phishing kits
  (lookalike domains like bantuan.tng-my.online, tngmoney.cc).
- News coverage of fake-summons QR stickers on windshields (MBJB/MBSP),
  DuitNow QR overlay stickers, and typo-domain bank SMS (e.g. mayban.com).
- Mule-account recruitment scripts documented by PDRM CCID / NSRC.

Case format matches tests/corpus/malaysia.jsonl so the eval harness can
consume it directly:
  {"id", "label": scam|safe, "category", "lang", "channel", "text",
   "source": short provenance note}

The chat corpus stores a full conversation in "text" (sender-prefixed
lines) because chat scams are multi-turn: the ask appears 2-3 turns in.
Run: python dataset/build_dataset.py
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).parent

# ---------------------------------------------------------------------------
# 1. CHAT SCAMS — multi-turn conversations, sender-prefixed
# ---------------------------------------------------------------------------

CHATS: list[dict] = [
    # --- WhatsApp OTP / account takeover ("kod tersilap hantar") ---
    {
        "id": "chat-otp-01", "label": "scam", "category": "otp_takeover",
        "lang": "ms", "channel": "whatsapp",
        "source": "MyCERT/CCID: classic WA takeover script",
        "text": (
            "[Mak] Mak nak tanya sikit\n"
            "[Mak] Ada satu nombor hantar kod kat mak, mak tersilap hantar dekat korang ke?\n"
            "[Anak] Takde apa pun mak\n"
            "[Mak] Ala kod 6 digit tu, mak nak guna untuk login. Hantar balik kat mak boleh? 448221\n"
            "[Anak] .\n"
            "[Mak] Cepap sikit mak tengah tengok baju"
        ),
    },
    {
        "id": "chat-otp-02", "label": "scam", "category": "otp_takeover",
        "lang": "en", "channel": "whatsapp",
        "source": "WA takeover, EN variant; hijacked-contact framing",
        "text": (
            "[Uncle] Hi dear, I received a 6-digit code by mistake, did you get anything?\n"
            "[You] No uncle, nothing here\n"
            "[Uncle] Can you read it out to me? I need it to verify my account, mine didn't arrive\n"
            "[You] ?\n"
            "[Uncle] It should be in your SMS. Please send it quickly, my account is locked"
        ),
    },
    {
        "id": "chat-otp-03", "label": "scam", "category": "otp_takeover",
        "lang": "ms", "channel": "whatsapp",
        "source": "reverse variant: scammer asks victim to 'return' the code",
        "text": (
            "[Kawan] Weh sorry salah hantar kod dekat you tadi\n"
            "[Kawan] Yang 6 digit tu. Boleh you hantar balik kat saya? Saya tengah register aplikasi bank\n"
            "[Kawan] Jangan bagi orang lain tau kod tu eh, saya je"
        ),
    },
    # --- Salah-hantar money + ask to "return" via unknown account ---
    {
        "id": "chat-return-01", "label": "scam", "category": "fake_transfer_return",
        "lang": "ms", "channel": "whatsapp",
        "source": "CCID: fake receipt + ask victim to return to mule account",
        "text": (
            "[Unknown] Maaf gang, saya tersilap hantar RM400 dekat number awak tadi.\n"
            "[Unknown] Boleh awak pulangkan balik kat akaun ini? 162844105294 Maybank.\n"
            "[Unknown] Saya hantar resit dulu ya. [Resit dipaporkan]\n"
            "[Unknown] Tolong la saya ni duit anak-anak saya"
        ),
    },
    # --- Mule account recruitment ---
    {
        "id": "chat-mule-01", "label": "scam", "category": "mule_recruitment",
        "lang": "ms", "channel": "whatsapp",
        "source": "PDRM CCID mule recruitment scripts",
        "text": (
            "[Recruiter] Assalamualaikum. Kerja mudah: guna akaun bank awak terima duit pelanggan kami, kemudian transfer ke akaun kami.\n"
            "[Recruiter] Komisen 10% setiap transaksi. Boleh dapat RM500-RM1500 seminggu.\n"
            "[Recruiter] Kad pengenalan awak saja perlu untuk daftar. Menarik?"
        ),
    },
    {
        "id": "chat-mule-02", "label": "scam", "category": "mule_recruitment",
        "lang": "en", "channel": "telegram",
        "source": "EN mule recruitment: 'payment agent' framing",
        "text": (
            "[HR Admin] Earn RM800 weekly as our payment agent. We route customer payments through your bank account, you forward 90% to us and keep 10% commission.\n"
            "[HR Admin] Just need your IC photo and online banking login for verification. Serious applicants only."
        ),
    },
    # --- Investment / task grooming (full arc) ---
    {
        "id": "chat-invest-01", "label": "scam", "category": "investment_grooming",
        "lang": "ms", "channel": "whatsapp",
        "source": "NSRC: pig-butchering investment grooming arc (condensed)",
        "text": (
            "[Sarah] Hi! Encik kenal saya Sarah dari kumpulan pelaburan? Kami bagi return 15% setiap bulan dengan modal minimum RM500.\n"
            "[You] Macam mana boleh? \n"
            "[Sarah] Kami ada platform AI trade emas. Minggu lepas member saya keluar untung RM3,200 dari RM1,000.\n"
            "[Sarah] Saya tolong awak daftar, deposit ke akaun Maybank 1-6-2-8-3-1-1-0-5-2-9-4 nama AMIRUL BIN KASSIM.\n"
            "[Sarah] Bila nak untung besar kena naik VIP package RM5,000, itu je."
        ),
    },
    {
        "id": "chat-invest-02", "label": "scam", "category": "investment_grooming",
        "lang": "ms", "channel": "whatsapp",
        "source": "task-scam arc: withdraw blocked until 'tax' paid",
        "text": (
            "[Admin] Tahniah! Untung task hari ini RM1,850. Nak withdraw?\n"
            "[You] Ya boleh?\n"
            "[Admin] Sistem kata akaun awak freeze sebab tak bayar cukai platform 15%.\n"
            "[Admin] Kena bank-in RM2,000 dulu untuk release semua duit awak RM8,400. Lepas tu boleh keluar terus.\n"
            "[Admin] Peluang free task esok terhad, jangan bagitau member-member dulu, nanti pool penuh."
        ),
    },
    # --- Marketplace fake buyer (Mudah.my / Carousell / FB) ---
    {
        "id": "chat-market-01", "label": "scam", "category": "marketplace_buyer",
        "lang": "ms", "channel": "whatsapp",
        "source": "PDRM: fake buyer sends fake 'Sila semak penerima' link",
        "text": (
            "[Buyer] Nak beli item awak tu. Saya bank in dah.\n"
            "[Buyer] Cuba semak sini status pembayaran: https://mudah-my.payment-verify.xyz/receipt\n"
            "[Buyer] Masukkan no akaun & password banking awak dalam tu untuk terima duit. Standard prosedur Mudah."
        ),
    },
    {
        "id": "chat-market-02", "label": "scam", "category": "marketplace_buyer",
        "lang": "en", "channel": "carousell",
        "source": "overpayment refund variant",
        "text": (
            "[Buyer] I've transferred RM450 for your item (RM320 + shipping). Please check your email from Maybank2u.\n"
            "[Buyer] I accidentally sent too much. Please refund the extra RM130 to this account: 458901234567, before I get charged. Here's the transfer slip for proof."
        ),
    },
    # --- Love scam arc ---
    {
        "id": "chat-love-01", "label": "scam", "category": "love_scam",
        "lang": "en", "channel": "whatsapp",
        "source": "NSRC love-scam arc: overseas parcel + customs fee",
        "text": (
            "[David] Hey darling, I sent you a gift box with my late mum's jewellery, worth about USD 12,000. It should arrive this week.\n"
            "[David] The courier just emailed me — Malaysian customs is holding it and needs a clearance fee of RM 4,800.\n"
            "[David] Can you help pay the customs officer first? I'll pay you back double when I fly over next month. Send to the officer's DuitNow: 0123456789."
        ),
    },
    # --- Loan approval scam ---
    {
        "id": "chat-loan-01", "label": "scam", "category": "loan",
        "lang": "ms", "channel": "whatsapp",
        "source": "CCID: personal-loan approval + upfront 'stamp duty'",
        "text": (
            "[Pinjaman Cepat] Tuan, pinjaman RM20,000 anda telah LULUS. Interest 2% sahaja.\n"
            "[Pinjaman Cepat] Sebelum wang masuk, perlu bayar duty setem RM800 dan insurans RM350 dulu.\n"
            "[Pinjaman Cepat] Bank in ke akaun 1-1-2-2-3-3-4-4-5-5-6-6 Maybank. Selepas itu RM20,000 akan masuk dalam 2 jam."
        ),
    },
    # --- Fake customer service (bank/telco) via chat ---
    {
        "id": "chat-cs-01", "label": "scam", "category": "fake_support",
        "lang": "ms", "channel": "whatsapp",
        "source": "fake Maybank 'live chat support' script",
        "text": (
            "[Maybank Support] Assalamualaikum, ini Live Chat Maybank2u. Kami kesan login dari peranti baru di Johor.\n"
            "[Maybank Support] Untuk selamatkan akaun, sila beri username, password dan nombor TAC yang akan sampai sebentar lagi.\n"
            "[Maybank Support] Ini channel rasmi kami, jangan risau. Nombor rujukan kes anda: MB-88213."
        ),
    },
    {
        "id": "chat-cs-02", "label": "scam", "category": "fake_support",
        "lang": "en", "channel": "telegram",
        "source": "fake telco support: 'line will be cut' + personal info harvest",
        "text": (
            "[Digi Care] Good day. Your line will be terminated in 2 hours because your account was flagged by MCMC for suspicious activity.\n"
            "[Digi Care] To appeal, verify your identity: full name, IC number, and mother's maiden name. We also need the 6-digit PIN we just sent to your other number."
        ),
    },
    # --- Family emergency / new number ---
    {
        "id": "chat-family-01", "label": "scam", "category": "family_emergency",
        "lang": "ms", "channel": "whatsapp",
        "source": "'nomor baru' family impersonation script",
        "text": (
            "[Unknown] Ayah, ini nombor baru ayah. Handphone lama dah hilang.\n"
            "[Unknown] Ayah ada masalah sikit, bank block kad sebab system. Ayah nak minta tolong pindahkan duit dulu ke akaun kawan ayah sebab ayah nak bayar deposit hospital.\n"
            "[Unknown] Jangan mak katanya dulu, nanti dia risau je."
        ),
    },
    # --- SAFE chats (must NOT be flagged) ---
    {
        "id": "chat-safe-01", "label": "safe", "category": "family",
        "lang": "ms", "channel": "whatsapp",
        "source": "genuine family chat: dinner plan",
        "text": (
            "[Mak] Malam ni masak rendang, balik awal sikit boleh?\n"
            "[Anak] Boleh mak, saya habis kerja 6.30\n"
            "[Mak] Ok jangan lupa beli kelapa satu biji ye"
        ),
    },
    {
        "id": "chat-safe-02", "label": "safe", "category": "work",
        "lang": "en", "channel": "whatsapp",
        "source": "genuine work chat: OTP discussed as warning",
        "text": (
            "[Colleague] Heads up: IT says someone is phishing for login codes today.\n"
            "[Colleague] If anyone asks you to read out a code, do not share it. Report to security@ immediately.\n"
            "[You] Noted, thanks for the warning"
        ),
    },
    {
        "id": "chat-safe-03", "label": "safe", "category": "marketplace",
        "lang": "ms", "channel": "whatsapp",
        "source": "genuine buyer: pays via proper channels, no account ask",
        "text": (
            "[Buyer] Hi, item masih ada? Saya berminat.\n"
            "[Seller] Ada, masih available\n"
            "[Buyer] Ok saya transfer via DuitNow QR yang awak hantar tu lepas ni yer. Nanti saya sama screenshot resit.\n"
            "[Seller] Ok terima kasih, saya pos esok pagi"
        ),
    },
    {
        "id": "chat-safe-04", "label": "safe", "category": "bank",
        "lang": "en", "channel": "whatsapp",
        "source": "family member genuinely helping with banking — no codes shared",
        "text": (
            "[Sister] Can you help me check something on my Maybank2u app? A login notification came but it was me using the new phone.\n"
            "[Sister] I'll visit the branch tomorrow to sort it out anyway. No rush."
        ),
    },
    {
        "id": "chat-safe-05", "label": "safe", "category": "loan",
        "lang": "ms", "channel": "whatsapp",
        "source": "legitimate loan officer: no upfront fees, meets in person",
        "text": (
            "[AKow?] Encik, pinjaman RM20,000 boleh diproses di cawangan. Tiada bayaran pendahuluan diperlukan.\n"
            "[Officer] Sila datang ke cawangan dengan penyata gaji dan IC untuk pengesahan. Semua proses di kaunter sahaja."
        ),
    },
    {
        "id": "chat-safe-06", "label": "safe", "category": "family",
        "lang": "ms", "channel": "whatsapp",
        "source": "genuine 'tersilap hantar' that does NOT ask for a code back",
        "text": (
            "[Aina] Opss sorry salah hantar gambar mem dekat awak, bukan untuk awak 😅\n"
            "[You] Takpe takpe\n"
            "[Aina] Hahaha sorry lagi sekali. Lepas ni saya check dulu sebelum hantar"
        ),
    },
]

# ---------------------------------------------------------------------------
# 2. LINKS — URL-only checks (what the Semak link tool receives)
# ---------------------------------------------------------------------------

LINKS: list[dict] = [
    # scam links
    {"id": "link-01", "label": "scam", "category": "lookalike_domain",
     "text": "https://mayban2u.com.my/login", "source": "typo-domain of maybank2u (mayban.com case, The Star 2024)"},
    {"id": "link-02", "label": "scam", "category": "lookalike_domain",
     "text": "https://www.maybank2u-secure.top/verify", "source": "brand+extra-word lookalike, suspicious TLD"},
    {"id": "link-03", "label": "scam", "category": "qr_phishing",
     "text": "https://tngmoney.cc/login", "source": "TNG eWallet phishing kit domain (documented by researchers)"},
    {"id": "link-04", "label": "scam", "category": "qr_phishing",
     "text": "https://bantuan.tng-my.online/help", "source": "TNG 'bantuan' fake-support domain"},
    {"id": "link-05", "label": "scam", "category": "payment_relay",
     "text": "https://duitnow-payment.my-resit.com/pay", "source": "fake DuitNow receipt page"},
    {"id": "link-06", "label": "scam", "category": "shortener",
     "text": "https://bit.ly/3xYz12Q", "source": "shortener hiding destination"},
    {"id": "link-07", "label": "scam", "category": "ip_literal",
     "text": "http://185.23.41.99/login", "source": "raw IP host"},
    {"id": "link-08", "label": "scam", "category": "tld",
     "text": "https://kwsp-fleksibel.my-claim.top", "source": "gov brand + suspicious TLD"},
    {"id": "link-09", "label": "scam", "category": "gov_phish",
     "text": "https://myjpj-saman.com/bayar", "source": "fake JPJ summons domain"},
    {"id": "link-10", "label": "scam", "category": "apk",
     "text": "https://tnb-bill.top/TNB.apk", "source": "APK download over chat (banking trojan)"},
    {"id": "link-11", "label": "scam", "category": "lookalike_domain",
     "text": "https://lhdn-refund.online/claim", "source": "LHDN tax refund phishing"},
    {"id": "link-12", "label": "scam", "category": "stacked_redirect",
     "text": "https://track.ex-press.my/away?url=https%3A%2F%2Fmaybank2u-verify.xyz", "source": "open-redirect chain"},
    {"id": "link-13", "label": "scam", "category": "punnycode",
     "text": "https://xn--pypal-4ve.com/login", "source": "punycode paypal lookalike"},
    {"id": "link-14", "label": "scam", "category": "subdomain_spoof",
     "text": "https://maybank2u.com.my.verify-account.xyz/login", "source": "real brand in subdomain of attacker"},
    {"id": "link-15", "label": "scam", "category": "archive",
     "text": "https://poslaju-claim.top/resit.rar", "source": "archive delivery of stealer"},
    # safe links
    {"id": "link-safe-01", "label": "safe", "category": "bank",
     "text": "https://www.maybank2u.com.my/", "source": "genuine Maybank"},
    {"id": "link-safe-02", "label": "safe", "category": "gov",
     "text": "https://www.lhdn.gov.my/", "source": "genuine LHDN"},
    {"id": "link-safe-03", "label": "safe", "category": "ewallet",
     "text": "https://www.tngdigital.com.my/", "source": "genuine TNG Digital"},
    {"id": "link-safe-04", "label": "safe", "category": "gov",
     "text": "https://semakmule.rmp.gov.my/", "source": "PDRM Semak Mule"},
    {"id": "link-safe-05", "label": "safe", "category": "shop",
     "text": "https://shopee.com.my/", "source": "genuine Shopee"},
    {"id": "link-safe-06", "label": "safe", "category": "docs",
     "text": "https://docs.python.org/3/library/csv.html", "source": "neutral documentation"},
    {"id": "link-safe-07", "label": "safe", "category": "shop",
     "text": "https://www.lazada.com.my/", "source": "genuine Lazada"},
    {"id": "link-safe-08", "label": "safe", "category": "url_shortener_ok",
     "text": "https://wa.me/60321189999", "source": "genuine WA business link format"},
]

# ---------------------------------------------------------------------------
# 3. QR PAYLOADS — EMV strings built with valid CRCs + scam variants
# ---------------------------------------------------------------------------

def crc16(data: str) -> str:
    crc = 0xFFFF
    for b in data.encode():
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"


def emv(merchant: str, city: str = "KUALA LUMPUR", amount: str = "",
        currency: str = "458", initiation: str = "12", scheme: str = "DUITNOW",
        account: str = "20190123456789") -> str:
    def tlv(tag: str, val: str) -> str:
        return f"{tag}{len(val):02d}{val}"
    parts = [
        tlv("00", "01"), tlv("01", initiation),
        tlv("26", tlv("00", scheme) + tlv("01", account)),
        tlv("52", "0000"), tlv("53", currency),
    ]
    if amount:
        parts.append(tlv("54", amount))
    parts += [tlv("58", "MY"), tlv("59", merchant[:25]), tlv("60", city[:15])]
    body = "".join(parts) + "6304"
    return body + crc16(body)


QRS: list[dict] = [
    # genuine, low-risk
    {"id": "qr-01", "label": "safe", "category": "shop_dynamic",
     "text": emv("OLDTOWN WHITE COFFEE", city="SELANGOR", amount="12.80"),
     "source": "valid dynamic DuitNow, named merchant, small amount, valid CRC"},
    {"id": "qr-02", "label": "safe", "category": "shop_static",
     "text": emv("SEVEN ELEVEN", initiation="11", city="KUALA LUMPUR", amount=""),
     "source": "valid static DuitNow, reusable, valid CRC"},
    {"id": "qr-03", "label": "safe", "category": "gov",
     "text": emv("PERBADANAN PUTRAJAYA", city="PUTRAJAYA"),
     "source": "valid government biller QR, valid CRC"},
    # suspicious / scam
    {"id": "qr-04", "label": "scam", "category": "tampered_crc",
     "text": emv("OLDTOWN WHITE COFFEE", amount="12.80")[:-2] + "00",
     "source": "CRC deliberately corrupted (payload edited after issue)"},
    {"id": "qr-05", "label": "scam", "category": "personal_account",
     "text": emv("AHMAD BIN ABU", city="JOHOR", amount="450.00"),
     "source": "personal-name payee + large preset amount — swap-sticker pattern"},
    {"id": "qr-06", "label": "scam", "category": "url",
     "text": "https://tng-angpau.gift-my.xyz/raya",
     "source": "QR that resolves to a TNG phishing URL"},
    {"id": "qr-07", "label": "scam", "category": "url",
     "text": "https://sumban-jpj.online/pay",
     "source": "fake summons QR sticker URL"},
    {"id": "qr-08", "label": "scam", "category": "preset_amount_high",
     "text": emv("KEDAI RUNCIT ALI", amount="4899.00"),
     "source": "preset very high amount for a small shop — edited dynamic QR"},
    {"id": "qr-09", "label": "caution", "category": "foreign_currency",
     "text": emv("SG SHOP PTE", city="SINGAPORE", amount="80.00", currency="702"),
     "source": "non-MYR currency for a 'local' purchase — needs user attention"},
]

# ---------------------------------------------------------------------------

def write_jsonl(name: str, rows: list[dict]) -> None:
    path = OUT / name
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    write_jsonl("scam_chats.jsonl", CHATS)
    write_jsonl("links.jsonl", LINKS)
    write_jsonl("qr.jsonl", QRS)
