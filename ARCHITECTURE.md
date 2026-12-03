# JejakAnomali — System Architecture

> *Jejak Anomali* ("Anomaly Trace" in Malay) — an AI-assisted defense helper that
> traces suspicious messages and exposes hidden anomalies in your logs.

A self-contained, two-feature security triage assistant:

1. **AI-Lure & Social-Engineering Triage** — score suspicious messages/links for spoofing, manipulation, and link anomalies.
2. **Log Anomaly & Incident Timeline Summarizer** — detect privilege spikes, brute-force patterns, impossible travel, and rare events in pasted/uploaded logs; group them into a human-readable incident timeline.

Design principles: **no hard external dependencies** (works fully offline, no database, no build step), **rule-first / LLM-second** (deterministic heuristics always produce the verdict; the LLM only adds narrative), and **stateless request/response** (every analysis is a pure function of its input).

---

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                Browser                                  │
│  http://127.0.0.1:8000 (served by FastAPI static mount — no build step) │
│                                                                         │
│  ┌──────────────────────────── Tab 1 ────────────────────────────┐      │
│  │ Lure Triage: textarea, URL field, "Load sample" buttons       │      │
│  │ → risk badge, category bars, highlighted evidence, recs       │      │
│  └───────────────────────────────────────────────────────────────┘      │
│  ┌──────────────────────────── Tab 2 ────────────────────────────┐      │
│  │ Log Analyzer: paste box, CSV upload, "Load sample log"        │      │
│  │ → anomaly cards, stats table, vertical incident timeline,     │      │
│  │   copy-to-clipboard / JSON export                             │      │
│  └───────────────────────────────────────────────────────────────┘      │
└───────────────▲─────────────────────────────────▲───────────────────────┘
                │ JSON (fetch)                    │ static files (/, app.js, style.css)
┌───────────────┴─────────────────────────────────┴───────────────────────┐
│                       FastAPI Backend (main.py)                         │
│                                                                         │
│   CORS middleware ──► Routes ──► Analyzers ──► Optional LLM layer       │
│                                                                         │
│   POST /api/lure/analyze   ──► analyzers/lure_analyzer.py               │
│   POST /api/logs/analyze   ──► analyzers/log_analyzer.py                │
│                                   └─► analyzers/timeline.py             │
│                            analyzers/llm_explain.py (hybrid pass)       │
│   GET  /  (static mount of frontend/)                                   │
└───────────────┬─────────────────────────────────────────────────────────┘
                │ httpx POST (OpenAI-compatible /chat/completions)
                ▼
   ┌────────────────────────────┐     ┌────────────────────────────────┐
   │ External LLM (OPTIONAL)    │     │ If no key / call fails /       │
   │ OPENAI_API_KEY +           │     │ timeout → deterministic        │
   │ LLM_BASE_URL + LLM_MODEL   │     │ template fallback (always on)  │
   │ (OpenAI, Azure, vLLM,      │     └────────────────────────────────┘
   │  Ollama, any compatible)   │
   └────────────────────────────┘
```

### Component responsibilities

| Component | File | Responsibility |
|---|---|---|
| App shell | `backend/main.py` | FastAPI app, CORS, static file serving, request models, route wiring |
| Config | `backend/config.py` | Reads `OPENAI_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` from env or `.env`; exposes `LLMConfig.enabled` |
| Lure engine | `backend/analyzers/lure_analyzer.py` | Rule-based scoring (0–100) across spoofing / manipulation / link-anomaly categories |
| Log engine | `backend/analyzers/log_analyzer.py` | CSV/text parsing, per-user/IP baselines, statistical anomaly detection |
| Timeline builder | `backend/analyzers/timeline.py` | Correlates flagged events into incidents with start/end, actors, severity, summary |
| LLM narrative layer | `backend/analyzers/llm_explain.py` | One httpx call per analysis; converts findings into a natural-language paragraph; always falls back to templates |
| Frontend | `frontend/index.html`, `app.js`, `style.css` | Vanilla JS two-tab SPA; renders risk dashboard and incident timeline |
| Sample data | `backend/sample_data/` | Planted phishing email, urgent chat, synthetic auth log with known anomalies |

---

## 2. Feature 1 — Lure Triage: internal design

```
POST /api/lure/analyze  { message, url?, headers? }
        │
        ▼
┌──────────────────────── lure_analyzer.py ────────────────────────┐
│                                                                  │
│  1. SPOOFING signals                                             │
│     • display-name vs return-path mismatch                       │
│     • homoglyph / typosquat detection: Levenshtein distance of   │
│       sender domain vs watchlist (paypal.com, microsoft.com,     │
│       google.com, apple.com, …) — distance ≤ 2 ⇒ flagged         │
│     • punycode (xn--) presence                                   │
│     • free-mail (gmail/outlook) impersonating a corporate domain │
│                                                                  │
│  2. MANIPULATION cues (regex + keyword sets, weighted)           │
│     • urgency: "within 24 hours", "account suspended", "urgent"  │
│     • authority: "CEO", "IT team", "from the helpdesk"           │
│     • credential/payment asks: "verify your password",           │
│       "gift card", "wire transfer", "confirm your SSN"           │
│     • fear/penalty: "legal action", "permanently deleted"        │
│     • secrecy: "don't tell anyone", "keep this confidential"     │
│                                                                  │
│  3. LINK anomalies                                               │
│     • href vs link-text domain mismatch                          │
│     • IP-literal URLs (http://185.x.x.x/…)                       │
│     • shortener domains (bit.ly, t.co, …)                        │
│     • suspicious TLDs (.zip, .tk, .top, …)                       │
│     • encoded/stacked redirects                                  │
│                                                                  │
│  Scoring: each matched rule adds weighted points to its          │
│  category; category scores combine into 0–100 overall risk       │
│  → badge: 0–24 Low · 25–49 Medium · 50–74 High · 75+ Critical    │
└───────────────┬──────────────────────────────────────────────────┘
                │  findings (rules + evidence snippets)
                ▼
┌──────────────────────── llm_explain.py (hybrid) ─────────────────┐
│  LLMConfig.enabled?                                              │
│   ├─ YES → httpx POST {system: analyst persona, user: message +  │
│   │         heuristic findings} → narrative paragraph            │
│   │         badge: "AI narrative: LLM"                           │
│   └─ NO / error / timeout → template narrative built from the    │
│         matched rules → badge: "AI narrative: heuristic          │
│         fallback"                                                │
└───────────────┬──────────────────────────────────────────────────┘
                ▼
Response JSON: { overall_score, badge, categories: [{name, score,
  evidence: [{snippet, rule, offset}]}], recommendations: [...],
  narrative: {text, source: "llm" | "fallback"} }
```

**Key property:** the risk score is *never* produced by the LLM. The LLM can only rephrase the deterministic findings, so results are reproducible and the system never silently degrades when offline.

---

## 3. Feature 2 — Log Analyzer & Timeline: internal design

```
POST /api/logs/analyze  { log_text }  or  multipart CSV upload
        │
        ▼
┌──────────────────────── log_analyzer.py ─────────────────────────┐
│                                                                  │
│  1. PARSE                                                        │
│     • CSV: sniff header → rows of (timestamp, user, action,      │
│       source_ip, resource, status)                               │
│     • Plain text: per-line regex for common auth/API/firewall    │
│       formats; unparseable lines counted and reported            │
│                                                                  │
│  2. BASELINE (computed from the same log — stateless)            │
│     • per-user event counts, action-type frequencies             │
│     • per-user usual active hours, usual IP set                  │
│                                                                  │
│  3. DETECT (each detector emits findings with evidence rows)     │
│     • Privilege spikes: sudo / role-grant / privilege-change     │
│       bursts per user vs. their baseline rate                    │
│     • Brute force: N failed auths per user/IP within a window,   │
│       followed by a success (the classic takeover signature)     │
│     • Impossible travel: same user from K distinct IPs within    │
│       a short window; off-hours access                           │
│     • Rare events: action types whose count is a z-score         │
│       outlier (|z| > 2.5) vs. baseline frequency                 │
└───────────────┬──────────────────────────────────────────────────┘
                │  findings
                ▼
┌──────────────────────── timeline.py ─────────────────────────────┐
│  Correlation: bucket findings by (user, overlapping time         │
│  window) → merge related detections into INCIDENTS.              │
│  Each incident: start/end, involved users & IPs, ordered event   │
│  sequence, severity (max of member findings), template summary   │
│  paragraph ("Between 02:14 and 02:41, user jdoe showed 47 failed │
│  logins from 3 IPs followed by a successful login and a sudo     │
│  grant…"), optionally enriched by the LLM pass.                  │
└───────────────┬──────────────────────────────────────────────────┘
                ▼
Response JSON: { anomalies: [...], incidents: [...], stats: {...},
  narrative: {text, source} }
```

**Key property:** no database and no cross-request state — the baseline is always derived from the submitted log itself, so every analysis is self-contained and side-effect-free.

---

## 4. End-to-end request flow (sequence)

```mermaid
sequenceDiagram
    participant B as Browser (app.js)
    participant S as FastAPI (main.py)
    participant L as lure/log analyzer
    participant T as timeline.py
    participant X as llm_explain.py
    participant E as External LLM (optional)

    B->>S: POST /api/lure/analyze (or /api/logs/analyze)
    S->>L: validate payload, dispatch
    L->>L: run rule detectors / statistical baselines
    alt log analysis
        L->>T: findings
        T->>T: correlate → incidents + summaries
    end
    L->>X: findings + evidence
    alt LLMConfig.enabled
        X->>E: POST /chat/completions (message + heuristics)
        E-->>X: narrative paragraph
        X-->>L: {text, source: "llm"}
    else no key / error / timeout
        X-->>L: {text: template, source: "fallback"}
    end
    L-->>S: score + categories + evidence + narrative
    S-->>B: 200 JSON
    B->>B: render risk dashboard / anomaly cards / timeline
```

---

## 5. Runtime & deployment view

```
Developer machine
├── uvicorn backend.main:app --reload     ← single process, port 8000
│     ├── serves frontend/ statically at /
│     ├── /api/lure/analyze               ← CPU-bound rules, < 100 ms
│     └── /api/logs/analyze               ← parsing + stats, O(n) rows
├── .env (optional)                       ← OPENAI_API_KEY, LLM_BASE_URL, LLM_MODEL
└── pip install -r backend/requirements.txt   (fastapi, uvicorn, httpx, python-multipart)

Scaling notes: analyzers are pure functions → safe to run multiple
uvicorn workers; the only external latency is the optional LLM call
(bounded by LLM_TIMEOUT_SECONDS, default 20s, then template fallback).
```

---

## 6. Suggested enhancements

### Tier 1 — high value, low effort (fits current design)
1. **Confidence + per-rule explanations in the API response**: return which regex/rule fired, its weight, and the matched span, so the frontend can render highlighted evidence (already planned) and users can audit *why* a score is what it is.
2. **Shareable read-only report links**: hash the analysis result, store it in an in-memory or SQLite cache, serve `GET /report/{id}` — makes demos and team triage handoff much easier.
3. **Defang/normalize URLs before display**: render `hxxps://paypa1[.]com` in evidence snippets so analysts can safely share screenshots.
4. **Log schema autodetect feedback loop**: return a "parse report" (rows parsed, skipped, detected columns) so users immediately see when their log format wasn't recognized.
5. **Whitelist allow-listing**: user-editable list of trusted domains/IPs (e.g., the company SSO, corporate VPN range) that suppresses known-good findings.

### Tier 2 — meaningful capability upgrades
6. **Attachment & header analysis**: parse uploaded `.eml` files (Python `email` module) to check SPF/DKIM/DMARC-related headers (`Authentication-Results`), `Reply-To` vs `From` mismatch — the single strongest real-world phishing signal.
7. **URL reputation & sandboxing hooks**: optional VirusTotal / urlscan.io lookup behind the same "enabled-by-env-var, fallback-if-fails" pattern as the LLM layer.
8. **Session persistence & history**: SQLite store of past analyses with diff view ("score dropped after user edited the message") and export to Markdown/PDF incident report.
9. **Streaming LLM responses**: switch the narrative to SSE streaming so the paragraph types out instead of blocking up to 20 s.
10. **Baseline profiles**: persist per-user baselines across runs (SQLite) so anomaly detection compares *this week's log* against *last 30 days* instead of only self-baseline.

### Tier 3 — architecture evolution
11. **Queue-based batch mode**: drop `POST /api/logs/analyze` payloads into a background worker (e.g., `arq`/Celery + Redis) for large log files (>100 MB), with a job-status endpoint the frontend polls.
12. **Plugin detector API**: formalize detectors as registered classes (`Detector.name`, `.run(events) -> Finding[]`) so new rules (new TLD list, BEC keyword packs, cloud audit-log formats) drop in without touching the core.
13. **Multi-tenant / auth layer**: if this ever faces real users, add API keys, per-tenant data isolation, and audit logging of *who triaged what* — for a security tool, the tool's own access trail matters.
14. **Evaluation harness**: a `tests/` corpus of labeled phishing emails and logs with planted anomalies, run on every change, reporting precision/recall per detector — prevents rule tweaks from silently regressing detection quality.
```
