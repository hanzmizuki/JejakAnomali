/* vendor-load.js — lazy-load vendored UMD libraries (jsQR, Tesseract) the
 * first time a tool needs them. Same-origin <script> tags only (strict CSP). */
const pending = new Map();

export function loadScript(src, globalName) {
  if (globalName && window[globalName]) return Promise.resolve(window[globalName]);
  if (pending.has(src)) return pending.get(src);
  const p = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = src;
    s.async = true;
    s.onload = () => resolve(globalName ? window[globalName] : true);
    s.onerror = () => { pending.delete(src); reject(new Error(`load_failed:${src}`)); };
    document.head.append(s);
  });
  pending.set(src, p);
  return p;
}
