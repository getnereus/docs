// Previous and next of an item's own screen (#4689, nds/components/item-header, NDS NV7): from an item to the one before or after it
// in the order its list shows. A screen declares it in its heading, { at, of, before, after }, and the shell draws it beside the
// item's name; each step takes the item's place in the browser's entry (back.js's step), so Back still gives the list.
// Every text through textContent.
import { icon } from "./icons.js";

const WORDS = {
  en: { group: "The item before or after, in the list's order", place: (at, of) => `${at} of ${of}`, before: "Previous", after: "Next" },
  pt: { group: "O item anterior ou o próximo, na ordem da lista", place: (at, of) => `${at} de ${of}`, before: "Anterior", after: "Próximo" },
};
const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;
const NAME_MOST = 200;
const ADDRESS = /^#\/[\w./~%-]{1,300}(?:\?tab=[a-z-]{1,40})?$/;

// What a screen declares, read as untrusted: a place of a total, and each side an address of the portal, on a tab of the item or not,
// with the item's name, or null.
export function stepperOf(value) {
  const { at, of, before, after } = value && typeof value === "object" ? value : {};
  if (!Number.isInteger(at) || !Number.isInteger(of) || at < 1 || at > of) {
    return null;
  }
  const side = (each) => (each && typeof each.hash === "string" && ADDRESS.test(each.hash) ? { hash: each.hash, name: String(each.name || "").slice(0, NAME_MOST) } : null);
  return { at, of, before: side(before), after: side(after) };
}

// The stepper of the item id in ids, every item the list's filter leaves in the order it shows them (data-table.js's ids()); null for
// one the filter leaves out. hashOf(id): its address; nameOf(id): its name, when the id is not it.
export function stepperIn(ids, id, hashOf, nameOf = (each) => each) {
  const at = ids.indexOf(id);
  const side = (each) => (each === undefined ? null : { hash: hashOf(each), name: nameOf(each) });
  return at < 0 ? null : { at: at + 1, of: ids.length, before: side(ids[at - 1]), after: side(ids[at + 1]) };
}

// Draws it once in node; go(hash) steps. draw(what, lang) shows what stepperOf answered, or hides it on null.
export function stepper(doc, node, go) {
  node.setAttribute("role", "group");
  const said = doc.createElement("span");
  said.setAttribute("role", "status");
  // One link each way, kept from an item to the next, so it keeps the focus it was pressed with; at an end it leads nowhere, and stays.
  const links = [["before", "expand-more"], ["after", "expand-more"]].map(([id, glyph]) => {
    const link = doc.createElement("a");
    link.className = "icon-button";
    link.dataset.step = id;
    link.tabIndex = 0;
    link.append(icon(doc, glyph));
    link.addEventListener("click", (event) => {
      // One that asks for another tab or window is the browser's.
      if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || !link.hasAttribute("href")) {
        return;
      }
      event.preventDefault();
      go(link.getAttribute("href"));
    });
    return { id, link };
  });
  node.replaceChildren(said, ...links.map(({ link }) => link));
  return {
    draw(what, lang) {
      node.hidden = !what;
      if (!what) {
        said.textContent = "";
        return;
      }
      const words = wordsOf(lang);
      node.setAttribute("aria-label", words.group);
      const place = words.place(what.at, what.of);
      if (said.textContent !== place) {
        said.textContent = place;
      }
      for (const { id, link } of links) {
        const side = what[id];
        const label = side ? `${words[id]}: ${side.name}` : words[id];
        if (side) {
          link.setAttribute("href", side.hash);
          link.removeAttribute("role");
          link.removeAttribute("aria-disabled");
        } else {
          link.removeAttribute("href");
          link.setAttribute("role", "link");
          link.setAttribute("aria-disabled", "true");
        }
        if (link.title !== label) {
          link.title = label;
          link.setAttribute("aria-label", label);
        }
      }
    },
  };
}
