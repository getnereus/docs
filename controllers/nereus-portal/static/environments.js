// The portal's Environments (#2304, spec 0014): the Environments a person sees (GET /v1/environment/environments, kept
// per person by the API, ADR 0015) and their Workloads, the Releases delivered to each (GET /v1/environment/workloads).
// An Environment needs attention when it does or when any of its Workloads does; problems first, as on the Nereids'
// home. A Workload's own screen (#2305) at #/environments/<name>/workloads/<workload>/<range>, read from
// GET /v1/environment/environments/<name>/workloads/<workload>, and the list's CPU sparkline and the Environment's
// health (#2306) from .../<name>/signals.
// Pure functions, so node runs them (test_environments.mjs).

import { kindOf } from "./director.js";
import { marked, rate, percent as ratioText, p95 } from "./status.js";
import { menus as placeMenus } from "./wall-settings.js";
import { compare, grouped } from "./listview.js";
import { envStateOf } from "./state.js";
import { shellWord } from "./teams.js";
import { scalar, yamlLines } from "./yaml.js";

export { marked };
export * as director from "./director.js";
export * as wallSettings from "./wall-settings.js";
export * as listview from "./listview.js";
export * as listrow from "./listrow.js";
export { kindOf as eventKind } from "./director.js";

const NAME = "[a-z][a-z0-9-]{0,40}";
const ROUTE = new RegExp(`^#/environments(?:/(${NAME}))?$`);
const RANK = { ready: 0, waiting: 1, attention: 2 };
// A Workload is a Release, named as a Kubernetes object.
const WORKLOAD = "[a-z0-9][a-z0-9-]{0,62}";
const WALL_ROUTE = "#/wall/environments";
const WORKLOAD_ROUTE = new RegExp(`^#/environments/(${NAME})/workloads/(${WORKLOAD})(?:/([^/]*))?/?$`);
const RANGES = ["5m", "1h", "24h", "7d"];
const DEFAULT_RANGE = "1h";

// A phase's level: Ready is ready, on its way (Pending, Progressing, Provisioning, Deleting, none yet) is waiting, anything
// else needs attention. The vcluster Nereid writes Provisioning while it comes up (#2871).
const ON_THE_WAY = new Set(["Pending", "Progressing", "Provisioning", "Deleting"]);
export function phaseLevel(phase) {
  if (phase === "Ready") {
    return "ready";
  }
  return !phase || ON_THE_WAY.has(phase) ? "waiting" : "attention";
}

// The name an owner node is stored by: {kind, id} (#2803), or {kind, name} stored before it.
function refId(found) {
  const value = found && typeof found === "object" ? ("id" in found ? found.id : found.name) : null;
  return typeof value === "string" ? value : "";
}

// The minutes left before expiresAt, 0 once past; null with none (it never expires).
function minutesLeft(expiresAt, now) {
  const at = typeof expiresAt === "string" ? Date.parse(expiresAt) : NaN;
  return Number.isFinite(at) ? Math.max(0, Math.floor((at - now) / 60000)) : null;
}

// A message with its ISO timestamps (2026-11-26T19:00:40Z) shown by `format` (the screen's local date and time); the rest of
// it kept, "" with none (#3532).
export function timesShown(text, format) {
  return String(text || "").replace(/\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)/g, (iso) => {
    const at = Date.parse(iso);
    return Number.isFinite(at) ? format(iso) : iso;
  });
}

// An owner as the CLI prints it: project/shop.
export function owner(found) {
  return found && typeof found === "object" && found.kind && refId(found) ? `${String(found.kind).toLowerCase()}/${refId(found)}` : "";
}

// The time left before expiresAt (ADR 0026), as nereus status prints an age (2d, 5h, 20m); 0m once past; null with none.
export function remaining(expiresAt, now = Date.now()) {
  const at = typeof expiresAt === "string" ? Date.parse(expiresAt) : NaN;
  if (!Number.isFinite(at)) {
    return null;
  }
  const minutes = Math.max(0, Math.floor((at - now) / 60000));
  if (minutes >= 2880) {
    return `${Math.floor(minutes / 1440)}d`;
  }
  return minutes >= 60 ? `${Math.floor(minutes / 60)}h` : `${minutes}m`;
}

// remaining()'s answer as a sentence says it: under, the screen's "under a minute", where it would say 0m (NDS M4).
export function timeLeft(left, under) {
  return left === "0m" ? under : left;
}

// The Project an owner names, without the kind: project/shop is shop.
export function projectName(found) {
  return refId(found);
}

// How long ago expiresAt was, as remaining() reads an age (3h, 20m, 2d), "now" under a minute; null while it is ahead
// or unknown.
export function ago(expiresAt, now = Date.now()) {
  const at = typeof expiresAt === "string" ? Date.parse(expiresAt) : NaN;
  if (!Number.isFinite(at) || at > now) {
    return null;
  }
  const minutes = Math.floor((now - at) / 60000);
  if (minutes >= 2880) {
    return `${Math.floor(minutes / 1440)}d`;
  }
  return minutes >= 60 ? `${Math.floor(minutes / 60)}h` : `${minutes}m`;
}

function readyCondition(status) {
  const conditions = Array.isArray(status && status.conditions) ? status.conditions : [];
  return conditions.find((each) => each && each.type === "Ready") || {};
}

// A meter's level (spec 0014): amber above 70%, red above 85%; null with no ratio.
export function meterLevel(ratio) {
  if (typeof ratio !== "number" || !Number.isFinite(ratio)) {
    return null;
  }
  return ratio > 0.85 ? "error" : ratio > 0.7 ? "warning" : "ok";
}

const percent = (ratio) => (typeof ratio === "number" && Number.isFinite(ratio) ? Math.round(ratio * 100) : null);
const count = (value) => (typeof value === "number" && Number.isFinite(value) ? value : null);

function meterOf(found) {
  const ratio = found && typeof found === "object" ? found.ratio : null;
  return { percent: percent(ratio), level: meterLevel(ratio), source: (found && found.source) || "nodes" };
}

function nodesOf(found) {
  const ready = count(found && found.ready);
  const total = count(found && found.total);
  return ready === null || total === null ? null : `${ready}/${total}`;
}

// The Environment's health card (#2306), from the signals route's "health" (api/environment_health.py): its state and
// level (pressure needs attention), the reason in one line, nodes ready over total, pods pending, and the CPU and memory
// meters; null fields for missing data, never a zero. null with no health.
export function health(found) {
  if (!found || typeof found !== "object") {
    return null;
  }
  const state = found.state === "healthy" || found.state === "pressure" ? found.state : null;
  const nodes = found.nodes || {};
  return {
    state, level: state === null ? null : state === "pressure" ? "attention" : "ready", reason: found.reason || null,
    nodes: nodesOf(nodes), nodesLevel: count(nodes.ready) !== null && count(nodes.total) !== null && nodes.ready < nodes.total ? "warning" : "ok",
    pending: count(found.pending), cpu: meterOf(found.cpu), memory: meterOf(found.memory),
  };
}

// The list row's mono line (spec 0014): nodes ready, CPU and memory requested of capacity, a dash for what is missing;
// the three parts, null with no health (#2874).
export function monoParts(found) {
  const shown = health(found);
  if (!shown) {
    return null;
  }
  const or = (value, unit = "") => (value === null ? "—" : `${value}${unit}`);
  return [`nodes ${or(shown.nodes)}`, `cpu ${or(shown.cpu.percent, "%")}`, `mem ${or(shown.memory.percent, "%")}`];
}

// The same line as one text.
export function healthLine(found) {
  const parts = monoParts(found);
  return parts && parts.join("  ");
}

// An Environment's Kubernetes (#2307), from the signals route's "kubernetes" (api/kubernetes_releases.py): its version,
// the upgrade available, the month its own version is supported until, and the list row's tag (↑ and the upgrade's
// minor). null with no version.
export function kubernetes(found) {
  if (!found || typeof found !== "object" || !found.version) {
    return null;
  }
  const upgrade = typeof found.upgrade === "string" && found.upgrade ? found.upgrade : null;
  const until = typeof found.supportedUntil === "string" && /^\d{4}-\d{2}/.test(found.supportedUntil) ? found.supportedUntil.slice(0, 7) : null;
  return { version: String(found.version), upgrade, until, tag: upgrade ? `↑ ${upgrade.split(".").slice(0, 2).join(".")}` : null };
}

// One row per Environment: its name, owner, Nereid, phase and level (the worst of its own, its health's and its
// Workloads'), how many Workloads and how many need attention, the reason of its own problem (else its health's), the
// time before it expires, and its health's mono line (healths, {name: the signals route's "health"}; null until read),
// ending with the upgrade's tag (versions, {name: the signals route's "kubernetes"}, #2307).
export function environmentRows(environments, workloads, now = Date.now(), healths = null, versions = null) {
  const delivered = (workloads || []).filter(Boolean);
  // A rejected Environment never existed (the Approval keeps the request, under My requests): it is no row.
  return (environments || []).filter((item) => item && item.metadata && item.metadata.name && (item.status || {}).phase !== "Rejected").map((item) => {
    const name = item.metadata.name;
    const status = item.status || {};
    // Expired as every screen says it (state.js, #3515): its phase, or its expiresAt passed.
    const expired = envStateOf(item, now) === "expired";
    const mine = delivered.filter((each) => each.environment === name);
    const found = healths && typeof healths === "object" ? healths[name] : null;
    const shown = health(found);
    const kube = kubernetes(versions && typeof versions === "object" ? versions[name] : null);
    const worst = (levels) => levels.reduce((found, each) => (RANK[each] > RANK[found] ? each : found), "ready");
    // Its own level leaves the health out (#2940): a pressure is told apart from a failure of its phase or a Workload's.
    const mineLevel = worst([phaseLevel(status.phase), ...mine.map((each) => phaseLevel(each.phase))]);
    const level = worst([mineLevel, (shown && shown.level) || "ready"]);
    const own = phaseLevel(status.phase) !== "ready" ? readyCondition(status).message || "" : "";
    return {
      name, owner: owner((item.spec || {}).owner), project: projectName((item.spec || {}).owner), expired, deleting: Boolean(item.metadata.deletionTimestamp), ago: expired ? ago(status.expiresAt, now) : null, nereid: status.nereid || "", phase: status.phase || "Pending", level, own: mineLevel,
      pressure: Boolean(shown && shown.state === "pressure"),
      workloads: mine.length, attention: mine.filter((each) => phaseLevel(each.phase) !== "ready").length,
      ready: mine.filter((each) => phaseLevel(each.phase) === "ready").length, failing: mine.filter((each) => phaseLevel(each.phase) === "attention").length,
      reason: own || (shown && shown.state === "pressure" && shown.reason) || "", expires: remaining(status.expiresAt, now),
      // The Projects it serves, by id (ADR 0041), and the minutes before it expires, null when it never does (#3297).
      serves: servedRefs(item).map(refId), left: minutesLeft(status.expiresAt, now),
      health: [healthLine(found), (kube || {}).tag].filter(Boolean).join("  ") || null,
      // The same numbers, structured, for the wall (#2815) and the version for the Kubernetes tile (#2814): null for missing.
      nodes: shown && count(found.nodes && found.nodes.ready) !== null && count(found.nodes.total) !== null ? { ready: found.nodes.ready, total: found.nodes.total } : null,
      cpu: shown ? shown.cpu.percent : null, mem: shown ? shown.memory.percent : null,
      version: kube ? kube.version : null, upgrade: kube ? kube.tag : null,
    };
  });
}

// One Environment's Workloads, in the API's order (problems first), each with its level, the reason of a problem and
// its sparkline series (cpu, the signals route's "workloads"; null while there is none). A Workload with a route (#2308)
// has its RED at the edge in `edge` ({rate, errors, p95, failing}, a dash for a value with no traffic) and the requests
// series; with route null, or no `route` key (an older API), `edge` is null and the series is its CPU.
export function workloadRows(workloads, environment, cpu = null, locale = "en") {
  const found = cpu && typeof cpu === "object" ? cpu : null;
  return (workloads || []).filter((each) => each && each.environment === environment).map((each) => {
    const mine = found && found[each.name] && typeof found[each.name] === "object" ? found[each.name] : null;
    const routed = typeof each.route === "string" && each.route !== "";
    const list = (value) => (Array.isArray(value) ? value : null);
    return {
      name: each.name, phase: each.phase || "Pending", level: phaseLevel(each.phase), version: each.version || "",
      namespace: each.namespace || "", reason: phaseLevel(each.phase) !== "ready" ? each.message || each.reason || "" : "",
      edge: routed ? {
        rate: rate(mine && mine.rate, locale),
        errors: ratioText(mine && mine.errorRatio, locale),
        p95: p95(mine && mine.p95Seconds, locale),
        failing: Boolean(mine) && Number.isFinite(mine.errorRatio) && mine.errorRatio > 0,
      } : null,
      series: list(mine && (routed ? mine.requests : mine.series)),
    };
  });
}

// The summary: how many Environments, how many Workloads, how many Environments need attention (or wait). Only the
// live ones count: an expired Environment is folded away and never the reason for attention.
export function summary(rows) {
  const found = (rows || []).filter((row) => row && !row.expired);
  const attention = found.filter((row) => row.level !== "ready").length;
  const worst = found.reduce((level, row) => (RANK[row.level] > RANK[level] ? row.level : level), "ready");
  return {
    environments: found.length, workloads: found.reduce((sum, row) => sum + (row.workloads || 0), 0), attention,
    ready: found.length - attention, level: worst, empty: found.length === 0,
  };
}

// The rows in two groups, as the Nereids' home: amber first, then waiting, then the good ones, each in its order.
export function groups(rows) {
  const found = (rows || []).filter(Boolean);
  return {
    attention: [...found.filter((row) => row.level === "attention"), ...found.filter((row) => row.level === "waiting")],
    good: found.filter((row) => row.level === "ready"),
  };
}

// A row's state for the counts (#2737, spec 0014's glass wall): deleting while its object waits for its Nereid's
// finalizer, else failing (its phase or a Workload needs attention), going up (on its way), under pressure (only its
// health needs attention, #2940) or ready; an expired one is folded apart.
export function bucket(row) {
  if (row.expired) {
    return "expired";
  }
  if (row.deleting) {
    return "deleting";
  }
  const own = row.own || row.level;
  if (own === "attention") {
    return "failing";
  }
  if (own === "waiting") {
    return "up";
  }
  return row.pressure ? "pressure" : "ready";
}

// The four counts on top of the list: now (the live ones), going up, deleting, failing.
export function counts(rows) {
  const found = (rows || []).filter(Boolean).map(bucket).filter((each) => each !== "expired");
  const of = (wanted) => found.filter((each) => each === wanted).length;
  return { now: found.length, up: of("up"), deleting: of("deleting"), failing: of("failing") };
}

const COUNTS = ["up", "deleting", "failing"];

// The rows a count leaves: going up, deleting or failing; "" (now) or anything else, all.
export function byCount(rows, chosen) {
  const found = (rows || []).filter(Boolean);
  return COUNTS.includes(chosen) ? found.filter((row) => bucket(row) === chosen) : found;
}

// The count chosen after a tap: the same one again, or now (""), shows all.
export function chosenCount(current, tapped) {
  return !COUNTS.includes(tapped) || tapped === current ? "" : tapped;
}

// The Environments in four groups, in this order: needs attention, going up, deleting, Ready.
export function envGroups(rows) {
  const found = (rows || []).filter(Boolean);
  const of = (wanted) => found.filter((row) => bucket(row) === wanted);
  return { attention: [...of("failing"), ...of("pressure")], up: of("up"), deleting: of("deleting"), good: of("ready") };
}

// The wall (#2738, spec 0014's glass wall): its six numbers over the live Environments, the Workloads failing among
// them, and the average time to Ready, none until the times are measured (#2747).
export function wallNumbers(rows) {
  const live = (rows || []).filter((row) => row && bucket(row) !== "expired");
  const found = counts(live);
  return {
    now: found.now, up: found.up, ready: live.filter((row) => bucket(row) === "ready").length, deleting: found.deleting,
    failing: live.reduce((total, row) => total + (row.failing || 0), 0), average: null,
  };
}

// The wall's tiles: failing, going up, deleting, Ready, at most `limit`, and how many more are left out.
export function wallTiles(rows, limit = 8) {
  const grouped = envGroups((rows || []).filter((row) => row && bucket(row) !== "expired"));
  const all = [...grouped.attention, ...grouped.up, ...grouped.deleting, ...grouped.good];
  return { tiles: all.slice(0, limit), more: Math.max(0, all.length - limit) };
}

// The wall's grid (#2815) by how many tiles it shows: one fills the area, two stand side by side, up to four make 2 x 2,
// up to six 3 x 2, up to eight 4 x 2; the tile's size follows (xl, l, m, s). None for no tile: the empty wall.
export function wallGrid(tiles) {
  const found = Number.isFinite(tiles) ? Math.floor(tiles) : 0;
  const by = [[0, 0, 0, ""], [1, 1, 1, "xl"], [2, 2, 1, "l"], [4, 2, 2, "m"], [6, 3, 2, "m"]].find(([most]) => found <= most);
  const [, cols, rows, size] = found <= 0 ? [0, 0, 0, ""] : by || [8, 4, 2, "s"];
  return { cols, rows, size };
}

// What a tile says in numbers (#2815): Workloads ready over all, the failing ones, nodes ready over total, CPU and
// memory as percent; "—" for what is missing, never a zero; `line` is the small tile's one line.
export function wallStats(row) {
  const found = row || {};
  const dash = (value, unit = "") => (typeof value === "number" && Number.isFinite(value) ? `${value}${unit}` : "—");
  const nodes = found.nodes && count(found.nodes.ready) !== null && count(found.nodes.total) !== null ? `${found.nodes.ready}/${found.nodes.total}` : "—";
  const stats = { ready: `${found.ready || 0}/${found.workloads || 0}`, failing: found.failing || 0, nodes, cpu: dash(found.cpu, "%"), mem: dash(found.mem, "%") };
  return { ...stats, line: `nodes ${stats.nodes} · cpu ${stats.cpu} · mem ${stats.mem}` };
}

// The desktop table's Version cell (#2814): the Kubernetes version and, when an upgrade exists, its tag after it
// ("1.36.2 ↑ 1.37"); a dash with no version.
export function versionCell(row) {
  const found = row || {};
  return found.version ? [found.version, found.upgrade].filter(Boolean).join(" ") : "—";
}

// The changes a reload brings in Manual: a row added, removed or with another state; a number inside a row is none.
export function changes(before, after) {
  if (!Array.isArray(before) || !Array.isArray(after)) {
    return 0;
  }
  const states = (rows) => new Map(rows.filter(Boolean).map((row) => [row.name, bucket(row)]));
  const was = states(before);
  const now = states(after);
  const names = new Set([...was.keys(), ...now.keys()]);
  return [...names].filter((name) => was.get(name) !== now.get(name)).length;
}

// The list in two: the live Environments and the expired ones (folded by default, #2709).
export function split(rows) {
  const found = (rows || []).filter(Boolean);
  return { live: found.filter((row) => !row.expired), expired: found.filter((row) => row.expired) };
}

// The chips and the search by name (#2303's search, spec 0014), together; blank text searches nothing.
export function filtered(rows, chosen, text = "") {
  const wanted = String(text || "").trim().toLowerCase();
  const found = (rows || []).filter((row) => row && (!wanted || String(row.name).toLowerCase().includes(wanted)));
  if (chosen === "attention") {
    return found.filter((row) => row.level !== "ready");
  }
  return chosen === "ready" ? found.filter((row) => row.level === "ready") : found;
}

// The routes: #/environments for the list, #/environments/<name> for one; any other hash, none.
export function envRoute(hash) {
  const found = ROUTE.exec(typeof hash === "string" ? hash : "");
  return found ? { name: found[1] || null } : null;
}

// The wall's route (#2738): its own, so an Environment named "wall" keeps #/environments/wall.
export function wallRoute(hash) {
  return hash === WALL_ROUTE;
}

export function wallHash() {
  return WALL_ROUTE;
}

export function envHash(name) {
  return name ? `#/environments/${encodeURIComponent(name)}` : "#/environments";
}

const checkedRange = (range) => (RANGES.includes(range) ? range : DEFAULT_RANGE);

// One Workload's route: {environment, workload, range} (an unknown or missing range reads as 1h); null for another hash.
export function workloadRoute(hash) {
  const found = WORKLOAD_ROUTE.exec(typeof hash === "string" ? hash : "");
  return found ? { environment: found[1], workload: found[2], range: checkedRange(found[3]) } : null;
}

export function workloadHash({ environment, workload, range }) {
  return `#/environments/${environment}/workloads/${workload}/${checkedRange(range)}`;
}

// The API's path of one Workload's detail.
export function workloadPath({ environment, workload, range }) {
  return `/v1/environment/environments/${environment}/workloads/${workload}?range=${checkedRange(range)}`;
}

// The API's path of the CPU of an Environment's Workloads, the last hour, for the list's sparklines, and of its health
// (#2306).
export function signalsPath(name) {
  return `/v1/environment/environments/${name}/signals?range=1h`;
}

// The wall's Live tab (#2739). The feed is GET /v1/environment/events?since=10m, the events newest first as ADR 0035's
// attributes with a structured `data`; the portal writes the line in the viewer's language, so these return a text key
// of the portal's and its values, never a sentence.
export function eventsPath(since = "10m") {
  return `/v1/environment/events?since=${since}`;
}

// A span of seconds as 46s, 2m38s, 1h5m or 6d 4h; empty with no number.
export function duration(seconds) {
  if (typeof seconds !== "number" || !Number.isFinite(seconds)) {
    return "";
  }
  const total = Math.max(0, Math.floor(seconds));
  const days = Math.floor(total / 86400);
  const hours = Math.floor((total % 86400) / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  if (days) {
    return hours ? `${days}d ${hours}h` : `${days}d`;
  }
  if (hours) {
    return minutes ? `${hours}h${minutes}m` : `${hours}h`;
  }
  if (minutes) {
    return total % 60 ? `${minutes}m${total % 60}s` : `${minutes}m`;
  }
  return `${total}s`;
}

const TAGS = {
  failed: ["wallTagFailed", "error"], ready: ["wallTagReady", "ok"], requested: ["wallTagRequested", "info"], deleting: ["wallTagDeleting", "warn"],
  deleted: ["wallTagDeleted", "warn"], last: ["wallTagLast", "mute"], quiet: ["wallTagQuiet", "mute"], step: ["wallTagStep", "info"], deployment: ["wallTagDeployment", "ok"],
  pressure: ["wallTagPressure", "warn"], recovered: ["wallTagRecovered", "ok"],
};

// The lower third's tag for a kind (an event's, or "last" and "quiet" of the director): the text key and the tone
// (error, ok, info, warn, mute) the CSS paints.
export function eventTag(kind) {
  const [key, tone] = TAGS[kind] || TAGS.step;
  return { key, tone };
}

// An event's line: the text key and its values, from the kind in the type and the structured data.
export function eventLine(event) {
  const kind = event ? kindOf(event.type) : "step";
  const data = (event && event.data) || {};
  const span = duration(data.seconds);
  switch (kind) {
    case "requested":
      return data.by ? { key: "wallEvRequested", values: { by: String(data.by) } } : { key: "wallEvRequestedPlain", values: {} };
    case "ready":
      return span ? { key: "wallEvReady", values: { t: span } } : { key: "wallEvReadyPlain", values: {} };
    case "failed":
      return data.reason ? { key: "wallEvFailed", values: { reason: String(data.reason) } } : { key: "wallEvFailedPlain", values: {} };
    case "deleting":
      return span ? { key: "wallEvDeleting", values: { t: span } } : { key: "wallEvDeletingPlain", values: {} };
    case "deleted":
      return { key: "wallEvDeleted", values: {} };
    case "deployment":
      return { key: "wallEvDeployment", values: {} };
    case "pressure":
      return data.reason ? { key: "wallEvPressure", values: { reason: String(data.reason) } } : { key: "wallEvPressurePlain", values: {} };
    case "recovered":
      return { key: "wallEvRecovered", values: {} };
    default: {
      const tokens = event && typeof event.type === "string" ? event.type.split(".") : [];
      return { key: "wallEvStep", values: { step: tokens.length >= 2 ? tokens[tokens.length - 2] : "" } };
    }
  }
}

// One subject's own events from the feed, in its order (newest first), at most `limit`.
export function eventsOf(items, name, limit = 4) {
  return (Array.isArray(items) ? items : []).filter((each) => each && each.subject === name && each.type).slice(0, limit);
}

// The director's subjects from the rows: a name and a state (up, ready, failing, deleting); an expired one is folded apart.
export function wallSubjects(rows) {
  return (rows || []).filter((row) => bucket(row) !== "expired").map((row) => {
    const state = bucket(row);
    return state === "pressure" ? { name: row.name, state, reason: row.reason } : { name: row.name, state };
  });
}

// The main shot's headline and the small line under it, as text keys: how long it has been coming up, up, or failing
// (with its Workloads when it has some), from the subject's own events; `clock` formats a time for "since 21:14".
export function wallHeadline(row, events, now, clock = (ms) => new Date(ms).toISOString().slice(11, 16)) {
  const own = Array.isArray(events) ? events : [];
  const found = (kind) => own.find((each) => kindOf(each.type) === kind);
  const age = (event) => (event && Number.isFinite(Date.parse(event.time)) ? duration((now - Date.parse(event.time)) / 1000) : "");
  const state = bucket(row);
  if (state === "deleting") {
    return { key: "wallHlDeleting", values: {}, small: null };
  }
  if (state === "failing") {
    const failed = found("failed");
    const at = failed ? Date.parse(failed.time) : NaN;
    return {
      key: row.failing ? "wallHlFailing" : "wallHlFailed",
      values: row.failing ? { n: row.failing } : {},
      small: Number.isFinite(at) ? { key: "wallHlSince", values: { time: clock(at) } } : null,
    };
  }
  if (state === "pressure") {
    return { key: "wallHlPressure", values: {}, small: row.reason ? { key: "wallHlReason", values: { reason: row.reason } } : null };
  }
  if (state === "up") {
    const t = age(found("requested"));
    return { key: t ? "wallHlUp" : "wallHlUpPlain", values: t ? { t } : {}, small: { key: "wallHlUpSmall", values: {} } };
  }
  const t = age(found("ready"));
  return { key: t ? "wallHlReady" : "wallHlReadyPlain", values: t ? { t } : {}, small: { key: "wallHlReadySmall", values: {} } };
}

// The list on the Nereids skeleton (#2874). Two groups: Attention (failing, then going up, then deleting) and Ready; an
// expired Environment is in neither (it folds apart).
export function listGroups(rows) {
  const found = envGroups(rows);
  return { attention: [...found.attention, ...found.up, ...found.deleting], good: found.good };
}

// The chips' counts over the live Environments: All, Attention (going up and deleting included) and Ready.
export function chipCounts(rows) {
  const found = listGroups(rows);
  return { all: found.attention.length + found.good.length, attention: found.attention.length, ready: found.good.length };
}

// The rows a chip leaves, in their order: "attention" or "ready"; anything else, all.
export function byChip(rows, chosen) {
  const found = (rows || []).filter(Boolean);
  if (chosen !== "attention" && chosen !== "ready") {
    return found;
  }
  return found.filter((row) => bucket(row) !== "expired" && (bucket(row) === "ready") === (chosen === "ready"));
}

// The summary card on the same count: going up and deleting need attention, and a list with one is never Ready.
export function overview(rows) {
  const found = summary(rows);
  const chips = chipCounts((rows || []).filter((row) => row && !row.expired));
  return { ...found, attention: chips.attention, ready: chips.ready, level: chips.attention && found.level === "ready" ? "waiting" : found.level };
}

// A row of the list says in its second line only what it serves and when it expires (#3586); the rest is its detail's. What
// it serves: the NAME of the first Project the person's tree holds and how many more; with none it holds, how many, never
// an id; else the Organization that owns it.
export function servesLine(row, projects, words) {
  const served = row.serves || [];
  if (!served.length) {
    return row.owner;
  }
  const tree = projectTree(projects);
  const known = served.find((id) => tree.has(id));
  return known ? `project/${tree.get(known).name}${served.length > 1 ? ` +${served.length - 1}` : ""}` : words.projects(served.length);
}

// words: projects(n), never, expires(t), ended(t) and endedNow, in the person's language.
export function rowMeta(row, projects, words) {
  const past = () => (row.ago && row.ago !== "0m" ? words.ended(row.ago) : words.endedNow);
  return [servesLine(row, projects, words), row.expired ? past() : row.expires ? words.expires(row.expires) : words.never].filter(Boolean).join(" · ");
}

// A row's own actions, behind its swipe (the NDS list row): Edit and Delete; an expired one is no longer edited.
export function rowActions(row, words) {
  return [...(row.expired ? [] : [{ id: "edit", label: words.edit, icon: "edit" }]), { id: "delete", label: words.delete, icon: "delete", danger: true }];
}

// The Environments' skeleton (#2946): what the Split draws before its first answer, so every box is there at its final
// size, in the shape of the API's answers: four Environments, the first (name) on its way with three Workloads, its
// health and its Kubernetes version (the signals route's), and three ready. The kit hides the words under data-loading:
// only their length counts. An Environment that waits for its own signals borrows the first one's, by its own name.
export function placeholder(name = "environment-name") {
  const environment = (each, phase) => ({ metadata: { name: each }, spec: { owner: { kind: "Project", name: "project" } }, status: { phase, nereid: "nereid", conditions: [] } });
  const meter = { requested: 1, capacity: 2, ratio: 0.5, source: "nodes" };
  return {
    environments: [environment(name, "Progressing"), ...["one", "two", "three"].map((each) => environment(`environment-${each}`, "Ready"))],
    workloads: ["one", "two", "three"].map((each) => ({ environment: name, name: `workload-${each}`, phase: "Ready", version: "1.0.0", namespace: name })),
    healths: { [name]: { state: "healthy", reason: null, nodes: { ready: 1, total: 1 }, pending: 0, cpu: meter, memory: meter } },
    versions: { [name]: { version: "1.00.0", upgrade: null, supportedUntil: "2000-01-01" } },
  };
}

// ---- What an Environment serves (ADR 0041, #3291): the card on its item, read-only (the change is #3297's).

const isProject = (ref) => Boolean(ref) && typeof ref === "object" && String(ref.kind || "").toLowerCase() === "project" && refId(ref) !== "";
// The card's first rows; "Show all N" opens the rest in place (the mockup's Serves card, project-picker.html).
export const SERVES_FIRST = 5;

// The Projects an Environment serves, as stored: those spec.serves lists, else its owner when it is a Project; none for
// one an Organization owns with no serves (or one with no owner). The CLI's environment_service.served_refs.
export function servedRefs(item) {
  const spec = (item && item.spec) || {};
  if (Array.isArray(spec.serves)) {
    return spec.serves.filter(isProject);
  }
  return isProject(spec.owner) ? [spec.owner] : [];
}

// The list with the object a PUT answered in its Environment's place, or at its end when new (#3538: the detail shows
// the saved object at once, rule RL4); the list itself when the answer carries no named object.
export function savedInto(items, object) {
  const name = object && object.metadata && object.metadata.name;
  const list = Array.isArray(items) ? items : [];
  if (!name) {
    return items;
  }
  const at = list.findIndex((each) => each && each.metadata && each.metadata.name === name);
  return at < 0 ? [...list, object] : list.map((each, index) => (index === at ? object : each));
}

// The ids of the Projects an Environment serves (#3296: what Edit's Serves card starts with ticked).
export function servedIds(item) {
  return servedRefs(item).map(refId);
}

// A Project's two letters for its tile: its name's first two letters (context.js's lettersOf).
function letters(name) {
  return String(name || "").toLowerCase().replace(/[^a-z0-9]/g, "").slice(0, 2).toUpperCase();
}

// The Projects the person may see (GET /v1/tenancy/projects): id -> {name, parent: a Project's id or null}.
function projectTree(projects) {
  const tree = new Map();
  for (const item of Array.isArray(projects) ? projects : []) {
    const id = String((item && item.metadata && item.metadata.name) || "");
    const spec = (item && item.spec) || {};
    if (id && !tree.has(id)) {
      tree.set(id, { name: String(spec.name || id), parent: isProject(spec.parent) ? refId(spec.parent) : null });
    }
  }
  return tree;
}

// A Project's NAMEs from the highest node the person may see down to it, and where that chain stops: {path, top: the
// top-level Project's NAME when the chain reaches the Organization, else the id of the first parent the person may not
// see (the review of #3291: a sub-project under a hidden parent is no top-level Project); only its id for an id the tree
// does not hold (never a NAME they may not see).
function namesOf(tree, id) {
  const path = [];
  const seen = new Set();
  let at = id;
  while (at && tree.has(at) && !seen.has(at)) {
    seen.add(at);
    path.unshift(tree.get(at).name);
    at = tree.get(at).parent;
  }
  if (!path.length) {
    return { path: [id], top: id, rooted: false };
  }
  return at ? { path, top: at, rooted: false } : { path, top: path[0], rooted: true };
}

// The Serves card's view of the Projects ids name (#3296: one card for New environment, Edit and the detail of #3297):
// {count, roots: every top-level Project with how many it holds, [{root, count}], groups (by top-level Project, [{root,
// count: all it serves under that root, rows: the ones shown}], each row {id, name, letters, parents: its parents'
// NAMEs, path: its NAMEs from the top down, root: a top-level Project}, by root then path), fold (null for first or
// fewer, else {open, count} for "Show all N"/"Show fewer": the first rows, or every one in place)}. projects: the
// person's Projects; null while they are not read. Only how many rows show first differs between the places.
export function servesView(ids, projects, { first = SERVES_FIRST, open = false } = {}) {
  const tree = projectTree(projects);
  const all = [...new Set((ids || []).filter(Boolean))].map((id) => {
    const { path, top, rooted } = namesOf(tree, id);
    return { id, name: path[path.length - 1], letters: letters(path[path.length - 1]), parents: path.slice(0, -1), path, top, root: rooted && path.length === 1 };
  }).sort((a, b) => a.top.localeCompare(b.top) || a.path.join("/").localeCompare(b.path.join("/")) || a.id.localeCompare(b.id));
  const count = all.length;
  const totals = new Map();
  for (const each of all) {
    totals.set(each.top, (totals.get(each.top) || 0) + 1);
  }
  const shown = open ? all : all.slice(0, first);
  const groups = [];
  for (const { id, name, letters: two, parents, path, root, top } of shown) {
    if (!groups.length || groups[groups.length - 1].root !== top) {
      groups.push({ root: top, count: totals.get(top), rows: [] });
    }
    groups[groups.length - 1].rows.push({ id, name, letters: two, parents, path, root });
  }
  return {
    count, groups,
    roots: [...totals].map(([root, each]) => ({ root, count: each })),
    fold: count > first ? { open: Boolean(open), count } : null,
  };
}

// The Serves card of an Environment on its detail (ADR 0041, the mockup's Serves card, #3297): its servesView with the
// first SERVES_FIRST rows, and why (null, or "organization" for one an Organization owns with no serves, "nobody" for
// one with no owner, "other" for any other owner, as a Project's with serves: [] written by hand). apart: the ids of the
// Projects drawn before the groups (deployersView's stuck, #3516), which the groups, the first rows and the fold leave
// out; count is still every Project served.
export function servesCard(item, projects, open = false, apart = []) {
  const ids = servedRefs(item).map(refId);
  const view = { ...servesView(ids.filter((id) => !apart.includes(id)), projects, { first: SERVES_FIRST, open }), count: servesView(ids, projects).count };
  const owner = ((item && item.spec) || {}).owner;
  return {
    ...view,
    why: view.count ? null : !owner || typeof owner !== "object" ? "nobody" : String(owner.kind || "").toLowerCase() === "organization" ? "organization" : "other",
  };
}

// What the API says each served Project's team may do on an Environment (#3444, GET /v1/environment/environments/<name>'s
// "deployers": a row {project, state: bound | removed | notBound, reason}): tags: by Project id, {state, reason}; stuck:
// the notBound ones, in the Serves card's order, each {id, path ("core/api"), reason} and, when the API gives them
// (#3546), its cause, team (the missing team's NAME) and fix (the commands, one per line); row: its row, as a group's
// (servesView). null (no authorization or teams
// Reef) or any other answer: no tag and nothing stuck, so the card shows neither.
export function deployersView(deployers, projects) {
  const tags = {};
  const whys = {};
  for (const each of Array.isArray(deployers) ? deployers : []) {
    if (each && each.project && ["bound", "removed", "notBound"].includes(each.state)) {
      tags[each.project] = { state: each.state, reason: String(each.reason || "") };
      whys[each.project] = {
        ...(each.cause ? { cause: String(each.cause) } : {}),
        ...(each.missingTeam ? { team: String(each.missingTeam) } : {}),
        ...(Array.isArray(each.fix) && each.fix.length ? { fix: each.fix.map(String).join("\n") } : {}),
      };
    }
  }
  const lost = Object.keys(tags).filter((id) => tags[id].state === "notBound");
  const stuck = servesView(lost, projects, { open: true }).groups.flatMap((group) => group.rows.map((row) => ({ id: row.id, path: row.path.join("/"), reason: tags[row.id].reason, row, ...whys[row.id] })));
  return { tags, stuck };
}

// The one step of each stuck Project (#3516, NDS M3), from its cause, never from the API's sentence. right(id): whether
// the person may create a team at that Project (true, false, or null while can-i is asked). Answers stuck's entries, each
// with known (the person's tree holds the Project) and step:
//   team     the team does not exist and the person may create it
//   teams    the team does not exist and somebody else has to create it
//   wait     the same, while can-i is asked: no step yet
//   edit     the Project does not exist: take it out of what the Environment serves
//   command  the role was changed, or the binding is someone else's: the commands that put it right (fix)
//   bind     a retry can help; also a cause it does not know, or one without what its step needs, then with cause ""
export function stepsOf(stuck, right, projects) {
  const held = new Set((projects || []).map((each) => each && each.metadata && each.metadata.name));
  return stuck.map((each) => {
    const known = held.has(each.id);
    if (each.cause === "TeamMissing" && each.team) {
      const may = right(each.id);
      return { ...each, known, step: may === true ? "team" : may === false ? "teams" : "wait" };
    }
    if (each.cause === "ProjectMissing") {
      return { ...each, known, step: "edit" };
    }
    if (["RoleChanged", "BindingTaken"].includes(each.cause) && each.fix) {
      return { ...each, known, step: "command" };
    }
    const cause = ["NotWritten", "WriteFailed"].includes(each.cause) ? each.cause : "";
    return { ...each, known, cause, step: "bind" };
  });
}

// The Serves card's fold on one pane (#3586; owner, 2026-12-24): it opens by itself on a notice of who cannot deploy
// (deployersView's stuck), and a fold by hand holds until that notice changes: other Projects or other causes, never
// their order or a NAME read later. Solved, the card stays as it was. before: what this returned last for the same
// Environment, { key, open }, open changed by servesFolded.
export function servesFold(before, stuck) {
  const was = before || { key: "", open: false };
  const key = stuck.length ? JSON.stringify(stuck.map((each) => [each.id, each.cause || each.reason]).sort()) : "";
  return key && key !== was.key ? { key, open: true } : { ...was, key };
}

// The Serves card folded by hand on the Environment name: the fold holds for every one. kept: servesFold's answers by
// Environment. Its own notice is folded; another one's card a notice opened is forgotten, so it opens again only while that
// notice is there, and a notice folded before stays folded. Returns the new map.
export function servesFolded(kept, name) {
  const others = [...kept].filter(([each, was]) => each !== name && !was.open);
  return new Map([...others, [name, { key: "", ...kept.get(name), open: false }]]);
}

// The opened Project or Organization whose tab an Environment was opened from (#3586), from the hash Back returns to
// (back.js's from): { kind: "project" | "organization", id }, or null for any other place.
export function openedFrom(hash) {
  const match = /^#\/(?:(project|organization)s\/open|(project)s\/projects)\/([^/?]+)(?:[/?]|$)/.exec(hash || "");
  try {
    return match ? { kind: match[1] || match[2], id: decodeURIComponent(match[3]) } : null;
  } catch {
    return null;
  }
}

// The Projects that stop deploying to an Environment an edit changes (#3296, the mockup's Edit warning): those it served
// and the ids ticked now leave out, by their path ("core/api"; an id the person's tree does not hold, by its id).
export function servesStopped(item, ids, projects) {
  const now = new Set(ids || []);
  const gone = servedRefs(item).map(refId).filter((id) => !now.has(id));
  return servesView(gone, projects, { open: true }).groups.flatMap((group) => group.rows.map((row) => row.path.join("/")));
}

// A parents' path cut in its middle, the ways to try from the longest (the mockup's fitPath): whole, then the first
// segment, "…" and as many of the last as fit, down to the first and the last.
export function pathCuts(segments) {
  const all = Array.isArray(segments) ? segments : [];
  const cuts = [all];
  for (let k = all.length - 2; k >= 1; k -= 1) {
    cuts.push([all[0], "…", ...all.slice(all.length - k)]);
  }
  return cuts;
}

// ---- The list's Group by and Sort (#3297, the mockup's Environments; the pieces in listview.js): each Environment once.

export const ENV_GROUPS = ["none", "project", "mandate", "status", "expiry"];
export const ENV_GROUP_DEFAULT = "status";
export const ENV_SORTS = ["name", "serves", "expires", "status"];
const SEVERITY = ["failing", "pressure", "up", "deleting", "ready", "expired"];
const DAY = 1440;

// An expiry's band: within a day, a day or more, or never.
export function expiryBand(left) {
  if (left === null || left === undefined) {
    return "never";
  }
  return left < DAY ? "within" : "days";
}

// The rows in the order chosen ({key, dir}): Name alphabetically, Serves by how many, Expires by the time left (Never last
// in both directions), Status by severity; a tie by Name.
export function sortedRows(rows, sort) {
  const value = {
    name: (row) => row.name,
    serves: (row) => (row.serves || []).length,
    expires: (row) => (row.left === undefined ? null : row.left),
    status: (row) => SEVERITY.indexOf(bucket(row)),
  }[ENV_SORTS.includes(sort && sort.key) ? sort.key : "name"];
  return (rows || []).filter(Boolean).slice().sort(compare(value, sort && sort.dir, (row) => row.name));
}

// The Serves column: the NAME of its one Project, else how many it serves.
export function servedLabel(row, projects) {
  const ids = (row && row.serves) || [];
  if (ids.length !== 1) {
    return { name: null, count: ids.length };
  }
  const { path } = namesOf(projectTree(projects), ids[0]);
  return { name: path[path.length - 1], count: 1 };
}

// The rows, in their order, in the groups chosen: [{key, label, rows}], key the group's own name (Status: attention or
// good, the chips' two; else the label). Project: its one Project's path, "Several Projects" for one that serves more,
// last, then "No Project"; Mandate: its Nereid, Unknown last; Status: Attention (failing, under pressure, going up,
// deleting) then Ready; Expiry: within a day, a day or more, never. "none": one group with a null label. words gives
// several, noProject, attention, ready, unknown, within, days and never in the person's language.
export function listedGroups(rows, group, { projects = null, words } = {}) {
  const found = (rows || []).filter(Boolean);
  if (!found.length) {
    return [];
  }
  if (group === "status") {
    const live = found.filter((row) => bucket(row) !== "ready");
    const good = found.filter((row) => bucket(row) === "ready");
    return [["attention", words.attention, live], ["good", words.ready, good]].filter(([, , list]) => list.length).map(([key, label, list]) => ({ key, label, rows: list }));
  }
  const tree = projectTree(projects);
  const labelOf = {
    project: (row) => ((row.serves || []).length === 1 ? namesOf(tree, row.serves[0]).path.join(" › ") : row.serves && row.serves.length ? words.several : words.noProject),
    mandate: (row) => row.nereid || words.unknown,
    expiry: (row) => words[expiryBand(row.left)],
  }[group];
  if (!labelOf) {
    return [{ key: null, label: null, rows: found }];
  }
  const order = group === "expiry" ? [words.within, words.days, words.never] : null;
  const last = { project: [words.several, words.noProject], mandate: [words.unknown] }[group] || [];
  return grouped(found, labelOf, { order, last }).map(({ label, rows: list }) => ({ key: label, label, rows: list }));
}

// An Environment's icon (#3160): its Nereid's, as GET /v1/status gives that Nereid's row from its image label
// (<API_GROUP>/icon, #1773), so a k3d cluster and a vCluster look different; workspaces when the Nereid is not known yet
// or names no valid icon. The portal names no Nereid: the label says the icon. An answer is untrusted input.
const ICON_NAME = /^[a-z0-9-]{1,40}$/;

export function iconOf(row, nereids) {
  const found = row && row.nereid && Array.isArray(nereids) ? nereids.find((each) => each && each.nereid === row.nereid) : null;
  return found && typeof found.icon === "string" && ICON_NAME.test(found.icon) ? found.icon : "workspaces";
}

// Environments' actions (#3200, for #3154, the rule of #3153): what the screen creates, offered by the shell's FAB.
export const ENV_ACTIONS = [
  { id: "new", label: "New environment", icon: "add" },
  { id: "apply", label: "Apply a file", icon: "upload" },
];

// The item's actions, for its bar: the changes, then Delete in a group of its own. An expired one (#3586) has nothing left
// to change: its events and Delete. The screen gives each its word.
export function itemGroups({ expired = false } = {}) {
  return [
    [...(expired ? [] : [{ id: "edit", icon: "edit" }, { id: "extend", icon: "timer" }]), { id: "events", icon: "history" }],
    [{ id: "delete", icon: "delete", danger: true }],
  ];
}

// The delete confirmation (the kit's confirm): what goes with the Environment and the command; with Workloads, the
// name is typed before the button wakes.
export function deleteAsk(row) {
  const cluster = row.nereid ? `The ${row.nereid} cluster` : "The cluster";
  const gone = row.workloads ? `${cluster} and its ${row.workloads} workload${row.workloads === 1 ? "" : "s"} go away` : `${cluster} goes away`;
  return {
    verb: "delete",
    name: row.name,
    what: `${gone}, and its kubeconfig stops working. This cannot be undone.`,
    command: `nereus environment delete ${row.name}`,
    typeName: row.workloads > 0,
  };
}

// The spec an Edit or an Extend expiry sends: the one it had, with expires set, or dropped when empty, and the Projects
// ticked in its Serves card (#3296), as New environment sends them: none given, or the same ones it serves, keep the
// owner and serves it had; one is spec.owner, by id, with no serves; two or more are spec.serves, by id, with no owner,
// which the API computes from them (ADR 0041: an owner written apart from them is refused); none keeps an owner that
// is no Project. A Project still served keeps its ref as stored (a legacy one by name too). opened: the ids the dialog
// opened with; ticks the same as those are no change, so the spec read again keeps serves changed meanwhile (the CLI's).
// The spec given is left as it was.
export function editedSpec(spec, { projects = null, had: opened = null, expires }) {
  const { expires: _, ...kept } = spec || {};
  const same = (ids, others) => ids.length === others.length && ids.every((id) => others.includes(id));
  const ticked = projects ? [...new Set(projects)] : null;
  const ids = ticked && !(opened && same(ticked, [...new Set(opened)])) ? ticked : null;
  const stored = new Map(servedRefs({ spec }).map((ref) => [refId(ref), ref]));
  const had = [...stored.keys()];
  if (ids && !same(ids, had)) {
    const { owner, serves: __, ...rest } = kept;
    const refs = ids.map((id) => stored.get(id) || { kind: "Project", id });
    const left = !ids.length && owner && !isProject(owner) ? { owner } : {};
    return { ...rest, ...left, ...(refs.length === 1 ? { owner: refs[0] } : refs.length ? { serves: refs } : {}), ...(expires ? { expires } : {}) };
  }
  return { ...kept, ...(expires ? { expires } : {}) };
}

// Whether an Environment as stored (one) serves the Projects of another spec and expires as it does.
export function sameServed(one, other) {
  const ids = (spec) => [...new Set(servedIds({ spec }))].sort().join(" ");
  return ids(one) === ids(other) && ((one || {}).expires || "") === ((other || {}).expires || "");
}

// The spec's own keys, in the order the CLI's spec_of writes them.
const SPEC_ORDER = ["owner", "serves", "region", "expires", "mandate"];

// The Environment as `nereus environment create --dry-run --output yaml` writes it: what `apply --from-file` takes.
export function objectYaml(name, spec) {
  return [
    "apiVersion: environment.getnereus.dev/v1alpha1", "kind: Environment", "metadata:", `  name: ${scalar(name)}`, "spec:",
    ...yamlLines(spec || {}, "  ", SPEC_ORDER), "",
  ].join("\n");
}

// The command that reads one Environment, its name as a shell reads it back.
export function getCommand(name) {
  return `nereus environment get ${shellWord(name)}`;
}

// The kubeconfig has no route in the API (it is read from its Secret with the person's own credentials): the button
// copies the command that prints it (owner, 2026-12-12).
export function kubeconfigCommand(name) {
  return `nereus environment credentials ${name}`;
}

// The pane with nothing chosen: Ready, Attention (going up and deleting included), a newer Kubernetes, and Expired.
export function nothingCounts(rows) {
  const found = (rows || []).filter(Boolean);
  const live = found.filter((row) => !row.expired);
  const chips = chipCounts(live);
  return { ready: chips.ready, attention: chips.attention, newer: live.filter((row) => row.upgrade).length, expired: found.length - live.length };
}

// One Environment's events, from GET /v1/environment/events (CloudEvents whose subject is its name), in the API's order.
export function envEvents(items, name) {
  return (items || []).filter((each) => each && each.subject === name);
}

// The expiry field's first text in an edit: the end its Nereid wrote (status.expiresAt), else the creation plus
// spec.expires, as a local "YYYY-MM-DD HH:MM" the field reads back; spec.expires itself when neither is known; empty
// with no expiry.
export function expiryText(object) {
  const spec = (object && object.spec) || {};
  const status = (object && object.status) || {};
  const created = object && object.metadata && object.metadata.creationTimestamp;
  const units = { m: 60000, h: 3600000, d: 86400000 };
  const span = /^([1-9][0-9]{0,3})([mhd])$/.exec(spec.expires || "");
  let at = status.expiresAt ? new Date(status.expiresAt) : null;
  if (!at && created && span) {
    at = new Date(new Date(created).getTime() + Number(span[1]) * units[span[2]]);
  }
  if (!at || Number.isNaN(at.getTime())) {
    return spec.expires || "";
  }
  const pad = (value) => String(value).padStart(2, "0");
  return `${at.getFullYear()}-${pad(at.getMonth() + 1)}-${pad(at.getDate())} ${pad(at.getHours())}:${pad(at.getMinutes())}`;
}

// New environment (#3201; five steps, one thing each, since #3296): each opens once those before it are ready.
export const CREATE_STEPS = ["Projects", "Mandate", "Name", "Expiry", "Review"];

// What a person picks from: every Organization by its name, each with its Projects by their path (a nested one as
// core/api), and how many Environments each Project owns, from the tenancy's list routes (the wall's own, #2741).
export function createPlaces(organizations, projects, environments) {
  const owned = new Map();
  for (const each of Array.isArray(environments) ? environments : []) {
    const found = each && each.spec && each.spec.owner;
    if (found && String(found.kind).toLowerCase() === "project" && refId(found)) {
      owned.set(refId(found), (owned.get(refId(found)) || 0) + 1);
    }
  }
  const { organizations: orgs } = placeMenus(organizations, projects, { organization: "" });
  return orgs.map((org) => ({
    id: org.id,
    name: org.name,
    projects: placeMenus(organizations, projects, { organization: org.id }).projects.map((each) => ({ ...each, envs: owned.get(each.id) || 0 })),
  }));
}

// The Mandates an Environment may go through (GET /v1/core/mandates): the environment Reef's, the default first.
export function createMandates(items) {
  return (Array.isArray(items) ? items : [])
    .filter((each) => each && each.spec && each.spec.reef === "environment" && each.metadata && each.metadata.name)
    .map((each) => ({ name: each.metadata.name, nereid: String(each.spec.nereid || "-"), default: Boolean(each.spec.default) }))
    .sort((a, b) => Number(b.default) - Number(a.default) || a.name.localeCompare(b.name));
}

// The API's shape (environment_service.py): at most 41, since its Nereid names what it makes after it; starting with a
// letter, and ending with a letter or a digit (#3296).
const ENV_NAME = /^[a-z]([a-z0-9-]*[a-z0-9])?$/;
const ENV_MOST = 41;

// What is wrong with a name, "" when nothing: the API's shape, and not one taken.
export function nameProblem(name, taken) {
  if (!name) {
    return "A name is needed.";
  }
  if (name.length > ENV_MOST) {
    return `At most ${ENV_MOST} characters.`;
  }
  if (!ENV_NAME.test(name)) {
    return "Lowercase letters, digits and hyphens, starting with a letter and ending with a letter or a digit.";
  }
  return (taken || []).includes(name) ? `${name} already exists: pick another name.` : "";
}

// The name offered (#3296, #3533): the Project's last segment, or with several the last segment of their longest common
// parent path (none when they share no parent), then the Mandate and the first number not taken, as portal-vcluster-1;
// the segment is cut so the whole fits the 41 characters. `projects` is a path or a list of them.
export function suggestedName(projects, mandate, taken) {
  const paths = (Array.isArray(projects) ? projects : [projects]).map((each) => String(each || "").split("/")).filter((each) => each.join(""));
  let leaf = "";
  if (paths.length === 1) {
    leaf = paths[0][paths[0].length - 1];
  } else if (paths.length > 1) {
    // A chosen path that is an ancestor of all the others is their common parent itself (the picker's "with sub-projects").
    const first = paths.find((each) => paths.every((other) => other.length >= each.length && each.every((part, at) => other[at] === part)));
    const parents = first ? [first, first] : paths.map((each) => each.slice(0, -1));
    let shared = 0;
    while (shared < Math.min(...parents.map((each) => each.length)) && parents.every((each) => each[shared] === parents[0][shared])) {
      shared += 1;
    }
    leaf = shared ? parents[0][shared - 1] : "";
  }
  if (!leaf && !(paths.length > 1 && mandate)) {
    return "";
  }
  const tail = leaf ? `${mandate ? `-${mandate}` : ""}-` : `${mandate}-`;
  for (let count = 1; ; count += 1) {
    const end = `${tail}${count}`;
    // A Mandate so long no segment fits: no name offered (slice with a negative end would cut from the end).
    const head = leaf.slice(0, Math.max(0, ENV_MOST - end.length)).replace(/-+$/, "");
    if (leaf && !head) {
      return "";
    }
    const name = leaf ? `${head}${end}` : end;
    if (name.length > ENV_MOST) {
      return "";
    }
    if (!(taken || []).includes(name)) {
      return name;
    }
  }
}

const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

// The Serves card's head (#3296): how many Projects, and the top-level ones they sit under, grouped ("core (3), web"),
// three at most and "+N" for the rest. view: a servesView.
export function servesOf(view) {
  if (!view.count) {
    return { title: "No Project", line: "each Project by name" };
  }
  const shown = view.roots.slice(0, 3).map(({ root, count }) => (count > 1 ? `${root} (${count})` : root)).join(", ");
  return { title: plural(view.count, "Project"), line: `${shown}${view.roots.length > 3 ? ` +${view.roots.length - 3}` : ""}` };
}

// Whether a step's values are ready. chosen: {organization, projects, mandate, name, expiry: what customExpiry read}.
export function stepReady(at, chosen, taken) {
  return [
    () => chosen.projects.length > 0,
    () => Boolean(chosen.mandate),
    () => !nameProblem(chosen.name, taken),
    () => Boolean(chosen.expiry) && !chosen.expiry.error,
    () => true,
  ][at]();
}

// A step opens only once those before it are ready.
export function stepOpen(at, chosen, taken) {
  return [0, 1, 2, 3].slice(0, at).every((each) => stepReady(each, chosen, taken));
}

// A step's state on the track: cur, done (before the current one and ready), open or locked.
export function stepState(at, current, chosen, taken) {
  if (at === current) {
    return "cur";
  }
  if (at < current && stepReady(at, chosen, taken)) {
    return "done";
  }
  return stepOpen(at, chosen, taken) ? "open" : "locked";
}

// What was chosen at a step, as the track says it: one Project's path or their count, the Mandate, the name, the expiry.
function chosenAt(at, chosen) {
  const expiry = chosen.expiry || {};
  return [
    chosen.projects.length === 1 ? chosen.projects[0].name : chosen.projects.length ? plural(chosen.projects.length, "Project") : "",
    chosen.mandate ? chosen.mandate.name : "",
    chosen.name || "",
    expiry.never ? "Never" : (!expiry.error && (expiry.label || expiry.cli)) || "",
    "",
  ][at];
}

// The line under a step: Now on the current one, what was chosen on the others, Not yet on a step never reached
// (furthest: the furthest one reached) or with nothing chosen.
export function trackLine(at, current, chosen, furthest = current) {
  if (at === current) {
    return "Now";
  }
  if (at > furthest) {
    return "Not yet";
  }
  return chosenAt(at, chosen) || "Not yet";
}

// Under 600 px the track is one line (#3296): "Step 2 of 5", the step's name, and under it the choices so far, or what
// comes next on the first step.
export function trackSummary(current, chosen) {
  const line = current
    ? CREATE_STEPS.slice(0, current).map((_, at) => chosenAt(at, chosen)).filter(Boolean).join(" · ")
    : `Then ${CREATE_STEPS.slice(1).join(", ")}`;
  return { step: `Step ${current + 1} of ${CREATE_STEPS.length}`, title: CREATE_STEPS[current], line };
}

// The command `nereus environment create` runs for it: --project for each Project, by its path from the Organization
// (repeated for several, #3291), --mandate only when not the default, --expires only when it expires; no region (no
// Mandate has one to choose today).
export function createCommand(chosen) {
  const org = chosen.organization ? chosen.organization.name : "";
  const options = chosen.projects.length ? chosen.projects.map((each) => `--project ${org}/${each.name}`) : ["--project <project>"];
  if (chosen.mandate && !chosen.mandate.default) {
    options.push(`--mandate ${chosen.mandate.name}`);
  }
  if (chosen.expiry && !chosen.expiry.error && chosen.expiry.cli) {
    options.push(`--expires ${chosen.expiry.cli}`);
  }
  // One line: the kit's formatCommand breaks it into one flag per line where it is shown (#3410).
  return [`nereus environment create ${chosen.name || "<name>"}`, ...options].join(" ");
}

// What Create sends (PUT, refused when it exists): one Project as the owner, by its id, as the spec stores it (#2803);
// two or more as spec.serves, by id, whose owner the API computes (ADR 0041, #3291); the Mandate only when not the
// default, as the CLI leaves it out.
export function createBody(chosen) {
  const refs = chosen.projects.map((each) => ({ kind: "Project", id: each.id }));
  const spec = refs.length === 1 ? { owner: refs[0] } : { serves: refs };
  if (chosen.mandate && !chosen.mandate.default) {
    spec.mandate = chosen.mandate.name;
  }
  if (chosen.expiry && !chosen.expiry.error && chosen.expiry.cli) {
    spec.expires = chosen.expiry.cli;
  }
  return { spec, mustNotExist: true };
}
