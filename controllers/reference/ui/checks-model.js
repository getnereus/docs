// What the test live view shows (#3766), computed from the live events of nereus-checks and two of its queries: pure, so node
// tests it. No name of a check or a layer is here: what a run is comes from its events, and whether it is short from the
// time it has run, so refactored tests need no change of the screen.

// Seconds. A run gets a card of its own once it has run this long; before, it is in its conductor's line.
export const CARD_AFTER = 30;
// The API's rules (data_events_service): a run with no sign for LOST_AFTER lost contact, and is left out after LOST_SHOWN.
export const LOST_AFTER = 120;
export const LOST_SHOWN = 3600;
// A failure holds the main shot until its check passes again, and at most this long; it is listed for RECENT.
export const FAILED_FIRST = 600;
export const RECENT = 3600;
// What one sender may fill of the page: the runs it holds, and the cards of one conductor and the failures it draws at once.
export const MOST_RUNS = 300;
export const MOST_CARDS = 20;
export const MOST_FAILURES = 5;
// How many of a layer's last runs its cell shows the end of.
export const MOST_ENDS = 12;
const RESULTS = new Map([["pass", "passed"], ["fail", "failed"], ["stopped", "stopped"]]);
const resultOf = (status) => RESULTS.get(status) ?? "stopped";

const text = (value) => (typeof value === "string" ? value : "");
const wordOf = (event) => text(event.type).split(".").at(-2) || "";
const seconds = (from, to) => Math.max(0, Math.round((to - from) / 1000));

// The last event of each run, by who sent it and its id.
export class Runs {
  constructor() {
    this.held = new Map();
  }

  // Takes an event; when it came is `received`, which the API says. True when it says something new of its run.
  take(event) {
    const { data, source, sequence } = event && typeof event === "object" ? event : {};
    const sign = Date.parse(event?.received), started = Date.parse(data?.started), time = Date.parse(event?.time);
    if (!text(source) || ![sign, started, time, sequence].every(Number.isFinite)) return false;
    const had = this.held.get(source), ended = wordOf(event) === "finished";
    // The same event read again may bring the name an earlier read could not.
    if (had && had.event.id === event.id && !had.event.actorname) had.event = event;
    if (had && (had.ended || (!ended && had.event.sequence >= sequence))) return false;
    // The end is the sender's word, and never after the event came.
    this.held.set(source, { event, sign, ended, started, end: Math.min(time, sign) });
    if (!had) this.bound(source);
    return true;
  }

  // A sender past MOST_RUNS loses its own oldest run, never another's.
  bound(source) {
    const own = [...this.held].filter(([each]) => senderOf(each) === senderOf(source));
    if (own.length > MOST_RUNS) this.held.delete(own.reduce((oldest, each) => (each[1].sign < oldest[1].sign ? each : oldest))[0]);
  }

  // Forgets what no screen shows any more, so a page left open does not grow.
  prune(now) {
    for (const [source, { sign }] of this.held) if (seconds(sign, now) > LOST_SHOWN) this.held.delete(source);
  }
}

const senderOf = (source) => source.split("/").at(-1).split("-")[0];

// Who conducts a run: an agent, with the title of its session, or the person by the name of their User; "" when the API knows none.
function whoOf(event) {
  const agent = text(event.data.agent), person = text(event.actorname);
  return agent ? { kind: "agent", name: agent, title: text(event.data.session_title), person } : { kind: "person", name: person, title: "", person };
}

// readTo: the last moment the list is known to have been read. A run is silent only up to there: when this page lost the
// connection, no run did.
function runOf(source, { event, sign, ended, started, end: said }, now, readTo) {
  const { data } = event, silent = seconds(sign, readTo), lost = !ended && silent > LOST_AFTER;
  const end = ended ? Math.min(said, now) : lost ? sign : now;
  return {
    id: source.split("/").at(-1), runId: text(data.run_id), check: text(data.suite), layer: text(data.layer), machine: text(data.machine), step: text(data.step), waitsFor: text(data.waits_for),
    state: ended ? resultOf(data.status) : lost ? "lost" : text(data.waits_for) ? "waiting" : "running",
    started, ended: ended ? end : null, seconds: seconds(started, end), age: ended ? seconds(end, now) : 0, silent: lost ? silent : 0, sign,
    budget: data.budget_seconds > 0 ? data.budget_seconds : null, who: whoOf(event), actor: text(event.actor),
  };
}

// A row of the history (last-runs, last-check-runs, last-failures): person is the name of the User who sent it, "" when none is found.
export function pastRun(row, now) {
  const started = Date.parse(row.started), took = Number.isFinite(row.duration_seconds) ? row.duration_seconds : null, end = started + (took ?? 0) * 1000;
  return {
    id: `${text(row.actor)}/${text(row.run_id)}`, runId: text(row.run_id), check: text(row.suite), layer: text(row.layer), machine: text(row.machine), step: "", waitsFor: "", state: resultOf(row.status),
    started, ended: end, seconds: took, age: seconds(end, now), silent: 0, sign: end,
    budget: row.budget_seconds > 0 ? row.budget_seconds : null, actor: text(row.actor), failure: text(row.failure),
    who: text(row.agent) ? { kind: "agent", name: text(row.agent), title: text(row.session_title), person: text(row.sent_by) } : { kind: "person", name: text(row.sent_by), title: "", person: text(row.sent_by) },
  };
}

// One group a conductor, in the order its runs matter, under the title of the run that started last: its cards (rows) and the
// runs still too short for one (short), which have one too with whole.
function groupsOf(runs, whole = false) {
  const found = new Map();
  for (const run of runs) {
    const key = JSON.stringify([run.actor, run.who.kind, run.who.name]);
    if (!found.has(key)) found.set(key, { key, runs: [] });
    found.get(key).runs.push(run);
  }
  return [...found.values()].map(({ key, runs: own }) => ({
    key, who: own.reduce((last, run) => (run.started > last.started ? run : last)).who, rows: own.filter((run) => whole || !brief(run)), short: whole ? [] : own.filter(brief),
  }));
}

const brief = (run) => (run.state === "running" || run.state === "waiting") && run.seconds < CARD_AFTER;

// The items in turns, the first of each sender, then the second of each, so nobody's many hide another's one.
export function fair(runs, senderOf = (run) => run.actor) {
  const seen = new Map();
  const ranked = runs.map((run, place) => {
    const sender = senderOf(run), turn = seen.get(sender) ?? 0;
    seen.set(sender, turn + 1);
    return { run, turn, place };
  });
  return ranked.sort((one, other) => one.turn - other.turn || one.place - other.place).map(({ run }) => run);
}

const positive = (value) => (Number.isFinite(value) && value > 0 ? value : 0);

// The steps shown with a run, from the rows of last-steps (null: not read): its own once they are recorded, whether or not its end was said, else
// the ones of its check's last passing run read, the step the run says it is at marked now while it goes on. A name that run had
// twice, or may have again past the rows given, marks none, and no step is called done: a check may run several at once.
// missing: the run ended and its own are not among the rows. null when there is nothing to say of steps.
export function stepsOf(run, rows, now) {
  const its = (row) => row.run_id === run.runId && row.actor === run.actor; // two people may use one run id
  const own = run.runId ? (rows ?? []).filter(its) : [];
  const passed = own.length ? [] : (rows ?? []).filter((row) => row.suite === run.check && row.run_status === "pass" && !its(row));
  const found = own.length ? own : passed;
  if (!found.length) return run.step ? { own: false, unread: !rows, age: 0, more: 0, rows: [] } : null;
  const more = Math.max(0, positive(found[0].steps) - found.length), going = run.state === "running" || run.state === "waiting";
  const at = going && !own.length && run.step && !more ? found.filter((row) => row.step === run.step) : [];
  return {
    own: own.length > 0, missing: run.ended !== null && !own.length, unread: false, age: seconds(Date.parse(found[0].started), now), more,
    rows: found.map((row) => ({
      name: text(row.step), seconds: Number.isFinite(row.duration_seconds) ? row.duration_seconds : null, waited: positive(row.wait_seconds),
      failed: row.status === "fail", now: at.length === 1 && at[0] === row,
    })),
  };
}

// The screen's data. runs: a Runs; readTo: when the list was last read (runOf); past: the rows of last-runs, null when they could
// not be read; steps: the rows of last-steps, null the same way; layers: layersOf's; mine and me: only the runs of the User me, their agents' included; chosen: the id of the
// run the person brought to the main shot; state: the count they picked, "running" or "waiting", whose runs alone the groups then have
// (picked, "" once it has none). With Mine on and me not known, nothing is filtered and the screen says so.
export function worldOf({ runs, now, readTo = now, past = [], steps = [], layers = [], mine = false, me = "", chosen = "", state = "" }) {
  // The history's rows are the events' runs too, by who sent each and its id. A row is written when its run ends, so one whose
  // finished never came ended all the same, as its row says (#4197).
  const key = (run) => JSON.stringify([run.actor, run.runId]), rows = (past ?? []).map((row) => pastRun(row, now)), recorded = new Map(rows.map((run) => [key(run), run]));
  const endedAs = (run, row) => {
    if (run.ended !== null || !row || !(row.started <= now)) return run;
    // A row with no duration does not say when: its last sign does.
    const { ended, seconds: took, age } = row.seconds === null ? { ended: run.sign, seconds: seconds(run.started, run.sign), age: seconds(run.sign, now) } : row;
    return { ...run, state: row.state, failure: row.failure, ended, seconds: took, age, silent: 0 };
  };
  const every = [...runs.held].map(([source, held]) => runOf(source, held, now, readTo)).map((run) => endedAs(run, recorded.get(key(run)))).filter((run) => run.silent <= LOST_SHOWN && run.age <= RECENT);
  const only = mine && Boolean(me), all = only ? every.filter((run) => run.who.person === me) : every;
  const of = (state) => all.filter((run) => run.state === state).sort((one, other) => other.seconds - one.seconds);
  const lately = all.filter((run) => run.ended !== null);
  // Only the same person's pass clears a failure: another's may be of other code, and nobody hides somebody else's.
  const passedSince = (failed) => lately.some((run) => run.check === failed.check && run.actor === failed.actor && run.state === "passed" && run.ended > failed.ended);
  const failures = of("failed").sort((one, other) => one.age - other.age).map((run) => ({ ...run, passedSince: passedSince(run) }));
  const failing = failures.filter((run) => !run.passedSince && run.age <= FAILED_FIRST);
  const lost = of("lost"), running = of("running"), waiting = of("waiting");
  const counted = { running, waiting }[state] ?? [], picked = counted.length ? state : "";
  const known = new Set(lately.map(key)), kept = rows.filter((run) => run.started <= now && !known.has(key(run)) && (!only || run.who.person === me));
  const ended = [...lately, ...kept].sort((one, other) => one.age - other.age);
  const pick = chosen ? all.find((run) => run.id === chosen) : null;
  const long = [...running, ...waiting].find((run) => !brief(run));
  const main = pick || failing[0] || lost[0] || long || null;
  const why = !main ? "" : main === pick ? "chosen" : main === failing[0] ? "failed" : main === lost[0] ? "lost" : "longest";
  return {
    now, me, main, why, steps: main && stepsOf(main, steps, now), failing, failures: fair(failures), lost, running, waiting, ended, layers, mine: only, unknown: mine && !me, unread: !past,
    hidden: every.length - all.length, picked, groups: picked ? groupsOf(counted, true) : groupsOf([...running, ...waiting]),
  };
}

// Each layer against its budget (layer-budgets), with how its last runs ended (last-runs, which come newest first), the newest last.
export function layersOf(rows, past) {
  return rows.map((row) => ({
    name: text(row.layer), median: row.median_seconds, budget: row.budget_seconds, status: text(row.status),
    over: row.status === "over budget" ? row.median_seconds - row.budget_seconds : 0,
    ends: (past ?? []).filter((each) => each.layer === row.layer).slice(0, MOST_ENDS).map((each) => resultOf(each.status)).reverse(),
  }));
}
