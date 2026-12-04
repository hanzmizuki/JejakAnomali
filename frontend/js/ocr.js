/* ocr.js — read text from a chat screenshot in the browser (Tesseract.js,
 * Malay + English). The image never leaves the device. */
import { loadScript } from "./vendor-load.js?v=20";
import { fileToBitmap, toCanvas, prepareForOcr } from "./image-util.js?v=20";

let workerPromise = null;

async function getWorker(onProgress) {
  if (!workerPromise) {
    workerPromise = (async () => {
      const Tesseract = await loadScript("/vendor/tesseract/tesseract.min.js", "Tesseract");
      return Tesseract.createWorker(["msa", "eng"], 1 /* LSTM only */, {
        workerPath: "/vendor/tesseract/worker.min.js",
        corePath: "/vendor/tesseract/core",
        langPath: "/vendor/tesseract/lang",
        workerBlobURL: false,   // strict CSP: no blob: workers
        gzip: true,
        cacheMethod: "write",   // cache language data in IndexedDB after first use
        logger: (m) => onProgress && onProgress(m),
      });
    })().catch((e) => { workerPromise = null; throw e; });
  }
  return workerPromise;
}

// chat-app noise: lone timestamps, read ticks, "Today", "Edited", etc.
const NOISE = /^(?:\d{1,2}[:.]\d{2}\s*(?:am|pm|pg|ptg)?\s*[✓✔√v/]*|today|yesterday|hari ini|semalam|edited|disunting|[✓✔√]+)$/i;

export function cleanChatText(raw) {
  return raw
    .split(/\r?\n/)
    .map((l) => l.replace(/\s+\d{1,2}[:.]\d{2}\s*(?:am|pm)?\s*[✓✔√]*$/i, "").trim())
    .filter((l) => l && !NOISE.test(l) && /[a-z0-9]/i.test(l))
    .join("\n")
    .slice(0, 8000);
}

/** OCR a screenshot file. onProgress(0..1) is called while it works. */
export async function readScreenshot(file, onProgress) {
  const bitmap = await fileToBitmap(file);
  const canvas = prepareForOcr(toCanvas(bitmap, { maxSide: 2400, minSide: 1400 }));
  const worker = await getWorker((m) => {
    if (onProgress && m && typeof m.progress === "number") {
      // loading steps take the first 30%, recognition the rest
      const p = m.status === "recognizing text" ? 0.3 + 0.7 * m.progress : 0.3 * m.progress;
      onProgress(Math.min(1, p));
    }
  });
  const { data } = await worker.recognize(canvas);
  return { text: cleanChatText(data.text || ""), confidence: data.confidence || 0 };
}
