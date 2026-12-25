// The NDS's name origin (#1730, nds/components/name-origin; the mockup docs/specs/portal-pattern/status-names.html): why an
// item has its name. In a row, what the name means, quiet beside it; in the item's header, the origin under the name with the
// link to the page it was taken from. The three are what a Nereid's image says, untrusted and in English whatever the portal's
// language (owner, 2026-12-24): textContent only, lang="en". What an item does not say draws nothing.

import { outsideLink } from "./outside-link.js";

const SOURCE = { en: "Source:", pt: "Fonte:" };
const said = (text) => (typeof text === "string" && text ? text : null);

function quoted(doc, tag, className, text) {
  const node = doc.createElement(tag);
  node.className = className;
  node.lang = "en";
  node.textContent = text;
  return node;
}

// What the name means, for the end of the row's .nk-pane-row-name after a space, so the row's one line cuts it before the
// name; null when there is none.
export function rowMeaning(doc, meaning) {
  return said(meaning) && quoted(doc, "span", "nk-pane-row-meaning", meaning);
}

// Fills the header's .nk-item-origin from an item's { nameOrigin, nameLink }, hidden with no origin. The same words again
// change nothing, so a refresh keeps the focus on the link.
export function drawOrigin(block, item) {
  const doc = block.ownerDocument;
  const origin = said(item && item.nameOrigin);
  const lang = String(doc.documentElement.lang || "").slice(0, 2);
  const shown = JSON.stringify(origin ? [origin, item.nameLink, lang] : null);
  if (block.dataset.shown === shown) {
    return;
  }
  block.dataset.shown = shown;
  block.hidden = !origin;
  const link = origin && outsideLink(doc, item.nameLink, SOURCE[lang] || SOURCE.en);
  block.replaceChildren(...(origin ? [quoted(doc, "p", "nk-item-line", origin)] : []), ...(link ? [link] : []));
}
