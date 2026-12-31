// When the fields of a live room's asks are read (#4485): GET /v1/rooms/rooms/{room}/asks (#4482, controllers/triton/facts.py) says how each stands. The stream has
// no event for it, so it is read again after a message that may change one, and when an ask closes, maybe with no message. It draws nothing.
import { nextOf } from "./room-stream.js";
import { isObject, listOf } from "./reef-read.js";

// What comes together is one read, and from one read to the next there is a gap: a busy room is read 20 times a minute at the most. One that failed, or that
// still tells an ask open past its end, is asked again later, while nothing comes.
export const SOON_MS = 250;
export const AGAIN_MS = 10_000;
export const GAP_MS = 3000;
const LATE_MS = 1000;
const LONGEST_MS = 3_600_000;
export const STATES = ["open", "answered", "decided", "decided-open"];

const isAsk = (value) => isObject(value) && typeof value.id === "string" && STATES.includes(value.state);

// read() gives the API's answer (onboard.js's asked); turn() a mark of the moment it is asked, given back with got(items, turn). timers and now are a test's.
export function asksReader({ read, turn, got, timers = globalThis, now = () => Date.now() }) {
  let timer = null;
  let going = false;
  let again = false;
  let over = false;
  let last = -Infinity;
  const later = (wait) => {
    timers.clearTimeout(timer);
    timer = timers.setTimeout(ask, wait);
  };
  // Never put off by what comes meanwhile; the clock may go back.
  const soon = () => later(Math.max(SOON_MS, Math.min(GAP_MS, last + GAP_MS - now())));
  async function ask() {
    going = true;
    again = false;
    last = now();
    const at = turn();
    const done = await read();
    going = false;
    if (over) {
      return;
    }
    const items = done.ok ? listOf(done.body?.items).filter(isAsk) : null;
    if (items) {
      got(items, at);
    }
    // One past its end by this clock is not by the API's, or not yet.
    const ends = (items || []).filter((each) => each.state === "decided-open").map((each) => Date.parse(each.closes)).filter((end) => !Number.isNaN(end));
    const waits = ends.map((end) => (end > now() ? Math.min(end - now() + LATE_MS, LONGEST_MS) : AGAIN_MS));
    if (again) {
      soon();
    } else if (waits.length) {
      later(Math.min(...waits));
    } else if (!items && nextOf(done) === "again") {
      later(AGAIN_MS);
    }
  }
  return {
    // Something came that may change how one stands.
    due() {
      if (over) {
        return;
      }
      const waits = again;
      again = true;
      if (!going && !waits) {
        soon();
      }
    },
    stop() {
      over = true;
      timers.clearTimeout(timer);
    },
  };
}
