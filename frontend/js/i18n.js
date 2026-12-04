/* i18n.js — BM/EN dictionary loading + language toggle, persisted in
 * localStorage; switches the <html lang> attribute with the toggle. */
const DICTS = { ms: null, en: null };
let current = localStorage.getItem("ja.lang") || "ms";

const listeners = new Set();

export function onChange(fn) { listeners.add(fn); }

export function lang() { return current; }

export async function init() {
  const [ms, en] = await Promise.all([
    fetch("/i18n/ms.json?v=12").then((r) => r.json()),
    fetch("/i18n/en.json?v=12").then((r) => r.json()),
  ]);
  DICTS.ms = ms;
  DICTS.en = en;
  apply(current);
}

export function t(key) {
  const d = DICTS[current] || {};
  return d[key] ?? (DICTS.en ? DICTS.en[key] : undefined) ?? key;
}

export function setLang(next) {
  current = next === "en" ? "en" : "ms";
  localStorage.setItem("ja.lang", current);
  apply(current);
  for (const fn of listeners) fn(current);
}

function apply(l) {
  document.documentElement.setAttribute("lang", l);
}
