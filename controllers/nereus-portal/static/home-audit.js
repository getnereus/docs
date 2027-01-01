// The Home's Audit card (#4854, home.js): the last changes of who may do what (a Role, a Binding), of a Mandate, and the last
// deletions (owner, 2027-01-01), read from the audit Reef's trail with the person's own rights.
//
// GET /v1/audit/trails/default/entries answers the lines after a sequence in their order, so a page asked from the start is the
// oldest one. The header X-Nereus-Trail-Sequence says the trail's last sequence: a first read takes it, then walks back from the
// end, a page at a time, until it has the changes it shows, and stops at PAGES pages or DAYS days. Stopped before, with fewer, it
// says since when it read. The reads after that ask only for the lines that came.
//
// A change is an event the audit's Queue gave the trail (ADR 0035), whose write was done: a request, a refusal, a write held or one
// that changed nothing is none, and so is a sign-out, which deletes a session and no object. What a Gate held stands from its
// approval, whose event names it (data.target). Only the Nereus API's own subject names a person; another's word is marked "?", as nereus audit
// list does. No text of an entry is trusted: it is cut, without what hides or reorders text, and the Home draws it as text.
import { shownOf } from "./logs.js";

const ENTRIES = "/v1/audit/trails/default/entries";
const SEQUENCE = "X-Nereus-Trail-Sequence";
export const MOST_CHANGES = 3;
export const LINES = 500;
export const PAGES = 4;
export const DAYS = 30;
// An answer of more bytes is not taken: the page is asked again as FEW lines, and passed over when even those are too many.
export const MOST_BYTES = 8 * 1024 * 1024;
const FEW = 50;
const TEXT_MOST = 80;
// Past any sequence: the answer holds no line, and its header the last one.
const PAST = Number.MAX_SAFE_INTEGER;
const CARRIED = /\.audit\.trail\.carried\.v\d+$/;
const TYPE = /\.([a-z0-9-]{1,63})\.([a-z0-9-]{1,63})\.([a-z0-9-]{1,63})\.v\d+$/;
const API_SUBJECTS = "queues.audit.~api.";
const DONE = ["written", "succeeded"];
const VERBS = { created: "created", configured: "changed", deleted: "deleted" };
const GRANTS = [["authorization", "role"], ["authorization", "binding"], ["core", "mandate"]];

const APPROVED = ["authorization", "approval", "approved"];
const SIGN_OUT = ["authentication", "session", "deleted"];

const isObject = (value) => Boolean(value) && typeof value === "object" && !Array.isArray(value);
const inside = (value) => (isObject(value) ? value : {});
const textOr = (value) => (typeof value === "string" ? value : "");
// A text to show, cut before a code point, never through one.
function told(value) {
  const text = shownOf(textOr(value).slice(0, TEXT_MOST * 8)).trim();
  return [...text].length > TEXT_MOST ? `${[...text].slice(0, TEXT_MOST - 1).join("")}…` : text;
}
function parsed(line) {
  try {
    const found = JSON.parse(line);
    return isObject(found) ? found : null;
  } catch {
    return null;
  }
}

// What an entry of the trail says changed, { key, kind, name, verb (created, changed, deleted, approved), at, actor: { form, id, issuer, machine, sure } }, or null for
// an entry the card does not show.
export function changeOf(entry) {
  const carrying = inside(entry && entry.data);
  const event = CARRIED.test(textOr(entry && entry.type)) && isObject(carrying.event) ? parsed(textOr(carrying.line)) : null;
  const [, reef, kind, verb] = TYPE.exec(textOr(event && event.type)) || [];
  const data = inside(event && event.data);
  const same = (one, other) => one.every((each, at) => each === other[at]);
  const target = inside(data.target);
  const given = same(APPROVED, [reef, kind, verb]) ? GRANTS.find(([of, which]) => target.reef === of && target.kind === `${which}s`) : null;
  const shown = Object.hasOwn(VERBS, verb || "") && !data.subresource && !same(SIGN_OUT, [reef, kind, verb]) && (verb === "deleted" || GRANTS.some((each) => same(each, [reef, kind])));
  const named = inside(data.named);
  const name = told(given ? target.name : textOr(named.path) || textOr(named.name) || textOr(data.name) || textOr(event && event.subject));
  // With no name there is no object to speak of.
  if (!(given || shown) || !DONE.includes(data.outcome) || !name) {
    return null;
  }
  const [, form, id] = /^([a-z]+):(.+)$/s.exec(textOr(event.actor)) || [null, "", ""];
  return {
    key: `${textOr(event.source)} ${textOr(event.id)}`, kind: given ? given[1] : kind, verb: given ? "approved" : VERBS[verb], at: textOr(event.time), name,
    actor: { form, id, issuer: textOr(inside(data.actor).issuer), machine: Boolean(inside(data.actor).machine), sure: textOr(carrying.event.subject).startsWith(API_SUBJECTS) },
  };
}

// The names of the persons, from the Users the reader may read: a subject is one person's only within its issuer.
export function peopleOf(users) {
  const found = new Map();
  for (const user of Array.isArray(users) ? users : []) {
    const name = textOr(inside(user && user.metadata).name);
    const { identities } = inside(user && user.spec);
    for (const each of name && Array.isArray(identities) ? identities.filter(isObject) : []) {
      found.set(`${textOr(each.issuer)} ${textOr(each.sub)}`, name);
    }
    if (name) {
      found.set(`machine ${name}`, name);
    }
  }
  return found;
}
// A Machine's act whose User's identity the API could not read carries the User's name (ADR 0035).
const nameOf = ({ id, issuer, machine }, people) => people.get(`${issuer} ${id}`) || (machine && people.get(`machine ${id}`)) || "";
export function whoOf(actor, people = new Map()) {
  const { form, id, sure } = actor;
  if (form !== "user") {
    return form ? `${told(`${form}:${id}`)}${sure ? "" : "?"}` : "";
  }
  return (sure && told(nameOf(actor, people))) || `user:${told(id).slice(0, 8)}${sure ? "" : "?"}`;
}
// Whether the Users may name somebody who has no name yet.
export const nameless = (changes, people) => changes.some(({ actor }) => actor.form === "user" && actor.sure && !nameOf(actor, people));

// A body's text, or null for one of more bytes than most, whose rest is not taken.
async function textWithin(response, most) {
  const reader = response.body && response.body.getReader ? response.body.getReader() : null;
  if (!reader) {
    const text = await response.text();
    return text.length > most ? null : text;
  }
  const decoder = new TextDecoder();
  let text = "";
  for (let size = 0; ;) {
    const { done, value } = await reader.read();
    if (done) {
      return text + decoder.decode();
    }
    size += value.length;
    if (size > most) {
      reader.cancel().catch(() => {});
      return null;
    }
    text += decoder.decode(value, { stream: true });
  }
}

// The reader of the trail. get(path) is the session's; wait, the ms one whole read may take. read() answers { ok: true, items,
// since, unread }: since, a time in ms, when the read stopped with fewer changes than it shows and before the trail's start (0 when
// no line says a time), else null; unread, whether an entry that may be one of the last changes could not be read. Such an entry is
// passed over, so it holds neither the next ones nor the card. A failure is as onboard.js's asked gives it, { ok: false, status, code }.
export function trailReader({ get, wait = 10_000, now = Date.now }) {
  // What the last read left: at, the last sequence passed; its changes; unread, the highest sequence nobody could read; and since.
  let held = null;
  // A read that forget() overtook keeps nothing.
  let turn = 0;

  async function ask(after, limit) {
    const response = await get(`${ENTRIES}?after=${after}&limit=${limit}`);
    if (!response.ok) {
      const error = inside(inside(await response.json().catch(() => null)).error);
      return { ok: false, status: response.status, code: textOr(error.code), message: textOr(error.message) || null };
    }
    const said = response.headers.get(SEQUENCE) || "";
    const last = /^\d+$/.test(said) ? Number(said) : NaN;
    if (!Number.isSafeInteger(last)) {
      return { ok: false };
    }
    const text = await textWithin(response, MOST_BYTES);
    if (text === null) {
      return { ok: false, large: true };
    }
    // The sequences have no gap, so a line nobody can read has the one after the line before it.
    let [at, unread] = [after, 0];
    const lines = text.split("\n").filter(Boolean);
    const entries = lines.flatMap((line) => {
      const entry = parsed(line);
      const whole = entry && Number.isSafeInteger(entry.sequence) && entry.sequence > at;
      at = whole ? entry.sequence : at + 1;
      unread = whole ? unread : at;
      return whole ? [entry] : [];
    });
    return { ok: true, last, at, unread, entries, ended: lines.length < limit || at >= last };
  }
  async function page(after, limit, until) {
    let timer = null;
    const late = new Promise((done) => {
      timer = setTimeout(() => done({ ok: false, late: true }), Math.max(0, until - now()));
    });
    try {
      return await Promise.race([ask(after, limit), late]);
    } catch {
      return { ok: false };
    } finally {
      clearTimeout(timer);
    }
  }
  const newest = (entries) => entries.flatMap((entry) => {
    const change = changeOf(entry);
    return change ? [{ ...change, sequence: entry.sequence }] : [];
  }).reverse();
  const answered = ({ items, since, unread }) => {
    const whole = items.length >= MOST_CHANGES;
    return { ok: true, items, since: whole ? null : since, unread: unread > (whole ? items.at(-1).sequence : 0) };
  };

  // The lines that came after the position held, a page at a time. Gives { failed } for a read that failed, what it passed kept, and
  // {} once at the end; or { lost } when more came than it reads, or it is another trail: then only the end says what is last.
  async function goOn(until, keep) {
    let mine = held;
    for (let asked = 0, size = LINES; asked < PAGES; asked += 1) {
      const more = await page(mine.at, size, until);
      if (more.large && size > FEW) {
        size = FEW;
        continue;
      }
      if (!more.ok && !more.large) {
        return { failed: more };
      }
      if (more.ok && (more.last < mine.at || more.last - mine.at > PAGES * LINES)) {
        break;
      }
      const passed = more.ok ? more : { at: mine.at + size, unread: mine.at + size, entries: [] };
      mine = { ...mine, at: passed.at, items: [...newest(passed.entries), ...mine.items].slice(0, MOST_CHANGES), unread: Math.max(mine.unread, passed.unread) };
      keep(mine);
      if (passed.ended) {
        return { mine };
      }
    }
    keep(null);
    return { lost: true };
  }

  async function walk(until, keep) {
    const end = await page(PAST, 1, until);
    if (!end.ok) {
      return end;
    }
    let [items, since, unread, some, broken, size] = [[], 0, 0, false, false, LINES];
    // The highest sequence not read yet.
    let top = end.last;
    for (let asked = 0; asked < PAGES && top > 0 && items.length < MOST_CHANGES && !(since && now() - since > DAYS * 86_400_000); asked += 1) {
      const from = Math.max(0, top - size);
      const found = await page(from, size, until);
      if (found.large && size > FEW) {
        size = FEW;
        continue;
      }
      if (!found.ok && !found.large) {
        if (!some) {
          return found;
        }
        // What was read stands, and the next read starts over.
        broken = true;
        break;
      }
      some = true;
      const edge = top;
      const entries = found.ok ? found.entries.filter(({ sequence }) => sequence <= edge) : [];
      items = [...items, ...newest(entries)].slice(0, MOST_CHANGES);
      unread = Math.max(unread, found.ok ? Math.min(found.unread, edge) : edge);
      since = entries.map(({ time }) => Date.parse(time)).find(Number.isFinite) || since;
      top = from;
    }
    const got = { at: end.last, items, unread, since: top > 0 ? since : null };
    keep(broken ? null : got);
    return answered(got);
  }

  async function read() {
    const [until, mine] = [now() + wait, turn];
    const keep = (next) => {
      if (mine === turn) {
        held = next;
      }
    };
    const on = held ? await goOn(until, keep) : { lost: true };
    return on.lost ? walk(until, keep) : on.failed || answered(on.mine);
  }
  return { read, forget: () => { held = null; turn += 1; } };
}
