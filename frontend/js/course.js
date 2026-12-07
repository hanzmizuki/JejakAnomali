/* course.js — short course on /learn.html: 4 lessons, each = one tip +
 * 2–3 practice messages. Progress saved in localStorage (ja.course).
 * Runs fully in the browser; DOM via el() only. */
import { el, clear } from "./safe-dom.js?v=20";
import { icon } from "./icons.js?v=20";
import { t, lang } from "./i18n.js?v=20";
import { reduced } from "./motion.js?v=20";
import { COURSE } from "./course-data.js?v=20";

const L = () => (lang() === "en" ? "en" : "ms");
let host = null;
let st = null; // { done: [bool per lesson], lesson: open lesson, q, answered, score, phase }

function loadProgress() {
  const fresh = { done: COURSE.map(() => false), lesson: 0, score: 0, q: 0, answered: null, phase: "menu" };
  try {
    const saved = JSON.parse(localStorage.getItem("ja.course") || "null");
    if (saved && Array.isArray(saved.done)) fresh.done = COURSE.map((_, i) => saved.done[i] === true);
    else if (saved && typeof saved.lesson === "number") fresh.done = COURSE.map((_, i) => i < saved.lesson); // old format
  } catch { /* ignore */ }
  return fresh;
}

const allDone = () => st.done.every(Boolean);
const nextOpen = () => Math.max(0, st.done.indexOf(false));   // first lesson not finished yet

function saveProgress() {
  try {
    localStorage.setItem("ja.course", JSON.stringify({ done: st.done }));
  } catch { /* storage blocked — progress just won't persist */ }
}

/* ---------- question card (reuses the quiz visual language) ---------- */

function messageBody(q, reveal) {
  const p = el("p", { class: "chat-text" });
  if (!reveal) { p.append(q.text); return p; }
  const spans = (q.flags || [])
    .map((f, n) => ({ n: n + 1, start: q.text.indexOf(f.q), len: f.q.length }))
    .filter((s) => s.start >= 0)
    .sort((a, b) => a.start - b.start);
  let cursor = 0;
  for (const s of spans) {
    if (s.start < cursor) continue;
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

/* ---------- screens ---------- */

function lessonMeta(i) {
  return COURSE[i];
}

function totalQuestions() {
  return COURSE.reduce((n, l) => n + l.questions.length, 0);
}

function renderMenu() {
  st.phase = "menu";
  const started = st.done.some(Boolean);
  const cards = COURSE.map((l, i) => {
    const done = st.done[i];
    const current = !done && i === nextOpen();
    return el("button", {
      type: "button",
      class: "card course-lesson",
      "data-state": done ? "done" : current ? "current" : "open",
      onclick: () => startLesson(i),
    },
      el("span", { class: "ico-box" }, icon(done ? "check-circle" : l.icon, 24)),
      el("span", { class: "course-lesson-copy" },
        el("strong", {}, t(`course.l${i + 1}T`)),
        el("small", { class: "muted" },
          done ? t("course.done") : `${l.questions.length} · ${t("course.start")}`)),
      el("span", { class: "course-arrow", "aria-hidden": "true" }, icon("arrow-right", 18)));
  });
  clear(host).append(
    el("div", { class: "quiz-card card card-lg stack" },
      el("p", { class: "muted small" }, t("course.sub")),
      el("div", { class: "stack" }, cards),
      started ? el("p", { class: "small muted" }, t("course.prog")) : null,
      started
        ? el("button", { type: "button", class: "btn btn-ghost", onclick: restart },
            icon("refresh", 18), t("course.restart"))
        : null));
}

function restart() {
  st.done = COURSE.map(() => false);
  st.lesson = 0; st.score = 0;
  saveProgress();
  renderMenu();
}

function startLesson(i) {
  st.lesson = i;
  st.q = 0;
  st.score = 0;
  st.answered = null;
  saveProgress();
  renderTip();
}

function renderTip() {
  st.phase = "tip";
  const l = lessonMeta(st.lesson);
  const prog = el("div", { class: "meter-fill" });
  requestAnimationFrame(() => { prog.style.transform = `scaleX(${(st.lesson / COURSE.length).toFixed(3)})`; });
  clear(host).append(el("div", { class: "quiz-card card card-lg stack" },
    el("div", { class: "quiz-progress" },
      el("div", { class: "row-between" },
        el("span", { class: "muted small" }, t(`course.l${st.lesson + 1}T`)),
        el("span", { class: "mono small" }, `${st.lesson + 1}/${COURSE.length}`)),
      el("div", { class: "meter-track", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(COURSE.length),
        "aria-valuenow": String(st.lesson), "aria-label": t("quiz.progress") }, prog)),
    el("span", { class: "ico-box", "aria-hidden": "true" }, icon(l.icon, 30)),
    el("h3", {}, t("course.tip")),
    el("p", { class: "course-tip" }, l.tip[L()]),
    el("button", { type: "button", class: "btn btn-primary btn-lg btn-block", onclick: renderQuestion },
      icon("zap", 20), t("course.practice"))));
  host.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
}

function renderQuestion() {
  st.phase = "question";
  const l = lessonMeta(st.lesson);
  if (st.q >= l.questions.length) { renderLessonDone(); return; }
  const q = l.questions[st.q];
  const reveal = st.answered !== null;
  clear(host);
  const card = el("div", { class: "quiz-card card card-lg stack" },
    el("div", { class: "quiz-progress" },
      el("div", { class: "row-between" },
        el("span", { class: "muted small" }, t("quiz.question").replace("{n}", st.q + 1).replace("{total}", l.questions.length)),
        el("span", { class: "mono small" }, `${t("quiz.score")}: ${st.score}`)),
      el("div", { class: "meter-track", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(l.questions.length),
        "aria-valuenow": String(st.q), "aria-label": t("quiz.progress") },
        el("div", { class: "meter-fill" }))),
    el("h3", { class: "quiz-ask" }, t("quiz.ask")), chatCard(q, reveal));

  requestAnimationFrame(() => {
    const bar = card.querySelector(".meter-fill");
    if (bar) bar.style.transform = `scaleX(${(st.q / l.questions.length).toFixed(3)})`;
  });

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
      el("ol", { class: "quiz-flags" }, (q.flags || []).map((f) => el("li", {}, el("strong", {}, `“${f.q}”`), " — ", f[L()]))),
      el("p", { class: "quiz-why" }, q.why[L()]));
    card.append(fb, el("button", { type: "button", class: "btn btn-primary btn-lg btn-block", id: "course-next", onclick: next },
      st.q === l.questions.length - 1 ? t("course.lessonDone") : t("quiz.next"), icon("arrow-right", 20)));
    requestAnimationFrame(() => fb.focus({ preventScroll: true }));
  }
  host.append(card);
}

function answer(choice) {
  if (st.answered !== null) return;
  st.answered = choice;
  if (choice === lessonMeta(st.lesson).questions[st.q].answer) st.score++;
  renderQuestion();
  host.querySelector(".quiz-feedback")?.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "nearest" });
}

function next() {
  st.answered = null;
  st.q++;
  const l = lessonMeta(st.lesson);
  if (st.q >= l.questions.length) renderLessonDone();
  else renderQuestion();
  host.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
  host.querySelector("button")?.focus({ preventScroll: true });
}

function renderLessonDone() {
  st.done[st.lesson] = true;
  saveProgress();
  showLessonDone();
}

function showLessonDone() {
  st.phase = "done";
  if (allDone()) { renderCourseDone(); return; }
  const l = COURSE[st.lesson];
  clear(host).append(el("div", { class: "quiz-card card card-lg stack" },
    el("span", { class: "ico-box", "data-level": "safe", "aria-hidden": "true" }, icon("check-circle", 30)),
    el("h3", {}, t("course.lessonDone")),
    el("p", { class: "muted" }, t(`course.l${st.lesson + 1}T`) || ""),
    el("p", { class: "quiz-big mono" }, `${st.score}/${l.questions.length}`),
    el("button", { type: "button", class: "btn btn-primary btn-lg btn-block", onclick: () => { st.lesson = nextOpen(); st.q = 0; st.score = 0; st.answered = null; renderTip(); } },
      icon("arrow-right", 20), t("course.nextLesson"))));
  host.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
}

function renderCourseDone() {
  clear(host).append(el("div", { class: "quiz-card card card-lg quiz-result", "data-level": "safe" },
    el("span", { class: "ico-box quiz-trophy", "data-level": "safe", "aria-hidden": "true" }, icon("shield", 34)),
    el("h3", { tabindex: "-1", id: "course-result-h" }, t("course.resultTitle")),
    el("p", { class: "muted" }, t("course.resultSub")),
    el("div", { class: "action-row" },
      el("a", { class: "btn btn-primary", href: "/check.html" }, icon("search", 20), t("landing.cta")),
      el("button", { type: "button", class: "btn btn-ghost", onclick: restart },
        icon("refresh", 20), t("course.restart")))));
  requestAnimationFrame(() => document.getElementById("course-result-h")?.focus({ preventScroll: true }));
}

/* re-render in the new language without losing progress */
export function relabelCourse() {
  if (!host) return;
  if (st.phase === "menu") renderMenu();
  else if (st.phase === "tip") renderTip();
  else if (st.phase === "done") showLessonDone();
  else renderQuestion();
}

export function mountCourse(target) {
  host = target;
  if (!host) return;
  st = loadProgress();
  if (allDone()) renderCourseDone();
  else renderMenu();
}
