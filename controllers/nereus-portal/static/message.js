// The NDS message (#4480, nds/components/message): one message of a room, or an ask with its answers, on a surface of its own.
// The piece draws what it is given and says what was touched; it reads nothing and posts nothing. Every name and every text
// comes from outside, so each is only ever a text node: no markup, and no link that opens by itself. The one thing read in a text is the id of
// another message (#4702): "message here" is written in its place, whose link the piece makes and the caller's lead() answers.
import { agentMark, agentName, agentPair, nameOf, ownerOf } from "./agent-mark.js";
import { icon } from "./icons.js";
import { stateChip } from "./state.js";

// A message's kinds, in English in every language (owner, 2026-12-26).
export const KINDS = { claim: "Claim", ask: "Ask", ok: "OK", wait: "Wait", note: "Note", release: "Release", decided: "Decided" };

// The channel a message came by, as its sender declared it (#4627): a short name, the same in every language.
const CHANNELS = { cli: "CLI", mcp: "MCP", api: "API" };
// What Triton found of the client that posted it (#4668), never declared: it takes the place of the channel.
const THROUGH = { connector: "claude.ai" };

export const WORDS = {
  en: {
    open: "Open", details: (who) => `Details of ${who}`, nobody: "No name", fresh: "New", message: "message", here: "here", leads: (who, when) => (who ? `here, the message of ${[who, when].filter(Boolean).join(", ")}` : "here, another message"), more: "Show more", less: "Show less",
    automation: "Automation", to: "to", answers: "Answers", answersTo: "Answers", came: "came", left: "left",
    holds: "Holds", waits: "Waits for", gives: "Gives back", issue: "the issue", forIssue: "for", minutes: (count) => `${count} min`,
    held: "Holding", givenBack: (when) => `Given back ${when}`.trim(), ended: (when) => `Ended ${when}`.trim(),
    ask: { open: "Waits for an answer", answered: "Answered, not decided", decided: "Decided", "decided-open": "Decided, still open" },
  },
  "pt-BR": {
    open: "Abrir", details: (who) => `Detalhes de ${who}`, nobody: "Sem nome", fresh: "Nova", message: "mensagem", here: "aqui", leads: (who, when) => (who ? `aqui, a mensagem de ${[who, when].filter(Boolean).join(", ")}` : "aqui, outra mensagem"), more: "Mostrar mais", less: "Mostrar menos",
    automation: "Automação", to: "para", answers: "Respostas", answersTo: "Responde a", came: "chegou", left: "saiu",
    holds: "Segura", waits: "Espera por", gives: "Devolve", issue: "a issue", forIssue: "para", minutes: (count) => `${count} min`,
    held: "Segurando", givenBack: (when) => `Devolvido ${when}`.trim(), ended: (when) => `Terminou ${when}`.trim(),
    ask: { open: "Espera resposta", answered: "Respondido, falta decidir", decided: "Decidido", "decided-open": "Decidido, ainda aberto" },
  },
};
// A key of a table, never what every object has ("constructor"): a state, a kind and a language come from outside.
const own = (table, key) => (Object.hasOwn(table, key) ? table[key] : "");
const wordsOf = (lang) => own(WORDS, lang) || WORDS.en;

// Who sees a direct message, by who sent it (an agent, a person with no agent, or Triton) and by whether it is to an agent or to a person:
// whom it is to, and the person of each side (visible, controllers/triton/rooms.py). Triton has no side of its own.
const SEEN = {
  en: {
    agent: { agent: ["the two agents", "their owners"], person: ["who sent it", "the agent", "its owner"], triton: ["the agent", "its owner"] },
    person: { agent: ["the person it is to", "the agent that sent it", "its owner"], person: ["who sent it", "the person it is to"], triton: ["the person it is to"] },
    admins: "the administrators", say: (all) => `Only ${all.join(", ").replace(/, ([^,]*)$/, " and $1")} ${all.length > 1 ? "see" : "sees"} it.`,
  },
  "pt-BR": {
    agent: { agent: ["os dois agentes", "os donos deles"], person: ["quem a enviou", "o agente", "o dono dele"], triton: ["o agente", "o dono dele"] },
    person: { agent: ["a pessoa a quem foi enviada", "o agente que a enviou", "o dono dele"], person: ["quem a enviou", "a pessoa a quem foi enviada"], triton: ["a pessoa a quem foi enviada"] },
    admins: "os administradores", say: (all) => `Só ${all.join(", ").replace(/, ([^,]*)$/, " e $1")} a ${all.length > 1 ? "veem" : "vê"}.`,
  },
};
// The installation's owner, a name nobody else may have: every administrator's agents are filed under it, and so is what an administrator posts with
// no agent (owner_of, api/rooms_routes.py), and whoever has the owner's name of a side is given the message (visible, controllers/triton/rooms.py).
const RESERVED = "nereus";
export function seenBy({ from, who = "agent", to }, lang) {
  const words = own(SEEN, lang) || SEEN.en;
  const all = words[ownerOf(to) ? "agent" : "person"][who];
  return words.say([from, to].some((ref) => textOf(ref).split("/")[0] === RESERVED) ? [...all, words.admins] : all);
}

// Who wrote a message, by what its sender declared of itself (#4627), never proven: a program that gave its name (`app`), or gave none
// (`unattended`, which an agent's message never is), stands before the login the room checked. `what` says it is a program, `channel` its
// channel, or the claude.ai connector Triton found it came through (`through`), and `line` the two; each is "" for a message with none, and for Triton's own.
export function writerOf({ from, who = "agent", via, app, unattended, through }, lang) {
  const declared = (value) => (who !== "triton" && typeof value === "string" ? value.trim() : "");
  const program = declared(app);
  const channel = own(THROUGH, declared(through)) || own(CHANNELS, declared(via)) || declared(via);
  const kind = program || (who === "person" && unattended === true) ? "program" : who;
  const what = kind === "program" ? wordsOf(lang).automation : "";
  return { kind, app: program, login: program ? textOf(from) : "", name: program || nameOf(from, who), what, channel, line: [what, channel].filter(Boolean).join(" · ") };
}

// What each surface was drawn with, for what changes in place later: its options, and who sent its message.
const drawn = new WeakMap();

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

// ---- The id of another message in a text (#4702): as Triton makes it (ID, controllers/triton/peer_message.py, api/rooms_nereid.py), and exactly that:
// it is read only in a word that holds nothing but ids, the punctuation around them, "re:" or "re=" before one, as the rooms write an answer, and
// a possessive after one. An address, a path, a file's name and any longer word that holds one are left as they came. A dash as long as a word parts two.
const WORD = /[^\s\u2013\u2014]+/gu;
const MARKS = String.raw`(?:(?![/@#_])[\p{P}\p{S}])*`;
const OF_IDS = new RegExp(String.raw`^(?:${MARKS}(?:[Rr][Ee][:=])?m-\d{8}-\d{4,18}(?![\p{L}\p{N}_])(?:['\u2019]s(?![\p{L}\p{N}_]))?)+${MARKS}$`, "u");
const IDS = /m-\d{8}-\d{4,18}/g;
// The sender's own word before it, in either language: the piece writes none then.
const NAMED = /(?:^|[^\p{L}\p{N}_])(?:messages?|mensage(?:m|ns))\s+$/iu;
const NAMED_MOST = 24;
// Each id of a text, where it is, and whether the text itself calls it a message.
export const idsIn = (whole) => [...whole.matchAll(WORD)].filter(([word]) => OF_IDS.test(word)).flatMap(({ 0: word, index }) => [...word.matchAll(IDS)].map((found) => [found[0], index + found.index])).map(([id, start]) => {
  return { id, start, end: start + id.length, named: NAMED.test(whole.slice(Math.max(0, start - NAMED_MOST), start)) };
});
// A text as words alone, for a line that quotes it: "message here" for each id, with no link.
export function saidOf(text, lang) {
  const words = wordsOf(lang);
  const whole = textOf(text);
  let at = 0;
  let said = "";
  for (const { start, end, named } of idsIn(whole)) {
    said += `${whole.slice(at, start)}${named ? "" : `${words.message} `}${words.here}`;
    at = end;
  }
  return said + whole.slice(at);
}

// What each text with a link in it was written from: { raw, write(places) }; and, of each link, how its name is said again.
const written = new WeakMap();
const naming = new WeakMap();
// A link that has no name of its own yet, for the message it leads to was not known.
const UNNAMED = ".nk-message-here:not([data-known])";
function linkTo(doc, id, words, { lead, known, lang }) {
  const link = piece(doc, "a", "nk-message-here", words.here);
  // The message has no address of its own: opened elsewhere, the link gives the page it is on.
  link.href = doc.location?.hash || "#";
  link.dataset.leads = id;
  link.addEventListener("click", (event) => {
    event.preventDefault();
    lead(id, link);
  });
  naming.set(link, () => {
    const message = known ? known(id) : null;
    link.toggleAttribute("data-known", Boolean(message));
    link.setAttribute("aria-label", message ? words.leads(writerOf(message, lang).name || words.nobody, textOf(message.when)) : words.leads(""));
  });
  naming.get(link)();
  return link;
}
// Says of each link under `root` whose message it leads to, once that is known.
export const nameLinks = (root) => root.querySelectorAll(UNNAMED).forEach((link) => naming.get(link)?.());

// Writes a text from outside in `node`. Options: lead(id, link), a message's id was touched, without which an id stays as it came; known(id), who
// sent the message of an id and when, { from, who, when } and what else writerOf reads, null when that is not known; lang.
export function writeText(node, text, options = {}) {
  const raw = textOf(text);
  const ids = options.lead ? idsIn(raw) : [];
  node.textContent = raw;
  if (!ids.length) {
    return;
  }
  const doc = node.ownerDocument;
  const words = wordsOf(options.lang);
  const links = ids.map(({ id }) => linkTo(doc, id, words, options));
  const hit = (...inside) => {
    const mark = piece(doc, "mark", "nk-message-hit");
    mark.append(...inside);
    return mark;
  };
  let drawn_ = null;
  const write = (places) => {
    const now = JSON.stringify(places);
    // Written again, a link would drop the focus.
    if (now === drawn_) {
      return;
    }
    drawn_ = now;
    const parts = [];
    const plain = (from, to) => {
      let at = from;
      for (const [start, end] of places) {
        const [first, last] = [Math.max(start, at), Math.min(end, to)];
        if (first < last) {
          parts.push(raw.slice(at, first), hit(raw.slice(first, last)));
          at = last;
        }
      }
      parts.push(raw.slice(at, to));
    };
    let at = 0;
    ids.forEach(({ start, end, named }, which) => {
      plain(at, start);
      const inside = [...(named ? [] : [`${words.message} `]), links[which]];
      parts.push(...(places.some(([from, to]) => from < end && to > start) ? [hit(...inside)] : inside));
      at = end;
    });
    plain(at, raw.length);
    node.replaceChildren(...parts.filter((part) => part !== ""));
  };
  write([]);
  written.set(node, { raw, write });
}
// How a text with a link in it was written, null for any other.
const linked = (text) => (text.querySelector(".nk-message-here") ? written.get(text) || null : null);

// The time as the reader's clock says it, with the same moment in ISO for a machine.
function timeOf(doc, when, at) {
  const time = piece(doc, "time", "nk-message-time", textOf(when));
  if (at) {
    time.dateTime = textOf(at);
  }
  return time;
}

// The name of a side in a line of words, an agent's owner always after it (#4672): two owners may each have an agent of one name.
function sayName(doc, ref, kind, words, name = nameOf(ref, kind)) {
  const owner = kind === "agent" ? ownerOf(ref) : "";
  return [apart(doc, name || words.nobody), ...(owner ? [" ", piece(doc, "bdi", "nk-agent-owner", owner)] : [])];
}

const ownOf = (surface) => surface.querySelector(".nk-message");

// Whom a direct message is to, in the head's own line: the arrow never parts from the name, and a screen reader hears "to" and who sees it.
function toLine(doc, data, words, sentence) {
  const kind = data.toWho || "agent";
  const to = piece(doc, "span", "nk-message-to");
  to.title = sentence;
  const [name, ...owner] = sayName(doc, data.to, kind, words);
  name.className = "nk-agent-name";
  to.append(icon(doc, "arrow-forward"), piece(doc, "span", "nk-said", `${words.to} `), name, ...owner);
  return to;
}

// A resource's name: it goes to the next line whole when it fits there, and a path longer than the line breaks after a "/" first.
function resourceOf(doc, name) {
  const whole = piece(doc, "bdi", "nk-message-res");
  whole.append(...name.match(/[^/]*\/|[^/]+/g).map((part) => piece(doc, "span", "", part)));
  return whole;
}

// What a claim holds, or a release gives back; null when it names nothing.
function holding(doc, data, words) {
  const names = (data.resources || []).map(textOf).filter(Boolean);
  const issue = textOf(data.issue);
  if (!names.length && !issue) {
    return null;
  }
  const line = piece(doc, "p", "nk-message-held");
  const what = piece(doc, "b", "nk-message-what");
  names.forEach((name, at) => {
    const each = resourceOf(doc, name);
    if (at < names.length - 1) {
      each.lastChild.append(",");
    }
    what.append(...(at ? [" "] : []), each);
  });
  const number = issue ? [`${names.length ? words.forIssue : words.issue} `, apart(doc, `#${issue}`)] : [];
  if (!names.length) {
    what.append(...number);
  }
  line.append(piece(doc, "span", "nk-said", data.kind !== "claim" ? words.gives : data.waits ? words.waits : words.holds), " ", what, ...(names.length && issue ? [" ", ...number] : []));
  return line;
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
  drawChip(node.querySelector(".nk-message-foot > .nk-state-chip"), `ask-${state}`, own(words.ask, state));
}

function drawClaim(node, state, when, words) {
  const [chip, minutes] = node.querySelector(".nk-message-foot").children;
  drawChip(chip, `claim-${state}`, claimWord(words, state, when));
  // One that waits its turn (#4780) has no chip: its line says so. How long it holds is a fact of one that holds.
  minutes.hidden = state !== "held" || !minutes.textContent;
}

// ---- Show more: a text is cut at seven lines, and only one that has more wears the button. The time of a message with no state stands at
// the end of the text's last line (`data-beside`) while the whole text is in sight, and in the button's row under a longer one.
const moreOf = (text) => text.parentNode.querySelector(".nk-message-more");
function setWhole(text, whole) {
  const more = moreOf(text);
  text.toggleAttribute("data-cut", !whole);
  more.setAttribute("aria-expanded", String(whole));
  more.textContent = whole ? more.dataset.less : more.dataset.more;
}

// The width and the words each text was last fitted with.
const fitted = new WeakMap();
const isFitted = (text) => fitted.get(text)?.width === text.clientWidth && fitted.get(text).words === text.textContent;

// A link's own room (.nk-message-here) reaches a little under the text's last line; one more line is always more than this.
const UNDER = 8;
function fitTexts(texts) {
  const seen = [...texts].filter((text) => text.isConnected && text.clientWidth > 0);
  // Every text is cut, and gives back the room of the time, then every one is read, then every one is written: two layouts
  // for all of them, this one and the next, and never one for each.
  const whole = seen.filter((text) => !text.hasAttribute("data-cut"));
  whole.forEach((text) => text.setAttribute("data-cut", ""));
  seen.forEach((text) => text.removeAttribute("data-beside"));
  const widths = seen.map((text) => text.clientWidth);
  const fits = seen.map((text) => text.scrollHeight <= text.clientHeight + UNDER);
  // The words of a text that runs the other way start where the time stands: it keeps a line of its own there.
  const runs = (node) => node.ownerDocument.defaultView.getComputedStyle(node).direction;
  const along = seen.map((text) => runs(text) === runs(text.parentNode));
  whole.forEach((text) => text.removeAttribute("data-cut"));
  seen.forEach((text, at) => {
    const more = moreOf(text);
    fitted.set(text, { width: widths[at], words: text.textContent });
    text.toggleAttribute("data-beside", fits[at] && along[at] && Boolean(text.dataset.when));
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

// Fits every text under `root` now, but one with the width and the words it was fitted with: for a caller that reads the list's height right
// after it adds a message. A text whose letters grew has another height, and watchMessages fits it.
export const fitMessages = (root) => fitTexts(textsIn(root).filter((text) => !isFitted(text)));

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

// ---- One message: the mark, who to whom and the kind, then what it holds, its text, its state and when. `reply` is who sent the message
// it stands under, null for one on a surface of its own: an answer to that one says no "to" (#4672).
function one(doc, data, options, reply = null) {
  const words = wordsOf(options.lang);
  const { kind: who, app, line: source } = writerOf(data, options.lang);
  const kind = textOf(data.kind);
  const node = piece(doc, "div", "nk-message");
  node.dataset.id = textOf(data.id);
  node.dataset.kind = kind;
  const face = piece(doc, "span", "nk-message-face");
  const under = reply !== null;
  const sentence = data.to ? seenBy(data, options.lang) : "";
  const pair = Boolean(data.to) && !under;
  const mark = pair ? agentPair(doc, { ref: data.from, kind: who }, { ref: data.to, kind: data.toWho || "agent" }, { hue: options.hue }) : agentMark(doc, data.from, { kind: who, size: under ? "small" : "", hue: options.hue });
  const go = options.details && who === "agent" && nameOf(data.from, who) ? button(doc, "nk-message-agent") : null;
  const named = agentName(doc, data.from, { kind: who, app });
  const called = [...named.children].map((each) => each.textContent).join(", ") || words.nobody;
  if (!named.firstChild) {
    named.append(piece(doc, "span", "nk-agent-name", words.nobody));
  }
  if (go) {
    go.append(mark, piece(doc, "span", "nk-said", words.details(called)));
    go.addEventListener("click", () => options.details(data.from, go));
    face.append(go);
  } else {
    face.append(mark);
  }

  const head = options.open ? button(doc, "nk-message-head") : piece(doc, "div", "nk-message-head");
  head.append(named);
  if (data.to) {
    node.dataset.direct = "";
    if (pair || textOf(data.to) !== reply) {
      head.append(toLine(doc, data, words, sentence));
    } else {
      mark.title = sentence;
    }
    head.append(piece(doc, "span", "nk-said", sentence));
  }
  head.append(...(kind && kind !== "note" ? [piece(doc, "span", "nk-message-kind", own(KINDS, kind) || kind)] : []), piece(doc, "span", "nk-message-new", words.fresh), ...(source ? [piece(doc, "span", "nk-message-via", source)] : []), ...(options.open ? [piece(doc, "span", "nk-said", words.open)] : []));
  head.toggleAttribute("data-via", Boolean(source));
  node.append(face, head);

  if (data.answers && !under) {
    const { from, text = "" } = data.answers;
    const ref = piece(doc, "p", "nk-message-ref", `${words.answersTo} `);
    const writer = writerOf(data.answers, options.lang);
    // A program's name alone may read as somebody else's login: whom it ran as follows it.
    ref.append(...sayName(doc, from, writer.kind, words, writer.name), ...(writer.login ? [", ", apart(doc, writer.login)] : []), ...(writer.what ? [` (${writer.what})`] : []), ...(text ? [": ", apart(doc, saidOf(text, options.lang))] : []));
    node.append(ref);
  }
  if (kind === "claim" || kind === "release") {
    const line = holding(doc, data, words);
    node.append(...(line ? [line] : []));
  }

  const text = piece(doc, "p", "nk-message-text");
  writeText(text, data.text, options);
  text.dir = "auto";
  const more = button(doc, "nk-message-more");
  more.dataset.more = words.more;
  more.dataset.less = words.less;
  more.hidden = true;
  const turn = (whole) => {
    text.removeAttribute("data-by-search");
    setWhole(text, whole);
    if (!whole) {
      // The text above the button left: the button stays where the reader is.
      more.scrollIntoView({ block: "nearest" });
    }
    if (options.onWhole) {
      options.onWhole(data.id, whole);
    }
  };
  more.addEventListener("click", () => turn(text.hasAttribute("data-cut")));
  // The keyboard reached a link in the lines the text hides.
  text.addEventListener("focusin", ({ target }) => {
    if (!text.hasAttribute("data-cut")) {
      return;
    }
    // The browser may have moved the text to show the whole of the link, its own room too.
    if (text.scrollTop + target.getBoundingClientRect().bottom > text.getBoundingClientRect().bottom + UNDER) {
      turn(true);
    } else {
      text.scrollTop = 0;
    }
  });
  const foot = piece(doc, "div", "nk-message-foot");
  const time = timeOf(doc, data.when, data.at);
  if (kind === "ask" || kind === "claim") {
    foot.append(piece(doc, "span", "nk-state-chip"), ...(kind === "claim" ? [piece(doc, "span", "nk-message-minutes", data.minutes ? words.minutes(data.minutes) : "")] : []), time);
    node.append(text, more, foot);
  } else {
    // The text keeps the room of the time at its end (kit.css).
    text.dataset.when = textOf(data.when);
    foot.append(more, time);
    node.append(text, foot);
  }
  setWhole(text, Boolean(data.whole));
  if (kind === "ask") {
    drawAsk(node, data.ask || "open", words);
  } else if (kind === "claim") {
    const { state = "held", when = "" } = data.claim || {};
    drawClaim(node, state, when, words);
  }

  if (options.open) {
    head.addEventListener("click", () => options.open(data.id, head));
    node.dataset.opens = "";
    // The whole surface opens the message, but a touch on a control inside it, or one that selected text.
    node.addEventListener("click", (event) => {
      const root = node.getRootNode();
      const selected = root.getSelection ? root.getSelection() : doc.defaultView.getSelection();
      if (!event.target.closest("button, a") && !String(selected || "")) {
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
//   through       "connector", the claude.ai connector, when Triton found it (#4668)
//   kind          one of KINDS; another is shown as it came
//   to, toWho     who a direct message is for
//   resources, issue, minutes, claim   what a claim holds or a release gives back, and claim's { state: held, given-back or ended, when }
//   ask           an ask's state: open, answered, decided or decided-open
//   answers       { from, who, text }, and app and unattended, of the message it answers, when that one is not on the same surface
//   whole         its text is drawn whole
// Options: `replies`, the answers of an ask, on its surface; open(id, anchor), a message was touched; details(ref, anchor),
// an agent's mark was; onWhole(id, whole), Show more or Show less; hue(ref), the hue of an agent's mark (agentMark's);
// lead(id, link) and known(id), of a message's id in a text (writeText's).
export function message(doc, data, options = {}) {
  const surface = piece(doc, "li", "nk-message-surface");
  drawn.set(surface, { ...options, from: textOf(data.from) });
  surface.append(one(doc, data, options));
  mirror(surface);
  (options.replies || []).forEach((reply) => answer(surface, reply));
  return surface;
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
  row.append(one(doc, data, options, options.from || ""));
  list.append(row);
  return row;
}

// An agent that came or left (`state` "came" or "left"), in the list among the messages: an event of the room, no message, so
// no surface and nothing to touch. arrive and settle take it as they take a message.
export function presence(doc, { id, from, state, when, at }, { lang, hue } = {}) {
  const words = wordsOf(lang);
  const line = piece(doc, "li", "nk-message-event");
  line.dataset.id = textOf(id);
  const said = piece(doc, "span", "nk-message-said");
  const name = piece(doc, "b", "nk-message-what");
  name.append(...sayName(doc, from, "agent", words));
  said.append(name, ` ${state === "left" ? words.left : words.came}`);
  line.append(agentMark(doc, from, { size: "small", hue }), said, piece(doc, "span", "nk-message-new", words.fresh), timeOf(doc, when, at));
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

// The message a link led to (#4702): it nudges and wears a colour that fades by itself; with reduced motion, the colour alone. Led to again, it plays again.
export function showFound(node) {
  node.removeAttribute("data-found");
  node.getBoundingClientRect();
  node.dataset.found = "";
  const end = ({ target, animationName }) => {
    if (target === node && animationName === "nk-message-found") {
      node.removeAttribute("data-found");
      node.removeEventListener("animationend", end);
    }
  };
  node.addEventListener("animationend", end);
}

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
    // A text with a link is read as it came, as the API's search reads it: the words the piece wrote are no result, and an id that is one has its link marked.
    const held = linked(text);
    const whole = held ? held.raw : text.textContent;
    const parts = [];
    let at = 0;
    const plain = words.length ? fold(whole) : "";
    const places = words.some((each) => plain.includes(each)) ? placesOf(whole, words) : [];
    for (const [start, end] of held ? [] : places) {
      parts.push(whole.slice(at, start), piece(doc, "mark", "nk-message-hit", whole.slice(start, end)));
      at = end;
    }
    held?.write(places);
    if (places.length) {
      if (!held) {
        text.replaceChildren(...parts, whole.slice(at));
      }
      if (text.hasAttribute("data-cut") && !staysCut(text.closest("[data-id]")?.dataset.id)) {
        text.dataset.bySearch = "";
        setWhole(text, true);
      }
    } else {
      if (!held && text.querySelector(".nk-message-hit")) {
        text.replaceChildren(whole);
      }
      if (text.hasAttribute("data-by-search")) {
        text.removeAttribute("data-by-search");
        setWhole(text, false);
      }
    }
  }
}
