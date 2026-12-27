// The search by word in a live room (#4485; the mockup docs/specs/portal-pattern/rooms-live.html): which messages have the words, on which of them the reader is,
// and how far back it looked. The API looks (GET /v1/rooms/rooms/{room}/messages?q=, #4483), a bounded part of the room's log a call, so it may stop before the
// room's start and says where; what comes while it is open is looked at here, by the same rule. It draws nothing.
//
// The API runs one search of a person at a time, and goes on with one the page no longer wants: the next words wait for the answer to the last ones,
// which is dropped. One that was refused or failed waits for a touch, never tried again by itself.
import { fold } from "./message.js";
import { isObject, listOf } from "./reef-read.js";
import { isMessage } from "./room-stream.js";

// How long after the last letter it asks, and the fewest and the most letters it asks for (controllers/triton/pages.py).
export const SOON_MS = 300;
export const LEAST = 2;
export const MOST = 100;
// The results of one answer, the most the API gives.
const LIMIT = 200;

export const wordsOf = (text) => fold(text).split(/\s+/).filter(Boolean);
// Whether each word is in the text, the sender, the issue or a resource of a message, whatever the case and the accents (pages.matches).
export function matches(message, words) {
  const within = fold([message.text, message.from, message.issue ? `#${message.issue}` : "", ...listOf(message.resources)].join("\n"));
  return words.every((word) => within.includes(word));
}

// read(query) gives the API's answer (onboard.js's asked); until() the sequence it looks before, null while the room was not read; shown(message) whether the
// filter shows it; go(message) leads the reader to one; changed() is told of anything that view() says anew. timers is a test's.
export function roomSearch({ read, until, shown, go, changed, timers = globalThis }) {
  let on = false;
  let text = "";
  // The results by id, null before the first answer; what comes meanwhile waits in `came`.
  let hits = null;
  let came = [];
  let at = "";
  let since = "";
  let previous = null;
  let failed = null;
  let timer = null;
  // What is asked now: { turn, further }; an answer to a turn that is over is dropped, and due says that new words wait for it.
  let going = null;
  let due = false;
  let turn = 0;
  // Those that showed under this filter: one stays though its thread is let go meanwhile.
  const kept = new Set();

  const isShown = (message) => {
    if (kept.has(message.id) || !shown(message)) {
      return kept.has(message.id);
    }
    kept.add(message.id);
    return true;
  };
  const found = () => [...(hits || new Map()).values()].filter(isShown).sort((one, other) => one.sequence - other.sequence);
  const stand = (message) => {
    at = message ? message.id : "";
    if (message) {
      go(message);
    }
  };
  // The reader stays on a result that is still one; else the last one.
  const settle = () => {
    const all = found();
    if (!all.some((each) => each.id === at)) {
      stand(all.at(-1));
    }
  };
  const clear = () => {
    timers.clearTimeout(timer);
    turn += 1;
    [hits, came, at, since, previous, failed, due] = [null, [], "", "", null, null, false];
    kept.clear();
  };
  const asks = () => on && wordsOf(text).length > 0 && text.length >= LEAST;

  async function ask(further = false) {
    if (going) {
      due = going.turn !== turn;
      return;
    }
    const before = further ? previous : until();
    if (!asks() || before === null) {
      return;
    }
    const mine = { turn, further };
    going = mine;
    failed = null;
    changed();
    const done = await read(new URLSearchParams({ q: text, limit: LIMIT, before }).toString());
    going = null;
    if (mine.turn !== turn) {
      if (due) {
        due = false;
        ask();
      }
      return;
    }
    if (done.ok && isObject(done.body)) {
      const { messages, previous: next, searchedSince } = done.body;
      const all = [...listOf(messages).filter(isMessage), ...came];
      came = [];
      hits = new Map([...(hits || []), ...all.map((each) => [each.id, each])]);
      // One that reads no further back is the end.
      previous = Number.isSafeInteger(next) && next > 0 && next < before ? next : null;
      since = typeof searchedSince === "string" ? searchedSince : since;
      settle();
    } else {
      failed = { done, further };
    }
    changed();
  }

  return {
    on: () => on,
    text: () => text,
    // The result the reader is on, "" for none.
    at: () => at,
    open() {
      on = true;
      changed();
    },
    close() {
      clear();
      [on, text] = [false, ""];
      changed();
    },
    // Answers whether the words are new.
    find(value) {
      const now = value.trim().slice(0, MOST);
      if (now === text) {
        return false;
      }
      clear();
      text = now;
      if (asks()) {
        timer = timers.setTimeout(() => ask(), SOON_MS);
      }
      changed();
      return true;
    },
    // One result earlier (-1) or later (1), round from an end to the other; from none, the last or the first.
    step(by) {
      const all = found();
      if (all.length) {
        const place = all.findIndex((each) => each.id === at);
        stand(all[place < 0 ? (by < 0 ? all.length - 1 : 0) : (place + by + all.length) % all.length]);
        changed();
      }
    },
    // Looks before what it looked at.
    further() {
      if (!going && previous !== null) {
        ask(true);
      }
    },
    again() {
      if (!going && failed) {
        ask(failed.further);
      }
    },
    // What came of the room: it moves nobody.
    came(messages) {
      const words = asks() ? wordsOf(text) : [];
      const some = words.length ? messages.filter((each) => matches(each, words)) : [];
      if (!some.length) {
        return;
      }
      if (!hits) {
        came.push(...some);
        return;
      }
      some.forEach((each) => hits.set(each.id, each));
      at = at || found().at(-1)?.id || "";
      changed();
    },
    // The filter changed: led says whether the reader is taken to a result.
    filtered(led = true) {
      kept.clear();
      if (!on || !hits) {
        return;
      }
      if (led) {
        const here = found().find((each) => each.id === at);
        stand(here || found().at(-1));
      } else if (!found().some((each) => each.id === at)) {
        at = "";
      }
      changed();
    },
    // The room was read, or its log was made again: its sequences and ids name other messages, so the words are asked anew.
    anew() {
      const again = asks();
      clear();
      if (again) {
        ask();
      }
      changed();
    },
    // { at, total, since, more, hidden, asking, failed }: total is null with nothing to say yet; hidden counts those of agents the filter hides.
    view() {
      const all = found();
      return {
        at: all.findIndex((each) => each.id === at) + 1, total: hits ? all.length : null, since, more: previous !== null, hidden: (hits?.size || 0) - all.length,
        asking: going?.turn === turn, failed: failed?.done || null,
      };
    },
  };
}
