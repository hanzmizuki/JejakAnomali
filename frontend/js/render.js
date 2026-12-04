/* render.js — DOM rendering ONLY (never calls fetch).
 * All untrusted content flows through safe-dom's el()/textContent. */
import { el, highlightedMessage } from "./safe-dom.js?v=12";
import { icon } from "./icons.js?v=12";
import { t, lang } from "./i18n.js?v=12";
import { defang, shorten } from "./defang.js?v=12";
import { SEMAK_MULE_URL, NSRC_TEL } from "./shell.js?v=12";

const SVG_NS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs = {}, children = []) {
  const n = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
  children.forEach((c) => n.append(c));
  return n;
}

export const levelIconName = (level) =>
  ({ safe: "check-circle", caution: "alert", likely: "alert", scam: "alert-octagon" }[level] || "info");

export const labelOf = (result) => (lang() === "ms" ? result.label_ms : result.label_en);

/* ---------- scanner ring (SVG, correct namespace) ---------- */
const R = 100;
const CIRC = 2 * Math.PI * R;

export function scannerRing(stateName = "idle") {
  const dots = [];
  const N = 48;
  for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2;
    dots.push(svgEl("circle", {
      cx: (130 + 122 * Math.cos(a)).toFixed(2), cy: (130 + 122 * Math.sin(a)).toFixed(2),
      r: i % 8 === 0 ? 2.8 : 1.4, fill: "currentColor", opacity: i % 8 === 0 ? 1 : 0.55,
    }));
  }
  const arc = svgEl("circle", {
    class: "ring-arc", cx: 130, cy: 130, r: R, fill: "none", "stroke-width": 12,
    "stroke-linecap": "round", transform: "rotate(-90 130 130)",
    "stroke-dasharray": CIRC.toFixed(2), "stroke-dashoffset": CIRC.toFixed(2),
  });
  arc.dataset.circ = CIRC.toFixed(2);
  const svg = svgEl("svg", { viewBox: "0 0 260 260", "aria-hidden": "true", focusable: "false" }, [
    svgEl("circle", { class: "ring-glow", cx: 130, cy: 130, r: 88 }),
    svgEl("g", { class: "ring-dots" }, dots),
    svgEl("circle", { class: "ring-track", cx: 130, cy: 130, r: R, fill: "none", "stroke-width": 12 }),
    arc,
  ]);

  let center;
  if (stateName === "done") {
    center = el("div", { class: "ring-center" },
      el("div", { class: "ring-score" }, "0"),
      el("div", { class: "ring-of" }, "/ 100"));
  } else {
    center = el("div", { class: "ring-center" },
      el("div", { class: "ring-idle-icon" }, icon(stateName === "busy" ? "search" : "shield", 44)));
  }
  return el("div", { class: `ring-wrap${stateName === "busy" ? " is-scanning" : ""}` }, svg, center);
}

/* ---------- verdict panel: idle | busy | done ---------- */
export function verdictPanel(stateName, result = null) {
  if (stateName !== "done" || !result) {
    const busy = stateName === "busy";
    return el("section", { class: "verdict", "data-state": stateName, role: "status", "aria-live": "polite" },
      scannerRing(stateName),
      el("div", { class: "verdict-text" },
        el("span", { class: "verdict-eyebrow" }, t("verdict.eyebrow")),
        el("h2", { class: "verdict-title" }, t(busy ? "verdict.busyTitle" : "verdict.idleTitle")),
        el("p", { class: "verdict-sub" }, t(busy ? "verdict.busySub" : "verdict.idleSub"))));
  }
  const level = result.level;
  const score = result.overall_score;
  const fill = el("div", { class: "meter-fill" });
  // CSSOM (not a style attribute) — allowed by the strict CSP
  requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.transform = `scaleX(${(score / 100).toFixed(3)})`; }));
  return el("section", { class: "verdict", "data-state": "done", "data-level": level, role: "status", "aria-live": "polite" },
    scannerRing("done"),
    el("div", { class: "verdict-text" },
      el("span", { class: "verdict-eyebrow" }, t("verdict.eyebrow")),
      el("h2", { class: "verdict-title" }, icon(levelIconName(level), 28), el("span", {}, labelOf(result))),
      el("p", { class: "verdict-sub" }, t(`verdict.sub.${level}`)),
      el("div", { class: "meter", role: "img", "aria-label": `${t("verdict.score")}: ${score} / 100` },
        el("div", { class: "meter-track" }, fill),
        el("div", { class: "meter-scale", "aria-hidden": "true" },
          el("span", {}, t("verdict.scaleSafe")), el("span", {}, t("verdict.scaleScam")))),
      el("p", { class: "verdict-note" }, t("result.disclaimer"))));
}

/* ---------- reasons ---------- */
function reasonIconName(r) {
  const rule = r.rule || "";
  if (rule.startsWith("spoofing") || rule.startsWith("links")) return "link";
  if (rule.includes("code") || rule.includes("credential") || rule.includes("tac") || rule.includes("otp")) return "key";
  if (rule.includes("urgency") || rule.includes("deadline")) return "clock";
  if (rule.includes("secrecy")) return "lock";
  if (rule.includes("parcel")) return "package";
  if (rule.includes("job") || rule.includes("task")) return "briefcase";
  if (rule.includes("bank") || rule.includes("payment") || rule.includes("money")) return "bank";
  if (rule.startsWith("my.")) return "flag";
  return "alert";
}

export function reasonsPanel(result) {
  const reasons = result.reasons || [];
  const level = result.level;
  const body = reasons.length
    ? el("ul", { class: "reasons" }, reasons.map((r) =>
        el("li", { class: "reason", "data-level": level === "safe" ? "caution" : level },
          el("span", { class: "r-icon", "aria-hidden": "true" }, icon(reasonIconName(r), 20)),
          el("span", { class: "reason-text" }, r.text))))
    : el("p", { class: "muted" }, t("result.noReasons"));
  return el("section", { class: "card stack", "aria-labelledby": "why-h" },
    el("div", { class: "card-head" }, el("h2", { id: "why-h" }, icon("list", 22), t("result.why"))),
    body);
}

/* ---------- what to do (always ends in buttons) ---------- */
export function whatToDoPanel(result, { onShare, onNew }) {
  const risky = result.level !== "safe";
  const recs = result.recommendations || [];
  const actions = el("div", { class: "action-row" });
  if (risky) {
    actions.append(
      el("button", { type: "button", class: "btn btn-primary", onclick: onShare }, icon("share", 20), t("action.share")),
      el("a", { class: "btn btn-secondary", href: SEMAK_MULE_URL, target: "_blank", rel: "noopener noreferrer" },
        icon("search-phone", 20), t("action.semakMule")),
      el("a", { class: "btn btn-danger", href: NSRC_TEL }, icon("phone", 20), t("action.call997")));
  } else {
    actions.append(
      el("button", { type: "button", class: "btn btn-primary", onclick: onNew }, icon("refresh", 20), t("action.newCheck")));
  }
  return el("section", { class: "card stack", "data-level": result.level, "aria-labelledby": "what-h" },
    el("div", { class: "card-head" }, el("h2", { id: "what-h" }, icon("check-circle", 22), t("result.what"))),
    recs.length
      ? el("ul", { class: "checklist" }, recs.map((r, i) =>
          el("li", {}, el("span", { class: "c-box", "aria-hidden": "true" }, String(i + 1)), el("span", {}, r))))
      : null,
    risky ? el("p", { class: "muted small" }, t("result.callHint")) : null,
    actions);
}

/* ---------- the user's message with marked parts ---------- */
export function originalMessage(result, messageText) {
  if (!messageText) return null;
  const marks = (result.reasons || []).map((r) => ({
    offset: r.offset, snippet: r.snippet, text: r.text, level: result.level === "safe" ? "caution" : result.level,
  }));
  return el("details", { class: "disclosure", open: result.level !== "safe" },
    el("summary", {}, icon("file-text", 20), t("result.message")),
    el("div", { class: "td-body stack" },
      el("p", { class: "muted small" }, t("result.messageHint")),
      highlightedMessage(messageText, marks)));
}

/* ---------- technical details (folded away) ---------- */
export function techDetails(result) {
  const body = el("div", { class: "stack" });
  for (const cat of result.categories || []) {
    body.append(el("div", { class: "cat-bar", "data-level": result.level },
      el("div", { class: "cb-head" }, el("span", {}, cat.label), el("strong", {}, `${cat.score}`)),
      el("div", { class: "cb-track" },
        el("div", { class: "cb-fill-el", style: `transform:scaleX(${(cat.score / 100).toFixed(3)})` }))));
    if (cat.findings.length) {
      body.append(el("ul", { class: "plain-list-sm" },
        cat.findings.map((f) => el("li", {}, `${f.rule} (+${f.weight}) — `, el("code", {}, f.snippet || f.detail || "")))));
    }
  }
  if ((result.links_table || []).length) {
    body.append(el("h3", {}, t("result.linksTable")));
    body.append(el("div", { class: "table-wrap" },
      el("table", { class: "data" },
        el("thead", {}, el("tr", {}, el("th", {}, "URL"))),
        // links are only ever shown defanged, never as clickable hrefs
        el("tbody", {}, result.links_table.map((l) =>
          el("tr", {}, el("td", {}, el("code", {}, defang(shorten(l.original || "", 64))))))))));
  }
  const src = result.narrative && result.narrative.source === "llm" ? t("shared.source.llm") : t("shared.source.fallback");
  return el("details", { class: "tech-details" },
    el("summary", {}, icon("chart", 20), t("result.tech")),
    el("div", { class: "td-body stack" },
      el("p", {}, (result.narrative && result.narrative.text) || "", el("span", { class: "src-badge" }, src)),
      body));
}

export function errorPanel(message, retryFn) {
  return el("section", { class: "notice error", role: "alert" },
    icon("alert", 20),
    el("div", { class: "stack-sm" },
      el("p", {}, message || t("error.generic")),
      retryFn ? el("div", {}, el("button", { type: "button", class: "btn btn-secondary", onclick: retryFn },
        icon("refresh", 18), t("action.retry"))) : null));
}
