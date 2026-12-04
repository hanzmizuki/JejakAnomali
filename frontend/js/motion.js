/* motion.js — ALL animation lives here. Other modules call these functions.
 * Every function honours prefers-reduced-motion AND the in-app toggle by
 * jumping straight to the end state. Only transform/opacity/strokeDashoffset. */
import { animate, createTimeline, stagger, svg, utils } from "../vendor/anime.esm.min.js?v=4";

const reduced = () =>
  matchMedia("(prefers-reduced-motion: reduce)").matches ||
  document.body.dataset.anim === "off";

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

/* Scanner ring: while analysing, particles orbit; stop on result. */
export function ringScanning(ringEl) {
  if (!ringEl) return null;
  const dots = ringEl.querySelectorAll(".ring-dot");
  if (reduced() || !dots.length) return null;
  return animate(dots, {
    rotate: [0, 360],
    duration: 1800,
    ease: "linear",
    loop: true,
    delay: stagger(12),
  });
}

export function ringLock(ringEl, score, level) {
  if (!ringEl) return;
  const arc = ringEl.querySelector(".ring-arc");
  const number = ringEl.querySelector(".ring-score");
  const word = ringEl.querySelector(".ring-word");
  const color = getComputedStyle(ringEl).getPropertyValue(`--${level}`) || "var(--brand)";
  ringEl.style.setProperty("--level", color);

  if (reduced() || !arc || !number) {
    if (arc) arc.style.strokeDashoffset = 0;
    if (number) number.textContent = String(score);
    if (word) word.dataset.level = level;
    return;
  }

  const drawable = svg.createDrawable(arc);
  animate(drawable, {
    draw: ["0 0", "0 1"],
    duration: 850,
    ease: "outExpo",
  });
  animate(number, {
    textContent: [0, score],
    duration: 850,
    round: 1,
    ease: "outQuad",
    modifier: (v) => String(Math.round(v)),
  });
  animate(ringEl.querySelector(".ring-fill-color"), {
    opacity: [0, 1],
    duration: 600,
  });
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
