// The rows of a Table (#3738; the sheet of docs/specs/portal-pattern/data-reefs.html), the piece `rows` a Reef's contract names (ADR 0022:
// a contract names a piece of the portal's kit and never brings one): a card of the opened item, with no button in its bar.
//
// The API decides who reads them, on every page: GET /v1/data/products/{product}/rows asks for a granted Access of the person's own
// (nereus.data_rows_service), and the card says its refusal and leads to asking for one. Every read is a press of the person's: the first
// Table of a list opens by itself, and the API notes who read what. While rows are shown, whether the Access still stands is asked each
// minute with a page of no row, which is no read and is noted as none.
//
// The rows are personal data, kept nowhere but in the sheet: they go when the person leaves the Table, when a read is refused and when
// the Access ends, at the time the page says (`until`) or before it, whoever ended it. Every value is untrusted and reaches the page through textContent.
import { commandButton } from "./actions.js";
import { CHECK_FOR, asked, whyOf } from "./onboard.js";
import { isObject, listOf, matches, own, sentenceOf, valueAt } from "./reef-read.js";
import { shellWord } from "./teams.js";

// The rows of a page, as the mockup draws it.
export const PAGE = 20;
const NAME = /^[a-z][a-z0-9-]{0,62}$/;
// A timer takes no more than 24 days; an end that is past by this clock alone, on a page just given, leaves the rows this long.
const [LONGEST_MS, SOONEST_MS] = [3_600_000, 30_000];
const LOOK_MS = 60_000;
const NUMBERS = ["integer", "number"];

const TEXT = {
  en: {
    title: "Rows", own: "They open with a granted access of your own.", read: "Read the rows", reading: "Reading the rows…", none: "This table has no rows.",
    count: (n, last) => (last ? `${n} ${n === 1 ? "row" : "rows"}, down to the last.` : `The first ${n} rows.`), cut: (names) => `Long values come cut: ${names}.`,
    more: "Show more", again: "Read again", retry: "Try again", ask: "Ask for access", old: "This page is too old: read again from the first.", tableless: "This table is gone, or is not ready now.",
    ended: "The access that opened them has ended.", late: "The rows did not come: a new access takes a few seconds.", sheet: "The rows, which scroll sideways",
  },
  "pt-BR": {
    title: "Linhas", own: "Elas abrem com um acesso seu, já concedido.", read: "Ler as linhas", reading: "Lendo as linhas…", none: "Esta tabela não tem linhas.",
    count: (n, last) => (last ? `${n} ${n === 1 ? "linha" : "linhas"}, até a última.` : `As primeiras ${n} linhas.`), cut: (names) => `Valores longos vêm cortados: ${names}.`,
    more: "Mostrar mais", again: "Ler de novo", retry: "Tentar de novo", ask: "Pedir acesso", old: "Esta página é antiga demais: leia de novo desde a primeira.", tableless: "Esta tabela não existe mais, ou não está pronta agora.",
    ended: "O acesso que abria as linhas terminou.", late: "As linhas não vieram: um acesso novo leva alguns segundos.", sheet: "As linhas, que rolam para o lado",
  },
};
const wordsOf = (lang) => TEXT[lang] || TEXT.en;

// What the API is asked of: the Table's Product and its name in the contract; null when it says neither.
export function askedOf(object) {
  const [product, table] = [valueAt(object, ".spec.product"), valueAt(object, ".spec.table")];
  return matches(NAME, product) && typeof table === "string" && table ? { product, table } : null;
}

export const addressOf = ({ product, table }, { limit = PAGE, cursor = "" } = {}) => `/v1/data/products/${product}/rows?${new URLSearchParams({ table, limit, ...(cursor ? { cursor } : {}) })}`;

export const commandOf = ({ product, table }) => `nereus data read ${product} --table ${shellWord(table)} --limit ${PAGE}`;

// The columns of a page, [{ name, type }]: the Table's, in its order, then any the rows have that it has not said yet.
export function columnsOf(object, row) {
  const known = listOf(valueAt(object, ".spec.schema")).filter((each) => typeof own(each, "name") === "string").map((each) => ({ name: each.name, type: typeof own(each, "logicalType") === "string" ? each.logicalType : "" }));
  return [...known.filter(({ name }) => Object.hasOwn(row, name)), ...Object.keys(row).filter((name) => !known.some((each) => each.name === name)).map((name) => ({ name, type: "" }))];
}

// A page of the API's: { rows, next, cut, until }, null for an answer that is none.
export function pageOf(body) {
  const rows = own(body, "rows");
  if (!Array.isArray(rows) || !rows.every(isObject)) {
    return null;
  }
  const [next, until] = [own(body, "next"), Date.parse(own(body, "until") ?? "")];
  return { rows, next: typeof next === "string" ? next : "", cut: listOf(own(body, "cut")).filter((each) => typeof each === "string"), until: Number.isNaN(until) ? null : until };
}

// What a cell says, and the value as the API gave it, which a tap shows; none for one that is not there. time writes a time for a person.
export function cellOf(value, type, time) {
  if (value === null || value === undefined) {
    return { text: "—", whole: "", none: true };
  }
  const whole = typeof value === "string" ? value : typeof value === "object" ? JSON.stringify(value) : String(value);
  return { text: (type === "timestamp" && time(whole)) || whole, whole, none: false };
}

// Why no page came, in one sentence.
export function whyNot(found, lang) {
  if (found.code === "BadCursor" || found.code === "Unavailable") {
    return wordsOf(lang)[found.code === "BadCursor" ? "old" : "late"];
  }
  const ours = whyOf({ ...found, message: null }, lang);
  return found.message && found.status !== 401 ? sentenceOf(found.message, ours) : ours;
}

const refuses = (found) => !found.ok && (found.status === 401 || found.status === 403);
// The Table is gone, was made again or is not Ready: the rows on screen are no longer its own.
const tableless = (found) => !found.ok && (found.code === "NotReady" || found.code === "TableNotFound");

// Whether the Access stands, looked at each minute from start() to stop(), one look at a time. ask() resolves the API's answer; stood(found)
// is told of one that says it stands, ended(found) of a refusal or of a Table that gives no rows, which stops it: a look that fails says nothing. A hidden tab asks nothing: seen(), called as the
// tab shows or hides, looks at once when a minute went by meanwhile.
export function watch({ ask, stood, ended, hidden, set, clear }) {
  let timer = null;
  let turn = 0;
  let due = false;
  const wait = () => {
    timer = set(look, LOOK_MS);
  };
  const stop = () => {
    turn += 1;
    due = false;
    clear(timer);
    timer = null;
  };
  async function look() {
    timer = null;
    due = hidden();
    if (due) {
      return;
    }
    const mine = turn;
    const found = await ask();
    if (mine !== turn) {
      return;
    }
    if (refuses(found) || tableless(found)) {
      stop();
      ended(found);
      return;
    }
    wait();
    if (found.ok) {
      stood(found);
    }
  }
  return {
    stop,
    start() {
      stop();
      wait();
    },
    seen() {
      if (due && !hidden()) {
        look();
      }
    },
  };
}

// The card of an item: { element, redraw(), end() }. deps: { h, doc, api, lang, cli, time, ask }: h makes an element, cli is the
// command's words, and ask() gives what leads to asking for an Access, null for who may not.
function cardOf(object, { h, doc, api, lang, cli, time, ask }) {
  const [words, of, view] = [wordsOf(lang), askedOf(object), doc.defaultView];
  const [says, sheet, acts] = [h("div", "nk-rows-says"), h("div", "nk-rows-sheet"), h("div", "nk-rows-acts")];
  says.setAttribute("role", "status");
  const element = h("div", "nk-card nk-rows", h("h3", "nk-card-title", h("span", "", words.title)), says, sheet, acts);
  // is: "idle", "rows", "empty" or "refused"; line, what went wrong with the last read, on the page after when more; old, no page goes on from here.
  const fresh = () => ({ is: "idle", count: 0, next: "", old: false, cut: new Set(), line: "", more: false, asks: false });
  let state = fresh();
  let columns = [];
  // Of the read whose answer counts: what drops the rows leaves the ones on their way behind.
  let turn = 0;
  let busy = false;
  // The button whose answer is on its way.
  let on = "read";
  let timer = null;
  let drawn = "";

  const read = (query) => {
    const url = addressOf(of, query);
    return asked(() => api.get(url), { url }, CHECK_FOR);
  };

  const button = (id, label, run, variant = "") => {
    const node = h("button", "nk-button", label);
    node.dataset.act = `rows-${id}`;
    if (variant) {
      node.dataset.variant = variant;
    }
    node.addEventListener("click", () => run(node));
    return node;
  };

  function draw() {
    const asks = state.asks ? ask() : null;
    const now = JSON.stringify([state, [...state.cut], busy, Boolean(asks)]);
    if (now === drawn) {
      return;
    }
    drawn = now;
    const had = element.contains(doc.activeElement) ? doc.activeElement : null;
    const { is, count, next, old, cut, line, more } = state;
    const lines = is === "rows" ? [words.count(count, !next && !old), cut.size ? words.cut([...cut].join(", ")) : ""] : is === "empty" ? [words.none] : is === "idle" && !busy && !line ? [words.own] : [];
    says.replaceChildren(...[...lines, busy ? words.reading : line].filter(Boolean).map((each) => h("p", "nk-card-foot", each)));
    sheet.hidden = is !== "rows";
    const first = is === "idle" || is === "refused";
    acts.replaceChildren(...[
      asks ? button("ask", words.ask, asks, "tonal") : null,
      is === "rows" && next ? button("more", more ? words.retry : words.more, () => load(state.next), "tonal") : null,
      button("read", !first ? words.again : line ? words.retry : words.read, () => load(), first && !asks ? "tonal" : "text"),
      commandButton(doc, commandOf(of), { words: { ...cli, runs: cli.shows } }),
    ].filter(Boolean));
    if (busy) {
      acts.querySelector(on === "more" ? '[data-act="rows-more"]' : '[data-act="rows-read"]').setAttribute("aria-busy", "true");
    }
    if (had && !had.isConnected) {
      (acts.querySelector(`[data-act="${had.dataset.act}"]`) || sheet.querySelector(".nk-rows-scroll") || acts.querySelector("button")).focus({ preventScroll: true });
    }
  }

  const access = watch({
    ask: () => read({ limit: 0 }), hidden: () => doc.hidden, set: (run, wait) => view.setTimeout(run, wait), clear: (id) => view.clearTimeout(id),
    // Its end may be another by now: an Access given longer, or a second one.
    stood: (found) => {
      const page = pageOf(found.body);
      if (page) {
        ending(page.until);
      }
    },
    ended: (found) => {
      const gone = found.code === "AccessRequired";
      wipe({ ...fresh(), is: "refused", line: gone ? words.ended : tableless(found) ? words.tableless : whyNot(found, lang), asks: gone });
      draw();
    },
  });

  // No row, and none on its way, is left in the page.
  function wipe(next = fresh()) {
    turn += 1;
    access.stop();
    busy = false;
    columns = [];
    view.clearTimeout(timer);
    sheet.replaceChildren();
    state = next;
  }

  // The rows go when the Access ends. Another may stand: the API says so once the person reads again.
  function ending(until) {
    view.clearTimeout(timer);
    if (until === null) {
      return;
    }
    const left = until - Date.now();
    timer = view.setTimeout(() => {
      if (left > LONGEST_MS) {
        ending(until);
        return;
      }
      wipe(left > 0 ? { ...fresh(), is: "refused", line: words.ended, asks: true } : fresh());
      draw();
    }, left > 0 ? Math.min(left, LONGEST_MS) : SOONEST_MS);
  }

  function put(rows) {
    if (!columns.length) {
      columns = columnsOf(object, rows[0]);
      sheet.replaceChildren(...sheetOf(columns, { h, label: words.sheet }));
    }
    sheet.querySelector("tbody").append(...rows.map((row) => h("tr", "", ...columns.map(({ name, type }, at) => {
      const { text, whole, none } = cellOf(own(row, name), type, time);
      const cell = h(at ? "td" : "th", NUMBERS.includes(type) ? "nk-rows-number" : "", text);
      if (!at) {
        cell.scope = "row";
      }
      cell.toggleAttribute("data-none", none);
      // The value itself is told on a tap; kept only where the cell does not say it.
      if (text !== whole && !none) {
        cell.dataset.whole = whole;
      }
      return cell;
    }))));
  }

  async function load(cursor = "") {
    if (busy) {
      return;
    }
    const mine = ++turn;
    busy = true;
    on = cursor ? "more" : "read";
    draw();
    const found = await read({ cursor });
    if (mine !== turn) {
      return;
    }
    busy = false;
    const page = found.ok ? pageOf(found.body) : null;
    if (page) {
      if (!cursor) {
        wipe();
      }
      if (page.rows.length) {
        put(page.rows);
      }
      const count = state.count + page.rows.length;
      state = { ...fresh(), is: count ? "rows" : "empty", count, next: page.next, cut: new Set([...state.cut, ...page.cut]) };
      ending(page.until);
      if (count) {
        access.start();
      }
    } else {
      failed(found.ok ? { ok: false, status: 502, message: null } : found, cursor);
    }
    draw();
  }

  // A read that fails leaves the rows there are, but for a refusal: who may not read them has none.
  function failed(found, cursor) {
    const line = whyNot(found, lang);
    if (state.is === "rows" && !refuses(found)) {
      const old = found.code === "BadCursor";
      state = { ...state, line, old, next: old ? "" : state.next, more: Boolean(cursor) && !old };
      return;
    }
    wipe({ ...fresh(), is: "refused", line, asks: found.code === "AccessRequired" });
  }

  const drop = () => {
    wipe();
    draw();
  };
  // Out of sight is left: another Table, the list alone on a phone, another screen.
  const sight = new view.ResizeObserver(() => !element.getClientRects().length && drop());
  sight.observe(element);
  // The browser keeps a page left as it was, for its back button.
  view.addEventListener("pagehide", drop);
  doc.addEventListener("visibilitychange", access.seen);
  draw();
  return {
    element, redraw: draw,
    end: () => {
      sight.disconnect();
      view.removeEventListener("pagehide", drop);
      doc.removeEventListener("visibilitychange", access.seen);
      wipe();
    },
  };
}

// The sheet: a header row and a first column that stay while the rest scrolls inside its box, and a value that is cut, or said shorter
// than it is, whole under it on a tap.
function sheetOf(columns, { h, label }) {
  const head = columns.map(({ name, type }) => Object.assign(h("th", NUMBERS.includes(type) ? "nk-rows-number" : "", h("span", "", name), type ? h("span", "nk-rows-type", type) : null), { scope: "col" }));
  const table = h("table", "nk-rows-table", h("thead", "", h("tr", "", ...head)), h("tbody"));
  const scroller = h("div", "nk-rows-scroll", table);
  scroller.tabIndex = 0;
  scroller.setAttribute("role", "region");
  scroller.setAttribute("aria-label", label);
  const whole = h("p", "nk-rows-whole");
  whole.setAttribute("aria-live", "polite");
  whole.hidden = true;
  const pick = (cell) => {
    table.querySelector("[data-picked]")?.removeAttribute("data-picked");
    cell?.setAttribute("data-picked", "");
    whole.hidden = !cell;
    whole.replaceChildren(...(cell ? [h("b", "", columns[cell.cellIndex].name), h("span", "", cell.dataset.whole ?? cell.textContent)] : []));
  };
  whole.addEventListener("click", () => pick(null));
  table.addEventListener("click", (event) => {
    const cell = event.target.closest("tbody :is(th, td)");
    pick(cell && !cell.hasAttribute("data-picked") && (cell.dataset.whole !== undefined || cell.scrollWidth > cell.clientWidth || /[\n\t]/.test(cell.textContent)) ? cell : null);
  });
  return [scroller, whole];
}

export const rows = {
  id: "rows",
  icon: "list",
  verb: "get",
  reads: true,
  label: (lang) => wordsOf(lang).title,
  // No button in the bar and no card drawn from the object: the card below is its own.
  offered: () => false,
  read: () => null,
  // What a person asks for where the rows are refused.
  needs: { reef: "data", plural: "accesses", start: (object) => ({ product: askedOf(object).product }) },
  shows: (object) => askedOf(object) !== null && !valueAt(object, ".metadata.deletionTimestamp"),
  card: cardOf,
};
