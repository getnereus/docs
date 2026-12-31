// A data table's filters, one per column (#4767, nds/components/data-table): a small icon beside the header's sort opens a box, with a text
// to find or, for a column that says so (choose), its values to tick. The table (data-table.js) owns the filters, with its sort and its
// page. What they do with no DOM is here first (test_column_filter.mjs), then the header's icon with its box.
// A filter is { text } or { values }, a Map from a value's key, the same in every language, to its word as last read.
// Every text through textContent.
import { icon } from "./icons.js";

const WORDS = {
  en: { by: (name) => `Filter by ${name}`, now: (name, said) => `Filter by ${name}, now ${said}`, has: (name) => `${name} has…`, clear: "Clear", unknown: "Not known" },
  pt: { by: (name) => `Filtrar por ${name}`, now: (name, said) => `Filtrar por ${name}, agora ${said}`, has: (name) => `${name} contém…`, clear: "Limpar", unknown: "Não se sabe" },
};
const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;

// What a cell says, where a column has words of its own for its value, with what stands before a name.
export const saysOf = (column, item) => `${column.lead ? column.lead(item) : ""}${(column.text || column.value)(item) ?? ""}`;

// Text as the filters compare it: with no accents, however they are written, and a path however its slashes are spaced.
const plain = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim().toLowerCase().replace(/\s*\/\s*/g, "/");
const keyOf = (column, item) => String(column.choose(item) ?? "");
const holds = (filter) => Boolean(filter) && (filter.values ? filter.values.size > 0 : plain(filter.text) !== "");

// The columns that filter now. A filter left for a column this table has not, or that filters in another way, does nothing.
export const filteredOf = (columns, filters) => columns.filter(({ id, choose }) => holds(filters.get(id)) && Boolean(filters.get(id).values) === Boolean(choose));

// Whether every filter leaves an item. A text is found in what the cell says and in find(item), words of the
// column's that the cell has no room for.
export function matcher(columns, filters) {
  const tests = filteredOf(columns, filters).map((column) => {
    const { text, values } = filters.get(column.id);
    if (values) {
      return (item) => values.has(keyOf(column, item));
    }
    const typed = plain(text);
    return (item) => [saysOf(column, item), column.find ? column.find(item) : ""].some((each) => plain(each).includes(typed));
  });
  return (item) => tests.every((test) => test(item));
}

// The values a column offers, [{ key, word, on }], by their words: those of the items read, and one ticked before that no item has any
// more, so it can be unticked. An unread one comes last.
export function choicesOf(column, items, filter, lang) {
  const ticked = (filter && filter.values) || new Map();
  const found = new Map([...ticked, ...items.map((item) => [keyOf(column, item), saysOf(column, item)])]);
  return [...found].map(([key, word]) => ({ key, word: word || wordsOf(lang).unknown, on: ticked.has(key) }))
    .sort((one, other) => Number(!one.key) - Number(!other.key) || one.word.localeCompare(other.word));
}

// The filters as the browser's entry keeps them, and read again: whatever else is there means nothing.
export const savedOf = (filters) => [...filters].map(([id, { text, values }]) => [id, values ? { values: [...values] } : { text }]);
export function filtersOf(saved) {
  const isText = (each) => typeof each === "string";
  const pairs = (Array.isArray(saved) ? saved : []).filter((each) => Array.isArray(each) && isText(each[0]) && each[1] && typeof each[1] === "object");
  return new Map(pairs.map(([id, { text, values }]) => [
    id, Array.isArray(values) ? { values: new Map(values.filter((each) => Array.isArray(each) && each.length === 2 && each.every(isText))) } : { text: isText(text) ? text : "" },
  ]).filter(([, filter]) => holds(filter)));
}

// What a filter says, in its column's words.
export function saidOf(column, items, filter, lang) {
  return filter.values ? choicesOf(column, items, filter, lang).filter((each) => each.on).map((each) => each.word).join(", ") : filter.text.trim();
}

// The room between a box and its icon, how far left of the icon it starts, and the room it keeps from the window's edge.
const GAP = 6;
const BEFORE = 16;
const EDGE = 8;

// The icon of a column's header and the box it opens. lang(); items(), the items read; filter(), this column's now, or null; set(filter), null for
// none, which draws the table again; toggled(), once the box opened or closed: it draws no row again, since the press that closed the box is still on its way to one;
// room(height), what the header must grow by for a text's box to cover no row (#4808), 0 for none; first(), the link of the first row found, or none, which
// ArrowDown alone in the field goes to. Answers { button, draw(), settle(), close(), open() }: draw after
// each drawing of the table, settle when its place on the screen may have changed, open whether the box is.
export function columnFilter(doc, { column, lang, items, filter, set, toggled, room, first }) {
  const h = (tag, className = "") => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    return node;
  };
  const view = doc.defaultView;
  const button = h("button", "nk-data-table-filter");
  button.type = "button";
  button.append(icon(doc, "filter-list"));
  Object.assign(button.dataset, { act: "filter", id: column.id });
  button.setAttribute("aria-haspopup", "dialog");
  button.setAttribute("aria-expanded", "false");
  let shown = null;

  function close(focus = false) {
    if (!shown) {
      return;
    }
    const { box, ends } = shown;
    shown = null;
    ends.forEach((end) => end());
    box.remove();
    room(0);
    button.setAttribute("aria-expanded", "false");
    if (focus) {
      button.focus({ preventScroll: true });
    }
    toggled();
  }

  // Under its icon, or over it where there is more room; never off the window. Gone with a table that left the screen. The header grows to hold a
  // text's box under it, by the same height whatever is typed; one of values is taller, its height varies, and it stays over the rows.
  function settle() {
    if (!shown) {
      return;
    }
    let at = button.getBoundingClientRect();
    if (!at.width) {
      close();
      return;
    }
    const { box } = shown;
    const [over, under] = [at.top - GAP - EDGE, view.innerHeight - at.bottom - GAP - EDGE];
    const whole = box.scrollHeight + box.offsetHeight - box.clientHeight;
    const above = whole > under && over > under;
    const height = Math.min(whole, Math.max(0, above ? over : under));
    room(above || column.choose ? 0 : height + GAP);
    // A taller header can bring a scrollbar, which moves the icon.
    at = button.getBoundingClientRect();
    box.style.maxHeight = `${height}px`;
    box.style.top = `${above ? at.top - GAP - height : at.bottom + GAP}px`;
    box.style.left = `${Math.max(EDGE, Math.min(at.left - BEFORE, view.innerWidth - box.offsetWidth - EDGE))}px`;
  }

  // A text to find: a read never writes over what is typed.
  function textField() {
    const node = h("label", "nk-find");
    const glass = h("span", "nk-find-icon");
    glass.append(icon(doc, "search"));
    const input = h("input");
    Object.assign(input, { type: "text", autocomplete: "off", spellcheck: false, value: filter()?.text || "" });
    input.addEventListener("input", () => set(input.value.trim() ? { text: input.value } : null));
    node.append(glass, input);
    return {
      node, first: () => input,
      draw() {
        input.placeholder = wordsOf(lang()).has(column.label());
        input.setAttribute("aria-label", input.placeholder);
      },
    };
  }

  // The values to tick: each keeps its checkbox, and the focus on it, across a read.
  function valueList() {
    const node = h("div", "nk-data-table-values");
    const rows = new Map();
    const rowOf = (key) => {
      const row = h("label");
      const [tick, word] = [h("input"), h("span")];
      tick.type = "checkbox";
      tick.dataset.value = key;
      tick.addEventListener("change", () => {
        const values = new Map(filter()?.values);
        if (tick.checked) {
          values.set(key, word.textContent);
        } else {
          values.delete(key);
        }
        set(values.size ? { values } : null);
      });
      row.append(tick, word);
      return { row, tick, word };
    };
    const first = () => node.querySelector("input");
    return {
      node, first,
      draw() {
        const wanted = choicesOf(column, items(), filter(), lang()).map(({ key, word, on }) => {
          const found = rows.get(key) || rowOf(key);
          rows.set(key, found);
          found.tick.checked = on;
          found.word.textContent = word;
          return found.row;
        });
        if (wanted.length === node.children.length && wanted.every((each, at) => each === node.children[at])) {
          return;
        }
        const held = node.getRootNode().activeElement;
        const inside = node.contains(held);
        node.replaceChildren(...wanted);
        if (inside) {
          (node.contains(held) ? held : first() || button).focus({ preventScroll: true });
        }
      },
    };
  }

  function open() {
    const root = button.getRootNode();
    const box = h("div", "nk-data-table-box");
    box.setAttribute("role", "dialog");
    // A press on its blank area keeps the focus in it, and with it its keys.
    box.tabIndex = -1;
    const part = column.choose ? valueList() : textField();
    const clear = h("button", "nk-button");
    clear.type = "button";
    clear.dataset.variant = "text";
    clear.dataset.act = "clear-filter";
    clear.addEventListener("click", () => {
      set(null);
      close(true);
    });
    box.append(part.node, clear);
    box.addEventListener("keydown", (event) => {
      // With another key it is the field's: Shift selects to the end of the text.
      const alone = !(event.shiftKey || event.ctrlKey || event.altKey || event.metaKey || event.isComposing);
      if (event.key === "ArrowDown" && alone && !column.choose && event.target === part.first()) {
        event.preventDefault();
        const name = first();
        if (name) {
          close();
          name.focus();
        }
        return;
      }
      const leaves = event.key === "Tab" && (event.shiftKey ? [part.first(), box] : [clear]).includes(event.target);
      if (!event.isComposing && (leaves || event.key === "Escape" || (event.key === "Enter" && event.target !== clear))) {
        // The box's own keys: whatever is behind it stays as it is.
        event.preventDefault();
        event.stopPropagation();
        close(true);
      }
    });
    // A press outside closes it: the focus is back on the icon, unless what was pressed took it. One that started inside, as a text
    // being selected, is none.
    let inside = false;
    const within = (event) => event.composedPath().some((each) => each === box || each === button);
    const listen = (target, name, does) => {
      target.addEventListener(name, does, true);
      return () => target.removeEventListener(name, does, true);
    };
    const ends = [
      listen(doc, "pointerdown", (event) => {
        inside = within(event);
      }),
      listen(doc, "click", (event) => {
        if (!inside && !within(event)) {
          const held = root.activeElement;
          close(!held || held.tabIndex < 0 || box.contains(held));
        }
        inside = false;
      }),
      listen(doc, "scroll", (event) => event.target !== box && settle()), listen(view, "resize", settle),
    ];
    // Out of the table, whose card cuts what passes its edge; in a sheet it goes in the sheet, as a menu does (actions.js).
    (button.closest("dialog[open]") || (root.nodeType === 11 ? root : doc.body)).append(box);
    shown = { box, part, clear, ends };
    button.setAttribute("aria-expanded", "true");
    draw();
    settle();
    (part.first() || clear).focus({ preventScroll: true });
    toggled();
  }

  function draw() {
    const [words, name, now] = [wordsOf(lang()), column.label(), filter()];
    const said = now ? saidOf(column, items(), now, lang()) : "";
    button.toggleAttribute("data-on", Boolean(now));
    button.setAttribute("aria-label", now ? words.now(name, said) : words.by(name));
    button.title = now ? `${name}: ${said}` : words.by(name);
    if (shown) {
      shown.box.setAttribute("aria-label", words.by(name));
      shown.clear.textContent = words.clear;
      shown.part.draw();
      view.requestAnimationFrame(settle);
    }
  }

  button.addEventListener("click", () => (shown ? close(true) : open()));
  return { button, draw, settle, close, open: () => Boolean(shown) };
}
