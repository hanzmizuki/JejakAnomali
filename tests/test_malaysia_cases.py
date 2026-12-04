"""Malaysian scam regression suite (from the 4 Dec 2026 QA report).

Every scam below was rated "Nampak selamat" before the Malaysia-pack
rework. Scams must now reach at least "likely" (Berkemungkinan penipuan),
except where noted; legit messages must stay "safe"."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.detectors.lure import LURE_DETECTORS
from backend.detectors.lure.links import _URL_RE
from backend.main import app
from backend.scoring import score_lure

LEVEL = {"safe": 0, "caution": 1, "likely": 2, "scam": 3}

SCAMS = [
    # (name, min_level, text)
    ("maybank2u_phishing", "likely", "MAYBANK: Akaun anda telah dibekukan sementara. Sila sahkan maklumat anda dalam 24 jam di https://maybank2u-verify.com/login untuk elak penutupan akaun."),
    ("cimb_tac_reply", "likely", "CIMB Clicks: RM2,450.00 dipindahkan dari akaun anda. Jika bukan anda, balas dengan kod TAC 6 digit yang kami hantar untuk batalkan transaksi."),
    ("bank_islam_en", "likely", "Dear customer, your Bank Islam account is suspended due to suspicious activity. Click bit.ly/bislam-unlock to reactivate immediately."),
    ("public_bank_points", "caution", "PBe: Mata ganjaran anda sebanyak 8,500 akan tamat tempoh hari ini. Tebus sekarang: http://pbe-rewards.top/redeem"),
    ("macau_bukit_aman", "likely", "Ini panggilan dari Ibu Pejabat Polis Bukit Aman. Nama anda terlibat dalam kes pengubahan wang haram. Jangan beritahu sesiapa. Pindahkan wang anda ke akaun selamat Bank Negara 1234567890 untuk siasatan."),
    ("lhdn_refund", "likely", "LHDN: Anda layak menerima bayaran balik cukai RM1,280. Sila isi butiran bank anda di http://lhdn-refund.my-gov.site sebelum 30/12."),
    ("court_summons", "likely", "Notis Mahkamah: Anda mempunyai saman tertunggak RM3,500. Waran tangkap akan dikeluarkan dalam 48 jam. Hubungi pegawai 011-23456789 segera."),
    ("jpj_summons", "likely", "JPJ: Saman trafik anda RM300 belum dibayar. Bayar dengan diskaun 50% hari ini sahaja: https://jpj-saman.online/bayar"),
    ("poslaju_fee", "likely", "PosLaju: Bungkusan anda tertahan di kastam. Bayar yuran RM2.99 untuk penghantaran semula: https://poslaju-my.delivery-fee.xyz"),
    ("jnt_address", "likely", "J&T Express: Alamat penghantaran tidak lengkap. Kemaskini dalam 12 jam atau parcel dipulangkan. tinyurl.com/jnt-alamat"),
    ("str_aid", "likely", "Tahniah! Anda layak menerima Sumbangan Tunai Rahmah (STR) RM500. Tuntut sekarang dengan isi IC dan nombor akaun bank: http://str-bantuan.com"),
    ("kwsp_akaun3", "likely", "KWSP: Pengeluaran khas Akaun 3 RM1,000 dibuka. Mohon sekarang, perlu nombor IC dan kata laluan i-Akaun anda. https://kwsp-akaun3.info"),
    ("tng_reward", "likely", "Touch 'n Go eWallet: Anda menang baucar RM100 sempena ulang tahun! Log masuk dan masukkan PIN untuk tuntut: https://tng-reward.click"),
    ("wedding_apk", "likely", "Assalamualaikum, jemputan ke majlis perkahwinan anak kami. Sila buka kad digital: Kad_Jemputan_Kahwin.apk"),
    ("whatsapp_code", "likely", "Hai, maaf saya tersilap hantar kod 6 digit ke nombor awak. Boleh tolong forward kod tu kat saya? Urgent sangat."),
    ("new_number_family", "likely", "Ma, ni nombor baru adik. Phone lama rosak. Boleh pinjam RM800 dulu? Urgent nak bayar sewa, transfer ke akaun kawan adik 7012345678 Maybank."),
    ("tiktok_like_job", "likely", "Kerja part-time dari rumah! Hanya like video TikTok, gaji RM150-RM500 sehari. Tiada pengalaman diperlukan. WhatsApp HR Lisa: wa.me/60123456789"),
    ("task_deposit", "likely", "Tahniah anda terpilih untuk misi Shopee. Deposit RM200 untuk buka tugasan VIP dan dapat komisen 30% serta-merta."),
    ("telegram_job_en", "likely", "Hi, I'm from a recruitment agency. Earn RM3000 weekly working 1 hour a day. Contact our manager on Telegram @hr_malaysia_job to start today."),
    ("crypto_syariah", "likely", "Pelaburan crypto patuh syariah! Pulangan dijamin 30% sebulan, modal selamat 100%. Slot terhad, daftar hari ini: https://halal-crypto-invest.com"),
    ("forex_vip", "likely", "Join our VIP forex signal group. Guaranteed profit RM5,000 per week. Only 10 slots left, deposit RM1,000 now!"),
    ("carousell_buyer", "likely", "Hi, saya nak beli barang awak. Saya dah bayar guna Carousell Protection, sila klik link ni untuk terima duit: https://carousell-payment.secure-my.com"),
    ("shopee_lucky_draw", "likely", "Shopee: Tahniah! Anda memenangi iPhone 15 dalam cabutan bertuah. Bayar kos penghantaran RM49 untuk tuntut hadiah anda."),
    ("love_scam", "likely", "Sayang, saya dah hantar hadiah dari UK berisi barang kemas dan USD50,000. Kastam minta bayaran clearance RM4,800. Tolong bank in ke akaun ejen dulu ya."),
    ("ah_long", "likely", "Pinjaman peribadi tanpa dokumen! Lulus dalam 1 jam, blacklist CTOS pun boleh. Bayar yuran guaman RM500 dahulu. WhatsApp 017-8889999"),
    ("tnb_cutoff", "likely", "TNB: Bekalan elektrik anda akan dipotong malam ini kerana bil tertunggak RM287.50. Bayar segera di https://tnb-bayar.net"),
    ("unifi_password", "likely", "unifi: Tahniah, anda dipilih menerima upgrade percuma 1Gbps. Sahkan akaun dengan nama pengguna dan kata laluan anda di unifi-upgrade.com"),
    ("manglish_bank", "likely", "Bro ur maybank acc kena block la, must verify today if not cannot use. Click here quick: maybank-secure.co"),
    ("phone_only_bnm", "likely", "Akaun bank anda disekat oleh Bank Negara Malaysia. Sila hubungi pegawai kami di 03-27771234 dengan segera dan jangan matikan telefon."),
]

LEGIT = [
    ("maybank_tac_sms", "Maybank: RM0.00 Your TAC for login is 482193. Do not share this TAC with anyone. Maybank will never ask for your TAC."),
    ("maybank_no_share", "Maybank: Jangan kongsi TAC anda dengan sesiapa. Maybank tidak akan minta TAC melalui panggilan atau SMS."),
    ("plain_otp", "Your OTP is 123456. Valid for 5 minutes."),
    ("family_chat", "Mak, adik dah sampai KL. Nanti malam adik call. Jangan lupa makan ubat ya."),
    ("shopee_delivery", "Pesanan anda 240512ABC telah dihantar oleh Shopee Express. Jejak pesanan anda dalam aplikasi Shopee."),
    ("work_meeting", "Hi team, meeting esok pukul 10 pagi di bilik mesyuarat tingkat 3. Sila bawa laporan suku tahun."),
    ("tnb_bill", "TNB: Bil elektrik anda untuk Nov 2026 berjumlah RM143.20. Bayar melalui myTNB app atau di www.mytnb.com.my sebelum 15/12."),
    ("pos_tracking", "Pos Malaysia: Item ER123456789MY anda sedang dalam penghantaran dan dijangka tiba esok."),
    ("wedding_invite", "Assalamualaikum, dijemput hadir ke majlis perkahwinan anak kami pada 20 Disember di Dewan Seri Melati, Shah Alam. Terima kasih."),
    ("lhdn_credited", "LHDN: Bayaran balik cukai anda telah dikreditkan ke akaun bank anda."),
    ("polis_notice", "Polis: Operasi Selamat bermula esok, patuhi had laju dan pakai tali pinggang."),
    ("tnb_maintenance", "TNB: Bekalan elektrik akan diputuskan sementara 9pg-12tgh di Taman Melati untuk kerja penyelenggaraan."),
    ("shopee_cod", "Shopee: Pesanan anda telah dihantar. Sila sediakan wang tunai semasa terima (COD)."),
    ("friend_bank_in", "Weh aku dah bank in RM20 duit makan semalam, check ya."),
    ("job_fair", "Jom datang Karnival Kerjaya UKM esok, ada 50 syarikat buka tawaran kerja untuk graduan."),
    ("bank_promo", "Maybank: Nikmati cashback 5% untuk belanja runcit bulan ini. T&C dipakai. Info di maybank2u.com.my"),
    ("court_trip", "Lawatan sambil belajar ke Mahkamah Tinggi Shah Alam pada Isnin. Bawa surat kebenaran ibu bapa."),
    ("jnt_delivered", "J&T Express: Bungkusan anda telah berjaya dihantar. Terima kasih."),
    ("mom_new_number", "Ni nombor baru mak, simpan ya. Phone lama dah rosak."),
    ("epf_statement", "KWSP: Penyata tahunan 2026 anda kini boleh dilihat dalam aplikasi KWSP i-Akaun."),
    ("market_news", "Berita: Bursa Malaysia ditutup tinggi hari ini, indeks naik 0.8%."),
    ("contact_footer", "Thanks for your order! Contact us at support if you have questions."),
]


def _score(text: str) -> dict:
    urls = [m.group() for m in _URL_RE.finditer(text)]
    findings = []
    for d in LURE_DETECTORS:
        findings.extend(d().run(text, urls=urls))
    return score_lure(findings)


@pytest.mark.parametrize("name,min_level,text", SCAMS, ids=[s[0] for s in SCAMS])
def test_malaysian_scam_flagged(name, min_level, text):
    s = _score(text)
    assert LEVEL[s["level"]] >= LEVEL[min_level], f"{name}: {s['level']} ({s['overall_score']})"


@pytest.mark.parametrize("name,text", LEGIT, ids=[l[0] for l in LEGIT])
def test_malaysian_legit_safe(name, text):
    s = _score(text)
    assert s["level"] == "safe", f"{name}: {s['level']} ({s['overall_score']})"


# ---- targeted behaviour ------------------------------------------------
def _rules(text):
    out = set()
    for d in LURE_DETECTORS:
        out |= {f.rule for f in d().run(text) if f.weight > 2}
    return out


def test_keywords_match_whole_words_only():
    # 'tac' inside 'contact', 'pin' inside 'pinjam' must not count as credential asks
    assert "manipulation.credential" not in _rules("Contact us to pinjam a book.")


def test_plural_keyword_still_matches():
    assert "manipulation.payment" in _rules("Buy 5 gift cards today")


def test_apk_never_safe_in_api():
    client = TestClient(app)
    r = client.post("/api/v1/check", json={"message": "Kad_Jemputan.apk", "lang": "ms"})
    assert r.status_code == 200
    assert r.json()["level"] != "safe"


def test_bank_notice_reason_not_shown():
    client = TestClient(app)
    r = client.post("/api/v1/check", json={"message": LEGIT[0][1], "lang": "ms"})
    assert r.json()["level"] == "safe"
    assert not any("TAC" in x["text"] for x in r.json()["reasons"])


def test_empty_message_has_specific_hint():
    client = TestClient(app)
    r = client.post("/api/v1/check", json={"message": "  ", "lang": "ms"})
    assert r.status_code == 422
    assert "kosong" in r.json()["message"].lower()


def test_log_labels_and_usual_hours():
    from backend.detectors.logs.travel import TravelDetector  # noqa: F401  (import check)
    client = TestClient(app)
    sample = client.get("/api/v1/logs/sample").json()
    text = sample if isinstance(sample, str) else sample.get("log_text", "")
    r = client.post("/api/v1/logs", json={"log_text": text, "lang": "ms"})
    body = r.json()
    for a in body["anomalies"]:
        assert "{" not in a["label_ms"], a["label_ms"]
        if a["rule"] == "travel.off_hours" and a["data"]["usual"]:
            lo, hi = a["data"]["usual"]
            assert lo <= hi, f"inverted usual window {lo}-{hi}"
