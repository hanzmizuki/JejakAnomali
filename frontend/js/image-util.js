/* image-util.js — turn a File/Blob into a canvas the QR/OCR tools can read.
 * Everything stays in the browser; nothing is uploaded. */

export const MAX_IMAGE_BYTES = 15 * 1024 * 1024;

export function isImage(file) {
  return !!file && /^image\/(png|jpe?g|webp|gif|bmp)$/i.test(file.type || "");
}

export async function fileToBitmap(file) {
  if (!isImage(file)) throw new Error("not_image");
  if (file.size > MAX_IMAGE_BYTES) throw new Error("too_large");
  if ("createImageBitmap" in window) return createImageBitmap(file);
  // Safari fallback
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.decoding = "async";
    img.src = url;
    await img.decode();
    return img;
  } finally {
    URL.revokeObjectURL(url);
  }
}

/** Draw the image scaled so its longest side is <= maxSide (and >= minSide when small). */
export function toCanvas(bitmap, { maxSide = 1600, minSide = 0 } = {}) {
  const w0 = bitmap.width, h0 = bitmap.height;
  let scale = Math.min(1, maxSide / Math.max(w0, h0));
  if (minSide && Math.max(w0, h0) * scale < minSide) scale = minSide / Math.max(w0, h0);
  const w = Math.max(1, Math.round(w0 * scale));
  const h = Math.max(1, Math.round(h0 * scale));
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const ctx = c.getContext("2d", { willReadFrequently: true });
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(bitmap, 0, 0, w, h);
  return c;
}

/** Grayscale + invert dark-mode screenshots (light text on dark) for OCR. */
export function prepareForOcr(canvas) {
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const d = img.data;
  let sum = 0;
  for (let i = 0; i < d.length; i += 4) {
    const g = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    d[i] = d[i + 1] = d[i + 2] = g;
    sum += g;
  }
  const dark = sum / (d.length / 4) < 110;
  if (dark) for (let i = 0; i < d.length; i += 4) d[i] = d[i + 1] = d[i + 2] = 255 - d[i];
  ctx.putImageData(img, 0, 0);
  return canvas;
}
