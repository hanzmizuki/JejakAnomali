/* api.js — the ONLY module that talks to the network. Never touches the DOM. */

async function jsonOrThrow(resp) {
  let body = null;
  try { body = await resp.json(); } catch { /* non-JSON error */ }
  if (!resp.ok) {
    const err = new Error((body && body.message) || `http_${resp.status}`);
    err.status = resp.status;
    err.code = body && body.error;
    throw err;
  }
  return body;
}

export async function checkMessage(message, lang, url = null) {
  const resp = await fetch("/api/v1/check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, url, lang }),
  });
  return jsonOrThrow(resp);
}

/** "Keputusan salah?" report — only called after the user ticks consent. */
export async function sendFeedback(message, expected, lang) {
  const resp = await fetch("/api/v1/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, expected, lang, consent: true }),
  });
  return jsonOrThrow(resp);
}

export async function checkEml(file, lang) {
  const form = new FormData();
  form.append("file", file, file.name);
  form.append("lang", lang);
  const resp = await fetch("/api/v1/check/eml", { method: "POST", body: form });
  return jsonOrThrow(resp);
}

/** Analyse a QR payload that was already decoded in the browser. */
export async function analyzeQr(payload, lang) {
  const resp = await fetch("/api/v1/qr", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ payload, lang }),
  });
  return jsonOrThrow(resp);
}

export async function analyzeLogs(logText, lang = "en") {
  const resp = await fetch("/api/v1/logs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ log_text: logText, lang }),
  });
  return jsonOrThrow(resp);
}

export async function uploadLogs(file, lang = "en") {
  const form = new FormData();
  form.append("file", file, file.name);
  form.append("lang", lang);
  const resp = await fetch("/api/v1/logs/upload", { method: "POST", body: form });
  return jsonOrThrow(resp);
}

export async function sampleLog() {
  const resp = await fetch("/api/v1/logs/sample");
  return jsonOrThrow(resp);
}

export async function health() {
  const resp = await fetch("/api/v1/health");
  return jsonOrThrow(resp);
}
