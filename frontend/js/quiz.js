/* quiz.js — "Penipuan atau Bukan?" practice quiz on /learn.html.
 * Runs fully in the browser: no network, nothing stored except the best
 * score in localStorage (ja.quizBest). DOM via el() only. */
import { el, clear } from "./safe-dom.js?v=21";
import { icon } from "./icons.js?v=21";
import { t, lang } from "./i18n.js?v=21";
import { reduced } from "./motion.js?v=21";
import { QUIZ } from "./quiz-data.js?v=21";

const L = () => (lang() === "en" ? "en" : "ms");
let host = null;
let st = null;

function shuffle(list) {
  const a = list.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function newGame() {
  st = { order: shuffle(QUIZ), i: 0, score: 0, answered: null };
}

/* message text with numbered highlights (only after answering) */
function messageBody(q, reveal) {
  const p = el("p", { class: "chat-text" });
  if (!reveal) { p.append(q.text); return p; }
  const spans = q.flags
    .map((f, n) => ({ n: n + 1, start: q.text.indexOf(f.q), len: f.q.length }))
    .filter((s) => s.start >= 0)
    .sort((a, b) => a.start - b.start);
  let cursor = 0;
  for (const s of spans) {
    if (s.start < cursor) continue; // overlapping flag: skip highlight, still listed below
    p.append(q.text.slice(cursor, s.start));
    p.append(el("mark", { class: "quiz-mark", "data-level": q.answer === "scam" ? "scam" : "safe" },
      q.text.slice(s.start, s.start + s.len),
      el("sup", { "aria-hidden": "true" }, String(s.n))));
    cursor = s.start + s.len;
  }
  p.append(q.text.slice(cursor));
  return p;
}

function chatCard(q, reveal) {
  const initial = (q.from.replace(/[^A-Za-z]/g, "")[0] || "#").toUpperCase();
  return el("figure", { class: "chat-card", "aria-label": `${q.channel} — ${q.from}` },
    el("figcaption", { class: "chat-head" },
      el("span", { class: "chat-avatar", "aria-hidden": "true" }, initial),
      el("span", { class: "chat-who" }, el("strong", {}, q.from), el("small", {}, q.channel))),
    el("div", { class: "chat-bubble" }, messageBody(q, reveal), el("span", { class: "chat-time" }, q.time)));
}

function progress() {
  const total = st.order.length;
  const bar = el("div", { class: "meter-fill" });
  requestAnimationFrame(() => { bar.style.transform = `scaleX(${(st.i / total).toFixed(3)})`; });
  return el("div", { class: "quiz-progress" },
    el("div", { class: "row-between" },
      el("span", { class: "muted small" }, t("quiz.question").replace("{n}", st.i + 1).replace("{total}", total)),
      el("span", { class: "mono small" }, `${t("quiz.score")}: ${st.score}`)),
    el("div", { class: "meter-track", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(total),
      "aria-valuenow": String(st.i), "aria-label": t("quiz.progress") }, bar));
}

function renderQuestion() {
  const q = st.order[st.i];
  const reveal = st.answered !== null;
  clear(host);
  const card = el("div", { class: "quiz-card card card-lg stack" }, progress(),
    el("h3", { class: "quiz-ask" }, t("quiz.ask")), chatCard(q, reveal));

  if (!reveal) {
    card.append(el("div", { class: "quiz-choices" },
      el("button", { type: "button", class: "btn btn-lg quiz-btn", "data-level": "scam", onclick: () => answer("scam") },
        icon("alert-octagon", 22), t("quiz.scam")),
      el("button", { type: "button", class: "btn btn-lg quiz-btn", "data-level": "safe", onclick: () => answer("safe") },
        icon("check-circle", 22), t("quiz.safe"))));
  } else {
    const right = st.answered === q.answer;
    const fb = el("div", { class: "quiz-feedback", "data-level": right ? "safe" : "scam", tabindex: "-1", role: "status" },
      el("p", { class: "quiz-verdict" }, icon(right ? "check-circle" : "x", 22),
        el("span", {}, right ? t("quiz.right") : t("quiz.wrong")),
        el("span", { class: "badge", "data-level": q.answer === "scam" ? "scam" : "safe" },
          q.answer === "scam" ? t("quiz.isScam") : t("quiz.isSafe"))),
      el("ol", { class: "quiz-flags" }, q.flags.map((f) => el("li", {}, el("strong", {}, `“${f.q}”`), " — ", f[L()]))),
      el("p", { class: "quiz-why" }, q.why[L()]));
    const last = st.i === st.order.length - 1;
    card.append(fb, el("button", { type: "button", class: "btn btn-primary btn-lg btn-block", id: "quiz-next", onclick: next },
      t(last ? "quiz.finish" : "quiz.next"), icon("arrow-right", 20)));
    requestAnimationFrame(() => fb.focus({ preventScroll: true }));
  }
  host.append(card);
}

function answer(choice) {
  if (st.answered !== null) return;
  st.answered = choice;
  if (choice === st.order[st.i].answer) st.score++;
  renderQuestion();
  host.querySelector(".quiz-feedback")?.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "nearest" });
}

function next() {
  st.answered = null;
  st.i++;
  if (st.i >= st.order.length) renderResult(); else renderQuestion();
  host.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
  host.querySelector("button")?.focus({ preventScroll: true });
}

function tier(score, total) {
  const r = score / total;
  if (r === 1) return ["quiz.tier4", "safe", "shield"];
  if (r >= 0.7) return ["quiz.tier3", "safe", "check-circle"];
  if (r >= 0.4) return ["quiz.tier2", "caution", "alert"];
  return ["quiz.tier1", "scam", "graduation"];
}

async function shareQuiz() {
  const url = `${location.origin}/learn.html#quiz`;
  const text = t("quiz.shareText");
  try {
    if (navigator.share) { await navigator.share({ title: "JejakAnomali", text, url }); return; }
    await navigator.clipboard.writeText(`${text} ${url}`);
    host.querySelector("#quiz-share-status").textContent = t("shared.copied");
  } catch { /* user cancelled */ }
}

function renderResult() {
  const total = st.order.length;
  let best = 0;
  try {
    best = Math.max(Number(localStorage.getItem("ja.quizBest") || 0), st.score);
    localStorage.setItem("ja.quizBest", String(best));
  } catch { best = st.score; }
  const [key, level, ic] = tier(st.score, total);
  clear(host).append(el("div", { class: "quiz-card card card-lg quiz-result", "data-level": level },
    el("span", { class: "ico-box quiz-trophy", "data-level": level, "aria-hidden": "true" }, icon(ic, 34)),
    el("p", { class: "quiz-big mono" }, `${st.score}/${total}`),
    el("h3", { tabindex: "-1", id: "quiz-result-h" }, t(key)),
    el("p", { class: "muted" }, t(`${key}D`)),
    el("p", { class: "small muted" }, `${t("quiz.best")}: ${best}/${total}`),
    el("div", { class: "action-row" },
      el("button", { type: "button", class: "btn btn-primary", onclick: () => { newGame(); renderQuestion(); } },
        icon("refresh", 20), t("quiz.again")),
      el("button", { type: "button", class: "btn btn-secondary", onclick: shareQuiz }, icon("share", 20), t("quiz.share")),
      el("a", { class: "btn btn-ghost", href: "/check.html" }, icon("search", 20), t("landing.cta"))),
    el("p", { class: "small muted", id: "quiz-share-status", "aria-live": "polite" })));
  requestAnimationFrame(() => document.getElementById("quiz-result-h")?.focus({ preventScroll: true }));
}

function renderIntro() {
  clear(host).append(el("div", { class: "quiz-card card card-lg quiz-intro" },
    el("span", { class: "ico-box", "aria-hidden": "true" }, icon("brain", 30)),
    el("div", { class: "stack-sm" },
      el("h3", {}, t("quiz.introTitle")),
      el("p", { class: "muted" }, t("quiz.introBody").replace("{total}", QUIZ.length))),
    el("button", { type: "button", class: "btn btn-primary btn-lg", onclick: () => { newGame(); renderQuestion(); } },
      icon("zap", 20), t("quiz.start"))));
}

/* re-render in the new language without losing progress */
export function relabelQuiz() {
  if (!host) return;
  if (!st) renderIntro();
  else if (st.i >= st.order.length) renderResult();
  else renderQuestion();
}

export function mountQuiz(target) {
  host = target;
  if (!host) return;
  renderIntro();
}
