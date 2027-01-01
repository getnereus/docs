// The portal's home screen (#740): is this instance all right? Reads what GET /v1/status answers (#739, the contract of
// `nereus status --output json`: {installation, registry, items: [{reef, nereid, reefs, version, status, reason, createdAt, icon}]}, and nameOrigin,
// nameMeaning and nameLink where a Nereid says why it has its name, #1730, drawn by name-origin.js)
// and says it as Material 3 draws it: a summary with the worst state, the rows that need attention first, and each
// Nereid's signals (#744) in a list or a grid. Pure: no DOM,
// so node tests it (test_status.mjs); app.js draws.

const CORE = "core";
const READY = "Ready";
const WAITING = "Waiting";
// Past this distance (half the finger's, in px) a pull refreshes; the indicator never goes further than the ceiling.
const THRESHOLD = 72;
const CEILING = 96;

// A state's level, which picks its chip's colour: green Ready, grey Waiting, amber anything else (NotReady, ...).
export function level(state) {
  if (state === READY) {
    return "ready";
  }
  return state === WAITING ? "waiting" : "attention";
}

const RANK = { ready: 0, waiting: 1, attention: 2 };

// The instance's state: the worst of its rows (Ready < Waiting < any other); the first of the worst when several.
export function worst(items) {
  let found = READY;
  for (const row of items || []) {
    if (RANK[level(row.status)] > RANK[level(found)]) {
      found = row.status || "Unknown";
    }
  }
  return found;
}

// The summary card, counted from the entries the list draws (#2562), so the card, the chips and the list's headers agree:
// the worst state, the entries (total), the distinct reefs among them (two Nereids of one reef count it once), the
// entries with a Nereid and the others (a reef waiting for one, or an older API's row with none), how many entries are
// in each state, and whether only the core is there.
export function summary(answer) {
  const items = (answer && Array.isArray(answer.items) ? answer.items : []).filter(Boolean);
  const all = entries(items);
  const reefs = new Set(all.flatMap((entry) => (Array.isArray(entry.reefs) && entry.reefs.length ? entry.reefs : [entry.reef])));
  const by = (wanted) => all.filter((entry) => level(entry.status) === wanted).length;
  const nereidCount = all.filter(hasNereid).length;
  const state = worst(all);
  return {
    state,
    level: level(state),
    total: all.length,
    reefs: reefs.size,
    nereids: nereidCount,
    others: all.length - nereidCount,
    attention: by("attention"),
    waiting: by("waiting"),
    ready: by("ready"),
    empty: [...reefs].every((reef) => reef === CORE),
  };
}

// The rows in two groups: the ones that need attention (amber first, then the waiting ones) and the good ones, each in
// the order the API gives.
export function groups(items) {
  const rows = (items || []).filter(Boolean);
  return {
    attention: [...rows.filter((row) => level(row.status) === "attention"), ...rows.filter((row) => level(row.status) === "waiting")],
    good: rows.filter((row) => level(row.status) === "ready"),
  };
}

// How long ago a row was created (or a pod started, #2176), as `nereus status` prints it (45s, 8m, 3h, 2d), or "-" when
// it says no time. RFC 3339: fractions of a second and an offset are read too.
export function age(created, now = Date.now()) {
  if (typeof created !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)$/.test(created)) {
    return "-";
  }
  const seconds = Math.max(0, Math.floor((now - Date.parse(created)) / 1000));
  for (const [unit, size] of [["d", 86400], ["h", 3600], ["m", 60]]) {
    if (seconds >= size) {
      return `${Math.floor(seconds / size)}${unit}`;
    }
  }
  return `${seconds}s`;
}

// Pull to refresh: the indicator follows the finger at half its distance, up to the ceiling; past the threshold, letting
// go refreshes.
export function pull(distance) {
  const offset = Math.min(CEILING, Math.max(0, Math.round(distance / 2)));
  return { offset, ready: offset >= THRESHOLD };
}

// Whether the portal draws its own pull. overscroll-behavior-y: contain turns off Chrome's pull to reload; an installed
// app (standalone) has no pull of its own on Android or iOS. In a tab of Safari on iOS the browser's pull reloads anyway
// (WebKit bug 275947), and a reload signs in again silently: the portal leaves the gesture to the browser there.
export function gesture({ standalone, ios }) {
  return Boolean(standalone) || !ios;
}

// The Nereids' signals (#744): GET /v1/status gives a row with a Nereid `signals` ({rate, errorRatio, p95Seconds,
// saturation, stuckSeconds, series: {rate: [...]}}), null without the metrics reef; a failed query nulls only its field,
// which reads as a dash, never as 0.
const MISSING = "–";

function finite(value) {
  return typeof value === "number" && Number.isFinite(value);
}

function number(value, digits, locale) {
  return value.toLocaleString(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

// What core's one row named before its two (#2195): an older API's answer still has it.
const BUILT_IN = "built-in";

// Whether a row has a Nereid of its own, with signals and a detail screen: core's rows, the Nereus API and thetis
// (#2195), do; core's built-in of an older API and a reef without one ("-") do not, nor does a reef the core's Nereid
// serves (tenancy, teams, #1137): its card is the core's.
export function hasNereid(row) {
  return Boolean(row && row.nereid && row.nereid !== "-" && row.nereid !== BUILT_IN && !(row.nereid === CORE && row.reef !== CORE));
}

// The icon a row draws (#1773): its own, which GET /v1/status gives each row from its Nereid's image label (core's and a
// reef's with no Nereid from the CLI); else the reef's from its screens (reefIcons, an older API); else "default". The
// name is checked as ADR 0022 checks a screen's: an answer is untrusted input.
const ICON = /^[a-z0-9-]{1,40}$/;

export function icon(row, reefIcons = new Map()) {
  if (row && typeof row.icon === "string" && ICON.test(row.icon)) {
    return row.icon;
  }
  const reefs = row && reefIcons.get(row.reef);
  return typeof reefs === "string" && ICON.test(reefs) ? reefs : "default";
}

// A row's signals, or null: only a row with a Nereid carries them.
export function signals(row) {
  return hasNereid(row) && row.signals && typeof row.signals === "object" ? row.signals : null;
}

// Whether the instance has metrics at all: some row with a Nereid carries signals. False when no row has a Nereid.
export function metrics(items) {
  return (items || []).some((row) => signals(row) !== null);
}

// The rate of passes or requests: per minute under 0.1/s (4.8/min), else per second (0.31/s, 12.5/s), whole from 100
// (125/s), in k from 1000 and M from a million (1.2k/s, 32k/s, 2.5M/s), so a RED line fits 340 px (#2308).
export function rate(value, locale = "en") {
  if (!finite(value)) {
    return MISSING;
  }
  if (value < 0.1) {
    return `${number(value * 60, 1, locale)}/min`;
  }
  if (value >= 1e6) {
    return `${number(value / 1e6, 1, locale)}M/s`;
  }
  if (value >= 1e3) {
    return `${number(value / 1e3, value < 1e4 ? 1 : 0, locale)}k/s`;
  }
  return `${number(value, value < 10 ? 2 : value < 100 ? 1 : 0, locale)}/s`;
}

// A ratio in percent: one decimal under 1% (0.5%), whole above. The share of passes that failed, the saturation.
export function percent(value, locale = "en") {
  if (!finite(value)) {
    return MISSING;
  }
  const share = value * 100;
  return `${number(share, share > 0 && share < 1 ? 1 : 0, locale)}%`;
}

export const errors = percent;

// The 95th percentile of a pass: in ms under one second (840ms), else in seconds (1.2s).
export function p95(value, locale = "en") {
  if (!finite(value)) {
    return MISSING;
  }
  return value < 1 ? `${Math.round(value * 1000)}ms` : `${number(value, 1, locale)}s`;
}

// The RED line of a row with signals: its three texts and whether the errors read red (above zero); null without
// signals.
export function red(row, locale = "en") {
  const found = signals(row);
  if (!found) {
    return null;
  }
  return {
    rate: rate(found.rate, locale),
    errors: errors(found.errorRatio, locale),
    p95: p95(found.p95Seconds, locale),
    failing: finite(found.errorRatio) && found.errorRatio > 0,
  };
}

// The filter chips: all the rows, the ones that need attention (amber or waiting), or the ready ones.
export const FILTERS = ["all", "attention", "ready"];

// The search by name (#2303, spec 0014): a case-insensitive substring of the reef's or the Nereid's name, together with
// the chips; blank text (spaces only) searches nothing. A row with no Nereid is found by its reef only.
export function matches(row, text = "") {
  const wanted = String(text || "").trim().toLowerCase();
  if (!wanted) {
    return true;
  }
  const reefs = Array.isArray(row.reefs) ? row.reefs : [];
  return [row.reef, row.nereid, ...reefs].some((name) => typeof name === "string" && name.toLowerCase().includes(wanted));
}

// Where a name holds the text, to underline it in the row: [before, hit, after], or null when it does not.
export function marked(name, text = "") {
  const wanted = String(text || "").trim().toLowerCase();
  const value = typeof name === "string" ? name : "";
  const at = wanted ? value.toLowerCase().indexOf(wanted) : -1;
  if (at < 0) {
    return null;
  }
  return [value.slice(0, at), value.slice(at, at + wanted.length), value.slice(at + wanted.length)];
}

export function filtered(items, chosen, text = "") {
  const rows = (items || []).filter((row) => row && matches(row, text));
  if (chosen === "attention") {
    return rows.filter((row) => level(row.status) !== "ready");
  }
  if (chosen === "ready") {
    return rows.filter((row) => level(row.status) === "ready");
  }
  return rows;
}

// A row that names no Nereid ("-", or none): a reef waiting for one when it waits.
function unnamed(row) {
  return !row.nereid || row.nereid === "-";
}

// The reefs waiting for a Nereid (#2416): the rows with none that wait, listed under the grid with no metrics.
export function unserved(items) {
  return (items || []).filter((row) => row && unnamed(row) && level(row.status) === "waiting");
}

// The grid's cards, one per Nereid (#2416): the rows of a Nereid grouped, in the API's order, each card the row of its
// Nereid's own screen (the core's for core, tenancy and teams) with `reefs`, every reef it serves (the API's field, else
// the rows'), and the worst state and its reason among its rows. A reef waiting for a Nereid has no card (unserved); a
// row of an older API with no Nereid keeps a card of its own.
export function nereids(items) {
  const found = new Map();
  for (const row of (items || []).filter(Boolean)) {
    if (unnamed(row) && level(row.status) === "waiting") {
      continue;
    }
    const key = unnamed(row) ? `reef:${row.reef}` : `nereid:${row.nereid}`;
    if (!found.has(key)) {
      found.set(key, []);
    }
    found.get(key).push(row);
  }
  return [...found.values()].map((rows) => {
    const base = rows.find(hasNereid) || rows[0];
    const given = Array.isArray(base.reefs) ? base.reefs.filter((reef) => typeof reef === "string" && reef) : [];
    const reefs = given.length ? given : [base.reef, ...rows.map((row) => row.reef).filter((reef) => reef !== base.reef)];
    const state = worst(rows);
    const worse = rows.find((row) => (row.status || "Unknown") === state) || base;
    return { ...base, reefs: [...new Set(reefs)], status: worse.status, reason: worse.reason ?? null };
  });
}

// What both views of the Status screen draw (#2416): one entry per Nereid, then the reefs waiting for one.
export function entries(items) {
  return [...nereids(items), ...unserved(items)];
}

// What the list draws under a filter and a search (#2562): the entries shown, and the three groups they fall in, the
// reefs waiting for a Nereid under their own title and the Nereids split into the ones that need attention and the good
// ones. The groups add up to the entries shown, so each group's header counts what the chosen filter shows.
export function listed(items, chosen = "all", text = "") {
  const shown = filtered(entries(items), chosen, text);
  const waits = unserved(shown);
  const { attention, good } = groups(shown.filter((item) => !waits.includes(item)));
  return { shown, attention, good, unserved: waits };
}

// A card's two lines (#2416): the Nereid and the reefs it serves (core · tenancy · teams); a card with no Nereid, of an
// older API, names its reef and a dash.
export function face(card) {
  if (!card || unnamed(card)) {
    return { title: card ? card.reef : "", subtitle: "—" };
  }
  const reefs = Array.isArray(card.reefs) && card.reefs.length ? card.reefs : [card.reef];
  return { title: card.nereid, subtitle: reefs.join(" · ") };
}

// A sparkline of a series in a box of width x height: the line and the area under it as SVG paths, the highest point at
// the top (a flat series lies on the bottom), a missing point skipped; null under two points.
export function sparkline(series, width = 100, height = 28) {
  const values = Array.isArray(series) ? series : [];
  const points = values.map((value, index) => [index, value]).filter(([, value]) => finite(value));
  if (points.length < 2) {
    return null;
  }
  const max = Math.max(...points.map(([, value]) => value));
  const step = width / (values.length - 1);
  const xy = points.map(([index, value]) => [
    Number((index * step).toFixed(1)),
    Number((max > 0 ? height - 2 - (Math.max(0, value) / max) * (height - 4) : height - 2).toFixed(1)),
  ]);
  const line = xy.map(([x, y], index) => `${index ? "L" : "M"}${x},${y}`).join(" ");
  const [first] = xy;
  const last = xy[xy.length - 1];
  return { line, area: `M${first[0]},${height} ${line.replace(/^M/, "L")} L${last[0]},${height} Z` };
}

// A Nereid's own screen (#2176, spec 0013's Detail): reached by a hash route, so a reload or a shared link reopens it;
// its numbers come from GET /v1/status/<reef>/<nereid>?range=<range> ({reef, nereid, range, step, at, signals, pods,
// missing}), signals or pods null without the metrics reef, any field null when its query failed.
export const RANGES = ["5m", "1h", "24h", "7d"];
export const DEFAULT_RANGE = "1h";
// How often the screen asks again, in seconds: the API's step for the range, never faster than the scrape interval.
const STEPS = { "5m": 30, "1h": 30, "24h": 300, "7d": 900 };

export function step(range) {
  return STEPS[range] || STEPS[DEFAULT_RANGE];
}

const ROUTE = /^#\/nereids\/([^/]+)\/([^/]+)(?:\/([^/]*))?\/?$/;

// The route of a hash: {reef, nereid, range} for #/nereids/<reef>/<nereid>/<range> (an unknown or missing range reads as
// 1h), null for any other hash or a row with no Nereid of its own.
export function route(hash) {
  const found = ROUTE.exec(typeof hash === "string" ? hash : "");
  if (!found) {
    return null;
  }
  let reef;
  let nereid;
  try {
    reef = decodeURIComponent(found[1]);
    nereid = decodeURIComponent(found[2]);
  } catch (error) {
    return null;
  }
  if (!hasNereid({ reef, nereid })) {
    return null;
  }
  return { reef, nereid, range: RANGES.includes(found[3]) ? found[3] : DEFAULT_RANGE };
}

// The hash of a route, the range checked.
export function routeHash({ reef, nereid, range }) {
  return `#/nereids/${encodeURIComponent(reef)}/${encodeURIComponent(nereid)}/${RANGES.includes(range) ? range : DEFAULT_RANGE}`;
}

// The Nereid a desktop's split shows while none is chosen (#1815, slice 2): the first one needing attention, in the
// home's order, else the first row with a Nereid; null with none. Its route has the default range.
export function firstPick(items) {
  const { attention, good } = groups((Array.isArray(items) ? items : []).filter(hasNereid));
  const row = attention[0] || good[0];
  return row ? { reef: row.reef, nereid: row.nereid, range: DEFAULT_RANGE } : null;
}

// The API's path for a route.
export function detailPath({ reef, nereid, range }) {
  return `/v1/status/${encodeURIComponent(reef)}/${encodeURIComponent(nereid)}?range=${RANGES.includes(range) ? range : DEFAULT_RANGE}`;
}

// CPU in millicores, as Kubernetes writes a request (162m).
export function cores(value) {
  return finite(value) ? `${Math.round(value * 1000)}m` : MISSING;
}

// Memory in Mi under 1 Gi (205Mi), else in Gi with one decimal (1.5Gi), as Kubernetes writes a limit.
export function bytes(value, locale = "en") {
  if (!finite(value)) {
    return MISSING;
  }
  const mebibytes = value / 2 ** 20;
  return mebibytes < 1024 ? `${Math.round(mebibytes)}Mi` : `${number(value / 2 ** 30, 1, locale)}Gi`;
}

// A meter of a value against its limit: the filled share (0 to 1) and its level (error from 90%, warning from 70%);
// null with no value or no limit.
export function meter(value, limit) {
  if (!finite(value) || !finite(limit) || limit <= 0) {
    return null;
  }
  const ratio = Math.min(1, Math.max(0, value / limit));
  return { ratio: Number(ratio.toFixed(3)), level: ratio >= 0.9 ? "error" : ratio >= 0.7 ? "warning" : "ok" };
}

// A long name cut in the middle, its start and its end kept (nereus-flux-…-qdmup): a pod's name says the most at both.
export function middle(text, max = 28) {
  const value = String(text ?? "");
  if (value.length <= max) {
    return value;
  }
  const tail = Math.floor((max - 1) / 2);
  return `${value.slice(0, max - 1 - tail)}…${value.slice(value.length - tail)}`;
}

// A chart of a series of [time, value] in a box of width x height: time across, the highest value at the top (a flat
// series lies on the bottom); a null value breaks the line, a lone point draws a dot. The line and the area under each
// run as SVG paths; null with no value at all.
export function chart(series, width = 100, height = 40) {
  const points = (Array.isArray(series) ? series : []).filter((point) => Array.isArray(point) && finite(point[0]));
  const values = points.map(([, value]) => value).filter(finite);
  if (!values.length) {
    return null;
  }
  const first = points[0][0];
  const span = points[points.length - 1][0] - first;
  const max = Math.max(...values);
  const x = (time) => Number((span > 0 ? ((time - first) / span) * width : width).toFixed(1));
  const y = (value) => Number((max > 0 ? height - 2 - (Math.max(0, value) / max) * (height - 4) : height - 2).toFixed(1));
  const runs = [];
  let run = null;
  for (const [time, value] of points) {
    if (!finite(value)) {
      run = null;
      continue;
    }
    if (!run) {
      run = [];
      runs.push(run);
    }
    run.push([x(time), y(value)]);
  }
  const line = runs.map((each) => {
    const [[x0, y0]] = each;
    const rest = each.slice(1).map(([px, py]) => ` L${px},${py}`).join("");
    return `M${x0},${y0}${each.length > 1 ? rest : " h0.1"}`;
  }).join(" ");
  const area = runs.filter((each) => each.length > 1)
    .map((each) => `M${each[0][0]},${height} ${each.map(([px, py]) => `L${px},${py}`).join(" ")} L${each[each.length - 1][0]},${height} Z`)
    .join(" ");
  return { line, area, gaps: runs.length > 1 };
}

// A line or an area of chart() on its way from another line's shape (#4904), part from 0 to 1: each point of d stays where
// it is across the box and moves in height from where the other line passed there. A point at base (an area's foot) stays.
const POINT = /([ML])(-?[\d.]+),(-?[\d.]+)/g;

export function between(d, from, base = null) {
  const old = [...String(from).matchAll(POINT)].map(([, , x, y]) => [Number(x), Number(y)]).filter(([, y]) => y !== base);
  if (!old.length) {
    return () => d;
  }
  // Both lists run left to right, so one walk finds where the old line passed at each new point.
  let next = 0;
  const height = (x) => {
    if (next > 0 && old[next - 1][0] >= x) {
      next = 0;
    }
    while (next < old.length && old[next][0] < x) {
      next += 1;
    }
    if (next === 0 || next === old.length) {
      return old[Math.min(next, old.length - 1)][1];
    }
    const [[x0, y0], [x1, y1]] = [old[next - 1], old[next]];
    return y0 + ((y1 - y0) * (x - x0)) / (x1 - x0);
  };
  // The path cut around the heights that move: the text kept, then the height it starts at and the one it ends at.
  const text = [];
  const moved = [];
  let kept = 0;
  for (const found of d.matchAll(POINT)) {
    const [whole, , x, y] = found;
    if (Number(y) !== base) {
      const end = found.index + whole.length;
      text.push(d.slice(kept, end - y.length));
      moved.push([height(Number(x)), Number(y)]);
      kept = end;
    }
  }
  const rest = d.slice(kept);
  return (part) => moved.reduce((out, [was, to], i) => out + text[i] + Number((was + (to - was) * part).toFixed(1)), "") + rest;
}

// A series of [seconds, value] as a desktop chart plots it (#1815, Apache ECharts): [milliseconds, value], a missing
// value null (the line breaks there), a point with no time dropped; null with no value at all, as chart.
export function plotted(series) {
  const points = (Array.isArray(series) ? series : []).filter((point) => Array.isArray(point) && finite(point[0]));
  if (!points.some(([, value]) => finite(value))) {
    return null;
  }
  return points.map(([time, value]) => [time * 1000, finite(value) ? value : null]);
}

// The format of each card's value, by its key, for a desktop chart's axis and tooltip (#1815).
export const FORMATS = { rate, errors: percent, duration: p95, saturation: percent, cpu: cores, memory: bytes };

// The missing values of the answer ({queueDepth: "#1814"}), grouped by the issue they wait for, in the answer's order:
// {a: "#1", b: "#2", c: "#2"} gives [{keys: ["a"], issue: "#1"}, {keys: ["b", "c"], issue: "#2"}].
export function waiting(missing) {
  const groups = new Map();
  for (const [key, issue] of Object.entries(missing && typeof missing === "object" ? missing : {})) {
    if (typeof issue !== "string" || !issue) {
      continue;
    }
    if (!groups.has(issue)) {
      groups.set(issue, []);
    }
    groups.get(issue).push(key);
  }
  return [...groups].map(([issue, keys]) => ({ keys, issue }));
}

const OOM = "OOMKilled";

// The Reefs a Nereid serves and the kinds it looks after in each (#2417): the answer's reefs ([{name, kinds: [{kind,
// plural, group, count}] or null}]), each kind's count a whole number in the locale's digits, or null when the API has
// none (it reads as no number, never 0); a Reef's kinds null when the API could not read them. Untrusted input: a Reef
// or a kind with no name is left out.
export function reefKinds(reefs, locale = "en") {
  const named = (value) => typeof value === "string" && value !== "";
  return (Array.isArray(reefs) ? reefs : []).filter((reef) => reef && named(reef.name)).map((reef) => {
    const kinds = Array.isArray(reef.kinds)
      ? reef.kinds.filter((kind) => kind && named(kind.kind)).map((kind) => {
        const count = finite(kind.count) && kind.count >= 0 ? Math.round(kind.count) : null;
        return {
          kind: kind.kind,
          resource: named(kind.plural) && named(kind.group) ? `${kind.plural}.${kind.group}` : "",
          count,
          shown: count === null ? null : count.toLocaleString(locale),
        };
      })
      : null;
    return { name: reef.name, kinds };
  });
}

// The Deployment's {ready, desired} replicas, each a whole number or null; null when neither is.
function replicas(found) {
  const count = (value) => (finite(value) ? value : null);
  const ready = found ? { ready: count(found.ready), desired: count(found.desired) } : null;
  return ready && (ready.ready !== null || ready.desired !== null) ? ready : null;
}

// The screen's numbers from the API's answer: whether there are metrics at all, the four RED cards, the pods' CPU and
// memory with their requests, the VPA recommender's recommendation (#2205) and meters, the Deployment's ready over
// desired replicas (#2177), the restarts, one line per pod, the missing values, the Reefs and their kinds (#2417). A value null reads as null (its card
// says "no data"), never as 0. awaitingRecommendation: neither CPU nor memory has one yet (about 24 h of metrics).
export function detail(answer, locale = "en", now = Date.now()) {
  const found = answer && typeof answer === "object" ? answer : {};
  const given = (value) => (value && typeof value === "object" ? value : null);
  const metricsThere = Boolean(given(found.signals) || given(found.pods));
  const red = given(found.signals) || {};
  const series = given(red.series) || {};
  const pods = given(found.pods) || {};
  const shown = (value, format) => (finite(value) ? format(value, locale) : null);
  const resource = (part, value, request, recommended, limit, format) => {
    const each = given(pods[part]) || {};
    return {
      value: shown(each[value], format),
      request: shown(each[request], format),
      recommended: shown(each[recommended], format),
      limit: shown(each[limit], format),
      meter: meter(each[value], each[limit]),
      series: each.series,
    };
  };
  const cpu = resource("cpu", "cores", "requestCores", "recommendedCores", "limitCores", cores);
  const memory = resource("memory", "bytes", "requestBytes", "recommendedBytes", "limitBytes", bytes);
  // route null is no route at the edge (#2308); an API without the key still says it by missing.requests.
  const noRoute = "route" in found ? found.route === null : Boolean(given(found.missing) && found.missing.requests);
  return {
    metrics: metricsThere,
    at: typeof found.at === "string" && Number.isFinite(Date.parse(found.at)) ? found.at : null,
    signals: [
      { key: "rate", value: shown(red.rate, rate), series: series.rate, failing: false },
      { key: "errors", value: shown(red.errorRatio, percent), series: series.errorRatio, failing: finite(red.errorRatio) && red.errorRatio > 0 },
      { key: "duration", value: shown(red.p95Seconds, p95), series: series.p95Seconds, failing: false },
      { key: "saturation", value: shown(red.saturation, percent), series: series.saturation, failing: false },
    ],
    cpu,
    memory,
    awaitingRecommendation: cpu.recommended === null && memory.recommended === null,
    ready: replicas(given(pods.ready)),
    restarts: finite(pods.restarts24h) ? pods.restarts24h : null,
    pods: (Array.isArray(pods.items) ? pods.items : []).filter(given).map((item) => ({
      pod: middle(item.pod),
      name: String(item.pod ?? ""),
      node: typeof item.node === "string" && item.node ? item.node : null,
      age: age(item.startedAt, now),
      restarts: finite(item.restarts) ? item.restarts : null,
      reason: typeof item.lastReason === "string" && item.lastReason ? item.lastReason : null,
      oom: item.lastReason === OOM,
    })),
    // A Workload (#2305) has no RED until the edge routes to it (#2308): its cards say "no route at the edge", so that
    // missing value is not repeated as a fact.
    waiting: waiting(noRoute ? Object.fromEntries(Object.entries(given(found.missing) || {}).filter(([key]) => key !== "requests")) : found.missing),
    workload: typeof found.workload === "string",
    noRoute,
    note: typeof found.note === "string" && found.note ? found.note : null,
    reefs: reefKinds(found.reefs, locale),
  };
}

// The Status screen on the kit's Split (#2947). A row's one line: the reefs it serves, the reason when it needs attention,
// then its RED numbers (0.17/s · 0% err · p95 1.4s) when it has signals; a reef waiting for a Nereid, its reason alone.
// errorsWord words the errors in the person's language.
export function rowMeta(entry, locale = "en", errorsWord = (value) => `${value} err`) {
  if (!entry) {
    return "";
  }
  const waits = unnamed(entry);
  const reefs = waits ? "" : face(entry).subtitle;
  const reason = level(entry.status) !== "ready" && entry.reason ? entry.reason : "";
  const found = red(entry, locale);
  const numbers = found ? [found.rate, errorsWord(found.errors), `p95 ${found.p95}`] : [];
  return [reefs, reason, ...numbers].filter(Boolean).join(" · ");
}

// The chips' counts: of the entries the search leaves, all, the ones that need attention and the ready ones.
export function chipCounts(items, text = "") {
  const found = filtered(entries((items || []).filter(Boolean)), "all", text);
  const ready = found.filter((entry) => level(entry.status) === "ready").length;
  return { all: found.length, attention: found.length - ready, ready };
}

// The facts that identify the item in its header, [key, text] in order: the Reef (every reef the Nereid serves), the
// version, and the rate, errors and p95 of its row; null for what it has not.
export function itemFacts(entry, locale = "en") {
  const found = entry ? red(entry, locale) : null;
  const reefs = entry && !unnamed(entry) ? face(entry).subtitle : entry ? entry.reef : null;
  const version = entry && entry.version && entry.version !== "-" ? entry.version : null;
  return [["reef", reefs || null], ["version", version], ["rate", found ? found.rate : null], ["errors", found ? found.errors : null], ["p95", found ? found.p95 : null]];
}

// Loading in place (#2946): the skeleton's answers, with words of a typical length so every box is at its final size.
// placeholder() is GET /v1/status's: one Nereid needing attention, then three ready, each with signals.
export function placeholder() {
  const signalled = { rate: 0.17, errorRatio: 0, p95Seconds: 1.4 };
  const row = (name, status) => ({ reef: `reef-${name}`, nereid: `nereid-${name}`, version: "0.0.00", status, reason: null, createdAt: null, signals: signalled });
  return { installation: null, registry: null, items: [row("one", "Progressing"), ...["two", "three", "four"].map((name) => row(name, "Ready"))] };
}

// The skeleton's answer of GET /v1/status/<reef>/<nereid>: every card with a value and a series, one pod.
export function detailPlaceholder() {
  const series = Array.from({ length: 24 }, (_, n) => [n * 150, 1 + ((n * 7) % 5) / 5]);
  const resource = { requestCores: 0.1, limitCores: 0.5, cores: 0.1, requestBytes: 1e8, limitBytes: 2e8, bytes: 1e8, series };
  return {
    signals: { rate: 0.17, errorRatio: 0, p95Seconds: 1.4, saturation: 0.19, series: { rate: series, errorRatio: series, p95Seconds: series, saturation: series } },
    pods: { cpu: resource, memory: resource, ready: { ready: 1, desired: 1 }, restarts24h: 0, items: [{ pod: "nereid-pod-name", node: "node-name", startedAt: null, restarts: 0, lastReason: null }] },
  };
}
