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

Run the test suite (52 tests incl. security + evaluation):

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

## 📊 Evaluation (labelled corpus, BM + EN)

`tests/test_eval.py` runs 30 scam + 30 safe messages through the full
detector pipeline on every change:

```
corpus: 30 scam + 30 safe (BM + EN)
true positives:   30   false positives:  0
false negatives:    0   true negatives:  30
precision: 100.00%    recall: 100.00%
```

CI floors: recall ≥ 90%, precision ≥ 85%. The log detectors have regression
corpora for takeover and clean logs.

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
