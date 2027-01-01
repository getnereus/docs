// The Home's Shortcuts card (#4854, home.js; the approved mockup docs/specs/portal-pattern/home.html): the places the person chose,
// a screen of the portal, a Project, an Environment with its state or a Room, each a tile that opens it. A place is <kind>/<name>,
// as the kind Home writes it (ADR 0051, an Organization's default home), an object by its metadata.name and a screen by what
// follows "#/" in its address: never an address, so what is kept leads nowhere else. They are kept in this browser beside the
// arrangement, per person and Organization (nereus.shortcuts.<person>.<organization>), each with the name last seen.
//
// A place whose list was read without it is gone: its tile stays, dimmed, and says so until the person removes it in Arrange. One
// whose list the person may not read, or whose Reef is not installed, says that instead; one whose list was not read stays a link.
//
// The rules are pure and run in node (test_home_shortcuts.mjs); tileNode and choosePlaces draw. Every text through textContent.
import { modal } from "./actions.js";
import { CORE_ROUTES } from "./screens.js";

export const MOST_PLACES = 24;
const NAME_LENGTH = 80;
const NAME = /^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?$/;
// A screen's own route, or a Reef's and its tab: nothing that carries an object, a query or another address. What follows a
// route of the core's is an object, or a tab of one screen, so it stands alone.
const SCREEN = /^[a-z0-9][a-z0-9-]{0,62}(\/[a-z0-9][a-z0-9-]{0,62})?$/;
const KINDS = {
  screen: { icon: "default", hash: (id) => `#/${id}` },
  project: { icon: "account-tree", hash: (id) => `#/projects/open/${encodeURIComponent(id)}` },
  environment: { icon: "cloud", hash: (id) => `#/environments/${encodeURIComponent(id)}` },
  room: { icon: "forum", hash: (id) => `#/rooms/rooms/${encodeURIComponent(id)}` },
};

const WORDS = {
  en: {
    kinds: { screen: "Screen", project: "Project", environment: "Environment", room: "Room" },
    groups: { screen: "Screens", project: "Projects", environment: "Environments", room: "Rooms" },
    gone: "Deleted, or no longer yours to see. Arrange removes it.", away: "Not available to you now. Arrange removes it.", unread: "state not read",
    title: "Shortcuts", about: `The places you open most, up to ${MOST_PLACES}.`, find: "Find a place", none: "No place has this name.", lost: "Not read.", reading: "Reading.",
    cancel: "Cancel", done: "Done", full: `${MOST_PLACES} places chosen. Take one off to choose another.`,
    add: "Add shortcut", addShort: "Shortcut", empty: "No shortcut yet. Add shortcut chooses the places.", set: (n) => (n === 1 ? "Shortcuts: 1 place." : `Shortcuts: ${n} places.`),
  },
  "pt-BR": {
    kinds: { screen: "Tela", project: "Projeto", environment: "Ambiente", room: "Sala" },
    groups: { screen: "Telas", project: "Projetos", environment: "Ambientes", room: "Salas" },
    gone: "Excluído, ou você não pode mais ver. Organizar remove.", away: "Não disponível para você agora. Organizar remove.", unread: "estado sem leitura",
    title: "Atalhos", about: `Os lugares que você mais abre, até ${MOST_PLACES}.`, find: "Buscar um lugar", none: "Nenhum lugar tem esse nome.", lost: "Sem leitura.", reading: "Lendo.",
    cancel: "Cancelar", done: "Concluir", full: `${MOST_PLACES} lugares escolhidos. Tire um para escolher outro.`,
    add: "Adicionar atalho", addShort: "Atalho", empty: "Nenhum atalho ainda. Adicionar atalho escolhe os lugares.", set: (n) => (n === 1 ? "Atalhos: 1 lugar." : `Atalhos: ${n} lugares.`),
  },
};
export const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

// ---- What is kept: [{ place, name }].
// <kind>/<id> as { kind, id }, or null for what is no place.
export function placeOf(place) {
  const [, kind, id] = /^([a-z]+)\/(.+)$/.exec(typeof place === "string" ? place : "") || [];
  const well = Object.hasOwn(KINDS, kind || "") && (kind === "screen" ? SCREEN : NAME).test(id);
  return well && !(kind === "screen" && id.includes("/") && CORE_ROUTES.includes(id.split("/")[0])) ? { kind, id } : null;
}
export function placesOf(kept) {
  const seen = new Set();
  return (Array.isArray(kept) ? kept : []).flatMap((each) => {
    const found = placeOf(each && each.place);
    if (!found || seen.has(each.place)) {
      return [];
    }
    seen.add(each.place);
    const name = typeof each.name === "string" ? each.name.trim().slice(0, NAME_LENGTH) : "";
    return [{ place: each.place, name: name || found.id }];
  }).slice(0, MOST_PLACES);
}
// Read through a function: the localStorage of a browser that blocks it throws when it is only named.
const browserStorage = () => globalThis.localStorage;
export function readPlaces(key, storage = browserStorage) {
  try {
    return placesOf(JSON.parse(storage().getItem(key)));
  } catch {
    return [];
  }
}
export function keepPlaces(key, places, storage = browserStorage) {
  try {
    if (places.length) {
      storage().setItem(key, JSON.stringify(places));
    } else {
      storage().removeItem(key);
    }
  } catch {
    // not kept: they still hold for this visit
  }
}
export function stepPlace(places, place, by) {
  const at = places.findIndex((each) => each.place === place);
  const to = at + by;
  if (at < 0 || to < 0 || to >= places.length) {
    return places;
  }
  const next = places.filter((each) => each.place !== place);
  next.splice(to, 0, places[at]);
  return next;
}

// ---- What the lists say of them. found: { screen, project, environment, room }, each a list read, { state: "read", items: [{ id,
// name, line, icon, chip }], has(id) for one that is there and not listed }, or { state } alone: "none" (refused, or its Reef is not installed) and "lost".
// A tile: { place, kind, name, icon, chip, href, why }, its href null and its why said when it opens nothing.
export function tilesOf(places, found, lang = "en") {
  const t = wordsOf(lang);
  return places.map(({ place, name }) => {
    const { kind, id } = placeOf(place);
    const list = found[kind] || { state: "lost" };
    const item = list.state === "read" ? list.items.find((each) => each.id === id) : null;
    const why = list.state === "none" ? t.away : list.state === "read" && !item && !(list.has && list.has(id)) ? t.gone : "";
    const line = !why && !item && kind === "environment" ? `${t.kinds[kind]} · ${t.unread}` : t.kinds[kind];
    return { place, kind, name: (item && item.name) || name, line, icon: (item && item.icon) || KINDS[kind].icon, chip: (item && item.chip) || null, href: why ? null : KINDS[kind].hash(id), why };
  });
}

// ---- The screen's pieces.
const maker = (doc) => (tag, className = "", ...inside) => {
  const node = doc.createElement(tag);
  node.className = className;
  node.append(...inside);
  return node;
};
// icon(name) draws a glyph of the portal; chip(state, word) the kit's state; link(anchor) gives it the portal's way back.
export function tileNode(doc, tile, { icon, chip, link }) {
  const h = maker(doc);
  const glyph = h("span", "home-tile-icon", icon(tile.icon));
  glyph.setAttribute("aria-hidden", "true");
  const line = h("span", "home-row-line", tile.why ? `${tile.line} · ${tile.why}` : tile.line, ...(tile.chip ? [" ", chip(tile.chip.state, tile.chip.word)] : []));
  const words = h("span", "home-tile-text", h("b", "", tile.name), " ", line);
  const node = h(tile.href ? "a" : "div", "home-tile", glyph, words);
  node.dataset.key = tile.place;
  if (tile.href) {
    node.href = tile.href;
    link(node);
  } else {
    node.toggleAttribute("data-gone", true);
  }
  return h("li", "", node);
}

// The dialog where the places are ticked, over the list of every kind: lists() gives them as tilesOf's found, more, a promise, says
// when one that was on its way came. Resolves the places after it, those on no list kept, or null when the person leaves it.
export async function choosePlaces(anchor, places, { lang, icon, lists, more = null }) {
  const doc = anchor.ownerDocument;
  const h = maker(doc);
  const t = wordsOf(lang);
  let chosen = [...places];
  const answer = await modal(anchor, (box, close) => {
    box.className = "nk-dialog home-places";
    box.setAttribute("aria-labelledby", "home-places-title");
    const title = h("h2", "nk-dialog-title", t.title);
    title.id = "home-places-title";
    const field = h("input");
    Object.assign(field, { type: "search", placeholder: t.find, autocomplete: "off" });
    field.setAttribute("aria-label", t.find);
    const glass = h("span", "nk-find-icon", icon("search"));
    const list = h("div", "home-places-list");
    const said = h("p", "nk-dialog-text");
    said.setAttribute("role", "status");
    const isFull = () => chosen.length >= MOST_PLACES;
    const limit = () => {
      said.textContent = isFull() ? t.full : t.about;
      list.querySelectorAll("input").forEach((each) => {
        each.disabled = isFull() && !each.checked;
      });
    };
    const draw = () => {
      const asked = field.value.trim().toLowerCase();
      const found = lists();
      const parts = Object.keys(KINDS).flatMap((kind) => {
        const { state, items = [] } = found[kind] || { state: "reading" };
        const shown = items.filter(({ id, name }) => `${name} ${id}`.toLowerCase().includes(asked));
        if (state === "none" || (state === "read" && !shown.length)) {
          return [];
        }
        const heading = h("h3", "", t.groups[kind]);
        if (state !== "read") {
          return [h("section", "", heading, h("p", "home-quiet", state === "lost" ? t.lost : t.reading))];
        }
        const rows = shown.map(({ id, name, line = "" }) => {
          const place = `${kind}/${id}`;
          const tick = h("input");
          Object.assign(tick, { type: "checkbox", checked: chosen.some((each) => each.place === place) });
          tick.addEventListener("change", () => {
            chosen = tick.checked ? [...chosen, { place, name: name.slice(0, NAME_LENGTH) }] : chosen.filter((each) => each.place !== place);
            limit();
          });
          return h("li", "", h("label", "", tick, h("span", "home-tile-text", h("b", "", name), " ", h("span", "home-row-line", line))));
        });
        return [h("section", "", heading, h("ul", "", ...rows))];
      });
      list.replaceChildren(...(parts.length ? parts : [h("p", "home-quiet", t.none)]));
      limit();
    };
    field.addEventListener("input", draw);
    const button = (words, act, variant, value) => {
      const node = h("button", "nk-button", words);
      node.type = "button";
      Object.assign(node.dataset, { act, variant });
      node.addEventListener("click", () => close(value));
      return node;
    };
    box.append(title, said, h("label", "nk-find", glass, field), list, h("div", "nk-dialog-actions", button(t.cancel, "cancel", "text", false), button(t.done, "done", "filled", true)));
    draw();
    if (more) {
      // The rows redraw with the focus where it was: on the field, or on the tick of the same place.
      more.then(() => {
        if (box.isConnected) {
          const at = [...list.querySelectorAll("input")].indexOf(doc.activeElement);
          draw();
          if (at >= 0) {
            list.querySelectorAll("input")[at]?.focus();
          }
        }
      });
    }
    return field;
  });
  return answer ? chosen : null;
}
