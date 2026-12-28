// The NDS agent's mark (#4480, nds/components/agent-mark): who spoke, the same on every screen. An agent is a rounded
// square with the first two letters of its name in a hue taken from <owner>/<agent>, a person is a circle, Triton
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

// A name's hue, 1 to 12, from the name alone in lower case (FNV-1a, 32 bits): changing it changes every agent's colour.
export function hueOf(ref) {
  const name = clean(ref).toLowerCase();
  let hash = 0x811c9dc5;
  for (let at = 0; at < name.length; at += 1) {
    hash = Math.imul(hash ^ name.charCodeAt(at), 0x01000193);
  }
  return ((hash >>> 0) % HUES) + 1;
}

// The mark of `ref`: "<owner>/<agent>", or a person's name with `kind` "person"; with `kind` "triton" it is the hexagon, and with
// "program" the gear, whatever its name and its login.
// `size` is "small" (24 px), "large" (56 px), "pair" (20 px, agentPair's) or none (32 px). With no name it is the neutral mark.
export function agentMark(doc, ref, { kind = "agent", size = "" } = {}) {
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
    mark.dataset.hue = String(hueOf(ref));
  } else {
    mark.dataset.who = "person";
  }
  mark.textContent = [...name].slice(0, 2).join("");
  return mark;
}

// The marks of who wrote a direct message and of whom it is to (#4672): one size, one over the other's corner, in the place of one mark of
// 32 px. Each side is { ref, kind }.
export function agentPair(doc, from, to) {
  const pair = doc.createElement("span");
  pair.className = "nk-agent-pair";
  pair.setAttribute("aria-hidden", "true");
  pair.append(...[from, to].map(({ ref, kind }) => agentMark(doc, ref, { kind, size: "pair" })));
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
