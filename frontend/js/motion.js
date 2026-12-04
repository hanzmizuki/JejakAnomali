/* motion.js — ALL animation lives here. Other modules call these functions.
 * Every function honours prefers-reduced-motion AND the in-app toggle by
 * jumping straight to the end state. Only transform/opacity/strokeDashoffset. */
import { animate, createTimeline, stagger, svg, utils } from "../vendor/anime.esm.min.js?v=12";

export const reduced = () =>
  matchMedia("(prefers-reduced-motion: reduce)").matches ||
  document.documentElement.dataset.anim === "off";

const done = (node) => { node.style.opacity = "1"; node.style.transform = "none"; };

export function pageRise(selector = ".card, .stat-tile") {
  const targets = document.querySelectorAll(selector);
  if (!targets.length) return;
  if (reduced()) { targets.forEach(done); return; }
  animate(targets, {
    opacity: [0, 1],
    translateY: [12, 0],
    duration: 500,
    ease: "outExpo",
    delay: stagger(60),
  });
}

/* Scanner ring: the particle orbit is a CSS animation (.is-scanning speeds
 * it up), so it costs nothing and stops automatically with reduced motion. */
export function ringScanning(ringEl) {
  if (!ringEl) return null;
  ringEl.classList.add("is-scanning");
  return { pause: () => ringEl.classList.remove("is-scanning") };
}

/* Lock the ring on a score: arc fills to score/100 (CSS transition on
 * stroke-dashoffset) and the number counts up. */
export function ringLock(ringEl, score) {
  if (!ringEl) return;
  ringEl.classList.remove("is-scanning");
  const arc = ringEl.querySelector(".ring-arc");
  const number = ringEl.querySelector(".ring-score");
  const circ = Number(arc?.dataset.circ || 0);
  const target = Math.max(0, Math.min(100, Number(score) || 0));
  if (arc) requestAnimationFrame(() => { arc.style.strokeDashoffset = String(circ * (1 - target / 100)); });
  if (!number) return;
  if (reduced()) { number.textContent = String(target); return; }
  const start = performance.now();
  const dur = 850;
  const tick = (now) => {
    const k = Math.min(1, (now - start) / dur);
    number.textContent = String(Math.round(target * (1 - Math.pow(1 - k, 3))));
    if (k < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

export function revealReasons(reasonEls) {
  if (!reasonEls || !reasonEls.length) return;
  if (reduced()) { reasonEls.forEach(done); return; }
  animate(reasonEls, {
    opacity: [0, 1],
    translateY: [10, 0],
    duration: 450,
    ease: "outQuad",
    delay: stagger(120),
  });
}

/* gentle one-time shake for 75+ verdicts (no flashing) */
export function shakeOnce(node) {
  if (!node || reduced()) return;
  animate(node, {
    translateX: [0, -4, 4, -3, 3, 0],
    duration: 420,
    ease: "outQuad",
  });
}

/* Pro timeline: line draws downward, nodes pop as it reaches them. */
export function drawTimeline(timelineEl) {
  if (!timelineEl) return;
  const line = timelineEl.querySelector(".timeline-line");
  const nodes = timelineEl.querySelectorAll(".tl-node");
  if (reduced() || !line) { if (line) line.style.transform = "scaleY(1)"; return; }
  const tl = createTimeline();
  tl.add(line, { scaleY: [0, 1], duration: 900, ease: "outExpo" })
    .add(nodes, {
      scale: [0, 1],
      opacity: [0, 1],
      duration: 300,
      ease: "outQuad",
      delay: stagger(90),
    }, "-=700");
}
