/* safe-dom.js — the ONLY place DOM nodes are created.
 * Untrusted text is always inserted via textContent; there is no
 * innerHTML anywhere in this app. */
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "style") node.style.cssText = v; // CSP-safe: no style attribute
    else if (k === "dataset") Object.assign(node.dataset, v);
    else if (k.startsWith("on") && typeof v === "function") {
      node.addEventListener(k.slice(2), v);
    } else if (v === true) node.setAttribute(k, "");
    else node.setAttribute(k, String(v));
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    node.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return node;
}

export function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
  return node;
}

/* Build the highlighted message from server-provided (snippet, offset)
 * pairs — never by injecting HTML. Overlapping marks are merged. */
export function highlightedMessage(text, marks) {
  const container = el("div", { class: "hl-message" });
  const valid = (marks || [])
    .filter((m) => typeof m.offset === "number" && m.offset >= 0
      && m.offset < text.length && m.snippet)
    .map((m) => ({
      start: m.offset,
      end: Math.min(m.offset + m.snippet.length, text.length),
      reason: m.text || m.detail || "",
      level: m.level,
    }))
    .sort((a, b) => a.start - b.start || b.end - a.end);

  // merge overlaps, keep the first (highest-weight) reason
  const merged = [];
  for (const m of valid) {
    const last = merged[merged.length - 1];
    if (last && m.start < last.end) {
      last.end = Math.max(last.end, m.end);
    } else {
      merged.push({ ...m });
    }
  }

  let cursor = 0;
  for (const m of merged) {
    if (m.start > cursor) container.append(text.slice(cursor, m.start));
    const mark = el("mark", {
      class: "hl-mark",
      tabindex: "0",
      role: "button",
      "aria-label": m.reason,
      title: m.reason,
    }, text.slice(m.start, m.end));
    if (m.level) mark.style.setProperty("--level", `var(--${m.level})`);
    container.append(mark);
    cursor = m.end;
  }
  if (cursor < text.length) container.append(text.slice(cursor));
  return container;
}
