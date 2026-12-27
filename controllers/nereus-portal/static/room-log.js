// What a live room holds on the page (#4481): its messages as they came, who is here, how each ask and each claim stands, and which part
// of it is drawn. It draws nothing and asks nothing. A room grows for hours and each message more costs the page what the drawn list holds, so
// DRAWN_MOST messages are drawn at most, and KEPT_MOST held over them, and about as many under them while the reader is up; what was let go is asked
// of the API again (GET /v1/rooms/rooms/{room}/messages, #4478) when the reader comes to it, from the first one seen on. One the room keeps no longer by then is said to be missing.
// How an ask and a claim stand is read from the messages themselves until they have their own fields (#4482).

export const DRAWN_MOST = 200;
export const KEPT_MOST = 1000;
// How many more one step up or down draws, and how many sequences are asked of the API at once (it answers 200 messages at most).
export const STEP = 50;
export const PAGE = 100;
// The most answers on the surface of one message; the next stand on their own and say whom they answer.
export const ANSWERS_MOST = 40;
// The asks and the claims that ended, remembered for when their message is drawn again.
const ENDED_MOST = 1000;
const MINUTE_MS = 60_000;
// How long a claim that names no time lasts (DEFAULT_MINUTES, controllers/triton/peer_message.py).
const CLAIM_MINUTES = 60;

const listOf = (value) => (Array.isArray(value) ? value : []);
const endOf = (claim) => Date.parse(claim.at) + (claim.minutes || CLAIM_MINUTES) * MINUTE_MS;

export function roomLog() {
  // { n, key, message } or { n, key, peer } or { n, key, gap: true }, in the order they came; the drawn ones are [from, to).
  let entries = [];
  let [from, to] = [0, 0];
  // What came after those let go under the reader, whose sequences are between hole.after and hole.before; with no hole, nothing. hole.next is
  // the first of them, null when it is not known.
  let tail = [];
  let hole = null;
  let count = 0;
  // The first sequence seen, the one from which every message seen is held (but those of the hole), and the last one seen.
  let [first, lowest, newest] = [null, null, 0];
  // The API is asked from the first one on, for a page over the reader had none.
  let probe = false;
  let begins = false;
  // The first message after each gap told, and whether one is told of the next.
  const gaps = new Set();
  let open = false;
  const known = new Map();
  const asks = new Map();
  const claims = new Map();
  const peers = new Map();

  const entryOf = (entry) => {
    count += 1;
    return { n: count, key: `n-${count}`, ...entry };
  };
  const put = (entry) => {
    const made = entryOf(entry);
    (hole ? tail : entries).push(made);
    return made;
  };
  // The oldest that ended leaves; its message, asked for again, would be drawn as one that never ended, so nobody goes up past the next.
  const bound = (all, ended) => {
    if (all.size > ENDED_MOST) {
      const found = [...all.values()].find(ended);
      if (found) {
        all.delete(found.message.id);
        first = Math.max(first, [...all.values()].find((each) => each.message.sequence > found.message.sequence).message.sequence);
      }
    }
  };
  const stand = (message) => {
    const ask = asks.get(message.re);
    if (ask && message.kind === "decided") {
      ask.decided = message.open === true ? "decided-open" : "decided";
    } else if (ask && ["ok", "wait"].includes(message.kind)) {
      ask.answered = true;
    }
    if (message.kind === "ask") {
      asks.set(message.id, { message, answered: false, decided: "" });
      bound(asks, (each) => each.decided === "decided");
    } else if (message.kind === "claim") {
      claims.set(message.id, { message, back: "" });
      bound(claims, (each) => each.back || endOf(each.message) <= Date.now());
    } else if (message.kind === "release") {
      for (const claim of claims.values()) {
        const { id, from: whose, resources, issue } = claim.message;
        if (!claim.back && whose === message.from && (message.re === id || (issue && issue === message.issue) || listOf(resources).some((name) => listOf(message.resources).includes(name)))) {
          claim.back = message.at;
        }
      }
    }
  };
  // Who comes and who leaves is a line; who left is forgotten.
  const phase = ({ agent, phase: now }) => {
    const was = peers.get(agent);
    if (now === "away") {
      peers.delete(agent);
      return was !== undefined;
    }
    peers.set(agent, now);
    return now === "ready" && was !== "ready";
  };
  const letGo = (gone) => gone.forEach(({ message }) => message && known.delete(message.id));
  const lastOf = (some) => some.findLast((each) => each.message)?.message.sequence;
  const whole = () => to === entries.length && !tail.length;
  const firstOf = (some) => some.find((each) => each.message)?.message.sequence;
  // A line that says messages are missing, over the entry it stands before when that one follows a gap.
  const gapBefore = (n, entry, over) => (entry?.message && gaps.has(entry.message.sequence) && !over?.gap ? [{ ...entryOf({ gap: true }), n }] : []);
  // Messages the API gave again, each gap told before told again.
  const again = (n, messages, over) => messages.reduce((all, message) => {
    const entry = { n, key: message.id, message };
    known.set(message.id, message);
    all.push(...gapBefore(n, entry, all.at(-1) || over), entry);
    return all;
  }, []);
  // A hole with nothing in it is none.
  const joined = () => {
    if (hole.after + 1 >= hole.before) {
      entries.push(...gapBefore(entries.at(-1)?.n ?? 0, tail[0], entries.at(-1)));
      entries.push(...tail);
      [tail, hole] = [[], null];
    }
  };
  // Only what is not drawn leaves: the oldest over the reader, and past the most under the reader those that came first.
  const forget = () => {
    const gone = whole() ? Math.min(entries.length - KEPT_MOST, from) : from - KEPT_MOST;
    if (gone > 0) {
      const left = entries.splice(0, gone);
      letGo(left);
      lowest = Math.max(lowest, (lastOf(left) ?? 0) + 1);
      from -= gone;
      to -= gone;
    }
    if (entries.length - to + tail.length <= KEPT_MOST) {
      return;
    }
    // Of what was asked for again a page stays: the reader is about to come to it.
    const under = entries.splice(hole ? to + PAGE : to);
    let next = hole?.next ?? null;
    if (hole) {
      letGo(under);
      next = firstOf(under) ?? next;
    } else {
      tail = under;
    }
    const left = tail.splice(0, Math.max(0, tail.length - KEPT_MOST));
    letGo(left);
    hole = { after: lastOf(entries) ?? lowest - 1, before: firstOf(tail) ?? newest + 1, next: hole ? next : firstOf(left) ?? null };
    joined();
  };
  // Those let go under the reader are over the reader now: what came after them is what is held.
  const jump = () => {
    if (hole && tail.length) {
      letGo(entries);
      lowest = hole.before;
      [entries, tail, hole, from, to] = [tail, [], null, 0, 0];
    }
  };
  const above = () => first !== null && lowest > first;

  return {
    peers,
    // Adds an event of the stream; answers its entry, null for one that is no line of its own. What is drawn stays until grow or toEnd.
    add(event) {
      if (event.event === "here") {
        peers.clear();
        event.peers.filter((each) => each.phase !== "away").forEach((each) => peers.set(each.agent, each.phase));
        return null;
      }
      if (event.event === "peer") {
        return phase(event) ? put({ peer: { agent: event.agent, phase: event.phase, at: new Date(event.heard).toISOString() } }) : null;
      }
      const { message } = event;
      if (known.has(message.id)) {
        return null;
      }
      first ??= message.sequence;
      lowest ??= message.sequence;
      newest = message.sequence;
      if (open) {
        gaps.add(message.sequence);
        open = false;
      }
      known.set(message.id, message);
      stand(message);
      return put({ key: message.id, message });
    },
    // Takes in an event that is not held, for it came while too many waited: only how things stand, and that it is missing.
    pass(event) {
      if (event.event === "here") {
        this.add(event);
      } else if (event.event === "peer") {
        phase(event);
      } else if (!known.has(event.message.id)) {
        const { message } = event;
        first ??= message.sequence;
        lowest ??= message.sequence;
        newest = message.sequence;
        stand(message);
        letGo(tail);
        tail = [];
        hole = { after: hole?.after ?? lastOf(entries) ?? message.sequence - 1, before: message.sequence + 1, next: hole ? hole.next : message.sequence };
      }
    },
    // Says that messages are missing for good before what comes next.
    gap() {
      open = true;
      return put({ gap: true });
    },

    askOf(id) {
      const ask = asks.get(id);
      return !ask ? "" : ask.decided || (ask.answered ? "answered" : "open");
    },
    // The asks that wait for an answer: none given, and not closed by a decision.
    waiting: () => [...asks.values()].filter((each) => !each.answered && each.decided !== "decided").map((each) => each.message),
    claimOf(id, now = Date.now()) {
      const claim = claims.get(id);
      if (!claim) {
        return null;
      }
      const end = endOf(claim.message);
      return claim.back ? { state: "given-back", at: claim.back } : end <= now ? { state: "ended", at: new Date(end).toISOString() } : { state: "held", at: "" };
    },
    // When the next claim ends by itself, null for none.
    nextEnd(now = Date.now()) {
      const ends = [...claims.values()].filter((each) => !each.back).map((each) => endOf(each.message)).filter((end) => end > now);
      return ends.length ? Math.min(...ends) : null;
    },
    present: () => [...peers.keys()],

    // ---- What is drawn.
    // Takes in what was added: at the end the oldest drawn leave; elsewhere nothing leaves, and past the most what is new waits.
    grow(follows) {
      if (follows) {
        this.toEnd(from);
      } else {
        to = Math.max(to, Math.min(entries.length, from + DRAWN_MOST));
        forget();
      }
    },
    toEnd(least = 0) {
      const jumps = Boolean(hole && tail.length);
      jump();
      to = entries.length;
      from = Math.max(jumps ? 0 : least, to - DRAWN_MOST, 0);
      forget();
    },
    // Whether the end is drawn, and whether there is more over what is drawn.
    whole,
    more: () => from > 0 || above(),
    // Draws more over it. With no more held, answers what the API is asked: { after, before }, for older(), until it answers null.
    up() {
      if (from === 0 && above()) {
        return { after: probe ? first - 1 : Math.max(first - 1, lowest - 1 - PAGE), before: lowest };
      }
      from = Math.max(0, from - STEP);
      to = Math.min(to, from + DRAWN_MOST);
      forget();
      return null;
    },
    // Draws more under it. With no more held before those let go, answers what the API is asked, for newer(), until it answers null.
    down() {
      if (to === entries.length && hole && tail.length) {
        return { after: hole.after, before: Math.min(hole.before, hole.after + PAGE + 1) };
      }
      to = Math.min(entries.length, to + STEP);
      from = Math.max(from, to - DRAWN_MOST);
      forget();
      return null;
    },
    // The API's messages after need.after, and how far it read: those before need.before are put after the ones held. A room lets its oldest go
    // first, so when the first one let go is not the first it gives, those up to that one are missing.
    newer(need, messages, read) {
      if (need.after !== hole?.after) {
        return;
      }
      const given = messages.filter((each) => each.sequence > need.after);
      // A page of messages of others only: what follows is not known yet.
      const start = given[0]?.sequence ?? (read > need.after ? read + 1 : Infinity);
      const n = entries.at(-1)?.n ?? 0;
      if (hole.next !== null && start > hole.next && !entries.at(-1)?.gap) {
        entries.push({ ...entryOf({ gap: true }), n });
      }
      entries.push(...again(n, given.filter((each) => each.sequence < need.before && !known.has(each.id)), entries.at(-1)));
      hole.after = Math.min(Math.max(need.before, start), hole.before) - 1;
      hole.next = given.find((each) => each.sequence > hole.after)?.sequence ?? null;
      joined();
    },
    // The same over them. How they stand is known already. A page with none asks from the first one seen: it tells where the room begins now.
    older(need, messages) {
      if (need.before !== lowest) {
        return;
      }
      const given = messages.filter((each) => each.sequence > need.after);
      const n = 0;
      let over = [];
      let missing = false;
      if (probe) {
        const start = Math.min(given[0]?.sequence ?? lowest, lowest);
        missing = start > first;
        begins = begins || missing;
        first = start;
        probe = false;
      } else {
        over = again(n, given.filter((each) => each.sequence < need.before && !known.has(each.id)), null);
        over.push(...gapBefore(n, entries[0], over.at(-1)));
        missing = need.after < first && over[0]?.message?.sequence !== first && !over[0]?.gap;
        lowest = need.after + 1;
        probe = !over.length && above();
      }
      if (!above() && (missing || begins)) {
        over.unshift({ ...entryOf({ gap: true }), n });
        begins = false;
      }
      // Their order comes before every other's.
      entries = [...over, ...entries];
      from += over.length;
      to += over.length;
    },
    // Draws the part that holds the message; false when it is not held.
    show(id) {
      const wanted = this.message(id)?.sequence;
      // One let go under the reader, or after those: from the end, up() leads to it.
      if (hole && wanted > hole.after) {
        jump();
        to = Math.min(entries.length, DRAWN_MOST);
      }
      const at = entries.findIndex((each) => each.message?.id === id);
      if (at >= 0 && (at < from || at >= to)) {
        from = Math.max(0, at - STEP);
        to = Math.min(entries.length, from + DRAWN_MOST);
      }
      return at >= 0;
    },
    message: (id) => known.get(id) || asks.get(id)?.message || null,
    // How far back what is held goes.
    lowest: () => lowest,
    size: () => entries.length + tail.length,
    // The surfaces, in order: { key, entry, answers, of }, answers the messages on it; of the message it answers when that one is on no
    // surface it could join, null when it is not known.
    rows() {
      const rows = [];
      const homes = new Map();
      for (const entry of entries.slice(from, to)) {
        const { message } = entry;
        const home = message?.re ? homes.get(message.re) : null;
        if (home && home.answers.length < ANSWERS_MOST) {
          home.answers.push(message);
          homes.set(message.id, home);
        } else {
          const row = { key: entry.key, entry, answers: [], of: message?.re ? this.message(message.re) : null };
          rows.push(row);
          if (message) {
            homes.set(message.id, home || row);
          }
        }
      }
      return rows;
    },
  };
}
