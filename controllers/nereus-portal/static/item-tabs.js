// An opened item in tabs joined to their panel (#4867, nds/patterns/item-tabs, the mockup docs/specs/portal-pattern/item-screen.html): a
// header that stays (the name, its state, Edit and the more menu), a row of tabs, and the open tab's panel, which alone scrolls. The way
// back, refresh and Commands are the shell's top bar's (item-top.js). A kind's screen says what its tabs hold; nothing here knows a kind.
//
// On a narrow pane the panels stand side by side in a box that scrolls sideways and stops at a tab, so a swipe is the browser's own scroll:
// a finger that goes down scrolls the panel, one on the tabs scrolls their row, and neither changes the tab. On a wide one (the pane's
// data-width) a press and the keys alone do.
//
// Every text an object or a contract gives comes as a text or as a node its own screen made; none is ever markup.
import { icon } from "./icons.js";
import { stateChip } from "./state.js";
import { reveal, settle } from "./tabs.js";

// How long after the last move of a swipe the panels are at rest, and the most a move of our own takes.
const REST_MS = 120;
const GLIDE_MS = 600;
const EDGE = 4;
// The panels beside, where a press of an edge's arrow takes the row.
const NUDGE = 140;

// Where a key leads from tab at of count: the arrows stop at the ends; -1 for a key that is not the row's.
export function keyTo(key, at, count) {
  const to = { ArrowRight: Math.min(count - 1, at + 1), ArrowLeft: Math.max(0, at - 1), Home: 0, End: count - 1 };
  return Object.hasOwn(to, key) ? to[key] : -1;
}

// The tab asked for when the item has it, else its first.
export const tabOf = (tabs, asked) => (tabs.some((each) => each.id === asked) ? asked : tabs[0]?.id ?? "");

const calm = (view) => view.matchMedia("(prefers-reduced-motion: reduce)").matches;

function maker(doc) {
  return (tag, className = "", ...inside) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (tag === "button") {
      node.type = "button";
    }
    node.append(...inside.filter((each) => each !== null && each !== undefined));
    return node;
  };
}

// The header, the tabs and the panels of one pane. ids: what its elements' ids start with; picked(id): the person moved to a tab.
// Answers { nodes, head(what), draw(what), go(id, how), panel(id) }.
export function itemTabs(doc, { ids, picked }) {
  const view = doc.defaultView;
  const h = maker(doc);
  const name = h("h1", "nk-itab-name");
  const state = h("span", "nk-itab-state");
  const acts = h("span", "nk-itab-acts");
  const head = h("header", "nk-itab-head", name, state, acts);
  let marks = [];
  const row = h("div", "nk-itab-list");
  row.setAttribute("role", "tablist");
  const edge = (side, glyph, by) => {
    const button = h("button", "nk-itab-edge", icon(doc, glyph));
    button.dataset.side = side;
    // The row scrolls by touch and follows the keys: the arrow is a mouse's alone.
    button.tabIndex = -1;
    button.setAttribute("aria-hidden", "true");
    button.addEventListener("click", () => row.scrollBy({ left: by, behavior: calm(view) ? "auto" : "smooth" }));
    return button;
  };
  const line = h("div", "nk-itab-row", row, edge("start", "chevron-left", -NUDGE), edge("end", "chevron-right", NUDGE));
  const box = h("div", "nk-itab-panels");
  const held = new Map();
  let [order, at, width] = [[], "", 0];
  let [going, resting] = [null, null];

  const edges = () => {
    line.toggleAttribute("data-before", row.scrollLeft > EDGE);
    line.toggleAttribute("data-after", row.scrollLeft + row.clientWidth < row.scrollWidth - EDGE);
  };
  const leftOf = (id) => {
    const node = held.get(id)?.panel;
    return node ? node.offsetLeft - box.firstElementChild.offsetLeft : 0;
  };
  // The tab said, as soon as the swipe passes its half.
  const mark = () => {
    for (const [id, { tab }] of held) {
      tab.setAttribute("aria-selected", String(id === at));
    }
    settle(row);
    if (held.has(at)) {
      reveal(row, held.get(at).tab);
    }
    edges();
  };
  // The other panels are out of the way of the keys and of a screen reader: only once the panels rest, or the finger would lose its own.
  const rest = () => {
    for (const [id, { panel }] of held) {
      panel.inert = id !== at;
      panel.tabIndex = id === at ? 0 : -1;
    }
  };
  const place = (behavior = "auto") => {
    if (!held.has(at)) {
      return;
    }
    view.clearTimeout(going);
    going = view.setTimeout(() => {
      going = null;
      heard();
    }, behavior === "smooth" ? GLIDE_MS : REST_MS);
    box.scrollTo({ left: leftOf(at), behavior });
  };
  // glides: a touch's own move; a wide pane changes at once.
  const glides = () => view.getComputedStyle(box).overflowX === "auto" && !calm(view);
  function go(id, { focus = false, say = true } = {}) {
    if (!held.has(id)) {
      return;
    }
    const other = id !== at;
    at = id;
    view.clearTimeout(resting);
    mark();
    rest();
    place(other && glides() ? "smooth" : "auto");
    if (focus) {
      held.get(id).tab.focus({ preventScroll: true });
      settle(row);
    }
    if (other && say) {
      picked(id);
    }
  }

  row.addEventListener("scroll", edges, { passive: true });
  row.addEventListener("click", (event) => {
    const tab = event.target.closest('[role="tab"]');
    if (tab) {
      go(tab.dataset.tab);
    }
  });
  row.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
      return;
    }
    const to = keyTo(event.key, order.indexOf(at), order.length);
    if (to >= 0) {
      // Answered here, so the shell's own keys of a row (tabs.js), which only move the focus, leave it alone.
      event.preventDefault();
      go(order[to], { focus: true });
    }
  });
  // Where the panels are says the tab. Asked again when a move of our own is over: a swipe may have ended within it.
  function heard() {
    // A scroll the browser made as the pane was hidden, shown or resized moves no tab.
    if (going || !width || box.clientWidth !== width) {
      return;
    }
    const near = order[Math.round(box.scrollLeft / width)];
    if (near && near !== at) {
      at = near;
      mark();
      picked(at);
    }
    view.clearTimeout(resting);
    resting = view.setTimeout(rest, REST_MS);
  }
  box.addEventListener("scroll", (event) => {
    // A panel's own scroll moves no tab.
    if (event.target === box) {
      heard();
    }
  }, { passive: true });
  new view.ResizeObserver(() => {
    if (box.clientWidth !== width) {
      width = box.clientWidth;
      if (width) {
        place();
        reveal(row, held.get(at)?.tab ?? row);
      }
    }
    edges();
  }).observe(box);

  const made = ({ id }) => {
    const [label, count] = [h("span"), h("span", "nk-itab-count")];
    const tab = h("button", "nk-itab", label, count);
    const panel = h("section", "nk-itab-panel");
    tab.setAttribute("role", "tab");
    tab.id = `${ids}-tab-${id}`;
    tab.dataset.tab = id;
    tab.setAttribute("aria-controls", `${ids}-panel-${id}`);
    panel.setAttribute("role", "tabpanel");
    panel.id = `${ids}-panel-${id}`;
    panel.dataset.panel = id;
    panel.setAttribute("aria-labelledby", tab.id);
    return { tab, panel, label, count };
  };

  return {
    nodes: [head, line, box],
    // what: { name, state ({ key, word } or null), marks (nodes: what it is beside its state, a built-in Role's), acts (nodes) }.
    head(what) {
      name.textContent = what.name;
      row.setAttribute("aria-label", what.name);
      state.replaceChildren(...(what.state ? [stateChip(doc, what.state.key, what.state.word)] : []));
      state.hidden = !what.state;
      marks.forEach((each) => each.remove());
      marks = what.marks || [];
      state.after(...marks);
      acts.replaceChildren(...what.acts);
    },
    // tabs: [{ id, label, count (null for none), alert (words for what needs the person, "" for none) }]; tab: the one asked for. item: what
    // the tabs are of: another one starts at its top.
    draw({ tabs, tab, item }) {
      const fresh = row.dataset.item !== item;
      row.dataset.item = item;
      for (const id of [...held.keys()].filter((each) => !tabs.some((one) => one.id === each))) {
        held.get(id).tab.remove();
        held.get(id).panel.remove();
        held.delete(id);
      }
      tabs.forEach((each, index) => {
        if (!held.has(each.id)) {
          held.set(each.id, made(each));
        }
        const own = held.get(each.id);
        own.label.textContent = each.label;
        own.count.textContent = Number.isInteger(each.count) ? String(each.count) : "";
        own.count.hidden = !Number.isInteger(each.count);
        own.tab.querySelector(".nk-itab-alert")?.remove();
        if (each.alert) {
          own.tab.append(h("span", "nk-itab-alert", h("span", "nk-said", each.alert)));
        }
        // Moved only when it is out of its place: a node moved loses the focus and its scroll.
        for (const [parent, node] of [[row, own.tab], [box, own.panel]]) {
          if (parent.children[index] !== node) {
            parent.insertBefore(node, parent.children[index] || null);
          }
        }
        if (fresh) {
          own.panel.scrollTop = 0;
        }
      });
      const [had, now] = [order.join(), tabs.map((each) => each.id)];
      order = now;
      const to = tabOf(tabs, tab);
      if (fresh || to !== at || had !== now.join()) {
        at = to;
        mark();
        rest();
        place();
      }
    },
    go,
    at: () => at,
    panel: (id) => held.get(id)?.panel ?? null,
  };
}

// What a panel holds -------------------------------------------------------------------------------------------------------------------

// Overview's rows, one for each other tab, which each opens: rows [{ id, label, count, line, alert }].
export function hubOf(doc, rows, open) {
  const h = maker(doc);
  return h("div", "nk-itab-hub", ...rows.map(({ id, label, count, line, alert }) => {
    const words = h("span", "nk-itab-hub-line", line || "");
    words.toggleAttribute("data-alert", Boolean(alert));
    const row = h("button", "nk-itab-hub-row", h("span", "nk-itab-hub-name", h("span", "", label), Number.isInteger(count) ? h("span", "nk-itab-count", String(count)) : null), line ? words : null, icon(doc, "chevron-right"));
    row.dataset.id = `open ${id}`;
    row.addEventListener("click", () => open(id));
    return row;
  }));
}

// Why the item is not Ready: what it means, in bold, then the reason; more, { label, run }, leads to its tab.
export function noticeOf(doc, { tone, title, text, more = null }) {
  const h = maker(doc);
  const button = more && h("button", "nk-button", more.label);
  if (button) {
    button.dataset.id = "see";
    button.addEventListener("click", more.run);
  }
  const node = h("div", "nk-itab-notice", h("span", "", title ? h("b", "", title) : null, text || null), button);
  node.dataset.tone = tone;
  node.setAttribute("role", "status");
  return node;
}

// Pairs of a label and its value, in columns where there is room: [{ label, value (a text or a node), line }].
export function pairsOf(doc, pairs) {
  const h = maker(doc);
  return h("dl", "nk-itab-pairs", ...pairs.map(({ label, value, line }) => h("div", "", h("dt", "", label), h("dd", "", value, line ? h("small", "", line) : null))));
}

// A part of Details with a title of its own, and what acts on it at its right.
export function blockOf(doc, title, act, ...inside) {
  const h = maker(doc);
  return h("section", "nk-itab-block", h("header", "", h("h2", "", title), act), ...inside);
}

// A table whose rows are lines on a narrow pane. Its roles are written, since a table that is laid out as a block loses them. rows:
// [[cell]], a cell a text, a node or null; said: a word before a value that stands alone without its column's name, by column.
export function tableOf(doc, label, heads, rows, said = []) {
  const h = maker(doc);
  const as = (node, role) => {
    node.setAttribute("role", role);
    return node;
  };
  const cell = (each, index) => as(h("td", "", said[index] && each ? h("span", "nk-itab-said", `${said[index]} `) : null, each), "cell");
  const table = as(h("table", "nk-itab-table",
    as(h("thead", "", as(h("tr", "", ...heads.map((each) => as(h("th", "", each), "columnheader"))), "row")), "rowgroup"),
    as(h("tbody", "", ...rows.map((each) => as(h("tr", "", ...each.map(cell)), "row"))), "rowgroup")), "table");
  table.setAttribute("aria-label", label);
  return table;
}

// What a panel does, at its top: a quiet line and its own button, { id, label, icon, run(from) }.
export function panelHead(doc, line, act) {
  const h = maker(doc);
  const button = act && h("button", "nk-button", icon(doc, act.icon), act.label);
  if (button) {
    button.dataset.act = act.id;
    button.addEventListener("click", () => act.run(button));
  }
  return line || button ? h("div", "nk-itab-panel-head", h("span", "", line || ""), button) : null;
}
