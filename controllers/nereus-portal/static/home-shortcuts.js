// The Home's Shortcuts card (#4854, home.js; the approved mockup docs/specs/portal-pattern/home.html): the places the person chose,
// a screen of the portal, a Project, an Environment with its state or a Room, each a tile that opens it. A place is <kind>/<name>,
// as the kind Home writes it (ADR 0051, an Organization's default home), an object by its metadata.name and a screen by what
// follows "#/" in its address: never an address, so what is kept leads nowhere else. They are kept in this browser beside the
// arrangement, per person and Organization (nereus.shortcuts.<person>.<organization>), each with the name last seen.
//
// A place whose list was read without it is gone: its tile stays, dimmed, and says so until the person removes it in Arrange. One
// whose list the person may not read, or whose Reef is not installed, says that instead; one whose list was not read stays a link.
//
// They show in one of three forms (#4905; the approved mockup docs/specs/portal-pattern/home-widgets.html): details, icon and name, or
// the icon alone, chosen in Arrange and kept beside them (nereus.shortcuts-form.<person>.<organization>). With none chosen, a narrow
// Home shows icon and name and a wider one details. A place has one mark in all three, so it is learnt once.
//
// The rules are pure and run in node (test_home_shortcuts.mjs); tileNode, placeNames and choosePlaces draw. Every text through textContent.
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

export const FORMS = ["details", "name", "icon"];

const WORDS = {
  en: {
    forms: { details: "Details", name: "Icon and name", icon: "Icon alone" }, showAs: "Show its places as", shownAs: (form) => `Shortcuts shown as ${form.toLowerCase()}.`,
    goneShort: "Deleted, or no longer yours", awayShort: "Not available to you now",
    kinds: { screen: "Screen", project: "Project", environment: "Environment", room: "Room" },
    groups: { screen: "Screens", project: "Projects", environment: "Environments", room: "Rooms" },
    gone: "Deleted, or no longer yours to see. Arrange removes it.", away: "Not available to you now. Arrange removes it.", unread: "state not read",
    title: "Shortcuts", about: `The places you open most, up to ${MOST_PLACES}.`, find: "Find a place", none: "No place has this name.", lost: "Not read.", reading: "Reading.",
    cancel: "Cancel", done: "Done", full: `${MOST_PLACES} places chosen. Take one off to choose another.`,
    add: "Add shortcut", addShort: "Shortcut", empty: "No shortcut yet. Add shortcut chooses the places.", set: (n) => (n === 1 ? "Shortcuts: 1 place." : `Shortcuts: ${n} places.`),
  },
  "pt-BR": {
    forms: { details: "Detalhes", name: "Ícone e nome", icon: "Só o ícone" }, showAs: "Mostrar os lugares como", shownAs: (form) => `Atalhos mostrados como ${form.toLowerCase()}.`,
    goneShort: "Excluído, ou você não pode mais ver", awayShort: "Não disponível para você agora",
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
// The form the person chose, null for none or for a word that is no form.
export function readForm(key, storage = browserStorage) {
  try {
    const kept = JSON.parse(storage().getItem(key));
    return FORMS.includes(kept) ? kept : null;
  } catch {
    return null;
  }
}
export function keepForm(key, form, storage = browserStorage) {
  try {
    if (form) {
      storage().setItem(key, JSON.stringify(form));
    } else {
      storage().removeItem(key);
    }
  } catch {
    // not kept: it still holds for this visit
  }
}
// What shows: the form chosen, or the one of the Home's width.
export const formOf = (chosen, wide) => chosen || (wide ? "details" : "name");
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
// A tile: { place, kind, name, line, icon, letters, unready, href, why, whyShort }, its href null and its why said when it opens
// nothing, letters for an object and "" for a screen, unready the word of a state that is not ready.
export function tilesOf(places, found, lang = "en") {
  const t = wordsOf(lang);
  const tiles = places.map(({ place, name }) => {
    const { kind, id } = placeOf(place);
    const list = found[kind] || { state: "lost" };
    const item = list.state === "read" ? list.items.find((each) => each.id === id) : null;
    const why = list.state === "none" ? t.away : list.state === "read" && !item && !(list.has && list.has(id)) ? t.gone : "";
    const line = !why && !item && kind === "environment" ? `${t.kinds[kind]} · ${t.unread}` : t.kinds[kind];
    const chip = (item && item.chip) || null;
    return {
      place, kind, name: (item && item.name) || name, line, icon: (item && item.icon) || KINDS[kind].icon, unready: chip && chip.state !== "ready" ? chip.word : "",
      href: why ? null : KINDS[kind].hash(id), why, whyShort: why === t.gone ? t.goneShort : why && t.awayShort,
    };
  });
  const letters = lettersOf(tiles.map(({ kind, name }) => (kind === "screen" ? null : name)));
  return tiles.map((tile, at) => ({ ...tile, letters: letters[at] }));
}
// Two letters for each name, no two alike: the first of its first two parts, or its first two; when they are taken the second letter
// moves on through the name, then through the digits and the alphabet, for two objects of one name. "" for null, a screen.
export function lettersOf(names) {
  const taken = new Set();
  return names.map((name) => {
    if (name === null) {
      return "";
    }
    const parts = name.split(/[^\p{L}\p{N}]+/u).filter(Boolean).map((part) => [...part]);
    const all = parts.flat();
    const first = all[0] || "?";
    const seconds = [parts.length > 1 ? parts[1][0] : all[1] || "", ...all.slice(2), ...all.slice(1, 2), ..."23456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"];
    const mark = seconds.map((second) => (first + second).toUpperCase()).find((each) => !taken.has(each));
    taken.add(mark);
    return mark;
  });
}

// ---- The screen's pieces.
const maker = (doc) => (tag, className = "", ...inside) => {
  const node = doc.createElement(tag);
  node.className = className;
  node.append(...inside);
  return node;
};
// The picture of a form in the card's menu, drawn as the kit draws an icon there.
const PICTURES = {
  details: "M2 4h6v6H2zM10 4h12v6H10zM2 14h6v6H2zM10 14h12v6H10z",
  name: "M2 5h5v7H2zM9.5 5h5v7h-5zM17 5h5v7h-5zM2 15h5v2H2zM9.5 15h5v2h-5zM17 15h5v2h-5z",
  icon: "M2 4h5v7H2zM9.5 4h5v7h-5zM17 4h5v7h-5zM2 13h5v7H2zM9.5 13h5v7h-5zM17 13h5v7h-5z",
};
export function formPicture(doc, form) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = doc.createElementNS(NS, "svg");
  const path = doc.createElementNS(NS, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  path.setAttribute("d", PICTURES[form]);
  svg.append(path);
  return svg;
}

// icon(name) draws a glyph of the portal; link(anchor) gives it the portal's way back. The tile is the same in the three forms: the
// list's data-form says what of it shows, and its name for a screen reader says all of it in each. A link's name starts with the
// letters of its mark: in the icon alone they are the words a person who speaks to the page sees (WCAG 2.5.3, label in name).
export function tileNode(doc, tile, { icon, link }) {
  const h = maker(doc);
  const mark = h("span", "home-tile-mark", ...(tile.letters ? [tile.letters, h("span", "home-tile-kind", icon(tile.icon))] : [icon(tile.icon)]), ...(tile.unready ? [h("span", "home-tile-dot")] : []));
  mark.setAttribute("aria-hidden", "true");
  const line = h("span", "home-row-line", tile.why ? tile.whyShort : tile.line, ...(tile.unready ? [", ", h("span", "home-tile-unready", tile.unready)] : []));
  const node = h(tile.href ? "a" : "div", "home-tile", mark, " ", h("span", "home-tile-text", h("b", "", tile.name), " ", line));
  const about = `${tile.line}${tile.unready ? `, ${tile.unready}` : ""}${tile.why ? `. ${tile.why}` : ""}`;
  Object.assign(node.dataset, { key: tile.place, about });
  node.setAttribute("aria-label", `${tile.href && tile.letters ? `${tile.letters} ` : ""}${tile.name}, ${about}`);
  if (tile.href) {
    node.href = tile.href;
    link(node);
  } else {
    node.toggleAttribute("data-gone", true);
    // It opens nothing, and the keys still reach its name.
    node.setAttribute("role", "img");
    node.tabIndex = 0;
  }
  return h("li", "", node);
}

// A place's name over its tile (#4905): on hover, on the keyboard's focus and on a long press, whose release opens nothing. Escape
// takes it away. home: the Home's section, whose tiles come and go; the answer's redrawn() is called after each draw.
const PRESS_MS = 500;
const STAYS_MS = 1500;
const PRESS_PX = 10;
export function placeNames(home) {
  const doc = home.ownerDocument;
  const h = maker(doc);
  const view = doc.defaultView;
  const tip = h("div", "home-tip");
  tip.setAttribute("role", "tooltip");
  let of = null;
  let press = null;
  let held = false;
  let going = 0;
  const tileOf = (event) => (event.target.closest ? event.target.closest(".home-tile") : null);
  const hide = () => {
    of = null;
    tip.remove();
  };
  const place = () => {
    const at = of.getBoundingClientRect();
    if (at.bottom < 0 || at.top > view.innerHeight) {
      hide();
      return;
    }
    const above = at.top - tip.offsetHeight - 6;
    tip.style.left = `${Math.max(8, Math.min(at.left + (at.width - tip.offsetWidth) / 2, doc.documentElement.clientWidth - tip.offsetWidth - 8))}px`;
    tip.style.top = `${above < 8 ? at.bottom + 6 : above}px`;
  };
  const write = (tile) => {
    of = tile;
    tip.replaceChildren(h("b", "", tile.querySelector("b").textContent), tile.dataset.about);
    // Measured at the corner: at its last place the window's edge could fold its words.
    Object.assign(tip.style, { left: "0", top: "0" });
    home.append(tip);
    place();
  };
  const show = (tile) => {
    clearTimeout(going);
    write(tile);
  };
  const drop = () => {
    clearTimeout(press && press.timer);
    press = null;
  };
  const hold = () => {
    const { tile } = press;
    drop();
    held = true;
    show(tile);
  };
  home.addEventListener("pointerover", (event) => {
    const tile = tileOf(event);
    if (tile && tile !== of && event.pointerType === "mouse") {
      show(tile);
    }
  });
  home.addEventListener("pointerout", (event) => {
    const tile = tileOf(event);
    if (tile && event.pointerType === "mouse" && !tile.contains(event.relatedTarget)) {
      hide();
    }
  });
  home.addEventListener("focusin", (event) => {
    const tile = tileOf(event);
    if (tile && tile.matches(":focus-visible")) {
      show(tile);
    }
  });
  home.addEventListener("focusout", (event) => {
    if (tileOf(event) && !held) {
      hide();
    }
  });
  home.addEventListener("pointerdown", (event) => {
    const tile = tileOf(event);
    drop();
    held = false;
    if (event.pointerType !== "mouse") {
      hide();
      if (tile) {
        press = { tile, x: event.clientX, y: event.clientY, timer: setTimeout(hold, PRESS_MS) };
      }
    }
  });
  home.addEventListener("pointermove", (event) => {
    if (press && Math.hypot(event.clientX - press.x, event.clientY - press.y) > PRESS_PX) {
      drop();
    }
  });
  for (const name of ["pointerup", "pointercancel"]) {
    home.addEventListener(name, () => {
      drop();
      if (held) {
        clearTimeout(going);
        going = setTimeout(() => {
          held = false;
          hide();
        }, STAYS_MS);
      }
    });
  }
  // The browser's own menu of a link would come on the same press.
  home.addEventListener("contextmenu", (event) => {
    if (press) {
      hold();
    }
    if (held && tileOf(event)) {
      event.preventDefault();
    }
  });
  home.addEventListener("click", (event) => {
    if (!tileOf(event)) {
      return;
    }
    // detail is 0 for a click of the keyboard, which no press made.
    if (held && event.detail) {
      event.preventDefault();
      event.stopPropagation();
    } else {
      hide();
    }
  }, true);
  doc.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && of) {
      hide();
    }
  });
  home.addEventListener("scroll", () => of && place(), true);
  return {
    redrawn() {
      const again = (tile) => [...home.querySelectorAll(".home-tile")].find(({ dataset }) => dataset.key === tile.dataset.key);
      // A press on a tile that opens nothing holds no read back: it goes on over the new one, or ends with the one that left.
      if (press) {
        const tile = again(press.tile);
        if (tile) {
          press.tile = tile;
        } else {
          drop();
        }
      }
      // A hide already due stays due.
      const same = of && again(of);
      if (same) {
        write(same);
      } else if (of) {
        hide();
      }
    },
  };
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
