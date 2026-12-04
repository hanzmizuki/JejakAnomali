# JejakAnomali — Design System (Master)

> The single source of truth for how JejakAnomali looks and behaves.
> Any page, component or contributor (human or AI) follows this file.
> Page-specific rules live in `design-system/pages/<page>.md` and override this file only where they say so.

## 1. Design brief (the prompt)

Build a **Malaysian anti-scam checker that anyone can use in 10 seconds** — a teenager, a busy office worker,
or a 70-year-old makcik on a cheap Android phone. The look borrows from premium **cyber-security dashboards**
(deep charcoal panels, one neon-green accent, glassy cards, a glowing scanner ring) so it feels trustworthy and
modern, but the **words and flow are as simple as a bank ATM**:

1. *What do you want to check?* (Message · Screenshot · QR · Link) — big tiles, icon + word.
2. *Paste / upload it.* — one big box, one big green button.
3. *Answer in plain language.* — a coloured verdict you understand without reading ("JANGAN KLIK"),
   then 3 short reasons, then what to do with one-tap buttons (call 997, check Semak Mule, warn family).

Principles, in priority order:
1. **Understandable by all ages.** Plain BM/EN, no jargon on the main path; tech detail is folded away.
2. **Colour is never the only signal.** Every verdict = colour + icon + word + score.
3. **Mobile first.** 360px phones are the primary target; desktop becomes a two-column dashboard.
4. **Private and safe by design.** Nothing leaves the device except the text being checked; strict CSP.
5. **Calm, not scary.** Red is reserved for real danger; motion is short and purposeful.

## 2. Tokens

### Colour (dark is default; light theme mirrors every token)
| Token | Dark | Light | Use |
|---|---|---|---|
| `--bg` | `#070A09` | `#F3F6F4` | page |
| `--surface-1` | `#0D1210` | `#FFFFFF` | cards |
| `--surface-2` | `#131A17` | `#EEF3F0` | inputs, nested panels |
| `--surface-3` | `#1A231F` | `#E3EAE6` | hover, chips |
| `--border` | `rgba(255,255,255,.07)` | `rgba(10,30,20,.10)` | hairlines |
| `--text` | `#F1F5F2` | `#0A1510` | body |
| `--text-2` | `#A7B3AD` | `#3F4D46` | secondary |
| `--text-3` | `#7D8A83` | `#5E6B64` | captions (≥4.5:1) |
| `--accent` | `#2CF58A` | `#06894A` | brand / primary action |
| `--on-accent` | `#03140A` | `#FFFFFF` | text on accent |
| `--safe` | `#2CF58A` | `#06894A` | verdict: safe |
| `--caution` | `#FFC542` | `#9A6400` | verdict: be careful |
| `--likely` | `#FF8B3D` | `#B4480A` | verdict: likely scam |
| `--scam` | `#FF4D61` | `#C21D33` | verdict: scam |

No purple/pink gradients. Accent glow = `0 0 0 1px accent/30%, 0 8px 40px -8px accent/35%`, used on **one** element per view.

### Type
- UI: **Plus Jakarta Sans** (self-hosted 400–800). Numbers/score: **JetBrains Mono**.
- Base size **17px** (not 16 — older readers), line-height 1.55. Never below 13px.
- User text-size setting multiplies everything: `--step` = 1 / 1.15 / 1.3.
- Scale: display `clamp(2rem, 6vw, 3.4rem)` · h1 `1.75rem` · h2 `1.3rem` · h3 `1.08rem` · small `0.86rem`.

### Space, shape, motion
- Spacing 4-pt: 4 8 12 16 20 24 32 40 56 72.
- Radius: 12 (controls) · 18 (cards) · 26 (hero panels) · pill.
- Touch targets **≥ 48px** high, 8px apart.
- Motion 150–300ms, `cubic-bezier(.16,1,.3,1)`; only transform/opacity; off with `prefers-reduced-motion` or the in-app toggle.

## 3. Layout
- **Mobile (<768px):** slim top bar (logo, A+, theme, BM/EN) + **bottom tab bar** (Utama · Semak · Sejarah · Belajar · Tetapan), Semak is the raised centre button. Content single column, 16px gutters, safe-area padding.
- **Tablet (768–1023px):** same, wider gutters, 2-column grids.
- **Desktop (≥1024px):** left **sidebar rail** (logo, nav, "Kena scam? 997" help card, Mod Pro link) + top bar + content max 1200px. Checker becomes a two-column dashboard (input left, scanner/result right).
- Shell (header, sidebar, tab bar, footer) is rendered once by `js/shell.js` — pages only contain their own `<main>`.

## 4. Components
`btn` (primary/secondary/ghost/danger, `lg`, `block`) · `card` (+ `card-glow`) · `tile` (big selectable option) ·
`seg` (segmented control) · `switch` · `chip` · `badge[data-level]` · `stat` (dashboard number tile) ·
`verdict` (banner: icon + headline + sub + score) · `ring` (scanner gauge) · `reason` · `steps` · `notice`.
All interactive elements: visible focus ring (`--accent`, 3px), hover + pressed (scale .98) states, `cursor:pointer`.

## 5. Content rules
- Verdict headlines (BM): Selamat · Berhati-hati · Berkemungkinan penipuan · PENIPUAN — JANGAN KLIK.
- Reasons ≤ 15 words, start with what the scammer is doing ("Ia minta TAC…").
- Every result ends with an action the user can take now (button, not text).
- Emergency numbers are tappable links: `tel:997`, `https://semakmule.rmp.gov.my`.

## 6. Accessibility & security checklist (every page)
- [ ] Contrast ≥ 4.5:1 text, ≥ 3:1 UI, both themes
- [ ] Keyboard: tab order = visual order, focus visible, tabs/segmented controls use arrow keys
- [ ] Labels on every input (not placeholder-only); icon-only buttons have `aria-label`
- [ ] `aria-live` on results and status; verdict also as text
- [ ] No horizontal scroll at 360px; layout checked at 360 / 768 / 1024 / 1440
- [ ] `prefers-reduced-motion` respected
- [ ] No inline `style`/`script`, no CDNs, no `innerHTML` with user data (CSP: `script-src 'self'`)
- [ ] Untrusted text only via `textContent`; links in results are defanged, never clickable

## 7. Where things live (frontend)
| File | Job |
|---|---|
| `css/tokens.css` | colours, type, spacing, radii (dark + light) |
| `css/base.css` | reset, focus ring, utilities, reduced motion |
| `css/layout.css` | app shell: top bar, sidebar rail, bottom tab bar, footer |
| `css/components.css` | btn, card, tile, seg, switch, chip, badge, stat, verdict, ring, reason, notice, tools; `[data-level]` → `--level` mapping is **last** |
| `css/pages.css` | per-page layouts (landing, checker, history, learn, settings, pro) |
| `js/prefs-early.js` | classic script in `<head>`: applies theme / text size before first paint |
| `js/shell.js` | renders the chrome, owns prefs (theme, A/A+/A++, BM/EN, motion), fills `[data-i18n]` and `[data-icon]` |
| `js/app.js` | checker: mode tiles (tabs), input, verdict, results |
| `js/render.js` | DOM builders for verdict, reasons, actions, message, tech details |
| `js/tools.js` | screenshot OCR, QR, link panels (hand text to the checker) |
| `js/pages.js` + `js/learn-data.js` | history, learn, settings |
| `i18n/ms.json`, `i18n/en.json` | every visible string, same keys in both |

Static HTML uses `<span data-icon="name">` for icons and `data-i18n="key"` for text. Bump `?v=` on every asset when shipping CSS/JS changes.
