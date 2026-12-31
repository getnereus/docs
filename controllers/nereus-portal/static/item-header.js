// The NDS's item header (#3514, #3800, nds/components/item-header; the mockup docs/specs/portal-pattern/ship-reefs.html):
// the chosen item's header of a Split and the command bar under it, one function for every screen that draws one. The
// header holds the tile, the title with its state chip (state.js's stateChip, in tags) over a line, and the facts; no
// control sits beside the title. The bar is a strip of its own, always at the left, that stays at the pane's top while
// the header scrolls away: the list's fold | what depends on the item and on who looks, Delete last | Show YAML, Command
// and Close. Each control is an icon and a word. What does not fit leaves whole for More, which shows only then. On one
// pane the fold and Close are gone: the way back is the link over the title that names the list ("‹ All Projects").
// Once the title scrolls away there, the compact header takes its place over the bar (#3776): the same way back, the name
// and its state; at the top it is gone and the whole header is back. It shows only where the top bar does not name the
// item already: an item opened inside a Project, an Organization or a team, whose bar names the outer one.
// Where the item is a screen of its own on a desktop (#4691) the shell names it in the top bar and has its bar alone, in the row under
// it (commandsRow below); the screen then hides this head, and with it the bar.
// Both closes carry data-split-close, so split.js's splitFrame closes the item from either. Every text through textContent.

import { menu } from "./actions.js";
import { icon as kitIcon } from "./icons.js";
import { panelGlyph } from "./listrow.js";

// The gap between two controls and the width of a rule, as kit.css draws them.
const GAP = 8;
const RULE = 1;
// The compact header's height, as kit.css draws it: where the bar stays while it shows (--nk-item-top).
const COMPACT = 44;
// What every item has, whichever its kind, in its order: after the item's own actions.
const STANDARD = ["yaml", "command"];

const WORDS = {
  en: { command: "Command", more: "More", bar: (name) => `Commands of ${name}` },
  pt: { command: "Comando", more: "Mais", bar: (name) => `Comandos de ${name}` },
};
// The words of a bar of commands, said by a list's too (#4766, data-table.js): more, its More button's, and bar(name), the bar's own name.
export const barWords = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;
const wordsOf = (doc) => barWords(doc.documentElement && doc.documentElement.lang);

// The item's own actions in the bar's one order: the main one first (the first primary, else the first secondary), the
// others, the destructive ones after them, Delete last. Each { id, danger, ... }; what every item has comes after them.
export function actionsInOrder({ primary = [], secondary = [], others = [] } = {}) {
  const all = [...primary, ...secondary, ...others];
  const rank = (each) => (each.id === "delete" ? 2 : each.danger ? 1 : 0);
  return [0, 1, 2].flatMap((at) => all.filter((each) => rank(each) === at));
}

// What leaves the bar for More, given the room: controls in the bar's order, each { id, kind, width, main }, kind
// "action", "standard" (Show YAML, the command, a pane button) or "close". Nothing leaves while all fit. Else More takes its
// width and they leave in one order until the rest fit: Delete, Show YAML, the command, the other standard ones, then the
// item's actions from the left; the main action and Close never leave. gone, the ids that are under More already; rules, whether a rule parts
// the item's actions from the rest, as in this bar. Returns the ids that left.
export function leaving(controls, room, more, gone = [], rules = true) {
  const left = new Set(gone);
  const total = () => {
    const kept = controls.filter((each) => !left.has(each.id));
    const count = kept.length + (left.size ? 1 : 0);
    const own = kept.some((each) => each.kind === "action");
    const ruled = rules && own && (left.size > 0 || kept.some((each) => each.kind !== "action"));
    return kept.reduce((sum, each) => sum + each.width, 0) + (left.size ? more : 0) + GAP * Math.max(0, count - 1) + (ruled ? RULE + GAP : 0);
  };
  const standard = controls.filter((each) => each.kind === "standard");
  const named = ["yaml", "command"];
  const order = [
    ...controls.filter((each) => each.id === "delete" && !each.main),
    ...named.flatMap((id) => standard.filter((each) => each.id === id)),
    ...standard.filter((each) => !named.includes(each.id)),
    ...controls.filter((each) => each.kind === "action" && each.id !== "delete" && !each.main),
  ];
  for (const each of order) {
    if (total() <= room) {
      break;
    }
    left.add(each.id);
  }
  return [...left];
}

// How many of an item's main actions a phone's bar says in words.
const IN_WORDS = 2;

// What is under More on a phone whatever fits, where a kind's list is a table on a desktop (#4689, 0.5.0, proposed): all but the first
// main actions and Close. What destroys is never in words there. Returns the ids.
export function underMore(controls) {
  const words = new Set(controls.filter((each) => each.kind === "action" && !each.danger).slice(0, IN_WORDS));
  return controls.filter((each) => each.kind !== "close" && !words.has(each)).map((each) => each.id);
}

// The words of the link a phone's close is: the list it returns to, else (a tab with no name) the close's own word, so
// the link never reads "‹ undefined".
export function backWords(list, close) {
  return typeof list === "string" && list ? list : close;
}

// Builds the header and its bar. doc: the document; icon(name): an icon's svg, the kit's own when none is given (a Reef's screen,
// which gets this module as element.itemHeader, #3617, draws the portal's glyphs that way); ids: the ids a screen and its
// tests rely on ({ head, name, line, facts, back, close, widen }, each optional); tags and own: a class each for the
// title's chips and the item's own actions, beside the kit's. Returns its parts ({ head, bar, top, tile, titles, title,
// name, tags, line, own, end, widen, close, back, facts }): the screen puts head and then bar in the item's pane, in that
// order and before splitFrame, and hides both by hiding head. holding(open) runs More's menu for a screen that holds its
// redraws or its keys while a menu is open (Approvals). inWords false keeps on a phone every button that fits, whatever the kind's
// list is on a desktop (a Reef's screen, #4694, whose phone is as it was). end is where a pane button of the screen's own goes.
//
// act({ item, primary, secondary, others, yaml, command }) draws the bar. item is the opened item's id, its name when two
// never share one: an action picked in More runs only on the item More was opened on. primary and secondary are the screen's own buttons,
// each with its icon in data-icon, its word its text (or data-word, for a button of an icon alone) and data-danger when it
// destroys; others are entries { id, label, icon, danger, run(from) } the bar makes buttons of; yaml is a button and
// command actions.js's commandButton. say({ close, back }) writes the close's words: Close, and the list it returns to.
export function itemHeader(doc, { icon = (name) => kitIcon(doc, name), ids = {}, tags: tagsClass = "", own: ownClass = "", inWords = true, holding = (open) => open() } = {}) {
  const h = (tag, className, id) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (id) {
      node.id = id;
    }
    return node;
  };
  const button = (className, id) => {
    const node = h("button", className, id);
    node.type = "button";
    return node;
  };
  const rule = () => {
    const node = h("span", "nk-item-rule");
    node.setAttribute("aria-hidden", "true");
    return node;
  };
  const view = doc.defaultView;
  const head = h("header", "nk-item-head", ids.head);
  // On one pane, the close: a link over the title that names the list (kit.css shows it only there).
  const back = button("nk-item-back", ids.back);
  back.setAttribute("data-split-close", "");
  // The ‹ is drawn, never read: the link's name is the list's.
  const arrow = h("span");
  arrow.setAttribute("aria-hidden", "true");
  arrow.textContent = "‹ ";
  const backWord = h("span");
  back.append(arrow, backWord);
  const top = h("div", "nk-item-top");
  const tile = h("span", "nk-item-tile");
  tile.setAttribute("aria-hidden", "true");
  const titles = h("div", "nk-item-titles");
  const title = h("h2", "nk-item-title");
  const name = h("span", "", ids.name);
  const tags = h("span", tagsClass);
  title.append(name, tags);
  const line = h("p", "nk-item-line", ids.line);
  titles.append(title, line);
  top.append(tile, titles);
  const facts = h("dl", "nk-facts", ids.facts);
  head.append(back, top, facts);

  // The bar: the fold, the item's own, what every item has. split.js writes the fold's words and state.
  const bar = h("div", "nk-item-bar");
  bar.setAttribute("role", "group");
  const widen = button("nk-panel-button nk-item-widen", ids.widen);
  widen.setAttribute("data-split-widen", "");
  widen.dataset.side = "left";
  widen.append(panelGlyph(doc));
  const own = h("span", ["nk-item-own", ownClass].filter(Boolean).join(" "));
  const between = rule();
  const more = button("nk-bar-button nk-item-more");
  more.setAttribute("aria-haspopup", "menu");
  more.setAttribute("aria-expanded", "false");
  const moreWord = h("span", "nk-bar-word");
  more.append(icon("more"), moreWord);
  const end = h("span", "nk-item-end");
  const close = button("nk-bar-button nk-item-close", ids.close);
  close.setAttribute("data-split-close", "");
  const closeWord = h("span", "nk-bar-word");
  close.append(icon("close"), closeWord);
  end.append(close);
  bar.append(widen, rule(), own, more, end);

  // The controls between the fold and Close, in the bar's order: { id, kind, node, icon, danger, main }.
  let drawn = [];
  const away = new Set();
  let item = null;
  const itemOf = () => item ?? name.textContent;
  const wordOf = (node) => {
    const word = node.querySelector(".nk-bar-word");
    return ((word || node).textContent || "").trim();
  };

  // A button in the bar's one form: its icon (its own svg, else data-icon's), then its word. The fill and the tone of a
  // button elsewhere go; a button that left the bar gives the focus to More, where the person pressed it.
  const dress = (node, { icon: glyph = "", word = "", danger = false } = {}) => {
    if (node.classList.contains("nk-bar-button")) {
      return node;
    }
    const said = word || node.dataset.word || "";
    let words = node.querySelector(":scope > .nk-bar-word");
    if (!words) {
      words = h("span", "nk-bar-word");
      if (said) {
        words.textContent = said;
      } else {
        words.append(...[...node.childNodes].filter((each) => each.nodeName.toLowerCase() !== "svg"));
      }
      const last = [...node.children].filter((each) => each.nodeName.toLowerCase() === "svg").pop();
      if (last) {
        last.after(words);
      } else {
        node.prepend(icon(glyph || node.dataset.icon || "default"), words);
      }
    }
    if (danger || node.dataset.tone === "error") {
      node.dataset.danger = "";
    }
    delete node.dataset.variant;
    delete node.dataset.tone;
    node.classList.remove("nk-icon-action");
    node.classList.add("nk-bar-button");
    const focus = node.focus;
    node.focus = (options) => (away.has(node) && bar.contains(node) ? more.focus(options) : focus.call(node, options));
    return node;
  };

  // The compact header (#3776), in the pane only while it shows: its arrow is the back link pressed from further down,
  // which is out of the tab order meanwhile, so there is one way back at a time.
  const compact = h("div", "nk-item-compact");
  const strip = h("div");
  const compactBack = button("nk-icon-action");
  compactBack.append(icon("back"));
  compactBack.addEventListener("click", () => back.click());
  const compactName = h("b");
  strip.append(compactBack, compactName);
  compact.append(strip);
  let pane = null;
  const settle = () => {
    const now = head.closest(".nk-pane-item");
    if (now !== pane) {
      if (pane) {
        pane.removeEventListener("scroll", settle);
      }
      pane = now;
      if (pane) {
        pane.addEventListener("scroll", settle, { passive: true });
      }
    }
    if (!pane) {
      return;
    }
    const frame = pane.closest(".nk-split");
    const on = Boolean(frame) && frame.dataset.panes === "one" && !head.hidden && pane.scrollTop > 0
      && (doc.getElementById("app-title") || {}).textContent !== name.textContent
      && title.getBoundingClientRect().bottom <= pane.getBoundingClientRect().top + COMPACT;
    if (on) {
      compactBack.setAttribute("aria-label", backWord.textContent);
      compactBack.title = backWord.textContent;
      compactName.textContent = name.textContent;
      const chip = title.querySelector(".nk-state-chip:not([hidden])");
      const copy = chip && chip.cloneNode(true);
      if (copy) {
        copy.removeAttribute("id");
      }
      // The arrow stays where it is, so it keeps the focus.
      while (compactName.nextSibling) {
        compactName.nextSibling.remove();
      }
      if (copy) {
        strip.append(copy);
      }
      if (!compact.isConnected) {
        head.before(compact);
        pane.style.setProperty("--nk-item-top", `${COMPACT}px`);
        // Before the link hides: a reader never stands on what it cannot say.
        if (back.getRootNode().activeElement === back) {
          compactBack.focus({ preventScroll: true });
        }
        back.tabIndex = -1;
        back.setAttribute("aria-hidden", "true");
      }
    } else if (compact.isConnected) {
      const held = compact.contains(compact.getRootNode().activeElement);
      compact.remove();
      pane.style.removeProperty("--nk-item-top");
      back.removeAttribute("tabindex");
      back.removeAttribute("aria-hidden");
      if (held) {
        back.focus({ preventScroll: true });
        // Grown to two panes, the link is not drawn and takes no focus: the bar's Close does.
        if (back.getRootNode().activeElement !== back) {
          close.focus({ preventScroll: true });
        }
      }
    }
  };

  // What fits, measured on the bar's real width: the words of the language, a button the screen hides and a busy one's
  // word all change it. A hidden pane has no width, and is measured once it shows.
  let watch = null;
  const measure = () => {
    if (!view || !bar.isConnected) {
      return;
    }
    settle();
    const words = wordsOf(doc);
    moreWord.textContent = words.more;
    bar.setAttribute("aria-label", words.bar(name.textContent));
    const root = bar.getRootNode();
    const focused = root.activeElement || doc.activeElement;
    bar.removeAttribute("data-empty");
    const all = [...drawn, ...[...end.children].map((node) => (node === close ? { id: "close", kind: "close", node } : { id: node.id || "pane", kind: "standard", node }))];
    for (const each of all) {
      each.node.removeAttribute("data-away");
    }
    more.removeAttribute("data-away");
    between.removeAttribute("data-away");
    const wide = (node) => node.getBoundingClientRect().width;
    const style = view.getComputedStyle(bar);
    const inner = bar.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    if (inner > 0) {
      const shown = all.map((each) => ({ ...each, width: wide(each.node) })).filter((each) => each.width > 0);
      const fold = wide(widen);
      const frame = bar.closest(".nk-split");
      const under = frame && inWords && frame.dataset.list === "rows" ? underMore(shown) : [];
      const left = new Set(leaving(shown, inner - (fold ? fold + RULE + 2 * GAP : 0), wide(more), under));
      away.clear();
      for (const each of shown.filter((one) => left.has(one.id))) {
        away.add(each.node);
        each.node.setAttribute("data-away", "");
      }
      // While its menu is open More stays, to take the focus back when it closes.
      more.toggleAttribute("data-away", !left.size && more.getAttribute("aria-expanded") !== "true");
      // A request running from a button that left shows on More (NDS AF1): its own button is out of sight.
      if ([...away].some((node) => node.getAttribute("aria-busy") === "true")) {
        more.setAttribute("aria-busy", "true");
      } else {
        more.removeAttribute("aria-busy");
      }
      const kept = shown.filter((each) => !left.has(each.id));
      const mine = kept.some((each) => each.kind === "action");
      between.toggleAttribute("data-away", !(mine && (left.size > 0 || kept.some((each) => each.kind !== "action"))));
      bar.toggleAttribute("data-empty", !fold && !shown.length);
      if (away.has(focused)) {
        more.focus();
      } else if (focused === more && !left.size) {
        const first = kept.find((each) => !each.node.disabled);
        if (first) {
          first.node.focus();
        }
      }
    }
    if (watch) {
      watch.takeRecords();
    }
  };
  if (view && view.ResizeObserver) {
    // The bar too: its padding follows the frame's width, which split.js writes after the header was measured.
    const sizes = new view.ResizeObserver(measure);
    sizes.observe(head);
    sizes.observe(bar);
  }
  if (view && view.MutationObserver) {
    watch = new view.MutationObserver(measure);
    watch.observe(bar, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["hidden", "aria-busy"] });
    watch.observe(title, { subtree: true, childList: true, characterData: true });
  }

  // More holds just what left, in the bar's order, the destructive ones last in a group of their own (menu's rule). A
  // redraw while it is open makes new buttons: the one picked is found again by its id, and only on the item More was opened
  // on, since a redraw may show another one (the first of the list, when this one is gone) or none.
  more.addEventListener("click", async () => {
    const list = [...drawn, ...[...end.children].filter((node) => node !== close).map((node) => ({ id: node.id || "pane", node }))].filter((each) => away.has(each.node));
    const entries = list.map(({ id, node, icon: glyph }) => ({
      id,
      label: id === "command" ? node.getAttribute("aria-label") || wordOf(node) : wordOf(node),
      icon: glyph || node.dataset.icon || "default",
      danger: node.hasAttribute("data-danger"),
      disabled: node.disabled,
    }));
    const asked = itemOf();
    const picked = await holding(() => menu(more, [entries]));
    measure();
    if (head.hidden || itemOf() !== asked) {
      return;
    }
    const found = [...drawn.map((each) => [each.id, each.node]), ...[...end.children].map((node) => [node.id || "pane", node])].find(([id]) => id === picked);
    if (found) {
      found[1].click();
    }
  });

  return {
    head, bar, top, tile, titles, title, name, tags, line, own, end, widen, close, back, facts,
    act({ item: opened = null, primary = [], secondary = [], others = [], yaml = null, command = null } = {}) {
      item = opened;
      // Each control's id, its own once: two buttons of one role stay two.
      const seen = new Set();
      const idOf = (node, at) => {
        const named = node.dataset.role || node.dataset.action || node.dataset.act || node.id;
        const id = named && !seen.has(named) ? named : `action-${at}`;
        seen.add(id);
        return id;
      };
      const given = (node, at) => {
        // A word that stands where an action was (Removed) stays as the screen drew it.
        if (node.nodeName.toLowerCase() === "button") {
          dress(node);
        }
        return { id: idOf(node, at), kind: "action", node, danger: node.hasAttribute("data-danger") };
      };
      const first = primary.map(given);
      const made = others.map((each) => {
        const node = button("");
        node.dataset.act = each.id;
        node.dataset.icon = each.icon || "default";
        node.textContent = each.label;
        dress(node, { danger: each.danger });
        node.addEventListener("click", () => each.run(away.has(node) ? more : node));
        return { id: each.id, kind: each.standard ? "standard" : "action", node, icon: each.icon, danger: Boolean(each.danger) };
      });
      const mine = actionsInOrder({ primary: first, secondary: secondary.map((node, at) => given(node, first.length + at)), others: made.filter((each) => each.kind === "action") });
      if (mine.length && !mine[0].danger) {
        mine[0].main = true;
      }
      const standard = [
        ...(yaml ? [{ id: "yaml", kind: "standard", node: dress(yaml, { icon: "code" }), icon: "code" }] : []),
        ...made.filter((each) => each.kind === "standard").sort((a, b) => STANDARD.indexOf(a.id) - STANDARD.indexOf(b.id)),
        ...(command ? [{ id: "command", kind: "standard", node: dress(command, { word: wordsOf(doc).command }), icon: "terminal" }] : []),
      ];
      drawn = [...mine, ...standard];
      own.replaceChildren(...mine.map((each) => each.node), between, ...standard.map((each) => each.node));
      measure();
    },
    // A pane button of the screen's own (Organizations' Hide details), before Close.
    pane(node) {
      dress(node);
      end.prepend(node);
    },
    say({ close: closeText, back: list }) {
      closeWord.textContent = closeText;
      close.title = closeText;
      backWord.textContent = backWords(list, closeText);
      measure();
    },
  };
}

// The bar alone, in the shell's row under the top bar (#4691): the opened item's buttons as its screen declares them ({ id, label, icon,
// danger }, screens.js), in the same order and form, with the same More for what does not fit. draw({ name, commands, run }) makes the
// buttons again only when they changed, so a read takes no focus, and a button that goes
// leaves it on the row's first, else on beside(); run(id, from) is called with the button pressed.
export function commandsRow(doc, { beside = () => doc.body, ...options } = {}) {
  const header = itemHeader(doc, options);
  let key = "";
  let pressed = () => {};
  return {
    bar: header.bar,
    draw({ name, commands, run }) {
      pressed = run;
      const now = JSON.stringify([doc.documentElement.lang, name, commands]);
      if (key === now) {
        return;
      }
      key = now;
      const held = header.bar.contains(doc.activeElement);
      const act = held && doc.activeElement.dataset.act;
      header.name.textContent = name;
      header.act({ item: name, others: commands.map((each) => ({ ...each, standard: STANDARD.includes(each.id), run: (from) => pressed(each.id, from) })) });
      // The focus on the same button; when it went, on the row's first, and with none on what the shell has beside it.
      if (held && !header.bar.contains(doc.activeElement)) {
        const buttons = [...header.bar.querySelectorAll("[data-act]")];
        (buttons.find((each) => each.dataset.act === act) || buttons[0] || beside()).focus();
      }
    },
  };
}
