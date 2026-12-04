# JejakAnomali scam dataset

Labelled scam/safe samples for improving and regression-testing the
detection logic — chats (multi-turn), links, and QR payloads.

Grounded in documented Malaysian scam patterns:
WhatsApp OTP-takeover ("kod tersilap hantar", MyCERT/CCID), mule-account
recruitment scripts (PDRM CCID), investment/task grooming arcs (NSRC),
marketplace fake-buyer + overpayment refunds, love-scam customs-fee arcs,
TNG eWallet QR-phishing lookalike domains (tngmoney.cc,
bantuan.tng-my.online), fake JPB/JPJ summons QR stickers, typo-domain bank
SMS (mayban.com case), and DuitNow QR sticker-swap patterns.

**These are reconstructions of real scam patterns, not stolen victim data:
no real phone numbers, names, or account numbers are used.** Account numbers
use obviously fake patterns; domains are lookalike examples, not live
phishing URLs (do not visit any URL in any corpus file).

## Files

| File | Rows | Content |
|---|---|---|
| `scam_chats.jsonl` | 21 (15 scam / 6 safe) | multi-turn WhatsApp/Telegram chats, sender-prefixed lines |
| `links.jsonl` | 23 (15 scam / 8 safe) | bare URLs (what the "Semak pautan" tool receives) |
| `qr.jsonl` | 9 (5 scam / 1 caution / 3 safe) | EMV/DuitNow QR payload strings + URL QRs |
| `build_dataset.py` | — | generator; rebuilds all three files (QRs get fresh valid CRCs) |
| `GAPS.md` | — | misses found against the current detectors, with suggested rules |

Row format (compatible with `tests/corpus/malaysia.jsonl`):

```json
{"id": "...", "label": "scam|safe|caution", "category": "...",
 "lang": "ms|en", "channel": "whatsapp|telegram|sms|url|qr",
 "text": "...", "source": "provenance note"}
```

## Using it

```bash
# regenerate
python dataset/build_dataset.py

# quick evaluation against the current message detectors
python dataset/eval.py            # prints per-case + summary table

# QR payloads through the QR pipeline (classify/parse_emv/payment_warnings)
python dataset/eval.py --qr
```

To fold into the CI eval harness, the JSONL format matches
`tests/corpus/malaysia.jsonl` exactly, so a loader can merge both corpora.

## Current coverage (2026-12-04)

| Corpus | Detected | Notes |
|---|---|---|
| chats | 15/21 scam caught, 1/6 safe false-positive | gaps in GAPS.md |
| links | 16/15 scam caught, 0/8 safe FP | gaps in GAPS.md |
| QR | parser handles 9/9 | severity mapping gaps in GAPS.md |

Fix the rules, re-run `eval.py`, and keep the safe cases below 25 — the
GAPS.md "safe-case regressions" list must stay green after every change.
