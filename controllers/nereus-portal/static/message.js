// The NDS message (#4480, nds/components/message): one message of a room, or an ask with its answers, on a surface of its own.
// The piece draws what it is given and says what was touched; it reads nothing and posts nothing. Every name and every text
// comes from outside, so each is only ever a text node: no markup, and no link that opens by itself.
import { agentMark, agentName, nameOf, ownerOf } from "./agent-mark.js";
import { icon } from "./icons.js";
import { stateChip } from "./state.js";

// A message's kinds, in English in every language (owner, 2026-12-26).
export const KINDS = { claim: "Claim", ask: "Ask", ok: "OK", wait: "Wait", note: "Note", release: "Release", decided: "Decided" };

// The channel a message came by, as its sender declared it (#4627): a short name, the same in every language.
const CHANNELS = { cli: "CLI", mcp: "MCP", api: "API" };

export const WORDS = {
  en: {
    open: "Open", details: (who) => `Details of ${who}`, nobody: "No name", fresh: "New", more: "Show more", less: "Show less",
    automation: "Automation", direct: "Direct to", room: "To the whole room", answers: "Answers", answersTo: "Answers", came: "came", left: "left",
    holds: "Holds", gives: "Gives back", issue: "the issue", forIssue: "for", minutes: (count) => `${count} min`,
    held: "Holding", givenBack: (when) => `Given back ${when}`.trim(), ended: (when) => `Ended ${when}`.trim(),
    ask: { open: "Waits for an answer", answered: "Answered, not decided", decided: "Decided", "decided-open": "Decided, still open" },
  },
  "pt-BR": {
    open: "Abrir", details: (who) => `Detalhes de ${who}`, nobody: "Sem nome", fresh: "Nova", more: "Mostrar mais", less: "Mostrar menos",
    automation: "Automação", direct: "Direta para", room: "Para a sala toda", answers: "Respostas", answersTo: "Responde a", came: "chegou", left: "saiu",
    holds: "Segura", gives: "Devolve", issue: "a issue", forIssue: "para", minutes: (count) => `${count} min`,
    held: "Segurando", givenBack: (when) => `Devolvido ${when}`.trim(), ended: (when) => `Terminou ${when}`.trim(),
    ask: { open: "Espera resposta", answered: "Respondido, falta decidir", decided: "Decidido", "decided-open": "Decidido, ainda aberto" },
  },
};
// A key of a table, never what every object has ("constructor"): a state, a kind and a language come from outside.
const own = (table, key) => (Object.hasOwn(table, key) ? table[key] : "");
const wordsOf = (lang) => own(WORDS, lang) || WORDS.en;

// Who sees a direct message, by who sent it: an agent, a person with no agent, or Triton, whose decision goes to the asker alone, an agent or a person.
const SEEN = {
  en: { agent: ["the two agents", "their owners"], person: ["who sent it", "the agent", "its owner"], triton: ["the agent", "its owner"], asker: ["the person it is to"], admins: "the administrators",
    say: (all) => `Only ${all.join(", ").replace(/, ([^,]*)$/, " and $1")} ${all.length > 1 ? "see" : "sees"} it.` },
  "pt-BR": { agent: ["os dois agentes", "os donos deles"], person: ["quem a enviou", "o agente", "o dono dele"], triton: ["o agente", "o dono dele"], asker: ["a pessoa a quem foi enviada"], admins: "os administradores",
    say: (all) => `Só ${all.join(", ").replace(/, ([^,]*)$/, " e $1")} a ${all.length > 1 ? "veem" : "vê"}.` },
};
// The installation's owner, a name nobody else may have: every administrator's agents are filed under it, and so is what an administrator posts with
// no agent (owner_of, api/rooms_routes.py), and whoever has the owner's name of a side is given the message (visible, controllers/triton/rooms.py).
const RESERVED = "nereus";
export function seenBy({ from, who = "agent", to }, lang) {
  const words = own(SEEN, lang) || SEEN.en;
  const all = words[ownerOf(to) ? who : "asker"];
  return words.say([from, to].some((ref) => textOf(ref).split("/")[0] === RESERVED) ? [...all, words.admins] : all);
}

// Who wrote a message, by what its sender declared of itself (#4627), never proven: a program that gave its name (`app`), or gave none
// (`unattended`, which an agent's message never is), stands before the login the room checked. `what` says it is a program, `line` that and
// the channel; both are "" for a message that declares nothing, and for Triton's own.
export function writerOf({ from, who = "agent", via, app, unattended }, lang) {
  const declared = (value) => (who !== "triton" && typeof value === "string" ? value.trim() : "");
  const program = declared(app);
  const channel = own(CHANNELS, declared(via)) || declared(via);
  const kind = program || (who === "person" && unattended === true) ? "program" : who;
  const what = kind === "program" ? wordsOf(lang).automation : "";
  return { kind, app: program, login: program ? textOf(from) : "", name: program || nameOf(from, who), what, line: [what, channel].filter(Boolean).join(" · ") };
}

// What each surface was drawn with, for what changes in place later; and what names the sender of each message again.
const drawn = new WeakMap();
const naming = new WeakMap();

const piece = (doc, tag, className, text = "") => {
  const node = doc.createElement(tag);
  node.className = className;
  if (text) {
    node.textContent = text;
  }
  return node;
};
const button = (doc, className, text = "") => {
  const node = piece(doc, "button", className, text);
  node.type = "button";
  return node;
};
// A name or a text from outside in a line of words: whatever direction it turns to ends with it.
const apart = (doc, text) => piece(doc, "bdi", "", text);
const textOf = (value) => (value === undefined || value === null ? "" : String(value));

// The time as the reader's clock says it, with the same moment in ISO for a machine.
function timeOf(doc, when, at) {
  const time = piece(doc, "time", "nk-message-time", textOf(when));
  if (at) {
    time.dateTime = textOf(at);
  }
  return time;
}

// The owner of the agent `ref` after its name in a line of words, once: only where the agents have more than one.
function sayOwner(name, ref) {
  if (ownerOf(ref) && !name.parentNode.querySelector(".nk-agent-owner")) {
    name.after(" ", piece(name.ownerDocument, "bdi", "nk-agent-owner", ownerOf(ref)));
  }
}

const ownOf = (surface) => surface.querySelector(".nk-message");

// A line of facts under the head: an icon, then words that wrap as a sentence does.
function noteLine(doc, glyph, ...children) {
  const line = piece(doc, "p", "nk-message-note");
  if (glyph) {
    const lead = icon(doc, glyph);
    lead.setAttribute("aria-hidden", "true");
    line.append(lead);
  }
  const said = piece(doc, "span", "nk-message-said");
  children.filter(Boolean).forEach((child, at) => said.append(...(at ? [" "] : []), child));
  line.append(said);
  return line;
}

// What a claim holds, or a release gives back; null when it names nothing.
function holding(doc, data, words) {
  const claim = data.kind === "claim";
  const names = (data.resources || []).map(textOf).filter(Boolean);
  const issue = textOf(data.issue);
  if (!names.length && !issue) {
    return null;
  }
  const what = piece(doc, "b", "nk-message-what");
  names.forEach((name, at) => what.append(...(at ? [", "] : []), apart(doc, name)));
  const more = piece(doc, "span", "");
  if (issue) {
    (names.length ? more : what).append(`${names.length ? words.forIssue : words.issue} `, apart(doc, `#${issue}`));
  }
  if (claim && data.minutes) {
    more.append(`${more.firstChild ? ", " : ""}${words.minutes(data.minutes)}`);
  }
  return noteLine(doc, claim ? "lock" : "check", claim ? words.holds : words.gives, what, more.firstChild ? more : null, claim ? piece(doc, "span", "nk-state-chip") : null);
}

const claimWord = (words, state, when) => own({ held: words.held, "given-back": words.givenBack(textOf(when)), ended: words.ended(textOf(when)) }, state);

// The chip hides itself with no word (a state nobody knows), and comes back with the next one.
function drawChip(chip, state, word) {
  chip.hidden = false;
  stateChip(chip.ownerDocument, state, word, chip);
}

// What a surface's edge says of its own message, kept on the surface too: a rule that looked inside it (:has) would look at
// every message of the list at each change.
function mirror(surface) {
  const node = ownOf(surface);
  for (const name of ["data-ask", "data-new"]) {
    if (node.hasAttribute(name)) {
      surface.setAttribute(name, node.getAttribute(name));
    } else {
      surface.removeAttribute(name);
    }
  }
}

function drawAsk(node, state, words) {
  node.dataset.ask = state;
  drawChip(node.querySelector(".nk-message-state .nk-state-chip"), `ask-${state}`, own(words.ask, state));
}

function drawClaim(node, state, when, words) {
  const chip = node.querySelector(".nk-message-note .nk-state-chip");
  if (chip) {
    drawChip(chip, `claim-${state}`, claimWord(words, state, when));
  }
}

// ---- Show more: a text is cut at seven lines, and only one that has more wears the button.
function setWhole(text, whole) {
  const more = text.nextElementSibling;
  text.toggleAttribute("data-cut", !whole);
  more.setAttribute("aria-expanded", String(whole));
  more.textContent = whole ? more.dataset.less : more.dataset.more;
}

function fitTexts(texts) {
  const seen = [...texts].filter((text) => text.isConnected && text.clientWidth > 0);
  // Every text is cut, then every one is read, then every one is written: one layout for all of them.
  const whole = seen.filter((text) => !text.hasAttribute("data-cut"));
  whole.forEach((text) => text.setAttribute("data-cut", ""));
  const fits = seen.map((text) => text.scrollHeight <= text.clientHeight + 1);
  whole.forEach((text) => text.removeAttribute("data-cut"));
  seen.forEach((text, at) => {
    const more = text.nextElementSibling;
    if (more.hidden === fits[at]) {
      return;
    }
    const root = text.getRootNode();
    if (fits[at] && root.activeElement === more) {
      // The button leaves with the focus on it: the message's own button takes it.
      const head = text.closest(".nk-message").querySelector("button.nk-message-head");
      if (head) {
        head.focus({ preventScroll: true });
      }
    }
    more.hidden = fits[at];
  });
}

const textsIn = (node) => (node.nodeType !== 1 ? [] : node.matches(".nk-message-text") ? [node] : [...node.querySelectorAll(".nk-message-text")]);

// Fits every text under `root` now: for a caller that reads the list's height right after it adds a message.
export const fitMessages = (root) => fitTexts(textsIn(root));

// Fits the texts under `root` now and whenever one's size or words change, or a message comes; answers the function that
// stops it. Only what changed is measured. A size is answered in the next frame, never inside the observer's own turn,
// and the fit writes no text and never the size it reads, so it settles.
export function watchMessages(root) {
  const view = root.ownerDocument.defaultView;
  const waits = new Set();
  let frame = 0;
  const sizes = new view.ResizeObserver((entries) => {
    entries.forEach((entry) => waits.add(entry.target));
    frame = frame || view.requestAnimationFrame(() => {
      frame = 0;
      const texts = [...waits];
      waits.clear();
      fitTexts(texts);
    });
  });
  const words = new view.MutationObserver((changes) => {
    const changed = new Set();
    for (const { target, addedNodes, removedNodes } of changes) {
      const text = (target.nodeType === 1 ? target : target.parentElement)?.closest(".nk-message-text");
      if (text) {
        changed.add(text);
      } else {
        [...removedNodes].flatMap(textsIn).filter((each) => !root.contains(each)).forEach((each) => sizes.unobserve(each));
        [...addedNodes].flatMap(textsIn).filter((each) => root.contains(each)).forEach((each) => {
          sizes.observe(each);
          changed.add(each);
        });
      }
    }
    fitTexts(changed);
  });
  words.observe(root, { childList: true, characterData: true, subtree: true });
  textsIn(root).forEach((text) => sizes.observe(text));
  fitMessages(root);
  return () => {
    sizes.disconnect();
    words.disconnect();
    view.cancelAnimationFrame(frame);
  };
}

// ---- One message: the mark, who, the kind and when, then what it holds, its text and its state.
function one(doc, data, options, reply) {
  const words = wordsOf(options.lang);
  const { kind: who, app, line: source } = writerOf(data, options.lang);
  const kind = textOf(data.kind);
  const kindWord = own(KINDS, kind) || kind;
  const node = piece(doc, "div", "nk-message");
  node.dataset.id = textOf(data.id);
  node.dataset.kind = kind;
  const face = piece(doc, "span", "nk-message-face");
  const mark = agentMark(doc, data.from, { kind: who, size: reply ? "small" : "" });
  const go = options.details && who === "agent" && nameOf(data.from, who) ? button(doc, "nk-message-agent") : null;
  if (go) {
    go.append(mark, piece(doc, "span", "nk-said"));
    go.addEventListener("click", () => options.details(data.from, go));
    face.append(go);
  } else {
    face.append(mark);
  }

  const head = options.open ? button(doc, "nk-message-head") : piece(doc, "div", "nk-message-head");
  const time = timeOf(doc, data.when, data.at);
  head.append(piece(doc, "span", "nk-message-kind", kindWord), piece(doc, "span", "nk-message-new", words.fresh), time, ...(source ? [piece(doc, "span", "nk-message-via", source)] : []), ...(options.open ? [piece(doc, "span", "nk-said", words.open)] : []));
  head.toggleAttribute("data-via", Boolean(source));
  node.append(face, head);
  // The other names of its lines, each with who it is.
  const others = [];
  // The owner is said, to the eye and to a screen reader alike, only where two owners may each have an agent of one name (#4551).
  const name = (owner) => {
    others.filter(() => owner).forEach(([each, ref]) => sayOwner(each, ref));
    const named = agentName(doc, data.from, { kind: who, owner, app });
    const said = [...named.children].map((each) => each.textContent).join(", ") || words.nobody;
    if (!named.firstChild) {
      named.append(piece(doc, "span", "nk-agent-name", words.nobody));
    }
    head.querySelectorAll(".nk-agent-name, .nk-agent-owner").forEach((each) => each.remove());
    head.prepend(named);
    if (go) {
      go.querySelector(".nk-said").textContent = words.details(said);
    }
  };

  if (data.answers && !reply) {
    const { from, text = "" } = data.answers;
    const ref = piece(doc, "p", "nk-message-ref", `${words.answersTo} `);
    const writer = writerOf(data.answers, options.lang);
    const whom = apart(doc, writer.name || words.nobody);
    others.push([whom, writer.kind === "agent" ? from : ""]);
    // A program's name alone may read as somebody else's login: whom it ran as follows it.
    ref.append(whom, ...(writer.login ? [", ", apart(doc, writer.login)] : []), ...(writer.what ? [` (${writer.what})`] : []), ...(text ? [": ", apart(doc, textOf(text))] : []));
    node.append(ref);
  }
  if (data.to) {
    node.dataset.direct = "";
    const to = piece(doc, "b", "nk-message-what", `${words.direct} `);
    const whom = apart(doc, nameOf(data.to, data.toWho || "agent"));
    others.push([whom, data.to]);
    to.append(whom);
    const line = noteLine(doc, "lock", to);
    // Who sees it is the lock's to say, once: on every message it would only repeat.
    const lock = piece(doc, "span", "nk-message-lock");
    lock.setAttribute("role", "img");
    lock.title = seenBy(data, options.lang);
    lock.setAttribute("aria-label", lock.title);
    lock.append(line.firstChild);
    line.prepend(lock);
    node.append(line);
  }
  name(options.owners !== false);
  naming.set(node, name);
  if (kind === "claim" || kind === "release") {
    const line = holding(doc, data, words);
    if (line) {
      node.append(line);
      if (kind === "claim") {
        const { state = "held", when = "" } = data.claim || {};
        drawClaim(node, state, when, words);
      }
    }
  }

  const text = piece(doc, "p", "nk-message-text", textOf(data.text));
  text.dir = "auto";
  const more = button(doc, "nk-message-more");
  more.dataset.more = words.more;
  more.dataset.less = words.less;
  more.hidden = true;
  more.addEventListener("click", () => {
    const whole = text.hasAttribute("data-cut");
    text.removeAttribute("data-by-search");
    setWhole(text, whole);
    if (!whole) {
      // The text above the button left: the button stays where the reader is.
      more.scrollIntoView({ block: "nearest" });
    }
    if (options.onWhole) {
      options.onWhole(data.id, whole);
    }
  });
  node.append(text, more);
  setWhole(text, Boolean(data.whole));

  if (kind === "ask") {
    const line = noteLine(doc, "", piece(doc, "span", "nk-state-chip"), data.to ? "" : words.room);
    line.classList.add("nk-message-state");
    node.append(line);
    drawAsk(node, data.ask || "open", words);
  }

  if (options.open) {
    head.addEventListener("click", () => options.open(data.id, head));
    node.dataset.opens = "";
    // The whole surface opens the message, but a touch on a control inside it, or one that selected text.
    node.addEventListener("click", (event) => {
      const root = node.getRootNode();
      const selected = root.getSelection ? root.getSelection() : doc.defaultView.getSelection();
      if (!event.target.closest("button") && !String(selected || "")) {
        options.open(data.id, head);
      }
    });
  }
  return node;
}

// The list the messages stand in, named for a screen reader. It is no live region: what came is said by live-list.js's news.
export function messageList(doc, label) {
  const list = piece(doc, "ol", "nk-messages");
  list.setAttribute("role", "list");
  list.setAttribute("aria-label", label);
  return list;
}

// One message on its surface, an <li> for messageList's list:
//   id, text, when (its time as the reader's clock says it), at (the same, ISO)
//   from, who     "<owner>/<agent>", or a name with who "person" or "triton": the caller says it, never the name
//   via, app, unattended   what its sender declared of itself, each left out when it did not (writerOf)
//   kind          one of KINDS; another is shown as it came
//   to, toWho     who a direct message is for
//   resources, issue, minutes, claim   what a claim holds or a release gives back, and claim's { state: held, given-back or ended, when }
//   ask           an ask's state: open, answered, decided or decided-open
//   answers       { from, who, text }, and app and unattended, of the message it answers, when that one is not on the same surface
//   whole         its text is drawn whole
// Options: `replies`, the answers of an ask, on its surface; open(id, anchor), a message was touched; details(ref, anchor),
// an agent's mark was; onWhole(id, whole), Show more or Show less; `owners` false, every agent of the room has one owner
// (agent-mark.js's manyOwners), so no name says it until showOwners.
export function message(doc, data, options = {}) {
  const surface = piece(doc, "li", "nk-message-surface");
  drawn.set(surface, options);
  surface.append(one(doc, data, options, false));
  mirror(surface);
  (options.replies || []).forEach((reply) => answer(surface, reply));
  return surface;
}

// A second owner came: each name on the surface, or on the line of who came or left, gains its owner's in place, and so does each answer after it.
export function showOwners(surface) {
  const options = drawn.get(surface);
  if (options?.owners === false) {
    drawn.set(surface, { ...options, owners: true });
    [surface, ...surface.querySelectorAll(".nk-message")].forEach((node) => naming.get(node)?.(true));
  }
}

// Puts one more answer under the message of `surface`, and answers its node.
export function answer(surface, data) {
  const doc = surface.ownerDocument;
  const options = drawn.get(surface) || {};
  let list = surface.querySelector(".nk-message-answers");
  if (!list) {
    list = piece(doc, "ol", "nk-message-answers");
    list.setAttribute("role", "list");
    list.setAttribute("aria-label", wordsOf(options.lang).answers);
    surface.append(list);
  }
  const row = piece(doc, "li", "nk-message-answer");
  row.append(one(doc, data, options, true));
  list.append(row);
  return row;
}

// An agent that came or left (`state` "came" or "left"), in the list among the messages: an event of the room, no message, so
// no surface and nothing to touch. arrive and settle take it as they take a message.
export function presence(doc, { id, from, state, when, at }, { lang, owners = true } = {}) {
  const words = wordsOf(lang);
  const line = piece(doc, "li", "nk-message-event");
  line.dataset.id = textOf(id);
  const said = piece(doc, "span", "nk-message-said");
  const name = piece(doc, "b", "nk-message-what");
  const whom = apart(doc, nameOf(from) || words.nobody);
  name.append(whom);
  if (owners) {
    sayOwner(whom, from);
  }
  drawn.set(line, { owners });
  naming.set(line, () => sayOwner(whom, from));
  said.append(name, ` ${state === "left" ? words.left : words.came}`);
  line.append(agentMark(doc, from, { size: "small" }), said, piece(doc, "span", "nk-message-new", words.fresh), timeOf(doc, when, at));
  return line;
}

// The state of the ask, or of the claim, of `surface`, changed in place: the focus and what is open stay.
export function setAsk(surface, state) {
  drawAsk(ownOf(surface), state, wordsOf((drawn.get(surface) || {}).lang));
  mirror(surface);
}
export const setClaim = (surface, state, when = "") => drawClaim(ownOf(surface), state, when, wordsOf((drawn.get(surface) || {}).lang));

function setNew(node, on) {
  const message = ownOf(node);
  (message || node).toggleAttribute("data-new", on);
  if (message) {
    mirror(node);
  }
}

// A message, or an answer, that has just come in: it rises once, or with `burst` (many at once) fades in, and shows it is
// new until settle. With reduced motion nothing plays, and the word New says it.
export function arrive(node, { burst = false } = {}) {
  setNew(node, true);
  if (node.ownerDocument.defaultView.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }
  node.dataset.arrive = burst ? "burst" : "rise";
  const end = (event) => {
    if (event.target === node) {
      node.removeAttribute("data-arrive");
      node.removeEventListener("animationend", end);
      node.removeEventListener("animationcancel", end);
    }
  };
  node.addEventListener("animationend", end);
  node.addEventListener("animationcancel", end);
}
export const settle = (node) => setNew(node, false);

// A text with no case and no accents, letter by letter as the API's search reads it (controllers/triton/pages.py): Python's casefold, which is
// both cases one after the other ("ß" is "ss", each sigma the same) but for the dotless i, then no mark that joins a letter.
const folded = new Map();
const caseless = (text) => [...text].map((char) => (char === "ı" ? char : char.toLowerCase().toUpperCase().toLowerCase())).join("");
// A mark that joins a letter changes places with another one when the text is normalized; one that stands by itself stays.
const joins = (mark) => /\p{M}/u.test(mark) && (`${mark}\u0334`.normalize("NFD") !== `${mark.normalize("NFD")}\u0334` || `\u0345${mark}`.normalize("NFD") !== `\u0345${mark.normalize("NFD")}`);
function foldOf(char) {
  if (!folded.has(char)) {
    folded.set(char, caseless([...caseless(char).normalize("NFKD")].filter((each) => !joins(each)).join("")));
  }
  return folded.get(char);
}
export const fold = (text) => (/^[\0-\x7f]*$/.test(text) ? text.toLowerCase() : [...text].map(foldOf).join(""));

// Where the words are in a text, [start, end) in order and apart, whatever the case and the accents.
export function placesOf(whole, words) {
  const starts = [];
  let folded = "";
  let at = 0;
  for (const char of whole) {
    const plain = foldOf(char);
    starts.push(...Array.from({ length: plain.length }, () => at));
    folded += plain;
    at += char.length;
  }
  const places = words.flatMap((word) => {
    const found = [];
    for (let from = folded.indexOf(word); from >= 0; from = folded.indexOf(word, from + word.length)) {
      const last = starts[from + word.length - 1];
      let end = from + word.length;
      // The whole of the last letter, its accent too.
      while (end < starts.length && starts[end] === last) {
        end += 1;
      }
      found.push([starts[from], starts[end] ?? whole.length]);
    }
    return found;
  }).sort(([one], [other]) => one - other);
  // Words over one another are one place.
  return places.reduce((apart, [start, end]) => {
    const last = apart.at(-1);
    if (last && start < last[1]) {
      last[1] = Math.max(last[1], end);
    } else {
      apart.push([start, end]);
    }
    return apart;
  }, []);
}

// Marks `word`, or each of a list of words, in every text under `root`, whatever the case and the accents, and takes the old marks away; "" only
// takes them away. A text whose word may be in the lines it hides is opened, and cut again once the word leaves it; staysCut(id) says of a message
// that the person cut it since, so its words are marked and it opens for none.
export function findIn(root, word, staysCut = () => false) {
  const words = [word].flat().map((each) => fold(textOf(each)).trim()).filter(Boolean);
  for (const text of textsIn(root)) {
    const doc = text.ownerDocument;
    const whole = text.textContent;
    const parts = [];
    let at = 0;
    const plain = words.length ? fold(whole) : "";
    for (const [start, end] of words.some((each) => plain.includes(each)) ? placesOf(whole, words) : []) {
      parts.push(whole.slice(at, start), piece(doc, "mark", "nk-message-hit", whole.slice(start, end)));
      at = end;
    }
    if (parts.length) {
      text.replaceChildren(...parts, whole.slice(at));
      if (text.hasAttribute("data-cut") && !staysCut(text.closest("[data-id]")?.dataset.id)) {
        text.dataset.bySearch = "";
        setWhole(text, true);
      }
    } else {
      if (text.querySelector(".nk-message-hit")) {
        text.replaceChildren(whole);
      }
      if (text.hasAttribute("data-by-search")) {
        text.removeAttribute("data-by-search");
        setWhole(text, false);
      }
    }
  }
}
