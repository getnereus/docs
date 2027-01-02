// The NDS card (#3631, nds/components/card; the approved mockup docs/specs/0015-usage-m3/cards.html): a screen's cards
// collapse to their header and reorder, and the layout is kept per screen in this browser (localStorage
// nereus.cards.<screen>, {order, collapsed}), as the portal's other settings are (prefs.js); in the account is #3632.
// A Reef's screen gets this module as element.cardKit. It draws its cards as kit.css's .nk-card, each a section with
// data-card (its id) and data-card-name (what the announcements call it), an h3 .nk-card-title of .nk-card-name (with an
// optional .nk-card-more, shown only expanded), .nk-card-figure hidden (the key figure, shown only collapsed) and its
// state chip, then a .nk-card-body (none: nothing to collapse), all inside one or more .nk-card-column of one grid.
// The cards of an opened item (#4429) take a .nk-card-summary after the name in the figure's place: one line under it, shown
// only collapsed (with data-stays, on the open card too), in a data-tone when it needs the person. A dot marks news of a collapsed card.
// cardBoard(box) turns them into cards that fold and move. Where the grid has one column every card sits in the first,
// in the one order; with more, each stays in its own (C4). shellTools draws the shell's part: Arrange at the end of the
// tabs' line, and the mode's bar in the tabs' place. The rules above cardBoard are pure, so node runs them (test_card.mjs).
import { icon as kitIcon } from "./icons.js";

export const WORDS = {
  en: {
    arrange: "Arrange", cards: "Arrange cards", reset: "Reset layout", done: "Done", drag: "Drag to move", up: "Move up", down: "Move down",
    moveUp: (name) => `Move ${name} up`, moveDown: (name) => `Move ${name} down`,
    handle: (name, at, of) => `Move ${name}, position ${at} of ${of}. Drag it, or press the Up and Down arrows`,
    moved: (name, at, of) => `${name} moved to position ${at} of ${of}`, collapsed: (name) => `${name} collapsed`, expanded: (name) => `${name} expanded`,
    wasReset: "Layout reset: the screen's own order, every card expanded", wasResetFolded: "Layout reset: the screen's own order",
    news: "new since you folded it", arranging: "Arranging cards", arranged: "Done arranging",
  },
  "pt-BR": {
    arrange: "Organizar", cards: "Organizar cartões", reset: "Restaurar", done: "Concluir", drag: "Arraste para mover", up: "Mover para cima", down: "Mover para baixo",
    moveUp: (name) => `Mover ${name} para cima`, moveDown: (name) => `Mover ${name} para baixo`,
    handle: (name, at, of) => `Mover ${name}, posição ${at} de ${of}. Arraste, ou use as setas para cima e para baixo`,
    moved: (name, at, of) => `${name}: agora na posição ${at} de ${of}`, collapsed: (name) => `${name}: recolhido`, expanded: (name) => `${name}: expandido`,
    wasReset: "Layout restaurado: a ordem da tela, todos os cartões expandidos", wasResetFolded: "Layout restaurado: a ordem da tela",
    news: "novidade desde que você recolheu", arranging: "Organizando os cartões", arranged: "Cartões organizados",
  },
};
const wordsOf = (lang) => WORDS[lang] || WORDS.en;

export const cardsKey = (screen) => `nereus.cards.${screen}`;

// A layout of the screen's own cards from what was kept, whatever it holds: an unknown card is dropped, one the kept order
// misses goes to the end, in the screen's order. folded: the cards the screen's own layout starts with collapsed.
export function layoutOf(kept, own, folded = []) {
  const known = (value) => (Array.isArray(value) ? [...new Set(value)].filter((id) => own.includes(id)) : []);
  return { order: [...new Set([...known(kept && kept.order), ...own])], collapsed: known(kept && Array.isArray(kept.collapsed) ? kept.collapsed : folded) };
}

// The header of a card that folds, for a board and for a card outside one (foldingCard): the button that folds it, over the body `controls` names,
// with what it says (`parts`) before its chevron.
export function foldToggle(doc, { open, controls, parts }) {
  const node = doc.createElement("button");
  node.type = "button";
  node.className = "nk-card-toggle";
  node.dataset.cardControl = "toggle";
  node.setAttribute("aria-expanded", String(open));
  node.setAttribute("aria-controls", controls);
  node.append(...parts, kitIcon(doc, "expand-more"));
  return node;
}

// The name with its one-line summary under it.
export function foldWords(doc, name, ...lines) {
  const words = doc.createElement("span");
  words.className = "nk-card-words";
  words.append(name, ...lines);
  return words;
}

// A card that folds with no board, as a window's (kit.css's .nk-window-card). Its name is there twice, one of them seen: on the button that folds it, and alone
// where the window is wide and nothing folds. Answers { node, head, body, says(name, { summary, tone, wait }) }: the node, its header, for a control at its end,
// its body, to fill, and what writes its words; wait keeps the summary's place and hides it. onFold(folded) is told what the person did.
export function foldingCard(doc, { id, folded = false, onFold = () => {} }) {
  const piece = (tag, className, ...inside) => {
    const node = doc.createElement(tag);
    node.className = className;
    node.append(...inside);
    return node;
  };
  const [name, alone, summary, body] = [piece("span", "nk-card-name"), piece("span", "nk-window-card-name"), piece("span", "nk-card-summary"), piece("div", "nk-card-body")];
  body.id = `window-card-${id}`;
  const toggle = foldToggle(doc, { open: !folded, controls: body.id, parts: [foldWords(doc, name, summary)] });
  toggle.dataset.key = `fold ${id}`;
  const head = piece("div", "nk-card-head", piece("h3", "nk-card-title", toggle, alone));
  const node = piece("section", "nk-card nk-window-card", head, body);
  node.dataset.card = id;
  const fold = () => {
    node.toggleAttribute("data-collapsed", folded);
    toggle.setAttribute("aria-expanded", String(!folded));
    summary.hidden = !folded;
  };
  toggle.addEventListener("click", () => {
    folded = !folded;
    fold();
    onFold(folded);
  });
  fold();
  return { node, head, body, says(words, { summary: under = "", tone = "", wait = false } = {}) {
    [name.textContent, alone.textContent, summary.textContent] = [words, words, under];
    summary.toggleAttribute("data-tone", Boolean(tone));
    if (tone) {
      summary.dataset.tone = tone;
    }
    summary.toggleAttribute("data-wait", wait);
  } };
}

// Read through a function: the localStorage of a browser that blocks it throws when it is only named.
const browserStorage = () => globalThis.localStorage;

export function readLayout(screen, own, storage = browserStorage, folded = []) {
  let kept = null;
  try {
    kept = JSON.parse(storage().getItem(cardsKey(screen)));
  } catch {
    // no storage, or no layout in it: the screen's own
  }
  return layoutOf(kept, own, folded);
}

// Keeps a layout; null forgets it, so the screen's own order shows, also one a later version changes.
export function keepLayout(screen, layout, storage = browserStorage) {
  try {
    if (layout) {
      storage().setItem(cardsKey(screen), JSON.stringify({ order: layout.order, collapsed: layout.collapsed }));
    } else {
      storage().removeItem(cardsKey(screen));
    }
  } catch {
    // not kept: the layout still holds for this visit
  }
}

// The order with a card at a place among some cards of it (its column's, or all of them); every other card keeps its place.
// A move past an end, or that changes nothing, gives the same order back.
export function movedTo(order, id, to, among) {
  const at = among.indexOf(id);
  if (at < 0 || to < 0 || to >= among.length || to === at) {
    return order;
  }
  const next = among.filter((each) => each !== id);
  next.splice(to, 0, id);
  return order.map((each) => (among.includes(each) ? next.shift() : each));
}

// How far a key on the handle moves its card.
export function stepOf(key) {
  return key === "ArrowUp" ? -1 : key === "ArrowDown" ? 1 : 0;
}

// The pointer travels this far before the handle drags.
const DRAG_PX = 4;
// A press whose release was lost holds the redraw at most this long; after a release, its click comes within the second.
const PRESS_MS = 5000;
const CLICK_MS = 300;

// Where a dragged piece lands: slots are the boxes of all the pieces in their one order, its own (at own) where it was, in one
// column or in several that fill one after the other. point: where the pointer is (x, y), the piece's own top and bottom under
// it, and down, whether it goes down. In its column it passes a piece once its leading edge passes the middle; in another the
// pointer does. to: its new place among the others; mark and side: the other, by its place among
// them, that shows the line, and on which side of it.
export function landingOf(slots, own, { x, y, top, bottom, down }) {
  const columns = [];
  slots.forEach((slot, at) => {
    if (!at || Math.abs(slot.left - slots[at - 1].left) > 1) {
      columns.push([]);
    }
    columns.at(-1).push(at);
  });
  const away = ([first]) => Math.max(slots[first].left - x, x - slots[first].left - slots[first].width, 0);
  const column = columns.reduce((best, each) => (away(each) < away(best) ? each : best));
  const edge = !column.includes(own) ? y : down ? bottom : top;
  const others = column.filter((at) => at !== own);
  const placeOf = (at) => (at > own ? at - 1 : at);
  const next = others.find((at) => slots[at].top + slots[at].height / 2 >= edge);
  if (next !== undefined) {
    return { to: placeOf(next), mark: placeOf(next), side: "before" };
  }
  const last = others.at(-1);
  return last === undefined ? { to: own, mark: -1, side: "" } : { to: placeOf(last) + 1, mark: placeOf(last), side: "after" };
}

// Drags the pieces of a box by a handle, the cards of a board or the rows of a list: the piece follows the pointer in
// data-dragging and a line shows where it lands, the other's data-drop (before or after). pick(event) gives what a press takes,
// { handle, piece, pieces: all of them in their order }, or null; onDrop(piece, to) says its new place, then onEnd(). Gives
// back dragging(). The keys and the buttons that do the same are the caller's.
export function dragOrder(box, { pick, onDrop, onEnd = () => {} }) {
  let drag = null;
  box.addEventListener("pointerdown", (event) => {
    const found = event.button !== 0 || drag ? null : pick(event);
    if (!found) {
      return;
    }
    const { handle, piece, pieces } = found;
    drag = { piece, pieces, others: pieces.filter((each) => each !== piece), pointer: event.pointerId, x: event.clientX, y: event.clientY, dx: 0, dy: 0, to: -1 };
    handle.setPointerCapture(event.pointerId);
  });
  box.addEventListener("pointermove", (event) => {
    if (!drag || event.pointerId !== drag.pointer || (drag.to < 0 && Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < DRAG_PX)) {
      return;
    }
    const { piece, pieces, others } = drag;
    const slots = pieces.map((each) => {
      const { left, top, width, height } = each.getBoundingClientRect();
      return each === piece ? { left: left - drag.dx, top: top - drag.dy, width, height } : { left, top, width, height };
    });
    const own = pieces.indexOf(piece);
    const beside = slots.some((slot) => Math.abs(slot.left - slots[0].left) > 1);
    [drag.dx, drag.dy] = [beside ? event.clientX - drag.x : 0, event.clientY - drag.y];
    piece.toggleAttribute("data-dragging", true);
    piece.style.transform = beside ? `translate(${drag.dx}px, ${drag.dy}px)` : `translateY(${drag.dy}px)`;
    const top = slots[own].top + drag.dy;
    const { to, mark, side } = landingOf(slots, own, { x: event.clientX, y: event.clientY, top, bottom: top + slots[own].height, down: drag.dy >= 0 });
    drag.to = to;
    others.forEach((each, at) => {
      if (at === mark) {
        each.dataset.drop = side;
      } else {
        delete each.dataset.drop;
      }
    });
  });
  const drop = (event) => {
    if (!drag || event.pointerId !== drag.pointer) {
      return;
    }
    const { piece, others, to } = drag;
    drag = null;
    piece.removeAttribute("data-dragging");
    piece.style.transform = "";
    for (const each of others) {
      delete each.dataset.drop;
    }
    if (event.type === "pointerup" && to >= 0) {
      onDrop(piece, to);
    }
    onEnd();
  };
  // lostpointercapture ends a drag whose handle left the page.
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    box.addEventListener(type, drop);
  }
  return () => Boolean(drag);
}

// Wires the cards a box holds. A layout is read once per screen and held while the page is open, so with two browser tabs the
// last one to change it wins. While held() a control is pressed or a card dragged: a redraw would take the control from under
// the finger and lose the press (listrow.js's rule), so the screen waits for onRelease to draw what a read brought. Gives back
// draw(redraw, { screen, own, lang, folded, item }), which runs the screen's redraw and lays the cards out, the focus kept on a
// card's control; arrange("start" | "reset" | "done", { quiet }); arranging() and held(). folded: the cards collapsed in the
// screen's own layout, which Reset brings back; a layout for each form factor is a screen name for each ("journey.phone").
// item: which opened item the cards show, the layout being the same on all; news(item, ids) marks those of its cards that are
// collapsed, a dot from the next draw until the card is drawn open on that item, by whatever opens it.
export function cardBoard(box, { storage = browserStorage, onRelease = () => {} } = {}) {
  const doc = box.ownerDocument;
  const layouts = new Map();
  let screen = "";
  let own = [];
  let lang = "en";
  let folded = [];
  let item = "";
  // The cards with news, by item: item → Set of ids.
  const fresh = new Map();
  // The news that came before the first draw, which says what the layout is: [item, ids].
  const early = [];
  let mode = false;
  let two = false;
  let press = 0;
  // The cards on the screen: id → { section, name, head, title, parts, body, column }.
  let cards = new Map();

  // What changed, said to a screen reader; outside the box, so a redraw keeps it.
  const said = doc.createElement("p");
  said.className = "nk-card-said";
  said.setAttribute("aria-live", "polite");
  box.after(said);
  // A live region speaks when its words change: the same ones again take a space at their end.
  const speak = (text) => {
    said.textContent = said.textContent === text ? `${text}\u00a0` : text;
  };
  // The focus rests on the board itself when no card is left to take it.
  box.tabIndex = -1;

  const layout = () => {
    if (!layouts.has(screen)) {
      layouts.set(screen, readLayout(screen, own, storage, folded));
    }
    return layouts.get(screen);
  };
  const change = (next) => {
    layouts.set(screen, next || layoutOf(null, own, folded));
    keepLayout(screen, next, storage);
  };

  const columns = () => [...box.querySelectorAll(".nk-card-column")];
  // Whether the columns sit side by side: the tracks of their grid, a minmax() counted as one.
  const sideBySide = () => {
    const [first] = columns();
    const tracks = first ? doc.defaultView.getComputedStyle(first.parentElement).gridTemplateColumns : "";
    return tracks.replace(/\([^)]*\)/g, "").trim().split(/\s+/).length > 1;
  };
  // The cards a card moves among: those of its column when the columns sit side by side, else all of them.
  const among = (id) => layout().order.filter((each) => cards.has(each) && (!two || cards.get(each).column === cards.get(id).column));

  const glyph = (name) => kitIcon(doc, name);
  const button = (control, className, name, title) => {
    const node = doc.createElement("button");
    node.type = "button";
    node.className = className;
    node.dataset.cardControl = control;
    node.append(glyph(name));
    if (title) {
      node.title = title;
    }
    return node;
  };

  // A card as the screen drew it, taken apart once per redraw: its header's pieces go into the toggle. One drawn with no
  // title, or with a title that marks no name, is called by its data-card-name.
  const take = (section) => {
    const name = section.dataset.cardName || section.dataset.card;
    let title = section.querySelector(".nk-card-title");
    const label = (title && title.querySelector(".nk-card-name")) || doc.createElement("span");
    if (!label.isConnected) {
      label.className = "nk-card-name";
      label.textContent = name;
    }
    if (!title) {
      title = doc.createElement("h3");
      title.className = "nk-card-title";
      title.append(label);
      section.prepend(title);
    }
    const summary = title.querySelector(".nk-card-summary");
    // The name as the header shows it: the marked one, or with a summary what a title that marks none writes before it.
    let shown = title.contains(label) ? label : null;
    let words = null;
    if (summary) {
      if (!shown) {
        shown = doc.createElement("span");
        shown.className = "nk-card-name";
        while (summary.previousSibling) {
          shown.prepend(summary.previousSibling);
        }
        if (!shown.textContent.trim()) {
          shown.textContent = name;
        }
        summary.before(shown);
      }
      const [around, before] = [shown.parentNode, shown.previousSibling];
      words = foldWords(doc, shown, summary);
      around.insertBefore(words, before ? before.nextSibling : around.firstChild);
    }
    const head = doc.createElement("div");
    head.className = "nk-card-head";
    title.before(head);
    head.append(title);
    const body = section.querySelector(".nk-card-body");
    if (body) {
      body.id = `card-${section.dataset.card}`;
    }
    return {
      section, head, title, body, name, label, shown, summary, words, parts: [...title.childNodes],
      more: title.querySelector(".nk-card-more"), figure: title.querySelector(".nk-card-figure"),
      column: section.closest(".nk-card-column"),
    };
  };

  const drawHead = (id) => {
    const card = cards.get(id);
    const words = wordsOf(lang);
    const closed = mode || layout().collapsed.includes(id);
    const beside = among(id);
    const at = beside.indexOf(id);
    if (card.more) {
      card.more.hidden = closed;
    }
    if (card.figure) {
      card.figure.hidden = !closed;
    }
    if (card.body) {
      card.body.hidden = closed;
    }
    if (card.summary) {
      card.summary.hidden = mode || !(closed || "stays" in card.summary.dataset);
    }
    card.head.querySelector(".nk-card-new")?.remove();
    // Open, by the person, a Reset or a layout changed on another item: its news is seen.
    if (!closed) {
      fresh.get(item)?.delete(id);
    }
    card.section.toggleAttribute("data-collapsed", closed || !card.body);
    const handle = button("handle", "nk-icon-action nk-card-handle", "drag-indicator", words.drag);
    handle.setAttribute("aria-label", words.handle(card.name, at + 1, beside.length));
    if (mode) {
      const up = button("up", "nk-icon-action nk-card-move", "arrow-upward", words.up);
      const down = button("down", "nk-icon-action nk-card-move", "arrow-downward", words.down);
      up.setAttribute("aria-label", words.moveUp(card.name));
      down.setAttribute("aria-label", words.moveDown(card.name));
      up.disabled = at === 0;
      down.disabled = at === beside.length - 1;
      card.title.replaceChildren(card.label);
      card.head.replaceChildren(handle, card.title, up, down);
      return;
    }
    // The arrange mode shows the name alone.
    card.words?.prepend(card.shown);
    if (card.body) {
      const toggle = foldToggle(doc, { open: !closed, controls: card.body.id, parts: card.parts });
      card.title.replaceChildren(toggle);
      if (closed && fresh.get(item)?.has(id)) {
        const dot = doc.createElement("i");
        dot.className = "nk-card-new";
        dot.setAttribute("role", "img");
        dot.setAttribute("aria-label", words.news);
        if (card.shown) {
          card.shown.append(dot);
        } else {
          toggle.lastElementChild.before(dot);
        }
      }
    } else {
      card.title.replaceChildren(...card.parts);
    }
    card.head.replaceChildren(handle, card.title);
  };

  // Every card in its place, header and all. A card already in place is not touched, so its chart keeps its arrival.
  const settle = () => {
    two = sideBySide();
    const all = columns();
    box.toggleAttribute("data-arranging", mode);
    for (const [at, column] of all.entries()) {
      const mine = layout().order.filter((id) => cards.has(id) && (two ? cards.get(id).column === column : at === 0));
      mine.forEach((id, place) => {
        const { section } = cards.get(id);
        if (column.children[place] !== section) {
          column.insertBefore(section, column.children[place] || null);
        }
      });
      column.hidden = !two && at > 0;
    }
    for (const id of cards.keys()) {
      drawHead(id);
    }
  };

  const active = () => {
    const node = box.getRootNode().activeElement;
    const control = node && box.contains(node) ? node.closest("[data-card-control]") : null;
    return control ? { id: control.closest("[data-card]").dataset.card, control: control.dataset.cardControl } : null;
  };
  // The focus back on the control that had it. When it went (a move that reached an end disables its button, a read took its
  // card) the card's handle or toggle takes it, else the first card's, else the board: never the page's body.
  const focus = (had, options) => {
    if (!had) {
      return;
    }
    const near = [had.id, ...layout().order].filter((id) => cards.has(id));
    const found = near.flatMap((id) => [had.control, "handle", "toggle"].map((control) => cards.get(id).head.querySelector(`[data-card-control="${control}"]:not([disabled])`)));
    (found.find((node) => node && node.getClientRects().length) || box).focus(options);
  };

  const place = (id, to, control) => {
    const beside = among(id);
    const order = movedTo(layout().order, id, to, beside);
    if (order === layout().order) {
      return;
    }
    change({ ...layout(), order });
    settle();
    focus({ id, control });
    speak(wordsOf(lang).moved(cards.get(id).name, to + 1, beside.length));
  };

  const pressed = (event) => {
    const control = event.target.closest("[data-card-control]");
    return control && box.contains(control) ? { node: control, id: control.closest("[data-card]").dataset.card, control: control.dataset.cardControl } : null;
  };

  box.addEventListener("click", (event) => {
    const found = pressed(event);
    if (!found || found.control === "handle") {
      return;
    }
    const { id, control } = found;
    if (control !== "toggle") {
      place(id, among(id).indexOf(id) + (control === "up" ? -1 : 1), control);
      return;
    }
    const { collapsed } = layout();
    const closed = collapsed.includes(id);
    change({ ...layout(), collapsed: closed ? collapsed.filter((each) => each !== id) : [...collapsed, id] });
    drawHead(id);
    focus({ id, control });
    speak(wordsOf(lang)[closed ? "expanded" : "collapsed"](cards.get(id).name));
  });

  // A press, from the pointer or the space bar down to its click: a redraw between the two would lose it.
  const release = () => {
    clearTimeout(press);
    press = 0;
    if (!dragging()) {
      onRelease();
    }
  };
  const hold = (most) => {
    clearTimeout(press);
    press = setTimeout(release, most);
  };
  box.addEventListener("pointerdown", (event) => pressed(event) && hold(PRESS_MS));
  box.addEventListener("keydown", (event) => event.key === " " && pressed(event) && hold(PRESS_MS));
  for (const type of ["pointerup", "pointercancel", "keyup"]) {
    doc.addEventListener(type, () => press && hold(CLICK_MS));
  }
  // After the click's own work, above.
  box.addEventListener("click", () => press && release());

  box.addEventListener("keydown", (event) => {
    const found = pressed(event);
    const step = found && found.control === "handle" && !dragging() ? stepOf(event.key) : 0;
    if (step) {
      event.preventDefault();
      place(found.id, among(found.id).indexOf(found.id) + step, "handle");
    }
  });

  // The handle drags its card among those beside it, a line showing where it lands (C3).
  const dragging = dragOrder(box, {
    pick(event) {
      const found = pressed(event);
      return found && found.control === "handle" ? { handle: found.node, piece: cards.get(found.id).section, pieces: among(found.id).map((id) => cards.get(id).section) } : null;
    },
    onDrop: (section, to) => place(section.dataset.card, to, "handle"),
    onEnd: release,
  });

  // The grid folds into one column, or opens, with the window.
  new ResizeObserver(() => {
    if (cards.size && !dragging() && sideBySide() !== two) {
      const had = active();
      settle();
      focus(had);
    }
  }).observe(box);

  // Only a collapsed card has news: an open one shows it.
  const mark = (of, ids) => {
    const marked = fresh.get(of) || new Set();
    ids.filter((id) => layout().collapsed.includes(id)).forEach((id) => marked.add(id));
    fresh.set(of, marked);
  };

  return {
    draw(redraw, shown) {
      const had = active();
      if (shown.screen !== screen) {
        mode = false;
      }
      ({ screen, own, folded = [], item = "" } = shown);
      lang = shown.lang || "en";
      early.splice(0).forEach(([of, ids]) => mark(of, ids));
      redraw();
      cards = new Map([...box.querySelectorAll("[data-card]")].filter((section) => own.includes(section.dataset.card)).map((section) => [section.dataset.card, take(section)]));
      settle();
      // The person did nothing here: the page stays where they scrolled it.
      focus(had, { preventScroll: true });
    },
    arrange(what, { quiet = false } = {}) {
      const words = wordsOf(lang);
      if (what === "reset") {
        change(null);
      } else {
        mode = what === "start";
      }
      settle();
      if (!quiet) {
        speak(what === "reset" ? (folded.length ? words.wasResetFolded : words.wasReset) : mode ? words.arranging : words.arranged);
      }
    },
    news(of, ids) {
      if (screen) {
        mark(of, ids);
      } else {
        early.push([of, ids]);
      }
    },
    arranging: () => mode,
    held: () => Boolean(dragging() || press),
  };
}

// The shell's part, from the arrange a screen declares: "off", Arrange at the end of the tabs' line; "on", the mode's bar
// in the tabs' place; none, nothing. act(what) reaches the screen's arrange(what). Drawn again only when it changed, the
// focus going from Arrange to Done and back, and to the chosen tab (the page's main part with no tab) when the bar goes.
export function shellTools(tools, row, { arrange = "", lang = "en", act }) {
  const doc = tools.ownerDocument;
  const key = arrange ? `${arrange} ${lang}` : "";
  tools.hidden = !arrange;
  row.toggleAttribute("data-covered", arrange === "on");
  if (tools.dataset.key !== key) {
    const words = wordsOf(lang);
    const held = tools.contains(doc.activeElement) ? doc.activeElement.dataset.arrange : "";
    const node = (what, variant, label) => {
      const button = doc.createElement("button");
      button.type = "button";
      button.className = "nk-button";
      button.dataset.variant = variant;
      button.dataset.arrange = what;
      const text = doc.createElement("span");
      text.textContent = label;
      button.append(text);
      button.addEventListener("click", () => tools.act(what));
      return button;
    };
    tools.dataset.key = key;
    tools.dataset.mode = arrange;
    if (arrange === "on") {
      const title = doc.createElement("b");
      title.textContent = words.cards;
      tools.setAttribute("role", "toolbar");
      tools.setAttribute("aria-label", words.cards);
      tools.replaceChildren(title, node("reset", "text", words.reset), node("done", "filled", words.done));
    } else {
      tools.removeAttribute("role");
      tools.removeAttribute("aria-label");
      const start = arrange ? node("start", "text", words.arrange) : null;
      if (start) {
        start.prepend(kitIcon(doc, "swap-vert"));
        start.setAttribute("aria-label", words.cards);
        start.title = words.cards;
      }
      tools.replaceChildren(...(start ? [start] : []));
    }
    if (held) {
      const next = tools.querySelector(`[data-arrange="${held === "start" ? "done" : held === "done" ? "start" : held}"]`);
      const tab = [...row.querySelectorAll('[aria-selected="true"]')].find((each) => each.getClientRects().length);
      const main = doc.querySelector("main");
      if (!next && !tab && main) {
        main.tabIndex = -1;
      }
      (next || tab || main)?.focus();
    }
  }
  tools.act = act;
  // Arrange shrinks to its icon where the tabs leave no room for its word; the row keeps the room it takes.
  const fit = () => {
    tools.removeAttribute("data-tight");
    row.style.paddingRight = "";
    if (tools.dataset.mode !== "off") {
      return;
    }
    const tabs = [...row.children].filter((each) => each.offsetWidth > 0);
    const last = tabs[tabs.length - 1];
    const used = last ? last.offsetLeft + last.offsetWidth - tabs[0].offsetLeft + parseFloat(doc.defaultView.getComputedStyle(row).paddingLeft) : 0;
    tools.toggleAttribute("data-tight", used + tools.offsetWidth > row.clientWidth);
    row.style.paddingRight = `${tools.offsetWidth}px`;
  };
  fit();
  if (!tools.fit) {
    new ResizeObserver(() => tools.fit()).observe(row);
  }
  tools.fit = fit;
}
