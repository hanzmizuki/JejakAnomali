"""Malaysia scam pack: local patterns that generic detectors miss —
fake bank SMS wording, LHDN/PDRM/court impersonation (Macau scam), parcel
and courier scams, job/task scams, investment scams, aid/EPF bait, prize
fees, marketplace fake-buyer links, "new number" family emergencies, bill
disconnection threats, loan scams, code-forwarding (WhatsApp takeover)
and APK files over chat.

Scenario rules combine two or more cues (e.g. *authority* + *threat* +
*contact vector*) so that one word alone never fires. Rules that describe a
near-certain scam attach ``data["floor"]`` — the minimum overall score the
verdict may show (25 = Berhati-hati, 50 = Berkemungkinan penipuan)."""
from __future__ import annotations

import re

from backend.detectors.base import Finding, trim_snippet
from backend.detectors.lure.links import _URL_RE
from backend.rules import loader

I = re.IGNORECASE

CAUTION = 30   # floor inside the "caution" band
LIKELY = 55    # floor inside the "likely" band
HIGH = 62      # strong single signals (APK, safe-account transfer)

_APK_RE = re.compile(r"\b[\w.-]+\.apk\b", I)
# Malaysian mobile (01x-xxxx xxxx) and landline (03-xxxx xxxx) numbers
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?60|0)(?:1\d[-\s]?\d{3,4}[-\s]?\d{4}|[3-9][-\s]?\d{3,4}[-\s]?\d{4})(?!\d)"
)
_BANK_SMS_RE = re.compile(
    r"(?:maybank|m2u|cimb|rhb|public bank|bank islam|bsn|ambank|hsbc|ocbc|uob)"
    r"[\s:.-]{0,3}(?:\+|no\.?\s)?\d{4,7}",
    I,
)
_WHATSAPP_SHARE_RE = re.compile(r"whatsapp|wa\.me", I)
_MACAU_RE = re.compile(r"macau scam|scam macau|telemarketer|\bpdrm\b|polis diraja|bukit aman", I)
_PARCEL_RE = re.compile(r"pakej|parcel|package|shipment|consignment|redelivery|poslaju|pos laju|bungkusan|custom\s?fee|cukai import|kastam|customs", I)
_PAY_RE = re.compile(r"\bbayar\w*|\bfee\b|payment|\bpay\b|\bwang\b|\brm\s?\d|clearance|bank[\s-]?in", I)

# ---- scenario cue sets -------------------------------------------------
_CODE_REQUEST_RE = re.compile(
    r"(?:forward|hantar(?:kan)?|kongsi|share|send|bagi|beri(?:kan)?|balas|reply|sebut|bacakan|tell|type|read)"
    r"\b[^.!?\n]{0,40}\b(?:kod|codes?|tac|otp)\b"
    r"|\b(?:kod|codes?|tac|otp)\b[^.!?\n]{0,40}"
    r"(?:tersilap|salah hantar|wrong number|by mistake|kat saya|pada saya|to me|forward)"
    # EN: "I (accidentally) sent my WhatsApp code to your number, send it back"
    r"|(?:accidentally|by (?:mistake|accident))\b[^.!?\n]{0,40}\b(?:sent|send)\b[^.!?\n]{0,40}\b(?:kod|codes?|tac|otp)\b"
    r"|\b(?:sent|send)\b[^.!?\n]{0,30}\b(?:kod|codes?|tac|otp)\b[^.!?\n]{0,40}\b(?:to (?:your|this|you)|number|by (?:mistake|accident))\b"
    r"|(?:tersilap|salah) hantar kod",
    I,
)
# "Do not share this TAC" / "jangan kongsi kod" is a warning, not a request
_NEGATION_RE = re.compile(r"\b(?:not|never|don'?t|jangan|tidak|tak|bukan)\s+(?:\w+\s+)?$", I)
_SAFE_ACCOUNT_RE = re.compile(
    r"akaun (?:yang )?selamat|safe account|secure account|akaun (?:siasatan|amanah) "
    r"|akaun (?:bank negara|bnm)|(?:pindah|transfer)\w*[^.\n]{0,40}bank negara",
    I,
)
_AUTHORITY_RE = re.compile(
    r"\bpolis\b|\bpolice\b|\bpdrm\b|bukit aman|bank negara|\bbnm\b|mahkamah|\bcourt\b"
    r"|\blhdn\b|\bhasil\b|\bjpj\b|\bkastam\b|\bsprm\b|\bmacc\b|\bjpn\b|imigresen|\bmcmc\b",
    I,
)
_THREAT_RE = re.compile(
    r"waran|tangkap|arrest|\bsaman\b|summons|dakwa|siasatan|investigation"
    r"|pengubahan wang|money laundering|disekat|dibekukan|\bsekat\b|frozen|blocked"
    r"|tertunggak|outstanding|bayaran balik|refund|layak menerima|diskaun",
    I,
)
_ACTION_RE = re.compile(
    r"hubungi|\bcall\b|telefon|contact|\bbayar\w*|\bpay\b|pindah\w*|transfer|bank[\s-]?in"
    r"|isi butiran|isi maklumat|butiran bank|nombor akaun|\btekan\s+\d|\bpress\s+\d",
    I,
)
# stronger than _ACTION_RE: a plain "bayaran balik" notice is not a vector
_CONTACT_RE = re.compile(
    r"hubungi|\bcall\b|telefon|contact|pindah\w*|transfer|bank[\s-]?in|isi butiran|butiran bank|nombor akaun"
    # robocall: "Tekan 1 untuk bercakap dengan pegawai"
    r"|\btekan\s+\d|\bpress\s+\d|bercakap dengan pegawai|speak (?:to|with) (?:an? )?officer", I
)
_SECRECY_RE = re.compile(
    r"jangan beritahu|jangan bagitahu|jangan matikan|don'?t tell|do not tell|keep this (?:secret|confidential)",
    I,
)

_JOB_SIGNALS = [
    re.compile(r"rm\s?[\d,]+(?:\s*-\s*rm\s?[\d,]+)?\s*(?:sehari|seminggu|sejam|/hari|per day|a day|daily|weekly|per week|an hour|per hour)", I),
    re.compile(r"\b(?:like|subscribe|follow|review)\b[^.\n]{0,30}\b(?:video|tiktok|youtube|page|produk|product|post)", I),
    re.compile(r"(?:kerja|part[\s-]?time|work|job)[^.\n]{0,40}(?:dari rumah|from home|tiada pengalaman|no experience)", I),
    re.compile(r"(?:misi|tugasan|task|mission|order)[^.\n]{0,40}(?:deposit|komisen|commission)"
               r"|deposit[^.\n]{0,40}(?:komisen|commission|tugasan|task|vip|misi)", I),
    re.compile(r"telegram\s*@\w+|t\.me/\w+|(?:whatsapp|wa) (?:hr|admin|manager)|wa\.me/\d+", I),
    re.compile(r"(?:earn|gaji|pendapatan|income)\s+rm\s?[\d,]+", I),
    re.compile(r"(?:komisen|commission)\s*(?:sebanyak\s*)?\d+\s?%|(?:anda|you) (?:telah )?(?:terpilih|dipilih|selected)", I),
]
_JOB_CONTEXT_RE = re.compile(r"kerja|part[\s-]?time|\bjob\b|\bwork|recruit|gaji|\bhr\b|misi|tugasan|\btask|earn", I)

_INVEST_SIGNALS = [
    re.compile(r"(?:pulangan|untung|keuntungan|profit|returns?)\b[^.\n]{0,20}(?:dijamin|guaranteed|tetap|pasti)"
               r"|(?:dijamin|guaranteed|pasti)\b[^.\n]{0,20}(?:pulangan|untung|profit|returns?)", I),
    re.compile(r"modal selamat|capital (?:is )?(?:safe|protected)|tanpa risiko|risk[\s-]?free", I),
    re.compile(r"\d+\s?%\s*(?:sebulan|seminggu|sehari|a month|per month|monthly|weekly|per week|daily)", I),
    # "Modal RM1,000 boleh jadi RM10,000"
    re.compile(r"rm\s?[\d,]+\s+(?:boleh\s+)?(?:jadi|menjadi|become|turns?\s+into|grows?\s+to)\s+rm\s?[\d,]+", I),
    # celebrity / tycoon "reveals" a platform
    re.compile(r"(?:usahawan|jutawan|selebriti|celebrity|billionaire|millionaire|tan sri|dato'?\s?sri)\b[^.\n]{0,40}"
               r"(?:dedah|reveal|melabur|invest|rahsia|secret)", I),
    re.compile(r"slot (?:terhad|terakhir)|(?:only )?\d+ slots? (?:left|remaining)|limited slots?", I),
    re.compile(r"(?:forex|crypto|kripto|bitcoin|usdt|signal|saham)[^.\n]{0,60}(?:vip|dijamin|guaranteed|deposit)"
               r"|vip[^.\n]{0,30}(?:forex|crypto|signal)", I),
]

_AID_RE = re.compile(
    r"\bstr\b|\bbsh\b|sumbangan tunai|bantuan|\bkwsp\b|\bepf\b|akaun 3|i-akaun|pengeluaran khas"
    r"|baucar|voucher|ganjaran|rewards?|mata ganjaran|cashback|e-?wallet|touch\s?'?n\s?go|\btng\b",
    I,
)
_PERSONAL_DATA_RE = re.compile(
    r"\bic\b|mykad|kad pengenalan|nombor akaun|butiran bank|akaun bank|bank details|account number"
    r"|kata laluan|password|\bpin\b|nama pengguna|username|log masuk|login",
    I,
)
_CLAIM_RE = re.compile(r"tuntut|tebus|claim|redeem|mohon|apply", I)
_CREDENTIAL_RE = re.compile(
    r"kata laluan|password|\bpin\b|nama pengguna|username|\btac\b|\botp\b|nombor kad|card number|\bcvv\b|\bcvc\b"
    r"|kad kredit|credit card|kad debit|debit card|card details|butiran kad|maklumat kad",
    I,
)
_SAFETY_NOTICE_RE = re.compile(
    r"do not share|don'?t share|never share|will never ask"
    r"|jangan (?:sesekali )?(?:(?:ber)?kongsi|beri(?:kan)?|bagi(?:kan)?|dedahkan)"
    r"|tidak akan (?:me)?minta|takkan minta|jangan sesekali", I
)

_PRIZE_RE = re.compile(r"menang|memenangi|hadiah|cabutan bertuah|lucky draw|\bwon\b|\bprize|\bgift\b", I)
_FEE_RE = re.compile(r"\bbayar\w*|\bpay\b|yuran|\bfee\b|kos penghantaran|caj\b|clearance|shipping", I)

_MARKET_RE = re.compile(r"carousell|mudah\.my|marketplace|shopee|lazada|\bfb\b", I)
_PAID_RE = re.compile(
    r"dah bayar|sudah bayar|telah bayar|have paid|already paid|payment (?:has been )?(?:made|sent)"
    r"|terima (?:duit|wang|bayaran)|receive (?:the )?(?:money|payment)|protection|escrow",
    I,
)

_NEW_NUMBER_RE = re.compile(
    r"nombor baru|nombor baharu|new number|tukar nombor"
    # borrowed-number framing: "ni nombor kawan", "this is a friend's number"
    r"|nombor (?:kawan|member|rakan)|number (?:kawan|member|friend)|friend'?s number"
    # phone lost/broken with the owner's name in between: "phone kakak hilang",
    # "fon adik rosak" — allow 0-2 words between the device and the mishap
    r"|(?:phone|fon|telefon|handphone|hp)\s+(?:\w+\s+){0,2}(?:lama\s+)?(?:rosak|hilang|pecah|tercebur|tenggelam|broken|lost|lost\b)",
    I,
)
_MONEY_ASK_RE = re.compile(
    r"pinjam|transfer|bank[\s-]?in|hantar duit|pindah\w*|send (?:me )?money|\brm\s?\d", I
)

_UTILITY_RE = re.compile(r"\btnb\b|elektrik|electricity|bekalan air|syabas|air selangor|indah water|unifi|celcom|maxis|digi|\bumobile", I)
_CUTOFF_RE = re.compile(r"dipotong|potong|disconnect|diputuskan|ditamatkan|terminated|cut off", I)

_LOAN_RE = re.compile(r"pinjaman|\bloan\b|ah long|kredit peribadi", I)
_UPFRONT_RE = re.compile(
    r"(?:yuran|fee|bayar\w*|deposit)[^.\n]{0,30}(?:dahulu|dulu|upfront|first|terlebih dahulu)"
    r"|(?:yuran|fee) (?:guaman|proses|processing|legal)|blacklist|ctos|tanpa dokumen|lulus dalam",
    I,
)

_ACCOUNT_LOCK_RE = re.compile(
    r"(?:akaun|account|acc)\b[^.\n]{0,70}(?:disekat|dibekukan|digantung|kena block|blocked|block|suspended|frozen|freeze"
    r"|restricted|dihadkan|dipadam|deleted|disabled|dinyahaktifkan|ditamatkan|terminated|akan ditutup)",
    I,
)
_CALL_RE = re.compile(r"hubungi|\bcall\b|telefon|contact|jangan matikan", I)

_COURIER_RE = re.compile(r"j&t|\bjnt\b|poslaju|pos laju|gdex|ninja ?van|dhl|shopee express|parcel|bungkusan|pakej|delivery", I)
_ADDRESS_RE = re.compile(r"alamat|address|kemaskini|kemas kini|dipulangkan|returned|tertahan|gagal dihantar|failed delivery", I)


# asking for a password / PIN / card number outright (by reply, or "enter your
# PIN to receive money") — the code-only rule above misses these
_CRED_ASK_RE = re.compile(
    r"(?:reply|balas|send|hantar(?:kan)?|beri(?:kan)?|bagi(?:kan)?|memberi|memberikan"
    r"|provid(?:e|ing)|giv(?:e|ing)|submit(?:ting)?|masukkan|enter|key in|dedahkan)"
    r"\b[^.!?\n]{0,40}(?:kata laluan|password|\bpin\b|nama pengguna|username|nombor kad|card number|\bcvv\b|\bcvc\b)",
    I,
)
# money mule: renting / selling your bank account
_MULE_RE = re.compile(
    r"\b(?:sewa|sewakan|jual|rent|sell|lend)\w*\s+(?:akaun|account)\b"
    r"|(?:akaun|account)\s+(?:bank\s+)?(?:anda|awak|you|kamu)\s+(?:untuk\s+)?(?:disewa|dijual|kepada kami|to us)",
    I,
)
# donation into a personal account
_DONATION_RE = re.compile(r"sumbangan|derma|donation|donate|tabung|infaq|sedekah", I)
_PERSONAL_ACC_RE = re.compile(r"akaun peribadi|personal account|akaun (?:bank )?individu", I)
# "within 2 hours" style deadlines (the keyword list only has "dalam 24 jam")
_DEADLINE_RE = re.compile(r"\b(?:dalam(?: masa)?|within)\s+(\d{1,2})\s*(?:jam|hours?|minit|minutes?)\b", I)


# "pinjam 100 nanti aku kasi 500", "bank in RM50 dapat RM300": give a little,
# get back many times more. Real loans / refunds pay back about the same amount.
_AMOUNT = (r"(?:rm\s?)?(\d[\d,]*(?:\.\d+)?)\s?(k|ribu)?(?![.,]?\d)"
           r"(?!\s*(?:%|hari|jam|minit|kali|orang|biji|tiket|kotak|helai|bulan|minggu|tahun|gambar|markah|mata|points?|keping|unit|item"
           r"|days?|hours?|times|pcs|x\b))")
_MULTIPLIER_RE = re.compile(
    r"\b(?:pinjam(?:kan)?|bagi|beri|hantar|transfer|bank\s?in|masuk(?:kan)?|labur(?:kan)?|invest|deposit|"
    r"top\s?up|lend|send|pay|bayar|modal)\b[^.\n\d]{0,15}?" + _AMOUNT +
    r"[^.\n]{0,50}?\b(?:kasi|bagi|beri|dapat|pulang(?:kan)?|bayar(?:\s+balik)?|return|get|receive|terima|"
    r"untung|jadi|become)\b[^.\n\d]{0,15}?" + _AMOUNT, I)

MULTIPLIER_MIN_RATIO = 2.0


def _amount(num: str, unit: str | None) -> float:
    try:
        value = float(num.replace(",", ""))
    except ValueError:
        return 0.0
    return value * 1000 if unit else value


# plain numbers count as money only with a money word: "bayar 10 dapat 100 point" is not a scam
_MONEY_CONTEXT_RE = re.compile(
    r"\brm\s?\d|\b(?:pinjam\w*|bank\s?in|transfer|labur\w*|invest|deposit|modal|lend|top\s?up|duit|wang|money|"
    r"ringgit|untung|profit|balik|pulang\w*)\b", I)


def _money_multiplier(text: str) -> tuple[re.Match, float] | None:
    for m in _MULTIPLIER_RE.finditer(text):
        if not _MONEY_CONTEXT_RE.search(m.group(0)):
            continue
        give, get = _amount(m.group(1), m.group(2)), _amount(m.group(3), m.group(4))
        if give >= 1 and get >= 20 and get / give >= MULTIPLIER_MIN_RATIO:
            return m, get / give
    return None


def _first(rx: re.Pattern, text: str):
    return rx.search(text)


class MalaysiaPackDetector:
    name = "malaysia_pack"
    category = "manipulation"

    def _f(self, rule: str, weight: int, m: re.Match | None, text: str,
           detail: str, floor: int = 0) -> Finding:
        start = m.start() if m else 0
        end = m.end() if m else min(len(text), 40)
        return Finding(
            rule=rule,
            category=self.category,
            weight=weight,
            snippet=trim_snippet(text[start:end] if m else text[:40]),
            offset=start,
            detail=detail,
            data={"floor": floor} if floor else {},
        )

    def run(self, text: str, *, urls: list[str] | None = None) -> list[Finding]:
        findings: list[Finding] = []
        has_url = bool(urls) or bool(_URL_RE.search(text))
        has_phone = bool(_PHONE_RE.search(text))
        safety_notice = bool(_SAFETY_NOTICE_RE.search(text))

        # --- APK files ---------------------------------------------------
        for m in _APK_RE.finditer(text):
            findings.append(self._f(
                "my.apk_file", 18, m, text,
                "APK app file sent by chat — phones never need this to 'verify'", HIGH))
        if _APK_RE.search(text) and _WHATSAPP_SHARE_RE.search(text):
            findings.append(self._f(
                "my.apk_over_chat", 14, _APK_RE.search(text), text,
                "App file shared over WhatsApp — banking trojan delivery pattern", HIGH))

        # --- parcels / customs fee ---------------------------------------
        if _PARCEL_RE.search(text) and _PAY_RE.search(text):
            findings.append(self._f(
                "my.parcel_payment", 14, _PARCEL_RE.search(text), text,
                "Parcel/customs fee request — common delivery scam pattern",
                LIKELY if (has_url or has_phone or re.search(r"bank[\s-]?in|akaun ejen", text, I)) else CAUTION))

        # --- courier "update your address" link --------------------------
        if _COURIER_RE.search(text) and _ADDRESS_RE.search(text) and has_url:
            findings.append(self._f(
                "my.courier_link", 14, _ADDRESS_RE.search(text), text,
                "Courier asks you to update address/pay via a link", LIKELY))

        for m in _BANK_SMS_RE.finditer(text):
            findings.append(self._f(
                "my.bank_sms", 8, m, text,
                "Bank-style SMS footer — real bank SMS never asks you to click links"))

        for m in _MACAU_RE.finditer(text):
            findings.append(self._f(
                "my.macau_style", 12, m, text,
                "Mentions authorities/police in a pressure context (Macau-scam style)"))

        # --- code forwarding (WhatsApp / bank takeover) ------------------
        m = next((c for c in _CODE_REQUEST_RE.finditer(text)
                  if not _NEGATION_RE.search(text[max(0, c.start() - 18):c.start()])), None)
        if m:
            findings.append(self._f(
                "my.code_request", 20, m, text,
                "Asks you to send/forward a verification code", LIKELY))

        # --- "safe account" transfer (Macau scam) -------------------------
        m = _SAFE_ACCOUNT_RE.search(text)
        if m:
            findings.append(self._f(
                "my.safe_account", 20, m, text,
                "Transfer to a 'safe account' — no authority ever asks this", HIGH))

        # --- authority + threat + contact/pay vector ---------------------
        auth = _AUTHORITY_RE.search(text)
        if auth and _THREAT_RE.search(text):
            vector = has_url or has_phone or _CONTACT_RE.search(text)
            # without a link/number/transfer ask it is usually a real notice
            findings.append(self._f(
                "my.authority_threat", 16 if vector else 6, auth, text,
                "Authority name + threat/refund + a way to pay or call",
                LIKELY if vector else 0))

        # --- secrecy combined with money ---------------------------------
        m = _SECRECY_RE.search(text)
        if m and (_MONEY_ASK_RE.search(text) or _ACTION_RE.search(text)):
            findings.append(self._f(
                "my.secrecy_money", 16, m, text,
                "Asks you to keep it secret while moving money / calling", LIKELY))

        # --- job / task scams --------------------------------------------
        if _JOB_CONTEXT_RE.search(text):
            hits = [rx.search(text) for rx in _JOB_SIGNALS]
            hits = [h for h in hits if h]
            if hits:
                findings.append(self._f(
                    "my.job_scam", 18, hits[0], text,
                    f"Job/task lure ({len(hits)} signals)",
                    LIKELY if len(hits) >= 2 else CAUTION))

        # --- investment scams --------------------------------------------
        hits = [h for h in (rx.search(text) for rx in _INVEST_SIGNALS) if h]
        if hits:
            findings.append(self._f(
                "my.investment_scam", 18, hits[0], text,
                f"Investment promise ({len(hits)} signals)",
                LIKELY if len(hits) >= 2 else CAUTION))

        # --- "give X, get back many times X" ----------------------------
        mult = _money_multiplier(text)
        if mult and not any(f.rule == "my.investment_scam" for f in findings):
            m, ratio = mult
            findings.append(self._f(
                "my.money_multiplier", 18, m, text,
                f"Promises {ratio:g}x the money back — money-doubling lure", CAUTION))

        # --- aid / EPF / e-wallet / reward bait --------------------------
        aid = _AID_RE.search(text)
        if aid and (has_url or has_phone) and (_CLAIM_RE.search(text) or _PERSONAL_DATA_RE.search(text)):
            findings.append(self._f(
                "my.aid_bait", 16, aid, text,
                "Aid/EPF/reward offer that asks you to claim via a link",
                LIKELY if _PERSONAL_DATA_RE.search(text) else CAUTION))

        # --- credentials requested together with a link ------------------
        cred = _CREDENTIAL_RE.search(text)
        if cred and has_url and not safety_notice and not self._all_urls_official(text, urls):
            findings.append(self._f(
                "my.credential_link", 16, cred, text,
                "Asks for password/PIN/code and gives a link to enter it", LIKELY))

        # --- prize that costs money --------------------------------------
        prize = _PRIZE_RE.search(text)
        if prize and _FEE_RE.search(text):
            findings.append(self._f(
                "my.prize_fee", 16, prize, text,
                "A prize/gift you must pay for first", LIKELY))

        # --- marketplace fake buyer --------------------------------------
        mk = _MARKET_RE.search(text)
        if mk and _PAID_RE.search(text) and has_url:
            findings.append(self._f(
                "my.marketplace_link", 18, mk, text,
                "Buyer says they paid and sends a link to 'receive' money", LIKELY))

        # --- "new number" family emergency -------------------------------
        nn = _NEW_NUMBER_RE.search(text)
        if nn and _MONEY_ASK_RE.search(text):
            findings.append(self._f(
                "my.new_number_money", 18, nn, text,
                "'New number' + money request — impersonating family/friends", LIKELY))

        # --- utility disconnection threat --------------------------------
        ut = _UTILITY_RE.search(text)
        if ut and _CUTOFF_RE.search(text) and (has_url or has_phone or _ACTION_RE.search(text)):
            findings.append(self._f(
                "my.utility_cutoff", 16, _CUTOFF_RE.search(text), text,
                "Threatens to cut your utility unless you pay now", LIKELY))

        # --- password / PIN / card number asked for outright -------------
        m = next((c for c in _CRED_ASK_RE.finditer(text)
                  if not _NEGATION_RE.search(text[max(0, c.start() - 18):c.start()])), None)
        if m and not safety_notice:
            findings.append(self._f(
                "my.credential_request", 20, m, text,
                "Asks you to give your password/PIN/card number", LIKELY))

        # --- money mule: rent out your bank account ----------------------
        m = _MULE_RE.search(text)
        if m:
            findings.append(self._f(
                "my.account_rental", 20, m, text,
                "Offer to rent/buy your bank account — money-mule crime", LIKELY))

        # --- donation into a personal account ----------------------------
        if _DONATION_RE.search(text):
            m = _PERSONAL_ACC_RE.search(text)
            if m:
                findings.append(self._f(
                    "my.donation_personal", 16, m, text,
                    "Donation asked into a personal account, not an official one", CAUTION))

        # --- short deadline ("dalam 2 jam"); "24 jam" is in the keyword pack
        m = _DEADLINE_RE.search(text)
        if m and m.group(1) != "24":
            findings.append(Finding(
                rule="manipulation.urgency", category=self.category, weight=10,
                snippet=trim_snippet(m.group()), offset=m.start(),
                detail="Short deadline to make you rush"))

        # --- loan with upfront fee ---------------------------------------
        ln = _LOAN_RE.search(text)
        if ln and _UPFRONT_RE.search(text):
            findings.append(self._f(
                "my.loan_upfront", 16, ln, text,
                "Loan offer with upfront fee / 'no documents' — loan scam", LIKELY))

        # --- account blocked + call this number (no link) ----------------
        lock = _ACCOUNT_LOCK_RE.search(text)
        if lock and (has_phone or has_url) and (_CALL_RE.search(text) or has_url) and not safety_notice:
            findings.append(self._f(
                "my.account_lock", 16, lock, text,
                "Says your account is blocked and tells you to call/click", LIKELY))

        # --- brand named in text + link to a NON-official domain ----------
        # "AmBank ... sahkan di amonline-sahkan.info": the bank's name is in
        # the message but the URL does not belong to that bank. Real notices
        # link to the brand's own domain (or the in-app path), never a
        # lookalike. Map the URL's host through the alias table first, then
        # check the same alias/brand appears in the text.
        if has_url:
            findings.extend(self._brand_domain_mismatch(text, urls or []))

        return findings



    def _all_urls_official(self, text: str, urls: list[str]) -> bool:
        """A notice that only links the brand's own domain is the bank's real
        advisory (change your password at our site), not a phishing ask."""
        found = list(urls or []) or [m.group() for m in _URL_RE.finditer(text)]
        if not found:
            return False
        try:
            brands_cfg = loader.brands()
        except Exception:
            return False
        officials = {d.lower() for d in brands_cfg.get("brands") or []}
        for u in found:
            m = re.match(r"(?:https?://)?(?:www\.)?([^/:?#]+)", u.strip(), I)
            if not m:
                continue
            host = m.group(1).lower().rstrip(".")
            if host not in officials:
                return False
        return True

    def _brand_domain_mismatch(self, text: str, urls: list[str]) -> list[Finding]:
        try:
            brands_cfg = loader.brands()
        except Exception:
            return []
        aliases: dict[str, list[str]] = brands_cfg.get("aliases") or {}
        officials_all = {d.lower() for d in brands_cfg.get("brands") or []}
        lowered = text.lower()
        out: list[Finding] = []
        for u in urls or list(_URL_RE.findall(text)):
            m = re.match(r"(?:https?://)?([^/:?#]+)", u.strip(), I)
            if not m:
                continue
            host = m.group(1).lower().removeprefix("www.").rstrip(".")
            if not host or host in officials_all or _is_ip(host):
                continue
            # which brand (if any) does this host claim to belong to?
            claimed = None
            for alias, offs in aliases.items():
                if _host_is_official(host, offs):
                    claimed = None  # a genuine alias domain — it IS official
                    break
                a = alias.lower()
                labels = host.replace("-", ".").split(".")
                if any(l == a or (len(a) >= 4 and l.startswith(a)) for l in labels):
                    claimed = alias
                    break
            # also: host embeds a full official brand domain as a label
            if claimed is None:
                for off in officials_all:
                    base = off.split(".")[0]
                    if len(base) >= 5 and base in host and not _host_is_official(host, [off]):
                        claimed = off
                        break
            if claimed is None:
                continue
            # does the text mention that brand (the alias itself or its
            # official label), so the message is impersonating it?
            claimed_label = claimed.split(".")[0].lower()
            alias_names = {claimed.lower(), claimed_label}
            if not any(n in lowered for n in alias_names):
                continue
            out.append(self._f(
                "my.brand_domain_mismatch", 20, m, text,
                f"Claims to be {claimed.split('.')[0]} but the link goes to {host}",
                LIKELY))
            out[-1].data["brand"] = claimed.split(".")[0]
        return out


def _host_is_official(host: str, officials: list[str]) -> bool:
    host = host.lower().rstrip(".")
    return any(host == o or host.endswith("." + o) for o in officials)


def _is_ip(host: str) -> bool:
    return bool(re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", host))
