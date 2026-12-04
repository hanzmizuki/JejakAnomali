/* app.js — Simple mode controller: paste → check → verdict flow.
 * Uses api.js for network, render.js for DOM, motion.js for animation. */
import { checkMessage, checkEml } from "./api.js?v=4";
import { init as i18nInit, t, lang, setLang, onChange } from "./i18n.js";
import * as render from "./render.js?v=4";
import { el, clear } from "./safe-dom.js?v=4";
import { pageRise, ringScanning, ringLock, revealReasons, shakeOnce } from "./motion.js?v=4";
import { shareWarning } from "./share.js?v=4";

const MAX_MESSAGE_BYTES = 20000;

const EXAMPLES = {
  bank: "PERBANKAN: Maybank2u akaun anda akan disekat dalam 24 jam. Sila sahkan identiti anda segera di http://maybank2u-secure.top/verify atau akaun anda akan ditutup secara kekal. Jangan beritahu sesiapa. -PIHAK BANK",
  parcel: "Pos Laju Malaysia: pakej anda tertahan. Bayar cukai import RM 3.50 sekarang di https://poslaju-claim.top/pay atau pakej akan dipulangkan. Segera!",
  job: "TAWARAN PEKERJAAN! Gaji lumayan RM300 sehari, kerja sampingan dari rumah. Bayar wang pendahuluan RM50 untuk daftar. Jangan beritahu sesiapa, peluang terhad!",
  safe: "Hey, are we still on for lunch tomorrow at the usual place? I'll book the table around noon. See you then!",
};

const state = {
  result: null,
  messageText: "",
  scanning: false,
  currentAnim: null,
};

const $ = (sel) => document.querySelector(sel);

function initTheme() {
  const saved = localStorage.getItem("ja.theme");
  if (saved) document.documentElement.dataset.theme = saved;
  else if (matchMedia("(prefers-color-scheme: light)").matches)
    document.documentElement.dataset.theme = "light";

  const step = parseInt(localStorage.getItem("ja.textsize") || "1", 10);
  document.documentElement.style.setProperty("--step", String(step));

  if (localStorage.getItem("ja.anim") === "off") document.body.dataset.anim = "off";
}

function wireControls() {
  const input = $("#message-input");
  const checkBtn = $("#check-btn");

  $("#paste-btn").addEventListener("click", async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) input.value = text.slice(0, MAX_MESSAGE_BYTES);
      input.focus();
    } catch {
      showNotice(t("error.paste"));
      input.focus();
    }
  });

  const chips = document.querySelectorAll("[data-example]");
  chips.forEach((chip) => chip.addEventListener("click", () => {
    input.value = EXAMPLES[chip.dataset.example] || "";
    input.focus();
  }));

  $("#eml-input").addEventListener("change", async (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    runCheck(null, file);
  });

  checkBtn.addEventListener("click", () => runCheck(input.value));
  input.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") runCheck(input.value);
  });

  $("#clear-btn").addEventListener("click", () => {
    input.value = "";
    resetResult();
    input.focus();
  });

  $("#lang-btn").addEventListener("click", () => {
    setLang(lang() === "ms" ? "en" : "ms");
  });
  $("#theme-btn").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("ja.theme", next);
  });
  $("#textsize-btn").addEventListener("click", () => {
    const cur = parseInt(localStorage.getItem("ja.textsize") || "1", 10);
    const next = cur >= 3 ? 1 : cur + 1;
    localStorage.setItem("ja.textsize", String(next));
    document.documentElement.style.setProperty("--step", String(next));
  });
}

function showNotice(text) {
  const host = $("#notice-host");
  clear(host);
  host.append(el("div", { class: "notice", role: "alert" }, el("p", {}, text)));
  setTimeout(() => clear(host), 5000);
}

function setBusy(busy) {
  state.scanning = busy;
  const btn = $("#check-btn");
  btn.disabled = busy;
  btn.textContent = busy ? t("action.checking") : t("action.check");
}

function resetResult() {
  state.result = null;
  const host = $("#result-host");
  if (host) host.removeAttribute("aria-busy");
  clear(host);
  const idle = renderHeroRing();
  if (idle) state.currentAnim = ringScanning(idle.querySelector(".ring-dots"));
}

async function runCheck(message, emlFile = null) {
  if (state.scanning) return;

  if (emlFile) {
    if (emlFile.size > 5 * 1024 * 1024) { showNotice(t("error.limit")); return; }
  } else {
    if (!message || !message.trim()) { showNotice(t("result.empty")); return; }
    if (new Blob([message]).size > MAX_MESSAGE_BYTES) { showNotice(t("error.limit")); return; }
    state.messageText = message;
  }

  setBusy(true);
  const host = $("#result-host");
  clear(host);

  // scanning state: the hero ring itself spins; stop any previous loop
  if (state.currentAnim) { state.currentAnim.pause(); state.currentAnim = null; }
  const ring = renderHeroRing(null);
  if (ring) {
    host.setAttribute("aria-busy", "true");
    state.currentAnim = ringScanning(ring.querySelector(".ring-dots")) || state.currentAnim;
  }

  try {
    const result = emlFile
      ? await checkEml(emlFile, lang())
      : await checkMessage(message, lang(), null);
    state.result = result;
    renderResult(result);
    saveHistory(result, emlFile ? "(.eml)" : message);
  } catch (err) {
    clear(host);
    host.append(render.errorPanel(
      err.status === 413 ? t("error.limit")
        : (err.code && err.message) ? err.message   // server's specific, localised hint
        : t("error.generic"),
      () => runCheck(emlFile ? null : $("#message-input").value, emlFile)));
  } finally {
    setBusy(false);
  }
}

function renderResult(result) {
  const host = $("#result-host");
  clear(host);
  host.removeAttribute("aria-busy");

  const ring = renderHeroRing(result);
  const grid = el("div", { class: "result-grid" },
    el("div", { class: "rg-left stack" },
      render.verdictCard(result),
      render.reasonsPanel(result)),
    el("div", { class: "rg-right stack" },
      render.whatToDoPanel(result),
      render.shareButton(result, onShare),
      render.helpPanel()));

  host.append(grid, el("div", { class: "stack" },
    render.originalMessage(result, state.messageText),
    render.techDetails(result),
    el("button", { class: "btn btn-ghost", onclick: () => {
      resetResult();
      $("#message-input").focus();
    } }, "↺ ", t("action.newCheck"))));

  // motion: lock ring, reveal reasons, one gentle shake for scam verdicts
  if (state.currentAnim) { state.currentAnim.pause(); state.currentAnim = null; }
  ringLock(ring, result.overall_score, result.level);
  revealReasons(host.querySelectorAll(".reason"));
  if (result.level === "scam") shakeOnce(host.querySelector(".verdict-badge"));
  pageRise("#result-host .card");
}

async function onShare() {
  if (!state.result) return;
  const label = lang() === "ms" ? state.result.label_ms : state.result.label_en;
  const outcome = await shareWarning(state.result, label, t("result.why"));
  if (outcome === "copied") showNotice(t("shared.copied"));
}

function saveHistory(result, sourceText) {
  try {
    const history = JSON.parse(localStorage.getItem("ja.history") || "[]");
    history.unshift({
      at: new Date().toISOString(),
      score: result.overall_score,
      level: result.level,
      label: lang() === "ms" ? result.label_ms : result.label_en,
      preview: String(sourceText).slice(0, 80),
    });
    localStorage.setItem("ja.history", JSON.stringify(history.slice(0, 20)));
  } catch { /* storage full/blocked — history is best-effort */ }
}

function relabel() {
  // re-render current result in the new language
  if (state.result) renderResult(state.result);
}

function renderHeroRing(result = null) {
  const host = $("#hero-ring");
  if (!host) return null;
  clear(host);
  const ring = render.scannerRing(result);
  host.append(ring);
  return ring;
}

async function boot() {
  initTheme();
  wireControls();
  await i18nInit();
  onChange(relabel);
  const idleRing = renderHeroRing();
  if (idleRing) {
    // gentle idle orbit on the hero ring; stops on first check
    state.currentAnim = ringScanning(idleRing.querySelector(".ring-dots"));
  }
  pageRise("main .card");
}

document.addEventListener("DOMContentLoaded", boot);
