// The NDS bars of a live list (#4480, nds/components/live-list): what waits for an answer, what came while the reader was
// elsewhere, the filter in use and the search with its count, each only while it has something to say; and the one sentence a
// screen reader hears. Each answers { node, draw(state) }: the screen counts, the piece says it and tells what was touched.
import { icon } from "./icons.js";

const plural = (count, one, many) => (count === 1 ? one : many);
export const WORDS = {
  en: {
    waits: (count) => `${count} ${plural(count, "ask waits", "asks wait")} for an answer`, waitsOut: (count) => `${count} outside the filter`,
    pill: (count) => `${count} new ${plural(count, "message", "messages")}`, above: (count) => `${count} new ${plural(count, "answer", "answers")} above`, back: "Back to live",
    only: "Only", others: (count) => `${count} from others arrived`, all: "Show all",
    search: "Search this room", of: (at, total) => `${at} of ${total}`, none: "No result", earlier: "Earlier result", later: "Later result", close: "Close search",
    since: (when) => `Searched since ${when}.`, further: "Search earlier messages", hidden: (count) => `${count} in agents the filter hides.`, reveal: "Show them",
    heard: (count, room) => `${count} new ${plural(count, "message", "messages")} in ${room}.`, asks: (count) => `${count} of them ${plural(count, "asks", "ask")} for an answer.`,
    lost: "Connection lost. Reconnecting.", again: "Live again.", divider: { new: "New", away: "Came while it was away", paused: "Came while paused" },
  },
  "pt-BR": {
    waits: (count) => `${count} ${plural(count, "ask espera", "asks esperam")} resposta`, waitsOut: (count) => `${count} fora do filtro`,
    pill: (count) => `${count} ${plural(count, "mensagem nova", "mensagens novas")}`, above: (count) => `${count} ${plural(count, "resposta nova", "respostas novas")} acima`, back: "Voltar ao vivo",
    only: "Só", others: (count) => `${count} de outros ${plural(count, "chegou", "chegaram")}`, all: "Mostrar todos",
    search: "Buscar nesta sala", of: (at, total) => `${at} de ${total}`, none: "Nenhum resultado", earlier: "Resultado anterior", later: "Resultado seguinte", close: "Fechar busca",
    since: (when) => `Buscou desde ${when}.`, further: "Buscar mensagens anteriores", hidden: (count) => `${count} em agentes que o filtro esconde.`, reveal: "Mostrar",
    heard: (count, room) => `${count} ${plural(count, "mensagem nova", "mensagens novas")} em ${room}.`, asks: (count) => `${count} ${plural(count, "pede", "pedem")} resposta.`,
    lost: "Conexão perdida. Reconectando.", again: "Ao vivo de novo.", divider: { new: "Novas", away: "Chegaram enquanto esteve fora", paused: "Chegaram durante a pausa" },
  },
};
const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

const piece = (doc, tag, className, text = "") => {
  const node = doc.createElement(tag);
  node.className = className;
  if (tag === "button") {
    node.type = "button";
  }
  if (text) {
    node.textContent = text;
  }
  return node;
};
const glyph = (doc, name) => {
  const node = icon(doc, name);
  node.setAttribute("aria-hidden", "true");
  return node;
};

// What waits: every ask with no answer, those the filter hides too (`out` of them). A touch calls go().
export function waitBar(doc, go, { lang } = {}) {
  const words = wordsOf(lang);
  const node = piece(doc, "button", "nk-stream-wait");
  const text = piece(doc, "span", "nk-stream-words");
  node.append(glyph(doc, "attention"), text, glyph(doc, "arrow-downward"));
  node.hidden = true;
  node.addEventListener("click", () => go());
  return {
    node,
    draw({ count = 0, out = 0 } = {}) {
      node.hidden = !count;
      text.textContent = [words.waits(count), out ? words.waitsOut(out) : ""].filter(Boolean).join(" · ");
    },
  };
}

// "3 new messages", over the list's end: what came while the reader was elsewhere, which moved nothing. `above` says they are
// answers over what is read; `away`, with none new, is the way back to the end. A touch calls go(above).
export function newPill(doc, go, { lang } = {}) {
  const words = wordsOf(lang);
  const node = piece(doc, "button", "nk-stream-pill");
  let up = false;
  let drawn = "";
  node.hidden = true;
  node.addEventListener("click", () => go(up));
  return {
    node,
    draw({ count = 0, above = false, away = false } = {}) {
      up = count > 0 && above;
      node.hidden = !count && !away;
      const said = count ? (above ? words.above(count) : words.pill(count)) : words.back;
      if (said !== drawn) {
        drawn = said;
        node.replaceChildren(glyph(doc, up ? "arrow-upward" : "arrow-downward"), piece(doc, "span", "nk-stream-words", said));
      }
    },
  };
}

// The filter in use: the agents that show (`names`, two and a count past three), how many messages came from the others, and
// one touch that shows all again.
export function filterBar(doc, clear, { lang } = {}) {
  const words = wordsOf(lang);
  const node = piece(doc, "div", "nk-stream-filter");
  const text = piece(doc, "span", "nk-stream-words");
  const all = piece(doc, "button", "nk-stream-act", words.all);
  all.addEventListener("click", () => clear());
  node.append(glyph(doc, "filter-list"), text, all);
  node.hidden = true;
  return {
    node,
    draw({ names = [], others = 0 } = {}) {
      node.hidden = !names.length;
      const shown = piece(doc, "b", "", `${words.only} `);
      // Each name on its own: whatever direction it turns to ends with it.
      names.slice(0, names.length > 3 ? 2 : 3).forEach((name, at) => shown.append(...(at ? [", "] : []), piece(doc, "bdi", "", name)));
      if (names.length > 3) {
        shown.append(` +${names.length - 2}`);
      }
      text.replaceChildren(shown, others ? ` · ${words.others(others)}` : "");
    },
  };
}

// The search: the word, which result of how many, the one before and after, and how far back it looked. `run` answers what
// is touched: find(word) as it is typed, step(-1 or 1), close(), earlier() for an older page, reveal() for the results the
// filter hides. draw's `total` is null while there is no word to look for, `at` counts from 1.
export function searchBar(doc, run, { lang } = {}) {
  const words = wordsOf(lang);
  const node = piece(doc, "div", "nk-stream-search");
  node.setAttribute("role", "search");
  const row = piece(doc, "div", "nk-stream-row");
  const field = piece(doc, "label", "nk-find");
  const lens = piece(doc, "span", "nk-find-icon");
  lens.append(glyph(doc, "search"));
  const input = piece(doc, "input", "nk-stream-field");
  input.type = "search";
  input.placeholder = words.search;
  input.setAttribute("aria-label", words.search);
  input.addEventListener("input", () => run.find(input.value));
  input.addEventListener("keydown", (event) => {
    if (event.isComposing) {
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      if (!before.disabled) {
        run.step(event.shiftKey ? 1 : -1);
      }
    } else if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      run.close();
    }
  });
  field.append(lens, input);
  const count = piece(doc, "span", "nk-stream-count");
  count.setAttribute("role", "status");
  const tool = (name, label, act) => {
    const made = piece(doc, "button", "nk-icon-action");
    made.setAttribute("aria-label", label);
    made.title = label;
    made.append(glyph(doc, name));
    made.addEventListener("click", () => act());
    return made;
  };
  const before = tool("arrow-upward", words.earlier, () => run.step(-1));
  const after = tool("arrow-downward", words.later, () => run.step(1));
  row.append(field, count, before, after, tool("close", words.close, () => run.close()));
  const scope = piece(doc, "p", "nk-stream-scope");
  const looked = piece(doc, "span", "");
  const act = piece(doc, "button", "nk-stream-act");
  let reveals = false;
  act.addEventListener("click", () => (reveals ? run.reveal() : run.earlier()));
  scope.append(looked, act);
  node.append(row, scope);
  return {
    node,
    input,
    draw({ at = 0, total = null, since = "", more = false, hidden = 0 } = {}) {
      const said = total === null ? "" : total ? words.of(at, total) : words.none;
      if (count.textContent !== said) {
        count.textContent = said;
      }
      const still = !(total > 1);
      // A step that is disabled would drop the focus it holds: the field takes it.
      if (still && [before, after].includes(node.getRootNode().activeElement)) {
        input.focus({ preventScroll: true });
      }
      before.disabled = after.disabled = still;
      reveals = hidden > 0;
      looked.textContent = reveals ? words.hidden(hidden) : since ? words.since(since) : "";
      act.textContent = reveals ? words.reveal : words.further;
      act.hidden = !reveals && !more;
      scope.hidden = act.hidden && !looked.textContent;
    },
  };
}

// The line where what is new starts, an <li> for the list: `why` is "new", "away" (what came while the reader or the
// connection was) or "paused".
export function newDivider(doc, why = "new", { lang } = {}) {
  const words = wordsOf(lang).divider;
  const word = Object.hasOwn(words, why) ? words[why] : words.new;
  const row = piece(doc, "li", "nk-stream-turn");
  const line = piece(doc, "div", "nk-stream-divider", word);
  line.setAttribute("role", "separator");
  line.setAttribute("aria-label", word);
  row.append(line);
  return row;
}

// What a screen reader hears of a live list: one sentence for all that came, `first` ms after the first of them and at most
// once every `every` ms, never the messages themselves. say(text) says at once
// what is no message (WORDS' lost and again, for the connection). It is not drawn. stop() when the list leaves.
export function news(doc, room, { lang, first = 1200, every = 8000 } = {}) {
  const words = wordsOf(lang);
  const view = doc.defaultView;
  const node = piece(doc, "div", "nk-stream-news");
  node.setAttribute("aria-live", "polite");
  let count = 0;
  let asks = 0;
  let timer = 0;
  let last = -Infinity;
  const say = () => {
    timer = 0;
    last = view.performance.now();
    node.replaceChildren([words.heard(count, room), asks ? words.asks(asks) : ""].filter(Boolean).join(" "));
    count = asks = 0;
  };
  return {
    node,
    add({ ask = false } = {}) {
      count += 1;
      asks += ask ? 1 : 0;
      timer = timer || view.setTimeout(say, Math.max(first, every - (view.performance.now() - last)));
    },
    say(text) {
      node.replaceChildren(text);
    },
    stop() {
      view.clearTimeout(timer);
      timer = count = asks = 0;
    },
  };
}
