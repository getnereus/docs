// The reader of a room's events (#4481): GET /v1/rooms/rooms/{room}/events/follow (#4479, api/rooms_follow.py), one JSON a line. It draws nothing.
// It asks nothing of the API but the stream itself: opened once, and again after a cut with the last sequence given, so no
// message is lost and none comes twice. What was missed, and what comes while the reading is held (Pause, a page out of
// sight), is told as one batch. A refusal (the right is gone, the sign-in ended, no such room) ends it; anything else is tried again.
import { nextOf as nextStep, outcome } from "./onboard.js";

// How long each try waits after the one before it failed; the last one goes on. An end that came after a while is tried within
// the first. A random share is added to each, so the readers of a room that ended for all do not come back in the same moment.
export const WAITS_MS = [1000, 2000, 5000, 10_000, 20_000, 30_000];
const STEADY_MS = 10_000;
// The API beats every 15 s: a stream silent for longer than two beats is a cut nobody told the page of.
export const SILENT_MS = 40_000;
// The most events held for a batch, the oldest leaving first; the longest line read.
export const HELD_MOST = 1000;
const LINE_MOST = 1024 * 1024;
// What opens the last line of a stream that failed after its first (cli/src/nereus/streams.py), and the status of the codes that refuse.
const FAILURE = "\u0015";
const REFUSES = { Forbidden: 403, Unauthorized: 401, Unauthenticated: 401, NotFound: 404, Invalid: 400 };

// Whether the Room is there and its Nereid has not opened it yet: just made, or the Nereid just started (#4832).
export const notReady = (done) => done?.code === "NotReady";
// What comes next after an answer about a Room: one not open yet is asked again, never refused.
export const nextOf = (done) => (notReady(done) ? "again" : nextStep(done));

const isObject = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const isCount = (value) => Number.isSafeInteger(value) && value >= 0;
const TEXTS = ["id", "from", "to", "kind", "re", "text", "at"];
const isPeer = (value) => isObject(value) && ["agent", "phase", "since"].every((key) => typeof value[key] === "string");
export const isMessage = (value) => isObject(value) && isCount(value.sequence) && TEXTS.every((key) => typeof value[key] === "string") && Boolean(value.id);

// One line as an event, null for one of a newer API or out of the contract.
export function eventOf(line) {
  let found = null;
  try {
    found = JSON.parse(line);
  } catch {
    return null;
  }
  const reads = {
    here: () => Array.isArray(found.peers) && found.peers.every(isPeer),
    message: () => isMessage(found.message),
    "caught-up": () => isCount(found.sequence),
    peer: () => isPeer(found),
    beat: () => true,
  };
  return isObject(found) && Object.hasOwn(reads, found.event) && reads[found.event]() ? found : null;
}

function failureOf(line) {
  let said = null;
  try {
    said = JSON.parse(line);
  } catch {
    said = null;
  }
  const at = (key) => (isObject(said) && typeof said[key] === "string" ? said[key] : "");
  return { ok: false, status: Object.hasOwn(REFUSES, at("code")) ? REFUSES[at("code")] : 503, code: at("code"), message: at("message") || null };
}

// open(query, signal) gives the API's Response. What it tells, each optional but batch:
//   event(event)    a message, `here` or `peer`, as it happens; a `peer` has heard, when it came
//   batch({ why, events, count, gap, anew })   what came at once: why is "first" (what the room kept), "away" (a cut, or the page out of
//                   sight) or "paused"; count its messages, more than events holds when passed() was told some; gap, some are kept no longer;
//                   anew, the room's log was made again and its sequences start over: these are all of it, and none told before is in it
//   passed(event)   one left out of a batch that would be too long
//   held(count)     how many messages wait, while it is held
//   state({ is, at, done })   "opening", "live", "lost" (at, when it tries again), "retrying" or "refused" (done, the API's answer)
// timers, now and share (0 to 1, the random part of a wait) are a test's.
export function roomStream(open, tell, { timers = globalThis, now = () => Date.now(), share = () => Math.random() } = {}) {
  let last = null;
  let ending = null;
  let timer = null;
  let tries = 0;
  let over = false;
  let batch = null;
  // The last sequence this try asked for, and the messages it gave from before it: of a log made anew, told at caught-up, or repeated.
  let [went, before, early] = [null, [], 0];
  const holds = new Set();
  const say = (name, value) => tell[name]?.(value);

  // What the room kept is the first batch however late it comes: after a try that failed, or once the page is in sight.
  const begin = (why) => {
    batch = batch || { why: last === null ? "first" : why, events: [], count: 0, gap: false, anew: false, open: false };
  };
  const give = () => {
    if (!batch || batch.open || holds.size || last === null) {
      return;
    }
    const { open: _, ...whole } = batch;
    batch = null;
    say("batch", whole);
  };
  const take = (event) => {
    if (event.event === "message") {
      if (last !== null && event.message.sequence <= last) {
        if (batch?.open && went !== null) {
          before.push(event);
          early += 1;
          before.splice(0, before.length - HELD_MOST);
        }
        return;
      }
      last = event.message.sequence;
    }
    if (event.event === "peer") {
      event.heard = now();
    }
    if (!batch) {
      say("event", event);
      return;
    }
    batch.events.push(event);
    if (batch.events.length > HELD_MOST) {
      say("passed", batch.events.shift());
    }
    if (event.event === "message") {
      batch.count += 1;
      if (holds.size) {
        say("held", batch.count);
      }
    }
  };
  const caughtUp = ({ sequence, gap }) => {
    // A log that ends before what was asked for is another one (rooms.history, controllers/triton): it was given whole.
    if (went !== null && sequence < went) {
      batch.anew = true;
      batch.events = [...batch.events.filter((each) => each.event !== "message"), ...before];
      batch.count = early;
      last = sequence;
      if (holds.size) {
        say("held", batch.count);
      }
    }
    before = [];
    last = Math.max(last ?? 0, sequence);
    say("state", { is: "live" });
    batch.gap = batch.gap || batch.anew || gap === true;
    batch.open = false;
    give();
  };

  const later = (wait, state) => {
    timers.clearTimeout(timer);
    say("state", { at: now() + wait, ...state });
    timer = timers.setTimeout(() => read(true), wait);
  };
  // What ended a try: null when the stream just ended or broke.
  const ended = (done, since) => {
    if (over) {
      return;
    }
    if (done && nextOf(done) !== "again") {
      over = true;
      batch = null;
      say("state", { is: "refused", done });
      return;
    }
    // One that opens and ends at once is no better than one that fails: each waits longer.
    const steady = since !== null && now() - since >= STEADY_MS;
    tries = steady ? 0 : tries;
    if (!done && steady) {
      later(WAITS_MS[0] * share(), { is: "retrying" });
      return;
    }
    later(WAITS_MS[Math.min(tries, WAITS_MS.length - 1)] * (1 + share() / 2), { is: "lost" });
    tries += 1;
  };

  async function read(again) {
    timers.clearTimeout(timer);
    ending?.abort();
    const mine = new AbortController();
    ending = mine;
    [went, before, early] = [last, [], 0];
    say("state", { is: again ? "retrying" : "opening" });
    let watch = null;
    let silent = false;
    let reader = null;
    const heard = () => {
      timers.clearTimeout(watch);
      watch = timers.setTimeout(() => {
        silent = true;
        mine.abort();
        reader?.cancel().catch(() => {});
      }, SILENT_MS);
    };
    // Left for good, or for another try: this one says nothing more.
    const left = () => ending !== mine || (mine.signal.aborted && !silent);
    let done = null;
    let since = null;
    heard();
    try {
      const response = await open(last === null ? "since=30m" : `after=${last}`, mine.signal);
      if (left()) {
        response.body?.cancel().catch(() => {});
        return;
      }
      if (!response.ok || !response.body) {
        done = await outcome(response);
      } else {
        since = now();
        begin(again ? "away" : "first");
        batch.open = true;
        reader = response.body.getReader();
        done = await lines(reader, heard, left);
      }
    } catch {
      done = null;
    } finally {
      timers.clearTimeout(watch);
      if (left()) {
        reader?.cancel().catch(() => {});
      }
    }
    if (!left()) {
      reader?.cancel().catch(() => {});
      ending = null;
      ended(done, since);
    }
  }

  // Reads to the end; answers the failure its last line tells, null for none.
  async function lines(reader, heard, left) {
    const letters = new TextDecoder();
    let rest = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done || left()) {
        // A line cut in half was never given: it comes again after the last sequence.
        return rest.startsWith(FAILURE) ? failureOf(rest.slice(1)) : null;
      }
      heard();
      rest += letters.decode(value, { stream: true });
      const whole = rest.split("\n");
      rest = whole.pop();
      if (rest.length > LINE_MOST) {
        return null;
      }
      for (const line of whole) {
        if (line.startsWith(FAILURE)) {
          return failureOf(line.slice(1));
        }
        const event = eventOf(line);
        if (event?.event === "caught-up") {
          caughtUp(event);
        } else if (event && event.event !== "beat") {
          take(event);
        }
        if (left()) {
          return null;
        }
      }
    }
  }

  return {
    start: () => read(false),
    // The last sequence the room said it has, 0 for a room that never had a message; null before it said so.
    last: () => last,
    // Try now: only while it waits for its next try.
    again() {
      if (!over && !ending) {
        read(true);
      }
    },
    // Holds what comes, for a reason ("paused" or "away"), until each reason is released; the stream stays open.
    hold(why) {
      if (!over) {
        holds.add(why);
        begin(why);
      }
    },
    release(why) {
      if (holds.delete(why)) {
        give();
      }
    },
    stop() {
      over = true;
      timers.clearTimeout(timer);
      const mine = ending;
      ending = null;
      mine?.abort();
    },
  };
}
