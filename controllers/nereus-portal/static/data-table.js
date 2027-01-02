// The NDS's data table (#4687, nds/components/data-table): a kind's list at the whole width of a desktop, in a bordered card.
// One line per item, a header that sorts, the pages in the card's foot, the list's commands in a strip on top, and a name that is
// the link to the item's own screen: a row has no action of its own. A phone keeps the list's rows (listrow.js): the frame
// says which of the two shows (split.js, data-list).
//
// The API answers every item, so the browser sorts and pages: tableView is that model, pure (test_data_table.mjs). The sort,
// the page, its size and the filter, one text over every column (table-filter.js, #4887), are the table's own and stay while an item is open.
//
// The strip on top is always there: the filter's field, then how many items there are, in the screen's words (things, #4782).
// The commands share one place, the strip's right end (#4766): with nothing ticked those that make something, else those on the ticked rows, the
// main one last. What does not fit goes into a More button, as an item's do (item-header.js, whose way and words these are); then the strip's sentence shortens.
// With select (#4688) each row has a checkbox, and the strip says what is ticked. Ticks are kept by id, across a read, a sort, a page and an opened item; one whose item is gone stays
// counted and is said as gone, and while rows are ticked a read moves none of them (NDS RL6, proposed).
// At the right end of the foot, the sliders open Display options (#4754): how every table looks, kept per browser (prefs.js): Zebra rows
// (#4692), off until chosen. A list of the opened item's with no foot has none, and follows the same choice.
// Every text through textContent.
import { menu } from "./actions.js";
import { icon } from "./icons.js";
import { barWords, leaving } from "./item-header.js";
import { TEXT_MOST, askColumn, askedOf, clearButton, filterKeys, keptOf as keptText, light, matcher, saysOf, searchField, shownOf, spoken, wordsOf as filterWords } from "./table-filter.js";

// How many rows a page takes.
export const PER = [25, 50, 100];

const WORDS = {
  en: {
    rows: "Rows per page", showing: (range) => `Showing ${range}`, range: (from, to, total) => `${from} to ${to} of ${total}`, inAll: (all) => ` (${all} in all)`, page: (page, pages) => `Page ${page} of ${pages}`,
    first: "First", previous: "Previous", next: "Next", pageOf: { first: "First page", previous: "Previous page", next: "Next page" }, unknown: "Not known",
    tick: (name) => `Select ${name}`, tickPage: (n) => `Select the ${n} ${n === 1 ? "row" : "rows"} of this page`, clear: "Clear selection", acts: "Actions on the selection",
    display: "Display options", zebra: "Zebra rows",
    match: (n, all) => `${n} of ${all}`, none: "Nothing matches the filter.", selected: (n) => `${n} selected`, away: (n) => `${n} not on this page`, hidden: (n) => `${n} hidden by the filter`,
    out: (n) => `${n} not in this list`, gone: (n) => (n === 1 ? "1 no longer exists" : `${n} no longer exist`), missed: (why) => `Not deleted: ${why}`, missedMany: (n) => `${n} were not deleted: see why`,
  },
  pt: {
    rows: "Linhas por página", showing: (range) => `Mostrando ${range}`, range: (from, to, total) => `${from} a ${to} de ${total}`, inAll: (all) => ` (${all} no total)`, page: (page, pages) => `Página ${page} de ${pages}`,
    first: "Primeira", previous: "Anterior", next: "Próxima", pageOf: { first: "Primeira página", previous: "Página anterior", next: "Próxima página" }, unknown: "Não se sabe",
    tick: (name) => `Selecionar ${name}`, tickPage: (n) => (n === 1 ? "Selecionar a linha desta página" : `Selecionar as ${n} linhas desta página`), clear: "Limpar a seleção", acts: "Ações sobre a seleção",
    display: "Opções de exibição", zebra: "Linhas zebradas",
    match: (n, all) => `${n} de ${all}`, none: "Nada passa pelo filtro.", selected: (n) => `${n} ${n === 1 ? "selecionado" : "selecionados"}`, away: (n) => `${n} fora desta página`, hidden: (n) => `${n} ${n === 1 ? "escondido" : "escondidos"} pelo filtro`,
    out: (n) => `${n} fora desta lista`, gone: (n) => (n === 1 ? "1 não existe mais" : `${n} não existem mais`), missed: (why) => `Não foi apagado: ${why}`, missedMany: (n) => `${n} não foram apagados: veja por quê`,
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

// A table left, as state() gave it and the browser's entry kept it (#4689), read again: { sort, page, per, query, ticked }, what no longer
// means something at its start; null when nothing was kept. A tick keeps which object it was put on, so one made again is not ticked;
// order: null, since the order a table holds under its ticks is not the one brought back.
export function keptOf(saved, columns) {
  if (!saved || typeof saved !== "object") {
    return null;
  }
  const { sort, page, per, query, ticked } = saved;
  const sorts = sort && columns.some((each) => each.id === sort.id) && ["asc", "desc"].includes(sort.dir);
  return {
    sort: sorts ? { id: sort.id, dir: sort.dir } : { id: columns[0].id, dir: "asc" }, page: Number.isInteger(page) && page > 0 ? page : 1, per: PER.includes(per) ? per : PER[0], query: typeof query === "string" ? query.slice(0, TEXT_MOST) : "", order: null,
    ticked: new Map((Array.isArray(ticked) ? ticked : []).filter((each) => Array.isArray(each) && typeof each[0] === "string" && each[1] && typeof each[1].made === "string").map(([id, { made, why }]) => [id, { made, why: typeof why === "string" ? why : "" }])),
  };
}

// Whether an item is ticked: ticked is a Map from an id to { made, which object of that id was ticked (madeOf's), why, why its last action
// failed, "" when none did }. One made again under the id is another, and is not ticked.
const isTicked = (ticked, item, idOf, madeOf) => ticked.has(idOf(item)) && ticked.get(idOf(item)).made === madeOf(item);

// What is ticked, of the items, of the rows of this page and of ids, all the filter leaves; every, all that exist, where the items are a part
// of them. live: the items ticked that still exist; away: how many of those are on another page; hidden: how many the filter leaves out; out:
// how many exist and are not among the items; gone: how many exist no more; page: whether this page is ticked, "all", "some" or "none".
export function ticksOf({ ticked, items, every = items, rows, ids, idOf, madeOf }) {
  const live = items.filter((item) => isTicked(ticked, item, idOf, madeOf));
  const here = rows.filter((item) => isTicked(ticked, item, idOf, madeOf)).length;
  const left = new Set(ids);
  const hidden = live.filter((item) => !left.has(idOf(item))).length;
  const exist = every.filter((item) => isTicked(ticked, item, idOf, madeOf)).length;
  return { count: ticked.size, live, away: live.length - here - hidden, hidden, out: exist - live.length, gone: ticked.size - exist, page: !here ? "none" : here === rows.length ? "all" : "some" };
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

// How the columns share a table's width, in percent: columns is [{ label, texts, chip }], the first the name. Each weighs its longest words, its
// header's too with its filter, and the room of its padding and its mark; past CHARS_MOST a text gives way, so one long value takes no more than that from the
// others, and a list of short names keeps NAME_LEAST for the ones to come.
const CHARS_MOST = 32;
const NAME_LEAST = 16;
const CHARS_AROUND = 4;
const CHARS_FILTER = 4;
// A chip has a dot and a padding of its own.
const CHARS_CHIP = 3;
export function widthsOf(columns) {
  const weights = columns.map(({ label, texts, chip }, at) => {
    const longest = texts.reduce((most, each) => Math.max(most, each.length), label.length + CHARS_FILTER);
    return Math.min(Math.max(longest, at === 0 ? NAME_LEAST : 0), CHARS_MOST) + CHARS_AROUND + (chip ? CHARS_CHIP : 0);
  });
  const all = weights.reduce((sum, each) => sum + each, 0);
  return weights.map((each) => Math.round((each / all) * 1000) / 10);
}

// The gap between two pieces of the strip, as kit.css draws it.
const STRIP_GAP = 12;
// How wide the filter's field is, and the least it gives way to (table-filter.html, the approved mockup).
const FIND_MOST = 340;
const FIND_LEAST = 150;

// The strip's sentence, for ticksOf's answer: things(n), the screen's words for n items; total of all, what the filter leaves; filtered, whether it is on; note, what the
// screen says of what may be done; reasons, why those that failed did: one is said here, several in a list of their own.
export function stripWords(lang, { count: ticks, away, hidden, out = 0, gone, total, all, things, filtered = false, note = "", reasons = [] }) {
  const words = wordsOf(lang);
  const match = filtered ? words.match(total, things(all)) : "";
  if (!ticks) {
    return match || things(all);
  }
  return [
    words.selected(ticks), ...(away ? [words.away(away)] : []), ...(hidden ? [words.hidden(hidden)] : []), ...(out ? [words.out(out)] : []), ...(gone ? [words.gone(gone)] : []), ...(note ? [note] : []), ...(match ? [match] : []),
    ...(reasons.length === 1 ? [words.missed(reasons[0])] : []),
  ].join(" · ");
}

// Draws a table. columns: { id, label(), value(item), text(item) (the cell's words, value's when left out), marks(item) (nodes after
// the name), lead(item) (#4695: what stands quiet before the name, in its link, as a Project's parents: it is cut before the name is), hint(item) (the link's
// tooltip, when the name alone does not say where it leads, NDS NV3), wraps(item) (#3746: the name takes the lines it needs, for one made of several, which cut would not say which it is), chip(item) (a node that shows text's words, a state's chip, or null), code (in the code's letters), wide (left out of a narrow frame, unless the table is sorted or filtered by it);
// find(item) (#4767: words the filter reads beside the cell's own) }; idOf(item); hrefOf(item), the item's own screen, none for rows that have none; kind, its data-kind;
// lang(); things(n), the screen's words for n items ("6 roles"), "" when they were not read, which the strip says also where no row is ticked (#4782); act(id, button, items), what a command does, with the items that are ticked when it is one on them; button is More for one picked there. select, for a table whose rows
// are ticked: { acts(items), madeOf(item) (which object of its id it is, its uid) }, acts answering what may be done to those: { actions (id, label, icon, danger), note }.
// Its offers(item) (#4694), for a kind whose rights are asked ahead: whether the row may be ticked, null while nobody answered, which keeps
// the checkbox's room; asked of the rows of the page alone. A page with no row to tick, and nothing ticked, has no checkboxes.
// Until the first answer (data-asked) their room is kept and nothing is drawn in it: who may tick sees no row move, who may not no checkbox.
// own (#4689): a list of the opened item's, inside its card: its texts are read whole, on as many lines as they take, and its foot shows
// only past the smallest page. onChange() hears each change of what the table shows: state(), which restore(saved) brings back (keptOf).
// fit (#4694): each column's width follows what it holds (widthsOf), for a table whose columns are declared elsewhere; without it the
// first has 30%, a wide one 26% and the others share the rest.
// Answers its node, draw(what) and ids(), every row the filter leaves
// in the order shown; and of the ticks: ended(id, end), after an action on one (ticksAfter), why(item), toTick(), the
// checkbox of a row that is ticked, and sorted(), the person's own refresh: the sort's order again. clearFilter() shows every item, rest() is what takes the
// focus when what held it is gone, the name's header, and filter is the one text for the list's rows too (rowsFilter), where the frame has no room for the table.
export function dataTable(doc, { columns, idOf, hrefOf = null, kind, lang, act, things = null, select = null, own = false, fit = false, onChange = () => {} }) {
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
    // Only what changed: what is read aloud is read when it does.
    if (node.textContent !== text) {
      node.textContent = text;
    }
  };
  const madeOf = (select && select.madeOf) || (() => "");
  const on = (item) => isTicked(state.ticked, item, idOf, madeOf);
  const ticks = () => ticksOf({ ticked: state.ticked, items: state.what.items, every: state.what.every, rows: state.boxed, ids: state.view.ids, idOf, madeOf });
  // boxed, the rows of the page drawn with a checkbox; selects, whether the page has the checkboxes' column, null until known.
  const state = { sort: { id: columns[0].id, dir: "asc" }, page: 1, per: PER[0], query: "", kept: "", lang: null, turned: false, what: null, view: null, ticked: new Map(), order: null, boxed: [], reasoned: false, selects: select ? (select.offers ? null : true) : false };

  // The filter's text (#4887), in the language on screen: kept has each column by its id, and another language, or a table brought back, writes its
  // columns again.
  const queryNow = () => {
    if (state.lang !== lang()) {
      state.lang = lang();
      state.query = shownOf(columns, state.kept);
    }
    return state.query;
  };
  const asked = () => askedOf(columns, queryNow());
  const filtered = () => asked().some(({ word }) => word);
  // The columns the filter names: what filters the list is always in sight.
  const stays = (column) => asked().some((each) => each.column === column);
  // The screen's word for its items is what follows the number.
  const thingsNamed = () => (things ? things(2).replace(/^2\s*/, "") : "");
  // Another filter starts at the first page, in the sort's order.
  const ask = (text) => Object.assign(state, { query: text, kept: keptText(columns, text), lang: lang(), page: 1, order: null });
  const setQuery = (text) => {
    ask(text);
    again();
    // The first one found is in sight, never under the header.
    scroll.scrollTop = 0;
  };
  const askFor = (column) => {
    const { text, from, to } = askColumn(columns, queryNow(), column);
    setQuery(text);
    field.input.focus();
    field.input.setSelectionRange(from, to);
  };

  const node = h("div", "nk-data-table");
  node.toggleAttribute("data-own", own);
  node.toggleAttribute("data-fit", fit);
  node.toggleAttribute("data-asked", state.selects === null);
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
    const funnel = h("button", "nk-data-table-filter");
    funnel.type = "button";
    Object.assign(funnel.dataset, { act: "filter", id: column.id });
    funnel.append(icon(doc, "filter-list"));
    funnel.addEventListener("click", () => askFor(column));
    const both = h("div", "nk-data-table-head");
    both.append(button, funnel);
    cell.append(both);
    headRow.append(cell);
    return { column, cell, button, label, funnel, shown: "" };
  });
  // What takes the focus in the first row: its name or, with no link, its checkbox.
  const firstRow = () => {
    const [row] = body.rows;
    scroll.scrollTop = 0;
    return row?.querySelector(".nk-data-table-name > a") || row?.querySelector("input");
  };
  const field = searchField(doc, { lang, set: setQuery, first: firstRow });
  // Where the focus goes when what held it is gone: the name's header.
  const rest = () => heads[0].button;
  // A checkbox, in a label as large as its cell, so a press beside it counts.
  const tickBox = () => {
    const label = h("label", "nk-data-table-tick");
    const box = h("input");
    box.type = "checkbox";
    label.append(box);
    return { label, box };
  };
  const whole = select && tickBox();
  const wholeCell = select && h("th");
  if (select) {
    wholeCell.scope = "col";
    wholeCell.dataset.tick = "";
    whole.box.dataset.act = "tick-page";
    whole.box.addEventListener("change", () => {
      for (const item of state.boxed) {
        tick(item, whole.box.checked);
      }
      again();
    });
    wholeCell.append(whole.label);
    headRow.prepend(wholeCell);
  }
  head.append(headRow);
  table.append(head, body);
  const noneWords = h("span");
  const noneClear = clearButton(doc, {
    lang, clear: () => {
      clearFilter();
      // The button is gone with the filter.
      (firstRow() || field.input).focus({ preventScroll: true });
    },
  });
  none.append(noneWords, noneClear.node);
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
    state.turned = true;
    again();
  });
  perLabel.append(perWords, per);
  const count = h("span");
  count.setAttribute("role", "status");
  // What a narrow frame shows in its place (kit.css): the numbers alone. The strip says how many there are in all while the filter is on.
  const brief = h("span", "nk-data-table-brief");
  brief.setAttribute("aria-hidden", "true");
  const where = h("span");
  // Never disabled at an end, so the button keeps the focus it was pressed with.
  const pager = (id, to) => {
    const button = h("button", "nk-button");
    button.type = "button";
    button.dataset.act = id;
    button.addEventListener("click", () => {
      if (button.getAttribute("aria-disabled") !== "true") {
        state.page = to();
        state.turned = true;
        again();
        scroll.scrollTop = 0;
      }
    });
    return button;
  };
  const first = pager("first", () => 1);
  const previous = pager("previous", () => state.page - 1);
  const next = pager("next", () => state.page + 1);
  const pages = h("div", "nk-data-table-pager");
  pages.append(first, previous, where, next);
  const strip = h("div", "nk-data-table-strip");
  const stripText = h("span", "nk-data-table-said");
  stripText.setAttribute("aria-hidden", "true");
  const aloud = spoken(doc);
  const clear = h("button", "nk-button");
  clear.type = "button";
  clear.dataset.act = "untick";
  clear.dataset.variant = "text";
  clear.hidden = true;
  const untick = () => {
    const some = state.ticked.size > 0;
    if (some) {
      state.ticked.clear();
      again();
    }
    return some;
  };
  clear.addEventListener("click", () => {
    untick();
    // The button is gone with the ticks; with no row on the page the header's checkbox takes no focus.
    (whole.box.disabled ? field.input : whole.box).focus({ preventScroll: true });
  });
  // A group of commands: entries are { id, label, icon, danger, main }, the main one last, at the edge, and never in More. roleOf(entry) marks its
  // button for the tests; press(entry, from) runs it. fit(room) puts what does not fit into More and answers the width the group then takes.
  const wide = (each) => each.getBoundingClientRect().width;
  const commands = (className, roleOf, press) => {
    const box = h("div", className);
    box.setAttribute("role", "group");
    const more = h("button", "nk-button");
    more.type = "button";
    more.dataset.act = "more";
    more.setAttribute("aria-haspopup", "menu");
    more.setAttribute("aria-expanded", "false");
    const moreWord = h("span");
    more.append(icon(doc, "more"), moreWord);
    let drawn = [];
    let key = "[]";
    const away = (each) => each.button.hasAttribute("data-away");
    // A redraw while the menu is open makes new buttons: the one picked is found again by its id, or is gone.
    more.addEventListener("click", async () => {
      const picked = await menu(more, [drawn.filter(away).map(({ entry }) => ({ id: entry.id, label: entry.label, icon: entry.icon || "add", danger: Boolean(entry.danger) }))]);
      const found = drawn.find(({ entry }) => entry.id === picked);
      fitStrip();
      if (found) {
        press(found.entry, away(found) ? more : found.button);
      }
    });
    const buttonOf = (entry, main) => {
      const button = h("button", "nk-button", entry.label);
      button.type = "button";
      Object.assign(button.dataset, roleOf(entry), main && entry.main ? { variant: "filled" } : {});
      button.toggleAttribute("data-danger", Boolean(entry.danger));
      button.prepend(icon(doc, entry.icon || "add"));
      button.addEventListener("click", () => press(entry, button));
      // One that left for More meanwhile gives it the focus a closed form hands back.
      const { focus } = button;
      button.focus = (options) => (button.hasAttribute("data-away") && more.isConnected ? more.focus(options) : focus.call(button, options));
      return button;
    };
    return {
      box,
      draw(entries) {
        const now = JSON.stringify(entries);
        if (key === now) {
          return;
        }
        key = now;
        drawn.forEach(({ button }) => button.remove());
        const ordered = [...entries].sort((one, other) => Number(Boolean(one.main)) - Number(Boolean(other.main)));
        drawn = ordered.map((entry, at) => ({ entry, button: buttonOf(entry, at === ordered.length - 1) }));
        box.append(...drawn.map(({ button }) => button));
      },
      fit(room) {
        const held = box.getRootNode().activeElement;
        const main = drawn.at(-1);
        write(moreWord, barWords(lang()).more);
        drawn.forEach(({ button }) => button.removeAttribute("data-away"));
        if (!more.isConnected) {
          box.prepend(more);
        }
        const left = leaving(drawn.map((each) => ({ id: each.entry.id, kind: "action", width: wide(each.button), main: each === main })), room, wide(more), [], false);
        drawn.forEach(({ entry, button }) => button.toggleAttribute("data-away", left.includes(entry.id)));
        // While its menu is open More stays, to take the focus back when it closes.
        if (!left.length && more.getAttribute("aria-expanded") !== "true") {
          more.remove();
          if (held === more && main) {
            main.button.focus({ preventScroll: true });
          }
        } else if (drawn.some((each) => each.button === held && away(each))) {
          more.focus({ preventScroll: true });
        }
        return wide(box);
      },
    };
  };
  const makes = commands("nk-data-table-tools", (entry) => ({ role: `new-${entry.id}` }), (entry, from) => act(entry.id, from));
  const onTicked = commands("nk-data-table-acts", (entry) => ({ act: `ticked-${entry.id}` }), (entry, from) => act(entry.id, from, ticks().live));
  const tools = makes.box;
  const acts = onTicked.box;
  acts.hidden = true;
  // Why each of several failed, behind words of its own: the chip's tooltip alone is out of reach of the keys, of touch and of a reader.
  const missed = h("details", "nk-data-table-missed");
  const missedTitle = h("summary");
  const missedList = h("ul");
  missed.append(missedTitle, missedList);
  missed.hidden = true;
  const display = h("button", "nk-data-table-display");
  display.type = "button";
  display.append(icon(doc, "tune"));
  display.dataset.act = "display";
  display.setAttribute("aria-haspopup", "menu");
  display.setAttribute("aria-expanded", "false");
  display.addEventListener("click", async () => {
    const words = wordsOf(lang());
    const prefs = doc.defaultView.nereusPrefs;
    const on = prefs?.get("zebra") === "on";
    // The mark of one chosen is its check, never the colour alone.
    if ((await menu(display, [[{ id: "zebra", label: words.zebra, toggle: true, checked: on, icon: on ? "check" : "" }]], { over: true })) === "zebra") {
      prefs?.set("zebra", on ? "off" : "on");
    }
  });
  // One piece: in a narrow foot the pager and the sliders go to the second line whole.
  const end = h("div", "nk-data-table-end");
  end.append(pages, display);
  foot.append(note, perLabel, count, brief, end);
  strip.append(field.node, stripText, aloud.node, clear, tools, acts, missed);
  node.append(strip, scroll, foot);
  filterKeys(node, {
    input: field.input, text: queryNow, set: setQuery, first: firstRow, inFirst: (target) => Boolean(body.rows[0]?.contains(target)), ask: askFor,
    undo: untick, columnAt: (target) => heads.find(({ cell }) => cell.contains(target))?.column,
  });

  // The strip's sentence, whose first part alone stays in sight when the strip is too tight (kit.css); the whole of it is still read aloud.
  function say(text) {
    if (stripText.textContent !== text) {
      const [first, ...rest] = text.split(" · ");
      stripText.replaceChildren(h("span", "", first), ...(rest.length ? [h("span", "", ` · ${rest.join(" · ")}`)] : []));
    }
    stripText.hidden = !text;
    aloud.say(text);
  }

  // What the strip's line holds: first the field gives way, then the other commands go into More, then the sentence shortens, unless it says why something was not deleted.
  function fitStrip() {
    const style = strip.isConnected && doc.defaultView.getComputedStyle(strip);
    const room = style ? Math.floor(wide(strip) - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight)) : 0;
    if (room <= 0) {
      return;
    }
    strip.removeAttribute("data-short");
    stripText.removeAttribute("title");
    const left = () => room - FIND_LEAST - [stripText, clear].filter((each) => !each.hidden).reduce((sum, each) => sum + wide(each) + STRIP_GAP, 0);
    const group = [makes, onTicked].find(({ box }) => !box.hidden);
    const taken = group ? group.fit(left() - STRIP_GAP) + STRIP_GAP : 0;
    if (taken > left() && !state.reasoned) {
      strip.setAttribute("data-short", "");
      stripText.title = stripText.textContent;
    }
    // The field takes what is left: a width of its own, since a line that wraps shrinks nothing.
    strip.style.setProperty("--nk-find-width", `${Math.min(FIND_MOST, FIND_LEAST + Math.max(0, Math.floor(left() - taken)))}px`);
  }
  // The table is as wide as the strip, and what fits in one never changes the other's size.
  if (doc.defaultView?.ResizeObserver) {
    new doc.defaultView.ResizeObserver(fitStrip).observe(table);
  }

  // The commands that make something, in the strip unless rows are ticked.
  function drawTools(ticked) {
    const { actions = [], label } = state.what;
    makes.draw(actions);
    tools.setAttribute("aria-label", barWords(lang()).bar(label));
    tools.hidden = ticked || !actions.length;
  }

  // The words of an item's first column: its name, whatever its id is.
  const nameOf = (item) => saysOf(columns[0], item);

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
    say(stripWords(lang(), { ...found, total: view.total, all: view.all, things, filtered: filtered(), note, reasons }));
    write(clear, words.clear);
    clear.hidden = !found.count;
    strip.toggleAttribute("data-ticks", found.count > 0);
    missed.hidden = failed.length < 2;
    missed.open = missed.open && !missed.hidden;
    write(missedTitle, words.missedMany(failed.length));
    missedList.replaceChildren(...failed.map((item, at) => h("li", "", `${nameOf(item)}: ${reasons[at]}`)));
    acts.setAttribute("aria-label", words.acts);
    acts.hidden = !actions.length;
    state.reasoned = failed.length === 1;
    onTicked.draw(actions);
    drawTools(found.count > 0);
    whole.box.checked = found.page === "all";
    whole.box.indeterminate = found.page === "some";
    whole.box.disabled = !state.boxed.length;
    whole.box.setAttribute("aria-label", words.tickPage(state.boxed.length));
    for (const [at, box] of body.querySelectorAll('[data-act="tick"]').entries()) {
      box.checked = on(state.boxed[at]);
      box.closest("tr").toggleAttribute("data-ticked", box.checked);
    }
    fitStrip();
  }

  function tickCell(item) {
    const id = idOf(item);
    const cell = h("td");
    cell.dataset.tick = "";
    if (!state.boxed.includes(item)) {
      // As tall as one with a checkbox, so the rows keep their place when it comes.
      cell.append(h("span", "nk-data-table-tick"));
      return cell;
    }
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
    const found = asked();
    row.toggleAttribute("data-fresh", Boolean(state.what.fresh) && state.what.fresh === idOf(item));
    row.append(...(state.selects !== false ? [tickCell(item)] : []));
    for (const [at, column] of columns.entries()) {
      const cell = h("td");
      cell.toggleAttribute("data-wide", Boolean(column.wide));
      cell.toggleAttribute("data-sorted", state.sort.id === column.id);
      cell.toggleAttribute("data-filtered", stays(column));
      const words = found.filter((each) => !each.column || each.column === column).map(({ word }) => word);
      const value = column.value(item);
      const said = column.text ? column.text(item) : unread(value) ? "" : String(value);
      if (at === 0) {
        const lead = column.lead ? column.lead(item) : "";
        const link = h(hrefOf ? "a" : "span", "", lead ? null : said);
        if (lead) {
          link.dataset.lead = "";
          link.append(h("span", "nk-data-table-lead", lead), h("span", "", said));
        }
        if (column.hint) {
          link.title = column.hint(item);
        }
        if (hrefOf) {
          link.href = hrefOf(item);
        }
        link.toggleAttribute("data-wraps", Boolean(column.wraps?.(item)));
        link.dataset.kind = kind;
        link.dataset.id = idOf(item);
        // The name gives way, never its marks.
        const named = h("span", "nk-data-table-name");
        light(link, words);
        named.append(link, ...(column.marks ? column.marks(item) : []));
        cell.append(named);
      } else if (said) {
        cell.append((column.chip && column.chip(item)) || (column.code ? h("code", "", said) : said));
        light(cell, words);
      } else {
        const dash = h("span", "", "–");
        dash.setAttribute("role", "img");
        dash.setAttribute("aria-label", wordsOf(lang()).unknown);
        cell.append(dash);
      }
      // One line, cut at the cell's edge: the whole of it is in its tooltip.
      if (!own) {
        cell.title = saysOf(column, item) || said;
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
    row.append(...(state.selects !== false ? [blank] : []), ...columns.map((column) => {
      const cell = h("td");
      cell.toggleAttribute("data-wide", Boolean(column.wide));
      cell.append(h("span", "nk-skeleton", "placeholder"));
      return cell;
    }));
    return row;
  }

  // Every item counts, not the page's alone: the columns stay where they are from one page to the next.
  // A narrow frame leaves some out (kit.css), and the ones it keeps share the whole of it.
  function drawWidths(items) {
    const share = (name, shown) => widthsOf(shown.map(({ column }) => ({ label: column.label(), texts: items.map((item) => saysOf(column, item)), chip: Boolean(column.chip) })))
      .forEach((width, at) => shown[at].cell.style.setProperty(name, `${width}%`));
    share("--nk-column", heads);
    share("--nk-column-narrow", heads.filter(({ column }) => !column.wide || state.sort.id === column.id || stays(column)));
  }

  function drawHeads() {
    for (const each of heads) {
      const on = state.sort.id === each.column.id;
      each.cell.toggleAttribute("data-sorted", on);
      each.cell.toggleAttribute("data-filtered", stays(each.column));
      // Its cells are read with this name, never with what its two buttons do.
      each.cell.setAttribute("aria-label", each.column.label());
      each.cell.setAttribute("aria-sort", on ? (state.sort.dir === "asc" ? "ascending" : "descending") : "none");
      write(each.label, each.column.label());
      const glyph = on ? (state.sort.dir === "asc" ? "arrow-upward" : "arrow-downward") : "unfold-more";
      if (each.shown !== glyph) {
        each.shown = glyph;
        each.button.replaceChildren(each.label, icon(doc, glyph));
      }
      const words = filterWords(lang())[stays(each.column) ? "on" : "by"](each.column.label());
      each.funnel.setAttribute("aria-label", words);
      each.funnel.title = words;
    }
  }

  // Whether the page has the checkboxes: any row that may be ticked says yes, all that may not say
  // no; while some wait for an answer, or the filter leaves no row, it is as it was.
  function selectsNow(offered) {
    if (!select.offers || state.ticked.size > 0 || offered.includes(true)) {
      return true;
    }
    return offered.every((each) => each === false) && (offered.length > 0 || !state.view.all) ? false : state.selects;
  }

  function drawSelects() {
    const { rows } = state.view;
    const offered = rows.map((item) => (on(item) || !select.offers ? true : select.offers(item)));
    state.boxed = rows.filter((item, at) => offered[at]);
    const selects = selectsNow(offered);
    if (state.selects === false && selects) {
      headRow.prepend(wholeCell);
    } else if (selects === false) {
      wholeCell.remove();
    }
    state.selects = selects;
    node.toggleAttribute("data-asked", selects === null);
  }

  function again() {
    if (state.what) {
      draw(state.what);
    }
  }

  // The foot of a view, tableView's. While the table loads (wait) its words hold their place, unseen.
  function drawFoot(view, noted, wait = false) {
    const words = wordsOf(lang());
    foot.toggleAttribute("data-wait", wait);
    write(note, noted);
    write(perWords, words.rows);
    per.value = String(state.per);
    const range = words.range(view.start, view.end, view.total);
    // Which rows show is read aloud when the person turned the page; for a filter the strip's count is, alone.
    count.setAttribute("aria-live", state.turned ? "polite" : "off");
    state.turned = false;
    write(count, words.showing(range) + (view.total < view.all ? words.inAll(view.all) : ""));
    write(brief, range);
    write(where, words.page(view.page, view.pages));
    for (const [button, id, on] of [[first, "first", view.page > 1], [previous, "previous", view.page > 1], [next, "next", view.page < view.pages]]) {
      write(button, words[id]);
      button.setAttribute("aria-label", words.pageOf[id]);
      button.setAttribute("aria-disabled", String(!on));
    }
    display.setAttribute("aria-label", words.display);
    display.title = words.display;
  }

  function clearFilter() {
    setQuery("");
  }

  // The same filter for the list's rows (rowsFilter): words(id), those found in a column, null for the ones of no column, and every one with no id.
  const filter = {
    text: queryNow, keeps: (item) => matcher(columns, queryNow())(item), things: thingsNamed, count: (left, all) => wordsOf(lang()).match(left, things(all)),
    set: (text) => {
      ask(text);
      onChange();
    },
    words: (id) => asked().filter(({ word, column }) => word && (id === undefined || !column || column.id === id)).map(({ word }) => word),
  };

  // what: { items, fresh (the id of what was just made, whose row is marked; reveal(id) brings it into the page), every (all that exist, when items are a part of them, #4695: a tick on one left out is then not said gone), current, actions, label, note, empty,
  // loading }. empty is the sentence of a table with no item.
  function draw(what) {
    const words = wordsOf(lang());
    state.what = what;
    table.setAttribute("aria-label", what.label);
    drawHeads();
    field.draw(queryNow(), thingsNamed());
    if (what.loading) {
      none.hidden = true;
      foot.hidden = own;
      drawFoot({ start: 0, end: 0, total: 0, all: 0, page: state.page, pages: state.page }, "", true);
      body.replaceChildren(placeholder(), placeholder(), placeholder());
      if (select) {
        strip.removeAttribute("data-ticks");
        clear.hidden = true;
        acts.hidden = true;
        whole.box.disabled = true;
        whole.box.setAttribute("aria-label", words.tickPage(0));
      }
      say("");
      drawTools(false);
      fitStrip();
      table.inert = true;
      return;
    }
    table.inert = false;
    if (fit) {
      drawWidths(what.items);
    }
    const view = tableView({ items: what.items, columns, sort: state.sort, keep: matcher(columns, queryNow()), page: state.page, per: state.per, current: what.current ?? null, order: state.ticked.size ? state.order : null, idOf });
    state.view = view;
    state.order = state.ticked.size ? view.ids : null;
    state.page = view.page;
    if (select) {
      drawSelects();
    }
    body.replaceChildren(...view.rows.map(rowOf));
    if (select) {
      drawTicks();
    } else {
      say(things && things(view.all) ? stripWords(lang(), { count: 0, total: view.total, all: view.all, things, filtered: filtered() }) : "");
      drawTools(false);
      fitStrip();
    }
    none.hidden = view.total > 0;
    write(noneWords, view.total > 0 ? "" : view.all ? words.none : what.empty);
    noneClear.draw();
    noneClear.node.hidden = !view.all;
    foot.hidden = own && view.all <= PER[0];
    drawFoot(view, what.note || "");
    onChange();
  }

  return {
    node, draw, ids: () => (state.view ? state.view.ids : []),
    ended: (id, end) => {
      state.ticked = ticksAfter(state.ticked, id, end);
    },
    why: (item) => (on(item) ? state.ticked.get(idOf(item)).why : ""),
    toTick: () => body.querySelector('[data-ticked] [data-act="tick"]'),
    sorted: () => {
      state.order = null;
    },
    state: () => ({ sort: state.sort, page: state.page, per: state.per, query: state.kept, ticked: [...state.ticked] }),
    clearFilter, rest, filter,
    reveal: (id) => {
      if (!state.view.ids.includes(id)) {
        clearFilter();
      }
      state.page = Math.floor(Math.max(0, state.view.ids.indexOf(id)) / state.per) + 1;
      again();
    },
    restore: (saved) => {
      const { query, ...left } = keptOf(saved, columns);
      Object.assign(state, left, { kept: query, lang: null });
    },
  };
}
