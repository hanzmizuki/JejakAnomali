/* app.js — checker page controller.
 *   1. pick a mode (Mesej · Screenshot · QR · Pautan)  2. paste / upload
 *   3. plain-language verdict → reasons → what to do (buttons).
 * Network: api.js · DOM: render.js · motion: motion.js · chrome: shell.js */
import { checkMessage, checkEml, sendFeedback, health } from "./api.js?v=21";
import { initShell, applyI18n, t, lang, onChange } from "./shell.js?v=21";
import * as render from "./render.js?v=21";
import { el, clear } from "./safe-dom.js?v=21";
import { pageRise, ringLock, revealReasons, shakeOnce, reduced } from "./motion.js?v=21";
import { shareWarning } from "./share.js?v=21";
import { toolPanel, setChecker } from "./tools.js?v=21";

const MAX_MESSAGE_BYTES = 20000;
const MODES = ["message", "shot", "qr", "link"];

const EXAMPLES = {
  bank: "PERBANKAN: Maybank2u akaun anda akan disekat dalam 24 jam. Sila sahkan identiti anda segera di http://maybank2u-secure.top/verify atau akaun anda akan ditutup secara kekal. Jangan beritahu sesiapa. -PIHAK BANK",
  parcel: "Pos Laju Malaysia: pakej anda tertahan. Bayar cukai import RM 3.50 sekarang di https://poslaju-claim.top/pay atau pakej akan dipulangkan. Segera!",
  job: "TAWARAN PEKERJAAN! Gaji lumayan RM300 sehari, kerja sampingan dari rumah. Bayar wang pendahuluan RM50 untuk daftar. Jangan beritahu sesiapa, peluang terhad!",
  safe: "Hey, are we still on for lunch tomorrow at the usual place? I'll book the table around noon. See you then!",
};

const state = { mode: "message", result: null, messageText: "", busy: false, panels: {} };
const $ = (sel) => document.querySelector(sel);

/* ---------------- AI second opinion ----------------
 * No switch: the server asks the AI on every check when it has a key.
 * We only need to know whether to say "Checking with AI…" while busy. */
let aiReady = false;
function initAi() {
  health().then((h) => { aiReady = !!h.llm_enabled; }).catch(() => { /* unreachable: plain label */ });
}

/* ---------------- notices ---------------- */
let noticeTimer = null;
function showNotice(text, kind = "warn") {
  const host = clear($("#notice-host"));
  host.append(el("div", { class: `notice ${kind === "warn" ? "" : kind}`, role: kind === "ok" ? "status" : "alert" }, el("p", {}, text)));
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => clear(host), 6000);
}

/* ---------------- modes (tiles = tabs) ---------------- */
function setMode(mode, { focus = false } = {}) {
  if (!MODES.includes(mode)) mode = "message";
  state.mode = mode;
  for (const m of MODES) {
    const tab = $(`#mode-${m}`);
    const panel = $(`#panel-${m}`);
    const on = m === mode;
    tab.setAttribute("aria-selected", String(on));
    tab.tabIndex = on ? 0 : -1;
    panel.hidden = !on;
  }
  if (mode !== "message" && !state.panels[mode]) mountTool(mode);
  $("#check-cta").hidden = mode !== "message";
  const step2 = $("#step2-text");
  step2.dataset.i18n = `check.step2.${mode}`;
  step2.textContent = t(`check.step2.${mode}`);
  if (focus) $(`#mode-${mode}`).focus();
  const url = new URL(location.href);
  if (mode === "message") url.searchParams.delete("mode"); else url.searchParams.set("mode", mode);
  history.replaceState(null, "", url);
}

function mountTool(mode) {
  const host = clear($(`#panel-${mode}`));
  const panel = toolPanel(mode);
  state.panels[mode] = panel;
  host.append(panel);
}

function wireModes() {
  const tiles = [...document.querySelectorAll("#mode-tiles [role=tab]")];
  tiles.forEach((tile, i) => {
    tile.addEventListener("click", () => setMode(tile.dataset.mode));
    tile.addEventListener("keydown", (e) => {
      const keys = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
      if (e.key in keys) {
        e.preventDefault();
        const next = tiles[(i + keys[e.key] + tiles.length) % tiles.length];
        setMode(next.dataset.mode, { focus: true });
      } else if (e.key === "Home" || e.key === "End") {
        e.preventDefault();
        setMode(tiles[e.key === "Home" ? 0 : tiles.length - 1].dataset.mode, { focus: true });
      }
    });
  });
}

/* ---------------- message input ---------------- */
function updateCount() {
  const n = $("#message-input").value.length;
  $("#char-count").textContent = n ? `${n.toLocaleString()} / 20,000` : "";
}

function wireInput() {
  const input = $("#message-input");
  input.addEventListener("input", updateCount);
  input.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); runCheck(input.value); }
  });
  $("#check-btn").addEventListener("click", () => runCheck(input.value));
  $("#paste-btn").addEventListener("click", async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) { input.value = text.slice(0, MAX_MESSAGE_BYTES); updateCount(); }
    } catch {
      showNotice(t("error.paste"));
    }
    input.focus();
  });
  $("#clear-btn").addEventListener("click", () => {
    input.value = "";
    updateCount();
    resetResult();
    input.focus();
  });
  document.querySelectorAll("[data-example]").forEach((chip) => chip.addEventListener("click", () => {
    input.value = EXAMPLES[chip.dataset.example] || "";
    updateCount();
    input.focus();
  }));
  $("#eml-input").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    e.target.value = "";
    if (file) runCheck(null, file);
  });

  // paste an image anywhere → screenshot reader (or the QR reader if that tab is open)
  document.addEventListener("paste", (e) => {
    const item = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
    if (!item) return;
    e.preventDefault();
    const target = state.mode === "qr" ? "qr" : "shot";
    setMode(target);
    state.panels[target].handleFile(item.getAsFile());
  });

  // screenshot / QR / link tools hand their text to the same checker
  setChecker((text) => {
    input.value = text.slice(0, MAX_MESSAGE_BYTES);
    updateCount();
    runCheck(input.value);
  });
}

/* ---------------- verdict + results ---------------- */
function showVerdict(stateName, result = null) {
  const host = clear($("#verdict-host"));
  const panel = render.verdictPanel(stateName, result);
  host.append(panel);
  return panel;
}

function setBusy(busy) {
  state.busy = busy;
  const btn = $("#check-btn");
  btn.disabled = busy;
  btn.classList.toggle("is-busy", busy);
  $("#check-label").textContent = t(busy ? (aiReady ? "ai.checking" : "action.checking") : "action.check");
  $("#result-host").setAttribute("aria-busy", String(busy));
}

document.addEventListener("ja:tool-result", () => resetResult());

function resetResult() {
  state.result = null;
  clear($("#result-host"));
  showVerdict("idle");
}

async function runCheck(message, emlFile = null) {
  if (state.busy) return;
  if (emlFile) {
    if (emlFile.size > 5 * 1024 * 1024) { showNotice(t("error.limit")); return; }
    state.messageText = "";
  } else {
    if (!message || !message.trim()) { showNotice(t("result.empty")); $("#message-input").focus(); return; }
    if (new Blob([message]).size > MAX_MESSAGE_BYTES) { showNotice(t("error.limit")); return; }
    state.messageText = message;
  }

  setBusy(true);
  clear($("#result-host"));
  showVerdict("busy");
  scrollToVerdict();

  try {
    const result = emlFile ? await checkEml(emlFile, lang()) : await checkMessage(message, lang());
    state.result = result;
    renderResult(result);
    saveHistory(result, emlFile ? `(${emlFile.name || ".eml"})` : message);
  } catch (err) {
    showVerdict("idle");
    $("#result-host").append(render.errorPanel(
      err.status === 413 ? t("error.limit")
        : (err.code && err.message) ? err.message   // server's specific, localised hint
        : t("error.generic"),
      () => runCheck(emlFile ? null : $("#message-input").value, emlFile)));
  } finally {
    setBusy(false);
  }
}

function renderResult(result, animate = true) {
  const verdict = showVerdict("done", result);
  const host = clear($("#result-host"));
  host.append(
    render.reasonsPanel(result),
    render.layersPanel(result) || el("span", { hidden: true }),
    render.aiPanel(result) || el("span", { hidden: true }),
    render.whatToDoPanel(result, { onShare, onNew: newCheck }),
    render.originalMessage(result, state.messageText) || el("span", { hidden: true }),
    render.techDetails(result),
    // reports need the text; an uploaded .eml has none on this page
    state.messageText ? render.feedbackPanel(result, (expected) => sendFeedback(state.messageText, expected, lang()))
      : el("span", { hidden: true }),
    el("button", { type: "button", class: "btn btn-ghost btn-block", onclick: newCheck },
      el("span", { "data-icon": "refresh" }), t("action.newCheck")));
  applyI18n(host);

  ringLock(verdict.querySelector(".ring-wrap"), result.overall_score);
  if (!animate) return;
  revealReasons(host.querySelectorAll(".reason"));
  if (result.level === "scam") shakeOnce(verdict.querySelector(".verdict-title"));
  pageRise("#result-host > .card");
}

function scrollToVerdict() {
  if (matchMedia("(min-width: 1024px)").matches) return;  // side-by-side on desktop
  $("#verdict-host").scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
}

function newCheck() {
  resetResult();
  setMode("message");
  const input = $("#message-input");
  input.value = "";
  updateCount();
  input.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "center" });
  input.focus({ preventScroll: true });
}

async function onShare() {
  if (!state.result) return;
  const outcome = await shareWarning(state.result, render.labelOf(state.result), t("result.why"));
  if (outcome === "copied") showNotice(t("shared.copied"), "ok");
  else if (outcome === "failed") showNotice(t("error.generic"), "error");
}

/* history lives only in this browser (localStorage), max 20 entries */
function saveHistory(result, sourceText) {
  try {
    const history = JSON.parse(localStorage.getItem("ja.history") || "[]");
    history.unshift({
      at: new Date().toISOString(),
      score: result.overall_score,
      level: result.level,
      label_ms: result.label_ms,
      label_en: result.label_en,
      kind: state.mode,
      preview: String(sourceText).slice(0, 120),
    });
    localStorage.setItem("ja.history", JSON.stringify(history.slice(0, 20)));
  } catch { /* storage full/blocked — history is best-effort */ }
}

function relabel() {
  // tools have their own strings: rebuild idle ones in the new language
  for (const m of Object.keys(state.panels)) {
    if (m === state.mode) mountTool(m); else delete state.panels[m];
  }
  setMode(state.mode);
  if (state.result) renderResult(state.result, false);
  else if (!state.busy) showVerdict("idle");
  updateCount();
}

async function boot() {
  wireModes();
  wireInput();
  await initShell();
  initAi();
  onChange(relabel);
  setMode(new URLSearchParams(location.search).get("mode") || "message");
  showVerdict("idle");
  pageRise("#main .card, #verdict-host .verdict");
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
