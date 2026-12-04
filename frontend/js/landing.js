/* landing.js — landing page: shell + entrance motion. No checker logic here;
 * every CTA links to /check.html (optionally ?mode=shot|qr|link). */
import { initShell } from "./shell.js?v=15";
import { pageRise } from "./motion.js?v=15";

async function boot() {
  await initShell();
  pageRise(".hero-copy, .stat, .tool-card, .step, .flag-list li, .emergency");
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
