// The NDS dialog (#4753, nds/components/dialog; the mockup docs/specs/portal-pattern/message-cards.html): a window centred over the screen, for reading one
// thing whole and going back to where one was. It fills the <dialog> of actions.js's modal, which keeps the focus inside, closes on Escape and
// gives the focus back. Two sizes, one form: normal, and large by its button or F. On a phone it is the whole screen, and has no size to choose.
import { icon } from "./icons.js";

const WORDS = {
  en: { close: "Close", larger: "Larger window", smaller: "Smaller window" },
  "pt-BR": { close: "Fechar", larger: "Janela maior", smaller: "Janela menor" },
};
const FIELDS = ["INPUT", "TEXTAREA", "SELECT"];

// Whether a key belongs to the page: a person who types, and a browser's own (Ctrl and +), keep theirs.
export function isOurs(event) {
  const at = event.composedPath?.()[0] || event.target;
  return !(event.defaultPrevented || event.isComposing || event.ctrlKey || event.metaKey || event.altKey || FIELDS.includes(at?.tagName) || at?.isContentEditable);
}

// A round button of the window: its label is its name and its tooltip, with the key that does the same.
export function iconAction(doc, { glyph, label, key = "", at, run }) {
  const node = doc.createElement("button");
  node.type = "button";
  node.className = "nk-icon-action";
  node.dataset.key = at;
  if (glyph) {
    node.append(icon(doc, glyph));
  }
  nameAction(node, label, key);
  node.addEventListener("click", run);
  return node;
}
export function nameAction(node, label, key = "") {
  node.setAttribute("aria-label", label);
  node.title = key ? `${label} (${key})` : label;
}

// Fills `box`, a modal's <dialog>. Options: lang; close(); large, whether it opens large; keys, what else a key does in it, { <event.key>: run(event) },
// where a run that did nothing answers false. Answers { title, tools, body, foot, large(on), isLarge(), isChosen(), hold(), end() }: the four places to fill, the first
// takes the room; isChosen() says whether the person set the size; hold() gives the focus to `rest`, which a caller may set, when what had it is gone; end() leaves the box for another form.
export function windowIn(box, { lang, close, large = false, keys = {} }) {
  const doc = box.ownerDocument;
  const words = Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en;
  const place = (tag, name) => {
    const node = doc.createElement(tag);
    node.className = `nk-window-${name}`;
    return node;
  };
  const [head, title, tools, body, foot] = [place("header", "head"), place("div", "title"), place("div", "tools"), place("div", "body"), place("footer", "foot")];
  const found = { title, tools, body, foot, rest: box };
  // A person chose the size: who opened the window decides it no more.
  let chosen = false;
  const turn = () => {
    chosen = true;
    found.large(!found.isLarge());
  };
  const sized = iconAction(doc, { glyph: "open-in-full", label: words.larger, key: "F", at: "size", run: () => turn() });
  sized.classList.add("nk-window-size");
  found.isChosen = () => chosen;
  found.isLarge = () => box.hasAttribute("data-large");
  found.large = (on) => {
    box.toggleAttribute("data-large", on);
    sized.replaceChildren(icon(doc, on ? "close-fullscreen" : "open-in-full"));
    nameAction(sized, on ? words.smaller : words.larger, "F");
  };
  found.hold = () => {
    // One drawn in its place on a page (the NDS's) takes the focus from nobody.
    if (!box.matches(":modal")) {
      return;
    }
    const at = box.getRootNode().activeElement;
    if (!at || !box.contains(at) || at.disabled) {
      found.rest.focus({ preventScroll: true });
    }
  };
  const pressed = (event) => {
    const run = Object.hasOwn(keys, event.key) ? keys[event.key] : event.key.toLowerCase() === "f" ? () => (sized.getClientRects().length > 0 ? turn() : false) : null;
    if (run && isOurs(event) && run(event) !== false) {
      event.preventDefault();
      event.stopPropagation();
      found.hold();
    }
  };
  // A click that disabled its own button would leave the keys with nobody.
  const clicked = () => found.hold();
  box.addEventListener("keydown", pressed);
  box.addEventListener("click", clicked);
  found.end = () => {
    box.removeEventListener("keydown", pressed);
    box.removeEventListener("click", clicked);
  };
  // A click on the window's own ground keeps the keys in it.
  box.tabIndex = -1;
  found.large(large);
  head.append(title, tools, sized, iconAction(doc, { glyph: "close", label: words.close, at: "close", run: () => close() }));
  box.replaceChildren(head, body, foot);
  return found;
}
