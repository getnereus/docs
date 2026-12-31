// What a live room holds on the page (#4481): its messages as they came, who is here, how each ask and each claim stands, and which part
// of it is drawn. It draws nothing and asks nothing. A room grows for hours and each message more costs the page what the drawn list holds, so
// DRAWN_MOST messages are drawn at most, and KEPT_MOST held over them, and about as many under them while the reader is up; what was let go is asked
// of the API again (GET /v1/rooms/rooms/{room}/messages, #4478) when the reader comes to it, from the first one seen on. One the room keeps no longer by then is said to be missing.
// How an ask stands is what the API's fields say (#4482, asked()); what came since they were read stands until they are read again. A filter by agent (#4485)
// draws the messages of some, each with its whole thread, and counts the others'. Of what a filter hides KEPT_MOST are held too, and the oldest past them
// leave (#4572), before any that shows. Once the filter changes, all up to the last that left is asked again; and when a thread shows after all, some of
// which left, there is more over what is drawn: a touch lets go of all up to the last that left, those that show too, and asks for them again.
// The reader may go up past the first one seen, page by page, to where the room begins (GET .../messages?before=, #4483), and a result of the search is
// drawn with the page around it: what stands between that page and the rest is asked as the reader comes down.
import { manyOwners } from "./agent-mark.js";

export const DRAWN_MOST = 200;
export const KEPT_MOST = 1000;
// How many more one step up or down draws, and how many messages are asked of the API at once (it answers 200 at most).
export const STEP = 50;
export const PAGE = 100;
// The most answers on the surface of one message; the next stand on their own and say whom they answer.
export const ANSWERS_MOST = 40;
// The asks and the claims that ended, and the releases, remembered for when their message is drawn again.
const ENDED_MOST = 1000;
// Of the messages let go under a filter, how many are remembered by id: of those in a thread that shows, and of those the filter hid.
const TOLD_MOST = 4 * KEPT_MOST;
const MINUTE_MS = 60_000;
// How long a claim that names no time lasts (DEFAULT_MINUTES, controllers/triton/peer_message.py).
export const CLAIM_MINUTES = 60;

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
  // The first sequence from which every message was seen, the one from which every one is held (but those of the hole), and the last one seen.
  let [first, lowest, newest] = [null, null, 0];
  // Nothing of the room is before the lowest.
  let top = false;
  // The first message after each gap told, and whether one is told of the next.
  const gaps = new Set();
  let open = false;
  const known = new Map();
  const asks = new Map();
  const claims = new Map();
  const peers = new Map();
  const since = new Map();
  // The asks the API told of whose message never came here, by id; and a count of what came, to tell what is newer than an answer of the API.
  const far = new Map();
  let told = false;
  let turns = 0;
  // The releases seen, by id, and the last sequence of those forgotten.
  const releases = new Map();
  let forgot = 0;
  const sent = new Map();
  let began = "";
  // The agents that show, null for all; the first message of each thread one of them is in; how many of the others' came since it was set,
  // by the first message of their thread while that is held, for an answer may bring it in.
  let wanted = null;
  const inside = new Set();
  const hidden = new Map();
  let others = 0;
  // The last sequence of those the filter hid that left. By id, those let go of a thread that shows, for the rest of it to show too; and those of which
  // the filter let go something: false for one known to be hidden, true for one not read, whose answers left. Whether one was forgotten; and
  // whether a thread that shows misses some.
  let thinned = 0;
  const threads = new Map();
  const cut = new Map();
  let forgotten = false;
  let owing = false;
  // How many were held when they were last counted, for a page more to be counted again.
  let counted = 0;

  const entryOf = (entry) => {
    count += 1;
    return { n: count, key: `n-${count}`, ...entry };
  };
  // The first message of a thread; an answer always comes after what it answers.
  const headOf = (message) => {
    let root = message;
    for (let over = known.get(root.re); over && over.sequence < root.sequence; over = known.get(root.re)) {
      root = over;
    }
    return root;
  };
  const rootOf = (message) => headOf(message).id;
  // Whether the filter hides neither it nor the thread it is in, that thread's first message held or let go.
  const inThread = (message) => {
    const { id, re } = headOf(message);
    return inside.has(id) || Boolean(threads.get(id) || threads.get(re));
  };
  const enter = (message) => {
    if (wanted && (wanted.has(message.from) || threads.get(message.id))) {
      const root = rootOf(message);
      inside.add(root);
      hidden.delete(root);
    }
  };
  const shownMessage = (message) => !wanted || wanted.has(message.from) || inThread(message);
  // Whether one that is hidden may show yet: it answers one that was not read, whose thread may be of an agent that shows.
  const mayShow = (message) => {
    const { re } = headOf(message);
    return !top && Boolean(re) && !known.has(re) && cut.get(re) !== false;
  };
  const note = (all, id, value) => {
    all.delete(id);
    all.set(id, value);
    if (all.size > TOLD_MOST) {
      all.delete(all.keys().next().value);
      return true;
    }
    return false;
  };
  // Of a message that shows: whether some of its thread left, by its own id and by the one its thread's first message held answers, not read here.
  const claimsOf = (message) => {
    if (!wanted || !thinned || !shownMessage(message)) {
      return;
    }
    const { re } = headOf(message);
    const over = re && !known.has(re) && !threads.has(re) ? re : "";
    if (cut.has(message.id) || (over && (forgotten || cut.has(over)))) {
      owing = true;
    }
    cut.delete(message.id);
    if (over) {
      cut.delete(over);
      note(threads, over, true);
    }
  };
  const countOther = (message) => {
    const root = rootOf(message);
    if (shownMessage(message)) {
      return;
    }
    if (known.has(root)) {
      hidden.set(root, (hidden.get(root) || 0) + 1);
    } else {
      others += 1;
    }
  };
  // The messages one goes through from this one: those that show, and itself.
  function among(id) {
    const part = [entries, tail].find((each) => each.some(({ message }) => message?.id === id)) || [];
    return part.filter((each) => each.message && (each.message.id === id || shown(each))).map((each) => each.message);
  }
  const shown = ({ message, peer }) => (message ? shownMessage(message) : !peer || !wanted || wanted.has(peer.agent));
  // Where `most` entries that show end, from an index on or back.
  const walk = (at, most, step) => {
    let left = most;
    let end = at;
    while (left > 0 && (step > 0 ? end < entries.length : end > 0)) {
      left -= shown(entries[step > 0 ? end : end - 1]) ? 1 : 0;
      end += step;
    }
    return end;
  };
  const ahead = (at, most) => (wanted ? walk(at, most, 1) : Math.min(entries.length, at + most));
  const back = (at, most) => (wanted ? walk(at, most, -1) : Math.max(0, at - most));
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
  // One release gives back what a claim of the same agent holds.
  const gives = (release, claim) => release.from === claim.from && (release.re === claim.id || Boolean(claim.issue && claim.issue === release.issue)
    || listOf(claim.resources).some((name) => listOf(release.resources).includes(name)));
  const released = (message) => {
    releases.set(message.id, message);
    if (releases.size > ENDED_MOST) {
      const oldest = [...releases.values()].reduce((one, other) => (other.sequence < one.sequence ? other : one));
      releases.delete(oldest.id);
      forgot = Math.max(forgot, oldest.sequence);
    }
  };
  // Of a claim from before the first message that came: what gave it back, among what is known without a hole since; null for none.
  const backOf = (claim) => [...releases.values()].filter((each) => each.sequence > claim.sequence && gives(each, claim)
    && (claim.sequence >= first || (claim.sequence >= lowest && (!hole || each.sequence <= hole.after)))).reduce((one, other) => (one && one.sequence < other.sequence ? one : other), null);
  // Whether all that came after it was seen, so that what is not known did not happen.
  const followed = (message) => message.sequence >= first && message.sequence >= forgot;
  const early = () => [...known.values()].filter((each) => each.kind === "claim" && !claims.has(each.id));
  const stand = (message) => {
    turns += 1;
    began ||= message.at;
    sent.set(message.from, (sent.get(message.from) || 0) + 1);
    const ask = asks.get(message.re);
    if (ask && message.kind === "decided") {
      Object.assign(ask, { decided: message.open === true ? "decided-open" : "decided", outcome: message.outcome, closes: undefined, turn: turns });
    } else if (ask && ["ok", "wait"].includes(message.kind)) {
      Object.assign(ask, { answered: true, turn: turns });
    }
    if (message.kind === "ask") {
      asks.set(message.id, { message, answered: false, decided: "", deadline: message.deadline, turn: turns });
      far.delete(message.id);
      bound(asks, (each) => each.decided === "decided");
    } else if (message.kind === "claim") {
      claims.set(message.id, { message, back: "", by: null });
      bound(claims, (each) => each.back || endOf(each.message) <= Date.now());
    } else if (message.kind === "release") {
      released(message);
      for (const claim of claims.values()) {
        if (!claim.back && gives(message, claim.message)) {
          claim.back = message.at;
          claim.by = message;
        }
      }
    }
  };
  // Who comes and who leaves is a line; who left is forgotten.
  const phase = ({ agent, phase: now, since: start }) => {
    const was = peers.get(agent);
    since.set(agent, start);
    if (now === "away") {
      peers.delete(agent);
      since.delete(agent);
      return was !== undefined;
    }
    peers.set(agent, now);
    return now === "ready" && was !== "ready";
  };
  const letGo = (gone) => {
    const left = gone.flatMap(({ message }) => message || []);
    for (const message of wanted ? left.filter(shownMessage) : []) {
      note(threads, message.id, true);
      // The one it answers was not read, and is of its thread.
      const { re } = headOf(message);
      if (re && !known.has(re)) {
        note(threads, re, true);
      }
    }
    for (const { id } of left) {
      known.delete(id);
      inside.delete(id);
      others += hidden.get(id) || 0;
      hidden.delete(id);
    }
  };
  // The first message that came, or what the room has when none did.
  const opens = (sequence) => {
    top = top || (first === null && sequence <= 1);
    first ??= sequence;
    lowest ??= sequence;
  };
  const lastOf = (some) => some.findLast((each) => each.message)?.message.sequence;
  // Whether something is under what is held before the hole.
  const under = () => Boolean(hole) && (tail.length > 0 || Boolean(hole.bare));
  const whole = () => to === entries.length && !under();
  const firstOf = (some) => some.find((each) => each.message)?.message.sequence;
  // A line that says messages are missing, over the entry it stands before when that one follows a gap.
  const gapBefore = (n, entry, over) => (entry?.message && gaps.has(entry.message.sequence) && !over?.gap ? [{ ...entryOf({ gap: true }), n }] : []);
  // A thread that shows may go on over what was held: its first message is another now, and all of it shows.
  const rejoin = () => {
    inside.forEach((id) => inside.add(rootOf(known.get(id))));
    hidden.forEach((_, id) => shownMessage(known.get(id)) && hidden.delete(id));
  };
  // Messages the API gave again, each gap told before told again.
  const again = (n, messages, over) => {
    const made = messages.reduce((all, message) => {
      const entry = { n, key: message.id, message };
      known.set(message.id, message);
      if (message.kind === "release") {
        released(message);
      }
      enter(message);
      all.push(...gapBefore(n, entry, all.at(-1) || over), entry);
      return all;
    }, []);
    rejoin();
    messages.forEach(claimsOf);
    return made;
  };
  // What was held from the lowest on is let go up to there.
  const rise = (sequence) => {
    top = top && sequence <= lowest;
    lowest = Math.max(lowest, sequence);
  };
  // A hole with nothing in it is none.
  const joined = () => {
    if (hole.after + 1 >= hole.before) {
      entries.push(...gapBefore(entries.at(-1)?.n ?? 0, tail[0], entries.at(-1)));
      entries.push(...tail);
      [tail, hole] = [[], null];
      first = Math.min(first, lowest);
    }
  };
  // Of those the filter hides the oldest leave, so that few that show keep no more than the most between them. Those that may show yet are counted
  // apart, for they are the last that should.
  const thin = () => {
    counted = Math.min(counted, entries.length);
    if (!wanted || entries.length <= KEPT_MOST || entries.length < counted + PAGE) {
      return;
    }
    counted = entries.length;
    const [sure, unsure] = [[], []];
    entries.forEach((each) => shown(each) || (each.message && mayShow(each.message) ? unsure : sure).push(each));
    const gone = new Set([sure, unsure].flatMap((some) => some.slice(0, Math.max(0, some.length - KEPT_MOST))));
    if (!gone.size) {
      return;
    }
    const left = [...gone];
    for (const { message } of left.filter((each) => each.message)) {
      const may = mayShow(message);
      const { re } = headOf(message);
      forgotten = (!may && note(cut, message.id, false)) || forgotten;
      forgotten = (re && !known.has(re) && note(cut, re, may)) || forgotten;
    }
    const [over, drawn] = [from, to].map((end) => entries.slice(0, end).filter((each) => !gone.has(each)).length);
    [entries, from, to] = [entries.filter((each) => !gone.has(each)), over, drawn];
    counted = entries.length;
    letGo(left);
    thinned = left.reduce((most, { message }) => Math.max(most, message?.sequence ?? 0), thinned);
  };
  // The filter hides no longer what left: what is held is what came after it, and the rest is asked again.
  const refill = () => {
    if (!thinned) {
      return;
    }
    if (hole && thinned >= hole.after) {
      // It let go of some past what is held over the hole, too.
      letGo(entries);
      rise(hole.before);
      [entries, tail, hole, from, to] = [tail, [], null, 0, 0];
    }
    const gone = entries.findLastIndex((each) => each.message?.sequence <= thinned) + 1;
    letGo(entries.splice(0, gone));
    rise(thinned + 1);
    from = Math.max(0, from - gone);
    to = Math.max(to - gone, ahead(from, DRAWN_MOST));
    [thinned, forgotten, owing] = [0, false, false];
    cut.clear();
  };
  // Only what is not drawn leaves: the oldest over the reader, and past the most under the reader those that came first. Of what a filter hides, any.
  const forget = () => {
    thin();
    const gone = whole() && !wanted ? Math.min(entries.length - KEPT_MOST, from) : from - KEPT_MOST;
    if (gone > 0) {
      const left = entries.splice(0, gone);
      letGo(left);
      rise((lastOf(left) ?? 0) + 1);
      from -= gone;
      to -= gone;
    }
    if (entries.length - to + tail.length <= KEPT_MOST) {
      return;
    }
    // Of what was asked for again a page stays: the reader is about to come to it.
    const past = entries.splice(hole ? to + PAGE : to);
    let next = hole?.next ?? null;
    if (hole) {
      letGo(past);
      next = firstOf(past) ?? next;
    } else {
      tail = past;
    }
    const left = tail.splice(0, Math.max(0, tail.length - KEPT_MOST));
    letGo(left);
    hole = { after: lastOf(entries) ?? lowest - 1, before: firstOf(tail) ?? newest + 1, next: hole ? next : firstOf(left) ?? null };
    joined();
  };
  // Those let go under the reader are over the reader now: what came after them is what is held.
  const jump = () => {
    if (under()) {
      letGo(entries);
      rise(hole.before);
      [entries, tail, hole, from, to] = [tail, [], null, 0, 0];
    }
  };
  // Whether the room may have more over what is held; and whether that was seen before.
  const above = () => lowest !== null && !top;
  const seenAbove = () => above() && lowest > first;
  // Puts a page of the API over what is held. previous says where the page before it ends, null when the room has none.
  const over = (before, given, previous) => {
    const page = again(0, given.filter((each) => each.sequence < before && !known.has(each.id)), null);
    page.push(...gapBefore(0, entries[0], page.at(-1)));
    // One that reads no further back would be asked for ever.
    top = !(previous < before) || previous === null;
    const low = top ? Math.min(before, given[0]?.sequence ?? before) : previous;
    if (top && low > first && !(page[0] || entries[0])?.gap) {
      page.unshift({ ...entryOf({ gap: true }), n: 0 });
    }
    first = before >= first ? Math.min(first, low) : first;
    lowest = low;
    // Their order comes before every other's.
    entries = [...page, ...entries];
    from += page.length;
    to += page.length;
  };
  // Draws a page from before what is held, or from inside the hole, on its own: the rest waits under it, past a hole.
  const apart = (before, given, previous) => {
    if (hole) {
      letGo(entries);
    } else {
      [tail, hole] = [entries, { before: lowest }];
      const left = tail.splice(0, Math.max(0, tail.length - KEPT_MOST));
      letGo(left);
      hole.before = left.length ? firstOf(tail) ?? newest + 1 : hole.before;
    }
    hole = { after: Math.min(before, hole.before) - 1, before: hole.before, next: null, bare: !tail.length };
    entries = again(0, given.filter((each) => each.sequence <= hole.after && !known.has(each.id)), null);
    top = previous === null;
    lowest = top ? given[0].sequence : Math.min(previous, given[0].sequence);
    joined();
    [from, to] = [0, ahead(0, DRAWN_MOST)];
  };

  return {
    peers,
    // Adds an event of the stream; answers its entry, null for one that is no line of its own. What is drawn stays until grow or toEnd.
    add(event) {
      if (event.event === "here") {
        peers.clear();
        since.clear();
        event.peers.filter((each) => each.phase !== "away").forEach((each) => {
          peers.set(each.agent, each.phase);
          since.set(each.agent, each.since);
        });
        return null;
      }
      if (event.event === "peer") {
        return phase(event) ? put({ peer: { agent: event.agent, phase: event.phase, at: new Date(event.heard).toISOString() } }) : null;
      }
      const { message } = event;
      if (known.has(message.id)) {
        return null;
      }
      opens(message.sequence);
      newest = message.sequence;
      if (open) {
        gaps.add(message.sequence);
        open = false;
      }
      known.set(message.id, message);
      stand(message);
      enter(message);
      claimsOf(message);
      countOther(message);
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
        opens(message.sequence);
        newest = message.sequence;
        stand(message);
        countOther(message);
        letGo(tail);
        tail = [];
        hole = { after: hole?.after ?? lastOf(entries) ?? message.sequence - 1, before: message.sequence + 1, next: hole ? hole.next : message.sequence };
      }
    },
    // How far the room had gone when all it kept was given: with nothing of it here, that is where the reader starts.
    caughtUp(sequence) {
      opens(sequence + 1);
      newest = Math.max(newest, sequence);
    },
    // Says that messages are missing for good before what comes next.
    gap() {
      open = true;
      return put({ gap: true });
    },

    askOf(id) {
      const ask = asks.get(id);
      if (ask) {
        return ask.decided || (ask.answered ? "answered" : "open");
      }
      // One from before the first that came: as the API says, which leaves out only one that is decided. "" while nobody told.
      return far.get(id)?.state || (told && known.get(id)?.kind === "ask" ? "decided" : "");
    },
    // The asks that wait for an answer: none given, and not closed by a decision; first those from before the first message seen.
    waiting: () => [...[...far.values()].filter((each) => ["open", "decided-open"].includes(each.state)), ...[...asks.values()].filter((each) => !each.answered && each.decided !== "decided").map((each) => each.message)],
    turn: () => ({ of: known, turns }),
    // The API's asks (room-asks.js), as they stood at a turn. It gives each that is not decided, so one it leaves out is. One asked of a log from before says nothing.
    asked(items, { of, turns: turn }) {
      if (of !== known) {
        return;
      }
      const found = new Map(items.map((each) => [each.id, each]));
      told = true;
      far.clear();
      found.forEach((each, id) => asks.has(id) || far.set(id, each));
      for (const [id, ask] of asks) {
        const now = found.get(id) || { state: "decided", deadline: ask.deadline, outcome: ask.outcome };
        if (ask.turn <= turn) {
          const { state, deadline, outcome, closes, receipt } = now;
          Object.assign(ask, { answered: state === "answered", decided: state.startsWith("decided") ? state : "", deadline: deadline ?? ask.deadline, outcome: outcome ?? ask.outcome, closes, receipt });
        }
      }
    },
    // { state, deadline, outcome, closes, receipt } of an ask, each as the API's field says it; null for one nobody told of.
    askFact(id) {
      const ask = asks.get(id);
      return ask ? { state: this.askOf(id), deadline: ask.deadline, outcome: ask.outcome, closes: ask.closes, receipt: ask.receipt } : far.get(id) || (this.askOf(id) ? { state: this.askOf(id) } : null);
    },
    // How a claim stands, null when that is not known.
    claimOf(id, now = Date.now()) {
      const message = known.get(id);
      const claim = claims.get(id) || (message?.kind === "claim" ? { message, back: backOf(message)?.at } : null);
      if (!claim || (!claim.back && !claims.has(id) && !followed(message))) {
        return null;
      }
      if (claim.message.waits && !claim.back) {
        return { state: "waits", at: "" }; // its turn has not come (#4780): it holds nothing
      }
      const end = endOf(claim.message);
      return claim.back ? { state: "given-back", at: claim.back } : end <= now ? { state: "ended", at: new Date(end).toISOString() } : { state: "held", at: "" };
    },
    // When the next claim ends by itself, null for none.
    nextEnd(now = Date.now()) {
      const held = [...[...claims.values()].filter((each) => !each.back && !each.message.waits).map((each) => each.message), ...early().filter((each) => !each.waits && endOf(each) > now && followed(each) && !backOf(each))];
      const ends = held.map(endOf).filter((end) => end > now);
      return ends.length ? Math.min(...ends) : null;
    },
    present: () => [...peers.keys()],
    since: (agent) => since.get(agent) || "",

    // ---- What is known of a message and of an agent, among those that came.
    holds: (id) => known.has(id),
    // The messages that answer one, the oldest first.
    answersOf: (id) => [...known.values()].filter((each) => each.re === id).sort((one, other) => one.sequence - other.sequence),
    // The message before (-1) or after (1) one, of those that show; null for none held.
    beside(id, step) {
      const all = among(id);
      const at = all.findIndex((each) => each.id === id);
      return at < 0 ? null : all[at + step] || null;
    },
    // Which one it is of them, from 1, and how many they are; null for one that is not held.
    placeOf(id) {
      const all = among(id);
      const at = all.findIndex((each) => each.id === id);
      return at < 0 ? null : { at: at + 1, of: all.length };
    },
    held: () => [...known.values()],
    sentBy: (ref) => ({ count: sent.get(ref) || 0, since: began }),
    releaseOf: (id) => claims.get(id)?.by || (known.get(id)?.kind === "claim" && !claims.has(id) ? backOf(known.get(id)) : null),
    claimBy: (id) => [...claims.values()].find((each) => each.by?.id === id)?.message || early().find((each) => backOf(each)?.id === id) || null,
    // The last claim of an agent on what it holds ({ resource, issue }), one of an issue alone with no resource.
    claimFor: (ref, { resource, issue }) => [...claims.values()].findLast(({ message, back: given }) => !given && !message.waits && message.from === ref
      && (resource ? listOf(message.resources).includes(resource) : Boolean(issue) && message.issue === issue))?.message || null,
    // The last message sent at a moment, null for none held.
    sentAt: (at) => [...known.values()].filter((each) => Date.parse(each.at) === Date.parse(at)).reduce((last, each) => (last && last.sequence > each.sequence ? last : each), null),

    // ---- The filter: the agents that show, none for all. What is drawn is for toEnd to say.
    filter(refs) {
      refill();
      counted = 0;
      wanted = refs.length ? new Set(refs) : null;
      inside.clear();
      threads.clear();
      hidden.clear();
      others = 0;
      known.forEach(enter);
    },
    shown,
    shownMessage,
    // Shows the thread of a message, whatever the filter: a result of the search stood in it before its first message was let go.
    reveal(id) {
      const message = known.get(id);
      if (message && !shownMessage(message)) {
        inside.add(rootOf(message));
      }
    },
    others: () => [...hidden.values()].reduce((all, each) => all + each, others),

    // ---- What is drawn.
    // Takes in what was added: at the end the oldest drawn leave; elsewhere nothing leaves, and past the most what is new waits.
    grow(follows) {
      if (follows) {
        this.toEnd(from);
      } else {
        to = Math.max(to, ahead(from, DRAWN_MOST));
        forget();
      }
    },
    toEnd(least = 0) {
      const jumps = under();
      jump();
      to = entries.length;
      from = Math.max(jumps ? 0 : least, back(to, DRAWN_MOST));
      forget();
    },
    // Whether the end is drawn; whether there is more over what is drawn, and whether that was given here before.
    whole,
    more: () => from > 0 || above() || owing,
    given: () => from > 0 || seenAbove(),
    // Draws more over it. With no more held, answers what the API is asked, { before }, for older(), until it answers null; further, past the
    // first message seen too, and then what the filter let go of a thread that shows.
    up(further = false) {
      if (from === 0 && further && !above() && owing) {
        refill();
      }
      if (from === 0 && (further ? above() : seenAbove())) {
        return { before: lowest };
      }
      from = back(from, STEP);
      to = Math.min(to, ahead(from, DRAWN_MOST));
      forget();
      return null;
    },
    // How many pages of those before the room reads by itself as it opens (#4560), so that it shows its latest messages whatever their age: none when what
    // is drawn fills the window, when nothing is before it, or under a filter, which may hide all of any page; one, however short; and with no message
    // to show, up to `most` until one has some, for a page may be empty and still have one before it.
    fills(full, most) {
      if (full || wanted || !above()) {
        return 0;
      }
      return entries.some((each) => each.message) ? 1 : most;
    },
    // After a page put over the end: what came while it was read is drawn to the last.
    settle(follows) {
      if (follows) {
        this.toEnd(from);
      }
    },
    // Draws more under it. With no more held before those let go, answers what the API is asked, for newer(), until it answers null.
    down() {
      if (to === entries.length && under()) {
        return { after: hole.after, before: Math.min(hole.before, hole.after + PAGE + 1) };
      }
      to = ahead(to, STEP);
      from = Math.max(from, back(to, DRAWN_MOST));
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
    // The same over them, with the API's previous. The answer to a need from before the reader went elsewhere is none.
    older(need, messages, previous) {
      if (need.before === lowest) {
        over(lowest, messages, previous);
      }
    },
    // What the API is asked for the messages around one that is not held: { at, before }.
    around: (sequence) => ({ at: sequence, before: Math.min(sequence + PAGE / 2, newest + 1) }),
    // Its answer, for show() to draw. A page that reaches what is held joins it; any other is held on its own, over a hole.
    reach(need, messages, previous) {
      const given = messages.filter((each) => each.sequence < need.before);
      if (!given.length) {
        return;
      }
      const low = previous ?? given[0].sequence;
      if (need.at >= lowest && need.at <= thinned && given.some((each) => each.sequence === need.at)) {
        // The filter let go of it.
        refill();
      }
      if (need.at < lowest && need.before >= lowest) {
        over(lowest, given, previous);
      } else if (need.at >= lowest && (!hole || need.at <= hole.after || need.at >= hole.before)) {
        // It would be held, so the room keeps it no longer.
      } else if (need.at >= lowest && low <= hole.after + 1) {
        entries.push(...again(entries.at(-1)?.n ?? 0, given.filter((each) => each.sequence > hole.after && each.sequence < hole.before && !known.has(each.id)), entries.at(-1)));
        hole = { ...hole, after: Math.min(need.before, hole.before) - 1, next: null };
        joined();
      } else {
        apart(need.before, given, previous);
      }
    },
    // Draws the part that holds the message; false when it is not held.
    show(id) {
      // One past the hole is over the end.
      if (hole && tail.some((each) => each.message?.id === id)) {
        jump();
        to = ahead(0, DRAWN_MOST);
      }
      const at = entries.findIndex((each) => each.message?.id === id);
      if (at >= 0 && (at < from || at >= to)) {
        from = back(at, STEP);
        to = Math.max(at + 1, ahead(from, DRAWN_MOST));
      }
      return at >= 0;
    },
    message: (id) => known.get(id) || asks.get(id)?.message || null,
    // The last sequence known of the room.
    newest: () => newest,
    size: () => entries.length + tail.length,
    // Whether the agents here and those the messages drawn name have more than one owner (#4551): who sent each, whom a direct one is to, and who
    // sent the one it says it answers.
    manyOwners(rows = this.rows()) {
      return manyOwners([...peers.keys(), ...rows.flatMap(({ entry, answers, of }) => [of?.from, ...[entry.message, ...answers].flatMap((each) => [each?.from, each?.to])])]);
    },
    // The surfaces, in order: { key, entry, answers, of }, answers the messages on it; of the message it answers when that one is on no
    // surface it could join, null when it is not known.
    rows() {
      const rows = [];
      const homes = new Map();
      for (const entry of entries.slice(from, to).filter(shown)) {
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
