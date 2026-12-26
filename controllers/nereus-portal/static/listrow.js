// The NDS's list row (#3406, nds/components/list-row; the approved mockup docs/specs/0017-user-onboarding/project-picker-v2.html,
// items 14, 16 and 17 and swipe gesture B). A list row with actions: on a phone a swipe to the left slides the whole row and
// uncovers its actions under its end, as mail apps do, one row open at a time, a tap elsewhere closing it; a long press
// (or the context menu) opens the same actions in the kit's menu; from 600 px they show over the row's end on hover or
// focus. The swipe hint moves a list's first row a little to the left and back. Also the panel button (item 16), one piece
// for the two panels beside the content, its side a parameter, the fold of an item's facts on one pane, and the tree's form
// of the row (#4011). Its look is kit.css's (.nk-swipe, .nk-panel-button, .nk-facts-toggle, .nk-tree-row); the rules below are pure, so node runs them (test_listrow.mjs).
import { menu } from "./actions.js";
import { icon } from "./icons.js";

// How wide each action is under a row on a phone, and how long a press opens the menu.
export const ACTION_WIDTH = 76;
export const PRESS_MS = 550;
// The longest label drawn on one line of an action's width.
const LONG_LABEL = 10;
// The hint plays the first 3 times on a device, or until the person swipes once.
export const HINT_TIMES = 3;
export const HINT_KEY = "nereus.listRow.hint";
// Whether the person opened an item's facts on one pane, kept on the device.
// The choice of each screen, kept under the id of its facts (nereus.listRow.facts.projects-facts, #3776).
export const FACTS_KEY = "nereus.listRow.facts";

const SLOP = 10;
// The page's mark while a row is pressed (#3437): kit.css makes the whole page unselectable under it, since iOS offers the
// page's own selection ("Select | Select All") when the element under the finger has none.
export const PRESSING = "data-nk-press";
const PHONE = "(max-width: 599px)";
const REDUCED = "(prefers-reduced-motion: reduce)";
const SVG = "http://www.w3.org/2000/svg";
const WORDS = {
  en: { actions: "Actions", details: "Details", show: "Show the details", hide: "Hide the details", level: (n) => `level ${n}` },
  pt: { actions: "Ações", details: "Detalhes", show: "Mostrar os detalhes", hide: "Esconder os detalhes", level: (n) => `nível ${n}` },
};

// Whether the swipe hint plays: on a phone, never under reduced motion, only when the list's first row has an action the
// person may do, and only while the device has seen it fewer than HINT_TIMES times (a kept count that is no number is none).
export function hintDue({ times, reduced, phone, first }) {
  return Boolean(phone && first && !reduced) && (Number(times) || 0) < HINT_TIMES;
}

// What a drag is once it leaves the slop: a swipe to the side, or the list's own scroll up or down; null before that.
export function gestureOf(dx, dy, slop = SLOP) {
  if (Math.abs(dx) < slop && Math.abs(dy) < slop) {
    return null;
  }
  return Math.abs(dy) > Math.abs(dx) ? "scroll" : "swipe";
}

// How far the row is pulled to the left by a drag of dx: never right of its place nor past its actions' width.
export function pullOf(dx, width, wasOpen) {
  return Math.max(0, Math.min(width, (wasOpen ? width : 0) - dx));
}

// Whether the row stays open when let go: past half an action to the left; an open one closes past half an action back.
export function staysOpen(dx, wasOpen) {
  const half = ACTION_WIDTH / 2;
  return wasOpen ? dx <= half : dx < -half;
}

// The long press's menu for the kit's menu(anchor, groups): the actions in order, the destructive ones last, in their own group.
export function menuGroups(actions) {
  return [actions.filter((each) => !each.danger), actions.filter((each) => each.danger)].filter((group) => group.length);
}

// Whether an item's facts show: always beside a list; on one pane only once the person opened them (kept "1").
export function factsShown(kept, onePane) {
  return !onePane || kept === "1";
}

// Whether a pointer event is the gesture's own: a gesture follows the one pointer that started it, never a second finger.
export function ownPointer(drag, id) {
  return Boolean(drag) && drag.id === id;
}

// The device's own store; when the browser refuses it (a private window), the page's memory keeps the values instead,
// so a swipe still ends the hints until the page is left.
const memory = new Map();
export function deviceStore(win = globalThis) {
  return {
    get(key) {
      try {
        const kept = win.localStorage.getItem(key);
        return kept === null && memory.has(key) ? memory.get(key) : kept;
      } catch {
        return memory.has(key) ? memory.get(key) : null;
      }
    },
    set(key, value) {
      memory.set(key, value);
      try {
        win.localStorage.setItem(key, value);
      } catch {
        // Kept in memory only.
      }
    },
  };
}

// Each level's words have an id of their own, since two screens' lists are in the page at once.
let levels = 0;

// The rows of a tree (#4011), one node per row: rows [{ id, depth, row, fold }], row what swipeRow answered and fold
// { open, label, disabled } on a row that folds what is under it. One column holds the chevrons (.nk-tree-fold, the list
// answers its click by the node's data-node, then focusFold) when a row folds, so a level stays aligned; with none there is no
// column and the rows start where any list's do. A screen that shows a part of its tree (a filter) or none yet gives column.
// Where rows are nested, each row's description says its level (#4146), since the depth is only drawn.
export function treeNodes(doc, rows, { column = rows.some((each) => each.fold) } = {}) {
  return rows.map(({ id, depth = 0, row, fold = null }) => {
    const node = doc.createElement("div");
    node.className = "nk-tree-row";
    node.dataset.node = id;
    node.dataset.depth = String(depth);
    node.style.setProperty("--nk-depth", String(depth));
    if (column) {
      const chevron = doc.createElement(fold ? "button" : "span");
      chevron.className = "nk-tree-fold";
      if (fold) {
        chevron.type = "button";
        chevron.setAttribute("aria-expanded", String(fold.open));
        chevron.setAttribute("aria-label", fold.label);
        chevron.title = fold.label;
        chevron.disabled = Boolean(fold.disabled);
        chevron.append(icon(doc, "expand-more"));
      } else {
        chevron.setAttribute("aria-hidden", "true");
      }
      node.append(chevron);
    }
    node.append(row);
    if (column) {
      const level = doc.createElement("span");
      level.id = `nk-level-${(levels += 1)}`;
      level.hidden = true;
      level.textContent = wordsOf(doc).level(depth + 1);
      // A row with actions is a box; what takes the focus is the row inside it.
      (row.classList.contains("nk-swipe") ? row.firstElementChild : row).setAttribute("aria-describedby", level.id);
      node.append(level);
    }
    return node;
  });
}

// The list was drawn again by a chevron: the one drawn in its place takes the keyboard's focus.
export function focusFold(container, id) {
  const node = [...container.querySelectorAll(".nk-tree-row")].find((each) => each.dataset.node === id);
  const chevron = node && node.querySelector("button.nk-tree-fold");
  if (chevron) {
    chevron.focus({ preventScroll: true });
  }
}

const wordsOf = (doc) => WORDS[String(doc.documentElement.lang || "").slice(0, 2)] || WORDS.en;
const made = new WeakMap();

// A list row with its actions: row is the list's own row (a button or a link, its data-id the row's key), actions
// [{ id, label, icon, danger }] only the ones the person may do, the destructive last; run(id, from, row) acts as the item's
// own action would, from what was pressed; row is what a dialog gives the focus back to, since a closed row's
// actions are out of sight (#3430). With no action the row comes back alone. Its list's swipeList() gives it the gestures.
export function swipeRow(doc, row, actions, run) {
  if (!actions.length) {
    return row;
  }
  const box = doc.createElement("div");
  box.className = "nk-swipe";
  box.dataset.n = String(actions.length);
  box.dataset.key = row.dataset.id || "";
  const acts = doc.createElement("div");
  acts.className = "nk-swipe-acts";
  acts.setAttribute("role", "group");
  acts.setAttribute("aria-label", wordsOf(doc).actions);
  for (const each of actions) {
    const button = doc.createElement("button");
    button.type = "button";
    button.className = "nk-swipe-act";
    button.dataset.id = each.id;
    button.title = each.label;
    if (each.danger) {
      button.dataset.danger = "";
    }
    const label = doc.createElement("span");
    label.textContent = each.label;
    // A label of two words breaks in two lines, a little smaller, as the mockup draws it (#3430).
    button.toggleAttribute("data-long", each.label.length > LONG_LABEL);
    button.append(icon(doc, each.icon || "default"), label);
    button.addEventListener("click", () => run(each.id, button, row));
    acts.append(button);
  }
  // Its long press, or Shift+F10, opens the actions as a menu.
  row.setAttribute("aria-haspopup", "menu");
  box.append(row, acts);
  made.set(box, { actions, run });
  focusable(box);
  return box;
}

// Once no row is pressed or dragged: a read that ends then draws the rows, never under the finger that holds one (#3510).
// A release that was lost holds it at most this long. The tap's click comes after its release, so the rows stay for it too:
// drawn between the two, the row it was for would be gone and the tap lost (#3586).
const CLICK_MS = 50;
export function released(doc, most = 5000) {
  const root = doc.documentElement;
  if (!root.hasAttribute(PRESSING)) {
    return Promise.resolve();
  }
  const view = doc.defaultView;
  return new Promise((done) => {
    let timer = 0;
    let click = 0;
    const seen = new view.MutationObserver(() => {
      view.clearTimeout(click);
      if (!root.hasAttribute(PRESSING)) {
        click = view.setTimeout(finish, CLICK_MS);
      }
    });
    const finish = () => {
      seen.disconnect();
      view.clearTimeout(timer);
      view.clearTimeout(click);
      done();
    };
    timer = view.setTimeout(finish, most);
    seen.observe(root, { attributes: true, attributeFilter: [PRESSING] });
  });
}

// On a phone the actions of a closed row are out of the Tab order; open, or on a wider window, they are in it.
function focusable(box) {
  const view = box.ownerDocument.defaultView;
  const reach = box.hasAttribute("data-open") || !(view && view.matchMedia(PHONE).matches);
  for (const button of box.querySelectorAll(".nk-swipe-act")) {
    button.tabIndex = reach ? 0 : -1;
  }
}

const lists = new WeakMap();

// The gestures of a list's rows, given once to the element that holds them (rows drawn again keep them): swipe, long
// press, the context menu, one row open at a time and a tap elsewhere closing it. Answers { hint(key), close() }: hint
// after each draw, key naming the list shown, so the same list drawn again plays nothing.
export function swipeList(container, { store = deviceStore(container.ownerDocument.defaultView) } = {}) {
  const known = lists.get(container);
  if (known) {
    return known;
  }
  const doc = container.ownerDocument;
  const view = doc.defaultView;
  let drag = null;
  let pressed = false;
  // The pointer of a long press that opened the menu: its release swallows the click, however long it was held (#3458).
  let held = null;
  let ate = false;
  let ateTimer = 0;
  let hinted;
  // The key of the row left open, so the same list drawn again (a read that ends late) keeps it open (#3430).
  let openKey = null;
  const phone = () => view.matchMedia(PHONE).matches;
  const boxes = () => container.querySelectorAll(".nk-swipe");
  // The click that ends a gesture is swallowed once; a touch swipe sends none, so the mark lapses soon after.
  const swallow = () => {
    ate = true;
    view.clearTimeout(ateTimer);
    ateTimer = view.setTimeout(() => {
      ate = false;
    }, 400);
  };
  // A window that crosses 600 px moves the actions in or out of the Tab order with no new draw.
  view.matchMedia(PHONE).addEventListener("change", () => {
    for (const box of boxes()) {
      focusable(box);
    }
  });
  const open = (chosen) => {
    openKey = chosen ? chosen.dataset.key : null;
    for (const box of boxes()) {
      box.toggleAttribute("data-open", box === chosen);
      focusable(box);
    }
  };
  const actions = async (box) => {
    const row = box.firstElementChild;
    const own = made.get(box);
    open(null);
    const picked = await menu(row, menuGroups(own.actions));
    if (picked) {
      own.run(picked, row, row);
    }
  };
  const root = doc.documentElement;
  const release = () => root.removeAttribute(PRESSING);
  container.addEventListener("pointerdown", (event) => {
    // A second finger while one drags or presses is not a gesture of its own.
    if (drag && !ownPointer(drag, event.pointerId) && event.isPrimary === false) {
      return;
    }
    if (drag) {
      view.clearTimeout(drag.press);
    }
    ate = false;
    pressed = false;
    held = null;
    drag = null;
    const box = event.target.closest(".nk-swipe");
    if (!box || event.target.closest(".nk-swipe-acts") || (event.pointerType === "mouse" && event.button !== 0)) {
      return;
    }
    root.setAttribute(PRESSING, "");
    drag = {
      id: event.pointerId, box, x: event.clientX, y: event.clientY, dx: 0, on: false, was: box.hasAttribute("data-open"), width: ACTION_WIDTH * Number(box.dataset.n),
      press: view.setTimeout(() => {
        if (drag && drag.box === box && !drag.on) {
          drag = null;
          pressed = true;
          held = event.pointerId;
          actions(box);
        }
      }, PRESS_MS),
    };
  });
  view.addEventListener("pointermove", (event) => {
    if (!ownPointer(drag, event.pointerId)) {
      return;
    }
    const dx = event.clientX - drag.x;
    if (!drag.on) {
      const gesture = gestureOf(dx, event.clientY - drag.y);
      if (!gesture) {
        return;
      }
      view.clearTimeout(drag.press);
      if (gesture === "scroll" || !phone()) {
        drag = null;
        return;
      }
      drag.on = true;
      drag.box.setAttribute("data-drag", "");
      drag.box.removeAttribute("data-hint");
    }
    drag.dx = dx;
    drag.box.style.setProperty("--nk-pull", `${pullOf(dx, drag.width, drag.was)}px`);
  });
  const end = (event) => {
    // The press's own pointer lets the page go, never a second finger; with no press held any release does, so a mark
    // whose release was lost heals at the next one.
    if (!drag || ownPointer(drag, event.pointerId)) {
      release();
    }
    if (held !== null && held === event.pointerId) {
      held = null;
      swallow();
    }
    if (!ownPointer(drag, event.pointerId)) {
      return;
    }
    const was = drag;
    drag = null;
    view.clearTimeout(was.press);
    if (!was.on) {
      return;
    }
    swallow();
    store.set(HINT_KEY, String(HINT_TIMES));
    was.box.removeAttribute("data-drag");
    was.box.style.removeProperty("--nk-pull");
    open(staysOpen(was.dx, was.was) ? was.box : null);
  };
  view.addEventListener("pointerup", end);
  view.addEventListener("pointercancel", end);
  // While a row is pressed nothing starts a selection; the touchend of a press that opened the menu is cancelled, so
  // iOS shows no callout and sends no click.
  doc.addEventListener("selectstart", (event) => {
    if (root.hasAttribute(PRESSING)) {
      event.preventDefault();
    }
  });
  container.addEventListener("touchend", (event) => {
    if (pressed) {
      pressed = false;
      event.preventDefault();
    }
  });
  container.addEventListener("touchcancel", release);
  // The click that ends a swipe or a long press is not the row's; a tap on an open row closes it.
  container.addEventListener("click", (event) => {
    const box = event.target.closest(".nk-swipe");
    const onRow = box && box.hasAttribute("data-open") && !event.target.closest(".nk-swipe-acts");
    if (ate || onRow) {
      event.stopImmediatePropagation();
      event.preventDefault();
      if (!ate) {
        open(null);
      }
      ate = false;
      view.clearTimeout(ateTimer);
    }
  }, true);
  // A tap anywhere else closes the open row; one on its actions runs it first.
  doc.addEventListener("click", (event) => {
    const shown = container.querySelector(".nk-swipe[data-open]");
    if (shown && !(shown.contains(event.target) && !event.target.closest(".nk-swipe-acts"))) {
      open(null);
    }
  });
  container.addEventListener("contextmenu", (event) => {
    const box = event.target.closest(".nk-swipe");
    if (!box) {
      return;
    }
    event.preventDefault();
    if (drag) {
      view.clearTimeout(drag.press);
      drag = null;
    }
    if (box.firstElementChild.getAttribute("aria-expanded") !== "true") {
      actions(box);
    }
  });
  const list = {
    hint(key) {
      if (key === hinted) {
        if (openKey !== null) {
          open([...boxes()].find((box) => box.dataset.key === openKey) || null);
        }
        return;
      }
      hinted = key;
      openKey = null;
      const first = container.querySelector(".nk-swipe, .nk-pane-row, .nk-row");
      const times = store.get(HINT_KEY);
      const swipes = Boolean(first && first.classList.contains("nk-swipe"));
      if (!hintDue({ times, reduced: view.matchMedia(REDUCED).matches, phone: phone(), first: swipes })) {
        return;
      }
      store.set(HINT_KEY, String((Number(times) || 0) + 1));
      first.setAttribute("data-hint", "");
      first.addEventListener("animationend", () => first.removeAttribute("data-hint"), { once: true });
    },
    close: () => open(null),
  };
  lists.set(container, list);
  return list;
}

// The panel button's glyph (item 16): a panel with a strip at one side and an arrow; the kit fills the strip, turns the
// arrow and presses the button when its aria-expanded is true, and mirrors it on data-side="left".
export function panelGlyph(doc) {
  const svg = doc.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.classList.add("nk-panel-glyph");
  const parts = [
    ["rect", { x: "3.75", y: "4.75", width: "16.5", height: "14.5", rx: "3" }, "nk-panel-frame"],
    ["path", { d: "M15 4.75h2.25a3 3 0 0 1 3 3v8.5a3 3 0 0 1-3 3H15z" }, "nk-panel-strip"],
    ["path", { d: "M15 4.75v14.5" }, "nk-panel-divider"],
    ["path", { d: "M10.4 9.5 8 12l2.4 2.5" }, "nk-panel-arrow"],
  ];
  for (const [tag, attributes, name] of parts) {
    const part = doc.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attributes)) {
      part.setAttribute(key, value);
    }
    part.classList.add(name);
    svg.append(part);
  }
  return svg;
}

// The panel button: side "left" (the menu) or "right" (an item's details), controls the panel's id. setPanel says
// whether the panel shows, with the words of what a press does.
export function panelButton(doc, side, { controls = "", label = "" } = {}) {
  const button = doc.createElement("button");
  button.type = "button";
  button.className = "nk-panel-button";
  button.dataset.side = side;
  if (controls) {
    button.setAttribute("aria-controls", controls);
  }
  button.append(panelGlyph(doc));
  setPanel(button, false, label);
  return button;
}

export function setPanel(button, on, label = "") {
  button.setAttribute("aria-expanded", String(Boolean(on)));
  if (label) {
    button.setAttribute("aria-label", label);
    button.title = label;
  }
}

// The fold of an item's facts (an .nk-facts with an id): a toggle before them, shown on one pane only, where the facts
// stay folded until the person opens them, a choice kept on the device for that screen; an item with no facts has no
// toggle. Answers { set(onePane) }, called on each draw, after the facts.
export function factsFold(doc, facts, { store = deviceStore(doc.defaultView) } = {}) {
  const toggle = doc.createElement("button");
  toggle.type = "button";
  toggle.className = "nk-facts-toggle";
  toggle.setAttribute("aria-controls", facts.id);
  const title = doc.createElement("b");
  const names = doc.createElement("small");
  toggle.append(icon(doc, "expand-more"), title, names);
  facts.before(toggle);
  const key = `${FACTS_KEY}.${facts.id}`;
  let one = false;
  const apply = () => {
    const words = wordsOf(doc);
    const shown = factsShown(store.get(key), one);
    toggle.hidden = !one || !facts.childElementCount;
    toggle.setAttribute("aria-expanded", String(shown));
    toggle.title = shown ? words.hide : words.show;
    title.textContent = words.details;
    names.textContent = shown ? "" : [...facts.querySelectorAll("dt")].map((each) => each.textContent).join(" · ");
    // With no facts the empty list stays, its padding the room between the header and its bar.
    facts.hidden = !shown && facts.childElementCount > 0;
  };
  toggle.addEventListener("click", () => {
    store.set(key, toggle.getAttribute("aria-expanded") === "true" ? "0" : "1");
    apply();
  });
  return {
    set(onePane) {
      one = onePane;
      apply();
    },
  };
}
