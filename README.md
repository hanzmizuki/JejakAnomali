# JejakAnomali 🕵️

> *Jejak Anomali* — "Anomaly Trace" in Malay.
> **Semak dulu, baru klik. / Check first, then click.**

Paste a suspicious SMS, chat, or link and instantly see **whether it is a
scam, why, and what to do next** — in plain Bahasa Melayu or English.
A separate **Pro mode** gives IT people log anomaly detection and an
incident timeline.

**Explainable, not a black box.** The verdict comes from transparent rules;
every reason is shown in plain words with the exact part of the message
highlighted. AI only *explains*; it never decides.

**Private by design.** No database, no message storage, links are never
visited. Fully offline — the optional LLM narrative layer is off by default.

## 🚀 Quick start (3 commands)

```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```

Open <http://127.0.0.1:8000> — tap **"Cuba contoh: SMS bank palsu"** then
**Semak sekarang**. For Pro mode open <http://127.0.0.1:8000/pro.html> and
click **Load sample log**.

Run the test suite (138 tests incl. security + evaluation):

```bash
python -m pytest tests/ -q
```

### Docker

```bash
docker build -t jejakanomali .
docker run --rm -p 8000:8000 --read-only jejakanomali
```

### Optional: LLM narratives (off by default)

Copy `.env.example` to `.env` and set `OPENAI_API_KEY` (any
OpenAI-compatible endpoint: OpenAI, Azure, vLLM, Ollama). Without a key the
app is 100% offline with template explanations. The LLM can never change
the verdict — see `SECURITY.md` for the prompt-injection defence.

## ✨ Features

### Simple mode (public, mobile-first)

- 🚦 **Traffic-light verdict** (🟢 selamat · 🟡 berhati-hati · 🟠 berkemungkinan penipuan · 🔴 penipuan) with animated scanner ring
- 💬 **3 plain reasons** with the risky parts underlined in the original message; tap a highlight to see its reason
- ✅ **What-to-do checklist** (don't click, don't share TAC/OTP, block sender, call the official number)
- 📤 **Share warning** — clean WhatsApp-ready summary with defanged links (`hxxps://evil[.]com`)
- 📧 **.eml upload** — SPF/DKIM/DMARC header checks, Reply-To vs From mismatch
- 🇲🇾 **Malaysia scam pack** — LHDN/PDRM/bank/parcel/job-offer/Macau-scam patterns in BM + EN, APK-over-WhatsApp detection
- 🆘 **Local help panel** — NSRC 997, Semak Mule, bank-card hotline guidance
- 🌓 BM/EN toggle, text size A/A+/A++, light/dark theme, reduced-motion — all saved in `localStorage`
- 🕘 History in the browser only; one click clears it

### Pro mode (IT / SOC)

- 📊 **Log analysis** — CSV with header sniffing + common auth/API/firewall text formats, with a parse report (rows parsed/skipped/detected columns)
- 🚨 **Detectors** — brute-force→success takeover, privilege spikes, impossible travel (multi-IP + off-hours), z-score rare events
- 🕒 **Incident timeline** — findings correlated per user/time window, animated draw-in
- ⬇️ **Exports** — JSON, Markdown, print (CSV-formula-injection safe)

## 📊 Evaluation (labelled Malaysian datasets)

Accuracy is measured, not guessed. Every message is one JSON line with a
`scam` / `safe` label, so anyone can add cases without touching code:

| File | What it is |
|---|---|
| `tests/corpus/malaysia.jsonl` | 121 realistic Malaysian messages (69 scam, 52 **hard** safe ones: real TAC SMS, bank alerts, Shopee/Pos/LHDN notices, PDRM awareness posts). The rules are tuned on this set. |
| `tests/corpus/holdout.jsonl` | 24 messages (14 scam, 10 hard safe) written *after* tuning and never used to tune — the honest score for unseen scams. |

```bash
python -m tools.evaluate                                   # tuned set
python -m tools.evaluate tests/corpus/holdout.jsonl        # unseen set
python -m tools.evaluate -v --json report.json             # every case + saved numbers
```

Current results (a message counts as *flagged* when the verdict is not green):

| Dataset | Recall (scams caught) | Precision (warnings that were right) |
|---|---|---|
| malaysia.jsonl (tuned) | 100% (69/69) | 100% |
| holdout.jsonl (unseen) | 50% (7/14) | 87.5% |

The gap between the two is expected for a rule-based checker and is exactly
why the holdout exists. The v2 holdout (2026-12-04) uses newer, subtler scam
types (rental deposit-before-viewing, Instagram crypto grooming, seed-phrase
phishing) that the rules do not cover yet; its floors in
`tests/test_malaysia_eval.py` were set honestly to the measured value − 5
points (45% recall / 82% precision) so CI guards against regressions without
pretending the current rules see these patterns. `tests/test_malaysia_eval.py`
also keeps the tuned set at ≥ 95% / ≥ 95%. The older `tests/test_eval.py`
(30 + 30 generic BM/EN messages) still runs too.

### Improving it: the loop

1. A user taps **"Keputusan salah?"** under a result, picks the right answer and
   ticks consent. `POST /api/v1/feedback` strips phone, IC, e-mail, account
   numbers, codes and link tokens, re-scores the message on the server, and
   appends one line to `data/feedback/feedback.jsonl` (git-ignored).
2. Review it: `python -m tools.evaluate data/feedback/feedback.jsonl`.
3. Move good cases into `malaysia.jsonl`, add or adjust a rule
   (`backend/rules/*.yaml` or `backend/detectors/lure/malaysia_pack.py`),
   re-run the evaluation and make sure nothing else broke.
4. Never tune on `holdout.jsonl`. When it gets stale, write a fresh one.

## 🗂 Project structure

```
jejakanomali/
├── backend/
│   ├── main.py               # app factory, middleware, static mount
│   ├── config.py             # pydantic-settings; all env vars in one place
│   ├── security.py           # CSP, rate limit, size limits, CSV escaping
│   ├── scoring.py            # weights → 0–100, verdict level
│   ├── log_parser.py         # CSV/text log parsing + parse report
│   ├── eml_parser.py         # safe .eml parsing (stdlib email)
│   ├── timeline.py           # incident correlation
│   ├── api/                  # routes_check / routes_logs / routes_meta (/api/v1)
│   ├── schemas/              # pydantic request/response models
│   ├── detectors/lure/       # spoofing, manipulation, links, malaysia_pack
│   ├── detectors/logs/       # brute_force, privilege, travel, rare
│   ├── explain/              # templates_ms / templates_en / llm (hardened)
│   ├── rules/                # YAML: keywords_ms, keywords_en, brands, tlds
│   └── sample_data/          # demo scam messages + planted-anomaly auth log
├── frontend/
│   ├── index.html pro.html history.html learn.html settings.html
│   ├── css/                  # tokens, base, components, layout
│   ├── js/                   # app, pro, pages, api, render, motion, i18n, share, safe-dom, defang
│   ├── i18n/                 # ms.json, en.json
│   └── vendor/               # anime.js v4 (pinned, checksummed)
└── tests/                    # detectors, scoring, security, eval corpus
```

**Rules are data** — keyword packs, brand watchlists and TLD lists live in
YAML so non-coders can add Malaysian scam phrases. **Detectors are
plugins** — one file + one registry entry. **Stateless API** — the baseline
is always derived from the submitted input; nothing persists server-side.

## 🔒 Security

Threat model and mitigations in [`SECURITY.md`](SECURITY.md). Highlights:
strict CSP with zero inline scripts, DOM built only via `textContent`,
links defanged and never fetched, 413-enforced size limits, per-IP rate
limits, prompt-injection-resistant LLM layer (score computed independently,
output validated, template fallback).

## 🧭 More docs

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — full architecture, request-flow
  diagrams, enhancement roadmap
- [`WEBSITE_PROMPT.md`](WEBSITE_PROMPT.md) — the original product brief
