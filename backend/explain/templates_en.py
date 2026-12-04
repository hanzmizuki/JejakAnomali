"""Plain-language EN templates: the 3 "Why?" reasons and narrative."""
from __future__ import annotations

from backend.detectors.base import Finding

_RULE_TEXT_EN = {
    "spoofing.typosquat": "This link pretends to be {brand} but the spelling is slightly wrong.",
    "spoofing.brand_embedded": "This link pretends to be {brand} but the real domain is different.",
    "spoofing.punycode": "This address uses lookalike characters to imitate a real one.",
    "spoofing.freemail_impersonation": "A free email account is pretending to be {brand}.",
    "spoofing.fake_money_packet": "Fake Money Packet/angpow — real ones are only on the e-wallet's official site (tngdigital.com.my).",
    "links.free_hosting": "A free website anyone can create — banks and e-wallets never use these.",
    "links.ip_literal": "The link uses a raw IP number instead of a real website name.",
    "links.shortener": "The link is shortened — it hides where it really goes.",
    "links.tld_suspicious": "The domain ending (.{tld}) is often used in scams.",
    "links.text_mismatch": "The link shows {shown} but actually goes to {actual}.",
    "links.stacked_redirect": "The link hides another link inside it (redirect chain).",
    "my.apk_file": "An app file (.apk) sent by chat — never install it.",
    "my.apk_over_chat": "APK files over WhatsApp are a common banking-trojan trick.",
    "my.parcel_payment": "Asks you to pay a parcel/customs fee — classic delivery scam.",
    "my.bank_sms": "Fake bank SMS format — real banks never ask you to click links.",
    "my.macau_style": "Uses authority names to frighten you into obeying.",
    "my.code_request": "It asks you to send a verification code — never share it.",
    "my.safe_account": "Asks you to move money to a 'safe account' — no authority does this.",
    "my.authority_threat": "Uses police/court/tax names to threaten or bait you.",
    "my.secrecy_money": "Tells you to keep it secret while paying or calling — Macau-scam sign.",
    "my.job_scam": "Easy job with high pay or paid tasks — a job-scam pattern.",
    "my.money_multiplier": "Promises many times your money back (e.g. lend 100, get 500). This is a money-doubling scam pattern: no honest person pays back that much.",
    "my.investment_scam": "Guaranteed returns / limited slots — an investment-scam pattern.",
    "my.aid_bait": "Aid/EPF/reward bait asking you to claim through a link.",
    "my.credential_link": "Asks for your password/PIN and gives a link to type it in.",
    "my.prize_fee": "A prize you must pay for first is not a prize.",
    "my.marketplace_link": "'Buyer' says they paid and sends a link to receive money — fake.",
    "my.new_number_money": "Claims a 'new number' then asks for money — call them to check.",
    "my.utility_cutoff": "Threatens to cut your utility unless you pay right now.",
    "my.loan_upfront": "Loan that wants a fee first — a loan-scam pattern.",
    "my.credential_request": "Asks for your password, PIN or card number — banks never ask for these.",
    "my.account_rental": "Offer to rent or buy your bank account — that is a money-mule crime.",
    "my.donation_personal": "Asks for donations into a personal account, not an official one.",
    "links.spamhaus_phish": "Spamhaus (an international security database) lists this site as a phishing site.",
    "links.spamhaus_malware": "Spamhaus lists this site as spreading malware.",
    "links.spamhaus_spam": "Spamhaus lists this link's domain as a spam domain.",
    "links.spamhaus_abused": "Spamhaus reports this site was hacked and abused by criminals.",
    "my.account_lock": "Says your account is blocked and tells you to call/click from the message.",
    "my.brand_domain_mismatch": "This message claims to be from {brand} but its link goes to a different domain.",
    "my.courier_link": "Courier asks you to update your address via a link — scam pattern.",
    "manipulation.urgency": "This message tries to make you panic with a tight deadline.",
    "manipulation.authority": "It impersonates an authority so you trust it.",
    "manipulation.credential": "It asks for your password / TAC / OTP. Banks never do this.",
    "manipulation.payment": "It demands an immediate payment. Don't pay yet.",
    "manipulation.fear": "It threatens you so you act without thinking.",
    "manipulation.secrecy": "It asks you to keep this secret — a strong warning sign.",
    "manipulation.reward": "The offer looks too good to be true.",
}

_ICONS = {"spoofing": "🔗", "links": "🔗", "manipulation": "⚠️", "my": "🇲🇾"}


def reason_en(f: Finding) -> dict:
    text = _RULE_TEXT_EN.get(f.rule)
    if text is None:
        text = {
            "spoofing": "There are signs of identity impersonation in this message.",
            "manipulation": "There is pressure or manipulation language in this message.",
            "links": "There is a suspicious link.",
        }.get(f.category, "Something in this message looks suspicious.")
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
    icon = _ICONS["my"] if f.rule.startswith("my.") else _ICONS.get(f.category, "⚠️")
    return {
        "icon": icon,
        "text": text,
        "rule": f.rule,
        "weight": f.weight,
        "offset": f.offset,
        "snippet": f.snippet,
        "detail": f.detail,
    }


def recommendations_en(level: str) -> list[str]:
    if level == "safe":
        return [
            "Stay careful — never share TAC/OTP codes with anyone.",
            "Open your bank's site by typing the address yourself.",
        ]
    base = [
        "Don't click any link in this message.",
        "Never give your password, TAC or OTP to anyone.",
        "Block the sender and delete the message.",
        "Call the official number on your bank card (never from the message).",
    ]
    if level in ("likely", "scam"):
        base.append("Report it: NSRC 997 if money was transferred · semakmule.rmp.gov.my to check a number.")
    return base


def narrative_en(scoring: dict) -> str:
    level = scoring["level"]
    cats = [c for c in scoring["categories"] if c["score"] > 0]
    if not cats:
        return ("This message shows no known scam patterns. Still, stay careful: "
                "never share passwords or TAC/OTP codes.")
    top = sorted(cats, key=lambda c: -c["score"])[:2]
    names = " and ".join(c["label"].split(" / ")[-1].lower() for c in top)
    if level == "scam":
        opener = "This message is almost certainly a scam."
    elif level == "likely":
        opener = "This message is very likely a scam."
    elif level == "caution":
        opener = "This message has some warning signs."
    else:
        opener = "This message looks safe, with a few things to watch."
    return (f"{opener} Main signals: {names} "
            f"(overall score {scoring['overall_score']}/100). "
            "This verdict comes from fixed rules, not guesswork.")
