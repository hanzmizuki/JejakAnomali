/* pages.js — controller for the history, learn and settings pages. */
import { initShell, getPrefs, setTheme, setTextSize, setAnim, setLang, t, lang, onChange } from "./shell.js?v=20";
import { el, clear } from "./safe-dom.js?v=20";
import { icon } from "./icons.js?v=20";
import { pageRise } from "./motion.js?v=20";
import { SCAMS, RULES } from "./learn-data.js?v=20";
import { mountCourse, relabelCourse } from "./course.js?v=21";

const $ = (sel) => document.querySelector(sel);
const levelIcon = (level) => ({ safe: "check-circle", caution: "alert", likely: "alert", scam: "alert-octagon" }[level] || "info");
const KIND_ICON = { message: "message", shot: "image", qr: "qr", link: "link" };

/* ---------------- history ---------------- */
function readHistory() {
  try { return JSON.parse(localStorage.getItem("ja.history") || "[]"); } catch { return []; }
}

function stat(label, value, iconName, level) {
  return el("div", { class: "stat", "data-level": level || null },
    el("span", { class: "stat-label" }, icon(iconName, 16), label),
    el("span", { class: "stat-value" }, String(value)));
}

function renderHistory() {
  const list = $("#history-list");
  const stats = $("#history-stats");
  if (!list) return;
  const items = readHistory();
  clear(list); clear(stats);

  const count = (lv) => items.filter((h) => lv.includes(h.level)).length;
  stats.append(
    stat(t("history.total"), items.length, "list"),
    stat(t("history.scams"), count(["likely", "scam"]), "alert-octagon", "scam"),
    stat(t("history.careful"), count(["caution"]), "alert", "caution"),
    stat(t("history.safe"), count(["safe"]), "check-circle", "safe"));

  $("#clear-history").hidden = !items.length;
  if (!items.length) {
    list.append(el("div", { class: "empty" },
      el("span", { class: "ico-box" }, icon("history", 28)),
      el("p", {}, t("history.empty")),
      el("a", { class: "btn btn-primary", href: "/check.html" }, icon("search", 20), t("landing.cta"))));
    return;
  }
  const fmt = new Intl.DateTimeFormat(lang() === "ms" ? "ms-MY" : "en-MY", { dateStyle: "medium", timeStyle: "short" });
  list.append(el("ul", { class: "list" }, items.map((h) => {
    const label = (lang() === "ms" ? h.label_ms : h.label_en) || h.label || "";
    return el("li", { class: "list-row", "data-level": h.level },
      el("span", { class: "ico-box", "aria-hidden": "true" }, icon(KIND_ICON[h.kind] || "message", 22)),
      el("div", { class: "list-row-body" },
        el("div", { class: "list-row-top" },
          el("span", { class: "badge", "data-level": h.level }, icon(levelIcon(h.level), 14), label),
          el("span", { class: "mono small muted" }, `${h.score}/100`)),
        el("p", { class: "list-row-preview" }, h.preview || "—"),
        el("p", { class: "list-row-meta" }, (() => { try { return fmt.format(new Date(h.at)); } catch { return ""; } })())));
  })));
}

function setupHistory() {
  if (!$("#history-list")) return;
  renderHistory();
  $("#clear-history").addEventListener("click", () => {
    if (!confirm(t("history.confirmClear"))) return;
    try { localStorage.removeItem("ja.history"); } catch { /* ignore */ }
    renderHistory();
  });
  onChange(renderHistory);
}

/* ---------------- learn ---------------- */
function renderLearn() {
  const rules = $("#rules-list");
  const scams = $("#scam-list");
  if (!rules) return;
  const L = lang() === "en" ? "en" : "ms";
  clear(rules).append(...RULES.map((r) => el("li", {},
    el("div", {}, el("strong", {}, r[L][0]), el("p", {}, r[L][1])))));
  clear(scams).append(...SCAMS.map((s) => el("article", { class: "card scam-card" },
    el("div", { class: "card-head" },
      el("span", { class: "ico-box", "data-level": "likely", "aria-hidden": "true" }, icon(s.icon, 22)),
      el("h3", {}, s[L].t)),
    el("p", { class: "muted" }, s[L].how),
    el("p", { class: "say" }, s[L].say),
    el("p", { class: "do" }, icon("check-circle", 18), el("span", {}, s[L].do)))));
}

/* ---------------- settings ---------------- */
function syncSettings() {
  const p = getPrefs();
  const mark = (id, value) => document.querySelectorAll(`#${id} [role=radio]`).forEach((b) => {
    const on = b.dataset.value === String(value);
    b.setAttribute("aria-checked", String(on));
    b.tabIndex = on ? 0 : -1;
  });
  mark("seg-lang", p.lang);
  mark("seg-size", p.size);
  mark("seg-theme", p.theme);
  const anim = $("#setting-anim");
  if (anim) anim.checked = p.anim === "off";
}

function wireSeg(id, apply) {
  const group = $(`#${id}`);
  if (!group) return;
  const radios = [...group.querySelectorAll("[role=radio]")];
  radios.forEach((b, i) => {
    b.addEventListener("click", () => { apply(b.dataset.value); syncSettings(); });
    b.addEventListener("keydown", (e) => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const next = radios[(i + step + radios.length) % radios.length];
      apply(next.dataset.value);
      syncSettings();
      group.querySelector(`[data-value="${next.dataset.value}"]`)?.focus();
    });
  });
}

function setupSettings() {
  if (!$("#seg-lang")) return;
  wireSeg("seg-lang", (v) => setLang(v));
  wireSeg("seg-size", (v) => setTextSize(Number(v)));
  wireSeg("seg-theme", (v) => setTheme(v));
  $("#setting-anim").addEventListener("change", (e) => setAnim(!e.target.checked));
  $("#wipe-data").addEventListener("click", () => {
    if (!confirm(t("settings.wipeConfirm"))) return;
    try {
      Object.keys(localStorage).filter((k) => k.startsWith("ja.")).forEach((k) => localStorage.removeItem(k));
    } catch { /* ignore */ }
    setTheme("dark"); setTextSize(1); setAnim(true); setLang("ms");
    syncSettings();
    const status = clear($("#wipe-status"));
    status.append(el("div", { class: "notice ok", role: "status" }, icon("check-circle", 20), el("p", {}, t("settings.wiped"))));
  });
  syncSettings();
  document.addEventListener("ja:prefs", syncSettings);
  onChange(syncSettings);
}

async function boot() {
  await initShell();
  setupHistory();
  renderLearn();
  onChange(renderLearn);
  if ($("#course-host")) { mountCourse($("#course-host")); onChange(relabelCourse); }
  setupSettings();
  pageRise("#main .card, #main .stat, .rules li, .list-row");
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
