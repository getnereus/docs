// What an opened Room's tabs hold (#4867, nds/patterns/item-tabs): its latest messages and who is here now, drawn by the piece `live`
// (reef-live.js), and its protocol, the piece `protocol`, in Details.
//
// The messages are read once as the Room opens and again only with a read of the screen, never by a clock of their own; Watch live is the way to see
// each as it comes. The API decides who reads them, and a refusal is said, never drawn as a Room with no messages. What a message or a protocol
// holds is untrusted: message.js shows the one as text, and textContent the other.
import { agentMark, agentName, hueIn, roomHues } from "./agent-mark.js";
import { message as surfaceOf, messageList, watchMessages } from "./message.js";
import { asked } from "./onboard.js";
import { isObject, listOf, own, valueAt } from "./reef-read.js";
import { whenOf } from "./refresh.js";
import { PROTOCOL_MOST, newRoom } from "./room-form.js";
import { roomLog } from "./room-log.js";
import { dataFrom, peersIn, whoOf } from "./room-message.js";
import { roomSheet } from "./room-sheet.js";
import { isMessage, notReady } from "./room-stream.js";
import { tableOf } from "./item-tabs.js";
import { stateChip } from "./state.js";

export const LATEST = 10;
// How many pages are read for one with a message to show: what passed between others is left out of a page, which may be empty for that.
export const PAGES_MOST = 3;
const WAIT_MS = 15_000;
// A Room not open yet (#4832) is asked again this soon, so many times, and then only with the screen's own reads.
const OPENING_MS = 3000;
const OPENINGS_MOST = 40;
const TEXT = {
  en: {
    latest: "Latest messages", last: "Latest message", lastAt: (when, who) => `Last at ${when}, from ${who}`, name: "Name", state: "State", since: "Here since", unread: "Who is here could not be read.", reads: "Reading who is here.", refused: "You have no access to who is here.", quiet: (n) => (n === 1 ? "1 agent here now" : `${n} agents here now`), nobody: "No agent here now", reading: "Reading the messages.", opening: "The room is not ready yet.", none: "It has no message you can read.", unseen: "None of its latest messages is one you can read.",
    again: "Try again", signin: "Sign in again", phase: { Ready: "Ready", Arriving: "Arriving" },
    protocol: "Protocol", every: "Every agent that joins gets it.", unset: "It has none of its own: an agent that joins gets the installation's.", change: "Edit protocol", changing: (name) => `Edit the protocol of ${name}`,
    asks: "Every agent in this room reads it, other people's agents too.", emptied: "Emptied: once saved, the agents of this room get the installation's protocol.", more: "Show all", less: "Show less",
  },
  "pt-BR": {
    latest: "Últimas mensagens", last: "Última mensagem", lastAt: (when, who) => `Última às ${when}, de ${who}`, name: "Nome", state: "Estado", since: "Aqui desde", unread: "Não foi possível ler quem está aqui.", reads: "Lendo quem está aqui.", refused: "Você não tem acesso a quem está aqui.", quiet: (n) => (n === 1 ? "1 agente aqui agora" : `${n} agentes aqui agora`), nobody: "Nenhum agente aqui agora", reading: "Lendo as mensagens.", opening: "A sala ainda não está pronta.", none: "Ela não tem mensagem que você possa ler.", unseen: "Nenhuma das últimas mensagens dela é uma que você possa ler.",
    again: "Tentar de novo", signin: "Entrar de novo", phase: { Ready: "Pronto", Arriving: "Chegando" },
    protocol: "Protocolo", every: "Todo agente que entra o recebe.", unset: "Ela não tem um próprio: o agente que entra recebe o da instalação.", change: "Editar protocolo", changing: (name) => `Editar o protocolo de ${name}`,
    asks: "Todo agente desta sala o lê, também os de outras pessoas.", emptied: "Vazio: depois de salvar, os agentes desta sala recebem o protocolo da instalação.", more: "Mostrar tudo", less: "Mostrar menos",
  },
};
const wordsOf = (lang) => (Object.hasOwn(TEXT, lang) ? TEXT[lang] : TEXT.en);

// The last messages that can be shown, oldest first, by ask(query), one answer of the API (onboard.js asked): { messages, none }, none when the
// Room has no message for this person at all; { done } for the answer that was no page; null once over() says that nobody waits for it.
export async function latestIn(ask, over = () => false) {
  let [before, left] = ["", false];
  for (let page = 1; ; page += 1) {
    const done = await ask(`limit=${LATEST}${before}`);
    if (over()) {
      return null;
    }
    const all = done.ok ? own(done.body, "messages") : null;
    if (!Array.isArray(all)) {
      return { done: done.ok ? { ok: false, message: null } : done };
    }
    const messages = all.filter(isMessage).slice(-LATEST);
    const previous = own(done.body, "previous") ?? null;
    // One of a newer API is there, though this page cannot show it.
    left ||= all.length > 0;
    if (messages.length || previous === null || !Number.isSafeInteger(previous) || page === PAGES_MOST) {
      return { messages, none: !left && previous === null };
    }
    before = `&before=${previous}`;
  }
}

// run, a promise, one at a time: however often it is asked for while one goes on, one more follows it. A slow read is so shown, not
// dropped for the next one, which would be as slow.
export function inTurn(run) {
  let [runs, due] = [false, false];
  return async () => {
    if (runs) {
      due = true;
      return;
    }
    runs = true;
    try {
      do {
        due = false;
        await run();
      } while (due);
    } finally {
      runs = false;
    }
  };
}

// The agents of a Room that are not away, by the Peers read; null when they were not.
export function hereIn(peers, room) {
  return Array.isArray(peers) ? peers.filter((each) => isObject(each) && listOf(valueAt(each, ".spec.rooms")).includes(room) && Object.hasOwn(TEXT.en.phase, valueAt(each, ".status.phase"))) : null;
}

// The Room's tabs, Messages and Peers. deps: { h, doc, api, path, lang, clock, may(), items(reef, plural), state(reef, plural) (how that list stands), link(hash, text), label(reef, plural) (a kind's name),
// answers() (how many reads of the screen were answered), reread() (reads the screen again), changed() (what the item's Overview says of it is another), signin() }; refusal(done): { why, next, ask }; how: what Watch
// live is for; label: the Messages tab's. Answers { tabs(), about(), element, redraw, end, empty() }: tabs() is [{ id, label, sub, count, line, node }], about() what Overview shows of it, { title, node } or null, and empty()
// whether the messages were read and the Room has none for this person.
export function latestCard(object, { h, doc, api, path, lang, clock, may, items, state: standing, link, label: nameOf, answers, reread, changed, signin }, { refusal, denied, how, label }) {
  const words = wordsOf(lang);
  const name = valueAt(object, ".metadata.name");
  const body = h("div", "nk-room-latest");
  const element = h("div", "nk-room-card", body);
  const side = h("div", "nk-room-here");
  const last = h("div", "nk-room-latest");
  let [log, held, none, stop] = [roomLog(), null, false, () => {}];
  // The read of the screen the messages were read with, and what is drawn.
  let [at, shown, shownHere, ended] = [undefined, null, null, false];
  let state = { is: "asked" };
  let [soon, openings] = [0, 0];

  const time = (when) => {
    const date = new Date(when);
    return Number.isNaN(date.getTime()) ? "" : date.toLocaleTimeString(lang, { ...clock, hour: "2-digit", minute: "2-digit" });
  };
  // Since when an agent is here, with its day when that is not today.
  const sinceOf = (when) => (Number.isNaN(Date.parse(when)) ? "" : whenOf(Date.parse(when), { lang, clock }));
  const peers = () => peersIn(items("rooms", "peers"), name);
  const hue = (ref) => hueIn(roomHues(peers()), ref);
  const data = (message) => dataFrom(message, { log, time });
  const known = (id) => {
    const message = log.message(id);
    return message ? { from: message.from, who: whoOf(message), app: message.app, unattended: message.unattended, through: message.through, when: time(message.at) } : null;
  };
  // A message opens in the same centred window as in Watch live (#4753), less what only the conversation has: its filter and its place in it.
  const sheet = roomSheet({
    h, doc, api, path, name, dataOf: data, whoOf, hue, known, log: () => log, lang: () => lang, clock: () => clock, filter: () => [], written: (ref) => ref, named() {}, asks() {}, signin,
    owners: () => log.manyOwners(), setFilter: null, land: null, place: () => element,
    back(from) {
      const id = from.closest?.("[data-key]")?.dataset.key;
      const now = from.isConnected ? from : [...(last.contains(from) ? last : body).querySelectorAll("[data-key]")].find((each) => each.dataset.key === id)?.querySelector("button");
      now?.focus({ preventScroll: true });
    },
  });

  const line = (text) => h("p", "nk-card-foot", text);
  const notice = (text, label = "", run = null) => {
    const node = h("div", "nk-notice", h("span", "", text));
    node.dataset.tone = "neutral";
    if (run) {
      const button = h("button", "nk-refresh-retry", label);
      button.type = "button";
      button.dataset.id = "again messages";
      button.addEventListener("click", run);
      node.append(button);
    }
    return node;
  };
  function drawn() {
    if (may() === "no" || state.is === "denied") {
      return [notice(denied)];
    }
    // Whether they may be read was not answered: nothing is being read, and a read of the screen asks it again.
    if (may() === "failed" && !held) {
      return [notice(refusal({ ok: false, message: null }).why, words.again, reread)];
    }
    // What was read before stays, under why it was not read again.
    const failed = [];
    if (state.is === "failed") {
      const { why, next } = refusal(state.done);
      failed.push(notice(why, next === "signin" ? words.signin : words.again, next === "signin" ? signin : () => read(true)));
    }
    if (!held) {
      return failed.length ? failed : [line(state.is === "opening" ? words.opening : words.reading)];
    }
    if (!held.length) {
      return [...failed, line(none ? words.none : words.unseen)];
    }
    const list = messageList(doc, words.latest);
    list.append(...held.map(surfaceIn));
    stop = watchMessages(list);
    return [...failed, list];
  }
  function surfaceIn(message) {
    const before = message.re ? log.message(message.re) : null;
    const answers = before ? { answers: { from: before.from, who: whoOf(before), app: before.app, unattended: before.unattended, through: before.through, text: before.text.slice(0, 200) } } : {};
    const surface = surfaceOf(doc, { ...data(message), ...answers }, { lang, hue, known, lead: (id, link) => sheet.open(`message:${id}`, link), open: (id, from) => sheet.open(`message:${id}`, from), details: (ref, from) => sheet.open(`agent:${ref}`, from) });
    surface.dataset.key = message.id;
    return surface;
  }
  function drawLast() {
    const list = messageList(doc, words.last);
    list.append(...(held || []).slice(-1).map(surfaceIn));
    last.replaceChildren(list);
  }
  function draw() {
    const now = JSON.stringify([may(), none, held && state.is === "asked" ? "read" : state.is, state.done?.status, held, peers()]);
    if (now === shown || ended) {
      return;
    }
    shown = now;
    // The message that had the focus keeps it, and one that is gone leaves it to the card.
    const own = [body, last].find((each) => each.contains(doc.activeElement));
    const had = own ? doc.activeElement : null;
    const key = had?.closest("[data-key]")?.dataset.key;
    const which = key ? [...had.closest("[data-key]").querySelectorAll("button, a")].indexOf(had) : -1;
    stop();
    stop = () => {};
    body.replaceChildren(...drawn());
    drawLast();
    if (had) {
      const row = [...own.querySelectorAll("[data-key]")].find((each) => each.dataset.key === key);
      element.tabIndex = -1;
      (row?.querySelectorAll("button, a")[which] || element).focus({ preventScroll: true });
    }
    sheet.changed();
  }
  const present = () => hereIn(items("rooms", "peers"), name);
  function drawHere() {
    const here = present();
    const stands = standing("rooms", "peers");
    const now = JSON.stringify([stands, here?.map((each) => [valueAt(each, ".metadata.name"), valueAt(each, ".spec.owner.name"), valueAt(each, ".spec.agent"), valueAt(each, ".status.phase"), valueAt(each, ".status.since")])]);
    if (now === shownHere) {
      return;
    }
    shownHere = now;
    if (!here?.length) {
      side.replaceChildren(line(here ? words.nobody : stands === "refused" ? words.refused : stands === "failed" ? words.unread : words.reads));
      return;
    }
    side.replaceChildren(tableOf(doc, nameOf("rooms", "peers"), [words.name, words.state, words.since], here.map((each) => {
      const ref = `${valueAt(each, ".spec.owner.name")}/${valueAt(each, ".spec.agent")}`;
      const phase = valueAt(each, ".status.phase");
      const said = h("span", "", ...[...agentName(doc, ref, { owner: true }).childNodes].flatMap((node) => [node, " "]));
      return [h("span", "nk-room-peer", agentMark(doc, ref, { hue }), link(`#/rooms/peers/${encodeURIComponent(valueAt(each, ".metadata.name"))}`, said)), stateChip(doc, phase === "Ready" ? "ready" : "pending", words.phase[phase]), sinceOf(valueAt(each, ".status.since"))];
    }), ["", "", words.since.toLowerCase()]));
  }
  // Read with the screen, what is said stays until the answer: a refusal would come and go with each read. Read by a touch, it says so.
  function read(touched = false) {
    if (touched) {
      state = { is: "asked" };
      openings = 0;
      draw();
    }
    turn();
  }
  const turn = inTurn(async () => {
    const found = ended ? null : await latestIn((query) => asked((url) => api.get(url), { url: `${path}/messages?${query}` }, WAIT_MS), () => ended);
    if (!found) {
      return;
    }
    const was = summary();
    doc.defaultView.clearTimeout(soon);
    if (found.messages) {
      openings = 0;
      [held, none, log] = [found.messages, found.none, roomLog()];
      held.forEach((message) => log.add({ event: "message", message }));
      state = { is: "read" };
    } else if (found.done.status === 403) {
      // Who may not read them any more keeps none on the screen.
      [state, held] = [{ is: "denied" }, null];
    } else if (state.is !== "denied" && notReady(found.done) && openings < OPENINGS_MOST) {
      state = { is: "opening" };
      soon = doc.defaultView.setTimeout(() => {
        openings += 1;
        at = undefined;
        redraw();
      }, OPENING_MS);
    } else if (state.is !== "denied") {
      state = { is: "failed", done: found.done };
    }
    draw();
    if (was !== summary()) {
      changed();
    }
  });
  // What Overview says of the messages: who spoke last, or why there is nothing to say.
  function latest() {
    const message = may() === "yes" && held ? held.at(-1) : null;
    return message ? words.lastAt(time(message.at), agentNameOf(message)) : empty() ? words.none : "";
  }
  const agentNameOf = (message) => message.from.split("/").at(-1);
  const summary = () => JSON.stringify([empty(), latest()]);
  const empty = () => may() === "yes" && held !== null && !held.length && none;
  function redraw() {
    drawHere();
    // Out of sight, under Watch live, nothing is asked: the draw that brings the item back asks.
    if (may() === "yes" && at !== answers() && element.getClientRects().length) {
      at = answers();
      read();
    }
    draw();
  }
  drawHere();
  draw();
  return {
    element, redraw, empty,
    tabs() {
      const here = present();
      return [
        { id: "messages", label, sub: how, count: null, line: latest(), node: element },
        { id: "peers", label: nameOf("rooms", "peers"), count: here ? here.length : null, line: here ? (here.length ? words.quiet(here.length) : words.nobody) : "", node: side },
      ];
    },
    about: () => (may() === "yes" && held?.length ? { title: words.last, node: last } : null),
    end() {
      ended = true;
      doc.defaultView.clearTimeout(soon);
      stop();
      sheet.close();
    },
  };
}

// A text this long is folded, and says so: never cut without a word.
const FOLD = { letters: 700, lines: 14 };
export const folds = (text) => text.length > FOLD.letters || text.split("\n").length > FOLD.lines;

const inBoth = (key) => ({ en: TEXT.en[key], "pt-BR": TEXT["pt-BR"][key] });

// The Room's protocol, as its agents get it. draw's deps.opened is what the person opened of this item, kept while the cards are drawn again,
// and edit(from) opens its form, null for who may not change the Room.
export const protocol = {
  id: "protocol",
  // Its own form, one page of text over the Room's: the write is the Room's, whose other fields stay as they are.
  act: "edit protocol",
  form: (form, lang) => ({
    ...form, mandates: [], act: protocol.act, compares: true, titled: wordsOf(lang).changing,
    entries: [{
      id: "protocol", path: ".spec.protocol", label: inBoth("protocol"), help: inBoth("asks"), emptied: inBoth("emptied"), example: "", control: "page", rows: 12, most: PROTOCOL_MOST, type: { type: "string", enum: [] }, options: [],
      once: false, required: false, confirm: null, cleared: null, replaced: null, link: false, from: null, to: null, none: null,
    }],
  }),
  // A new Room's form asks for it too, in a dialog of its own (#4872).
  create: newRoom,
  // It has no button of its own.
  offered: () => false,
  read(object, lang) {
    const held = valueAt(object, ".spec.protocol");
    return { title: wordsOf(lang).protocol, lang, text: typeof held === "string" ? held.trim() : "" };
  },
  draw({ text, lang }, { h, opened, edit }) {
    const words = wordsOf(lang);
    const change = edit && h("button", "nk-level-copy nk-room-change", words.change);
    if (change) {
      change.type = "button";
      change.dataset.act = protocol.act;
      change.addEventListener("click", () => edit(change));
    }
    if (!text) {
      return [h("p", "nk-card-foot", words.unset), change];
    }
    const body = h("div", "nk-room-protocol", text);
    body.dir = "auto";
    const foot = h("p", "nk-card-foot", words.every);
    if (!folds(text)) {
      return [body, foot, change];
    }
    const button = h("button", "nk-level-copy");
    button.type = "button";
    button.dataset.id = "fold protocol";
    const say = () => {
      const whole = opened.has("protocol");
      body.toggleAttribute("data-folded", !whole);
      button.setAttribute("aria-expanded", String(whole));
      button.textContent = whole ? words.less : words.more;
    };
    button.addEventListener("click", () => {
      opened[opened.has("protocol") ? "delete" : "add"]("protocol");
      say();
    });
    say();
    return [body, button, foot, change];
  },
};
