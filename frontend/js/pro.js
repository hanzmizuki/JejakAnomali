/* pro.js — Pro mode controller: paste/upload → parse report → stat tiles →
 * anomaly cards → incident timeline → exports. */
import { analyzeLogs, uploadLogs, sampleLog } from "./api.js";
import { el, clear } from "./safe-dom.js";
import { pageRise, drawTimeline } from "./motion.js";
import { init as i18nInit, t } from "./i18n.js";

const state = { result: null, busy: false };
const $ = (sel) => document.querySelector(sel);

const SEV_LEVEL = (sev) => (sev >= 8 ? "scam" : sev >= 6 ? "likely" : sev >= 4 ? "caution" : "safe");

/* ---------- render helpers (Pro-specific, DOM-only) ---------- */

function parseReportCard(report) {
  return el("section", { class: "card stack" },
    el("h2", {}, "🧾 ", t("pro.parseReport")),
    el("div", { class: "stat-strip" },
      tile("format", report.format.toUpperCase()),
      tile("lines", report.total_lines),
      tile("parsed", report.parsed),
      tile("skipped", report.skipped)),
    report.detected_columns.length
      ? el("p", { class: "disclaimer" }, "Columns: " + report.detected_columns.join(", "))
      : el("p", { class: "disclaimer" }, "No header detected — positional columns assumed."));
}
function tile(label, value) {
  return el("div", { class: "stat-tile" },
    el("span", { class: "st-label" }, label),
    el("span", { class: "st-value" }, String(value)));
}

function statsCard(stats) {
  return el("section", { class: "card stack" },
    el("h2", {}, "📈 ", t("pro.stats")),
    el("div", { class: "stat-strip" },
      tile("events", stats.events_total),
      tile("users", stats.unique_users),
      tile("IPs", stats.unique_ips),
      tile("failed", stats.failed_events),
      tile("findings", stats.findings),
      tile("incidents", stats.incidents)),
    Object.entries(stats.by_type || {}).map(([type, n]) =>
      el("span", { class: "st-chip", style: "align-self:flex-start" }, `${type}: ${n}`)));
}

function anomalyCards(anomalies) {
  if (!anomalies.length) {
    return el("section", { class: "notice ok" }, el("p", {}, "✓ ", t("pro.noAnomalies")));
  }
  return el("section", { class: "card stack" },
    el("h2", {}, "🚨 ", t("pro.anomalies"), ` (${anomalies.length})`),
    anomalies.map((a) => el("div", {
      class: "reason", "data-level": SEV_LEVEL(a.severity),
    },
      el("span", { class: "r-icon" }, a.severity >= 8 ? "🔴" : a.severity >= 6 ? "🟠" : a.severity >= 4 ? "🟡" : "🟢"),
      el("div", {},
        el("strong", {}, `${a.type} · sev ${a.severity}`),
        el("p", { style: "margin:4px 0 0" }, a.summary),
        a.evidence.length ? el("details", { style: "margin-top:6px" },
          el("summary", { class: "disclaimer", style: "cursor:pointer" }, "Evidence rows"),
          el("pre", {
            style: "overflow-x:auto;font-family:var(--font-mono);font-size:.75rem;color:var(--text-muted)",
          }, a.evidence.map((e) => e.raw).join("
"))) : null)));)));
}

function timelineCard(incidents) {
  if (!incidents.length) return null;
  const items = incidents.map((inc) => el("div", { class: "tl-item", "data-level": SEV_LEVEL(inc.severity) },
    el("span", { class: "tl-node", "aria-hidden": "true" }),
    el("div", { class: "card stack" },
      el("div", { class: "tl-time" },
        `${inc.start ? inc.start.slice(11, 16) : "?"} – ${inc.end ? inc.end.slice(11, 16) : "?"}`,
        ` · ${inc.id} · severity ${inc.severity}`),
      el("h3", {}, `${inc.types.join(" + ")} — ${inc.users.join(", ")}`),
      el("p", {}, inc.summary),
      inc.ips.length ? el("p", { class: "disclaimer" }, "IPs: " + inc.ips.join(", ")) : null,
      inc.events.length ? el("details", {},
        el("summary", { class: "disclaimer", style: "cursor:pointer" }, `${inc.events.length} events`),
        el("div", { class: "table-wrap" },
          el("table", { class: "data" },
            el("thead", {}, el("tr", {},
              el("th", {}, "time"), el("th", {}, "user"), el("th", {}, "action"),
              el("th", {}, "ip"), el("th", {}, "status"), el("th", {}, "resource"))),
            el("tbody", {}, inc.events.slice(0, 40).map((e) => el("tr", {},
              el("td", {}, e.ts ? e.ts.slice(11, 19) : "—"),
              el("td", {}, e.user),
              el("td", {}, e.action),
              el("td", {}, e.ip || "—"),
              el("td", {}, e.status || "—"),
              el("td", {}, el("code", {}, e.resource || "—")))))))) : null)));

  const card = el("section", { class: "card stack", "aria-label": t("pro.timeline") },
    el("h2", {}, "🕒 ", t("pro.timeline"), ` (${incidents.length})`),
    el("div", { class: "timeline" },
      el("span", { class: "timeline-line", style: "position:absolute;left:10px;top:6px;bottom:6px;width:2px;background:var(--border-strong);transform-origin:top;transform:scaleY(0)" }),
      items));
  return card;
}

function exportBar(result) {
  return el("div", { class: "stack", style: "flex-direction:row;display:flex;gap:8px;flex-wrap:wrap" },
    el("button", { class: "btn btn-secondary", onclick: () => downloadJSON(result) }, "⬇ JSON"),
    el("button", { class: "btn btn-secondary", onclick: () => downloadMarkdown(result) }, "⬇ Markdown"),
    el("button", { class: "btn btn-secondary", onclick: () => window.print() }, "🖨 Print"));
}

function narrativeCard(result) {
  const src = result.narrative && result.narrative.source === "llm"
    ? t("shared.source.llm") : t("shared.source.fallback");
  return el("section", { class: "card stack" },
    el("h2", {}, "🧠 Summary"),
    el("p", {}, result.narrative ? result.narrative.text : "",
      el("span", { class: "src-badge" }, src)));
}

/* ---------- exports ---------- */

function download(name, text, mime) {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = el("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function downloadJSON(result) {
  download("jejakanomali-report.json", JSON.stringify(result, null, 2),
    "application/json");
}

function downloadMarkdown(result) {
  const lines = ["# JejakAnomali Pro report", ""];
  lines.push(`- Events parsed: ${result.stats.events_total} (skipped ${result.parse_report.skipped})`);
  lines.push(`- Findings: ${result.stats.findings} · Incidents: ${result.stats.incidents}`, "");
  for (const inc of result.incidents || []) {
    lines.push(`## ${inc.id} — ${inc.types.join(" + ")} (severity ${inc.severity})`,
      `- Users: ${inc.users.join(", ")}`, `- IPs: ${inc.ips.join(", ")}`,
      `- Window: ${inc.start || "?"} → ${inc.end || "?"}`, "", inc.summary, "");
  }
  for (const a of result.anomalies || []) {
    lines.push(`- **${a.type}/${a.rule}** (sev ${a.severity}): ${a.summary}`);
  }
  download("jejakanomali-report.md", lines.join("\n"), "text/markdown");
}

/* ---------- controller ---------- */

function renderResult(result) {
  const host = $("#pro-result");
  clear(host);
  state.result = result;

  host.append(
    parseReportCard(result.parse_report),
    statsCard(result.stats),
    narrativeCard(result),
    anomalyCards(result.anomalies),
    timelineCard(result.incidents) || el("div"),
    exportBar(result));

  const tl = host.querySelector(".timeline");
  drawTimeline(tl);
  pageRise("#pro-result .card");
}

async function run(logText, file = null) {
  if (state.busy) return;
  const btn = $("#analyze-btn");
  state.busy = true;
  btn.disabled = true;
  btn.textContent = "Analyzing…";
  const notice = clear($("#pro-notice"));

  try {
    const result = file ? await uploadLogs(file, "en") : await analyzeLogs(logText, "en");
    renderResult(result);
  } catch (err) {
    notice.append(el("div", { class: "notice", role: "alert" },
      el("p", {}, err.status === 413 ? "Log too large (5 MB limit)." : "Analysis failed — please try again.")));
  } finally {
    state.busy = false;
    btn.disabled = false;
    btn.textContent = "Analyze";
  }
}

async function boot() {
  const saved = localStorage.getItem("ja.theme");
  if (saved) document.documentElement.dataset.theme = saved;
  else if (matchMedia("(prefers-color-scheme: light)").matches)
    document.documentElement.dataset.theme = "light";
  document.documentElement.style.setProperty("--step", localStorage.getItem("ja.textsize") || "1");
  if (localStorage.getItem("ja.anim") === "off") document.body.dataset.anim = "off";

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

  $("#analyze-btn").addEventListener("click", () => run($("#log-input").value));
  $("#sample-btn").addEventListener("click", async () => {
    const { log_text } = await sampleLog();
    $("#log-input").value = log_text;
  });
  $("#log-file").addEventListener("change", async (e) => {
    const file = e.target.files && e.target.files[0];
    if (file) run(null, file);
  });

  await i18nInit();
  pageRise("main .card");
}

document.addEventListener("DOMContentLoaded", boot);
