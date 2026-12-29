// The NDS's data table (#4687, nds/components/data-table): a kind's list at the whole width of a desktop, in a bordered card.
// One line per item, a header that sorts, the pages in the card's foot, what the screen creates over it, and a name that is
// the link to the item's own screen: a row has no action of its own. A phone keeps the list's rows (listrow.js): the frame
// says which of the two shows (split.js, data-list).
//
// The API answers every item, so the browser sorts and pages: tableView is that model, pure (test_data_table.mjs). The sort,
// the page and its size are the table's own and stay while an item is open; the filter is the screen's.
// Every text through textContent.
import { icon } from "./icons.js";

// How many rows a page takes.
export const PER = [25, 50, 100];

const WORDS = {
  en: {
    rows: "Rows per page", showing: (from, to, total) => `Showing ${from} to ${to} of ${total}`, inAll: (all) => ` (${all} in all)`, page: (page, pages) => `Page ${page} of ${pages}`,
    first: "First", previous: "Previous", next: "Next", pageOf: { first: "First page", previous: "Previous page", next: "Next page" }, unknown: "Not known",
  },
  pt: {
    rows: "Linhas por página", showing: (from, to, total) => `Mostrando ${from} a ${to} de ${total}`, inAll: (all) => ` (${all} no total)`, page: (page, pages) => `Página ${page} de ${pages}`,
    first: "Primeira", previous: "Anterior", next: "Próxima", pageOf: { first: "Primeira página", previous: "Página anterior", next: "Próxima página" }, unknown: "Não se sabe",
  },
};
const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;

// Names as a person reads them: item-2 before item-10, no matter the case.
const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
const compare = (one, other) => (typeof one === "number" && typeof other === "number" ? one - other : collator.compare(String(one), String(other)));
const unread = (value) => value === null || value === undefined || value === "";

// What the table shows of items: columns are { id, value(item) }, the first one names the item; keep(item) is the filter; current,
// the id of the item that is open, whose page is then the one shown. An unread value comes last whichever way it sorts.
export function tableView({ items, columns, sort, keep = () => true, page = 1, per = PER[0], current = null, idOf }) {
  const [names] = columns;
  const by = columns.find((each) => each.id === sort.id) || names;
  const turn = sort.dir === "desc" ? -1 : 1;
  const found = items.filter(keep).sort((one, other) => {
    const [a, b] = [by.value(one), by.value(other)];
    if (unread(a) !== unread(b)) {
      return unread(a) ? 1 : -1;
    }
    return (unread(a) ? 0 : turn * compare(a, b)) || compare(names.value(one), names.value(other));
  });
  const ids = found.map(idOf);
  const pages = Math.max(1, Math.ceil(found.length / per));
  const at = current === null ? -1 : ids.indexOf(current);
  const shown = at < 0 ? Math.min(pages, Math.max(1, page)) : Math.floor(at / per) + 1;
  const before = (shown - 1) * per;
  const rows = found.slice(before, before + per);
  return { rows, ids, total: found.length, all: items.length, page: shown, pages, start: rows.length ? before + 1 : 0, end: before + rows.length };
}

// The sort after a press on a header: another column from its start, the same one the other way round.
export function sortedBy(sort, id) {
  return { id, dir: sort.id === id && sort.dir === "asc" ? "desc" : "asc" };
}

// Draws a table. columns: { id, label(), value(item), text(item) (the cell's words, value's when left out), marks(item) (nodes after
// the name), number, wide (left out of a narrow frame, unless the table is sorted by it) }; idOf(item); hrefOf(item), the item's own screen; kind, its data-kind;
// lang(); act(id, button), what a button over the table does. Answers its node, its tools (the buttons, which go beside the
// screen's filter), draw(what) and ids(), every row the filter leaves in the order shown.
export function dataTable(doc, { columns, idOf, hrefOf, kind, lang, act }) {
  const h = (tag, className = "", text = null) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== null) {
      node.textContent = text;
    }
    return node;
  };
  const write = (node, text) => {
    // Only what changed: the count is read aloud when it does.
    if (node.textContent !== text) {
      node.textContent = text;
    }
  };
  const state = { sort: { id: columns[0].id, dir: "asc" }, page: 1, per: PER[0], filter: "", what: null, view: null };

  const node = h("div", "nk-data-table");
  const scroll = h("div", "nk-data-table-scroll");
  const table = h("table");
  const head = h("thead");
  const headRow = h("tr");
  const body = h("tbody");
  const none = h("p", "nk-data-table-none");
  const heads = columns.map((column) => {
    const cell = h("th");
    cell.scope = "col";
    cell.toggleAttribute("data-wide", Boolean(column.wide));
    const button = h("button");
    button.type = "button";
    button.dataset.act = "sort";
    button.dataset.id = column.id;
    const label = h("span");
    button.append(label);
    button.addEventListener("click", () => {
      state.sort = sortedBy(state.sort, column.id);
      state.page = 1;
      again();
    });
    cell.append(button);
    headRow.append(cell);
    return { column, cell, button, label, shown: "" };
  });
  head.append(headRow);
  table.append(head, body);
  scroll.append(table, none);

  const foot = h("div", "nk-data-table-foot");
  const note = h("span", "nk-data-table-note");
  const perLabel = h("label");
  const perWords = h("span");
  const per = h("select");
  per.append(...PER.map((each) => {
    const option = h("option", "", String(each));
    option.value = String(each);
    return option;
  }));
  per.addEventListener("change", () => {
    state.per = Number(per.value);
    state.page = 1;
    again();
  });
  perLabel.append(perWords, per);
  const count = h("span");
  count.setAttribute("role", "status");
  const where = h("span");
  // Never disabled at an end, so the button keeps the focus it was pressed with.
  const pager = (id, to) => {
    const button = h("button", "nk-button");
    button.type = "button";
    button.dataset.act = id;
    button.addEventListener("click", () => {
      if (button.getAttribute("aria-disabled") !== "true") {
        state.page = to();
        again();
        scroll.scrollTop = 0;
      }
    });
    return button;
  };
  const first = pager("first", () => 1);
  const previous = pager("previous", () => state.page - 1);
  const next = pager("next", () => state.page + 1);
  // One piece: in a narrow foot the pager goes to the second line whole.
  const pages = h("div", "nk-data-table-pager");
  pages.append(first, previous, where, next);
  foot.append(note, perLabel, count, pages);
  node.append(scroll, foot);

  const tools = h("div", "nk-data-table-tools");
  tools.hidden = true;

  function drawTools(actions) {
    const key = JSON.stringify(actions);
    if (tools.dataset.actions === key) {
      return;
    }
    tools.dataset.actions = key;
    // The screen's order, its main one last, at the edge.
    tools.replaceChildren(...[...actions].sort((one, other) => Number(Boolean(one.main)) - Number(Boolean(other.main))).map((each) => {
      const button = h("button", "nk-button", each.label);
      button.type = "button";
      button.dataset.role = `new-${each.id}`;
      if (each.main) {
        button.dataset.variant = "filled";
      }
      button.prepend(icon(doc, each.icon || "add"));
      button.addEventListener("click", () => act(each.id, button));
      return button;
    }));
  }

  function rowOf(item) {
    const row = h("tr");
    for (const [at, column] of columns.entries()) {
      const cell = h("td");
      cell.toggleAttribute("data-wide", Boolean(column.wide));
      cell.toggleAttribute("data-sorted", state.sort.id === column.id);
      const value = column.value(item);
      const said = column.text ? column.text(item) : unread(value) ? "" : String(value);
      if (at === 0) {
        const link = h("a", "", said);
        link.href = hrefOf(item);
        link.dataset.kind = kind;
        link.dataset.id = idOf(item);
        // The name gives way, never its marks.
        const named = h("span", "nk-data-table-name");
        named.append(link, ...(column.marks ? column.marks(item) : []));
        cell.append(named);
      } else if (said) {
        cell.textContent = said;
      } else {
        const dash = h("span", "", "–");
        dash.setAttribute("role", "img");
        dash.setAttribute("aria-label", wordsOf(lang()).unknown);
        cell.append(dash);
      }
      // One line, cut at the cell's edge: the whole of it is in its tooltip.
      cell.title = said;
      row.append(cell);
    }
    return row;
  }

  // The skeleton's rows (split.js's loading): words that hold the place of each cell.
  function placeholder() {
    const row = h("tr");
    row.append(...columns.map((column) => {
      const cell = h("td");
      cell.toggleAttribute("data-wide", Boolean(column.wide));
      cell.append(h("span", "nk-skeleton", "placeholder"));
      return cell;
    }));
    return row;
  }

  function drawHeads() {
    for (const each of heads) {
      const on = state.sort.id === each.column.id;
      each.cell.toggleAttribute("data-sorted", on);
      each.cell.setAttribute("aria-sort", on ? (state.sort.dir === "asc" ? "ascending" : "descending") : "none");
      write(each.label, each.column.label());
      const glyph = on ? (state.sort.dir === "asc" ? "arrow-upward" : "arrow-downward") : "unfold-more";
      if (each.shown !== glyph) {
        each.shown = glyph;
        each.button.replaceChildren(each.label, icon(doc, glyph));
      }
    }
  }

  function again() {
    if (state.what) {
      draw(state.what);
    }
  }

  // what: { items, keep, filter (its words: another filter starts at the first page), current, actions, label, note, empty, noMatch,
  // loading }. empty and noMatch are the sentences of a table with no item, and of a filter that leaves none.
  function draw(what) {
    const words = wordsOf(lang());
    if ((what.filter || "") !== state.filter) {
      state.filter = what.filter || "";
      state.page = 1;
    }
    state.what = what;
    drawTools(what.actions || []);
    tools.hidden = false;
    table.setAttribute("aria-label", what.label);
    drawHeads();
    if (what.loading) {
      none.hidden = true;
      foot.hidden = true;
      body.replaceChildren(placeholder(), placeholder(), placeholder());
      table.inert = true;
      return;
    }
    table.inert = false;
    const view = tableView({ items: what.items, columns, sort: state.sort, keep: what.keep, page: state.page, per: state.per, current: what.current ?? null, idOf });
    state.view = view;
    state.page = view.page;
    body.replaceChildren(...view.rows.map(rowOf));
    none.hidden = view.total > 0;
    write(none, view.total > 0 ? "" : view.all ? what.noMatch : what.empty);
    foot.hidden = false;
    write(note, what.note || "");
    write(perWords, words.rows);
    per.value = String(state.per);
    write(count, words.showing(view.start, view.end, view.total) + (view.total < view.all ? words.inAll(view.all) : ""));
    write(where, words.page(view.page, view.pages));
    for (const [button, id, on] of [[first, "first", view.page > 1], [previous, "previous", view.page > 1], [next, "next", view.page < view.pages]]) {
      write(button, words[id]);
      button.setAttribute("aria-label", words.pageOf[id]);
      button.setAttribute("aria-disabled", String(!on));
    }
  }

  return { node, tools, draw, ids: () => (state.view ? state.view.ids : []) };
}
