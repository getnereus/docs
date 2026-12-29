// The NDS's data table (#4687, nds/components/data-table): a kind's list at the whole width of a desktop, in a bordered card.
// One line per item, a header that sorts, the pages in the card's foot, what the screen creates over it, and a name that is
// the link to the item's own screen: a row has no action of its own. A phone keeps the list's rows (listrow.js): the frame
// says which of the two shows (split.js, data-list).
//
// The API answers every item, so the browser sorts and pages: tableView is that model, pure (test_data_table.mjs). The sort,
// the page and its size are the table's own and stay while an item is open; the filter is the screen's.
//
// With select (#4688) each row has a checkbox and the card a strip on top, always there: how many items there are, or what is ticked and
// the buttons that act on it. Ticks are kept by id, across a read, a sort, a page and an opened item; one whose item is gone stays
// counted and is said as gone, and while rows are ticked a read moves none of them (NDS RL6, proposed).
// Before the buttons over the table, Display options holds how every table looks, kept per browser (prefs.js): Zebra rows (#4692), off
// until chosen. A list of the opened item's shows no tools, so it has none, and follows the same choice.
// Every text through textContent.
import { menu } from "./actions.js";
import { icon } from "./icons.js";

// How many rows a page takes.
export const PER = [25, 50, 100];

const WORDS = {
  en: {
    rows: "Rows per page", showing: (from, to, total) => `Showing ${from} to ${to} of ${total}`, inAll: (all) => ` (${all} in all)`, page: (page, pages) => `Page ${page} of ${pages}`,
    first: "First", previous: "Previous", next: "Next", pageOf: { first: "First page", previous: "Previous page", next: "Next page" }, unknown: "Not known",
    tick: (name) => `Select ${name}`, tickPage: (n) => `Select the ${n} ${n === 1 ? "row" : "rows"} of this page`, clear: "Clear selection", acts: "Actions on the selection",
    display: "Display options", zebra: "Zebra rows",
    hint: "Tick rows to act on them", match: (n, all) => `${n} of ${all} match the filter`, selected: (n) => `${n} selected`, away: (n) => `${n} not on this page`, hidden: (n) => `${n} hidden by the filter`,
    gone: (n) => (n === 1 ? "1 no longer exists" : `${n} no longer exist`), missed: (why) => `Not deleted: ${why}`, missedMany: (n) => `${n} were not deleted: see why`,
  },
  pt: {
    rows: "Linhas por página", showing: (from, to, total) => `Mostrando ${from} a ${to} de ${total}`, inAll: (all) => ` (${all} no total)`, page: (page, pages) => `Página ${page} de ${pages}`,
    first: "Primeira", previous: "Anterior", next: "Próxima", pageOf: { first: "Primeira página", previous: "Página anterior", next: "Próxima página" }, unknown: "Não se sabe",
    tick: (name) => `Selecionar ${name}`, tickPage: (n) => (n === 1 ? "Selecionar a linha desta página" : `Selecionar as ${n} linhas desta página`), clear: "Limpar a seleção", acts: "Ações sobre a seleção",
    display: "Opções de exibição", zebra: "Linhas zebradas",
    hint: "Marque linhas para agir sobre elas", match: (n, all) => `${n} de ${all} passam pelo filtro`, selected: (n) => `${n} ${n === 1 ? "selecionado" : "selecionados"}`, away: (n) => `${n} fora desta página`, hidden: (n) => `${n} ${n === 1 ? "escondido" : "escondidos"} pelo filtro`,
    gone: (n) => (n === 1 ? "1 não existe mais" : `${n} não existem mais`), missed: (why) => `Não foi apagado: ${why}`, missedMany: (n) => `${n} não foram apagados: veja por quê`,
  },
};
const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;

// Names as a person reads them: item-2 before item-10, no matter the case.
const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
const compare = (one, other) => (typeof one === "number" && typeof other === "number" ? one - other : collator.compare(String(one), String(other)));
const unread = (value) => value === null || value === undefined || value === "";

// What the table shows of items: columns are { id, value(item) }, the first one names the item; keep(item) is the filter; current,
// the id of the item that is open, whose page is then the one shown. An unread value comes last whichever way it sorts. order, the ids as they stand: those keep their
// places whatever they say now, and an item that is not among them comes after, by the sort.
export function tableView({ items, columns, sort, keep = () => true, page = 1, per = PER[0], current = null, order = null, idOf }) {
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
  if (order) {
    const places = new Map(order.map((id, at) => [id, at]));
    const placeOf = (item) => places.get(idOf(item)) ?? places.size;
    found.sort((one, other) => placeOf(one) - placeOf(other));
  }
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

// A table left, as state() gave it and the browser's entry kept it (#4689), read again: { sort, page, per, filter, ticked }, what no longer
// means something at its start; null when nothing was kept. A tick keeps which object it was put on, so one made again is not ticked.
export function keptOf(saved, columns) {
  if (!saved || typeof saved !== "object") {
    return null;
  }
  const { sort, page, per, filter, ticked } = saved;
  const sorts = sort && columns.some((each) => each.id === sort.id) && ["asc", "desc"].includes(sort.dir);
  return {
    sort: sorts ? { id: sort.id, dir: sort.dir } : { id: columns[0].id, dir: "asc" }, page: Number.isInteger(page) && page > 0 ? page : 1, per: PER.includes(per) ? per : PER[0], filter: typeof filter === "string" ? filter : "",
    ticked: new Map((Array.isArray(ticked) ? ticked : []).filter((each) => Array.isArray(each) && typeof each[0] === "string" && each[1] && typeof each[1].made === "string").map(([id, { made, why }]) => [id, { made, why: typeof why === "string" ? why : "" }])),
  };
}

// Whether an item is ticked: ticked is a Map from an id to { made, which object of that id was ticked (madeOf's), why, why its last action
// failed, "" when none did }. One made again under the id is another, and is not ticked.
const isTicked = (ticked, item, idOf, madeOf) => ticked.has(idOf(item)) && ticked.get(idOf(item)).made === madeOf(item);

// What is ticked, of the items, of the rows of this page and of ids, all the filter leaves. live: the items ticked that still exist; away:
// how many of those are on another page; hidden: how many the filter leaves out; gone: how many exist no more; page: whether this page is
// ticked, "all", "some" or "none".
export function ticksOf({ ticked, items, rows, ids, idOf, madeOf }) {
  const live = items.filter((item) => isTicked(ticked, item, idOf, madeOf));
  const here = rows.filter((item) => isTicked(ticked, item, idOf, madeOf)).length;
  const left = new Set(ids);
  const hidden = live.filter((item) => !left.has(idOf(item))).length;
  return { count: ticked.size, live, away: live.length - here - hidden, hidden, gone: ticked.size - live.length, page: !here ? "none" : here === rows.length ? "all" : "some" };
}

// The ticks once an action on one of them ended: a done one leaves, one that was not stays with why.
export function ticksAfter(ticked, id, end) {
  const left = new Map(ticked);
  if (end.done) {
    left.delete(id);
  } else if (left.has(id)) {
    left.set(id, { ...left.get(id), why: end.why || "" });
  }
  return left;
}

// The strip's sentence, for ticksOf's answer: things(n), the screen's words for n items; total of all, what the filter leaves; note, what the
// screen says of what may be done; reasons, why those that failed did: one is said here, several in a list of their own.
export function stripWords(lang, { count: ticks, away, hidden, gone, total, all, things, note = "", reasons = [] }) {
  const words = wordsOf(lang);
  if (!ticks) {
    return total < all ? words.match(total, things(all)) : [things(all), ...(all ? [words.hint] : [])].join(" · ");
  }
  return [
    words.selected(ticks), ...(away ? [words.away(away)] : []), ...(hidden ? [words.hidden(hidden)] : []), ...(gone ? [words.gone(gone)] : []), ...(note ? [note] : []),
    ...(reasons.length === 1 ? [words.missed(reasons[0])] : []),
  ].join(" · ");
}

// Draws a table. columns: { id, label(), value(item), text(item) (the cell's words, value's when left out), marks(item) (nodes after
// the name), code (in the code's letters), wide (left out of a narrow frame, unless the table is sorted by it) }; idOf(item); hrefOf(item), the item's own screen, none for rows that have none; kind, its data-kind;
// lang(); act(id, button, items), what a button does, over the table or, with the items ticked, in the strip. select, for a table whose rows
// are ticked: { things(n) ("6 roles"), acts(items), madeOf(item) (which object of its id it is, its uid) }, acts answering what may be done to those: { actions (id, label, icon, danger), note }.
// own (#4689): a list of the opened item's, inside its card: its texts are read whole, on as many lines as they take, and its foot shows
// only past the smallest page. onChange() hears each change of what the table shows: state(), which restore(saved) brings back (keptOf).
// Answers its node, its tools (the buttons, which go beside the screen's filter), draw(what) and ids(), every row the filter leaves
// in the order shown; and of the ticks: ended(id, end), after an action on one (ticksAfter), why(item), toTick(), the
// checkbox of a row that is ticked, and sorted(), the person's own refresh: the sort's order again.
export function dataTable(doc, { columns, idOf, hrefOf = null, kind, lang, act, select = null, own = false, onChange = () => {} }) {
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
  const madeOf = (select && select.madeOf) || (() => "");
  const on = (item) => isTicked(state.ticked, item, idOf, madeOf);
  const ticks = () => ticksOf({ ticked: state.ticked, items: state.what.items, rows: state.view.rows, ids: state.view.ids, idOf, madeOf });
  const state = { sort: { id: columns[0].id, dir: "asc" }, page: 1, per: PER[0], filter: "", what: null, view: null, ticked: new Map(), order: null };

  const node = h("div", "nk-data-table");
  node.toggleAttribute("data-own", own);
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
      state.order = null;
      state.page = 1;
      again();
    });
    cell.append(button);
    headRow.append(cell);
    return { column, cell, button, label, shown: "" };
  });
  // A checkbox, in a label as large as its cell, so a press beside it counts.
  const tickBox = () => {
    const label = h("label", "nk-data-table-tick");
    const box = h("input");
    box.type = "checkbox";
    label.append(box);
    return { label, box };
  };
  const whole = select && tickBox();
  if (select) {
    const cell = h("th");
    cell.scope = "col";
    cell.dataset.tick = "";
    whole.box.dataset.act = "tick-page";
    whole.box.addEventListener("change", () => {
      for (const item of state.view.rows) {
        tick(item, whole.box.checked);
      }
      again();
    });
    cell.append(whole.label);
    headRow.prepend(cell);
  }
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
  const strip = h("div", "nk-data-table-strip");
  const stripText = h("span", "nk-data-table-said");
  stripText.setAttribute("role", "status");
  stripText.tabIndex = -1;
  const clear = h("button", "nk-button");
  clear.type = "button";
  clear.dataset.act = "untick";
  clear.dataset.variant = "text";
  clear.addEventListener("click", () => {
    state.ticked.clear();
    again();
    // The button is gone with the ticks; with no row on the page the header's checkbox takes no focus.
    (whole.box.disabled ? stripText : whole.box).focus({ preventScroll: true });
  });
  const acts = h("div", "nk-data-table-acts");
  acts.setAttribute("role", "group");
  // Why each of several failed, behind words of its own: the chip's tooltip alone is out of reach of the keys, of touch and of a reader.
  const missed = h("details", "nk-data-table-missed");
  const missedTitle = h("summary");
  const missedList = h("ul");
  missed.append(missedTitle, missedList);
  missed.hidden = true;
  const display = h("button", "nk-button nk-data-table-display");
  display.type = "button";
  display.dataset.act = "display";
  display.setAttribute("aria-haspopup", "menu");
  display.setAttribute("aria-expanded", "false");
  display.addEventListener("click", async () => {
    const words = wordsOf(lang());
    const prefs = doc.defaultView.nereusPrefs;
    const on = prefs?.get("zebra") === "on";
    // The mark of one chosen is its check, never the colour alone.
    if ((await menu(display, [[{ id: "zebra", label: words.zebra, toggle: true, checked: on, icon: on ? "check" : "" }]])) === "zebra") {
      prefs?.set("zebra", on ? "off" : "on");
    }
  });
  strip.append(stripText, clear, acts, missed);
  node.append(...(select ? [strip] : []), scroll, foot);

  const tools = h("div", "nk-data-table-tools");
  tools.hidden = true;

  function drawTools(actions) {
    const key = JSON.stringify(actions);
    if (tools.dataset.actions === key) {
      return;
    }
    tools.dataset.actions = key;
    // The screen's order, its main one last, at the edge.
    tools.replaceChildren(display, ...[...actions].sort((one, other) => Number(Boolean(one.main)) - Number(Boolean(other.main))).map((each) => {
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

  // The words of an item's first column: its name, whatever its id is.
  const nameOf = (item) => String((columns[0].text || columns[0].value)(item) ?? "");

  function tick(item, wanted) {
    if (!wanted) {
      state.ticked.delete(idOf(item));
    } else if (!on(item)) {
      state.ticked.set(idOf(item), { made: madeOf(item), why: "" });
    }
  }

  // The strip, the header's checkbox and the rows' marks, over the rows as they are.
  function drawTicks() {
    const words = wordsOf(lang());
    const { view } = state;
    const found = ticks();
    const failed = found.live.filter((item) => state.ticked.get(idOf(item)).why);
    const reasons = failed.map((item) => state.ticked.get(idOf(item)).why);
    const { actions = [], note = "" } = found.live.length ? select.acts(found.live) : {};
    write(stripText, stripWords(lang(), { ...found, total: view.total, all: view.all, things: select.things, note, reasons }));
    write(clear, words.clear);
    clear.hidden = !found.count;
    missed.hidden = failed.length < 2;
    missed.open = missed.open && !missed.hidden;
    write(missedTitle, words.missedMany(failed.length));
    missedList.replaceChildren(...failed.map((item, at) => h("li", "", `${nameOf(item)}: ${reasons[at]}`)));
    acts.setAttribute("aria-label", words.acts);
    acts.hidden = !actions.length;
    const key = JSON.stringify(actions);
    if (acts.dataset.actions !== key) {
      acts.dataset.actions = key;
      acts.replaceChildren(...actions.map((each) => {
        const button = h("button", "nk-button", each.label);
        button.type = "button";
        button.dataset.act = `ticked-${each.id}`;
        button.toggleAttribute("data-danger", Boolean(each.danger));
        button.prepend(icon(doc, each.icon));
        button.addEventListener("click", () => act(each.id, button, ticks().live));
        return button;
      }));
    }
    whole.box.checked = found.page === "all";
    whole.box.indeterminate = found.page === "some";
    whole.box.disabled = !view.rows.length;
    whole.box.setAttribute("aria-label", words.tickPage(view.rows.length));
    for (const [at, box] of body.querySelectorAll('[data-act="tick"]').entries()) {
      box.checked = on(view.rows[at]);
      box.closest("tr").toggleAttribute("data-ticked", box.checked);
    }
  }

  function tickCell(item) {
    const id = idOf(item);
    const cell = h("td");
    cell.dataset.tick = "";
    const { label, box } = tickBox();
    box.dataset.act = "tick";
    box.dataset.id = id;
    box.setAttribute("aria-label", wordsOf(lang()).tick(nameOf(item)));
    box.addEventListener("change", () => {
      const failed = on(item) && Boolean(state.ticked.get(id).why);
      tick(item, box.checked);
      // The order they were ticked in holds from now on.
      state.order = state.ticked.size ? state.view.ids : null;
      if (failed) {
        // Its mark of what failed goes with the tick.
        again();
        boxOf(id).focus({ preventScroll: true });
      } else {
        drawTicks();
        onChange();
      }
    });
    cell.append(label);
    return cell;
  }
  const boxOf = (id) => [...body.querySelectorAll('[data-act="tick"]')].find((each) => each.dataset.id === id) || null;

  function rowOf(item) {
    const row = h("tr");
    row.append(...(select ? [tickCell(item)] : []));
    for (const [at, column] of columns.entries()) {
      const cell = h("td");
      cell.toggleAttribute("data-wide", Boolean(column.wide));
      cell.toggleAttribute("data-sorted", state.sort.id === column.id);
      const value = column.value(item);
      const said = column.text ? column.text(item) : unread(value) ? "" : String(value);
      if (at === 0) {
        const link = h(hrefOf ? "a" : "span", "", said);
        if (hrefOf) {
          link.href = hrefOf(item);
        }
        link.dataset.kind = kind;
        link.dataset.id = idOf(item);
        // The name gives way, never its marks.
        const named = h("span", "nk-data-table-name");
        named.append(link, ...(column.marks ? column.marks(item) : []));
        cell.append(named);
      } else if (said) {
        cell.append(column.code ? h("code", "", said) : said);
      } else {
        const dash = h("span", "", "–");
        dash.setAttribute("role", "img");
        dash.setAttribute("aria-label", wordsOf(lang()).unknown);
        cell.append(dash);
      }
      // One line, cut at the cell's edge: the whole of it is in its tooltip.
      if (!own) {
        cell.title = said;
      }
      row.append(cell);
    }
    return row;
  }

  // The skeleton's rows (split.js's loading): words that hold the place of each cell.
  function placeholder() {
    const row = h("tr");
    const blank = h("td");
    blank.dataset.tick = "";
    row.append(...(select ? [blank] : []), ...columns.map((column) => {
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
      state.order = null;
    }
    state.what = what;
    drawTools(what.actions || []);
    write(display, words.display);
    tools.hidden = false;
    table.setAttribute("aria-label", what.label);
    drawHeads();
    if (what.loading) {
      none.hidden = true;
      foot.hidden = true;
      body.replaceChildren(placeholder(), placeholder(), placeholder());
      if (select) {
        stripText.classList.add("nk-skeleton");
        write(stripText, words.hint);
        clear.hidden = true;
        acts.hidden = true;
        whole.box.disabled = true;
        whole.box.setAttribute("aria-label", words.tickPage(0));
      }
      table.inert = true;
      return;
    }
    table.inert = false;
    const view = tableView({ items: what.items, columns, sort: state.sort, keep: what.keep, page: state.page, per: state.per, current: what.current ?? null, order: state.ticked.size ? state.order : null, idOf });
    state.view = view;
    state.order = state.ticked.size ? view.ids : null;
    state.page = view.page;
    body.replaceChildren(...view.rows.map(rowOf));
    if (select) {
      stripText.classList.remove("nk-skeleton");
      drawTicks();
    }
    none.hidden = view.total > 0;
    write(none, view.total > 0 ? "" : view.all ? what.noMatch : what.empty);
    foot.hidden = own && view.all <= PER[0];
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
    onChange();
  }

  return {
    node, tools, draw, ids: () => (state.view ? state.view.ids : []),
    ended: (id, end) => {
      state.ticked = ticksAfter(state.ticked, id, end);
    },
    why: (item) => (on(item) ? state.ticked.get(idOf(item)).why : ""),
    toTick: () => body.querySelector('[data-ticked] [data-act="tick"]'),
    sorted: () => {
      state.order = null;
    },
    state: () => ({ sort: state.sort, page: state.page, per: state.per, filter: state.filter, ticked: [...state.ticked] }),
    restore: (saved) => {
      Object.assign(state, keptOf(saved, columns));
    },
  };
}
