/* pages.js — small shared controller for history / learn / settings pages. */
import { init as i18nInit, t, lang, setLang, onChange } from "./i18n.js";
import { el, clear } from "./safe-dom.js?v=4";
import { icon } from "./icons.js?v=4";
import { pageRise } from "./motion.js?v=4";

function initChrome() {
  const saved = localStorage.getItem("ja.theme");
  if (saved) document.documentElement.dataset.theme = saved;
  else if (matchMedia("(prefers-color-scheme: light)").matches)
    document.documentElement.dataset.theme = "light";
  document.documentElement.style.setProperty("--step", localStorage.getItem("ja.textsize") || "1");
}

function setupSettingsPage() {
  const applyAll = () => {
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      node.textContent = t(node.dataset.i18n);
    });
    const langBtn = document.querySelector("#lang-btn");
    if (langBtn) langBtn.textContent = lang() === "ms" ? "EN" : "BM";
  };

  const themeBtn = document.querySelector("#theme-btn");
  if (themeBtn) themeBtn.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("ja.theme", next);
    const themeToggle = document.querySelector("#setting-anim-theme");
    if (themeToggle) themeToggle.checked = next === "light";
  });

  const sizeBtn = document.querySelector("#textsize-btn");
  if (sizeBtn) sizeBtn.addEventListener("click", () => {
    const cur = parseInt(localStorage.getItem("ja.textsize") || "1", 10);
    const next = cur >= 3 ? 1 : cur + 1;
    localStorage.setItem("ja.textsize", String(next));
    document.documentElement.style.setProperty("--step", String(next));
    const sizeSel = document.querySelector("#setting-size");
    if (sizeSel) sizeSel.value = String(next);
  });

  const langBtn = document.querySelector("#lang-btn");
  if (langBtn) langBtn.addEventListener("click", () => {
    setLang(lang() === "ms" ? "en" : "ms");
  });

  onChange(applyAll);
  return applyAll;
}

async function boot() {
  initChrome();
  await i18nInit();

  // ---- history page ----
  const historyHost = document.querySelector("#history-list");
  if (historyHost) {
    clear(historyHost);
    let history = [];
    try { history = JSON.parse(localStorage.getItem("ja.history") || "[]"); } catch {}
    if (!history.length) {
      historyHost.append(el("p", { class: "disclaimer" }, t("history.empty")));
    } else {
      historyHost.append(...history.map((h) =>
        el("div", { class: "card stack history-card", "data-level": h.level },
          el("div", { class: "history-row" },
            el("span", { class: "verdict-badge", "data-level": h.level },
              el("span", { class: "v-icon" }, icon(levelIcon(h.level), 18)),
              el("span", {}, `${h.score} · ${h.label}`)),
            el("span", { class: "disclaimer" }, new Date(h.at).toLocaleString())),
          el("p", { class: "disclaimer mb0" }, h.preview || "(.eml)"))));
    }
    const clearBtn = document.querySelector("#clear-history");
    if (clearBtn) clearBtn.addEventListener("click", () => {
      localStorage.removeItem("ja.history");
      clear(historyHost);
      historyHost.append(el("p", { class: "disclaimer" }, t("history.empty")));
    });
  }

  // ---- settings page wiring ----
  const sizeSel = document.querySelector("#setting-size");
  if (sizeSel) {
    sizeSel.value = localStorage.getItem("ja.textsize") || "1";
    sizeSel.addEventListener("change", () => {
      localStorage.setItem("ja.textsize", sizeSel.value);
      document.documentElement.style.setProperty("--step", sizeSel.value);
    });
  }
  const langSel = document.querySelector("#setting-lang");
  if (langSel) {
    langSel.value = lang();
    langSel.addEventListener("change", () => setLang(langSel.value));
  }
  const themeToggle = document.querySelector("#setting-theme");
  if (themeToggle) {
    themeToggle.checked = document.documentElement.dataset.theme === "light";
    themeToggle.addEventListener("change", () => {
      const next = themeToggle.checked ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("ja.theme", next);
    });
  }
  const animToggle = document.querySelector("#setting-anim");
  if (animToggle) {
    animToggle.checked = document.body.dataset.anim === "off";
    animToggle.addEventListener("change", () => {
      document.body.dataset.anim = animToggle.checked ? "off" : "on";
      localStorage.setItem("ja.anim", animToggle.checked ? "off" : "on");
    });
  }

  const applyAll = setupSettingsPage();
  applyAll();
  pageRise("main .card");
}

document.addEventListener("DOMContentLoaded", boot);

function levelIcon(level) {
  return { safe: "check-circle", caution: "alert", likely: "alert", scam: "alert-octagon" }[level] || "alert";
}
