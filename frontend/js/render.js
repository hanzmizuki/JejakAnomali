/* render.js — DOM rendering ONLY (never calls fetch).
 * All untrusted content flows through safe-dom's el()/textContent. */
import { el, clear, highlightedMessage } from "./safe-dom.js?v=4";
import { icon } from "./icons.js?v=4";
import { t, lang } from "./i18n.js";
import { defang, shorten } from "./defang.js?v=4";

const LEVELS = ["safe", "caution", "likely", "scam"];

export function verdictCard(result) {
  const label = lang() === "ms" ? result.label_ms : result.label_en;
  return el("section", { class: "card verdict-card", "data-level": result.level, "aria-live": "polite" },
    el("span", { class: "vc-icon", "aria-hidden": "true" }, icon(levelIconName(result.level), 34)),
    el("div", {},
      el("div", { class: "verdict-badge", "data-level": result.level },
        el("span", { class: "v-icon", "aria-hidden": "true" }, icon(levelIconName(result.level), 20)),
        el("span", {}, label)),
      el("p", { class: "disclaimer" }, t("result.disclaimer"))));
}

export function scannerRing(result, scanning = false) {
  const N = 36; // particle dots
  const R = 118, CX = 130, CY = 130;
  const dots = [];
  for (let i = 0; i < N; i++) {
    const a = (i / N) * Math.PI * 2;
    dots.push(el("circle", {
      class: "ring-dot", cx: CX + R * Math.cos(a), cy: CY + R * Math.sin(a),
      r: i % 6 === 0 ? 2.6 : 1.4, fill: "currentColor",
    }));
  }
  const CIRC = 2 * Math.PI * 100;
  const svgRoot = el("svg", {
    viewBox: "0 0 260 260", role: "img",
    "aria-label": `${result ? result.overall_score : ""}`,
  },
    el("g", { class: "ring-dots-g" }, dots),
    el("circle", { cx: CX, cy: CY, r: 100, fill: "none", stroke: "var(--border)", "stroke-width": 8 }),
    el("circle", {
      class: "ring-arc ring-fill-color", cx: CX, cy: CY, r: 100, fill: "none",
      stroke: "var(--level, var(--brand))", "stroke-width": 8,
      "stroke-linecap": "round", transform: "rotate(-90 130 130)",
      "stroke-dasharray": CIRC, "stroke-dashoffset": CIRC,
      class: "ring-arc-el",
    }));
  const label = result ? (lang() === "ms" ? result.label_ms : result.label_en) : t("result.scanning");
  const wrap = el("div", { class: "ring-wrap", "data-level": result ? result.level : "" },
    svgRoot,
    el("div", { class: "ring-center" },
      el("div", { class: "ring-score" }, result ? "0" : "…"),
      el("div", { class: "ring-word" }, label)));
  return wrap;
}

export function reasonsPanel(result) {
  const items = (result.reasons || []).map((r) =>
    el("li", { class: "reason", "data-level": result.level },
      el("span", { class: "r-icon", "aria-hidden": "true" }, icon(reasonIconName(r))),
      el("span", {}, r.text)));
  return el("section", { class: "stack rg-left", "aria-label": t("result.why") },
    el("h2", {}, t("result.why")),
    el("ul", { class: "stack plain-list" }, items));
}

export function whatToDoPanel(result) {
  const items = (result.recommendations || []).map((r) =>
    el("li", {}, el("span", { class: "c-box", "aria-hidden": "true" }, icon("check-circle", 16)), el("span", {}, r)));
  return el("section", { class: "stack rg-right", "data-level": result.level, "aria-label": t("result.what") },
    el("h2", {}, t("result.what")),
    el("ul", { class: "checklist" }, items));
}

export function originalMessage(result, messageText) {
  const marks = (result.reasons || []).map((r) => ({
    offset: r.offset, snippet: r.snippet, text: r.text, level: result.level,
  }));
  return el("section", { class: "card stack" },
    el("h2", {}, t("result.message")),
    el("p", { class: "disclaimer" }, t("result.messageHint")),
    highlightedMessage(messageText, marks));
}

export function shareButton(result, onClick) {
  const label = lang() === "ms" ? result.label_ms : result.label_en;
  return el("button", { class: "btn btn-primary", onclick: onClick },
    icon("share", 18), " ", t("action.share"));
}

export function techDetails(result) {
  const body = el("div", { class: "td-body stack" });

  for (const cat of result.categories || []) {
    const bar = el("div", { class: "cat-bar", "data-level": result.level },
      el("div", { class: "cb-head" },
        el("span", {}, cat.label),
        el("strong", {}, `${cat.score}`)),
      el("div", { class: "cb-track" },
        el("div", { class: "cb-fill-el", style: `transform:scaleX(${(cat.score / 100).toFixed(3)})` })));
    body.append(bar);
    if (cat.findings.length) {
      body.append(el("ul", { class: "stack plain-list-sm" },
        cat.findings.map((f) => el("li", {},
          `${f.rule} (+${f.weight}) — `,
          el("code", {}, f.snippet || f.detail || "")))));
    }
  }

  if ((result.links_table || []).length) {
    body.append(el("h3", {}, t("result.linksTable")));
    const rows = result.links_table.map((l) =>
      el("tr", {},
        el("td", {}, el("code", {}, defang(shorten(l.defanged, 48))))));
    body.append(el("div", { class: "table-wrap" },
      el("table", { class: "data" },
        el("thead", {}, el("tr", {}, el("th", {}, "URL"))),
        el("tbody", {}, rows))));
  }

  const srcLabel = result.narrative && result.narrative.source === "llm"
    ? t("shared.source.llm") : t("shared.source.fallback");
  const narrativeP = el("p", {},
    (result.narrative && result.narrative.text) || "",
    el("span", { class: "src-badge", title: result.narrative && result.narrative.model },
      srcLabel));

  return el("details", { class: "tech-details card" },
    el("summary", {}, t("result.tech")),
    el("div", { class: "td-body stack" }, narrativeP, body));
}

export function helpPanel() {
  return el("section", { class: "card stack" },
    el("h2", {}, icon("alert", 22), " ", t("help.title")),
    el("ul", { class: "checklist" },
      el("li", {}, el("span", { class: "c-box" }, icon("phone", 16)), el("span", {}, t("help.nsrc"))),
      el("li", {}, el("span", { class: "c-box" }, icon("search", 16)), el("span", {}, t("help.semakMule"))),
      el("li", {}, el("span", { class: "c-box" }, icon("bank", 16)), el("span", {}, t("help.bank")))));
}

export function errorPanel(message, retryFn) {
  return el("section", { class: "notice stack", role: "alert" },
    el("p", {}, message || t("error.generic")),
    el("button", { class: "btn btn-secondary", onclick: retryFn }, icon("refresh", 18), " ", t("action.retry")));
}

function levelIconName(level) {
  return { safe: "check-circle", caution: "alert", likely: "alert", scam: "alert-octagon" }[level] || "alert";
}

function reasonIconName(r) {
  const rule = r.rule || "";
  if (rule.startsWith("spoofing") || rule.startsWith("links")) return "link";
  if (rule.startsWith("my.")) return "flag";
  if (rule.includes("credential")) return "key";
  if (rule.includes("urgency")) return "clock";
  if (rule.includes("secrecy")) return "lock";
  return "alert";
}
