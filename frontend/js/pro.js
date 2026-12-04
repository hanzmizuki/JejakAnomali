/* pro.js — Pro mode controller: paste/upload → parse report → stat tiles →
 * anomaly cards → incident timeline → exports. */
import { analyzeLogs, uploadLogs, sampleLog } from "./api.js?v=15";
import { el, clear } from "./safe-dom.js?v=15";
import { icon } from "./icons.js?v=15";
import { pageRise, drawTimeline } from "./motion.js?v=15";
import { initShell, t, lang } from "./shell.js?v=15";

const state = { result: null, busy: false };
const $ = (sel) => document.querySelector(sel);

const SEV_LEVEL = (sev) => (sev >= 8 ? "scam" : sev >= 6 ? "likely" : sev >= 4 ? "caution" : "safe");

/* ---------- render helpers (Pro-specific, DOM-only) ---------- */

function parseReportCard(report) {
  return el("section", { class: "card stack" },
    el("h2", { class: "card-head" }, icon("file-text", 22), t("pro.parseReport")),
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
    el("h2", { class: "card-head" }, icon("chart", 22), t("pro.stats")),
    el("div", { class: "stat-strip" },
      tile("events", stats.events_total),
      tile("users", stats.unique_users),
      tile("IPs", stats.unique_ips),
      tile("failed", stats.failed_events),
      tile("findings", stats.findings),
      tile("incidents", stats.incidents)),
    Object.entries(stats.by_type || {}).map(([type, n]) =>
      el("span", { class: "st-chip st-chip-row" }, `${type}: ${n}`)));
}

function anomalyCards(anomalies) {
  if (!anomalies.length) {
    return el("section", { class: "notice ok" }, icon("check-circle", 20), el("p", {}, t("pro.noAnomalies")));
  }
  return el("section", { class: "card stack" },
    el("h2", { class: "card-head" }, icon("alert", 22), t("pro.anomalies"), ` (${anomalies.length})`),
    anomalies.map((a) =>
      el("div", { class: "reason", "data-level": SEV_LEVEL(a.severity) },
        el("span", { class: "r-icon", "aria-hidden": "true" },
          icon(a.severity >= 8 ? "alert-octagon" : a.severity >= 4 ? "alert" : "info", 20)),
        el("div", { class: "reason-text stack-sm" },
          el("strong", {}, `${a.type} \u00B7 sev ${a.severity}`),
          el("p", { class: "mb0" }, a.summary),
          a.evidence.length
            ? el("details", { class: "mt6" },
                el("summary", { class: "disclaimer" }, "Evidence rows"),
                el("pre", { class: "evidence-pre" },
                  a.evidence.map((e) => e.raw).join("\n")))
            : null))));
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
        el("summary", { class: "disclaimer summary-btn" }, `${inc.events.length} events`),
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
    el("h2", { class: "card-head" }, icon("clock", 22), t("pro.timeline"), ` (${incidents.length})`),
    el("div", { class: "timeline" },
      el("span", { class: "timeline-line" }),
      items));
  return card;
}

function exportBar(result) {
  return el("div", { class: "export-bar" },
    el("button", { class: "btn btn-secondary", onclick: () => downloadJSON(result) }, icon("download", 18), " JSON"),
    el("button", { class: "btn btn-secondary", onclick: () => downloadMarkdown(result) }, icon("download", 18), " Markdown"),
    el("button", { class: "btn btn-secondary", onclick: () => window.print() }, icon("printer", 18), " Print"));
}

function narrativeCard(result) {
  const src = result.narrative && result.narrative.source === "llm"
    ? t("shared.source.llm") : t("shared.source.fallback");
  return el("section", { class: "card stack" },
    el("h2", { class: "card-head" }, icon("brain", 22), t("pro.summary")),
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
  btn.classList.add("is-busy");
  $("#analyze-label").textContent = t("pro.analyzing");
  const notice = clear($("#pro-notice"));

  try {
    const result = file ? await uploadLogs(file, lang()) : await analyzeLogs(logText, lang());
    renderResult(result);
  } catch (err) {
    notice.append(el("div", { class: "notice error", role: "alert" }, icon("alert", 20),
      el("p", {}, err.status === 413 ? t("pro.tooLarge") : t("pro.failed"))));
  } finally {
    state.busy = false;
    btn.disabled = false;
    btn.classList.remove("is-busy");
    $("#analyze-label").textContent = t("pro.analyze");
  }
}

async function boot() {
  await initShell();
  $("#analyze-btn").addEventListener("click", () => {
    const text = $("#log-input").value;
    if (!text.trim()) {
      clear($("#pro-notice")).append(el("div", { class: "notice", role: "alert" }, icon("info", 20), el("p", {}, t("pro.empty"))));
      $("#log-input").focus();
      return;
    }
    run(text);
  });
  $("#sample-btn").addEventListener("click", async () => {
    try {
      const { log_text } = await sampleLog();
      $("#log-input").value = log_text;
    } catch {
      clear($("#pro-notice")).append(el("div", { class: "notice error", role: "alert" }, icon("alert", 20), el("p", {}, t("pro.failed"))));
    }
  });
  $("#log-file").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    e.target.value = "";
    if (file) run(null, file);
  });
  pageRise("#main .card");
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
