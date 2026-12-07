/* shell.js — renders the app chrome ONCE for every page and owns user prefs.
 *   mobile : top bar (logo + A+ / theme / BM-EN) + bottom tab bar
 *   desktop: sidebar rail (nav, Mod Pro, "Kena scam? 997") + top bar
 * Pages only contain <div class="shell"><main id="main" class="main">…</main></div>
 * and call initShell(). Everything is built with el() — no innerHTML. */
import { init as i18nInit, t, lang, setLang, onChange } from "./i18n.js?v=21";
import { el, clear } from "./safe-dom.js?v=21";
import { icon } from "./icons.js?v=21";

const NAV = [
  { id: "home", href: "/", icon: "shield", key: "nav.home" },
  { id: "check", href: "/check.html", icon: "search", key: "nav.check", primary: true },
  { id: "history", href: "/history.html", icon: "history", key: "nav.history" },
  { id: "learn", href: "/learn.html", icon: "graduation", key: "nav.learn" },
  { id: "settings", href: "/settings.html", icon: "settings", key: "nav.settings" },
];

export const SEMAK_MULE_URL = "https://semakmule.rmp.gov.my/";
export const NSRC_TEL = "tel:997";

/* ---------------- preferences ---------------- */
const STEP = { 1: 1, 2: 1.15, 3: 1.3 };
const root = document.documentElement;

function store(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } }
function read(key) { try { return localStorage.getItem(key); } catch { return null; } }

export function getPrefs() {
  return {
    theme: root.dataset.theme === "light" ? "light" : "dark",
    size: Math.min(3, Math.max(1, parseInt(read("ja.textsize") || "1", 10) || 1)),
    anim: root.dataset.anim === "off" ? "off" : "on",
    lang: lang(),
  };
}

function emit() { document.dispatchEvent(new CustomEvent("ja:prefs", { detail: getPrefs() })); }

export function setTheme(theme) {
  root.dataset.theme = theme === "light" ? "light" : "dark";
  store("ja.theme", root.dataset.theme);
  emit();
}
export function setTextSize(n) {
  const size = STEP[n] ? n : 1;
  store("ja.textsize", String(size));
  root.style.setProperty("--step", String(STEP[size]));
  emit();
}
export function setAnim(on) {
  if (on) delete root.dataset.anim; else root.dataset.anim = "off";
  store("ja.anim", on ? "on" : "off");
  emit();
}
export { setLang };

function applyPrefs() {
  const p = getPrefs();
  root.style.setProperty("--step", String(STEP[p.size]));
  if (read("ja.anim") === "off") root.dataset.anim = "off";
}

/* ---------------- i18n on static markup ---------------- */
export function applyI18n(scope = document) {
  scope.querySelectorAll("[data-i18n]").forEach((n) => { n.textContent = t(n.dataset.i18n); });
  scope.querySelectorAll("[data-i18n-ph]").forEach((n) => { n.setAttribute("placeholder", t(n.dataset.i18nPh)); });
  scope.querySelectorAll("[data-i18n-aria]").forEach((n) => { n.setAttribute("aria-label", t(n.dataset.i18nAria)); });
  // <span data-icon="search"></span> → inline SVG icon (once)
  scope.querySelectorAll("[data-icon]:empty").forEach((n) => {
    n.append(icon(n.dataset.icon, Number(n.dataset.size || 20)));
    n.setAttribute("aria-hidden", "true");
  });
  const titleKey = document.body.dataset.title;
  if (titleKey) document.title = `${t(titleKey)} — JejakAnomali`;
}

/* ---------------- chrome ---------------- */
function brand() {
  return el("a", { class: "brand", href: "/", "aria-label": "JejakAnomali — " + t("nav.home") },
    el("span", { class: "brand-mark", "aria-hidden": "true" }, icon("shield-check", 19)),
    el("span", {}, "Jejak", el("b", {}, "Anomali")));
}

function navLink(item, page, variant) {
  const current = item.id === page ? "page" : null;
  if (variant === "tab") {
    return el("a", { href: item.href, class: item.primary ? "tab-primary" : null, "aria-current": current },
      el("span", { class: "tab-ico", "aria-hidden": "true" }, icon(item.icon, 22)),
      el("span", {}, t(item.key)));
  }
  return el("a", { href: item.href, "aria-current": current },
    icon(item.icon, 20), el("span", {}, t(item.key)));
}

function topbar(page) {
  const p = getPrefs();
  const sizes = ["A", "A+", "A++"];
  // text size: "Aa" with small dots showing the current step (1–3)
  const sizeBtn = el("button", {
    type: "button", class: "tb-btn", id: "textsize-btn",
    "aria-label": `${t("shell.textsize")}: ${sizes[p.size - 1]}`,
    title: `${t("shell.textsize")}: ${sizes[p.size - 1]}`,
    onclick: () => { setTextSize(getPrefs().size >= 3 ? 1 : getPrefs().size + 1); },
  }, el("span", { class: "tb-aa", "aria-hidden": "true" }, "Aa"),
     el("span", { class: "tb-steps", "aria-hidden": "true" },
       [1, 2, 3].map((n) => el("i", { class: n <= p.size ? "on" : null }))));
  const themeBtn = el("button", {
    type: "button", class: "tb-btn", id: "theme-btn",
    "aria-label": p.theme === "light" ? t("shell.toDark") : t("shell.toLight"),
    title: p.theme === "light" ? t("shell.toDark") : t("shell.toLight"),
    onclick: () => setTheme(getPrefs().theme === "light" ? "dark" : "light"),
  }, icon(p.theme === "light" ? "moon" : "sun", 18));
  // language: both options visible, current one highlighted
  const langBtn = el("button", {
    type: "button", class: "tb-btn tb-lang", id: "lang-btn",
    "aria-label": lang() === "ms" ? "Bahasa: Melayu. Switch to English" : "Language: English. Tukar ke Bahasa Melayu",
    onclick: () => setLang(lang() === "ms" ? "en" : "ms"),
  }, el("span", { class: lang() === "ms" ? "on" : null, lang: "ms" }, "BM"),
     el("span", { class: lang() === "en" ? "on" : null, lang: "en" }, "EN"));

  return el("header", { class: "topbar" },
    brand(),
    el("p", { class: "topbar-title" }, t(`page.${page}`)),
    el("div", { class: "topbar-actions", role: "group", "aria-label": t("shell.display") }, sizeBtn, themeBtn, langBtn));
}

function helpCard() {
  return el("aside", { class: "help-card rail-help", "aria-label": t("help.title") },
    el("h3", {}, icon("alert-octagon", 20), t("shell.scammed")),
    el("p", {}, t("shell.scammedBody")),
    el("a", { class: "btn btn-danger btn-block", href: NSRC_TEL }, icon("phone", 18), t("shell.call997")),
    el("a", { class: "btn btn-ghost btn-block", href: SEMAK_MULE_URL, target: "_blank", rel: "noopener noreferrer" },
      icon("search-phone", 18), "Semak Mule"));
}

function rail(page) {
  return el("aside", { class: "rail", "aria-label": t("shell.menu") },
    brand(),
    el("nav", { class: "rail-nav", "aria-label": t("shell.menu") },
      el("p", { class: "rail-label" }, t("shell.menu")),
      NAV.map((item) => navLink(item, page, "rail")),
      el("p", { class: "rail-label rail-label-gap" }, t("shell.more")),
      navLink({ id: "pro", href: "/pro.html", icon: "activity", key: "nav.pro" }, page, "rail")),
    helpCard());
}

function tabbar(page) {
  return el("nav", { class: "tabbar", "aria-label": t("shell.menu") },
    NAV.map((item) => navLink(item, page, "tab")));
}

function footer() {
  return el("footer", { class: "footer" },
    el("div", { class: "footer-col" },
      el("strong", {}, "JejakAnomali"),
      el("span", {}, t("app.tagline"))),
    el("p", { class: "footer-privacy" }, icon("lock", 16), t("footer.privacy")),
    el("nav", { class: "footer-links", "aria-label": "Footer" },
      el("a", { href: "/learn.html" }, t("nav.learn")),
      el("a", { href: "/pro.html" }, t("nav.pro")),
      el("a", { href: SEMAK_MULE_URL, target: "_blank", rel: "noopener noreferrer" }, "Semak Mule")),
    el("p", { class: "footer-note" }, t("footer.disclaimer")));
}

let mounted = null;

function renderChrome(page) {
  const shell = document.querySelector(".shell");
  const main = document.querySelector("#main");
  if (!shell || !main) return;
  const focusedId = document.activeElement && document.activeElement.id;
  if (mounted) mounted.forEach((n) => n.remove());
  const skip = el("a", { class: "skip-link", href: "#main" }, t("shell.skip"));
  const parts = [rail(page), topbar(page)];
  const after = [footer(), tabbar(page)];
  document.body.prepend(skip);
  parts.forEach((n) => shell.insertBefore(n, main));
  after.forEach((n) => shell.append(n));
  mounted = [skip, ...parts, ...after];
  // keep keyboard focus on the toggle that was just pressed
  if (focusedId && !document.activeElement?.id) document.getElementById(focusedId)?.focus();
}

/* ---------------- public ---------------- */
export async function initShell() {
  const page = document.body.dataset.page || "home";
  applyPrefs();
  try { await i18nInit(); } catch { /* dictionary failed: keys show, app still works */ }
  renderChrome(page);
  applyI18n();
  onChange(() => { renderChrome(page); applyI18n(); });
  document.addEventListener("ja:prefs", () => renderChrome(page));
  return { page, t };
}

export { t, lang, onChange, el, clear, icon };
