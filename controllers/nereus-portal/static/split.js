// The behaviour of the kit's Split frame (#2945, kit.css's .nk-split): a list at the left and the chosen item at the
// right. The frame's own width says whether the two sit side by side (kit.css reads data-panes), and never in a window under
// 840 px (#4012); else the frame shows one pane, the item's when one is chosen. Side by side, a button in
// the item's header folds the list away so the item takes the whole width; the same button or Escape brings the list
// back with the item still chosen, and the close button brings it back with nothing chosen. The whole width is not kept
// between visits. The screen says what is chosen (set) and hears the close button (onClose) and a change of the panes
// (onLayout); this file writes the frame's attributes, which kit.css reads:
//   data-panes  "one" or "two": how many panes the frame's width shows.
//   data-pane   "list" or "item": the pane a narrow frame shows.
//   data-wide   present while the item takes the whole width.
//   data-density "comfortable" or "compact": the row height chosen in Settings (#2951, prefs.js keeps it on <html>).
//   data-list   on a frame asked for with list: "table" (#4687), "table" where two panes would fit and "rows" under it: such a
//               frame has one pane at every width, and its list is the kit's data table (data-table.js) on a desktop.
//   data-width  the frame's widths reached, from WIDTHS: "600 748 1008" for a frame of 1100 px (#3046, measure below).

import { filterFold } from "./list-head.js";

// The frame's width from which the list and the item sit side by side: a window of 992 px less the pinned menu's 244 px (#3787).
export const SIDE_BY_SIDE = 748;

// And the window's: on an upright tablet the menu is away (#3787), or the shell draws none, and leaves a frame the whole window, over
// SIDE_BY_SIDE, while the screens are drawn there for one pane (#4012).
export const SIDE_BY_SIDE_WINDOW = 840;

export function sideBySide(width, window = Infinity) {
  return width >= SIDE_BY_SIDE && window >= SIDE_BY_SIDE_WINDOW;
}

// The widths kit.css asks of a frame (#3046): rules read data-width, never a container query, which the WebKit of iPadOS 15
// lacks (Safari 15 and every browser of an iPad mini 4). A frame of 1100 px is "600 748 1008"; one under 600 px is "".
export const WIDTHS = [600, 748, 1008, 1256];

export function widthsOf(width, steps = WIDTHS) {
  return steps.filter((step) => width >= step).join(" ");
}

// An element's content width, the one a container query read.
function contentWidth(element) {
  const style = element.ownerDocument.defaultView.getComputedStyle(element);
  return element.clientWidth - (parseFloat(style.paddingLeft) || 0) - (parseFloat(style.paddingRight) || 0);
}

// Writes the widths an element reaches in its data-width, now (before the first frame draws) and on every change of its
// width; onChange hears a change. Any element can be measured: the kit's frame, a Reef's board with its own steps.
export function measure(element, steps = WIDTHS, onChange = () => {}) {
  const draw = () => {
    const now = widthsOf(contentWidth(element), steps);
    if (element.dataset.width !== now) {
      element.dataset.width = now;
      onChange(now);
    }
  };
  draw();
  new ResizeObserver(draw).observe(element);
}

// What a frame of this width shows in a window of that one, with or without an item chosen, the whole width asked for or not. A
// frame whose list is a table (#4687) shows one pane where another shows two, and says that its list is the table there.
export function layout({ width, window, chosen, wide, list }) {
  const two = sideBySide(width, window);
  if (list === "table") {
    return { panes: "one", pane: chosen ? "item" : "list", wide: false, list: two ? "table" : "rows" };
  }
  return { panes: two ? "two" : "one", pane: chosen ? "item" : "list", wide: two && Boolean(chosen) && Boolean(wide) };
}

// Settings' General tab (#2951): prefs.js keeps Density and Open the first item on <html>, which a Reef's screen in its
// shadow root cannot read with CSS; this module runs in the page, so every frame it wires follows them.
export function densityOf(doc) {
  return doc.documentElement.getAttribute("data-density") === "compact" ? "compact" : "comfortable";
}

// Whether a list side by side opens with its first item chosen: a screen asks it before its first pick.
export function opensFirst(doc = globalThis.document) {
  return doc.documentElement.getAttribute("data-first-item") !== "off";
}

// Whether a key belongs to a dialog over the frame: its path goes through one, or one is open in the frame's root or the page.
function dialogOver(event, frame) {
  return event.composedPath().some((each) => each.localName === "dialog")
    || [frame.getRootNode(), frame.ownerDocument].some((root) => root.querySelector("dialog[open]"));
}

// Wires a frame: its [data-split-widen] button and every [data-split-close] (the item header's link on one pane and its
// Close beside a list, #3514), Escape and its own width. words() gives the
// widen button's two labels in the person's language, { widen, narrow }. list: "table" asks for the one pane at every width whose
// list is a table on a desktop (#4687): the screen draws it while table() says so, and its rows otherwise.
export function splitFrame(frame, { onClose, onLayout = () => {}, words, list: asked }) {
  const widen = frame.querySelector("[data-split-widen]");
  const closes = frame.querySelectorAll("[data-split-close]");
  const state = { chosen: false, wide: false };
  let panes = null;
  const found = () => layout({ width: frame.clientWidth, window: frame.ownerDocument.defaultView.innerWidth, chosen: state.chosen, wide: state.wide, list: asked });
  const draw = () => {
    const now = found();
    frame.dataset.panes = now.panes;
    frame.dataset.pane = now.pane;
    frame.toggleAttribute("data-wide", now.wide);
    if (now.list) {
      frame.dataset.list = now.list;
    }
    if (widen) {
      const label = words()[now.wide ? "narrow" : "widen"];
      // The item header's fold (#3800) says whether the list it folds shows; a whole-width button, whether it is on.
      if (widen.classList.contains("nk-panel-button")) {
        widen.setAttribute("aria-expanded", String(!now.wide));
      } else {
        widen.setAttribute("aria-pressed", String(now.wide));
      }
      widen.setAttribute("aria-label", label);
      widen.setAttribute("title", label);
    }
    const drawn = `${now.panes} ${now.list || ""}`;
    const changed = panes !== null && panes !== drawn;
    panes = drawn;
    return changed;
  };
  if (widen) {
    const list = frame.querySelector(":scope > .nk-pane-list");
    if (list && list.id && widen.classList.contains("nk-panel-button")) {
      widen.setAttribute("aria-controls", list.id);
    }
    widen.addEventListener("click", () => {
      state.wide = !found().wide;
      draw();
    });
  }
  for (const close of closes) {
    close.addEventListener("click", () => {
      state.wide = false;
      onClose();
    });
  }
  frame.ownerDocument.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !event.defaultPrevented && found().wide && !dialogOver(event, frame)) {
      // Taken here: full screen (#4484) keeps its own Escape for the next one.
      event.preventDefault();
      state.wide = false;
      draw();
    }
  });
  // The list's head folds its filter (#4013, the NDS's list head): every list with a filter field, a Reef's too.
  const head = frame.querySelector(":scope > .nk-pane-list > .nk-pane-head");
  if (head) {
    filterFold(frame.ownerDocument, head);
  }
  // The frame's own width: a window resized, the menu pinned or folded, a frame shown for the first time.
  new ResizeObserver(() => {
    if (draw()) {
      onLayout();
    }
  }).observe(frame);
  // The widths kit.css reads in place of container queries.
  measure(frame);
  // The density chosen in Settings, now and on every change.
  const doc = frame.ownerDocument;
  frame.dataset.density = densityOf(doc);
  doc.addEventListener("nereus-prefs", () => {
    frame.dataset.density = densityOf(doc);
  });
  draw();
  return {
    // Whether the list and the item sit side by side now.
    two: () => found().panes === "two",
    // Whether the list is a table now: asked for, and where the two would fit.
    table: () => found().list === "table",
    // Whether the list should open with its first item chosen now: side by side, and Open the first item on.
    first: () => found().panes === "two" && opensFirst(doc),
    // The screen says whether an item is chosen; with none, the whole width is given back.
    set({ chosen }) {
      state.chosen = Boolean(chosen);
      if (!state.chosen) {
        state.wide = false;
      }
      draw();
    },
  };
}

// Loading in place and the arrival (#2946, kit.css's data-loading): one attribute on a frame (a Split, one of its panes,
// a card) turns the kit's skeleton on, and removing it plays the arrival. A screen sets it before its first data, draws
// its pieces with placeholder words so every box is at its final size, then draws the data and takes it away: never on
// the refresh of a frame that already shows data. loading(frame, true) sets data-loading and aria-busy; loading(frame,
// false) reads the styles once, so the data drawn under the skeleton arrives from it (words fade in, meters fill, bars
// grow, a line draws itself), takes both attributes away and counts up every [data-count-up] number of the frame.
export function loading(frame, on) {
  if (on) {
    frame.setAttribute("data-loading", "");
    frame.setAttribute("aria-busy", "true");
    return;
  }
  if (!frame.hasAttribute("data-loading")) {
    return;
  }
  // The pieces drawn since the skeleton have no style yet: without this read they would show at once.
  frame.getBoundingClientRect();
  frame.removeAttribute("data-loading");
  frame.removeAttribute("aria-busy");
  countUp(frame);
}

// A headline number on its way, part from 0 to 1 of the arrival: the text's first number counted up from zero, easing
// out, in its own form (1,250 at half is 1,094; 12.5% is 10.9%), the words around it kept. A mark followed by three
// digits groups thousands, unless the number starts with a zero.
export function counting(text, part) {
  const found = /\d[\d.,]*\d|\d/.exec(text);
  if (!found) {
    return text;
  }
  const eased = 1 - (1 - Math.min(1, Math.max(0, part))) ** 3;
  const token = found[0];
  const mark = /[.,](\d+)$/.exec(token);
  const places = mark && !(mark[1].length === 3 && !token.startsWith("0")) ? mark[1].length : 0;
  const now = String(Math.round(Number(token.replace(/\D/g, "")) * eased)).padStart(places + 1, "0");
  let shown = "";
  let left = now.length;
  for (let index = token.length - 1; index >= 0 && left > 0; index -= 1) {
    shown = (/\d/.test(token[index]) ? now[left -= 1] : token[index]) + shown;
  }
  return text.slice(0, found.index) + shown + text.slice(found.index + token.length);
}

// How long a headline number takes to reach its value.
export const COUNT_MS = 700;

// Counts up every [data-count-up] of a frame to the number it shows; still under reduced motion, and a number drawn
// again meanwhile is left alone.
function countUp(frame) {
  const view = frame.ownerDocument.defaultView;
  if (view.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }
  for (const piece of frame.querySelectorAll("[data-count-up]")) {
    const whole = piece.textContent;
    const start = view.performance.now();
    let written = counting(whole, 0);
    piece.textContent = written;
    const step = (time) => {
      if (piece.textContent !== written) {
        return;
      }
      const part = (time - start) / COUNT_MS;
      written = part < 1 ? counting(whole, part) : whole;
      piece.textContent = written;
      if (part < 1) {
        view.requestAnimationFrame(step);
      }
    };
    view.requestAnimationFrame(step);
  }
}

// A choice answers at once: the pane settles with a short fade (kit.css's data-settle), played again on every call.
export function settle(pane) {
  pane.removeAttribute("data-settle");
  pane.getBoundingClientRect();
  pane.setAttribute("data-settle", "");
}
