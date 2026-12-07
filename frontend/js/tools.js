/* tools.js — extra ways to check something besides typing a message:
 *   1. Screenshot chat  -> OCR in the browser -> normal message check
 *   2. Imbas QR         -> decode in the browser -> payment details or link check
 *   3. Semak link       -> the link alone through the checker, with the real domain shown
 * The checker page (app.js) owns the mode tiles and calls toolPanel(name).
 * Results reuse the main verdict UI via the onText callback. */
import { el, clear } from "./safe-dom.js?v=21";
import { lang } from "./i18n.js?v=21";
import { icon } from "./icons.js?v=21";
import { analyzeQr } from "./api.js?v=21";
import { decodeQrFile, isPaymentQr } from "./qr.js?v=21";
import { readScreenshot } from "./ocr.js?v=21";
import { isImage } from "./image-util.js?v=21";
import { defang } from "./defang.js?v=21";

const STR = {
  ms: {
    title: "Cara lain untuk semak",
    tab_shot: "Screenshot chat",
    tab_qr: "Imbas QR",
    tab_link: "Semak link",
    shot_help: "Muat naik atau tampal (Ctrl+V) screenshot WhatsApp, Telegram atau SMS. Teks dibaca dalam telefon anda sahaja — gambar tidak dihantar ke mana-mana.",
    qr_help: "Muat naik gambar kod QR (DuitNow, poster, pelekat). Kami tunjuk ke mana wang atau pautan itu sebenarnya pergi.",
    link_help: "Tampal pautan yang mencurigakan. Pautan tidak akan dibuka.",
    pick: "Pilih gambar",
    drop: "atau seret gambar ke sini",
    reading: "Membaca teks dari gambar…",
    first_time: "Kali pertama mungkin ambil masa sedikit (memuat turun data bahasa).",
    no_text: "Tiada teks dapat dibaca. Cuba screenshot yang lebih jelas.",
    low_conf: "Teks mungkin tidak tepat — semak dan betulkan dalam kotak mesej, kemudian tekan Semak semula.",
    got_text: "Teks dari screenshot sudah dimasukkan ke kotak mesej dan disemak.",
    decoding: "Membaca kod QR…",
    no_qr: "Tiada kod QR dijumpai. Pastikan QR penuh dalam gambar dan tidak kabur.",
    qr_link: "QR ini membawa ke pautan di bawah. Kami sedang semak pautan ini.",
    qr_text: "Isi kod QR:",
    pay_title: "Kod QR pembayaran",
    pay_to: "Penerima",
    pay_city: "Bandar",
    pay_amount: "Jumlah",
    pay_type: "Jenis",
    pay_static: "Statik (boleh guna berulang kali)",
    pay_dynamic: "Dinamik (sekali guna)",
    pay_crc_ok: "Checksum sah",
    pay_crc_bad: "Checksum TIDAK sah",
    link_ph: "https://…",
    link_btn: "Semak link",
    link_bad: "Itu bukan pautan yang sah.",
    link_label: "Pautan untuk disemak",
    seen_text: "Teks yang dibaca dari gambar",
    real_domain: "Domain sebenar",
    not_https: "Pautan ini tidak guna https (tidak disulitkan).",
    not_image: "Sila pilih fail gambar (PNG, JPG, WEBP).",
    too_large: "Gambar terlalu besar (maks 15 MB).",
    failed: "Maaf, alat ini gagal dimuatkan. Cuba muat semula halaman.",
  },
  en: {
    title: "Other ways to check",
    tab_shot: "Chat screenshot",
    tab_qr: "Scan QR",
    tab_link: "Check link",
    shot_help: "Upload or paste (Ctrl+V) a WhatsApp, Telegram or SMS screenshot. Text is read on your device only — the image is never sent anywhere.",
    qr_help: "Upload a photo of a QR code (DuitNow, poster, sticker). We show where the money or link really goes.",
    link_help: "Paste a suspicious link. The link is never opened.",
    pick: "Choose image",
    drop: "or drag an image here",
    reading: "Reading text from the image…",
    first_time: "The first time can take a moment (downloading language data).",
    no_text: "No text could be read. Try a clearer screenshot.",
    low_conf: "The text may be inaccurate — fix it in the message box, then press Check again.",
    got_text: "Text from the screenshot was put in the message box and checked.",
    decoding: "Reading the QR code…",
    no_qr: "No QR code found. Make sure the whole QR is in the photo and not blurry.",
    qr_link: "This QR leads to the link below. We are checking it now.",
    qr_text: "QR contents:",
    pay_title: "Payment QR code",
    pay_to: "Recipient",
    pay_city: "City",
    pay_amount: "Amount",
    pay_type: "Type",
    pay_static: "Static (reusable)",
    pay_dynamic: "Dynamic (one-time)",
    pay_crc_ok: "Checksum valid",
    pay_crc_bad: "Checksum INVALID",
    link_ph: "https://…",
    link_btn: "Check link",
    link_bad: "That is not a valid link.",
    link_label: "Link to check",
    seen_text: "Text read from the image",
    real_domain: "Real domain",
    not_https: "This link does not use https (not encrypted).",
    not_image: "Please choose an image file (PNG, JPG, WEBP).",
    too_large: "Image too large (max 15 MB).",
    failed: "Sorry, this tool failed to load. Try reloading the page.",
  },
};
const s = (k) => (STR[lang()] || STR.ms)[k] ?? STR.ms[k];

let sendToChecker = () => {};

function errorText(err) {
  const m = String(err && err.message || "");
  if (m === "not_image") return s("not_image");
  if (m === "too_large") return s("too_large");
  return s("failed");
}

/* ---------- shared drop zone ---------- */
function dropZone(id, onFile) {
  const input = el("input", { type: "file", accept: "image/*", id, hidden: true });
  input.addEventListener("change", () => {
    const f = input.files && input.files[0];
    input.value = "";
    if (f) onFile(f);
  });
  const zone = el("label", { class: "tool-drop", for: id },
    el("span", { class: "ico-box", "aria-hidden": "true" }, icon("upload", 28)),
    el("span", { class: "btn btn-primary tool-pick" }, s("pick")),
    el("span", { class: "tool-drop-hint" }, s("drop")),
    input);
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("is-over"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("is-over"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("is-over");
    const f = e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) onFile(f);
  });
  return zone;
}

function preview(file) {
  const url = URL.createObjectURL(file);
  const img = el("img", { class: "tool-preview", alt: "", src: url });
  img.addEventListener("load", () => URL.revokeObjectURL(url), { once: true });
  return img;
}

function status(text, kind = "info") {
  return el("p", { class: `tool-status tool-status-${kind}`, role: kind === "error" ? "alert" : "status" }, text);
}

/* ---------- 1. screenshot ---------- */
async function handleScreenshot(file, out) {
  clear(out);
  if (!isImage(file)) { out.append(status(s("not_image"), "error")); return; }
  const bar = el("progress", { class: "tool-progress", max: "100", value: "0" });
  out.append(preview(file), status(s("reading")), bar, el("p", { class: "tool-note" }, s("first_time")));
  try {
    const { text, confidence } = await readScreenshot(file, (p) => { bar.value = Math.round(p * 100); });
    clear(out);
    out.append(preview(file));
    if (!text || text.length < 4) { out.append(status(s("no_text"), "error")); return; }
    out.append(status(s("got_text"), "ok"));
    if (confidence < 60) out.append(status(s("low_conf"), "warn"));
    out.append(el("details", { class: "disclosure" },
      el("summary", {}, icon("file-text", 18), s("seen_text")),
      el("div", { class: "td-body" }, el("p", { class: "hl-message" }, text))));
    sendToChecker(text);
  } catch (err) {
    clear(out);
    out.append(status(errorText(err), "error"));
  }
}

/* ---------- 2. QR ---------- */
function paymentCard(r) {
  const p = r.payment || {};
  const rows = [
    [s("pay_to"), p.merchant_name || "—"],
    [s("pay_city"), p.merchant_city || "—"],
    [s("pay_amount"), p.amount ? `${p.currency_code || ""} ${p.amount}` : "—"],
    [s("pay_type"), p.static ? s("pay_static") : s("pay_dynamic")],
  ];
  const dl = el("dl", { class: "tool-facts" },
    rows.flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]));   // flat: el() only flattens one level
  const crc = el("p", { class: `tool-badge ${p.crc_valid ? "is-ok" : "is-bad"}` },
    p.crc_valid ? s("pay_crc_ok") : s("pay_crc_bad"));
  const warns = el("ul", { class: "tool-warnings" },
    (r.warnings || []).map((w) => el("li", { class: `sev-${w.severity}` }, w.text)));
  return el("div", { class: `tool-result level-${r.level || "info"}` },
    el("h3", {}, s("pay_title")), crc, dl, warns);
}

async function handleQr(file, out) {
  clear(out);
  if (!isImage(file)) { out.append(status(s("not_image"), "error")); return; }
  out.append(preview(file), status(s("decoding")));
  try {
    const text = await decodeQrFile(file);
    clear(out);
    out.append(preview(file));
    if (!text) { out.append(status(s("no_qr"), "error")); return; }
    if (isPaymentQr(text)) {
      const r = await analyzeQr(text, lang());
      if (r.payment) {
        // a payment QR is judged here, not by the message checker: clear any
        // older verdict so a tampered QR never sits next to a stale "safe"
        document.dispatchEvent(new CustomEvent("ja:tool-result"));
        out.append(paymentCard(r));
        return;
      }
    }
    const isLink = /^(https?:\/\/|www\.)/i.test(text.trim());
    out.append(status(isLink ? s("qr_link") : s("qr_text"), "info"),
      // shown defanged: never a clickable link
      el("code", { class: "tool-payload" }, (isLink ? defang(text) : text).slice(0, 500)));
    sendToChecker(text);
  } catch (err) {
    clear(out);
    out.append(status(errorText(err), "error"));
  }
}

/* ---------- 3. link ---------- */
function handleLink(raw, out) {
  clear(out);
  const v = (raw || "").trim();
  let url;
  try { url = new URL(/^[a-z]+:\/\//i.test(v) ? v : `http://${v}`); } catch { url = null; }
  if (!v || !url || !url.hostname.includes(".")) { out.append(status(s("link_bad"), "error")); return; }
  const host = url.hostname.replace(/\./g, "[.]");  // defanged for display
  out.append(el("dl", { class: "tool-facts" },
    el("dt", {}, s("real_domain")), el("dd", {}, el("strong", {}, host))));
  if (url.protocol !== "https:" && /^http:/i.test(v)) out.append(status(s("not_https"), "warn"));
  sendToChecker(v);
}

/* ---------- public API ---------- */
export function setChecker(fn) { sendToChecker = fn; }

export function toolPanel(name) {
  const out = el("div", { class: "tool-output", "aria-live": "polite" });
  if (name === "shot") {
    const panel = el("div", { class: "stack" }, el("p", { class: "tool-help" }, s("shot_help")),
      dropZone("tool-shot-file", (f) => handleScreenshot(f, out)), out);
    panel.handleFile = (f) => handleScreenshot(f, out);
    return panel;
  }
  if (name === "qr") {
    const panel = el("div", { class: "stack" }, el("p", { class: "tool-help" }, s("qr_help")),
      dropZone("tool-qr-file", (f) => handleQr(f, out)), out);
    panel.handleFile = (f) => handleQr(f, out);
    return panel;
  }
  const input = el("input", { type: "url", id: "tool-link-input", class: "input",
    placeholder: s("link_ph"), autocomplete: "off", spellcheck: "false", inputmode: "url" });
  const go = () => handleLink(input.value, out);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); go(); } });
  return el("div", { class: "stack" },
    el("label", { class: "field", for: "tool-link-input" },
      el("span", { class: "field-label" }, s("link_label")),
      el("span", { class: "field-hint" }, s("link_help"))),
    el("div", { class: "tool-row" }, input,
      el("button", { type: "button", class: "btn btn-primary", onclick: go }, icon("search", 20), s("link_btn"))),
    out);
}
