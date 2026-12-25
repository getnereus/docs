// The markup of the test live view (#3766), from worldOf's data: pure strings, every value of an event escaped. The portal's CSP
// takes no inline style, so a bar's place and width are data-l and data-w, in percent, which the element writes (checks.js).
import { MOST_CARDS, MOST_FAILURES } from "./checks-model.js";
import { ago, clockOf, durationOf, wordsOf } from "./checks-text.js";

export const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => `&#${char.charCodeAt(0)};`.replace("&#60;", "&lt;").replace("&#62;", "&gt;"));

const DISC = "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z";
const ICONS = {
  passed: `${DISC}m-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z`,
  failed: `${DISC}m5 13.59L15.59 17 12 13.41 8.41 17 7 15.59 10.59 12 7 8.41 8.41 7 12 10.59 15.59 7 17 8.41 13.41 12 17 15.59z`,
  waiting: "M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z",
  running: `${DISC}m-2 14.5v-9l6 4.5-6 4.5z`,
  stopped: `${DISC}m4 14H8V8h8v8z`,
  lost: `${DISC}m1 17h-2v-2h2v2zm2.07-7.75l-.9.92C13.45 12.9 13 13.5 13 15h-2v-.5c0-1.1.45-2.1 1.17-2.83l1.24-1.26c.37-.36.59-.86.59-1.41 0-1.1-.9-2-2-2s-2 .9-2 2H8c0-2.21 1.79-4 4-4s4 1.79 4 4c0 .88-.36 1.68-.93 2.25z`,
  agent: "M20 9V7c0-1.1-.9-2-2-2h-3c0-1.66-1.34-3-3-3S9 3.34 9 5H6c-1.1 0-2 .9-2 2v2c-1.66 0-3 1.34-3 3s1.34 3 3 3v4c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2v-4c1.66 0 3-1.34 3-3s-1.34-3-3-3zM7.5 11.5c0-.83.67-1.5 1.5-1.5s1.5.67 1.5 1.5S9.83 13 9 13s-1.5-.67-1.5-1.5zM16 17H8v-2h8v2zm-1-4c-.83 0-1.5-.67-1.5-1.5S14.17 10 15 10s1.5.67 1.5 1.5S15.83 13 15 13z",
  person: "M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z",
  close: "M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z",
  next: "M10 6L8.59 7.41 13.17 12l-4.58 4.59L10 18l6-6z",
  lock: "M18 8h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm-6 9c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2zm3.1-9H8.9V6c0-1.71 1.39-3.1 3.1-3.1 1.71 0 3.1 1.39 3.1 3.1v2z",
  science: "M19.8 18.4 14 10.67V6.5l1.35-1.69c.26-.33.03-.81-.39-.81H9.04c-.42 0-.65.48-.39.81L10 6.5v4.17L4.2 18.4c-.49.66-.02 1.6.8 1.6h14c.82 0 1.29-.94.8-1.6z",
};
export const icon = (name, size = 22) => `<svg class="ic" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${ICONS[name]}"></path></svg>`;

// The NDS state chip's tones; a stopped run and a lost one are quiet.
export const TONES = { running: "info", waiting: "warning", failed: "error", passed: "ok", stopped: "quiet", lost: "quiet" };
export const chip = (tone, word) => `<span class="nk-state-chip" data-tone="${tone}">${esc(word)}</span>`;
export const mark = (state, size) => `<span class="tone" data-state="${state}">${icon(state, size)}</span>`;
export const mono = (value) => `<span class="mono">${esc(value)}</span>`;

export const face = (who, t, size = 18) => `<span class="face" role="img" aria-label="${esc(t[who.kind])}">${icon(who.kind, size)}</span>`;
// The person's name of a run with no agent; an actor the API has no name for keeps none.
export const nameOf = (who, t) => (who.name ? `<b>${esc(who.name)}</b>` : esc(t.nobody));
// An agent's name and title are what its sender wrote, so whose agent it is, the checked part, goes beside them unless it is the
// person looking.
export const ownerOf = (who, t, me) => (who.kind !== "agent" || (me && who.person === me) ? "" : who.person || t.nobody);
export const titleOf = (who, t, me = "") => (who.kind === "agent" ? [ownerOf(who, t, me), who.title].filter(Boolean).join(" · ") : who.name ? t.terminal : "");
const moreHtml = (count, t) => (count > 0 ? `<p class="words">${esc(t.more(count))}</p>` : "");
const by = (who, t, me) => `<span class="by">${face(who, t)}<span class="ell">${nameOf(who, t)}${titleOf(who, t, me) ? ` · ${esc(titleOf(who, t, me))}` : ""}</span></span>`;
export const plainBy = (who, t, me = "") => [who.name || t.nobody, ownerOf(who, t, me)].filter(Boolean).join(" · ");
const joined = (...parts) => parts.filter(Boolean).join(" · ");

// The budget sits at the same place in every bar, so the time past it shows by its length.
const FULL = 2.3;
export function barHtml(time, budget) {
  const share = time / budget, percent = (value) => ((Math.min(value, FULL) / FULL) * 100).toFixed(2);
  const past = share > 1 ? `<span class="past" data-l="${percent(1)}" data-w="${(percent(share) - percent(1)).toFixed(2)}"></span>` : "";
  return `<div class="bar" aria-hidden="true"><span class="in" data-w="${percent(Math.min(share, 1))}"></span>${past}<span class="limit" data-l="${percent(1)}"></span></div>`;
}

function against(run, t) {
  if (run.state === "lost") return t.noSign(durationOf(run.silent));
  if (!run.budget || run.seconds === null) return "";
  const left = run.budget - run.seconds;
  if (left < 0) return `<span class="over">${esc(t.over(durationOf(-left)))}</span>`;
  return esc((run.ended === null ? t.left : t.under)(durationOf(left)));
}

const stepLine = (run, t) => (run.waitsFor ? esc(t.waitsFor(run.step, run.waitsFor)) : run.step ? esc(t.at(run.step)) : "");
const tally = (runs, t) => ["running", "waiting"].map((state) => [runs.filter((run) => run.state === state).length, t.count[state]]).filter(([count]) => count).map((each) => each.join(" ")).join(" · ");

// A run in the list: a button that brings it to the main shot, or opens it on a phone. alone: outside its conductor's group;
// main: it is on the main shot, so only a phone, which does not show that, has its card.
function cardHtml(run, t, { alone = false, who = run.who, main = false, me = "" } = {}) {
  const older = who.title && run.who.title !== who.title ? esc(t.startedAs(run.who.title)) : "";
  return `<button type="button" class="card${main ? " one" : ""}" data-state="${run.state}" data-action="open" data-run="${esc(run.id)}" data-key="r-${esc(run.id)}">`
    + `<span class="card-top">${mark(run.state)}<span class="card-name">${esc(run.check)}</span>${mono(durationOf(run.seconds))}</span>`
    + `${alone ? by(run.who, t, me) : ""}<span class="card-line">${joined(esc(run.layer), esc(run.machine), older)}</span>`
    + `<span class="card-line">${joined(stepLine(run, t), against(run, t)) || esc(t.noStep)}</span></button>`;
}

function shortLine(short, t) {
  if (!short.length) return "";
  const words = short.length === 1 ? t.shortOne(short[0].check, durationOf(short[0].seconds)) : t.shortMany(short.length);
  return `<p class="short">${mark("running", 16)}${esc(words)}</p>`;
}

function groupHtml(group, world, t) {
  const { who } = group, most = world.picked ? group.rows.length : MOST_CARDS, main = group.rows.find((run) => world.main && run.id === world.main.id);
  return `<section class="group" data-key="g-${esc(group.key)}"><div class="group-head">${by(who, t, world.me)}<span class="group-count">${esc(tally([...group.rows, ...group.short], t))}</span></div>${shortLine(group.short, t)}`
    + `${main ? `<p class="short two">${icon(main.state, 16)}${esc(t.onMain(main.check))}</p>` : ""}`
    + `${group.rows.slice(0, most).map((run) => cardHtml(run, t, { who, main: run === main })).join("")}${moreHtml(group.rows.length - most, t)}</section>`;
}

// The phone's first look: whether something failed, else when the last failure was.
function verdictHtml(world, t, lang) {
  const failed = world.failing[0], lost = world.lost[0], old = [...world.failures].sort((one, other) => one.age - other.age)[0], run = failed || lost;
  if (run) {
    const line = failed ? joined(run.step ? t.at(run.step) : "", ago(run.age, lang), plainBy(run.who, t, world.me)) : joined(t.noSign(durationOf(run.silent)), plainBy(run.who, t, world.me));
    return `<button type="button" class="verdict" data-state="${run.state}" data-action="open" data-run="${esc(run.id)}" data-key="verdict">${icon(run.state, 40)}<span class="grow"><b>${esc((failed ? t.failing : t.lostOne)(run.check))}</b><span>${esc(line)}</span></span>${icon("next", 24)}</button>`;
  }
  const line = !old ? t.noFailure : (old.passedSince ? t.lastFailure : t.oldFailure)(ago(old.age, lang));
  return `<div class="verdict" data-state="passed" data-key="verdict-ok">${icon("passed", 40)}<span class="grow"><b>${esc(world.mine ? t.noneMineFailing : t.noneFailing)}</b><span>${esc(line)}</span></span></div>`;
}

function countsHtml(world, t, lang) {
  if (!world.groups.length) {
    const last = world.ended[0];
    return `<p class="counts-none">${esc(world.mine ? t.quietMine : t.quiet)}.${last ? ` ${esc(t.lastRun(last.check, t.state[last.state].toLowerCase(), ago(last.age, lang)))}` : ""}</p>`;
  }
  // A count shows its runs alone, and the whole screen again; one of none does nothing, so it is no button.
  const cell = (state, count) => {
    const [tag, does] = count ? ["button", ` type="button" data-action="count" data-value="${state}" aria-pressed="${world.picked === state}"`] : ["div", ""];
    return `<${tag} class="count" data-key="count-${state}"${does}>${mark(state, 24)}<b>${count || esc(t.none)}</b>${esc(t.count[state])}</${tag}>`;
  };
  return `<div class="counts">${cell("running", world.running.length)}${cell("waiting", world.waiting.length)}</div>${world.picked ? `<p class="picked-on" role="status">${esc(t.pickedOn[world.picked])}</p>` : ""}`;
}

export const badgeOf = (layer, t) => (layer.status === "over budget" ? chip("over", t.badge.over) : layer.status === "within budget" ? chip("ok", t.badge.within) : layer.status === "no budget" ? chip("quiet", t.badge.none) : chip("quiet", t.badge.unknown));

// The phone's layers: the ones over their budget with their bars, the others named.
function layersCard(layers, t) {
  if (!layers) return `<p class="words">${esc(t.layersFailed)}</p>`;
  if (!layers.length) return "";
  const names = (status, words) => { const found = layers.filter((layer) => layer.status === status); return found.length ? words(found.map((layer) => layer.name).join(", ")) : ""; };
  const over = layers.filter((layer) => layer.over > 0);
  const rest = [over.length ? names("within budget", t.withinList) : "", names("no budget", t.noBudgetList), names("no passing run", t.noRunList)].filter(Boolean).join(" ");
  return `<section class="layers-card"><h3>${esc(over.length ? t.overCount(over.length) : layers.some((layer) => layer.status === "within budget") ? t.within : t.layers)}</h3>`
    + over.map((layer) => `<div class="layer-row"><span>${esc(layer.name)}</span>${barHtml(layer.median, layer.budget)}<span class="mono over">+${esc(durationOf(layer.over))}</span></div>`).join("")
    + `${rest ? `<p>${esc(rest)}</p>` : ""}</section>`;
}

function failureRow(run, t, lang, me) {
  return `<button type="button" class="failure" data-action="open" data-run="${esc(run.id)}" data-key="f-${esc(run.id)}">${mark("failed", 24)}<span class="grow"><b class="ell">${esc(run.check)}</b>`
    + `<span class="card-line">${joined(esc(run.layer), esc(ago(run.age, lang)), esc(t.after(durationOf(run.seconds))))}</span>${by(run.who, t, me)}</span>${run.passedSince ? chip("ok", t.passedSince) : chip("error", t.notSince)}</button>`;
}

export function mineHtml(world, lang) {
  const t = wordsOf(lang);
  return `<div class="nk-chips" data-key="chips"><button type="button" class="nk-chip" data-action="mine" data-key="mine" aria-pressed="${world.mine || world.unknown}">${esc(t.mine)}</button></div>`
    + `${world.mine || world.unknown ? `<p class="mine-on" role="status" data-key="mine-on">${esc(world.unknown ? t.mineUnknown : t.mineOn(world.hidden))}</p>` : ""}`;
}

// The list's pane; with a count picked, its runs alone under the first look. What only a phone shows is .one, what only a list beside the main shot shows is .two.
export function listHtml(world, lang) {
  const t = wordsOf(lang), look = [...world.failing, ...world.lost].filter((run) => !world.main || run.id !== world.main.id);
  const running = world.groups.length ? world.groups.map((group) => groupHtml(group, world, t)).join("") : `<p class="words two" data-key="none">${esc(world.mine ? t.noneMineRunning : t.noneRunning)}</p>`;
  const first = `${mineHtml(world, lang)}<div class="one stack" data-key="first">${verdictHtml(world, t, lang)}${countsHtml(world, t, lang)}${world.picked ? "" : layersCard(world.layers, t)}</div>`;
  if (world.picked) return `${first}${running}`;
  // On a phone the verdict already opens the first one.
  const others = [...world.failing, ...world.lost].slice(1);
  const section = (title, runs, name) => (runs.length ? `<section class="group ${name}" data-key="look-${name}"><h3>${esc(title)}</h3>${runs.slice(0, MOST_CARDS).map((run) => cardHtml(run, t, { alone: true, me: world.me })).join("")}${moreHtml(runs.length - MOST_CARDS, t)}</section>` : "");
  return `${first}${section(t.look, look, "two")}${section(t.look, others, "one")}${world.groups.length ? `<h3 class="one" data-key="progress">${esc(t.progress)}</h3>` : ""}${running}`
    + `<section class="group" data-key="failed-hour"><h3>${esc(t.failedHour)}</h3>${world.failures.length ? `<div class="failures">${world.failures.slice(0, MOST_FAILURES).map((run) => failureRow(run, t, lang, world.me)).join("")}</div>${moreHtml(world.failures.length - MOST_FAILURES, t)}` : `<p class="words">${esc(t.noFailure)}.</p>`}</section>`;
}

function thirdHtml(run, t, lang) {
  const [word, line] = run.state === "lost" ? [t.state.lost, t.lostWords(clockOf(run.sign, lang))]
    : run.state === "failed" ? [t.state.failed, joined(run.step ? t.at(run.step) : "", t.failedAfter(durationOf(run.seconds)))]
    : run.ended !== null ? [t.state[run.state], t.endedAfter(t.state[run.state], durationOf(run.seconds))]
    : [run.state === "waiting" ? t.state.waiting : t.now, run.waitsFor ? t.waitsFor(run.step, run.waitsFor) : run.step ? t.at(run.step) : t.noStep];
  return `<div class="third" data-state="${run.state}"><span class="third-tag">${icon(run.state, 20)}${esc(word)}</span><span class="third-line">${esc(line)}</span></div>`;
}

// The steps under the run on the main shot, each with its time.
export function stepsHtml(steps, t, lang) {
  if (!steps) return "";
  if (!steps.rows.length) return `<p class="words" data-key="steps-none">${esc(steps.unread ? t.stepsUnread : t.stepsNone)}</p>`;
  const row = (step) => `<li${step.now ? ' aria-current="step"' : ""}${step.failed ? ' data-state="failed"' : ""}><span class="step-name">${step.failed ? icon("failed", 18) : ""}${esc(step.name)}${step.now ? `<span class="step-now">${esc(t.now)}</span>` : ""}</span>`
    + `<span class="card-line">${step.waited ? esc(t.waited(durationOf(step.waited))) : ""}</span>${mono(step.seconds === null ? "–" : durationOf(step.seconds))}</li>`;
  return `<section class="steps" data-key="steps"><h3>${esc(steps.own ? t.stepsOwn : t.stepsPassed(ago(steps.age, lang)))}</h3>${steps.missing ? `<p class="words">${esc(t.stepsMissing)}</p>` : ""}<ol>${steps.rows.map(row).join("")}</ol>${moreHtml(steps.more, t)}</section>`;
}

function lastHtml(world, t, lang) {
  const unread = world.unread ? `<p class="words">${esc(t.unread)}</p>` : "";
  if (!world.ended.length) return unread || `<p class="words">${esc(t.noLast)}</p>`;
  return `<h3>${esc(t.lastRuns)}</h3><ul class="last">${world.ended.slice(0, 10).map((run) => `<li>${mark(run.state)}<b class="ell">${esc(run.check)}</b><span class="last-layer ell">${esc(run.layer)}</span>${by(run.who, t, world.me)}`
    + `${mono(run.seconds === null ? "" : durationOf(run.seconds))}<span class="last-when">${esc(ago(run.age, lang))}</span></li>`).join("")}</ul>${unread}`;
}

// The main shot, or what the screen says with no run long enough for one. headed: the name and the state are in the item's header.
export function itemHtml(world, lang, { headed = false } = {}) {
  const t = wordsOf(lang), run = world.main;
  if (!run) {
    const some = world.groups.length > 0;
    return `<div class="quiet" data-key="quiet"><h2>${esc(some ? t.quietShort : world.mine ? t.quietMine : t.quiet)}</h2>${some ? `<p>${esc(t.quietLine)}</p>` : ""}${lastHtml(world, t, lang)}</div>`;
  }
  const { who } = run, when = run.ended === null ? t.started(clockOf(run.started, lang)) : t.ended(t.state[run.state], ago(run.age, lang));
  return `<article class="main" data-state="${run.state}" data-key="m-${esc(run.id)}-${run.state}">`
    + `${headed ? "" : `<div class="main-top">${icon("science", 32)}<h2>${esc(run.check)}</h2>${chip(TONES[run.state], t.state[run.state])}<span class="why">${esc(t.why[world.why])}</span></div>`}`
    + `<div class="main-who">${face(who, t, 26)}${nameOf(who, t)}<span>${esc(titleOf(who, t, world.me))}</span></div>`
    + `<p class="main-line">${joined(esc(run.layer), esc(run.machine), esc(when))}</p>`
    + `<div class="main-time"><span class="big mono">${esc(durationOf(run.seconds))}</span><span class="of">${esc(run.state === "lost" ? t.lastSeen : run.budget ? t.of(durationOf(run.budget)) : t.noBudget)}</span><span class="say">${against(run, t)}</span></div>`
    + `${run.budget ? barHtml(run.seconds, run.budget) : ""}${thirdHtml(run, t, lang)}${stepsHtml(world.steps, t, lang)}</article>`;
}

// The layers under the two panes, on a large screen; null when they could not be read.
export function stripHtml(layers, lang) {
  const t = wordsOf(lang);
  if (!layers) return `<p class="words">${esc(t.layersFailed)}</p>`;
  if (!layers.length) return "";
  return `<h3>${esc(t.layers)}: ${esc(t.layersLine)}</h3><div class="cells">${layers.map((layer) => {
    const failed = layer.ends.filter((state) => state === "failed").length;
    return `<div class="cell"><div class="cell-top"><b class="ell">${esc(layer.name)}</b>${badgeOf(layer, t)}</div><div class="cell-time mono">${esc(layer.median === null ? "–" : durationOf(layer.median))}${layer.budget ? ` <small>/ ${esc(durationOf(layer.budget))}</small>` : ""}</div>`
      + `${layer.budget && layer.median !== null ? barHtml(layer.median, layer.budget) : '<div class="bar none"></div>'}`
      + `<div class="ends" role="img" aria-label="${esc(t.ends(failed, layer.ends.length))}">${layer.ends.map((state) => `<i data-state="${state}"></i>`).join("")}</div></div>`;
  }).join("")}</div>`;
}

// What takes the whole screen: no Access, no data, or a first read that failed.
export function emptyHtml(kind, lang, problem = null) {
  const t = wordsOf(lang);
  const [glyph, title, line] = kind === "noAccess" ? ["lock", t.noAccess, t.noAccessLine] : kind === "noData" ? ["science", t.noData, t.noDataLine] : ["lost", t.failed, problem || ""];
  return `<div class="empty" data-key="empty-${kind}">${icon(glyph, 56)}<h2>${esc(title)}</h2><p>${esc(line)}</p>${kind === "failed" ? `<button type="button" class="nk-button" data-action="retry" data-key="retry">${esc(t.retry)}</button>` : ""}</div>`;
}
