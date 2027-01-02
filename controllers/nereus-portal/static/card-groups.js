// The arrange mode of the NDS card (card.js) for cards that live in groups (#4852, nds/components/card; the approved mockup
// docs/specs/portal-pattern/home.html): a list of groups, each with an optional title and a width, and in each its cards, each
// with a size. Every group and every card is one row: a handle, its name, Move up, Move down and a menu for the rest. The handle
// is dragged by a pointer or a finger and answers the keys, and every change of place slides. The Home uses it first.
//
// A layout is { groups: [{ key, name, width, cards: [{ card, size }] }] }, with the words the kind Home uses (ADR 0051, an
// Organization's default home). key tells two groups apart while the page is open and is never kept. What is kept is the person's
// own layout whole, in this browser; with none, the screen's own shows, also one a later version changes. Beside it, later: the
// cards of the screen's own that were not offered when it was kept, which come when they are.
//
// A card may hold rows of its own (#4854, the Home's Shortcuts): inner draws them in the card's row, each moved and taken off there,
// and a button of the bar adds to them; what they hold goes with the layout through Undo.
//
// The rules above groupBoard are pure, so node runs them (test_card_groups.mjs): each gives the layout after the change, or the
// same one when nothing changed.
import { closeMenu, menu } from "./actions.js";
import { icon } from "./icons.js";

// From the narrowest to the widest, as + and - walk them.
export const WIDTHS = ["one-third", "two-thirds", "whole"];
export const MOST_GROUPS = 12;
export const MOST_CARDS = 40;
// Whether an arrangement has no room for one more, a card that waits out of sight (hidden) counted: it is kept with the others.
export const isFull = ({ layout, hidden }) => layout.groups.reduce((sum, { cards }) => sum + cards.length, hidden ? 1 : 0) >= MOST_CARDS;
const NAME_LENGTH = 40;
// <reef>/<widget>, each a name of Kubernetes: a longer one is no card.
const ID_LENGTH = 130;

export const WORDS = {
  en: {
    add: "Add widget", addShort: "Widget", newGroup: "New group", groupShort: "Group", start: "Start from", undo: "Undo", reset: "Reset layout", resetShort: "Reset", done: "Done", bar: "Arrange",
    keys: [["← ↑ → ↓", "move"], ["+ −", "size or width"], ["Del", "remove a card"], ["Ctrl Z", "undo"], ["Esc", "done"]],
    drag: "Drag to move", up: "Move up", down: "Move down", more: "More",
    move: (name) => `Move ${name}`, moveUp: (name) => `Move ${name} up`, moveDown: (name) => `Move ${name} down`, moreFor: (name) => `More for ${name}`,
    group: (at) => `Group ${at}`, noTitle: (at) => `Group ${at}, no title`, titleOf: (at) => `Title of group ${at}`, named: (name) => `the group ${name}`, unnamed: (at) => `group ${at}`,
    count: (n) => (n === 1 ? "1 card" : `${n} cards`), hint: "No card yet. Drag one here, or choose this group in a card's menu.",
    sizes: { S: "Small", M: "Medium", L: "Large" }, widths: { whole: "Whole row", "two-thirds": "Two thirds", "one-third": "One third" },
    fresh: "Move to a new group", into: (name) => `Move to ${name}`, mergeUp: "Merge into the group above", mergeDown: "Merge into the group below", remove: "Remove",
    gone: "Not available to you now",
    first: (name) => `${name} is already first.`, last: (name) => `${name} is already last.`,
    moved: (name, at, of) => `${name} moved to ${at} of ${of}.`, movedIn: (name, at, of, group) => `${name} moved to ${at} of ${of} in ${group}.`,
    resized: (name, size) => `${name} is now ${size.toLowerCase()}.`, widest: (name) => `${name} has no larger size.`, narrowest: (name) => `${name} has no smaller size.`,
    removed: (name) => `${name} removed. Undo brings it back.`, added: (name, group) => `${name} added to ${group}.`,
    merged: (name, into, n) => `${name} merged into ${into}, with its ${n === 1 ? "card" : `${n} cards`}.`,
    made: "A group was added at the top. Give it a title or leave it without one, then put cards in it.",
    titled: (at, name) => (name ? `Group ${at} is now ${name}.` : `Group ${at} has no title now.`),
    started: "Started again. Undo returns to your arrangement.", wasReset: "Layout reset. Undo brings yours back.", undone: "Undone.", nothing: "Nothing to undo.",
    kept: (name) => `Not moved. ${name} is back in its place.`, arranging: "Arranging your cards", arranged: "Done arranging",
  },
  "pt-BR": {
    add: "Adicionar widget", addShort: "Widget", newGroup: "Novo grupo", groupShort: "Grupo", start: "Começar de", undo: "Desfazer", reset: "Restaurar", resetShort: "", done: "Concluir", bar: "Organizar",
    keys: [["← ↑ → ↓", "mover"], ["+ −", "tamanho ou largura"], ["Del", "remover um cartão"], ["Ctrl Z", "desfazer"], ["Esc", "concluir"]],
    drag: "Arraste para mover", up: "Mover para cima", down: "Mover para baixo", more: "Mais",
    move: (name) => `Mover ${name}`, moveUp: (name) => `Mover ${name} para cima`, moveDown: (name) => `Mover ${name} para baixo`, moreFor: (name) => `Mais opções de ${name}`,
    group: (at) => `Grupo ${at}`, noTitle: (at) => `Grupo ${at}, sem título`, titleOf: (at) => `Título do grupo ${at}`, named: (name) => `o grupo ${name}`, unnamed: (at) => `o grupo ${at}`,
    count: (n) => (n === 1 ? "1 cartão" : `${n} cartões`), hint: "Nenhum cartão ainda. Arraste um para cá, ou escolha este grupo no menu de um cartão.",
    sizes: { S: "Pequeno", M: "Médio", L: "Grande" }, widths: { whole: "Linha inteira", "two-thirds": "Dois terços", "one-third": "Um terço" },
    fresh: "Mover para um novo grupo", into: (name) => `Mover para ${name}`, mergeUp: "Juntar ao grupo de cima", mergeDown: "Juntar ao grupo de baixo", remove: "Remover",
    gone: "Não disponível para você agora",
    first: (name) => `${name}: já é o primeiro.`, last: (name) => `${name}: já é o último.`,
    moved: (name, at, of) => `${name}: agora na posição ${at} de ${of}.`, movedIn: (name, at, of, group) => `${name}: agora na posição ${at} de ${of}, em ${group}.`,
    resized: (name, size) => `${name}: agora ${size.toLowerCase()}.`, widest: (name) => `${name}: não há tamanho maior.`, narrowest: (name) => `${name}: não há tamanho menor.`,
    removed: (name) => `${name}: removido. Desfazer traz de volta.`, added: (name, group) => `${name}: adicionado em ${group}.`,
    merged: (name, into, n) => `${name}: agora em ${into}, com ${n === 1 ? "seu cartão" : `seus ${n} cartões`}.`,
    made: "Um grupo foi adicionado no topo. Dê um título ou deixe sem, e coloque cartões nele.",
    titled: (at, name) => (name ? `Grupo ${at}: agora ${name}.` : `Grupo ${at}: agora sem título.`),
    started: "Arranjo trocado. Desfazer volta ao seu.", wasReset: "Layout restaurado. Desfazer traz o seu de volta.", undone: "Desfeito.", nothing: "Nada a desfazer.",
    kept: (name) => `Não movido. ${name}: de volta ao lugar.`, arranging: "Organizando seus cartões", arranged: "Cartões organizados",
  },
};
const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

// ---- The layout.
const isId = (value) => typeof value === "string" && value.length > 0 && value.length <= ID_LENGTH;
// The size a card takes where the one it had is not offered: the next smaller, else the smallest.
export const sizeIn = (offered, size) => {
  const all = ["S", "M", "L"];
  return !offered.length || offered.includes(size) ? size : offered.filter((each) => all.indexOf(each) < all.indexOf(size)).at(-1) || offered[0];
};
// The layout of what was kept, whatever it holds, or null when it holds none. sizes(card): the sizes a card offers, [] for one
// nobody knows, which stays with its size: its Reef may come back.
export function groupsOf(kept, sizes) {
  if (!kept || !Array.isArray(kept.groups)) {
    return null;
  }
  const seen = new Set();
  const cardOf = (each) => {
    const card = each && isId(each.card) ? each.card : "";
    if (!card || seen.has(card) || seen.size >= MOST_CARDS) {
      return [];
    }
    seen.add(card);
    return [{ card, size: sizeIn(sizes(card), ["S", "M", "L"].includes(each.size) ? each.size : "M") }];
  };
  const groups = kept.groups.filter((each) => each && typeof each === "object").slice(0, MOST_GROUPS).map((each, at) => ({
    key: `g${at + 1}`, name: typeof each.name === "string" ? each.name.trim().slice(0, NAME_LENGTH) : "", width: WIDTHS.includes(each.width) ? each.width : "whole",
    cards: (Array.isArray(each.cards) ? each.cards : []).flatMap(cardOf),
  }));
  const later = (Array.isArray(kept.later) ? kept.later : []).filter(isId).slice(0, MOST_CARDS);
  return groups.length ? { groups, ...(later.length ? { later } : {}) } : null;
}

// Read through a function: the localStorage of a browser that blocks it throws when it is only named.
const browserStorage = () => globalThis.localStorage;
export function readGroups(key, sizes, storage = browserStorage) {
  try {
    return groupsOf(JSON.parse(storage().getItem(key)), sizes);
  } catch {
    return null;
  }
}
// null forgets the person's own.
export function keepGroups(key, layout, storage = browserStorage, later = []) {
  try {
    if (layout) {
      storage().setItem(key, JSON.stringify({ groups: layout.groups.map(({ name, width, cards }) => ({ ...(name ? { name } : {}), width, cards })), ...(later.length ? { later } : {}) }));
    } else {
      storage().removeItem(key);
    }
  } catch {
    // not kept: the layout still holds for this visit
  }
}

// Where a card is: { group, at, entry }, its group's and its own place; null when it is in none.
export function whereIs(layout, card) {
  for (const [group, { cards }] of layout.groups.entries()) {
    const at = cards.findIndex((each) => each.card === card);
    if (at >= 0) {
      return { group, at, entry: cards[at] };
    }
  }
  return null;
}
const indexOf = (layout, key) => layout.groups.findIndex((each) => each.key === key);
const withCards = (layout, change) => ({ groups: layout.groups.map((each, at) => ({ ...each, cards: change(each.cards, at) })) });
const without = (layout, card) => withCards(layout, (cards) => cards.filter((each) => each.card !== card));

// A card at a place of a group, counted once the card is out of where it was.
export function put(layout, entry, group, at) {
  return withCards(without(layout, entry.card), (cards, index) => (index === group ? [...cards.slice(0, at), entry, ...cards.slice(at)] : cards));
}

// One step up or down: past its group's edge a card enters the next group, at the near end.
export function stepCard(layout, card, by) {
  const from = whereIs(layout, card);
  const to = from.at + by;
  if (to >= 0 && to < layout.groups[from.group].cards.length) {
    return put(layout, from.entry, from.group, to);
  }
  const next = layout.groups[from.group + by];
  return next ? put(layout, from.entry, from.group + by, by > 0 ? 0 : next.cards.length) : layout;
}
export function stepGroup(layout, key, by) {
  const at = indexOf(layout, key);
  if (!layout.groups[at + by]) {
    return layout;
  }
  const groups = layout.groups.filter((each) => each.key !== key);
  groups.splice(at + by, 0, layout.groups[at]);
  return { groups };
}

const changed = (layout, key, more) => ({ groups: layout.groups.map((each) => (each.key === key ? { ...each, ...more } : each)) });
export const widen = (layout, key, width) => changed(layout, key, { width });
export const rename = (layout, key, name) => changed(layout, key, { name: name.trim().slice(0, NAME_LENGTH) });
export const resize = (layout, card, size) => withCards(layout, (cards) => cards.map((each) => (each.card === card ? { ...each, size } : each)));
export const remove = without;

const freshKey = (layout) => `g${Math.max(0, ...layout.groups.map(({ key }) => Number(key.slice(1)) || 0)) + 1}`;
// A new group with no title, a whole row, at a place.
export function newGroup(layout, at = 0) {
  return layout.groups.length >= MOST_GROUPS ? layout : { groups: [...layout.groups.slice(0, at), { key: freshKey(layout), name: "", width: "whole", cards: [] }, ...layout.groups.slice(at)] };
}
// To the end of a group, or to a new one under its own.
export function sendCard(layout, card, key) {
  const from = whereIs(layout, card);
  if (key === "new") {
    const made = newGroup(layout, from.group + 1);
    return made === layout ? layout : put(made, from.entry, from.group + 1, 0);
  }
  const group = indexOf(layout, key);
  return group === from.group ? layout : put(layout, from.entry, group, layout.groups[group].cards.length);
}
// A group gives its cards to the one above it, the first to the one below; the only group stays.
export function merge(layout, key) {
  const at = indexOf(layout, key);
  const into = layout.groups[at ? at - 1 : 1];
  if (!into) {
    return layout;
  }
  const { cards } = layout.groups[at];
  const joined = changed(layout, into.key, { cards: at ? [...into.cards, ...cards] : [...cards, ...into.cards] });
  return { groups: joined.groups.filter((each) => each.key !== key) };
}

const same = (one, other) => JSON.stringify(one.groups) === JSON.stringify(other.groups);

// ---- The slide of every change of place: where each item was, the change, then each from there to its new place.
// The portal's own motion tokens (app.css): --md-sys-motion-duration-short4 and --md-sys-motion-easing-standard.
const SLIDE_MS = 200;
const EASING = "cubic-bezier(0.2, 0, 0, 1)";
// The pointer travels this far before the handle drags.
const DRAG_PX = 5;
// How far out of the groups a drop takes the item back, and how near an edge the page scrolls.
const OUT_PX = 48;
const EDGE_PX = 72;

let boards = 0;

// Draws the mode in a box. deps: lang(); cards(), every card offered now; about(card) gives { name, line, sizes }, or null for one
// that is not offered; shipped(), the screen's own layout; starts(), the layouts to start from, [{ id, label, layout }];
// now(), { layout, own } (own: whether it is the person's); change({ layout, own }), which holds and keeps it; done(), which
// leaves the mode. Gives back start(), stop(), redraw() and arranging(). inner, for a card with rows of its own: card, its id;
// words(), { add, addShort, empty, set(n) }; rows(), [{ id, name, line, icon() (its glyph), dim }]; step(id, by), remove(id) and the promise of
// add(anchor), each what now() gives after it, or null for no change. now() and change() carry what the rows are too.
// inner may have forms(), how its rows show on the screen (#4905): { title, now, chosen (null while now is only the width's), all: [{ id, label, picture(doc) }], said(id) }, and
// form(id), what now() gives after that choice: the card's row says it and its menu has it under the size.
// gallery(anchor, { placed(card), add(card), remove(card) }), for a screen that shows what it offers in a dialog of its own (#4853) in
// place of the menu of names: add and remove answer the words of what was done, "" for nothing. Resolves when it is closed.
export function groupBoard(box, deps) {
  const doc = box.ownerDocument;
  const view = doc.defaultView;
  const words = () => wordsOf(deps.lang());
  boards += 1;
  const keysId = `nk-arrange-keys-${boards}`;
  let on = false;
  let undo = [];
  let press = null;
  let drag = null;
  let landing = () => {};

  const said = doc.createElement("p");
  said.className = "nk-card-said";
  said.setAttribute("aria-live", "polite");
  box.after(said);
  // The offsets of a drag are read against it.
  box.classList.add("nk-arrange");
  // A live region speaks when its words change: the same ones again take a space at their end.
  const speak = (text) => {
    said.textContent = said.textContent === text ? `${text}\u00a0` : text;
  };

  const layout = () => deps.now().layout;
  const h = (tag, className, ...inside) => {
    const node = doc.createElement(tag);
    node.className = className;
    node.append(...inside);
    return node;
  };

  // An item is a group (g:<key>) or a card (w:<card>).
  const isGroup = (item) => item.startsWith("g:");
  const idOf = (item) => item.slice(2);
  const aboutOf = (card) => deps.about(card) || { name: card, line: words().gone, sizes: [] };
  const groupName = (group) => (group.name ? words().named(group.name) : words().unnamed(indexOf(layout(), group.key) + 1));
  const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);
  const nameOf = (item) => (isGroup(item) ? capital(groupName(layout().groups[indexOf(layout(), idOf(item))])) : aboutOf(idOf(item)).name);

  // ---- The rows.
  const control = (act, item, glyph, label, title, off = false) => {
    const node = h("button", "nk-icon-action nk-group-tool", icon(doc, glyph));
    node.type = "button";
    Object.assign(node.dataset, { act, of: item, key: `${act} ${item}` });
    node.setAttribute("aria-label", label);
    node.title = title;
    node.disabled = off;
    return node;
  };
  function tools(item, name, { first, last }) {
    const t = words();
    const handle = control("handle", item, "drag-indicator", t.move(name), t.drag);
    handle.classList.add("nk-group-handle");
    handle.setAttribute("aria-describedby", keysId);
    const more = control("more", item, "more", t.moreFor(name), t.more);
    more.setAttribute("aria-haspopup", "menu");
    more.setAttribute("aria-expanded", "false");
    return [handle, ...steps(item, name, { first, last }), more];
  }
  const steps = (item, name, { first, last }) => {
    const t = words();
    return [control("up", item, "arrow-upward", t.moveUp(name), t.up, first), control("down", item, "arrow-downward", t.moveDown(name), t.down, last)];
  };
  // The rows a card holds of its own, an item each: s:<id>.
  function innerRows() {
    const t = words();
    const all = deps.inner.rows();
    return all.length ? h("ul", "nk-group-inner", ...all.map(({ id, name, line, icon: glyph, dim }, at) => {
      const item = `s:${id}`;
      const mark = h("span", "nk-group-mark", glyph());
      const node = h("li", "nk-group-row", mark, h("span", "nk-group-words", h("b", "", name), h("span", "nk-group-line", line)),
        ...steps(item, name, { first: at === 0, last: at === all.length - 1 }), control("take", item, "delete", `${t.remove} ${name}`, t.remove));
      node.dataset.item = item;
      node.toggleAttribute("data-dim", Boolean(dim));
      return node;
    })) : h("p", "nk-group-hint", deps.inner.words().empty);
  }
  const formsOf = (card) => (deps.inner && deps.inner.card === card && deps.inner.forms ? deps.inner.forms() : null);
  function cardRow({ card, size }, edges) {
    const { name, line: about, sizes } = aboutOf(card);
    const [handle, ...rest] = tools(`w:${card}`, name, edges);
    const forms = formsOf(card);
    const line = [about, ...(sizes.length ? [words().sizes[size]] : []), ...(forms ? [forms.all.find(({ id }) => id === forms.now).label] : [])].join(" · ");
    const text = h("span", "nk-group-words", h("b", "", name), h("span", "nk-group-line", line));
    const node = h("li", "nk-card nk-group-card", h("div", "nk-group-row", handle, text, ...rest), ...(deps.inner && deps.inner.card === card ? [innerRows()] : []));
    Object.assign(node.dataset, { item: `w:${card}`, span: size });
    return node;
  }
  function groupRow(group, at, { groups }) {
    const t = words();
    const item = `g:${group.key}`;
    const last = groups.length - 1;
    const [handle, ...rest] = tools(item, groupName(group), { first: at === 0, last: at === last });
    const title = h("input", "nk-group-name");
    Object.assign(title, { type: "text", value: group.name, placeholder: t.noTitle(at + 1), maxLength: NAME_LENGTH, autocomplete: "off" });
    title.setAttribute("aria-label", t.titleOf(at + 1));
    Object.assign(title.dataset, { title: group.key, key: `title ${item}` });
    const cards = h("ul", "nk-group-cards", ...group.cards.map((each, place) => cardRow(each, { first: at === 0 && place === 0, last: at === last && place === group.cards.length - 1 })));
    const node = h("li", "nk-group", h("div", "nk-group-row", handle, title, h("span", "nk-group-count", t.count(group.cards.length)), ...rest), cards, h("p", "nk-group-hint", t.hint));
    Object.assign(node.dataset, { item, span: group.width });
    return node;
  }
  const missing = () => deps.cards().filter((card) => !whereIs(layout(), card));
  function bar() {
    const t = words();
    const button = (act, label, { short = "", glyph = "", variant = "text", off = false, opens = "" } = {}) => {
      const node = h("button", "nk-button", ...(glyph ? [icon(doc, glyph)] : []), h("span", "", label));
      node.type = "button";
      Object.assign(node.dataset, { act, key: act, variant });
      node.disabled = off;
      // On a phone a shorter word, the name whole.
      if (short) {
        node.lastChild.className = "nk-arrange-long";
        node.append(h("span", "nk-arrange-short", short));
        node.setAttribute("aria-label", label);
      }
      if (opens) {
        node.setAttribute("aria-haspopup", opens);
        if (opens === "menu") {
          node.setAttribute("aria-expanded", "false");
        }
      }
      return node;
    };
    const node = h("div", "nk-arrange-bar",
      button("add", t.add, { short: t.addShort, glyph: "add", variant: "outlined", off: !deps.gallery && !missing().length, opens: deps.gallery ? "dialog" : "menu" }),
      ...(deps.inner ? [button("inner", deps.inner.words().add, { short: deps.inner.words().addShort, glyph: "add", variant: "outlined" })] : []), button("group", t.newGroup, { short: t.groupShort, glyph: "add", variant: "outlined", off: layout().groups.length >= MOST_GROUPS }),
      button("start", t.start, { opens: "menu" }), h("span", "nk-arrange-space"), button("undo", t.undo, { off: !undo.length }), button("reset", t.reset, { short: t.resetShort }), button("done", t.done, { variant: "filled" }));
    node.setAttribute("role", "toolbar");
    node.setAttribute("aria-label", t.bar);
    return node;
  }

  const find = (key) => [...box.querySelectorAll("[data-key]")].find((each) => each.dataset.key === key);
  // The focus on a control by its key; one that is gone or off gives it to its item's handle, else to Done: never to the page.
  function focus(key) {
    const item = key.includes(" ") ? key.slice(key.indexOf(" ") + 1) : "";
    const found = [key, `handle ${item}`, "done"].map(find).find((each) => each && !each.disabled);
    if (found) {
      found.focus();
    }
  }
  const root = () => box.querySelector(".nk-groups");
  function render(key = "") {
    const now = layout();
    // A handle held while a key changed the layout is gone: so is its press.
    press = null;
    const keys = h("p", "nk-arrange-keys", ...words().keys.map(([press, does]) => h("span", "", h("kbd", "", press), ` ${does}`)));
    keys.id = keysId;
    box.replaceChildren(bar(), keys, h("ul", "nk-groups", ...now.groups.map((group, at) => groupRow(group, at, now))));
    if (key) {
      focus(key);
    }
  }

  // ---- The slide.
  const calm = () => Boolean(view.matchMedia && view.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const seen = () => new Map([...box.querySelectorAll("[data-item]")].map((each) => [each.dataset.item, each.getBoundingClientRect()]));
  // One still sliding is cut and goes on from where it is seen, so quick moves never pile up. A card moves inside its group, so
  // what its group slides is taken out of its own slide.
  function play(was, skip = "") {
    if (calm()) {
      return;
    }
    const all = [...box.querySelectorAll("[data-item]")];
    all.forEach((each) => each.getAnimations().forEach((running) => running.cancel()));
    const moved = new Map(all.map((each) => {
      const from = was.get(each.dataset.item);
      const to = each.getBoundingClientRect();
      return [each, !from ? null : !from.width && !from.height ? [0, 0] : [from.left - to.left, from.top - to.top]];
    }));
    for (const each of all) {
      const by = moved.get(each);
      const outer = each.parentElement.closest("[data-item]");
      const base = (outer && moved.get(outer)) || [0, 0];
      if (each.dataset.item === skip) {
        moved.set(each, [0, 0]);
      } else if (!by) {
        each.animate([{ opacity: 0 }, { opacity: 1 }], { duration: SLIDE_MS, easing: "linear" });
      } else if (Math.abs(by[0] - base[0]) + Math.abs(by[1] - base[1]) >= 1) {
        each.animate([{ transform: `translate(${by[0] - base[0]}px, ${by[1] - base[1]}px)` }, { transform: "none" }], { duration: SLIDE_MS, easing: EASING });
      }
    }
  }
  const slide = (act) => {
    const was = seen();
    act();
    play(was);
  };

  // ---- The changes. Every one is a step of Undo and is kept at once.
  const change = (next, key, text, own = true) => apply({ ...deps.now(), layout: next, own }, key, text);
  function apply(next, key, text) {
    undo.push(deps.now());
    deps.change(next);
    slide(() => render(key));
    speak(text);
  }
  const whereOf = (item) => {
    if (isGroup(item)) {
      return words().moved(nameOf(item), indexOf(layout(), idOf(item)) + 1, layout().groups.length);
    }
    const { group, at } = whereIs(layout(), idOf(item));
    const { cards } = layout().groups[group];
    return words().movedIn(nameOf(item), at + 1, cards.length, groupName(layout().groups[group]));
  };
  function step(item, by, act) {
    const next = (isGroup(item) ? stepGroup : stepCard)(layout(), idOf(item), by);
    if (next === layout()) {
      speak(words()[by < 0 ? "first" : "last"](nameOf(item)));
      return;
    }
    change(next, `${act} ${item}`, "");
    speak(whereOf(item));
  }
  // to: a size or a width, or how many steps from the one it has.
  function size(item, to, act) {
    const t = words();
    const all = isGroup(item) ? WIDTHS : aboutOf(idOf(item)).sizes;
    const now = isGroup(item) ? layout().groups[indexOf(layout(), idOf(item))].width : whereIs(layout(), idOf(item)).entry.size;
    const next = typeof to === "number" ? all[all.indexOf(now) + to] : to;
    if (!next || next === now) {
      if (typeof to === "number") {
        speak(t[to > 0 ? "widest" : "narrowest"](nameOf(item)));
      }
      return;
    }
    change((isGroup(item) ? widen : resize)(layout(), idOf(item), next), `${act} ${item}`, t.resized(nameOf(item), (isGroup(item) ? t.widths : t.sizes)[next]));
  }
  // A row a card holds of its own. Its button at the edge is off: the focus goes to the one that still moves it.
  const isInner = (item) => item.startsWith("s:");
  function stepInner(item, by) {
    const next = deps.inner.step(idOf(item), by);
    if (next) {
      const name = innerName(item);
      apply(next, `${by < 0 ? "up" : "down"} ${item}`, "");
      const all = deps.inner.rows();
      const at = all.findIndex(({ id }) => id === idOf(item));
      if (all.length > 1 && (at === 0 || at === all.length - 1)) {
        focus(`${at ? "up" : "down"} ${item}`);
      }
      speak(words().moved(name, at + 1, all.length));
    }
  }
  const innerName = (item) => (deps.inner.rows().find(({ id }) => id === idOf(item)) || { name: "" }).name;
  function takeInner(item) {
    const at = deps.inner.rows().findIndex(({ id }) => id === idOf(item));
    const name = innerName(item);
    const next = deps.inner.remove(idOf(item));
    if (next) {
      apply(next, "", words().removed(name));
      const left = deps.inner.rows();
      focus(left.length ? `take s:${left[Math.min(at, left.length - 1)].id}` : `handle w:${deps.inner.card}`);
    }
  }
  async function addInner(anchor) {
    const now = layout();
    const next = await deps.inner.add(anchor);
    if (next && on && layout() === now) {
      apply(next, "inner", "");
      speak(deps.inner.words().set(deps.inner.rows().length));
    }
  }
  function takeOff(item) {
    const from = whereIs(layout(), idOf(item));
    const name = nameOf(item);
    const next = remove(layout(), idOf(item));
    const { key, cards } = next.groups[from.group];
    const near = cards[Math.min(from.at, cards.length - 1)];
    change(next, near ? `handle w:${near.card}` : `handle g:${key}`, words().removed(name));
  }
  function undoLast() {
    if (!undo.length) {
      speak(words().nothing);
      return;
    }
    const had = box.contains(doc.activeElement) ? doc.activeElement.dataset.key || "" : "";
    deps.change(undo.pop());
    slide(() => render(had || "undo"));
    speak(words().undone);
  }

  // ---- The menus: what a row has no room for.
  async function more(anchor, item) {
    const t = words();
    const now = layout();
    let groups;
    if (isGroup(item)) {
      const at = indexOf(now, idOf(item));
      groups = [
        [...WIDTHS].reverse().map((width) => ({ id: `size ${width}`, label: t.widths[width], checked: now.groups[at].width === width })),
        now.groups.length > 1 ? [{ id: "merge", label: at ? t.mergeUp : t.mergeDown }] : [],
      ];
    } else {
      const { group, entry } = whereIs(now, idOf(item));
      const { sizes } = aboutOf(idOf(item));
      const forms = formsOf(idOf(item));
      groups = [
        sizes.length > 1 ? sizes.map((each) => ({ id: `size ${each}`, label: t.sizes[each], checked: each === entry.size })) : [],
        forms ? [{ id: "forms", label: forms.title, note: true }, ...forms.all.map(({ id, label, picture }) => ({ id: `form ${id}`, label, picture, checked: id === forms.now }))] : [],
        [...now.groups.flatMap((each, at) => (at === group ? [] : [{ id: `to ${each.key}`, label: t.into(each.name || t.group(at + 1)) }])), ...(now.groups.length < MOST_GROUPS ? [{ id: "to new", label: t.fresh }] : [])],
        [{ id: "remove", label: t.remove, icon: "delete", danger: true }],
      ];
    }
    const picked = await menu(anchor, groups, { long: true });
    // The mode may have ended, or the layout changed, while the menu was open.
    if (!picked || !on || layout() !== now) {
      return;
    }
    const [act, value] = [picked.split(" ")[0], picked.slice(picked.indexOf(" ") + 1)];
    if (act === "size") {
      size(item, value, "more");
    } else if (act === "form") {
      const forms = formsOf(idOf(item));
      if (value !== forms.chosen) {
        apply(deps.inner.form(value), `more ${item}`, forms.said(value));
      }
    } else if (act === "to") {
      const next = sendCard(now, idOf(item), value);
      change(next, `more ${item}`, "");
      speak(whereOf(item));
    } else if (act === "merge") {
      const at = indexOf(now, idOf(item));
      const into = now.groups[at ? at - 1 : 1];
      const [name, count] = [nameOf(item), now.groups[at].cards.length];
      change(merge(now, idOf(item)), `handle g:${into.key}`, "");
      speak(t.merged(name, groupName(layout().groups[indexOf(layout(), into.key)]), count));
    } else {
      takeOff(item);
    }
  }
  // To the end of the last group, at its smallest size. The words of what was done, "" for a Home that is full.
  function append(card, key) {
    const now = layout();
    if (whereIs(now, card) || isFull(deps.now())) {
      return "";
    }
    const last = now.groups.length - 1;
    const text = words().added(aboutOf(card).name, groupName(now.groups[last]));
    change(put(now, { card, size: aboutOf(card).sizes[0] }, last, now.groups[last].cards.length), key, text);
    return text;
  }
  async function add(anchor) {
    if (deps.gallery) {
      await deps.gallery(anchor, {
        placed: (card) => Boolean(whereIs(layout(), card)),
        add: (card) => (on ? append(card, "") : ""),
        remove: (card) => {
          const done = words().removed(aboutOf(card).name);
          change(remove(layout(), card), "", done);
          return done;
        },
      });
      // The bar was drawn again under it, so what opened it is another node now.
      if (on) {
        focus("add");
      }
      return;
    }
    const now = layout();
    const picked = await menu(anchor, [missing().map((card) => ({ id: card, label: aboutOf(card).name }))], { long: true });
    if (picked && on && layout() === now) {
      append(picked, `handle w:${picked}`);
    }
  }
  async function start(anchor) {
    const now = layout();
    const picked = await menu(anchor, [deps.starts().map(({ id, label }) => ({ id, label }))], { long: true });
    const found = picked && deps.starts().find((each) => each.id === picked);
    if (found && on && layout() === now) {
      change(found.layout, "start", words().started);
    }
  }

  const ACTS = {
    up: (node) => (isInner(node.dataset.of) ? stepInner(node.dataset.of, -1) : step(node.dataset.of, -1, "up")),
    down: (node) => (isInner(node.dataset.of) ? stepInner(node.dataset.of, 1) : step(node.dataset.of, 1, "down")),
    take: (node) => takeInner(node.dataset.of),
    inner: addInner,
    more: (node) => more(node, node.dataset.of),
    add, start,
    group: () => {
      const next = newGroup(layout());
      change(next, `title g:${next.groups[0].key}`, words().made);
    },
    undo: undoLast,
    reset: () => change(deps.shipped(), "reset", words().wasReset, false),
    done: () => deps.done(),
  };
  box.addEventListener("click", (event) => {
    const node = event.target.closest("[data-act]");
    if (node && Object.hasOwn(ACTS, node.dataset.act)) {
      ACTS[node.dataset.act](node);
    }
  });
  // A title is written in place: leaving it is one step of Undo, and no redraw takes the control being reached.
  box.addEventListener("change", (event) => {
    const key = event.target.dataset.title;
    const at = key ? indexOf(layout(), key) : -1;
    if (at < 0) {
      return;
    }
    const next = rename(layout(), key, event.target.value);
    const { name } = next.groups[at];
    event.target.value = name;
    if (name !== layout().groups[at].name) {
      undo.push(deps.now());
      deps.change({ ...deps.now(), layout: next, own: true });
      find("undo").disabled = false;
      // The names of the group's controls follow it, each in its place: the one being reached stays.
      const said = groupName(next.groups[at]);
      for (const [act, name] of [["handle", "move"], ["up", "moveUp"], ["down", "moveDown"], ["more", "moreFor"]]) {
        find(`${act} g:${key}`).setAttribute("aria-label", words()[name](said));
      }
      speak(words().titled(at + 1, name));
    }
  });

  // ---- The keys.
  const STEPS = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 };
  const GROWS = { "+": 1, "=": 1, "-": -1, _: -1 };
  function keys(event) {
    if (drag) {
      // Until it lands, the keys are the drag's: Escape takes the item back.
      event.preventDefault();
      event.stopPropagation();
      if (event.key === "Escape") {
        drop(true);
      }
      return;
    }
    const at = event.target;
    const ours = box.contains(at) || at === doc.body || at.tagName === "MAIN";
    if (!ours || event.defaultPrevented || event.isComposing) {
      return;
    }
    if (at.dataset.title) {
      // The title's own Ctrl+Z is the browser's; Enter and Escape leave it, and never the mode.
      if (event.key === "Enter" || event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        focus(`handle g:${at.dataset.title}`);
      }
      return;
    }
    if ((event.ctrlKey || event.metaKey) && !event.shiftKey && event.key.toLowerCase() === "z") {
      event.preventDefault();
      undoLast();
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey) {
      return;
    }
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      deps.done();
      return;
    }
    if (at.dataset.act !== "handle") {
      return;
    }
    const item = at.dataset.of;
    if (Object.hasOwn(STEPS, event.key)) {
      event.preventDefault();
      step(item, STEPS[event.key], "handle");
    } else if (Object.hasOwn(GROWS, event.key)) {
      event.preventDefault();
      size(item, GROWS[event.key], "handle");
    } else if (!isGroup(item) && (event.key === "Delete" || event.key === "Backspace")) {
      event.preventDefault();
      takeOff(item);
    }
  }

  // ---- The drag. The item stays in its list as the gap, a copy follows the pointer, and the others slide around the gap. A
  // group goes whole, shrunk to its title, so that it can be placed.
  const itemsIn = (list) => [...list.children].filter((each) => each.dataset.item);
  // An item's box as laid out, never in the middle of a slide.
  function boxOf(node) {
    let [left, top] = [0, 0];
    let at = node;
    for (; at && at !== box; at = at.offsetParent) {
      left += at.offsetLeft;
      top += at.offsetTop;
    }
    const frame = box.getBoundingClientRect();
    return { left: frame.left + left, top: frame.top + top, width: node.offsetWidth, height: node.offsetHeight };
  }
  const holds = ({ left, top, width, height }, { x, y }) => x >= left && x < left + width && y >= top && y < top + height;
  // What scrolls around the groups, and the edges it shows.
  function scroller() {
    for (let at = box.parentElement; at; at = at.parentElement) {
      if (at.scrollHeight > at.clientHeight + 1 && /auto|scroll/.test(view.getComputedStyle(at).overflowY)) {
        return at;
      }
    }
    return doc.scrollingElement;
  }
  const follow = () => {
    drag.ghost.style.translate = `${drag.x - drag.dx}px ${drag.y - drag.dy}px`;
  };
  function lift(event) {
    landing();
    const gap = press.handle.closest("[data-item]");
    const item = gap.dataset.item;
    if (isGroup(item)) {
      slide(() => gap.toggleAttribute("data-squash", true));
    }
    const { left, top, width, height } = gap.getBoundingClientRect();
    const ghost = gap.cloneNode(true);
    ghost.classList.add("nk-group-ghost");
    ghost.inert = true;
    ghost.setAttribute("aria-hidden", "true");
    for (const each of [ghost, ...ghost.querySelectorAll("*")]) {
      for (const name of ["item", "of", "act", "key", "title"]) {
        delete each.dataset[name];
      }
      each.removeAttribute("aria-describedby");
    }
    Object.assign(ghost.style, { width: `${width}px`, height: `${height}px` });
    drag = { item, gap, ghost, dx: Math.min(press.x - left, width - 8), dy: Math.min(press.y - top, height - 8), x: event.clientX, y: event.clientY, lock: null, out: false, frame: 0, scrolls: scroller() };
    doc.body.append(ghost);
    gap.toggleAttribute("data-gap", true);
    doc.documentElement.toggleAttribute("data-card-drag", true);
    follow();
    // Drawn once where it was, so the lift is seen.
    ghost.getBoundingClientRect();
    ghost.toggleAttribute("data-up", true);
    drag.frame = view.requestAnimationFrame(edge);
  }
  // moveBefore keeps the focus and the pointer of what it moves, where the browser has it.
  const insert = (list, node, before) => (list.moveBefore ? list.moveBefore(node, before) : list.insertBefore(node, before));
  // Where the gap goes: beside the item under the pointer; a card over a group's title or its empty room goes to that group's
  // end. An item just passed is left alone until the pointer leaves it, so a pointer at rest changes nothing.
  function place() {
    const { gap, ghost, item } = drag;
    const all = root();
    const frame = all.getBoundingClientRect();
    drag.out = drag.x < frame.left - OUT_PX || drag.x > frame.right + OUT_PX || drag.y < frame.top - OUT_PX || drag.y > frame.bottom + OUT_PX;
    ghost.toggleAttribute("data-out", drag.out);
    const over = (each) => each !== gap && holds(boxOf(each), drag);
    let hit = (isGroup(item) ? itemsIn(all) : [...all.querySelectorAll(".nk-group-cards > [data-item]")]).find(over);
    let into = null;
    if (!hit && !isGroup(item)) {
      hit = itemsIn(all).find((each) => over(each) && !each.contains(gap));
      into = hit ? hit.querySelector(".nk-group-cards") : null;
    }
    if (hit !== drag.lock) {
      drag.lock = null;
    }
    if (!hit || hit === drag.lock) {
      return;
    }
    slide(() => {
      const list = hit.parentElement;
      const kids = itemsIn(list);
      const [at, to] = [kids.indexOf(gap), kids.indexOf(hit)];
      const { left, top, width, height } = boxOf(hit);
      if (into) {
        insert(into, gap, null);
      } else if (at < 0) {
        const before = width < list.offsetWidth * 0.9 ? drag.x < left + width / 2 : drag.y < top + height / 2;
        insert(list, gap, before ? hit : hit.nextSibling);
      } else if (at < to) {
        // The others go around the gap, which holds the pointer.
        kids.slice(at + 1, to + 1).forEach((each) => list.insertBefore(each, gap));
      } else {
        const after = gap.nextSibling;
        kids.slice(to, at).forEach((each) => list.insertBefore(each, after));
      }
    });
    drag.lock = hit;
  }
  // Near an edge the page scrolls, faster the nearer.
  function edge() {
    if (!drag) {
      return;
    }
    const { scrolls, y } = drag;
    const page = scrolls === doc.scrollingElement;
    const { top, bottom } = page ? { top: 0, bottom: view.innerHeight } : scrolls.getBoundingClientRect();
    const speed = y < top + EDGE_PX ? (y - top - EDGE_PX) / 5 : y > bottom - EDGE_PX ? (y - bottom + EDGE_PX) / 5 : 0;
    const before = scrolls.scrollTop;
    scrolls.scrollTop += Math.max(-EDGE_PX / 5, Math.min(EDGE_PX / 5, speed));
    if (scrolls.scrollTop !== before) {
      place();
    }
    drag.frame = view.requestAnimationFrame(edge);
  }
  // back: the item returns to where it was, as it does when it is dropped out of the groups.
  function drop(back) {
    const { item, ghost, out, frame } = drag;
    const now = layout();
    const entries = new Map(now.groups.flatMap(({ cards }) => cards.map((each) => [each.card, each])));
    const next = back || out ? now : { groups: itemsIn(root()).map((each) => ({
      ...now.groups[indexOf(now, idOf(each.dataset.item))], cards: itemsIn(each.querySelector(".nk-group-cards")).map((card) => entries.get(idOf(card.dataset.item))),
    })) };
    drag = null;
    press = null;
    view.cancelAnimationFrame(frame);
    doc.documentElement.removeAttribute("data-card-drag");
    const was = seen();
    const flying = ghost.getBoundingClientRect();
    const moved = !same(next, now);
    if (moved) {
      undo.push(deps.now());
      deps.change({ ...deps.now(), layout: next, own: true });
    }
    render(`handle ${item}`);
    play(was, item);
    if (moved) {
      speak(whereOf(item));
    } else if (back || out) {
      speak(words().kept(nameOf(item)));
    }
    const node = [...box.querySelectorAll("[data-item]")].find((each) => each.dataset.item === item);
    if (calm() || !node) {
      ghost.remove();
      return;
    }
    // The copy settles into the item's place, then leaves.
    const to = node.getBoundingClientRect();
    node.toggleAttribute("data-gap", true);
    ghost.style.translate = `${flying.left}px ${flying.top}px`;
    ghost.getBoundingClientRect();
    ghost.toggleAttribute("data-land", true);
    ghost.removeAttribute("data-up");
    ghost.removeAttribute("data-out");
    Object.assign(ghost.style, { translate: `${to.left}px ${to.top}px`, width: `${to.width}px`, height: `${to.height}px` });
    const timer = view.setTimeout(() => landing(), SLIDE_MS + 20);
    landing = () => {
      view.clearTimeout(timer);
      ghost.remove();
      node.removeAttribute("data-gap");
      landing = () => {};
    };
  }

  box.addEventListener("pointerdown", (event) => {
    const handle = event.target.closest('[data-act="handle"]');
    if (handle && !press && event.button === 0) {
      press = { handle, pointer: event.pointerId, x: event.clientX, y: event.clientY };
    }
  });
  const isPress = (event) => press && event.pointerId === press.pointer;
  const moves = (event) => {
    if (!isPress(event)) {
      return;
    }
    if (!drag) {
      if (Math.hypot(event.clientX - press.x, event.clientY - press.y) < DRAG_PX) {
        return;
      }
      lift(event);
    }
    [drag.x, drag.y] = [event.clientX, event.clientY];
    follow();
    place();
  };
  const ends = (event) => {
    if (isPress(event)) {
      if (drag) {
        drop(event.type !== "pointerup");
      }
      press = null;
    }
  };
  // On the page and not on the handle: a handle moved to another group lets the pointer go.
  const page = [["pointermove", moves], ["pointerup", ends], ["pointercancel", ends]];

  return {
    arranging: () => on,
    start() {
      if (on) {
        return;
      }
      on = true;
      undo = [];
      box.hidden = false;
      page.forEach(([type, run]) => doc.addEventListener(type, run));
      doc.addEventListener("keydown", keys, true);
      render("done");
      speak(words().arranging);
    },
    stop() {
      if (!on) {
        return;
      }
      // A title still being written is kept: its change comes as the focus leaves it.
      if (box.contains(doc.activeElement)) {
        doc.activeElement.blur();
      }
      if (drag) {
        drop(true);
      }
      landing();
      closeMenu();
      on = false;
      press = null;
      page.forEach(([type, run]) => doc.removeEventListener(type, run));
      doc.removeEventListener("keydown", keys, true);
      box.hidden = true;
      box.replaceChildren();
      speak(words().arranged);
    },
    // In another language, or over a layout changed elsewhere; never under a drag.
    redraw() {
      if (on && !drag) {
        render(box.contains(doc.activeElement) ? doc.activeElement.dataset.key || "done" : "");
      }
    },
  };
}
