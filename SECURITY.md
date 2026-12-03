# Security Policy — JejakAnomali

## Threat model

JejakAnomali processes **hostile input by design**: the pasted message is
treated as an attacker-controlled document. The assets we protect:

| Asset | Threat | Mitigation |
|---|---|---|
| User's pasted message | exfiltration, storage | No DB, no logging of content, stateless analysis, LLM off by default and opt-in |
| User's browser | XSS via pasted text | DOM built only via `textContent`/`createElement` (`frontend/js/safe-dom.js`); highlights split text at server offsets; strict CSP `script-src 'self'` with zero inline scripts |
| Server | SSRF / tracking | The server **never fetches, resolves, or visits** any URL from user input — links are only string-parsed |
| Server | DoS via regex/size | Linear-scan regexes, 20 KB message / 5 MB log caps (413 on both client and server), CSV field-size limit, per-IP rate limits (30/min check, 10/min logs) |
| Verdict integrity | prompt injection | Score is computed **before** and independently of the LLM; LLM output is validated (no verdict-contradicting phrases, no URLs, length cap) and replaced by the template otherwise |
| Analyst's spreadsheet | CSV formula injection | Exported cells starting with `= + - @` are prefixed with `'` |
| LLM secret | leakage | Key lives only in env/`.env` (git-ignored); never returned in API responses |

## Prompt-injection defence (detail)

1. The risk score and verdict level come from deterministic rules — the LLM
   never sees the scoring step and cannot alter its output.
2. The untrusted message is sent to the LLM wrapped in `<untrusted>`
   delimiters and labelled as data-only.
3. The system prompt states the findings are authoritative.
4. Returned text is checked for: verdict-contradicting phrases ("this
   message is safe", "tiada risiko", …), raw URLs, and excessive length.
   Any hit → deterministic template fallback.
5. 15-second timeout → template fallback.

Tested in `tests/test_security.py::test_prompt_injection_still_flagged`
(the exact demo payload from the product brief).

## Reporting a vulnerability

Please open a private security advisory (GitHub → Security → Advisories) or
email the maintainer. Do not open a public issue for vulnerabilities.
We aim to respond within 72 hours.

## Hardening checklist (implemented)

- [x] CSP: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'`
- [x] `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, HSTS when HTTPS
- [x] No inline scripts/styles; no third-party CDNs (anime.js vendored, checksum in `frontend/vendor/README.md`)
- [x] Same-origin only by default; CORS allowlist via env
- [x] Generic error responses; message content never logged (metadata only)
- [x] OpenAPI docs disabled in production (`DOCS_ENABLED=false`)
- [x] Docker: non-root user, no runtime writes
- [x] Pinned `requirements.txt`; run `pip-audit` in CI
- [x] ReDoS regression tests with adversarial strings
