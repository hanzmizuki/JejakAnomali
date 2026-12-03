# JejakAnomali 🕵️

> *Jejak Anomali* — "Anomaly Trace" in Malay.
> **Trace the lure. Expose the anomaly.**

**JejakAnomali** is a lightweight, self-contained security triage assistant.
Paste a suspicious email, chat, or link and get an instant risk score with
evidence of spoofing, manipulation, and link tricks; paste or upload your
auth/API logs and it flags privilege spikes, brute-force attempts, and
impossible travel — then builds a readable incident timeline.

Rules-first and fully offline, with an optional LLM layer that turns findings
into plain-language explanations.

## ✨ Features

- 🎣 **Lure Triage** (`POST /api/lure/analyze`) — 0–100 risk score with per-category breakdown:
  - **Spoofing signals** — typosquat/homoglyph domains (Levenshtein vs. known-domain watchlist), display-name vs. return-path mismatch, punycode (`xn--`), free-mail impersonating corporate domains
  - **Manipulation cues** — urgency/pressure phrases, authority claims, credential/payment requests, fear/penalty language, secrecy demands
  - **Link anomalies** — link-text vs. href mismatch, IP-literal URLs, shorteners, suspicious TLDs
- 📊 **Log Analyzer** (`POST /api/logs/analyze`) — paste text or upload CSV (auth / API / firewall style):
  - Privilege spikes, brute-force-then-success patterns, impossible travel, off-hours access, z-score rare events
- 🕒 **Incident Timeline** — correlated findings grouped into incidents with start/end time, involved users & IPs, event sequence, severity, and a summary paragraph
- 🤖 **Hybrid AI narratives** — optional LLM explanation via any OpenAI-compatible endpoint; automatic template fallback when no key is set or the call fails. The LLM never produces the score — only the story.
- 🔒 **Private by design** — runs 100% locally; nothing leaves your machine unless you enable the LLM
- ⚡ **Zero setup friction** — FastAPI + vanilla JS, no build step, no database; sample data buttons for instant demos

## 🚀 Quick start

```bash
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
```

Open <http://127.0.0.1:8000> and use the built-in **Load sample** buttons.

### Optional: LLM narratives

Set any of these environment variables (or put them in a `.env` next to where
you run uvicorn):

| Variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` (or `LLM_API_KEY`) | Enables the LLM narrative layer | unset → heuristic fallback |
| `LLM_BASE_URL` / `OPENAI_BASE_URL` | Any OpenAI-compatible chat endpoint | `https://api.openai.com/v1` |
| `LLM_MODEL` / `OPENAI_MODEL` | Model name | `gpt-4o-mini` |
| `LLM_TIMEOUT_SECONDS` | Narrative call timeout | `20` |

Works with OpenAI, Azure-style gateways, local vLLM/Ollama servers, etc.

## 🗂 Project structure

```
ai-defense-helper/
├── backend/
│   ├── main.py               # FastAPI app, CORS, static file serving
│   ├── config.py             # Optional LLM env config (.env loader included)
│   ├── analyzers/
│   │   ├── lure_analyzer.py  # Rule-based message/link triage
│   │   ├── log_analyzer.py   # Log parsing + statistical anomaly detection
│   │   ├── llm_explain.py    # Optional LLM narrative layer (httpx)
│   │   └── timeline.py       # Incident timeline builder
│   └── sample_data/          # Phishing email, urgent chat, planted-anomaly auth log
└── frontend/
    ├── index.html            # Two-tab UI (Lure Triage / Log & Timeline)
    ├── app.js                # Fetch calls, rendering & timeline
    └── style.css
```

## 🧭 How it works

The risk score and anomaly findings always come from deterministic rules and
statistics — reproducible and explainable. The optional LLM only rephrases the
findings into a narrative. See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the
full architecture, request flow diagrams, and the enhancement roadmap.

## 🎯 Who it's for

Security students, SOC trainees, IT admins, and CTF players who want a fast
second opinion on suspicious messages and logs — without sending data to a
third-party service.
