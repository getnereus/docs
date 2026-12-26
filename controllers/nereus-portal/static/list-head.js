// The NDS's list head (#4013, nds/components/list-head): the kit's .nk-pane-head with a button that folds its filter field
// (.nk-find) and its chips (.nk-chips) and brings them back, so a phone gives the room to the rows. The button is the last
// of the head's summary (.nk-pane-summary) or, in a head with none, of the refresh line over the list (refresh.js takes it
// there). The choice is one for every list and stays on the device, as the fold of an item's facts does (listrow.js).
// The two move into a piece that folds with a motion (#4400, kit.css), the line that names the filter into another; each is
// out of the keyboard's way once folded, and the button's three lines turn into an arrow while the filter is open.
// A fold holds at once on every list drawn, and in the browser's other tabs. Folded with a filter on, the head says which, in a button that opens it: a filtered list is never taken for the whole one.
import { deviceStore } from "./listrow.js";

export const FOLD_KEY = "nereus.list.filterFolded";
const WORDS = {
  en: { filter: "Filter", hide: "Hide the filter", show: "Show the filter", on: "Filtered" },
  pt: { filter: "Filtro", hide: "Esconder o filtro", show: "Mostrar o filtro", on: "Filtrado" },
};
const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;

export function filterFolded(kept) {
  return kept === "1";
}

// What filters the list: text is the field's, chips the words of the chips that leave rows out (chipsOn).
export function filteredBy({ text = "", chips = [] } = {}, lang = "en") {
  const typed = text.trim();
  const parts = [...(typed ? [`“${typed}”`] : []), ...chips];
  return parts.length ? `${wordsOf(lang).on}: ${parts.join(" · ")}` : "";
}

// The button's icon: Material's filter-list as three bars on the 24 px grid, [x, y, width], each 2 high, so kit.css can turn
// the two long ones into the arms of the arrow of an open filter (keyboard_arrow_up), which one path cannot do.
export const BARS = [[3, 6, 18], [6, 11, 12], [10, 16, 4]];
const SVG = "http://www.w3.org/2000/svg";
function barsIcon(doc) {
  const svg = doc.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  for (const [x, y, width] of BARS) {
    const bar = doc.createElementNS(SVG, "rect");
    for (const [name, value] of Object.entries({ x, y, width, height: 2 })) {
      bar.setAttribute(name, String(value));
    }
    svg.append(bar);
  }
  return svg;
}

// A piece of the head that folds: a grid row (the fold), the box it squeezes (the clip) and what is in it, at its own
// height with its own room around (the body). Three boxes, since a room on the squeezed one would keep it from closing.
function foldPiece(doc) {
  const [piece, clip, body] = ["nk-filter-fold", "nk-filter-clip", "nk-filter-body"].map((name) => {
    const node = doc.createElement("div");
    node.className = name;
    return node;
  });
  clip.append(body);
  piece.append(clip);
  return { piece, body };
}

// The heads drawn in this page: each reads the kept choice again when one of them, or another tab, changes it.
// Held weakly, so a head whose screen was drawn again whole is let go.
const heads = new Set();
const draws = new WeakMap();
const drawAll = () => heads.forEach((each) => {
  const head = each.deref();
  if (head) {
    draws.get(head)();
  } else {
    heads.delete(each);
  }
});

// What the whole page tells every head, watched once: the choice made in another tab, and the page's language.
const watched = new WeakSet();
function watchPage(doc) {
  if (watched.has(doc)) {
    return;
  }
  watched.add(doc);
  doc.defaultView.addEventListener("storage", (event) => event.key === FOLD_KEY && drawAll());
  new doc.defaultView.MutationObserver(drawAll).observe(doc.documentElement, { attributes: true, attributeFilter: ["lang"] });
}
let made = 0;

// The chips that leave rows out: of each group of pressed or unpressed chips, the pressed one when it is not the first,
// which is the group's default (All, Live). A chip that opens a menu sorts or groups, and is none. A chip with data-filters
// has no default beside it, or filters by its menu (the Users', #3419): pressed, it always counts.
const CHIP = ".nk-chip[aria-pressed]:not([aria-haspopup]):not([hidden]):not([data-filters])";
const FILTERS = ".nk-chip[data-filters][aria-pressed='true']:not([hidden])";
const folds = (node) => node.matches(".nk-find, .nk-chips") || (node.children.length > 0 && [...node.children].every(folds));
const wordOf = (chip) => {
  const copy = chip.cloneNode(true);
  copy.querySelectorAll(".nk-chip-count, .count").forEach((each) => each.remove());
  return copy.textContent.trim();
};
export function chipsOn(head) {
  return [...head.querySelectorAll(".nk-chips:not([hidden])")].flatMap((group) => {
    const pressed = [...group.querySelectorAll(CHIP)].findIndex((each) => each.getAttribute("aria-pressed") === "true");
    return [...[...group.querySelectorAll(FILTERS)].map(wordOf), ...(pressed > 0 ? [wordOf(group.querySelectorAll(CHIP)[pressed])] : [])];
  });
}

// Gives the head its button, once, and follows what the screen draws in it: the field, the chips, a notice. splitFrame
// (split.js) calls it for every list, so a screen does nothing. A head with no filter field gets none.
export function filterFold(doc, head, { store = deviceStore(doc.defaultView) } = {}) {
  const field = head.querySelector(".nk-find input");
  if (!field || draws.has(head)) {
    return;
  }
  const toggle = doc.createElement("button");
  toggle.type = "button";
  toggle.className = "nk-icon-action nk-filter-toggle";
  toggle.append(barsIcon(doc));
  const on = doc.createElement("button");
  on.type = "button";
  on.className = "nk-filter-on";
  const summary = head.querySelector(":scope > .nk-pane-summary");
  (summary || head).append(toggle);
  const panel = foldPiece(doc);
  const line = foldPiece(doc);
  // Where the first part that folds stands: under the summary and a notice, over what stays.
  head.insertBefore(panel.piece, [...head.children].find(folds) || null);
  line.body.append(on);
  head.append(line.piece);
  const own = [toggle, panel.piece, line.piece];
  if (!head.id) {
    made += 1;
    head.id = `nk-list-head-${made}`;
  }
  toggle.setAttribute("aria-controls", head.id);
  const draw = () => {
    const lang = doc.documentElement.lang;
    const words = wordsOf(lang);
    const folded = filterFolded(store.get(FOLD_KEY));
    const said = filteredBy({ text: field.value, chips: chipsOn(head) }, lang);
    // The field and the chips fold, and a wrapper of theirs that holds nothing else, a late one too; the rest stays.
    panel.body.append(...[...head.children].filter((each) => !own.includes(each) && folds(each)));
    // In the refresh line the button goes with a head that is hidden: a list with nothing in it.
    toggle.hidden = head.hidden;
    head.toggleAttribute("data-folded", folded);
    toggle.setAttribute("aria-expanded", String(!folded));
    toggle.setAttribute("aria-label", said ? `${words.filter}, ${said}` : words.filter);
    toggle.title = folded ? words.show : words.hide;
    toggle.toggleAttribute("data-on", Boolean(said));
    // The line keeps its words while it folds away.
    if (said) {
      on.textContent = said;
      on.title = words.show;
      on.setAttribute("aria-label", `${said}. ${words.show}`);
    }
    panel.piece.toggleAttribute("data-open", !folded);
    line.piece.toggleAttribute("data-open", folded && Boolean(said));
    // A head with nothing beside its filter takes no room once it folds.
    head.toggleAttribute("data-bare", [...head.children].every((each) => own.includes(each) || each.hidden));
  };
  // The screen's own draws, never this one's: what it wrote is taken off the record.
  const watch = new doc.defaultView.MutationObserver(() => apply());
  const apply = () => {
    draw();
    watch.takeRecords();
  };
  const fold = (folded) => {
    store.set(FOLD_KEY, folded ? "1" : "0");
    drawAll();
  };
  // Only what a person does in this head moves: its first drawing, and a choice made elsewhere, stand at once (kit.css).
  const moves = () => [head, toggle].forEach((each) => each.setAttribute("data-moves", ""));
  head.addEventListener("click", moves, true);
  head.addEventListener("input", moves, true);
  toggle.addEventListener("click", () => {
    moves();
    fold(!head.hasAttribute("data-folded"));
  });
  on.addEventListener("click", () => {
    fold(false);
    // The field is still squeezed: a scroll to it would move the list.
    field.focus({ preventScroll: true });
  });
  field.addEventListener("input", apply);
  draws.set(head, apply);
  heads.add(new WeakRef(head));
  watchPage(doc);
  watch.observe(head, { subtree: true, childList: true, attributes: true, attributeFilter: ["aria-pressed", "hidden", "placeholder"] });
  apply();
}
