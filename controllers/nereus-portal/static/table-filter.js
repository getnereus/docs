// A data table's filter (#4887, nds/components/data-table): one search field in the table's strip, where each word must be found, in any
// column, or in the one it names (from:platform). The table (data-table.js) owns the text, with its sort and its page. What the text asks
// needs no DOM and is here first (test_table_filter.mjs); then the marks of what was found, and the field. Every text through a text node.
import { icon } from "./icons.js";

const WORDS = {
  en: { filter: (things) => `Filter ${things}`.trim(), every: (said) => `${said}, in every column`, clear: "Clear the filter", by: (name) => `Filter by ${name}`, on: (name) => `Filter by ${name}, a filter is on` },
  pt: { filter: (things) => `Filtrar ${things}`.trim(), every: (said) => `${said}, em todas as colunas`, clear: "Limpar o filtro", by: (name) => `Filtrar por ${name}`, on: (name) => `Filtrar por ${name}, há um filtro` },
};
export const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;

// The longest text the field takes, and the browser's entry brings back.
export const TEXT_MOST = 200;

// What a cell says, where a column has words of its own for its value, with what stands before a name.
export const saysOf = (column, item) => `${column.lead ? column.lead(item) : ""}${(column.text || column.value)(item) ?? ""}`;

// A text as the filter compares it: no accents, however they are written, no case, and a path however its slashes are spaced. What a key
// asks of every cell, so the whole text at once.
export const plainOf = (text) => text.normalize("NFD").replace(/\p{M}+/gu, "").toLowerCase().replace(/ς/g, "σ").replace(/\s*\/\s*/g, "/");

// The same, letter by letter, for the marks alone: places has, for each letter left, where the one it came from starts and ends in the
// text, its accents with it.
export function folded(text) {
  let plain = "";
  const places = [];
  for (const { 0: letter, index } of text.matchAll(/(?:\s\p{M}*)*\/(?:\p{M}*\s)*|\P{M}\p{M}*|\p{M}+/gu)) {
    const slash = letter.includes("/");
    const start = slash ? index + letter.indexOf("/") : index;
    const now = slash ? "/" : plainOf(letter);
    plain += now;
    places.push(...Array.from({ length: now.length }, () => [start, slash ? start + 1 : index + letter.length]));
  }
  return { plain, places };
}
// The name a column is written by: its label in the screen's language, one word; its id names it too, in every language.
const nameOf = (text) => plainOf(text).replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "");
function namesOf(columns, labels = true) {
  const names = new Map();
  for (const [name, column] of [...(labels ? columns.map((each) => [nameOf(each.label()), each]) : []), ...columns.map((each) => [nameOf(each.id), each])]) {
    if (name && !names.has(name)) {
      names.set(name, column);
    }
  }
  return names;
}

// What a text asks, one per word: { column, word, at, from, to }, column null for any, word as it is compared, "" while only the column is
// written; at, where it starts in the text, its column with it; from and to, where the word is. One whose : follows no column's name is searched as it is.
export function askedOf(columns, text, names = namesOf(columns)) {
  return [...text.matchAll(/\S+/g)].map(({ 0: said, index }) => {
    const cut = said.indexOf(":");
    const column = (cut > 0 && names.get(nameOf(said.slice(0, cut)))) || null;
    const from = column ? cut + 1 : 0;
    return { column, word: plainOf(said.slice(from)), at: index, from: index + from, to: index + said.length };
  });
}

// Whether an item holds every word. A word is found in what a cell says and in find(item), words of the column's that the cell has no room for.
export function matcher(columns, text) {
  const asked = askedOf(columns, text).filter(({ word }) => word);
  const has = (column, item, word) => [saysOf(column, item), column.find ? column.find(item) : ""].some((each) => plainOf(each).includes(word));
  return (item) => asked.every(({ column, word }) => (column ? [column] : columns).some((each) => has(each, item, word)));
}

// What the field writes for a column.
function writtenOf(columns, column) {
  const label = nameOf(column.label());
  return namesOf(columns).get(label) === column ? label : nameOf(column.id);
}

// A text with each column by its id, as it is kept, and back with each by its name in the language on screen: a filter written in one
// language still names its columns in another.
const renamed = (asked, text, name) => asked.filter(({ column }) => column).reverse()
  .reduce((now, { column, at, from }) => `${now.slice(0, at)}${name(column)}:${now.slice(from)}`, text);
export const keptOf = (columns, text) => renamed(askedOf(columns, text), text, (column) => nameOf(column.id));
export const shownOf = (columns, kept) => renamed(askedOf(columns, kept, namesOf(columns, false)), kept, (column) => writtenOf(columns, column));

// The text with a column to filter by, { text, from, to }: its word, when it has one, is what is selected.
export function askColumn(columns, text, column) {
  const found = askedOf(columns, text).find((each) => each.column === column);
  if (found) {
    return { text, from: found.from, to: found.to };
  }
  const now = [text.trim(), `${writtenOf(columns, column)}:`].filter(Boolean).join(" ");
  return { text: now, from: now.length, to: now.length };
}

// Places in a text, [start, end] each, in order and those that meet as one.
export const joined = (places) => [...places].sort((one, other) => one[0] - other[0]).reduce((all, [start, end]) => {
  const last = all.at(-1);
  if (last && start <= last[1]) {
    last[1] = Math.max(last[1], end);
  } else {
    all.push([start, end]);
  }
  return all;
}, []);

// Where words, as askedOf gives them, are in a text, as joined gives places.
export function foundIn(text, words) {
  const { plain, places } = folded(text);
  return joined(words.filter(Boolean).flatMap((word) => {
    const all = [];
    for (let at = plain.indexOf(word); at >= 0; at = plain.indexOf(word, at + word.length)) {
      all.push([places[at][0], places[at + word.length - 1][1]]);
    }
    return all;
  }));
}

// A row's line of facts is pieces, [column, text] each: the column of the table that says the same, by its id, null for words of no column.
// dotted puts the dot between facts; writeLine writes them in a node as one text, since a node for each piece moves its letters by less than
// a pixel. Where each column's piece is stays in written, so light marks the column's own words there alone.
export const dotted = (pieces) => pieces.flatMap((each, at) => (at ? [[null, " · "], each] : [each]));
const written = new WeakMap();
export function writeLine(node, pieces) {
  node.textContent = pieces.map(([, text]) => text).join("");
  written.set(node, pieces);
  return node;
}

// Marks the words in what a node says, also one that runs from a piece of it to the next; and own(column), a column's words, in its piece alone.
export function light(node, words, own = () => []) {
  const doc = node.ownerDocument;
  const walker = doc.createTreeWalker(node, doc.defaultView.NodeFilter.SHOW_TEXT);
  const texts = [];
  while (walker.nextNode()) {
    texts.push(walker.currentNode);
  }
  const places = foundIn(texts.map((each) => each.data).join(""), words);
  let passed = 0;
  for (const [column, text] of written.get(node) ?? []) {
    const start = passed;
    passed += text.length;
    places.push(...(column ? foundIn(text, own(column)) : []).map((each) => each.map((place) => start + place)));
  }
  const found = joined(places);
  let before = 0;
  for (const text of texts) {
    const { data } = text;
    const start = before;
    before += data.length;
    const here = found.map((each) => each.map((place) => Math.min(Math.max(place - start, 0), data.length))).filter(([from, to]) => to > from);
    if (here.length) {
      let at = 0;
      const pieces = here.flatMap(([from, to]) => {
        const mark = doc.createElement("mark");
        mark.textContent = data.slice(from, to);
        const plain = data.slice(at, from);
        at = to;
        return [plain, mark];
      });
      text.replaceWith(...[...pieces, data.slice(at)].filter(Boolean));
    }
  }
}

// How long the filter rests before the count is read aloud: a reader hears what is left once, not at each key.
const REST_MS = 500;
// What a reader hears of a count: { node, say(text) }, the words on screen once they rest. The words on screen are for the eyes alone.
export function spoken(doc) {
  const node = doc.createElement("span");
  node.className = "nk-data-table-aloud";
  node.setAttribute("role", "status");
  let wait = 0;
  return {
    node,
    say(text) {
      doc.defaultView.clearTimeout(wait);
      if (!text) {
        node.textContent = "";
      } else if (text !== node.textContent) {
        wait = doc.defaultView.setTimeout(() => {
          node.textContent = text;
        }, REST_MS);
      }
    },
  };
}

// The keys of a filter in what it filters, heard only while the focus is there: "/" goes to the field, on a column's header (columnAt) with
// that column written in it; up from the first row (inFirst) goes back to it; Escape clears it, with the focus where it was. A menu, a dialog or
// anything else that took the key goes first, and so do the ticks: undo() takes them off and says whether there were any.
export function filterKeys(node, { input, text, set, first, inFirst, columnAt = () => null, ask = () => {}, undo = () => false }) {
  node.addEventListener("keydown", (event) => {
    const { key, target } = event;
    // A table's field is inside the rows' node too: what is typed in either field is its own.
    if (target.matches(".nk-data-table-find input") || event.defaultPrevented || event.isComposing || event.ctrlKey || event.altKey || event.metaKey) {
      return;
    }
    if (key === "/") {
      const column = columnAt(target);
      event.preventDefault();
      if (column) {
        ask(column);
      } else {
        input.focus();
      }
    } else if (key === "ArrowUp" && !event.shiftKey && inFirst(target)) {
      event.preventDefault();
      input.focus();
    } else if (key === "Escape" && target.getAttribute("aria-expanded") !== "true") {
      const { act, id } = target.dataset;
      if (!undo()) {
        if (!text()) {
          return;
        }
        set("");
      }
      event.preventDefault();
      event.stopPropagation();
      const same = target.isConnected ? target : [...node.querySelectorAll(target.tagName)].find((each) => id && each.dataset.id === id && each.dataset.act === act);
      (same?.getClientRects().length ? same : first() || input).focus();
    }
  });
}

// The button of a list whose filter leaves nothing.
export function clearButton(doc, { lang, clear }) {
  const node = doc.createElement("button");
  node.type = "button";
  node.className = "nk-button";
  node.dataset.act = "unfilter";
  node.addEventListener("click", clear);
  return {
    node,
    draw() {
      const { clear: words } = wordsOf(lang());
      if (node.textContent !== words) {
        node.textContent = words;
      }
    },
  };
}

// The filter over the rows a list is where the frame has no room for its table: the same field, for the screen's head, the same text, which
// the table keeps, the same marks, count and keys. id, the field's; rows, the node of the rows; filter(), the table's (data-table.js); redraw()
// draws the rows. Answers { node, input, draw(left, all) }, draw once the rows are in place, with no number where there are none.
export function rowsFilter(doc, { id, lang, rows, filter, redraw }) {
  const first = () => rows.querySelector(".nk-pane-row");
  const set = (text) => {
    filter().set(text);
    redraw();
  };
  const field = searchField(doc, { lang, set, first });
  field.node.setAttribute("role", "search");
  if (id) {
    field.input.id = id;
  }
  const clear = clearButton(doc, {
    lang, clear: () => {
      set("");
      (first() || field.input).focus({ preventScroll: true });
    },
  });
  const told = doc.createElement("p");
  told.className = "nk-rows-said";
  const seen = doc.createElement("span");
  seen.setAttribute("aria-hidden", "true");
  const aloud = spoken(doc);
  told.append(seen, aloud.node);
  const text = () => filter().text();
  filterKeys(rows, { input: field.input, text: () => (rows.querySelector(".nk-data-table") ? "" : text()), set, first, inFirst: (target) => Boolean(first()?.contains(target)) });
  return {
    node: field.node, input: field.input,
    draw(left = 0, all = 0) {
      const { words, count, things } = filter();
      field.draw(text(), things());
      if (told.parentNode !== rows.parentNode) {
        rows.before(told);
      }
      const on = all > 0 && words().length > 0;
      const said = on ? count(left, all) : "";
      if (seen.textContent !== said) {
        seen.textContent = said;
      }
      aloud.say(said);
      rows.querySelectorAll(".nk-pane-row-name").forEach((each) => light(each, words("name")));
      rows.querySelectorAll(".nk-pane-row .nk-state-chip").forEach((each) => light(each, words("state")));
      // A line whose pieces are not told apart has the marks of the words of no column alone.
      rows.querySelectorAll(".nk-pane-row-meta").forEach((each) => light(each, words(null), words));
      if (on && !left) {
        clear.draw();
        rows.querySelector(".nk-pane-none")?.append(clear.node);
      }
    },
  };
}

// The field: a magnifying glass, the text, Esc said while it clears, and a button that clears. set(text), what is typed now; first(), what takes
// the focus in the first row, or none. Answers { node, input, draw(text, things) }, things the screen's word for its items ("roles").
export function searchField(doc, { lang, set, first }) {
  const h = (tag, className = "") => {
    const node = doc.createElement(tag);
    node.className = className;
    return node;
  };
  const node = h("label", "nk-find nk-data-table-find");
  const glass = h("span", "nk-find-icon");
  glass.append(icon(doc, "search"));
  const input = h("input");
  Object.assign(input, { type: "text", autocomplete: "off", spellcheck: false, inputMode: "search", enterKeyHint: "search", maxLength: TEXT_MOST });
  input.setAttribute("autocapitalize", "off");
  input.setAttribute("aria-keyshortcuts", "/");
  const key = h("kbd");
  key.textContent = "Esc";
  key.setAttribute("aria-hidden", "true");
  const clear = h("button");
  clear.type = "button";
  clear.dataset.act = "clear-filter";
  clear.append(icon(doc, "close"));
  node.append(glass, input, key, clear);
  input.addEventListener("input", () => set(input.value));
  clear.addEventListener("click", () => {
    set("");
    input.focus({ preventScroll: true });
  });
  input.addEventListener("keydown", (event) => {
    // With another key it is the field's own: Shift selects to the end of the text.
    const alone = !(event.isComposing || event.shiftKey || event.ctrlKey || event.altKey || event.metaKey);
    if (!alone || !["Escape", "ArrowDown", "Enter"].includes(event.key)) {
      return;
    }
    // Whatever is behind the field stays as it is.
    event.preventDefault();
    event.stopPropagation();
    if (event.key === "Escape" && input.value) {
      set("");
    } else {
      first()?.focus();
    }
  });
  return {
    node, input,
    draw(text, things) {
      const words = wordsOf(lang());
      // Written only when it is another: the cursor stays where it is.
      if (input.value !== text) {
        input.value = text;
      }
      input.placeholder = words.filter(things);
      input.setAttribute("aria-label", words.every(input.placeholder));
      clear.setAttribute("aria-label", words.clear);
      clear.title = `${words.clear} (Esc)`;
      clear.hidden = !text;
      key.hidden = !text;
    },
  };
}
