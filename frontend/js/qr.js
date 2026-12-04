/* qr.js — decode a QR code from an image, fully in the browser (jsQR). */
import { loadScript } from "./vendor-load.js?v=12";
import { fileToBitmap, toCanvas } from "./image-util.js?v=12";

/** Returns the decoded text, or null if no QR code was found. */
export async function decodeQrFile(file) {
  const jsQR = await loadScript("/vendor/jsqr/jsQR.js", "jsQR");
  const bitmap = await fileToBitmap(file);
  // Photos of posters often need a few sizes before the finder patterns line up.
  for (const maxSide of [1200, 800, 1800, 500]) {
    const c = toCanvas(bitmap, { maxSide });
    const ctx = c.getContext("2d", { willReadFrequently: true });
    const { data, width, height } = ctx.getImageData(0, 0, c.width, c.height);
    const hit = jsQR(data, width, height, { inversionAttempts: "attemptBoth" });
    if (hit && hit.data) return hit.data;
  }
  return null;
}

export function isPaymentQr(text) {
  return typeof text === "string" && text.trim().startsWith("000201");
}
