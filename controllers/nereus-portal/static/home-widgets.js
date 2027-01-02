// The Home's declared widgets (#4853, ADR 0050, a Reef declares its widgets as data and the portal draws them): what a Reef's
// contract offers beside the cards home.js draws itself. GET /v1/portal/widgets gives the ones the person may read, and each one's
// read decides again. This module checks the list, reads, works out what a card says, and draws it.
//
// A declaration and an answer are untrusted: a declared key is looked up in a Map or by own properties alone, a text is cut and
// loses what hides or reorders it (logs.js's shownOf) and is drawn as text, a tone is one of four, and a path of the API is built
// only from <reef>/<list>[/<name>], of the widget's own Reef. A widget nobody here knows how to draw is left out.
//
// What is read of one path is shared by its cards. A reading is { state, at, body }: "read", "empty" (a 404), "none" (a refusal, or a
// Reef gone: no card) and "lost", which keeps the time it was last read and nothing else of it; null while it is on its way.
//
// A chart of a Nereid's own (the answer's component) is not loaded yet: the card shows the declared shape.
//
// The rules are pure and run in node (test_home_widgets.mjs); widgetNode and widgetBody draw.
import { foldToggle, foldWords } from "./card.js";
import { shownOf } from "./logs.js";
import { asked } from "./onboard.js";
import { isObject, listOf, matches, own, said, textOf, valueAt } from "./reef-read.js";
import { stateChip } from "./state.js";

export const LIST = "/v1/portal/widgets";
// How many widgets of the answer are taken, and how many reads run at a time.
export const MOST_WIDGETS = 200;
const AT_ONCE = 6;
// The list changes with a Reef or a right: no more often than this by itself. A list not read is asked again at each round.
const LIST_EVERY = 5 * 60_000;
const SIZES = ["S", "M", "L"];
export const ROWS = { S: 0, M: 3, L: 10 };
const [WORD_MOST, LINE_MOST] = [40, 200];

const NAME = "[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?";
const CARD = new RegExp(`^(${NAME})/(${NAME})$`);
const READ = new RegExp(`^(${NAME})/${NAME}(/[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)?$`);
const ID = /^[a-z]([a-z0-9-]{0,38}[a-z0-9])?$/;
const PATH = /^(\.[A-Za-z][A-Za-z0-9]*){1,8}$/;
const PLACEHOLDER = /\{([a-z][a-z0-9-]*)\}/g;
const AS = ["text", "digest", "link", "time", "duration", "size"];
const ONE = ["stat", "meter"];
const MANY = ["states", "list"];
// A tone, from the one a person looks at first, by the state that has it in the chip (state.js).
const TONES = new Map([["failed", "failed"], ["attention", "attention"], ["quiet", "quiet"], ["ok", "ready"]]);
// What the portal gives every object, as in a Reef's screen.
const BUILT_IN = ["name", "owner", "mandate", "nereid", "created"];
const OBJECT_ID = /^[a-z]{3}-[0-9a-hjkmnp-tv-z]{10}$/;

const WORDS = {
  en: {
    lost: "Not read", silent: (reef) => `The ${reef} Reef did not answer.`, listLost: "The list of widgets was not read.", lastRead: (time) => `Last read ${time}.`, retry: "Try again",
    reading: "Reading.", more: (n) => `and ${n} more`, open: (reef) => `Open ${reef}`, other: "Other",
  },
  "pt-BR": {
    lost: "Sem leitura", silent: (reef) => `O Reef ${reef} não respondeu.`, listLost: "A lista de widgets não foi lida.", lastRead: (time) => `Última leitura ${time}.`, retry: "Tentar de novo",
    reading: "Lendo.", more: (n) => `e mais ${n}`, open: (reef) => `Abrir ${reef}`, other: "Outros",
  },
};
export const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

// ---- A declaration.
function clean(value, most) {
  const text = shownOf(value.replace(/\s+/g, " ")).replace(/ +/g, " ").trim();
  // By whole characters, never through the middle of one.
  return text.length > most ? [...text].slice(0, most).join("") : text;
}
// A text in each language, null when it has none in English.
function sayingOf(value, most = LINE_MOST) {
  const text = textOf(value);
  return text && textOf(Object.fromEntries(Object.entries(text).map(([lang, each]) => [lang, clean(each, most)])));
}
// A brace that names no field is a mistake of the contract's, never a word.
// A path or a name that leads to a namespace is never shown, as in a Reef's screen (reef-screen.js).
const HIDDEN = /namespaces?$/i;
const isWhole = (text) => Object.values(text).every((each) => !/[{}]/.test(each.replace(PLACEHOLDER, "")));
const idsIn = (text) => Object.values(text).flatMap((each) => [...each.matchAll(PLACEHOLDER)].map(([, id]) => id));

function fieldOf(value) {
  const [id, path, as] = [own(value, "id"), own(value, "path"), own(value, "as")];
  if (!matches(ID, id) || !matches(PATH, path) || HIDDEN.test(id) || HIDDEN.test(path) || (as !== undefined && !AS.includes(as))) {
    return null;
  }
  const options = listOf(own(value, "options")).slice(0, 32).flatMap((each) => {
    const [of, label, tone] = [own(each, "value"), sayingOf(own(each, "label"), WORD_MOST), own(each, "tone")];
    return typeof of === "string" && label ? [{ value: of, label, tone: TONES.has(tone) ? tone : null }] : [];
  });
  return { id, path, ...(as ? { as } : {}), options };
}

// One entry of the list as the kit draws it, null for one it does not know how to.
export function widgetOf(item) {
  const [, reef] = (typeof own(item, "name") === "string" && CARD.exec(item.name)) || [];
  const [title, about, empty] = ["title", "about", "empty"].map((key) => sayingOf(own(item, key), key === "title" ? WORD_MOST : LINE_MOST));
  const [draw, read] = [own(item, "draw"), own(item, "read")];
  const sizes = SIZES.filter((size) => listOf(own(item, "sizes")).includes(size));
  const [, of, named] = (typeof read === "string" && read.length <= 253 && READ.exec(read)) || [];
  if (!reef || own(item, "reef") !== reef || !title || !about || !empty || !sizes.length || of !== reef || !(named ? ONE : MANY).includes(draw)) {
    return null;
  }
  const fields = new Map(listOf(own(item, "fields")).slice(0, 32).map(fieldOf).filter(Boolean).map((each) => [each.id, each]));
  const texts = Object.fromEntries(["figure", "unit", "line"].map((key) => [key, sayingOf(own(item, key), key === "line" ? LINE_MOST : WORD_MOST)]));
  const row = listOf(own(item, "row")).slice(0, 4).map((each) => sayingOf(each));
  const [by, state] = ["by", "state"].map((key) => fields.get(own(item, key)) || null);
  const [part, whole] = ["part", "whole"].map((key) => fields.get(own(own(item, "meter"), key)) || null);
  const known = (text) => !text || (isWhole(text) && idsIn(text).every((id) => fields.has(id)));
  const toned = (field) => field.options.length > 0 && field.options.every(({ tone }) => tone);
  const needs = {
    stat: () => texts.figure, meter: () => texts.figure && part && whole, states: () => by && toned(by),
    list: () => row.length && row.every((each) => each && isWhole(each) && idsIn(each).every((id) => BUILT_IN.includes(id) || fields.has(id))),
  };
  if (!needs[draw]() || !Object.values(texts).every(known) || (own(item, "state") !== undefined && !(state && toned(state)))) {
    return null;
  }
  const opens = own(item, "opens");
  return {
    card: item.name, reef, title, about, empty, sizes, draw, path: `/v1/${read}`, fields, ...texts, row, by, state: ONE.includes(draw) ? state : null, part, whole,
    opens: matches(ID, opens) ? opens : "", asks: draw === "list" && own(item, "asks") === true,
  };
}

// The list: { items, the widgets to draw, and about, the sentence of each card the portal draws itself }, both Maps by the card;
// null for an answer that is no list. builtIn(card): whether the name is one of the portal's own, which no Reef takes.
export function listRead(body, builtIn) {
  if (!Array.isArray(own(body, "items"))) {
    return null;
  }
  const [items, about] = [new Map(), new Map()];
  for (const item of body.items.slice(0, MOST_WIDGETS)) {
    const card = own(item, "name");
    if (builtIn(card)) {
      const text = own(item, "builtIn") === true && sayingOf(own(item, "about"));
      if (text) {
        about.set(card, text);
      }
      continue;
    }
    const found = own(item, "builtIn") === true ? null : widgetOf(item);
    if (found && !items.has(found.card)) {
      items.set(found.card, found);
    }
  }
  return { items, about };
}

export const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);
// A card the person placed while the list cannot say its words: its own name, and its Reef's. null for what is no name of one.
export function namedOf(card) {
  const [, reef, name] = CARD.exec(card) || [];
  return reef ? { reef, name: capital(name.replaceAll("-", " ")) } : null;
}

// The address of the screen a widget opens: the kind it names, else its Reef's own. has(id): whether the portal has that screen, as
// the Shortcuts ask it. The Reefs here have screens of the core's under other names. null for none.
const CORES = new Map([["environment", ["environments"]], ["tenancy", ["projects", "organizations"]], ["teams", ["teams"]], ["authentication", ["teams"]], ["core", ["status"]]]);
export function opensAt({ reef, opens }, has) {
  const cores = CORES.get(reef) || [];
  const found = [cores.includes(opens) && opens, opens && `${reef}/${opens}`, ...cores, reef].find((id) => id && has(id));
  return found ? `#/${found}` : null;
}

// ---- An answer (onboard.js's asked) as the reading of a path. many: the path is a list's.
export function readingOf(found, before, now, many) {
  const at = (before && before.at) || null;
  if (found.ok) {
    return isObject(found.body) && (!many || Array.isArray(found.body.items)) ? { state: "read", at: now, body: found.body } : { state: "lost", at, body: null };
  }
  if (found.status === 403 || found.code === "ReefMissing") {
    return { state: "none", at: null, body: null };
  }
  return found.status === 404 ? { state: "empty", at: now, body: null } : { state: "lost", at, body: null };
}

function builtInOf(object, id, context) {
  const text = (path, as) => context.valueOf(object, { path, as }, context);
  if (id === "name") {
    const name = text(".metadata.name");
    return (OBJECT_ID.test(name || "") && text(".spec.name")) || name;
  }
  if (id === "owner") {
    const [kind, owner] = [text(".spec.owner.kind"), text(".spec.owner.name") || text(".spec.owner.id")];
    return kind && owner ? `${kind} ${owner}` : null;
  }
  return id === "mandate" ? text(".status.mandate") || text(".spec.mandate") : id === "nereid" ? text(".status.nereid") : text(".metadata.creationTimestamp", "time");
}
// A text with its {id}s filled in, null when one has no value.
function filled(text, object, fields, context) {
  let whole = true;
  const line = said(text, context.lang).replace(PLACEHOLDER, (_, id) => {
    const value = fields.has(id) ? context.valueOf(object, fields.get(id), { ...context, saying: true }) : builtInOf(object, id, context);
    const shown = value === null ? "" : clean(value, LINE_MOST);
    whole = whole && shown !== "";
    return shown;
  });
  return whole ? clean(line, LINE_MOST) : null;
}
const optionOf = (object, field) => {
  const value = valueAt(object, field.path);
  return ["string", "number", "boolean"].includes(typeof value) ? field.options.find((each) => each.value === String(value)) || null : null;
};
const numberAt = (object, field) => {
  const value = field && valueAt(object, field.path);
  return Number.isFinite(value) ? value : null;
};

// What a card says of a reading: { card, name, state ("reading", "shown", "empty", "lost" or "none"), at, asks, count, figure, unit,
// line, chip: { tone, word }, share (0 to 1, the bar's), parts: [{ tone, word, count }], rows: [[line]] }. context: { lang, clock,
// valueOf }, the last one reef-screen.js's, which reads a field of a Reef's screen too.
export function faceOf(widget, reading, context) {
  const { lang } = context;
  const face = {
    card: widget.card, name: said(widget.title, lang), reef: widget.reef, draw: widget.draw, asks: widget.asks, empty: said(widget.empty, lang), state: "shown", at: reading ? reading.at : null,
    count: 0, figure: "", unit: "", line: "", chip: null, share: null, parts: [], rows: [],
  };
  const is = reading ? reading.state : "reading";
  if (is !== "read") {
    // What asks, with nothing waiting, is no card.
    return { ...face, state: is === "empty" && widget.asks ? "none" : is };
  }
  const say = (text, object) => (text && filled(text, object, widget.fields, context)) || "";
  if (ONE.includes(widget.draw)) {
    // An object of the API comes in an envelope, and an answer it computes comes bare.
    const object = isObject(own(reading.body, "object")) ? reading.body.object : reading.body;
    const figure = say(widget.figure, object);
    if (!figure) {
      return { ...face, state: "empty" };
    }
    const option = widget.state && optionOf(object, widget.state);
    const [part, whole] = [numberAt(object, widget.part), numberAt(object, widget.whole)];
    return {
      ...face, figure, unit: say(widget.unit, object), line: say(widget.line, object), chip: option && { tone: option.tone, word: said(option.label, lang) },
      share: part !== null && whole > 0 ? Math.min(1, Math.max(0, part / whole)) : null,
    };
  }
  const items = reading.body.items.filter(isObject);
  if (!items.length) {
    return { ...face, state: widget.asks ? "none" : "empty" };
  }
  const shown = { ...face, count: items.length, figure: String(items.length), unit: say(widget.unit, {}), line: say(widget.line, {}) };
  if (widget.draw === "list") {
    return { ...shown, rows: items.slice(0, ROWS.L).map((item) => widget.row.map((text) => filled(text, item, widget.fields, context)).filter(Boolean)).filter((lines) => lines.length) };
  }
  const counts = new Map();
  for (const item of items) {
    const option = optionOf(item, widget.by);
    counts.set(option, (counts.get(option) || 0) + 1);
  }
  // An item in a state the contract does not name is counted, never left out in silence.
  const parts = [...widget.by.options, null].filter((option) => counts.has(option)).map((option) => ({ tone: option ? option.tone : "quiet", word: option ? said(option.label, lang) : wordsOf(lang).other, count: counts.get(option) }));
  const worst = [...TONES.keys()].map((tone) => parts.find((each) => each.tone === tone)).find(Boolean);
  return { ...shown, parts, chip: { tone: worst.tone, word: `${worst.count} ${worst.word}` } };
}

// What the widgets that ask add to Attention (home.js's viewOf): their counts to its sum, and pending while one is on its way, when
// nobody knows yet that nothing waits. The ones not read are in unread, apart from the portal's own in lost: a Reef that does not
// answer never hides what the portal counted. nameOf(face): its name there, which says whose it is.
export function withAsks(attention, faces, nameOf = ({ name }) => name) {
  const asks = faces.filter((face) => face.asks);
  const parts = asks.filter((face) => face.state === "shown").map((face) => ({ id: face.card, name: nameOf(face), count: face.count }));
  return {
    ...attention, total: attention.total + parts.reduce((sum, { count }) => sum + count, 0), parts: [...attention.parts, ...parts],
    unread: asks.filter(({ state }) => state === "lost").map(nameOf),
    pending: asks.some(({ state }) => state === "reading"), read: attention.read || asks.some(({ state }) => state === "shown" || state === "none"),
  };
}

// ---- The reader. get: the session's; wait: how long an answer may take; builtIn(card), as listRead's; changed(), called as
// something came; values(), the promise of valueOf. What it holds lives in the page alone.
export function widgetReader({ get, wait, builtIn, changed, values, now = () => Date.now() }) {
  let list;
  let readings;
  let flying;
  let heardAt;
  let valueOf = null;
  // What was asked for the person before is not theirs now.
  let round = 0;
  const forget = () => {
    round += 1;
    list = { state: "reading", items: new Map(), about: new Map() };
    readings = new Map();
    flying = new Map();
    heardAt = 0;
  };
  forget();

  // One request of a path at a time, whoever asks for it meanwhile.
  function once(path, take) {
    if (!flying.has(path)) {
      const mine = round;
      flying.set(path, asked(get, { url: path }, wait).then(async (found) => {
        if (mine === round) {
          await take(found, () => mine === round);
        }
        if (mine === round) {
          flying.delete(path);
          changed();
        }
      }));
    }
    return flying.get(path);
  }
  const readList = () => once(LIST, async (found, still) => {
    const read = found.ok ? listRead(found.body, builtIn) : null;
    if (read && read.items.size && !valueOf) {
      valueOf = await values().catch(() => null);
    }
    if (!still()) {
      return;
    }
    if (read && (valueOf || !read.items.size)) {
      heardAt = now();
      list = { state: "read", ...read };
    } else if (list.state !== "read") {
      // One that was read before stays: each card's own read decides.
      list = { ...list, state: "lost" };
    }
  });
  const readPath = (path, many) => once(path, (found) => {
    readings.set(path, readingOf(found, readings.get(path), now(), many));
  });

  return {
    list: () => list,
    valueOf: () => valueOf,
    reading: (widget) => readings.get(widget.path) || null,
    forget,
    // A round: the list when it is due or the person asks, and the path of each widget wanted() gives, once. A path refused is
    // asked again only when the person asks, or with the list.
    async tick({ asks = false, wanted }) {
      const done = new Set();
      const listed = asks || list.state !== "read" || now() - heardAt >= LIST_EVERY;
      const run = async () => {
        const due = [...new Map(wanted().map((widget) => [widget.path, MANY.includes(widget.draw)]))].filter(([path]) => !done.has(path) && (listed || (readings.get(path) || {}).state !== "none"));
        due.forEach(([path]) => done.add(path));
        await Promise.all(Array.from({ length: Math.min(AT_ONCE, due.length) }, async () => {
          while (due.length) {
            await readPath(...due.shift());
          }
        }));
      };
      const first = run();
      if (listed) {
        await readList();
        await run();
      }
      await first;
    },
  };
}

// ---- The screen's pieces.
const maker = (doc) => (tag, className = "", ...inside) => {
  const node = doc.createElement(tag);
  node.className = className;
  node.append(...inside);
  return node;
};
export const chipOf = (doc, { tone, word }) => stateChip(doc, TONES.get(tone), word);
const LEVELS = new Map([["attention", "warning"], ["failed", "error"]]);

// The body of a card at a size, by its shape.
export function widgetBody(doc, face, size, lang) {
  const h = maker(doc);
  if (face.state === "reading") {
    const node = h("div", "home-widget", h("p", "nk-skeleton", wordsOf(lang).reading));
    node.toggleAttribute("data-loading", true);
    return [node];
  }
  if (face.state === "empty") {
    return [h("p", "home-quiet home-widget", face.empty)];
  }
  const node = h("div", "home-widget");
  if (face.draw !== "list") {
    node.append(h("p", "home-figure", h("b", "home-count", face.figure), ...(face.unit ? [" ", h("span", "home-quiet", face.unit)] : [])));
  }
  if (size !== "S" && face.share !== null) {
    const fill = h("span", "nk-meter-fill");
    fill.style.width = `${face.share * 100}%`;
    const bar = h("div", "nk-meter home-meter", fill);
    bar.dataset.level = LEVELS.get(face.chip && face.chip.tone) || "ok";
    bar.setAttribute("aria-hidden", "true");
    node.append(bar);
  }
  if (size !== "S" && face.parts.length) {
    const toned = (tag, { tone }, ...inside) => {
      const part = h(tag, "", ...inside);
      part.dataset.tone = tone;
      return part;
    };
    const bar = h("div", "home-states", ...face.parts.map((each) => {
      const part = toned("span", each);
      part.style.flexGrow = String(each.count);
      return part;
    }));
    bar.setAttribute("aria-hidden", "true");
    node.append(bar, h("ul", "home-legend", ...face.parts.map((each) => toned("li", each, `${each.word} ${each.count}`))));
  }
  if (size !== "S" && face.line) {
    node.append(h("p", "home-quiet", face.line));
  }
  const rows = face.rows.slice(0, ROWS[size]);
  if (rows.length) {
    node.append(h("ul", "home-rows", ...rows.map(([first, ...rest]) => h("li", "home-row", h("div", "home-row-text", h("b", "", first), ...rest.map((line) => h("span", "home-row-line", line)))))));
  }
  return node.childNodes.length ? [node] : [];
}

// The card, in the Home's own look: its name and its state on top, which fold it. from: the portal's own name of its Reef, a
// line under the title at every size and state (#4896): the title is the Reef's words, and may read as one of the portal's. id: the card's in the page; glyph(): what stands
// where a count was not read; when(time) writes a time; way: the link to its screen, or null. A face in the state "unlisted" is a
// card the person placed, while the list was not read.
export function widgetNode(doc, face, { from, id, size, folded, lang, when, glyph, way }) {
  const h = maker(doc);
  const t = wordsOf(lang);
  const lost = face.state === "lost" || face.state === "unlisted";
  const shown = face.state === "shown";
  const list = shown && face.draw === "list";
  const inside = h("div", "nk-card-body");
  inside.id = `${id}-body`;
  inside.hidden = folded;
  const figure = [face.figure, face.unit].filter(Boolean).join(" ");
  const summary = !folded ? (list ? face.unit : "") : list ? (face.rows[0] || [""])[0] : shown ? figure : face.state === "empty" ? face.empty : "";
  const under = h("span", "nk-card-summary", summary);
  under.hidden = !summary;
  const chip = lost ? stateChip(doc, "error", t.lost) : shown && face.chip ? chipOf(doc, face.chip) : null;
  const lead = lost ? [glyph()] : list ? [h("span", "home-count", face.figure)] : [];
  const toggle = foldToggle(doc, { open: !folded, controls: inside.id, parts: [...lead, foldWords(doc, h("span", "nk-card-name", face.name), h("span", "nk-card-summary home-from", from), under), ...(chip ? [chip] : [])] });
  Object.assign(toggle.dataset, { act: "fold", kind: face.card });
  const node = h("section", "nk-card home-card", h("div", "nk-card-head", h("h3", "nk-card-title", toggle)), inside);
  node.id = id;
  node.tabIndex = -1;
  node.toggleAttribute("data-collapsed", folded);
  if (lost) {
    const again = h("button", "nk-button", t.retry);
    again.type = "button";
    Object.assign(again.dataset, { act: "retry", kind: face.card });
    inside.append(h("div", "home-lost", h("p", "", face.state === "lost" ? t.silent(face.reef) : t.listLost), ...(face.at ? [h("p", "home-quiet", t.lastRead(when(face.at)))] : []), again));
    return node;
  }
  inside.append(...widgetBody(doc, face, size, lang));
  const more = list && size !== "S" ? face.count - Math.min(face.rows.length, ROWS[size]) : 0;
  if (size !== "S" && ((way && face.state !== "reading") || more)) {
    inside.append(h("div", "home-foot", ...(way ? [way] : []), ...(more ? [h("span", "home-quiet", t.more(more))] : [])));
  }
  return node;
}
