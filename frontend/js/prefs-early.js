/* prefs-early.js — tiny classic script loaded in <head> (before first paint)
 * so a saved light theme / big text never flashes. No modules, no network. */
(function () {
  try {
    var d = document.documentElement;
    var theme = localStorage.getItem("ja.theme");
    if (!theme && window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches) theme = "light";
    d.setAttribute("data-theme", theme === "light" ? "light" : "dark");
    var step = { "1": 1, "2": 1.15, "3": 1.3 }[localStorage.getItem("ja.textsize") || "1"] || 1;
    d.style.setProperty("--step", String(step));
    if (localStorage.getItem("ja.anim") === "off") d.setAttribute("data-anim", "off");
    var lang = localStorage.getItem("ja.lang");
    if (lang) d.setAttribute("lang", lang === "en" ? "en" : "ms");
  } catch (e) { /* storage blocked: defaults are fine */ }
})();
