/* defang.js — display-only URL neutralization. Links are never href'd,
 * never fetched; rendered text only. */
export function defang(url) {
  return String(url)
    .replace(/^https?:\/\//i, (m) => m.replace("http", "hxxp"))
    .replace(/\./g, "[.]");
}

export function defangCell(url) {
  // leading apostrophe stops CSV formula interpretation on export
  const d = defang(url);
  return /^[=+@-]/.test(d) ? `'${d}` : d;
}

export function shorten(url, max = 60) {
  return url.length > max ? url.slice(0, max - 1) + "…" : url;
}
