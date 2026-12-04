# Detection gaps found by the new dataset

Run date: 2026-12-04, against the current detectors (malaysia_pack as of
commit e8f83f2 + uncommitted CC changes). Each miss is a concrete rule gap
with a suggested fix. Score needed to "detect": ≥ 25 (caution band).

## Chats — 6 scam misses, 1 safe false-positive

| Case | Pattern | Why missed | Suggested rule |
|---|---|---|---|
| chat-return-01 | Fake receipt + "return to this account": "tersilap hantar RM400… pulangkan ke akaun 162844105294" | No rule fires on the *return-money-to-account* script; "salah hantar" only guards OTP | Scenario rule: (salah/tersilap hantar + duit/RM) AND (akaun nombor 10-14 digit atau "bank in") AND NOT mentioning kod/otp → floor 50 |
| chat-invest-02 | Withdrawal blocked until "tax/fee" paid: "akaun freeze sebab tak bayar cukai platform… bank in RM2,000 untuk release duit" | Task-scam *withdrawal-blocked* arc not covered; "cukai" only fires on customs, not platform tax | Scenario: (freeze/blocked/tahan + withdraw/keluar duit) AND (bayar/bank-in + RM figure) → floor 55 |
| chat-market-02 | EN overpayment refund: "sent too much, refund the extra RM130 to this account" | EN variant of the refund scam; account number alone isn't a cue in EN | Scenario: (refund/return + extra/overpaid + RM/USD) AND account digits → floor 50 |
| chat-loan-01 | Loan approved + upfront "duty setem"/insurance fee: "LULUS… bayar duty setem RM800 dan insurans RM350 dulu, bank in ke akaun" | "duty setem" phrase absent from keyword packs | Keywords ms injection/loan: "duty setem", "deposit proses", "bayaran pendahuluan" (w=12); combine with loan/LULUS cue |
| chat-cs-02 | EN fake telco support harvesting IC + mother's maiden name: "verify your identity: full name, IC number, and mother's maiden name… 6-digit PIN" | No EN identity-harvest pattern; "MCMC" authority present but no PII ask cue | EN credential pack: "IC number", "mother's maiden name", "full name and" + verify → weight 14 |
| chat-safe-05 (FP) | Genuine loan officer: "Tiada bayaran pendahuluan diperlukan… Semua proses di cawangan sahaja" | "pinjaman" + "LULUS" + "bayar" words present trigger loan scam cues even though the message says NO upfront fee | Negation guard: (tiada/tidak perlu bayaran pendahuluan) or (proses di cawangan/kaunter sahaja) suppresses loan-floor rules |

## Links — 7 scam misses

| Case | Pattern | Why missed | Suggested rule |
|---|---|---|---|
| link-03 | `tngmoney.cc` | "tng" brand label is below the 5-char minimum in brand embedding; `.cc` TLD not in suspicious list | Add tng/touchngo/tngdigital as brands; add `.cc` to suspicious TLDs |
| link-06 | `bit.ly/3xYz12Q` | Shortener rule exists but fires only inside messages with other cues; URL-only input scores 10 | Raise standalone shortener weight to 25 (indeterminate destination = caution) |
| link-07 | `http://185.23.41.99/login` | Same: IP-literal alone scores 14 | Raise standalone IP-literal weight to 25 |
| link-09 | `myjpj-saman.com` | "myjpj" prefix (not "jpj" as brand label), `.com` is a normal TLD | Add jpj.gov.my to brands AND detect gov-brand + "saman/bayar" label in unknown domain |
| link-12 | `track.ex-press.my/away?url=https%3A%2F%2Fmaybank2u-verify.xyz` | Redirect chain: brand appears in the *encoded* parameter, not in the host | Decode %-escaped URL query params before running link detectors; flag any host passing a full URL in a param |

## QR — parser handles all 9, but severity mapping gaps

| Case | Pattern | Current output | Suggested improvement |
|---|---|---|---|
| qr-05 | Personal name payee + RM450 preset (swap-sticker) | warns: 2×medium | personal-name-only merchant (no company markers: SDN BHD, ENTERPRISE, KEDAI, MARKET) AND amount ≥ 100 → severity high |
| qr-08 | Small shop with RM4,899 preset | warns: 2×medium | merchant contains shop markers (KEDAI/RUNCIT/MINI MARKET) AND amount ≥ 1000 → severity high (edited dynamic QR) |
| qr-09 | Foreign currency | medium | currency != MYR AND merchant not obviously foreign (country=MY) → high |
| qr-06/07 | URL-kind QR payloads | falls to text checker, scores 0 — **same link gaps above** | applying the link fixes above automatically fixes these |

## Safe-case regressions to re-test after any rule change

- chat-safe-01/03/06: ordinary family/marketplace chat — must stay < 25
- chat-safe-02: warning *about* phishing ("do not share it") — must stay < 25
- chat-safe-04: real login notification handled properly — must stay < 25
- chat-safe-05: genuine loan officer (no upfront fee) — currently 55, FP to fix
- link-safe-*: all genuine domains — must stay < 25
