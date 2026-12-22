// The NDS's item header (#3514, nds/components/item-header; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html,
// its itemHead): the chosen item's header of a Split, one function for every screen that draws one. The tile, the title
// with its state chip (state.js's stateChip, in tags) over a line; the actions in one order, primary (filled), secondary
// (outlined, then an icon of the item's own), the command (actions.js's commandButton, compact), the menu (⋮); then,
// separated, the end: a screen's pane button, the whole width and the close. The close says where it goes: on one pane a
// link over the title that names the list it returns to ("‹ All Projects"), beside a list the glyph and the word Close.
// Both carry data-split-close, so split.js's splitFrame closes the item from either. Every text through textContent.

import { icon as kitIcon } from "./icons.js";

// The actions in the one order of the header: primary, secondary, the command, the menu (each optional).
export function actionsInOrder({ primary = [], secondary = [], command = null, menu = null } = {}) {
  return [...primary, ...secondary, ...(command ? [command] : []), ...(menu ? [menu] : [])];
}

// The words of the link a phone's close is: the list it returns to, else (a tab with no name) the close's own word, so
// the link never reads "‹ undefined".
export function backWords(list, close) {
  return typeof list === "string" && list ? list : close;
}

// Builds the header. doc: the document; icon(name): an icon's svg, the kit's own when none is given (a Reef's screen, which
// gets this module as element.itemHeader, #3617, draws the portal's glyphs that way); ids: the ids a screen and its tests rely on
// ({ head, name, line, facts, back, close, widen }, each optional); tags and own: a class each for the title's chips and
// the item's own actions, beside the kit's. Returns its parts ({ head, top, tile, titles, title, name, tags, line,
// actions, own, end, widen, close, back, facts }), act(spec) that draws the actions in the one order (spec as
// actionsInOrder's) and say({ close, back }) that writes the close's words: Close, and the list it returns to.
export function itemHeader(doc, { icon = (name) => kitIcon(doc, name), ids = {}, tags: tagsClass = "", own: ownClass = "" } = {}) {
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
  const head = h("header", "nk-item-head", ids.head);
  const view = doc.defaultView;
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
  const actions = h("div", "nk-item-actions");
  const own = h("span", ["nk-item-own", ownClass].filter(Boolean).join(" "));
  // The end, separated: whole width and close, beside a list only (kit.css).
  const end = h("span", "nk-item-end");
  const widen = button("nk-icon-action nk-item-widen", ids.widen);
  widen.setAttribute("data-split-widen", "");
  widen.append(icon("fullscreen"), icon("fullscreen-exit"));
  const close = button("nk-item-close", ids.close);
  close.setAttribute("data-split-close", "");
  const closeWord = h("span");
  close.append(icon("close"), closeWord);
  end.append(widen, close);
  actions.append(own, end);
  top.append(tile, titles, actions);
  const facts = h("dl", "nk-facts", ids.facts);
  head.append(back, top, facts);
  // The rule before whole width shows only after another action on its line: once the actions wrap and the end starts
  // a line, data-line-start takes it away (the mockup's .ih.stack .ih-std). Read on each resize and after each draw.
  const placeRule = () => {
    const at = end.getBoundingClientRect();
    end.toggleAttribute("data-line-start", at.width > 0 && at.left - actions.getBoundingClientRect().left < 1);
  };
  const later = () => view && view.requestAnimationFrame(placeRule);
  if (view && view.ResizeObserver) {
    new view.ResizeObserver(placeRule).observe(actions);
  }
  return {
    head, top, tile, titles, title, name, tags, line, actions, own, end, widen, close, back, facts,
    act(spec) {
      own.replaceChildren(...actionsInOrder(spec));
      later();
    },
    say({ close: closeText, back: list }) {
      closeWord.textContent = closeText;
      close.title = closeText;
      backWord.textContent = backWords(list, closeText);
      later();
    },
  };
}
