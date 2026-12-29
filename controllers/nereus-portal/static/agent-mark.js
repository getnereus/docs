// The NDS agent's mark (#4480, nds/components/agent-mark): who spoke, the same on every screen. An agent is a rounded
// square with the first two letters of its name in a hue, which a room gives each of its agents (roomHues, #4703), a person is a circle, Triton
// wears the hexagon, and a program (#4627) a gear. The name always stands beside the mark (agentName), so the colour alone never says who it is, and
// the mark itself is hidden from a screen reader. The hues are tokens of each theme (--nereus-agent-1 to -12).
import { icon } from "./icons.js";

export const HUES = 12;

// A name as the marks read it: trimmed, in one Unicode form; "" for what is no name.
const clean = (ref) => (typeof ref === "string" ? ref.trim().normalize("NFC") : "");
const agentOf = (ref) => ref.slice(ref.indexOf("/") + 1);
// The owner of <owner>/<agent>; "" for a person, Triton and a missing name.
export const ownerOf = (ref) => clean(ref).slice(0, Math.max(0, clean(ref).indexOf("/")));

// The name a mark stands for: the agent's of <owner>/<agent>, a person's, or Triton; "" when there is none. `kind` is
// "agent", "person", "program" or "triton": the caller says it, never the name, which anyone may choose.
export function nameOf(ref, kind = "agent") {
  if (kind === "triton") {
    return "Triton";
  }
  return kind === "agent" ? agentOf(clean(ref)) : clean(ref);
}

// A name's own hue, 1 to 12, from the name alone in lower case (FNV-1a, 32 bits): changing it changes every agent's colour. It is what an agent
// wears where there is no room, or while the room's Peers were not read.
export function hueOf(ref) {
  const name = clean(ref).toLowerCase();
  let hash = 0x811c9dc5;
  for (let at = 0; at < name.length; at += 1) {
    hash = Math.imul(hash ^ name.charCodeAt(at), 0x01000193);
  }
  return ((hash >>> 0) % HUES) + 1;
}

// How far apart the fills of two hues are, in tenths of OKLab x100, in the theme where they are nearer: GAPS[one - 1][other - 1] for one over
// other. test_agent_mark.mjs reads it again from the themes' tokens.
export const GAPS = [
  [],
  [404],
  [88, 404],
  [418, 114, 404],
  [141, 427, 91, 403],
  [425, 181, 422, 100, 401],
  [163, 442, 122, 425, 87, 403],
  [430, 219, 446, 181, 424, 97, 405],
  [104, 435, 158, 432, 137, 414, 87, 405],
  [424, 215, 446, 238, 453, 191, 424, 117, 404],
  [87, 428, 153, 448, 199, 440, 143, 425, 88, 405],
  [406, 124, 429, 206, 457, 220, 442, 200, 426, 126, 405],
];
const gapOf = (one, other) => (one === other ? 0 : GAPS[Math.max(one, other) - 1][Math.min(one, other) - 1]);
// Two hues nearer than this look alike.
const ALIKE = 120;

// The hue of one more agent, beside those worn: its name's, unless one worn is it or looks like it; then the free one farthest from them. With
// none free, the ones worn the least are free again, and those worn more are what it keeps away from.
function nextHue(own, worn) {
  const all = Array.from({ length: HUES }, (_, at) => at + 1);
  const times = (hue) => worn.filter((each) => each === hue).length;
  const least = Math.min(...all.map(times));
  const [free, taken] = [all.filter((hue) => times(hue) === least), all.filter((hue) => times(hue) > least)];
  const apart = (hue) => Math.min(...taken.map((each) => gapOf(hue, each)));
  return free.includes(own) && apart(own) >= ALIKE ? own : free.reduce((best, hue) => (apart(hue) > apart(best) ? hue : best));
}

const keyOf = (ref) => clean(ref).toLowerCase();
const before = (one, other) => (one < other ? -1 : one > other ? 1 : 0);
// The hue each agent of a room wears (#4703), by its Peer, { ref, created, name }: the oldest keeps the hue of its name, and one that comes changes
// nobody's. `worn` is what an earlier call answered: who is in it keeps its hue though an older Peer is gone. hueIn reads the answer.
export function roomHues(peers, worn = new Map()) {
  const hues = new Map(worn);
  const inUse = peers.map(({ ref }) => hues.get(keyOf(ref))).filter(Boolean);
  // One with no time of its own comes last.
  const byAge = (one, other) => before(one.created || "~", other.created || "~") || before(one.name || "", other.name || "");
  for (const { ref } of [...peers].sort(byAge)) {
    if (!hues.has(keyOf(ref))) {
      hues.set(keyOf(ref), nextHue(hueOf(ref), inUse));
      inUse.push(hues.get(keyOf(ref)));
    }
  }
  return hues;
}
// An agent's hue in a room; its name's for one the room has no Peer of.
export const hueIn = (hues, ref) => hues.get(keyOf(ref)) || hueOf(ref);

// Whose mark each agent's is, for its hue to change in place.
const marked = new WeakMap();
// Gives every agent's mark under `root` the hue that hue(ref) says now.
export function paintHues(root, hue) {
  for (const mark of root.querySelectorAll(".nk-agent-mark[data-hue]")) {
    mark.dataset.hue = String(hue(marked.get(mark)));
  }
}

// The mark of `ref`: "<owner>/<agent>", or a person's name with `kind` "person"; with `kind` "triton" it is the hexagon, and with
// "program" the gear, whatever its name and its login.
// `size` is "small" (24 px), "large" (56 px), "pair" (20 px, agentPair's) or none (32 px). With no name it is the neutral mark. `hue` answers the
// hue of a ref: a room's own (hueIn), else its name's.
export function agentMark(doc, ref, { kind = "agent", size = "", hue = hueOf } = {}) {
  const mark = doc.createElement("span");
  mark.className = "nk-agent-mark";
  mark.setAttribute("aria-hidden", "true");
  if (size) {
    mark.dataset.size = size;
  }
  if (kind === "triton") {
    mark.dataset.who = "triton";
    mark.append(icon(doc, "hexagon"));
    return mark;
  }
  if (kind === "program") {
    mark.dataset.who = "program";
    mark.append(icon(doc, "settings"));
    return mark;
  }
  const name = nameOf(ref, kind);
  if (!name) {
    mark.dataset.who = "unknown";
    mark.textContent = "?";
    return mark;
  }
  if (kind === "agent") {
    marked.set(mark, ref);
    mark.dataset.hue = String(hue(ref));
  } else {
    mark.dataset.who = "person";
  }
  mark.textContent = [...name].slice(0, 2).join("");
  return mark;
}

// The marks of who wrote a direct message and of whom it is to (#4672): one size, one over the other's corner, in the place of one mark of
// 32 px. Each side is { ref, kind }; `hue` as agentMark's.
export function agentPair(doc, from, to, { hue = hueOf } = {}) {
  const pair = doc.createElement("span");
  pair.className = "nk-agent-pair";
  pair.setAttribute("aria-hidden", "true");
  pair.append(...[from, to].map(({ ref, kind }) => agentMark(doc, ref, { kind, size: "pair", hue })));
  return pair;
}

// Whether the agents among `refs` have more than one owner (#4551): only then does a name in a list of theirs need its owner beside
// it. A person, Triton and a missing name have none.
export const manyOwners = (refs) => new Set(refs.map(ownerOf).filter(Boolean)).size > 1;

// The name that stands beside the mark: the agent's in bold, then its owner's, quieter, unless `owner` is false (manyOwners);
// empty when there is none. A program's (`app`, the name it gave itself) is always followed by `ref`, whose login it ran with; one
// that gave none is that login alone.
export function agentName(doc, ref, { kind = "agent", owner = true, app = "" } = {}) {
  const box = doc.createDocumentFragment();
  const put = (className, text) => {
    if (text) {
      const node = doc.createElement("span");
      node.className = className;
      node.textContent = text;
      box.append(node);
    }
  };
  if (kind === "program" && app) {
    put("nk-agent-name", app);
    put("nk-agent-owner", clean(ref));
    return box;
  }
  const name = nameOf(ref, kind);
  put("nk-agent-name", name);
  if (kind === "agent" && name && owner) {
    put("nk-agent-owner", ownerOf(ref));
  }
  return box;
}
