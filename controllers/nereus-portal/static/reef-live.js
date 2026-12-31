// A room's messages live (#4481; the mockup docs/specs/portal-pattern/rooms-live.html), the piece `live` a Reef's contract names (ADR 0022: a
// contract names a piece of the portal's kit and never brings one): the Messages card of an opened Room, the button Watch live, and the
// conversation, which takes the item's pane until the person leaves it. Read only: nothing is posted from here.
//
// The API decides who reads them (can-i on rooms/messages by the Room's name, #4478). It is fed by the
// room's stream (room-stream.js); what else it asks is for messages this page was given and let go (room-log.js), when the reader comes to them,
// those from before the page, page by page, when the person touches Earlier messages, and once by itself when the room opens short of the window (#4560); the search by word (room-search.js) and the messages around a result; the message whose id
// a text names (#4702), when it is not held and the person touches its link;
// how the asks stand, after a message that may change one (room-asks.js); and what the sheet shows once it is open (room-sheet.js, #4485: the agents, with
// the filter by agent, and a message whole). What a message holds is untrusted: message.js shows it as text.
//
// The reader's place never moves by itself: at the end it follows; elsewhere the first line in sight stays where it is, whatever
// comes, and a pill counts what came. On a result of the search nothing follows the end.
//
// The whole window (#4484, full.js) is the person's choice: the bar then holds the way back, the room's name and the search, which is in the shell's bar otherwise.
import { snack } from "./actions.js";
import { agentMark, agentName, hueIn, manyOwners, nameOf, ownerOf, paintHues, roomHues } from "./agent-mark.js";
import { fullButton } from "./full.js";
import { icon } from "./icons.js";
import { WORDS as BARS, filterBar, newDivider, newPill, news, searchBar, waitBar } from "./live-list.js";
import { answer, arrive, findIn, fitMessages, message as surfaceOf, messageList, nameLinks, presence, setAsk, setClaim, settle, showFound, watchMessages } from "./message.js";
import { asked, nextOf, whyOf } from "./onboard.js";
import { isObject, listOf, own, valueAt } from "./reef-read.js";
import { asksReader } from "./room-asks.js";
import { PAGE, roomLog } from "./room-log.js";
import { MOST as LETTERS_MOST, roomSearch, wordsOf as searchedIn } from "./room-search.js";
import { roomSheet } from "./room-sheet.js";
import { isMessage, roomStream } from "./room-stream.js";
import { stateChip } from "./state.js";

const plural = (count, one, many) => (count === 1 ? one : many);
const TEXT = {
  en: {
    watch: "Watch live", messages: "Messages", here: (n) => `${n} ${plural(n, "agent is", "agents are")} here now.`, nobody: "No agent is here now.", how: "Watch live shows each message as it arrives.",
    denied: "You may not read this room's messages.", ask: "Ask an administrator for access.", signin: "Sign in again",
    opening: "Connecting", live: "Live", lost: "Reconnecting", again: (s) => `Trying again in ${s} s.`, now: "Try now", retrying: "Trying now.", back: (n) => `Back. ${n} ${plural(n, "message", "messages")} filled in.`,
    paused: "Paused", held: (n) => (n ? `${n} ${plural(n, "message waits", "messages wait")}.` : "New messages wait."), pause: "Pause", resume: "Resume", stopped: "Stopped", leave: "Leave Live",
    agents: (n) => `${n} ${plural(n, "agent", "agents")} here`, hereNow: "Here now", waiting: "Waiting for an answer", none: "No ask waits for an answer.", phase: { ready: "Ready", arriving: "Arriving" },
    empty: "No message yet", emptyText: "The first one shows here as it arrives.", emptyFilter: "No message from them yet", emptyFilterText: "The next one shows here as it arrives.", today: "Today", earlier: "Earlier messages", later: "Later messages", unread: "The earlier messages were not read.", unreadLater: "The later messages were not read.",
    gap: "Some messages are missing here: the room no longer keeps them.", retry: "Try again", busy: "Too many searches at once. Try again in a moment.", gone: "The room no longer keeps this message.", conversation: (room) => `Messages, ${room}`,
  },
  "pt-BR": {
    watch: "Ver ao vivo", messages: "Mensagens", here: (n) => `${n} ${plural(n, "agente está", "agentes estão")} aqui agora.`, nobody: "Nenhum agente está aqui agora.", how: "Ver ao vivo mostra cada mensagem quando chega.",
    denied: "Você não pode ler as mensagens desta sala.", ask: "Peça acesso a um administrador.", signin: "Entrar de novo",
    opening: "Conectando", live: "Ao vivo", lost: "Reconectando", again: (s) => `Nova tentativa em ${s} s.`, now: "Tentar agora", retrying: "Tentando agora.", back: (n) => `Voltou. ${n} ${plural(n, "mensagem recuperada", "mensagens recuperadas")}.`,
    paused: "Pausado", held: (n) => (n ? `${n} ${plural(n, "mensagem espera", "mensagens esperam")}.` : "As novas mensagens esperam."), pause: "Pausar", resume: "Retomar", stopped: "Parou", leave: "Sair do ao vivo",
    agents: (n) => `${n} ${plural(n, "agente", "agentes")} aqui`, hereNow: "Aqui agora", waiting: "Esperando resposta", none: "Nenhum ask espera resposta.", phase: { ready: "Pronto", arriving: "Chegando" },
    empty: "Nenhuma mensagem ainda", emptyText: "A primeira aparece aqui quando chegar.", emptyFilter: "Nenhuma mensagem deles ainda", emptyFilterText: "A próxima aparece aqui quando chegar.", today: "Hoje", earlier: "Mensagens anteriores", later: "Mensagens seguintes", unread: "As mensagens anteriores não foram lidas.", unreadLater: "As mensagens seguintes não foram lidas.",
    gap: "Faltam mensagens aqui: a sala já não as guarda.", retry: "Tentar de novo", busy: "Muitas buscas ao mesmo tempo. Tente de novo daqui a pouco.", gone: "A sala já não guarda esta mensagem.", conversation: (room) => `Mensagens, ${room}`,
  },
};
export const wordsOf = (lang) => (Object.hasOwn(TEXT, lang) ? TEXT[lang] : TEXT.en);

// How near an end counts as there, how near the top draws more, and how long the first page of older ones may take.
const NEAR = 48;
const AHEAD = 600;
const WAIT_MS = 15_000;
const PEERS = "/v1/rooms/peers";
// How many pages of older messages one touch reads while the filter shows none of them.
const PAGES_MOST = 5;
// A new message settles once it was in sight for this long; the bar says what was filled in for this long.
const SEEN_MS = 1500;
const BACK_MS = 4000;
// The longest the way to a message a link leads to may take.
const GLIDE_MS = 900;
const MARKS = 3;
// The kinds that may change how an ask stands.
const ASKS = ["ask", "ok", "wait", "decided"];

// Who sent it, from the kind of the message: only Triton decides, an agent's ref has its owner, and a person's is a name alone.
export const whoOf = ({ from, kind }) => (kind === "decided" ? "triton" : from.includes("/") ? "agent" : "person");
const partyOf = (ref) => (ref.includes("/") ? "agent" : "person");

// What a refusal says, and what comes next. Never the API's own words: they are for a terminal, and in English alone.
function refusalOf(done, words, lang) {
  const next = nextOf(done);
  const why = next === "ask" ? words.denied : whyOf({ ...done, message: null }, lang).replace(/[.\s]*$/, ".");
  return { why, next, ask: next === "ask" ? words.ask : "" };
}

const nameIn = (object) => valueAt(object, ".metadata.name");

// The conversation. deps: { h, doc, api, path, name, lang, clock, leave(), changed(), signin(), full(on) }: path is the Room's address, clock Settings'
// { hour12 }; items(reef, plural) gives the objects the screen read, or null; changed() tells the screen that live() answers something else, full(on) asks for the whole window or gives it back. Answers { node, start, stop, live, full, find, finds, redraw }.
export function liveView(deps) {
  const { h, doc, api, path, name } = deps;
  const view = doc.defaultView;
  let { lang, clock } = deps;
  let words = wordsOf(lang);
  let log = roomLog();
  let state = { is: "opening" };
  let paused = false;
  let held = 0;
  let filled = 0;
  let read = false;
  // The hue of each agent of the room (#4703), by the Peers the screen read; one that is here, or in a message drawn, with no Peer among them has
  // them read again, once for each such agent, and never after a refusal. While this view is open a hue once worn stays, whoever leaves.
  const peersOf = (items) => listOf(items).filter((each) => isObject(each) && listOf(valueAt(each, ".spec.rooms")).includes(decodeURIComponent(path.split("/").at(-1))))
    .map((each) => ({ ref: `${valueAt(each, ".spec.owner.name")}/${valueAt(each, ".spec.agent")}`, created: valueAt(each, ".metadata.creationTimestamp"), name: nameIn(each) }));
  let hues = roomHues(peersOf(deps.items("rooms", "peers")));
  const hue = (ref) => hueIn(hues, ref);
  const sought = new Set();
  let seeking = false;
  async function seekPeers() {
    const drawnOf = log.rows().flatMap(({ entry, answers }) => [entry.message, ...answers].flatMap((each) => (each ? [each.from, each.to] : [])));
    const unknown = [...log.present(), ...drawnOf].filter((ref) => ref.includes("/") && !hues.has(ref) && !sought.has(ref));
    if (seeking || !unknown.length) {
      return;
    }
    seeking = true;
    unknown.forEach((ref) => sought.add(ref));
    const done = await asked((url) => api.get(url), { url: PEERS }, WAIT_MS);
    seeking = done.status === 403;
    if (!parts || !done.ok) {
      return;
    }
    hues = roomHues(peersOf(own(done.body, "items")), hues);
    paintHues(node, hue);
    sheet.changed();
    seekPeers();
  }
  let follows = true;
  let mark = null;
  // The agents that show, none for all; and the message the reader was led to, which wears an edge until the next.
  let filter = [];
  let landed = "";
  // Whether the names of the sheet's list and of the filter's bar say their owner (#4551; a message's always do, #4672): once the room had agents of more than one, for as long as this view is open.
  let owners = false;
  // A page of messages is "asked" of the API, or "failed" ("failed later" for one under what is drawn) and waits for a touch; pending is the one that is still wanted.
  // The texts the person cut, which the search opens no more until its words change or it leads there.
  const shutBy = new Set();
  // Whether the messages under what is drawn wait for a touch.
  let rests = false;
  let older = "";
  let pending = null;
  // Whether the page before the first messages, which a room that opens short reads by itself, is still wanted.
  let opening = false;
  // Why the reader was not led to a result: { gone } or { done, again }.
  let trouble = null;
  // The message a link leads to that is still wanted, and the way to it while the list moves.
  let sent = null;
  let gliding = null;
  // Whether the messages around one the reader is led to by a touch are being read.
  let landing = null;
  let full = false;
  let opener = null;
  // Whether words of a search are marked in the texts, and what the line under its bar was drawn from.
  let marked = false;
  let wrongShown = null;
  let [frame, tick, ends, said] = [0, 0, 0, 0];
  let due = [];
  // Each surface drawn: { node, answers, stand }, by its row's key; those of them that are new and not seen yet, and the texts opened whole.
  const drawn = new Map();
  const unseen = new Map();
  // How many new ones wait undrawn, and the last sequence ever drawn: what is drawn after it is one of those.
  let [waits, shown] = [0, 0];
  const opened = new Set();
  const seeing = new Map();
  let parts = null;

  const time = (at) => {
    const when = new Date(at);
    return Number.isNaN(when.getTime()) ? "" : when.toLocaleTimeString(lang, { ...clock, hour: "2-digit", minute: "2-digit" });
  };
  const dayOf = (at) => {
    const when = new Date(at);
    return Number.isNaN(when.getTime()) ? "" : when.toDateString();
  };
  const dayWord = (day) => (day === new Date().toDateString() ? words.today : new Date(day).toLocaleDateString(lang, { day: "numeric", month: "short", year: "numeric" }));
  const glyph = (which) => {
    const node = icon(doc, which);
    node.setAttribute("aria-hidden", "true");
    return node;
  };
  const press = (className, label, run, which = "") => {
    const node = h("button", className, which ? glyph(which) : label);
    if (which) {
      node.setAttribute("aria-label", label);
      node.title = label;
    }
    node.addEventListener("click", () => run());
    return node;
  };

  // ---- The frame, made once per language.
  const node = h("section", "nk-room-live");
  node.tabIndex = -1;
  function build() {
    parts?.stops.forEach((stop) => stop());
    const { room, ...bars } = {
      room: h("div", "nk-room-main"),
      dot: h("i"), text: h("span", "nk-refresh-text"), marks: press("nk-room-marks", "", () => sheet.open("agents", parts.marks)),
      act: press("nk-refresh-retry", "", () => acted()), leave: press("nk-icon-action", words.leave, () => deps.leave(), "close"),
      lens: press("nk-icon-action", (BARS[lang] || BARS.en).search, () => find(), "search"), turn: fullButton(doc, { on: full, lang, press: (on) => deps.full(on) }),
      search: searchBar(doc, { find: (text) => searched(text), step: (by) => search.step(by), close: () => shut(true), earlier: () => search.further(), reveal: () => setFilter([]) }, { lang }), trouble: h("div", "nk-room-trouble"),
      wait: waitBar(doc, toWaiting, { lang }), sideWait: waitBar(doc, toWaiting, { lang }), none: h("p", "nk-room-none", words.none), agents: h("ul", "nk-room-agents"),
      filter: filterBar(doc, () => setFilter([]), { lang }), stream: h("div", "nk-room-stream"), unread: h("p", "nk-room-unread", words.unread), earlier: press("nk-refresh-retry nk-room-earlier", words.earlier, () => goUp(true)), list: messageList(doc, words.conversation(name)), empty: h("div", "nk-empty"),
      unreadLater: h("p", "nk-room-unread-later", words.unreadLater), later: press("nk-refresh-retry nk-room-later", words.later, () => goDown(true)),
      pill: newPill(doc, toNew, { lang }), news: news(doc, name, { lang }),
    };
    bars.dot.setAttribute("aria-hidden", "true");
    bars.marks.setAttribute("aria-haspopup", "dialog");
    bars.stream.tabIndex = 0;
    bars.stream.setAttribute("role", "group");
    bars.stream.setAttribute("aria-label", words.conversation(name));
    bars.stream.append(bars.unread, bars.earlier, bars.list, bars.unreadLater, bars.later, bars.empty);
    bars.search.input.maxLength = LETTERS_MOST;
    bars.search.input.value = search.text();
    room.append(bars.search.node, bars.trouble, bars.filter.node, bars.wait.node, bars.stream, bars.pill.node);
    const bar = h("div", "nk-refresh nk-room-bar", bars.dot, bars.text, bars.marks, bars.lens, bars.act, bars.turn.button, bars.leave);
    const side = h("aside", "nk-room-side", h("h3", "", words.waiting), bars.sideWait.node, bars.none, h("h3", "", words.hereNow), bars.agents);
    node.setAttribute("aria-label", words.conversation(name));
    node.replaceChildren(bar, h("div", "nk-room-cols", room, side), bars.news.node);
    drawn.clear();
    const eye = new view.IntersectionObserver(sighted, { root: bars.stream });
    const sizes = new view.ResizeObserver(() => follows && toEnd());
    sizes.observe(bars.stream);
    bars.stream.addEventListener("scroll", scrolled, { passive: true });
    const unwatch = watchMessages(bars.list);
    [marked, wrongShown] = [false, null];
    bars.trouble.hidden = true;
    parts = { ...bars, bar, eye, stops: [unwatch, () => eye.disconnect(), () => sizes.disconnect(), () => bars.news.stop()] };
    drawFull();
    drawSearch();
  }

  // In the whole window the way back comes first, as an arrow; no other button moves, so the one that was touched keeps the focus.
  function drawFull() {
    const { bar, leave, lens, turn } = parts;
    bar.toggleAttribute("data-whole", full);
    lens.hidden = !full;
    turn.set(full, lang);
    leave.replaceChildren(glyph(full ? "back" : "close"));
    if (full !== (bar.firstChild === leave)) {
      bar[full ? "prepend" : "append"](leave);
    }
  }

  // ---- The bar: the state in a word, never the dot's colour alone, and what it does next.
  function drawBar() {
    const { bar, text, marks, act, leave } = parts;
    const here = log.present();
    const out = state.is === "refused" ? refusalOf(state.done, words, lang) : null;
    const lost = ["lost", "retrying"].includes(state.is);
    const [shown, word, line, button] = out ? ["failed", words.stopped, out.next === "signin" ? out.why : "", out.next === "signin" ? words.signin : ""]
      : state.is === "opening" ? ["opening", words.opening, "", ""]
        : state.is === "lost" ? ["failed", words.lost, words.again(Math.max(1, Math.ceil((state.at - Date.now()) / 1000))), words.now]
          : lost ? ["offline", words.lost, words.retrying, ""]
            : paused ? ["paused", words.paused, words.held(held), words.resume]
              : ["live", words.live, filled ? words.back(filled) : "", words.pause];
    bar.dataset.state = shown;
    bar.toggleAttribute("data-said", Boolean(line));
    bar.toggleAttribute("data-lost", lost);
    text.replaceChildren(...(full ? [h("b", "nk-room-name", name), " "] : []), h("b", "nk-room-word", word), ...(line ? [" ", h("span", "nk-room-line", line)] : []));
    if (act.textContent !== button) {
      if (!button && act.getRootNode().activeElement === act) {
        leave.focus({ preventScroll: true });
      }
      act.textContent = button;
      act.hidden = !button;
    }
    act.dataset.act = out ? "signin" : state.is === "lost" ? "retry" : "pause";
    marks.hidden = !here.length;
    // The marks and the number of those with no room are drawn alone: the count said holds them all.
    const rest = h("span", "nk-room-rest", here.length > MARKS ? `+${here.length - MARKS}` : "");
    rest.setAttribute("aria-hidden", "true");
    marks.replaceChildren(...here.slice(0, MARKS).map((ref) => agentMark(doc, ref, { size: "small", hue })), ...(here.length > MARKS ? [rest] : []), h("span", "nk-said", words.agents(here.length)));
    // It counts down by itself, only while it waits.
    view.clearTimeout(tick);
    tick = state.is === "lost" ? view.setTimeout(drawBar, 1000) : 0;
  }
  function acted() {
    if (state.is === "refused") {
      deps.signin();
    } else if (state.is === "lost") {
      stream.again();
    } else if (paused) {
      paused = false;
      held = 0;
      stream.release("paused");
      drawBar();
      deps.changed();
    } else {
      take();
      paused = true;
      stream.hold("paused");
      drawBar();
      deps.changed();
    }
  }
  // An agent's name in the bar of the filter in use, the sheet's too: with its owner when the sheet's rows say theirs, for two may share a name.
  const written = (ref) => (ownerOf(ref) && sheet.several() ? `${nameOf(ref)} (${ownerOf(ref)})` : nameOf(ref));
  const drawFilter = () => parts?.filter.draw({ names: filter.map(written), others: log.others() });
  function drawSide() {
    const all = log.waiting();
    const count = all.length;
    const out = all.filter((each) => !log.shownMessage(each)).length;
    parts.wait.draw({ count, out });
    parts.sideWait.draw({ count, out });
    drawFilter();
    parts.none.hidden = count > 0;
    parts.agents.replaceChildren(...[...log.peers].map(([ref, phase]) => {
      const row = press("", "", () => sheet.open(`agent:${ref}`, row));
      row.append(agentMark(doc, ref, { hue }), h("span", "nk-room-agent"), stateChip(doc, phase, own(words.phase, phase) || phase));
      row.children[1].append(agentName(doc, ref));
      row.dataset.ref = ref;
      return h("li", "", row);
    }));
  }

  // ---- The conversation: what the log says is drawn, made of the nodes that are there.
  const sentBy = (message) => ({ from: message.from, who: whoOf(message), app: message.app, unattended: message.unattended, through: message.through });
  const dataOf = (message) => ({
    id: message.id, ...sentBy(message), via: message.via, kind: message.kind, text: message.text, when: time(message.at), at: message.at, to: message.to, toWho: partyOf(message.to),
    resources: listOf(message.resources), issue: message.issue, minutes: message.minutes, waits: message.waits, whole: opened.has(message.id),
    ...(message.kind === "ask" ? { ask: log.askOf(message.id) || "unknown" } : {}), ...(message.kind === "claim" ? { claim: claimOf(message.id) } : {}),
  });
  // Who sent the message of an id, and when, as its link says it; null for one that is not held.
  const knownOf = (id) => {
    const message = log.message(id);
    return message ? { ...sentBy(message), when: time(message.at) } : null;
  };
  const claimOf = (id) => {
    const found = log.claimOf(id);
    // One whose end nobody saw wears no word.
    return found ? { state: found.state, when: found.at ? time(found.at) : "" } : { state: "unknown" };
  };
  const standOf = (message) => (message?.kind === "ask" ? log.askOf(message.id) : message?.kind === "claim" ? JSON.stringify(claimOf(message.id)) : "");
  // A text opened whole at the end leaves the reader above it, though nothing was scrolled.
  function onWhole(id, whole) {
    opened[whole ? "add" : "delete"](id);
    shutBy[whole ? "delete" : "add"](id);
    follows = follows && atEnd();
    drawPill();
  }
  function made(row) {
    const { message, peer } = row.entry;
    if (message) {
      const of = row.of && { ...sentBy(row.of), text: row.of.text.slice(0, 200) };
      return surfaceOf(doc, { ...dataOf(message), ...(of ? { answers: of } : {}) }, { lang, hue, lead: follow, known: knownOf, replies: row.answers.map(dataOf), onWhole, open: (id, from) => sheet.open(`message:${id}`, from), details: (ref, from) => sheet.open(`agent:${ref}`, from) });
    }
    if (peer) {
      return presence(doc, { id: row.key, from: peer.agent, state: peer.phase === "away" ? "left" : "came", when: time(peer.at), at: peer.at }, { lang, hue });
    }
    const line = h("li", "nk-room-gap", glyph("attention"), h("span", "", words.gap));
    line.dataset.id = row.key;
    return line;
  }
  function draw(row) {
    const had = drawn.get(row.key);
    const { message } = row.entry;
    const stand = standOf(message);
    const kept = had && had.answers.every((id, at) => row.answers[at]?.id === id);
    if (!kept) {
      const fresh = made(row);
      had?.node.replaceWith(fresh);
      drawn.set(row.key, { node: fresh, answers: row.answers.map((each) => each.id), stand });
      return fresh;
    }
    row.answers.slice(had.answers.length).forEach((each) => answer(had.node, dataOf(each)));
    had.answers = row.answers.map((each) => each.id);
    if (stand !== had.stand) {
      had.stand = stand;
      if (message.kind === "ask") {
        setAsk(had.node, stand);
      } else {
        const { state: now, when } = claimOf(message.id);
        setClaim(had.node, now, when);
      }
    }
    return had.node;
  }
  const dividers = new Map();
  function divider(key, make) {
    if (!dividers.has(key)) {
      dividers.set(key, make());
    }
    return dividers.get(key);
  }
  function drawList() {
    const rows = log.rows();
    owners = owners || log.manyOwners(rows);
    const wanted = [];
    let day = "";
    let marked = false;
    for (const row of rows) {
      const { message, n } = row.entry;
      // A day is of the messages: who came or left was heard while this page looked.
      const on = dayOf(message?.at);
      if (on && on !== day) {
        day = on;
        wanted.push(divider(`day ${on} ${dayWord(on)}`, () => {
          const line = newDivider(doc, "new", { lang });
          line.dataset.day = "";
          line.firstChild.textContent = dayWord(on);
          line.firstChild.setAttribute("aria-label", dayWord(on));
          return line;
        }));
      }
      if (mark && !marked && n >= mark.n) {
        marked = true;
        wanted.push(divider(`new ${mark.n}`, () => newDivider(doc, mark.why, { lang })));
      }
      wanted.push(draw(row));
    }
    const keys = new Set(rows.map((row) => row.key));
    [...drawn.keys()].filter((key) => !keys.has(key)).forEach((key) => drawn.delete(key));
    // Only what is drawn can show that it is new.
    const ids = fresh.size || unseen.size ? new Set(rows.flatMap((row) => [row.key, ...row.answers.map((each) => each.id)])) : keys;
    [...fresh].filter((id) => !ids.has(id)).forEach((id) => fresh.delete(id));
    count(rows, ids);
    const nodes = new Set(wanted);
    [...parts.list.children].filter((each) => !nodes.has(each)).forEach((each) => each.remove());
    [...dividers].filter(([, each]) => !nodes.has(each)).forEach(([key]) => dividers.delete(key));
    let at = parts.list.firstChild;
    for (const each of wanted) {
      if (each === at) {
        at = at.nextSibling;
      } else {
        parts.list.insertBefore(each, at);
      }
    }
    [...parts.list.querySelectorAll("[aria-current]")].forEach((each) => each.dataset.id !== landed && each.removeAttribute("aria-current"));
    if (landed) {
      rowOf(landed)?.setAttribute("aria-current", "true");
    }
    nameLinks(parts.list);
    parts.list.hidden = !rows.length;
    drawEarlier();
    drawEmpty(rows.length);
    seekPeers();
  }
  function drawEarlier() {
    const { earlier, later, unread, unreadLater, stream: box } = parts;
    const under = !log.whole() && rests;
    if ((!log.more() && doc.activeElement === earlier) || (!under && doc.activeElement === later)) {
      box.focus({ preventScroll: true });
    }
    later.hidden = !under;
    later.setAttribute("aria-busy", String(older === "asked"));
    earlier.hidden = !log.more();
    earlier.setAttribute("aria-busy", String(older === "asked"));
    unread.hidden = older !== "failed" || !log.more();
    unreadLater.hidden = older !== "failed later" || !under;
    if (!drawn.size) {
      drawEmpty(0);
    }
  }
  // The texts are measured, then the words of the search marked: one in the lines a text hides opens it.
  function fit() {
    fitMessages(parts.list);
    const sought = search.on() && search.view().total !== null ? searchedIn(search.text()) : [];
    if (sought.length || marked) {
      findIn(parts.list, sought, (id) => shutBy.has(id));
      marked = sought.length > 0;
    }
  }
  // Of the new ones, those drawn are known by their ids, the rest are a number.
  function count(rows, ids) {
    const messages = rows.flatMap((row) => (row.entry.message ? [row.entry.message, ...row.answers] : []));
    const start = Math.min(...messages.map((each) => each.sequence));
    for (const [id, { sequence }] of unseen) {
      if (!ids.has(id)) {
        unseen.delete(id);
        // One the reader went down past was passed; one under what is drawn now waits again.
        if (sequence > start) {
          waits += 1;
          shown = Math.min(shown, sequence - 1);
        }
      }
    }
    let last = shown;
    for (const { id, sequence } of messages) {
      if (waits && sequence > shown) {
        waits -= 1;
        unseen.set(id, { sequence, over: false });
      }
      last = Math.max(last, sequence);
    }
    shown = last;
    // Nothing is under what is drawn: any other is missing, and said to be.
    waits = log.whole() ? 0 : waits;
  }
  const newOnes = () => unseen.size + waits;
  function drawEmpty(count) {
    const out = state.is === "refused" && nextOf(state.done) !== "signin" ? refusalOf(state.done, words, lang) : null;
    parts.empty.hidden = !out && (count > 0 || !read || (!filter.length && log.more()));
    const now = out ? ["lock", state.done.status === 403 ? words.denied : words.stopped, out.ask || out.why] : ["forum", ...(filter.length ? [words.emptyFilter, words.emptyFilterText] : [words.empty, words.emptyText])];
    const face = h("span", "nk-empty-icon", icon(doc, now[0]));
    face.setAttribute("aria-hidden", "true");
    parts.empty.replaceChildren(face, h("h2", "nk-empty-title", now[1]), h("p", "nk-empty-text", now[2]));
  }

  // ---- The reader's place.
  const rowsIn = () => [...parts.list.querySelectorAll("[data-id]")];
  const rowOf = (id) => rowsIn().find((each) => each.dataset.id === id) || null;
  const topOf = (each) => each.getBoundingClientRect().top;
  function toEnd() {
    parts.stream.scrollTop = parts.stream.scrollHeight;
    follows = true;
  }
  const leftOf = ({ scrollHeight, scrollTop, clientHeight }) => scrollHeight - scrollTop - clientHeight;
  const atEnd = () => leftOf(parts.stream) < NEAR && log.whole();
  // What stays where it is in a row: of one the top edge cuts, its text, for its name over it may take one line more.
  const heldIn = (row, cut) => (cut && row.querySelector(":scope > .nk-message-text")) || row;
  // Changes what is drawn. At the end it stays at the end; elsewhere the first line in sight stays where it is.
  function keep(change) {
    const { stream: box } = parts;
    const edge = topOf(box);
    const inSight = follows ? [] : rowsIn().filter((each) => each.getBoundingClientRect().bottom > edge).slice(0, 12).map((each) => {
      const cut = topOf(each) < edge;
      return [each.dataset.id, cut, topOf(heldIn(each, cut))];
    });
    change();
    fit();
    if (follows) {
      toEnd();
      return;
    }
    for (const [id, cut, was] of inSight) {
      const now = rowOf(id);
      if (now) {
        const moved = topOf(heldIn(now, cut)) - was;
        if (moved) {
          box.scrollTop += moved;
        }
        return;
      }
    }
  }
  function scrolled() {
    // The browser tells of a scroll a frame later, when the room may have been left.
    if (!parts) {
      return;
    }
    const { stream: box } = parts;
    // On a result of the search the reader is there: nothing follows the end.
    follows = atEnd() && !search.at() && !gliding;
    if (leftOf(box) < AHEAD && !log.whole()) {
      goDown();
    } else if (box.scrollTop < AHEAD && log.given() && box.scrollHeight > box.clientHeight) {
      goUp(false);
    }
    passed();
    drawPill();
  }
  // A page of the API's messages; null when it was not read, or is no longer wanted: the reader went elsewhere, or the room was left. One that failed
  // is told to `failed`.
  async function page(query, failed) {
    const mine = {};
    pending = mine;
    older = "asked";
    drawEarlier();
    const found = await asked((url) => api.get(url), { url: `${path}/messages?${query}` }, WAIT_MS);
    if (pending !== mine || !parts) {
      return null;
    }
    pending = null;
    older = "";
    if (!found.ok) {
      failed(found);
      drawEarlier();
      return null;
    }
    const [messages, previous] = [listOf(own(found.body, "messages")).filter(isMessage), own(found.body, "previous")];
    return { messages, next: own(found.body, "next"), previous: Number.isSafeInteger(previous) ? previous : null };
  }
  // What is being read is wanted no longer.
  function drop() {
    [pending, older, trouble, rests, sent, gliding] = [null, "", null, false, null, null];
    drawSearch();
  }
  const unread = () => {
    [older, opening] = ["failed", false];
    parts.news.say(words.unread);
  };
  const unreadLater = () => {
    [older, rests] = ["failed later", true];
    parts.news.say(words.unreadLater);
  };
  // Draws more over what is drawn: what this page let go is asked of the API again as the reader comes to it, and what was sent before the page by a
  // touch, or by the room as it opens. One that failed waits for a touch.
  async function goUp(touched, further = touched, pages = PAGES_MOST) {
    if (older === "asked" || (older === "failed" && !touched) || !(further ? log.more() : log.given())) {
      return;
    }
    // A touch holds the first line in sight; with no message drawn there is none to hold, and the reader is at the end.
    follows = touched ? log.whole() && !log.rows().some((row) => row.entry.message) : follows;
    let left = further ? pages : 0;
    const head = () => log.rows()[0]?.key;
    const was = head();
    for (let need = log.up(left > 0); need || (left > 0 && log.more() && head() === was); need = log.up(left > 0)) {
      if (!need) {
        continue;
      }
      const found = await page(`before=${need.before}&limit=${PAGE}`, unread);
      if (!found) {
        return;
      }
      opening = false;
      log.older(need, found.messages, found.previous);
      left = found.messages.some(log.shownMessage) ? 0 : left - 1;
    }
    if (further) {
      log.settle(follows);
    }
    keep(drawList);
    nextEnd();
  }
  // A room opens with its latest messages, whatever their age (#4560). A filter, a search or the way to an ask took the read away: it is asked again
  // once that is done, with the end drawn.
  function fill() {
    if (!opening || !log.whole()) {
      return;
    }
    const full = parts.list.offsetHeight >= parts.stream.clientHeight;
    const pages = log.fills(full, PAGES_MOST);
    opening = pages > 0 || filter.length > 0;
    if (pages) {
      goUp(false, true, pages);
    }
  }
  // The same under it, until there is enough for the window: a list that does not fill it tells of no scroll. After the most pages, or one that
  // failed, the rest waits for a touch, there or on the pill, which goes to the end; those held are drawn all the same.
  async function goDown(touched = false) {
    if (older === "asked") {
      return;
    }
    const resting = !touched && (rests || older !== "");
    let left = resting ? 0 : PAGES_MOST;
    let stopped = resting;
    let drew = false;
    do {
      const need = log.down();
      if (!need) {
        drew = true;
        keep(() => {
          drawList();
          watchNew();
        });
        continue;
      }
      if (!left) {
        if (rests && !drew) {
          return;
        }
        stopped = true;
        break;
      }
      left -= 1;
      const found = await page(`after=${need.after}`, unreadLater);
      if (!found) {
        return;
      }
      log.newer(need, found.messages, found.next);
    } while (!log.whole() && leftOf(parts.stream) < AHEAD);
    rests = stopped && !log.whole();
    keep(drawList);
  }
  // To the last one that waits, of those that show when any does; one the filter hides takes the filter away.
  async function toWaiting() {
    const all = log.waiting();
    const ask = all.findLast((each) => log.shownMessage(each)) || all.at(-1);
    if (!ask) {
      return;
    }
    // One the API alone told of has no sequence, for its message never came: held or not, it opens whole, whatever the filter.
    if (ask.sequence === undefined && !log.holds(ask.id)) {
      sheet.open(`message:${ask.id}`, parts.stream);
      return;
    }
    if (await land(log.message(ask.id), { over: 12, edge: false })) {
      sheet.open(`message:${ask.id}`, parts.stream);
    }
  }
  function go(row, over, { focus = true, glide = false } = {}) {
    follows = false;
    if (glide) {
      glideTo(row, over);
    } else {
      parts.stream.scrollTop += topOf(row) - topOf(parts.stream) - over;
    }
    if (focus) {
      row.tabIndex = -1;
      row.focus({ preventScroll: true });
    }
  }
  // Moves the list to a message, at once with reduced motion, then shows it was found. A long way starts two windows from it. What comes meanwhile may
  // stop the list on its way: it is there at the end all the same, unless the reader moved the list.
  function glideTo(row, over) {
    const { stream: box } = parts;
    const still = view.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const left = () => topOf(row) - topOf(box) - over;
    const away = left();
    const most = 2 * box.clientHeight;
    const mine = {};
    const heard = new view.AbortController();
    let taken = false;
    const end = () => {
      heard.abort();
      view.clearTimeout(late);
      if (gliding !== mine) {
        return;
      }
      if (parts && row.isConnected) {
        if (!taken) {
          box.scrollTop += left();
        }
        showFound(row);
      }
      gliding = null;
      if (parts) {
        scrolled();
      }
    };
    gliding = mine;
    if (still || Math.abs(away) > most) {
      box.scrollTop += still ? away : away - Math.sign(away) * most;
    }
    for (const name of ["wheel", "touchmove"]) {
      box.addEventListener(name, () => {
        taken = true;
        end();
      }, { passive: true, signal: heard.signal });
    }
    const late = view.setTimeout(end, still ? 0 : GLIDE_MS);
    if (!still) {
      const was = box.scrollTop;
      const to = Math.max(0, Math.min(was + left(), box.scrollHeight - box.clientHeight));
      // A step of the scroll before this one tells of its end too.
      box.addEventListener("scrollend", () => Math.abs(box.scrollTop - to) < 2 && end(), { signal: heard.signal });
      box.scrollTo({ top: to, behavior: "smooth" });
    }
  }
  // The messages of some agents, or of all, from the end, or from the result of the search the reader is on; led says whether it leads there.
  function setFilter(refs, led = true) {
    filter = refs;
    log.filter(filter);
    mark = null;
    landed = "";
    fromEnd();
    drawSide();
    search.filtered(led);
  }
  // Leads to a message in its place in the conversation, with an edge; one that is not held is asked of the API with those around it. Answers "" once
  // there, "gone" when the room keeps it no longer, the API's answer when it was not read, and null when the reader went elsewhere meanwhile.
  async function land(message, { over = null, edge = true, result = false, glide = false } = {}) {
    drop();
    if (!result && !log.shownMessage(message)) {
      setFilter([], false);
    }
    const { id, sequence } = message;
    log.reveal(id);
    if (!log.show(id)) {
      const need = log.around(sequence);
      let failed = null;
      landing = result ? null : need;
      const found = await page(`before=${need.before}&limit=${PAGE}`, (done) => {
        failed = done;
      });
      landing = landing === need ? null : landing;
      if (!found) {
        return failed;
      }
      log.reach(need, found.messages, found.previous);
      log.reveal(id);
      if (!log.show(id)) {
        drawEarlier();
        return "gone";
      }
      nextEnd();
    }
    landed = edge ? id : "";
    follows = false;
    if (result) {
      shutBy.delete(id);
    }
    drawList();
    fit();
    const row = rowOf(id);
    if (row) {
      go(row, over ?? Math.min(150, parts.stream.clientHeight / 4), { focus: !result, glide });
    }
    watchNew();
    drawPill();
    if (leftOf(parts.stream) < AHEAD && !log.whole()) {
      goDown();
    }
    fill();
    return "";
  }

  // ---- The search: its bar, and the reader led from one result to the next.
  async function lead(message, result) {
    const why = await land(message, { result });
    if (parts && why && (!result || search.at() === message.id)) {
      trouble = why === "gone" ? { gone: true } : { done: why, again: () => lead(message, result) };
      drawSearch();
    }
  }
  // The link in a text to another message (#4702). One that is not held is asked of the API by its id before anything moves, so with one the room keeps no
  // longer, or that the reader may not see, which the API answers alike, the reader stays where they are and is told.
  // The last touch wins: one that was still on its way to another message goes there no more.
  async function follow(id, link) {
    if (landing) {
      landing = null;
      drop();
      drawEarlier();
    }
    const mine = {};
    sent = mine;
    let message = log.holds(id) ? log.message(id) : null;
    let why = "";
    if (!message) {
      link.setAttribute("aria-busy", "true");
      const done = await asked((url) => api.get(url), { url: `${path}/messages/${encodeURIComponent(id)}` }, WAIT_MS);
      link.removeAttribute("aria-busy");
      if (!parts || sent !== mine) {
        return;
      }
      const found = done.ok ? own(done.body, "message") : null;
      message = isMessage(found) ? found : null;
      why = message ? "" : done.status === 404 ? "gone" : done.ok ? { ok: false, message: null } : done;
    }
    sent = null;
    why = why || await land(message, { edge: false, glide: true });
    if (!parts || !why) {
      return;
    }
    if (why === "gone") {
      snack(parts.stream, words.gone);
    } else {
      trouble = { done: why, again: () => follow(id, link) };
      drawSearch();
    }
    // The way that was given up had taken the room's first read away.
    fill();
  }
  const search = roomSearch({
    read: (query) => asked((url) => api.get(url), { url: `${path}/messages?${query}` }, WAIT_MS),
    until: () => (read ? log.newest() + 1 : null),
    shown: (message) => log.shownMessage(message),
    go: (message) => lead(message, true),
    changed: () => parts && drawSearch(),
  });
  // When it was sent, with its day when that is not today.
  const moment = (at) => (!time(at) || dayOf(at) === new Date().toDateString() ? time(at) : `${new Date(at).toLocaleDateString(lang, { day: "numeric", month: "short" })}, ${time(at)}`);
  function drawSearch() {
    const { at, total, since, more, hidden, asking, failed } = search.view();
    parts.search.node.hidden = !search.on();
    parts.search.node.setAttribute("aria-busy", String(asking));
    parts.lens.setAttribute("aria-expanded", String(search.on()));
    parts.search.draw({ at, total, since: moment(since), more, hidden });
    const wrong = failed ? { done: failed, again: () => search.again() } : trouble;
    // Drawn again, its button would drop the focus.
    if ((failed || trouble) === wrongShown) {
      return;
    }
    wrongShown = failed || trouble;
    parts.trouble.hidden = !wrong;
    if (!wrong) {
      parts.trouble.replaceChildren();
      return;
    }
    const next = wrong.gone ? "" : nextOf(wrong.done);
    const why = wrong.gone ? words.gone : wrong.done.status === 429 ? words.busy : whyOf({ ...wrong.done, message: null }, lang);
    const button = next === "again" || next === "signin" ? press("nk-refresh-retry", next === "again" ? words.retry : words.signin, () => {
      (search.on() ? parts.search.input : parts.stream).focus({ preventScroll: true });
      if (next === "signin") {
        deps.signin();
      } else {
        wrong.again();
      }
    }) : "";
    parts.trouble.replaceChildren(h("span", "", why), button);
    parts.news.say(why);
  }
  function searched(text) {
    // The same words with a space more leave alone what is read for them.
    if (search.find(text)) {
      shutBy.clear();
      drop();
      unmark();
    }
  }
  // The words that were marked, and the edge of the result, leave with them.
  function unmark() {
    if (!search.at()) {
      landed = "";
      keep(drawList);
    }
  }
  // Opens the search, or closes it when it is open: the search of the bar over the room, and the one in the room's own bar.
  function find() {
    if (search.on()) {
      shut(true);
    } else if (state.is !== "refused") {
      opener = doc.activeElement;
      search.open();
      parts.search.input.focus({ preventScroll: true });
    }
  }
  // Closed, the reader stays where they are, and the focus goes back to what opened it.
  function shut(back) {
    if (!search.on()) {
      return;
    }
    drop();
    search.close();
    parts.search.input.value = "";
    unmark();
    follows = atEnd();
    drawPill();
    if (back) {
      fill();
      (opener?.isConnected && opener !== doc.body && opener.getClientRects().length ? opener : parts.stream).focus({ preventScroll: true });
    }
    opener = null;
  }
  function fromEnd() {
    unseen.clear();
    waits = 0;
    drop();
    log.toEnd();
    drawList();
    fit();
    toEnd();
    watchNew();
    drawPill();
    fill();
  }
  function toNew(up) {
    if (search.on()) {
      shut(false);
    } else if (up) {
      const row = rowsIn().find((each) => unseen.has(each.dataset.id));
      if (row) {
        go(row, 60);
        return;
      }
    }
    landed = "";
    fromEnd();
    // The pill leaves with the focus on it.
    parts.stream.focus({ preventScroll: true });
  }
  function drawPill() {
    const top = topOf(parts.stream);
    const rows = unseen.size ? new Map(rowsIn().map((each) => [each.dataset.id, each])) : null;
    const above = unseen.size > 0 && !waits && [...unseen.keys()].every((id) => rows.has(id) && rows.get(id).getBoundingClientRect().bottom <= top);
    parts.pill.draw({ count: newOnes(), above, away: !newOnes() && (!log.whole() || (Boolean(search.at()) && leftOf(parts.stream) >= NEAR)) });
  }

  // What the reader went down past was seen, however fast; an answer that came over the reader was not.
  function passed() {
    const edge = unseen.size ? topOf(parts.stream) : 0;
    for (const row of unseen.size ? rowsIn() : []) {
      const { id } = row.dataset;
      if (unseen.has(id) && !unseen.get(id).over && row.getBoundingClientRect().bottom <= edge) {
        unseen.delete(id);
      }
    }
  }
  // ---- What is new: it shows it until it was in sight for a moment.
  const fresh = new Set();
  function watchNew() {
    for (const row of fresh.size || unseen.size ? rowsIn() : []) {
      if (fresh.has(row.dataset.id) || unseen.has(row.dataset.id)) {
        parts.eye.observe(row);
      }
    }
  }
  function sighted(seen) {
    for (const { target, isIntersecting } of seen) {
      const { id } = target.dataset;
      view.clearTimeout(seeing.get(id));
      seeing.delete(id);
      if (isIntersecting) {
        seeing.set(id, view.setTimeout(() => {
          seeing.delete(id);
          parts?.eye.unobserve(target);
          fresh.delete(id);
          unseen.delete(id);
          rest(target);
          if (parts) {
            drawPill();
          }
        }, SEEN_MS));
      }
    }
  }
  // An answer's mark is on its own row, a message's on its surface.
  const markedOf = (row) => row.closest(".nk-message-answer") || row.closest(".nk-message-surface") || row;
  const rest = (row) => settle(markedOf(row));

  // ---- What comes.
  function put(events, { why = "", gap = false } = {}) {
    const start = why && why !== "first" ? { why } : null;
    const missing = gap ? log.gap() : null;
    const all = events.map((each) => log.add(each)).filter(Boolean);
    const came = all.filter(log.shown);
    const new_ = why === "first" ? [] : came.filter((each) => each.message);
    const away = !follows;
    // The line where what is new starts: over the first one that stands on its own.
    const head = missing || came.find((each) => !each.message?.re) || came[0];
    if (head && start) {
      mark = { n: head.n, why: start.why };
    } else if (away && new_.length && !newOnes() && head) {
      mark = { n: head.n, why: "new" };
    }
    waits += away ? new_.length : 0;
    const on = search.at();
    search.came(all.flatMap((each) => each.message || []));
    landed = on ? landed : search.at() || landed;
    keep(() => {
      log.grow(follows);
      drawList();
      const burst = came.length > 1;
      const rows = why === "first" ? [] : rowsIn().filter((each) => came.some((one) => one.key === each.dataset.id));
      rows.forEach((row) => arrive(markedOf(row), { burst }));
      rows.filter((row) => !fresh.has(row.dataset.id)).forEach((row) => fresh.add(row.dataset.id));
    });
    if (follows) {
      const { stream: box } = parts;
      const line = start && mark ? dividers.get(`new ${mark.n}`) : null;
      if (line) {
        // What was missed is read from its first line, not from its last.
        const top = box.scrollTop + topOf(line) - topOf(box) - 8;
        if (top < box.scrollTop) {
          box.scrollTop = top;
          follows = false;
          new_.forEach((each) => unseen.set(each.message.id, { sequence: each.message.sequence, over: false }));
        }
      }
    }
    // An answer to a message further up is not in sight, wherever the reader is.
    const answers = new Map(new_.filter((each) => each.message.re).map(({ message }) => [message.id, message.sequence]));
    if (answers.size) {
      const edge = topOf(parts.stream);
      rowsIn().filter((row) => answers.has(row.dataset.id) && row.getBoundingClientRect().bottom <= edge)
        .forEach(({ dataset: { id } }) => unseen.set(id, { sequence: answers.get(id), over: true }));
    }
    watchNew();
    // It measures, so it comes before what is drawn next: each reading after a change lays the whole page out again.
    drawPill();
    new_.forEach((each) => parts.news.add({ ask: each.message.kind === "ask" }));
    drawSide();
    drawBar();
    nextEnd();
    if (why === "first" || why === "away" || why === "paused" || all.some((each) => ASKS.includes(each.message?.kind))) {
      asks.due();
    }
    sheet.came(all.flatMap((each) => each.message || []), events.some((each) => each.event !== "message"));
  }
  // What came since the last frame is drawn once.
  function take() {
    view.cancelAnimationFrame(frame);
    frame = 0;
    const events = due;
    due = [];
    if (events.length) {
      put(events);
    }
  }
  // A claim that ends by itself says so then.
  function nextEnd() {
    view.clearTimeout(ends);
    const at = log.nextEnd();
    if (at !== null) {
      ends = view.setTimeout(() => {
        keep(drawList);
        nextEnd();
      }, Math.min(Math.max(at - Date.now(), 0) + 50, 3_600_000));
    }
  }
  function begun() {
    log = roomLog();
    log.filter(filter);
    landed = "";
    unseen.clear();
    [waits, shown] = [0, 0];
    drawn.clear();
    dividers.clear();
    mark = null;
    opening = false;
    drop();
    follows = true;
  }
  const stream = roomStream((query, signal) => api.get(`${path}/events/follow?${query}`, { signal }), {
    event(event) {
      due.push(event);
      frame = frame || view.requestAnimationFrame(take);
    },
    passed: (event) => log.pass(event),
    batch({ why, events, count, gap, anew }) {
      take();
      if (anew) {
        // Its sequences and ids start over, so nothing of the old one can stand beside it.
        begun();
        sheet.anew();
      }
      read = true;
      filled = why === "away" ? count : 0;
      view.clearTimeout(said);
      said = filled ? view.setTimeout(() => {
        filled = 0;
        drawBar();
      }, BACK_MS) : 0;
      put(events, { why: count || gap || why === "first" ? why : "", gap });
      if (why === "first" || anew) {
        log.caughtUp(stream.last() ?? 0);
        search.anew();
        keep(drawList);
        opening = true;
        fill();
      }
    },
    held(count) {
      held = count;
      if (paused) {
        drawBar();
      }
    },
    state(now) {
      const was = state.is;
      state = now;
      if (now.is === "lost" && was === "live") {
        parts.news.say(BARS[lang]?.lost || BARS.en.lost);
      } else if (now.is === "live" && was === "retrying") {
        parts.news.say(BARS[lang]?.again || BARS.en.again);
      } else if (now.is === "refused") {
        refused(now.done);
      }
      drawBar();
      deps.changed();
    },
  });
  // Who may not read them any more keeps none on the screen; a sign-in that ended keeps what was read, and asks for another.
  function refused(done) {
    take();
    asks.stop();
    if (nextOf(done) !== "signin") {
      sheet.close();
      shut(false);
      begun();
      drawList();
      drawSide();
      drawPill();
    } else {
      sheet.lost();
    }
    const { why, ask } = refusalOf(done, words, lang);
    parts.news.say([why, ask].filter(Boolean).join(" "));
  }
  const asks = asksReader({
    read: () => asked((url) => api.get(url), { url: `${path}/asks` }, WAIT_MS),
    turn: () => log.turn(),
    got(items, turn) {
      log.asked(items, turn);
      keep(drawList);
      drawPill();
      drawSide();
      sheet.changed();
    },
  });
  const sheet = roomSheet({
    h, doc, api, path, name, dataOf, whoOf, hue, known: knownOf, setFilter, written, named: drawFilter, owners: () => owners || manyOwners(log.present()), land: (message) => lead(message, false), lang: () => lang, clock: () => clock, log: () => log, filter: () => filter, asks: () => asks.due(), signin: () => deps.signin(),
    place: () => parts.stream,
    back(from) {
      // The room may have been left with the same tap that closed the sheet.
      if (!parts) {
        return;
      }
      // Drawn again meanwhile, it is found by what it opens; gone, or with no place on the screen, the conversation keeps the focus.
      const id = from.closest?.("[data-id]")?.dataset.id;
      const now = from.isConnected ? from : id ? rowOf(id)?.querySelector("button") : from.dataset?.ref ? [...parts.agents.querySelectorAll("button")].find((each) => each.dataset.ref === from.dataset.ref) : null;
      now?.focus({ preventScroll: true });
    },
  });
  const looked = () => {
    if (doc.visibilityState === "hidden") {
      take();
      stream.hold("away");
    } else {
      stream.release("away");
      stream.again();
    }
  };
  const online = () => stream.again();

  build();
  drawList();
  drawSide();
  drawBar();
  return {
    node,
    // What the shell says of it (NDS RL1, RL2): Live only while the stream is open and answers, and is not held.
    live: () => ({ on: state.is === "live" && !paused, updated: null, reading: false, failed: state.is === "refused" && nextOf(state.done) === "signin" ? "ended" : ["lost", "retrying", "refused"].includes(state.is) }),
    start() {
      doc.addEventListener("visibilitychange", looked);
      view.addEventListener("online", online);
      stream.start();
      node.focus({ preventScroll: true });
    },
    stop() {
      stream.stop();
      asks.stop();
      sheet.close();
      search.close();
      doc.removeEventListener("visibilitychange", looked);
      view.removeEventListener("online", online);
      view.cancelAnimationFrame(frame);
      [tick, ends, said, ...seeing.values()].forEach((each) => view.clearTimeout(each));
      parts.stops.forEach((stop) => stop());
      parts = null;
    },
    // The whole window was given or taken back: the first line in sight stays where it is in the stream.
    full(on) {
      if (parts && on !== full) {
        full = on;
        drawFull();
        drawBar();
      }
    },
    // The search of this room, and what its button is called.
    find,
    finds: () => (BARS[lang] || BARS.en).search,
    // In another language, or by another clock: drawn again, the reader's place kept.
    redraw(now) {
      if (now.lang === lang && JSON.stringify(now.clock) === JSON.stringify(clock)) {
        return;
      }
      ({ lang, clock } = now);
      words = wordsOf(lang);
      const edge = topOf(parts.stream);
      const held_ = follows ? null : rowsIn().find((each) => each.getBoundingClientRect().bottom > edge);
      const [id, was] = held_ ? [held_.dataset.id, topOf(held_) - edge] : [];
      dividers.clear();
      build();
      drawList();
      fit();
      drawSide();
      drawBar();
      sheet.changed();
      const row = id && rowOf(id);
      if (row) {
        parts.stream.scrollTop += topOf(row) - topOf(parts.stream) - was;
      } else {
        toEnd();
      }
      watchNew();
      drawPill();
    },
  };
}

export const live = {
  id: "live",
  icon: "play-arrow",
  // The right the API asks for it.
  verb: "get",
  // It reads and changes nothing, its button comes first, and it takes the item's pane, by view(), in place of a sheet.
  reads: true,
  leads: true,
  label: (lang) => wordsOf(lang).watch,
  offered: (object) => typeof nameIn(object) === "string",
  // What can-i is asked: whether the person reads this Room's messages, as their route asks (rooms_routes.messages_asks).
  questions: (object) => [{ verb: "get", reef: "rooms", kinds: "messages", name: nameIn(object) }],
  read: () => null,

  // The Messages card. deps.may() says what can-i answered ("yes", "no", "failed" or "asked"); deps.items(reef, plural) the objects read, or null.
  shows: (object) => typeof nameIn(object) === "string" && !valueAt(object, ".metadata.deletionTimestamp"),
  card(object, { h, lang, may, items }) {
    const words = wordsOf(lang);
    const title = h("h3", "nk-card-title", h("span", "", words.messages));
    const element = h("div", "nk-card nk-room-card", title);
    let shown = null;
    const lineOf = () => {
      const peers = items("rooms", "peers");
      const here = listOf(peers).filter((each) => isObject(each) && listOf(valueAt(each, ".spec.rooms")).includes(nameIn(object)) && valueAt(each, ".status.phase") !== "Away").length;
      return [peers ? (here ? words.here(here) : words.nobody) : "", may() === "yes" ? words.how : ""].filter(Boolean).join(" ");
    };
    function redraw() {
      const denied = may() === "no";
      const said = denied ? `${words.denied} ${words.ask}` : lineOf();
      if (said === shown) {
        return;
      }
      shown = said;
      const line = h(denied ? "div" : "p", denied ? "nk-notice" : "nk-card-foot", h("span", "", said));
      if (denied) {
        line.dataset.tone = "neutral";
      }
      element.replaceChildren(title, line);
    }
    redraw();
    return { element, redraw, end() {} };
  },
  view: liveView,
};
