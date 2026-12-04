"""Plain-language BM templates: turn findings into the 3 "Kenapa?" reasons
and the narrative paragraph. Every reason is ≤ 15 words, no jargon."""
from __future__ import annotations

from backend.detectors.base import Finding

_RULE_TEXT_MS = {
    "spoofing.typosquat": "Pautan ini menyamar sebagai {brand} tetapi hampir sama sahaja.",
    "spoofing.brand_embedded": "Pautan ini menyamar sebagai {brand} tetapi domain sebenar berbeza.",
    "spoofing.punycode": "Alamat ini menggunakan aksara yang seakan-akan tulisan asal (barangkari).",
    "spoofing.freemail_impersonation": "E-mel percuma digunakan tetapi menyamar sebagai {brand}.",
    "spoofing.fake_money_packet": "Money Packet/angpow palsu — pautan sebenar hanya di laman rasmi e-wallet (tngdigital.com.my).",
    "links.free_hosting": "Laman web percuma yang sesiapa boleh buat — bank & e-wallet tak guna ini.",
    "links.ip_literal": "Pautan menggunakan nombor IP terus, bukan nama laman web betul.",
    "links.shortener": "Pautan dipendekkan — destinasi sebenar disembunyikan.",
    "links.tld_suspicious": "Hujung domain (.{tld}) kerap digunakan dalam penipuan.",
    "links.text_mismatch": "Pautan menunjukkan {shown} tetapi sebenarnya pergi ke {actual}.",
    "links.stacked_redirect": "Pautan ini mengandungi pautan lain di dalamnya (laluan berlapis).",
    "my.apk_file": "Fail aplikasi (.apk) dihantar melalui chat — jangan pasang.",
    "my.apk_over_chat": "Fail APK melalui WhatsApp ialah cara biasa trojan bank dihantar.",
    "my.parcel_payment": "Minta bayar caj pakej/kastam — corak penipuan pos yang biasa.",
    "my.bank_sms": "Format SMS bank palsu — bank sebenar tak minta klik pautan.",
    "my.macau_style": "Gunakan nama pihak berkuasa untuk menakutkan anda.",
    "my.code_request": "Ia minta anda hantar kod pengesahan — jangan sesekali kongsi.",
    "my.safe_account": "Minta pindah wang ke 'akaun selamat' — tiada pihak berkuasa buat begini.",
    "my.authority_threat": "Guna nama polis/mahkamah/LHDN untuk ugut atau umpan anda.",
    "my.secrecy_money": "Suruh rahsiakan sambil minta wang atau telefon — tanda Macau scam.",
    "my.job_scam": "Kerja mudah gaji tinggi atau tugasan berbayar — corak penipuan kerja.",
    "my.money_multiplier": "Janji bagi balik duit berganda-ganda (contoh pinjam 100, pulang 500). Ini corak penipuan \"gandakan duit\": tiada orang jujur bayar balik sebanyak itu.",
    "my.investment_scam": "Janji pulangan dijamin / slot terhad — corak penipuan pelaburan.",
    "my.aid_bait": "Umpan bantuan/KWSP/ganjaran yang minta anda tuntut melalui pautan.",
    "my.credential_link": "Minta kata laluan/PIN dan beri pautan untuk memasukkannya.",
    "my.prize_fee": "Hadiah yang perlu anda bayar dahulu — itu bukan hadiah.",
    "my.marketplace_link": "Pembeli kata sudah bayar dan beri pautan 'terima wang' — palsu.",
    "my.new_number_money": "Mengaku 'nombor baru' lalu minta wang — sahkan dengan panggilan.",
    "my.utility_cutoff": "Ugut potong bekalan jika tidak bayar segera.",
    "my.loan_upfront": "Pinjaman yang minta yuran dahulu — corak penipuan pinjaman.",
    "my.credential_request": "Minta kata laluan, PIN atau nombor kad anda — bank tidak pernah minta begini.",
    "my.account_rental": "Tawaran sewa/jual akaun bank — itu jenayah akaun keldai (mule).",
    "my.donation_personal": "Minta derma ke akaun peribadi, bukan akaun rasmi organisasi.",
    "links.spamhaus_phish": "Spamhaus (pangkalan data keselamatan antarabangsa) senaraikan laman ini sebagai laman phishing.",
    "links.spamhaus_malware": "Spamhaus senaraikan laman ini sebagai penyebar perisian jahat (malware).",
    "links.spamhaus_spam": "Spamhaus senaraikan domain pautan ini sebagai domain spam.",
    "links.spamhaus_abused": "Spamhaus lapor laman ini pernah digodam dan disalah guna oleh penjenayah.",
    "my.account_lock": "Kata akaun disekat dan suruh hubungi nombor/pautan dalam mesej.",
    "my.brand_domain_mismatch": "Mesej ini mendakwa dari {brand} tetapi pautannya pergi ke domain lain.",
    "my.courier_link": "Kurier suruh kemas kini alamat melalui pautan — corak penipuan.",
    "manipulation.urgency": "Mesej ini cuba buat anda panik dengan masa yang sempit.",
    "manipulation.authority": "Menyamar sebagai pihak berkuasa supaya anda percaya.",
    "manipulation.credential": "Ia minta kata laluan / TAC / OTP. Pihak bank tidak akan minta ini.",
    "manipulation.payment": "Ia minta bayaran segera. Jangan bayar dulu.",
    "manipulation.fear": "Ia ugut anda supaya bertindak tanpa berfikir.",
    "manipulation.secrecy": "Ia minta anda rahsiakan perkara ini — tanda amaran kuat.",
    "manipulation.reward": "Tawaran terlalu baik sehingga diragui.",
}

_ICONS = {
    "spoofing": "🔗",
    "links": "🔗",
    "manipulation": "⚠️",
    "my": "🇲🇾",
}


def reason_ms(f: Finding) -> dict:
    text = _RULE_TEXT_MS.get(f.rule)
    if text is None:
        # generic fallback per category
        text = {
            "spoofing": "Ada tanda penyamaran identiti dalam mesej ini.",
            "manipulation": "Ada bahasa tekanan atau manipulasi dalam mesej ini.",
            "links": "Ada pautan yang mencurigakan.",
        }.get(f.category, "Ada unsur mencurigakan dalam mesej ini.")
    brand = f.data.get("brand")
    if brand and "{brand}" in text and not brand.startswith("http"):
        # keep the human-readable brand label
        pass
    fmt = {
        "brand": (f.data.get("brand") or "").replace("http", "hxxp").replace(".", "[.]"),
        "tld": (f.snippet.rsplit(".", 1)[-1] if "." in f.snippet else "top"),
        "shown": (f.data.get("shown") or "").replace(".", "[.]"),
        "actual": (f.data.get("actual") or "").replace(".", "[.]"),
    }
    try:
        text = text.format(**fmt)
    except KeyError:
        pass
    return {
        "icon": _ICONS.get(f.rule.split(".")[0], "⚠️") if f.rule.startswith("my.") else _ICONS.get(f.category, "⚠️"),
        "text": text,
        "rule": f.rule,
        "weight": f.weight,
        "offset": f.offset,
        "snippet": f.snippet,
        "detail": f.detail,
    }


def recommendations_ms(level: str) -> list[str]:
    if level in ("safe",):
        return [
            "Terus berhati-hati — jangan berkongsi TAC/OTP dengan sesiapa.",
            "Buka laman bank hanya dengan taip alamat sendiri.",
        ]
    base = [
        "Jangan klik pautan dalam mesej ini.",
        "Jangan beri kata laluan, TAC atau OTP kepada sesiapa.",
        "Sekat penghantar dan padam mesej.",
        "Hubungi nombor rasmi di kad bank anda (bukan dari mesej).",
    ]
    if level in ("likely", "scam"):
        base.append("Laporkan: NSRC 997 jika wang sudah dipindahkan · semakmule.rmp.gov.my untuk semak nombor.")
    return base


def narrative_ms(scoring: dict) -> str:
    level = scoring["level"]
    cats = [c for c in scoring["categories"] if c["score"] > 0]
    if not cats:
        return ("Mesej ini tidak menunjukkan corak penipuan yang dikenali. "
                "Namun, sentiasa berhati-hati: jangan berkongsi kata laluan atau TAC/OTP.")
    top = sorted(cats, key=lambda c: -c["score"])[:2]
    names = " dan ".join(c["label"].split(" / ")[0].lower() for c in top)
    if level == "scam":
        opener = "Mesej ini hampir pasti penipuan."
    elif level == "likely":
        opener = "Mesej ini berkemungkinan besar penipuan."
    elif level == "caution":
        opener = "Mesej ini ada beberapa tanda amaran."
    else:
        opener = "Mesej ini kelihatan selamat tetapi ada sedikit unsur perlu diperhatikan."
    return (f"{opener} Tanda utama: {names} "
            f"(skor keseluruhan {scoring['overall_score']}/100). "
            "Keputusan ini datang daripada peraturan tetap, bukan tekaan.")
