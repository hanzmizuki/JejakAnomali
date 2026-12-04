/* share.js — "Kongsi amaran / Share warning": builds a clean text summary
 * (verdict + reasons, links defanged, message trimmed) and uses the Web
 * Share API with clipboard fallback. Nothing leaves the device unless the
 * user explicitly shares. */
import { defang, shorten } from "./defang.js?v=20";

export function buildShareText(result, label, whyLabel) {
  const reasons = (result.reasons || []).slice(0, 3).map((r) => r.text);
  const lines = [
    `[!] ${label} — JejakAnomali (scam warning)`,
    "",
    ...reasons.map((r) => `• ${r}`),
  ];
  const links = (result.links_table || []).slice(0, 3);
  if (links.length) {
    lines.push("", "Pautan (dineutralkan / defanged):");
    links.forEach((l) => lines.push(`• ${defang(shorten(l.original, 50))}`));
  }
  lines.push("", "— disemak dengan JejakAnomali. Semak dulu, baru klik.");
  return lines.join("\n");
}

export async function shareWarning(result, label, whyLabel) {
  const text = buildShareText(result, label, whyLabel);
  if (navigator.share) {
    try {
      await navigator.share({ title: "JejakAnomali", text });
      return "shared";
    } catch (err) {
      if (err.name === "AbortError") return "cancelled";
      // fall through to clipboard
    }
  }
  try {
    await navigator.clipboard.writeText(text);
    return "copied";
  } catch {
    return "failed";
  }
}
