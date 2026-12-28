// The History tab of the test live view (#3766), pure: what it shows, from the runs three queries of nereus-checks give
// (last-runs, last-check-runs, last-failures), and its markup. A lane a group and a bar a run, the newest at the right, on a
// large screen; one list on a phone. No name of a check or a layer is here. The approved mockup:
// docs/specs/portal-pattern/checks-live.html.
import { fair, pastRun, stepsOf } from "./checks-model.js";
import { ago, durationOf, shortOf, wordsOf } from "./checks-text.js";
import { TONES, badgeOf, barHtml, chip, esc, face, icon, mark, mono, nameOf, ownerOf, plainBy, stepsHtml, titleOf } from "./checks-view.js";

export const GROUPS = ["layer", "check", "who", "machine"];
// The most runs of a lane: what the queries give of a layer and of a check.
const MOST = { layer: 20, check: 10, who: 20, machine: 20 };
const FAILURES = { wide: 2, two: 1, phone: 3 };
// The names of layers, checks and machines are their senders': so many lanes are drawn, those that ran last, in turns by sender;
// and so many layers are offered on a phone.
const MOST_LANES = 60;
const MOST_CHIPS = 30;
// A bar's scale stops at so many times the budget, or the second longest run, so one false duration flattens no lane.
const FAR = 10;
// Pixels: the tallest bar, and what is under it, its time and its name.
const TALL = 56;
const UNDER = 36;

const keyOf = {
  layer: (run) => run.layer, check: (run) => run.check, machine: (run) => run.machine,
  who: (run) => JSON.stringify([run.actor, run.who.kind, run.who.name]),
};
const byName = (one, other) => one.localeCompare(other);

// past, checks and failures: the rows of the three queries, null for one not read; layers: layersOf's, in the order of their
// budgets; reading: the tab's own queries were not answered yet; slots: how many bars a lane has room for. A lane is there for a group with a run or a failure, after Mine.
export function historyOf({ past, checks, failures, layers = [], steps = [], group = "layer", layer = "", slots = 20, mine = false, me = "", now, open = "", more = "", reading = false }) {
  const read = (rows) => (rows ?? []).map((row) => pastRun(row, now));
  const lately = read(past), ofChecks = read(checks), failed = read(failures);
  const only = mine && Boolean(me), own = (runs) => (only ? runs.filter((run) => run.who.person === me) : runs);
  const source = group === "check" ? ofChecks : lately, shown = own(source), bad = own(failed);
  // The checks each layer has among everything read: a layer's budget is of all of them together.
  const checksOf = new Map();
  for (const run of [...lately, ...ofChecks, ...failed]) checksOf.set(run.layer, (checksOf.get(run.layer) ?? new Set()).add(run.check));
  // Not known until the query of each check is read.
  const alone = (name) => Boolean(checks) && checksOf.get(name)?.size === 1, place = new Map((layers ?? []).map((each, at) => [each.name, at]));
  const lanes = new Map();
  const laneOf = (run) => {
    const key = keyOf[group](run);
    if (!lanes.has(key)) lanes.set(key, { key, first: run, runs: [], bad: [] });
    return lanes.get(key);
  };
  const fresh = (one, other) => other.started - one.started;
  for (const run of [...shown].sort(fresh)) laneOf(run).runs.push(run);
  for (const run of [...bad].sort(fresh)) laneOf(run).bad.push(run);
  const rank = (lane) => place.get(lane.first.layer) ?? place.size;
  const named = { layer: (lane) => lane.first.layer, check: (lane) => lane.first.check, who: (lane) => lane.first.who.name, machine: (lane) => lane.first.machine }[group];
  const lastOf = (lane) => Math.max(...[lane.runs[0], lane.bad[0]].filter(Boolean).map((run) => run.started));
  const drawn = fair([...lanes.values()].sort((one, other) => lastOf(other) - lastOf(one)), (lane) => (lane.runs[0] ?? lane.bad[0]).actor).slice(0, MOST_LANES);
  const inOrder = drawn.sort((one, other) => (group === "layer" || group === "check" ? rank(one) - rank(other) : 0) || byName(named(one), named(other)));
  const most = Math.min(slots, MOST[group]);
  const every = [...lately, ...ofChecks, ...failed];
  const chosen = open ? every.find((run) => run.id === open) ?? null : null, listed = more ? lanes.get(more) ?? null : null;
  const inLayer = (runs) => (layer ? runs.filter((run) => run.layer === layer) : runs);
  return {
    group, layer, most, me, now, reading, mine: only, unknown: mine && !me, unread: group === "check" ? !checks : !past, failuresUnread: !failures,
    hidden: source.length - shown.length, left: lanes.size - drawn.length,
    lanes: inOrder.map((lane) => {
      const runs = lane.runs.slice(0, most).reverse(), one = alone(lane.first.layer);
      // The line is for a lane whose runs are all of a layer's one check.
      const budget = one && (group === "layer" || group === "check") ? runs.at(-1)?.budget ?? null : null;
      return { ...lane, runs, alone: one, budget, about: (layers ?? []).find((each) => each.name === lane.first.layer) ?? null, title: named(lane), failed: runs.filter((run) => run.state === "failed").length };
    }),
    layers: [...new Set([...(layers ?? []).map((each) => each.name), ...fair([...lately].sort(fresh)).map((run) => run.layer)])].slice(0, MOST_CHIPS),
    last: inLayer(own(lately)).sort(fresh).slice(0, 20), lastBad: inLayer(bad).sort(fresh).slice(0, FAILURES.phone),
    chosen, chosenAlone: chosen ? alone(chosen.layer) : false, chosenSteps: chosen ? stepsOf(chosen, steps, now) : null, listed,
  };
}

// A query not answered yet did not fail.
const unreadOf = (world, t) => (world.reading ? t.reading : t.unread);
const joined = (...parts) => parts.filter(Boolean).join(" · ");
const testOf = (run) => run.failure.split("::").at(-1);
const median = (times) => {
  const sorted = times.filter((time) => time !== null).sort((one, other) => one - other), half = Math.floor(sorted.length / 2);
  return !sorted.length ? null : sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2;
};
const lengthOf = (run) => (run.seconds === null ? "–" : durationOf(run.seconds));
// What a run's button says after the words on it, so its name starts with what is seen (WCAG 2.5.3).
const sr = (...parts) => `<span class="sr">${esc(joined(...parts))}</span>`;
const sayRun = (run, t, lang, me) => joined(run.check, t.state[run.state], lengthOf(run), ago(run.age, lang), plainBy(run.who, t, me));
// Under a bar there is room for a few letters: whose agent it is goes first, so the name an agent took is never read alone.
const underOf = (who, t, me) => joined(ownerOf(who, t, me), who.name || t.nobody);

function laneWords(lane, world, t) {
  const count = `<span>${esc(t.laneRuns(lane.runs.length, lane.failed))}</span>`, { about, first } = lane;
  if (world.group === "layer") {
    const time = about && about.median !== null ? t.median(durationOf(about.median)) : "", budget = about && about.budget ? t.budgetOf(durationOf(about.budget)) : "";
    return `<b class="ell" title="${esc(lane.title)}">${esc(lane.title)}</b><span>${esc([time, budget].filter(Boolean).join(", "))}</span>${about && about.budget && !lane.alone ? `<span>${esc(t.together)}</span>` : ""}${about ? `<span class="lane-badge">${badgeOf(about, t)}</span>` : ""}`;
  }
  if (world.group === "check") {
    const time = median(lane.runs.filter((run) => run.state === "passed").map((run) => run.seconds));
    return `<b class="ell" title="${esc(lane.title)}">${esc(lane.title)}</b><span class="ell">${esc([first.layer, time === null ? "" : t.median(durationOf(time))].filter(Boolean).join(", "))}</span>${count}`;
  }
  if (world.group === "machine") return `<b class="ell">${esc(lane.title || t.nobody)}</b>${count}`;
  const others = ownerOf(first.who, t, world.me);
  return `<b class="lane-who">${face(first.who, t, 20)}<span class="ell">${first.who.name ? esc(first.who.name) : esc(t.nobody)}</span></b>${others ? `<span class="ell">${esc(others)}</span>` : ""}${count}`;
}

const failureHtml = (run, t, lang, me, short) => `<button type="button" class="lane-failure" data-action="past" data-run="${esc(run.id)}" data-key="b-${esc(run.id)}">${mark("failed", 18)}`
  + `<span class="grow"><b class="ell">${esc(short ? ago(run.age, lang) : `${run.check}, ${ago(run.age, lang)}`)}</b>${short || !run.failure ? "" : `<span class="ell">${esc(testOf(run))}</span>`}</span>${sr(short && run.check, t.state[run.state], lengthOf(run), plainBy(run.who, t, me), short && testOf(run))}</button>`;

function laneHtml(lane, at, world, t, lang, two) {
  const times = lane.runs.map((run) => run.seconds).filter((time) => time !== null).sort((one, other) => other - one), usual = Math.max(lane.budget ?? 0, times[1] ?? times[0] ?? 0);
  const top = Math.max(lane.budget ?? 0, 1, Math.min(times[0] ?? 0, Math.max(1, usual) * FAR)), tall = (time) => Math.min(TALL, Math.max(2, (time / top) * TALL)).toFixed(1);
  const byWho = world.group === "check" || (world.group === "layer" && lane.alone), under = (run) => (byWho ? underOf(run.who, t, world.me) : run.check);
  // The tooltip lies over the bar, hidden from a screen reader: as the button's own title it would say the run a second time.
  const unseen = (run) => sr(byWho && run.check, t.state[run.state], run.seconds >= 60 && lengthOf(run), ago(run.age, lang), !byWho && plainBy(run.who, t, world.me));
  const bars = lane.runs.map((run) => `<button type="button" class="run" data-state="${run.state}" data-action="past" data-run="${esc(run.id)}" data-key="r-${esc(run.id)}">`
    + `${run.state === "failed" ? `<span class="cross" aria-hidden="true">×</span>` : ""}<i data-h="${tall(run.seconds ?? 0)}"></i><span class="mono">${esc(run.seconds === null ? "–" : shortOf(run.seconds))}</span><span class="run-name ell">${esc(under(run))}</span>${unseen(run)}<span class="run-tip" title="${esc(sayRun(run, t, lang, world.me))}" aria-hidden="true"></span></button>`).join("");
  const empty = '<i class="slot" aria-hidden="true"></i>'.repeat(Math.max(0, world.most - lane.runs.length)), few = two ? FAILURES.two : FAILURES.wide;
  const line = lane.budget ? `<span class="budget-line" data-b="${(UNDER + Number(tall(lane.budget))).toFixed(1)}"></span>` : "";
  const bad = lane.bad.length ? lane.bad.slice(0, few).map((run) => failureHtml(run, t, lang, world.me, two)).join("") + (lane.bad.length > few ? `<button type="button" class="lane-more" data-action="more" data-value="${esc(lane.key)}">${esc(t.moreFailures(lane.bad.length - few))}</button>` : "")
    : `<span>${esc(world.failuresUnread ? unreadOf(world, t) : t.noFailures)}</span>`;
  const shaded = (two ? Math.floor(at / 2) : at) % 2;
  return `<section class="lane${shaded ? " shaded" : ""}" data-key="l-${esc(lane.key)}" aria-label="${esc(lane.title || t.nobody)}"><div class="lane-words">${laneWords(lane, world, t)}</div><div class="bars" data-slots="${world.most}">${empty}${bars}${line}</div><div class="lane-bad">${bad}</div></section>`;
}

const noteOf = (world, t) => (world.unknown ? t.mineUnknown : world.mine ? t.mineOn(world.hidden) : "");
const mineChip = (world, t) => `<button type="button" class="nk-chip" data-action="mine" data-key="mine" aria-pressed="${world.mine || world.unknown}">${esc(t.mine)}</button>`;

// The lanes, under the strip with the grouping and Mine. two: the lanes of a check go two to a row.
export function lanesHtml(world, lang, { two = false } = {}) {
  const t = wordsOf(lang);
  const groups = GROUPS.map((name) => `<button type="button" data-action="group" data-value="${name}" data-key="by-${name}" aria-pressed="${world.group === name}">${esc(t.groups[name])}</button>`).join("");
  const key = `<span class="key"><i></i>${esc(t.state.passed)}</span><span class="key" data-state="failed"><i></i>${esc(t.state.failed)}</span><span class="key" data-state="stopped"><i></i>${esc(t.state.stopped)}</span><span class="key"><i class="dashed"></i>${esc(t.budget)}</span>`;
  const body = world.lanes.length ? world.lanes.map((lane, at) => laneHtml(lane, at, world, t, lang, two)).join("") : `<p class="words" data-key="none">${esc(world.unread ? unreadOf(world, t) : world.mine ? t.noneMineRead : t.noneRead)}</p>`;
  return `<div class="history-strip" data-key="strip"><div class="by-group" role="group" aria-label="${esc(t.groupBy)}"><span>${esc(t.groupBy)}</span><div class="segments">${groups}</div></div><span class="mine-on ell" role="status">${esc(noteOf(world, t))}</span>${mineChip(world, t)}</div>`
    + `<div class="lanes${two ? " pairs" : ""}" data-key="lanes-${world.group}">${body}</div>${world.left ? `<p class="words" data-key="left">${esc(t.moreLanes(world.left))}</p>` : ""}`
    + `<div class="history-foot" data-key="foot"><span>${esc(t.shows[world.group](world.most))}</span><span class="keys" aria-hidden="true">${key}</span></div>`;
}

function rowHtml(run, t, lang, me, bad) {
  const second = bad ? (run.failure ? `<span class="card-line ell mono">${esc(testOf(run))}</span>` : "") : `<span class="by">${face(run.who, t, 16)}<span class="ell">${nameOf(run.who, t)}${titleOf(run.who, t, me) ? ` · ${esc(titleOf(run.who, t, me))}` : ""}</span></span>`;
  return `<button type="button" class="failure" data-action="past" data-run="${esc(run.id)}" data-key="${bad ? "x" : "h"}-${esc(run.id)}">${mark(run.state, 24)}<span class="grow"><b class="ell">${esc(run.check)}</b><span class="card-line">${esc(joined(run.layer, t.state[run.state], ago(run.age, lang)))}</span>${second}</span>${mono(lengthOf(run))}</button>`;
}

// One list, on a phone: the last failures, then the last runs, of the layer the person picks.
export function rowsHtml(world, lang) {
  const t = wordsOf(lang);
  const chips = ["", ...world.layers].map((name) => `<button type="button" class="nk-chip" data-action="layer" data-value="${esc(name)}" data-key="y-${esc(name)}" aria-pressed="${world.layer === name}">${esc(name || t.allLayers)}</button>`).join("");
  const list = (runs, bad, none) => (runs.length ? `<div class="failures">${runs.map((run) => rowHtml(run, t, lang, world.me, bad)).join("")}</div>` : `<p class="words">${esc(none)}</p>`);
  return `<div class="nk-chips" data-key="chips">${mineChip(world, t)}${chips}</div>${noteOf(world, t) ? `<p class="mine-on" role="status" data-key="note">${esc(noteOf(world, t))}</p>` : ""}`
    + `<section class="group" data-key="bad"><h3>${esc(t.lastFailures)}</h3>${list(world.lastBad, true, world.failuresUnread ? unreadOf(world, t) : t.noFailures)}</section>`
    + `<section class="group" data-key="last"><h3>${esc(t.lastRuns)}</h3>${list(world.last, false, world.unread ? unreadOf(world, t) : world.mine ? t.noneMineRead : t.noneRead)}</section>`;
}

// What the side sheet says: a run, or the failures of a lane. null with neither: it closes.
export function sheetOf(world, lang) {
  const t = wordsOf(lang), run = world.chosen;
  if (!run) {
    if (!world.listed?.bad.length) return null;
    const { listed } = world, name = keyOf[world.group] === keyOf.who ? listed.first.who.name : listed.key;
    return { title: t.failuresOf(name || t.nobody), html: `<div class="failures">${listed.bad.map((each) => rowHtml(each, t, lang, world.me, true)).join("")}</div>` };
  }
  const { who } = run, title = titleOf(who, t, world.me), own = world.chosenSteps?.own ? world.chosenSteps : null;
  const budget = !run.budget ? t.noBudget : world.chosenAlone ? t.of(durationOf(run.budget)) : t.ofLayer(durationOf(run.budget));
  return {
    title: run.check,
    html: `<article class="past" data-key="p-${esc(run.id)}"><p>${chip(TONES[run.state], t.state[run.state])}</p><p class="by">${face(who, t, 22)}<span>${nameOf(who, t)}${title ? ` · ${esc(title)}` : ""}</span></p>`
      + `<p class="card-line">${esc(joined(run.layer, run.machine, t.ended(t.state[run.state], ago(run.age, lang))))}</p>`
      + `${run.failure ? `<div class="first-failure"><b>${esc(t.firstFailure)}</b><span>${esc(run.failure)}</span></div>` : ""}`
      + `<p><span class="big mono">${esc(lengthOf(run))}</span> <span class="card-line">${esc(budget)}</span></p>`
      + `${run.budget && world.chosenAlone && run.seconds !== null ? barHtml(run.seconds, run.budget) : ""}`
      + `${own ? stepsHtml(own, t, lang) : `<p class="card-line">${esc(t.stepsMissing)}</p>`}</article>`,
  };
}
