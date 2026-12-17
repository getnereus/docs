// The wall's director (#2739, spec 0014's glass wall): it cuts the main shot to the subject where the most important
// thing happened, and says why in a lower third. Pure functions of (state, events, subjects, now, settings), no DOM, and
// nothing in here knows what an Environment is: a subject is a name and a state, an event is the attributes of ADR 0035
// (CloudEvents 1.0) with the kind in the type's last-but-one token, never in a text. Run by test_director.mjs (node --test).
//
// The rules, on each batch of events and on one timer for the end of the hold:
//   1. An event of the subject on the main shot updates the lower third and raises the shot's score; it never cuts. A
//      Ready on the main shot is seen for `readySeen` before the shot may be taken.
//   2. An event of another subject is remembered as that subject's last event, and joins the queue when its kind may
//      take the main shot.
//   3. The queue drops events older than the hold (one that came while the shot on air was held waits for it, up to three
//      holds, #2940) and those of subjects no longer shown, and sorts by score, then recency.
//      An event of a subject not shown yet (its row comes later than its event, #2871) waits within the hold: it takes
//      the shot once the subject is shown, and while it waits rule 6 does not move the shot.
//   4. The main shot is free when there is none, or when it held at least the hold and is not followed. The top of the
//      queue takes it when free, or at once when it is a failure and the shot on air is not one.
//   5. Follow until Ready: a subject coming up keeps the shot until its Ready; only a failure cuts in.
//   6. With an empty queue, after one and a half holds, the director moves on: the ones not Ready first, then Ready from
//      the oldest. Quiet (every subject Ready, nothing for `quietAfter`) rotates every `quietRotate`, or holds the oldest.

//
// The right column (#2740) beside it: the history of the subjects that left the main shot, newest first (a cut puts the one
// leaving on top; an event of a subject off air moves it to the top too), the pins, the pinned main shot (it holds the shot:
// no rule cuts, every event enters the column) and bring-to-main (a cut by hand, held like any other).

// The view's table from kind to rank.
// #2940: pressure sits under failed and above ready; recovered (back to Ready from either) goes to the column only.
export const RANK = { failed: 100, pressure: 85, ready: 70, deleting: 50, deleted: 50, requested: 40, step: 30, deployment: 20, recovered: 10 };

// The director's defaults; the wall's Settings (#2741, wall-settings.js) set hold, follow, rotate, quietRotate, may and
// rank (the ladder's order). Times in milliseconds.
export const DEFAULTS = {
  hold: 20000,
  readySeen: 8000,
  overlayFor: 8000,
  quietAfter: 30000,
  quietRotate: 60000,
  follow: true,
  rotate: true,
  may: { failed: true, pressure: true, ready: true, requested: true, step: true, deleting: false, deleted: false, deployment: false, recovered: false },
};

// The kind of an event: its type's last-but-one token (...environment.ready.v1 is ready); a verb the table does not know
// is another step.
// The column's limits: the history kept, the items shown (0 to max, never fewer than the pins) and the width in pixels.
export const COLUMN = { history: 12, max: 6, count: 3, minWidth: 200, maxWidth: 820, width: 460 };

export function kindOf(type) {
  const tokens = typeof type === "string" ? type.split(".") : [];
  const verb = tokens.length >= 2 ? tokens[tokens.length - 2] : "";
  return Object.hasOwn(RANK, verb) ? verb : "step";
}

export function initial() {
  return { main: null, since: 0, score: 0, mainKind: null, followed: false, overlay: null, queue: [], last: {}, quiet: null, idle: 0, cuts: 0, keys: 0, seen: {}, known: {}, history: [], pinMain: null };
}

function settingsOf(settings) {
  const given = settings || {};
  return { ...DEFAULTS, ...given, may: { ...DEFAULTS.may, ...(given.may || {}) }, rank: { ...RANK, ...(given.rank || {}) } };
}

// An event as the director keeps it: the kind and the rank read once (from the settings' ladder, #2741), the time in
// milliseconds.
function entry(event, now, rank = RANK) {
  const time = Date.parse(event.time);
  const kind = kindOf(event.type);
  return { id: event.id, subject: event.subject, kind, rank: rank[kind], time: Number.isFinite(time) ? time : now, type: event.type, data: event.data || {} };
}

function lastActivity(last) {
  const times = Object.values(last).map((each) => each.time);
  return times.length ? Math.max(...times) : null;
}

// Puts a subject on the main shot: a new lower third (a new key, so the screen slides it in once), unless there is no
// event to show.
function cut(s, name, found, kind, now, cfg, state) {
  const leaving = s.main && s.main !== name ? [s.main] : [];
  s.history = [...leaving, ...(s.history || []).filter((each) => each !== name && !leaving.includes(each))].slice(0, COLUMN.history);
  s.keys += 1;
  s.cuts += 1;
  s.main = name;
  s.since = now;
  s.score = found ? found.rank : 0;
  s.mainKind = found ? found.kind : null;
  s.followed = Boolean(found) && cfg.follow && found.kind !== "failed" && (state === "up" || (state === undefined && found.kind === "requested"));
  s.overlay = found ? { key: s.keys, subject: name, kind, event: found, createdAt: now, until: now + cfg.overlayFor } : null;
  s.queue = s.queue.filter((each) => each.subject !== name);
}

// The new state after `events` (newest first, as the feed answers; the ones seen before are ignored), for `subjects`
// ([{name, state}], state "up", "ready", "failing" or "deleting") at `now` (milliseconds).
export function direct(state, events, subjects, now, settings) {
  const cfg = settingsOf(settings);
  const s = copy(state);
  const shown = new Map((subjects || []).map((each) => [each.name, each.state]));
  // The subjects shown at least once: one of them that is no longer shown has left; any other is not shown yet.
  for (const name of shown.keys()) {
    s.known[name] = true;
  }

  const fresh = (events || []).filter((each) => each && each.id && each.subject && !s.seen[each.id]).map((each) => entry(each, now, cfg.rank)).reverse();
  fresh.sort((a, b) => a.time - b.time);
  for (const found of fresh) {
    s.seen[found.id] = now;
    if (!s.last[found.subject] || found.time >= s.last[found.subject].time) {
      s.last[found.subject] = found;
    }
    if (found.subject === s.main) {
      // Rule 1.
      s.score = Math.max(s.score, found.rank);
      s.mainKind = found.kind;
      s.overlay = s.overlay
        ? { ...s.overlay, kind: found.kind, event: found, until: now + cfg.overlayFor }
        : (s.keys += 1, { key: s.keys, subject: found.subject, kind: found.kind, event: found, createdAt: now, until: now + cfg.overlayFor });
      if (found.kind !== "requested" && found.kind !== "step" && found.kind !== "deployment") {
        s.followed = false;
      }
      if (found.kind === "ready") {
        s.since = Math.max(s.since, now - cfg.hold + cfg.readySeen);
      }
    } else {
      // The column: an event off air moves its subject to the top of the history.
      s.history = [found.subject, ...s.history.filter((each) => each !== found.subject)].slice(0, COLUMN.history);
      if (cfg.may[found.kind] && !s.pinMain) {
        // Rule 2.
        s.queue.push(found);
      }
    }
  }
  const ids = Object.keys(s.seen);
  if (ids.length > 2000) {
    ids.sort((a, b) => s.seen[a] - s.seen[b]).slice(0, ids.length - 1000).forEach((id) => delete s.seen[id]);
  }

  // Rule 3.
  const byRecency = new Map();
  // An event that came while the shot on air was held waits for that shot to end (#2940: one that came just after a cut
  // would expire the moment the shot frees, and a timer a little late would lose it), up to three holds.
  const recent = (each) => now - each.time <= cfg.hold || (each.time >= s.since && now - each.time <= cfg.hold * 3);
  s.queue = s.queue.filter((each) => recent(each) && (shown.has(each.subject) || !s.known[each.subject]) && each.subject !== s.main);
  s.queue.forEach((each, index) => byRecency.set(each, index));
  s.queue.sort((a, b) => b.rank - a.rank || b.time - a.time || byRecency.get(a) - byRecency.get(b));

  if (s.pinMain && !shown.has(s.pinMain)) {
    s.pinMain = null;
  }
  if (s.main && !shown.has(s.main)) {
    s.main = null;
    s.overlay = null;
    s.followed = false;
    s.mainKind = null;
  }
  if (s.followed && ["failing", "deleting"].includes(shown.get(s.main))) {
    s.followed = false;
  }

  const lastAt = lastActivity(s.last);
  const quiet = shown.size > 0 && [...shown.values()].every((each) => each === "ready") && (lastAt === null || now - lastAt >= cfg.quietAfter);
  s.quiet = quiet ? { ready: shown.size, since: lastAt === null ? now : lastAt } : null;

  // Rules 4 and 5; a pinned main shot holds: nothing waits for it, nothing cuts.
  if (s.pinMain) {
    s.queue = [];
  }
  const top = s.pinMain ? null : s.queue.find((each) => shown.has(each.subject));
  const held = now - s.since;
  const free = !s.main || (held >= cfg.hold && !s.followed);
  if (top && (free || (top.kind === "failed" && s.mainKind !== "failed"))) {
    cut(s, top.subject, top, top.kind, now, cfg, shown.get(top.subject));
  } else if (!s.pinMain && !s.queue.length && shown.size > 0 && !s.followed && (!s.main || held >= (quiet ? cfg.quietRotate : cfg.hold * 1.5))) {
    // Rule 6: the ones not Ready first, then Ready from the oldest (the one whose last event is the oldest).
    const names = [...shown.keys()];
    const busy = names.filter((name) => shown.get(name) !== "ready");
    const ready = names.filter((name) => shown.get(name) === "ready").sort((a, b) => (s.last[a] ? s.last[a].time : -Infinity) - (s.last[b] ? s.last[b].time : -Infinity));
    const order = [...busy, ...ready];
    let pick = !cfg.rotate && quiet && !busy.length ? ready[0] : order[s.idle++ % order.length];
    if (pick === s.main && order.length > 1 && cfg.rotate) {
      pick = order[s.idle++ % order.length];
    }
    if (pick !== s.main || !s.main) {
      const found = s.last[pick] || null;
      cut(s, pick, found, found ? "last" : null, now, cfg, shown.get(pick));
      // A move without news shows no lower third (the quiet one is drawn from `quiet`) and follows nothing.
      s.followed = false;
      s.score = 0;
      s.mainKind = null;
      if (quiet) {
        s.overlay = null;
      }
    } else {
      s.since = now;
    }
  }
  if (s.overlay && now >= s.overlay.until) {
    s.overlay = null;
  }
  return s;
}

function copy(state) {
  return { ...state, queue: [...state.queue], last: { ...state.last }, seen: { ...state.seen }, known: { ...(state.known || {}) }, history: [...(state.history || [])], pinMain: state.pinMain || null };
}

// A move by hand, without news: the subject on the main shot with its last event as the lower third, held for the hold.
function pick(s, name, now, cfg) {
  if (s.main === name) {
    return;
  }
  const found = s.last[name] || null;
  cut(s, name, found, found ? "last" : null, now, cfg, undefined);
  s.followed = false;
  s.score = 0;
  s.mainKind = null;
}

// Bring to main (a column item's button, an Overview tile): the subject takes the main shot, the replaced one goes to the
// top of the column, and the director resumes after the usual hold. A pinned shot stays pinned, now on the one picked.
export function bring(state, name, now, settings) {
  const s = copy(state);
  pick(s, name, now, settingsOf(settings));
  if (s.pinMain) {
    s.pinMain = name;
  }
  return s;
}

// The main shot's pin: on a subject (cut to it when it is not on air) or off (null). Unpinning restarts the hold, so it
// never cuts by itself.
export function pinMain(state, name, now, settings) {
  const s = copy(state);
  if (name) {
    pick(s, name, now, settingsOf(settings));
  } else {
    s.since = now;
  }
  s.pinMain = name || null;
  s.queue = name ? [] : s.queue;
  return s;
}

// The column's items, top first: the pinned ones (in the order pinned, a gone one as Removed from its kept copy), then the
// history, then the most recent subjects of the feed and the rest in the order shown, never the main shot; `count` items,
// never fewer than the pins.
export function column({ main, history, pins, shown, recent, kept, count }) {
  const present = new Set(shown || []);
  const items = [];
  const taken = new Set([main]);
  for (const name of pins || []) {
    if (taken.has(name)) {
      continue;
    }
    taken.add(name);
    if (present.has(name)) {
      items.push({ name, pinned: true });
    } else if (kept && kept[name]) {
      items.push({ name, pinned: true, removed: true, since: kept[name].goneAt });
    }
  }
  const want = Math.max(columnCount(count, pins), items.length);
  for (const name of [...(history || []), ...(recent || []), ...(shown || [])]) {
    if (items.length >= want) {
      break;
    }
    if (!taken.has(name) && present.has(name)) {
      taken.add(name);
      items.push({ name, pinned: false });
    }
  }
  return items;
}

// The copies of the pinned subjects' rows, kept so one that leaves is still drawn, as Removed since it left.
export function keep(kept, pins, rows, now) {
  const byName = new Map((rows || []).map((row) => [row.name, row]));
  const out = {};
  for (const name of pins || []) {
    const row = byName.get(name);
    if (row) {
      out[name] = { row, goneAt: null };
    } else if (kept && kept[name]) {
      out[name] = { row: kept[name].row, goneAt: kept[name].goneAt === null ? now : kept[name].goneAt };
    }
  }
  return out;
}

export function togglePin(pins, name) {
  return (pins || []).includes(name) ? pins.filter((each) => each !== name) : [...(pins || []), name];
}

export function columnCount(count, pins) {
  const n = Number.isFinite(count) ? Math.round(count) : COLUMN.count;
  return Math.max((pins || []).length, Math.min(COLUMN.max, Math.max(0, n)));
}

export function columnWidth(px) {
  return Number.isFinite(px) ? Math.min(COLUMN.maxWidth, Math.max(COLUMN.minWidth, Math.round(px))) : COLUMN.width;
}

// The width sets a level of detail before the fit runs: 3 at 460 px or more, 2 from 320 px, else 1.
export function detailLevel(px) {
  return px >= 460 ? 3 : px >= 320 ? 2 : 1;
}

// The next moment something the director decides may change, for the one timer; null with nothing to wait for.
export function nextAt(state, now, settings) {
  const cfg = settingsOf(settings);
  const moments = [];
  if (state.main) {
    moments.push(state.since + cfg.hold, state.since + cfg.hold * 1.5, state.since + cfg.quietRotate);
  }
  if (state.overlay) {
    moments.push(state.overlay.until);
  }
  for (const each of state.queue) {
    moments.push(each.time + cfg.hold + 1, each.time + cfg.hold * 3 + 1);
  }
  const lastAt = lastActivity(state.last);
  if (lastAt !== null) {
    moments.push(lastAt + cfg.quietAfter);
  }
  const later = moments.filter((each) => each > now);
  return later.length ? Math.min(...later) : null;
}

// #2940: a state change with no event of the feed to explain it is news. One call per reading of the subjects' states
// ({name, state, reason?}); `memory` is the last call's ({name: {shown, pending}}). A turn to failing is a failed event at
// once, to pressure a pressure event after two readings in a row (a one-reading blip is none), and back to Ready a
// recovered event: at once from a failure, after two readings from a pressure. Going up and deleting are the feed's to
// tell, and so is a failed or a Ready of the feed within the hold. Returns the new memory and the events, as the feed's.
const NEWS = { failing: "failed", pressure: "pressure", ready: "recovered" };
const TOLD = { failed: "failed", recovered: "ready" };

export function derive(memory, subjects, feed, now, settings) {
  const cfg = settingsOf(settings);
  const kept = memory || {};
  const next = {};
  const events = [];
  for (const each of subjects || []) {
    if (!each || !each.name) {
      continue;
    }
    const was = kept[each.name];
    const state = each.state;
    const troubled = was && (was.shown === "failing" || was.shown === "pressure");
    const news = was && state !== was.shown && (state !== "ready" || troubled) ? NEWS[state] : undefined;
    if (!news) {
      next[each.name] = { shown: state, pending: null };
      continue;
    }
    const twice = state === "pressure" || (state === "ready" && was.shown === "pressure");
    if (twice && was.pending !== state) {
      next[each.name] = { shown: was.shown, pending: state };
      continue;
    }
    next[each.name] = { shown: state, pending: null };
    const told = TOLD[news] && (feed || []).some((found) => found && found.subject === each.name && kindOf(found.type) === TOLD[news] && now - Date.parse(found.time) <= cfg.hold);
    if (!told) {
      events.push({
        specversion: "1.0", id: `derived-${each.name}-${news}-${now}`, time: new Date(now).toISOString(), type: `dev.getnereus.wall.subject.${news}.v1`,
        source: "//portal.getnereus.dev/wall", subject: each.name, data: state === "pressure" && each.reason ? { reason: each.reason } : {},
      });
    }
  }
  return { memory: next, events };
}
