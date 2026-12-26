// The NDS's logs (#3791, nds/components/logs; the mockup docs/specs/portal-pattern/ship-reefs.html, a Delivery's Logs): the
// sheet of what runs prints, as it comes. logsSheet(anchor, { name, read, command }) opens it; read(signal) asks the API and
// gives its Response, a stream of plain text such as GET /v1/delivery/deliveries/{name}/logs?follow=true:
//   refused before the first line    a JSON error ({ error: { code, message } })
//   failed after it                  the stream's last line, a NAK (U+0015) then { code, message } (cli/src/nereus/streams.py)
//   ended                            the stream closes; a stream that breaks is one that was cut
// What a log prints is untrusted: every line is cleaned and cut here and reaches the page through textContent, and the page
// keeps a bounded number of them. Reading again starts the log over: it takes the place of what was shown, so no line repeats.
import { commandButton, modal } from "./actions.js";
import { icon } from "./icons.js";
import { nextOf, outcome, whyOf } from "./onboard.js";
import { termTools } from "./term-tools.js";

export const WORDS = {
  en: {
    title: (name) => `Logs of ${name}`, lines: "What it prints", follow: "Follow", close: "Close", again: "Read again", signin: "Sign in again",
    reading: "Reading the log…", printing: "The log is running.", quiet: "Nothing printed yet.", silent: "It printed nothing.", ended: "The log ended.", cut: "The connection was cut.",
    ask: "Ask an administrator for access.", dropped: "Older lines were dropped.", more: (count) => `… ${count.toLocaleString("en")} more characters`,
    cli: {
      show: "Show CLI command", title: "CLI command", runs: "The portal shows the same as this command.", command: "The command",
      copy: "Copy", copied: "Copied", selected: "Selected", close: "Close",
    },
  },
  "pt-BR": {
    title: (name) => `Logs de ${name}`, lines: "O que ele imprime", follow: "Seguir", close: "Fechar", again: "Ler de novo", signin: "Entrar de novo",
    reading: "Lendo o log…", printing: "O log está correndo.", quiet: "Nada impresso ainda.", silent: "Não imprimiu nada.", ended: "O log terminou.", cut: "A conexão caiu.",
    ask: "Peça acesso a um administrador.", dropped: "As linhas mais antigas saíram.", more: (count) => `… mais ${count.toLocaleString("pt-BR")} caracteres`,
    cli: {
      show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal mostra o mesmo que este comando.", command: "O comando",
      copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar",
    },
  },
};
export const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

// What the page keeps: this many lines, of this many characters in all, each cut at LINE_MOST.
export const LINES_MOST = 2000;
export const CHARS_MOST = 500_000;
export const LINE_MOST = 4000;
const WHY_MOST = 600;
const NAME_MOST = 200;

const FAILURE = "\u0015";
// The failure's own line is JSON, so it is read whole up to here.
const FAILURE_MOST = 65_536;

// ---- From bytes to lines.

// A terminal's codes (colours, titles, links), a code cut in half included, then what cli/src/nereus/output.py's plain
// removes: controls but the tab, what reorders or hides text, and half of a surrogate pair.
const CODES = /\u001b\][^\u0007\u001b]*(?:\u0007|\u001b\\)?|(?:\u001b\[|\u009b)[0-?]*[ -/]*[@-~]?|\u001b[ -/]*[0-~]?/g;
const UNSEEN = /[\u0000-\u0008\u000a-\u001f\u007f-\u009f\u00ad\u061c\u180e\u200b\u200e\u200f\u2028-\u202e\u2060-\u2064\u2066-\u206f\ufeff\ufff9-\ufffb\u{d800}-\u{dfff}\u{e0001}\u{e0020}-\u{e007f}]/gu;
export const shownOf = (text) => text.replace(CODES, "").replace(UNSEEN, "");

// A text cut at most characters, never through the middle of one.
function cutAt(text, most) {
  const last = text.charCodeAt(most - 1);
  return text.length > most ? text.slice(0, last >= 0xd800 && last <= 0xdbff ? most - 1 : most) : text;
}

// Text in pieces to lines, { text, more }: more is how many characters of a long line are left out. Only the part a line
// shows is held while it comes, so one with no end costs no more than any other. A failure's line is { failed }.
export function splitter() {
  let line = "";
  let left = 0;
  const add = (piece) => {
    const most = (line || piece).startsWith(FAILURE) ? FAILURE_MOST : LINE_MOST;
    const taken = left ? "" : cutAt(piece, Math.max(0, most - line.length));
    line += taken;
    left += piece.length - taken.length;
  };
  const cut = () => {
    const found = line.startsWith(FAILURE) ? { failed: line.slice(FAILURE.length) } : { text: shownOf(line), more: left };
    line = "";
    left = 0;
    return found;
  };
  return {
    held: () => line.length,
    take(text) {
      const pieces = text.split("\n");
      const last = pieces.pop();
      const found = pieces.map((piece) => {
        add(piece);
        return cut();
      });
      add(last);
      return found;
    },
    // The line the stream ended in the middle of, when there is one.
    end: () => (line ? [cut()] : []),
  };
}

// The lines kept, the oldest dropped first; dropped counts them, so it is also the place in the log of the first one kept.
export function keeper() {
  const kept = { lines: [], dropped: 0 };
  let chars = 0;
  kept.add = (line) => {
    kept.lines.push(line);
    chars += line.text.length;
    while (kept.lines.length > LINES_MOST || chars > CHARS_MOST) {
      chars -= kept.lines.shift().text.length;
      kept.dropped += 1;
    }
  };
  return kept;
}

function failureOf(said) {
  let found = null;
  try {
    found = JSON.parse(said);
  } catch {
    found = null;
  }
  const at = (key) => (found && typeof found === "object" && typeof found[key] === "string" ? found[key] : "");
  return { ok: false, code: at("code"), message: at("message") || null };
}

// How long the lines of a fast log are taken in one go before the page gets its turn: a click, a scroll, a drawing. The
// stream waits meanwhile, and so does the API.
const TURN_MS = 12;

// Reads a log to its end: opened() once the API answers, line({ text, more }) for each one. Resolves with how it ended,
// { state }: "ended", "cut", "stopped" (the signal) or "refused", with its done as onboard.js's outcome. It never rejects.
export async function readLines(read, { signal, opened, line }) {
  let response;
  try {
    response = await read(signal);
  } catch {
    return signal.aborted ? { state: "stopped" } : { state: "refused", done: { ok: false, message: null } };
  }
  const stream = response.body;
  if (signal.aborted) {
    if (stream) {
      stream.cancel().catch(() => {});
    }
    return { state: "stopped" };
  }
  if (!response.ok || !stream) {
    return { state: "refused", done: await outcome(response) };
  }
  const reader = stream.getReader();
  const leave = () => reader.cancel().catch(() => {});
  signal.addEventListener("abort", leave);
  const letters = new TextDecoder();
  const split = splitter();
  let failed = null;
  const give = (found) => {
    for (const each of found) {
      if (each.failed === undefined) {
        line(each);
      } else {
        failed = failureOf(each.failed);
      }
    }
  };
  let state = "ended";
  opened();
  try {
    let since = performance.now();
    while (!failed) {
      const { done, value } = await reader.read();
      if (signal.aborted) {
        break;
      }
      if (done) {
        give([...split.take(letters.decode()), ...split.end()]);
        break;
      }
      give(split.take(letters.decode(value, { stream: true })));
      if (performance.now() - since > TURN_MS) {
        await new Promise((turn) => { setTimeout(turn, 0); });
        since = performance.now();
      }
    }
  } catch {
    state = "cut";
    if (!signal.aborted) {
      give(split.end());
    }
  }
  signal.removeEventListener("abort", leave);
  if (signal.aborted) {
    return { state: "stopped" };
  }
  if (failed) {
    leave();
    return { state: "refused", done: failed };
  }
  return { state };
}

// Where the API's words, or the cluster's in them, name a namespace: a Secret's (nereus.environment_access), a
// ServiceAccount's, and "in the namespace". Only these forms, so what a person named is never taken for one.
const NAMESPACED = /(\bSecret |\bfor its kubeconfig, not )[\w.-]+\/|(\bsystem:serviceaccount:)[\w.-]+:| in (?:the )?namespace "[\w.-]+"|(\bnamespaces?) "[\w.-]+"/g;

// A refusal: why, the API's words but for the CLI's next steps under them and for a Kubernetes namespace, which no screen
// shows; and next, what can help: "again", "signin", "ask" (another person's right) or "" (what is gone).
export function refusalOf(done, lang) {
  const said = shownOf(whyOf(done, lang).slice(0, LINE_MOST).split(/\s*\n\s*\n/)[0].replace(/\s+/g, " "))
    .replace(NAMESPACED, "$1$2$3").trim();
  const why = said.length > WHY_MOST ? `${cutAt(said, WHY_MOST)}…` : said;
  const next = nextOf(done);
  // A 409 here is a moment, not a mistake: it has not started, or is not ready.
  return { why, next: next !== "change" ? next : done.status === 404 ? "" : "again" };
}

// ---- The sheet.

// How often a running log is drawn, but never sooner than twice what the last drawing took, so a log of long lines leaves
// the page most of its time; and how long a log is silent before the sheet says it printed nothing.
const DRAW_MS = 100;
const QUIET_MS = 600;

// The inside of the sheet: { node, start, stop, focus }. signin(), when given, signs the person in again.
export function logsView(doc, { read, command = "", lang = doc.documentElement.lang, signin = null }) {
  const words = wordsOf(lang);
  const h = (tag, name, text = "") => {
    const node = doc.createElement(tag);
    node.className = name;
    node.textContent = text;
    return node;
  };
  const press = (name, text, act) => {
    const node = h("button", name, text);
    node.type = "button";
    node.addEventListener("click", act);
    return node;
  };

  const node = h("div", "nk-logs");
  const lines = h("div", "nk-logs-lines");
  lines.tabIndex = 0;
  // A log, but never read aloud line by line: the state beside it is what a screen reader hears.
  lines.setAttribute("role", "log");
  lines.setAttribute("aria-live", "off");
  lines.setAttribute("aria-label", words.lines);
  const note = h("p", "nk-logs-note", words.dropped);
  note.hidden = true;
  const text = doc.createElement("pre");
  lines.append(note, text);

  // ---- The place in the log. While it follows, the last line stays in view; else what the person reads stays where it is,
  // whatever comes under it or goes over it.
  let follows = true;
  let last = 0;
  const follow = press("nk-chip", words.follow, () => {
    follows = !follows;
    settle();
  });
  follow.dataset.act = "follow";
  function settle() {
    follow.setAttribute("aria-pressed", String(follows));
    if (follows) {
      lines.scrollTop = lines.scrollHeight;
    }
    last = lines.scrollTop;
  }
  function moved() {
    const top = lines.scrollTop;
    const low = lines.scrollHeight - top - lines.clientHeight <= 2;
    if (top !== last && low === top > last) {
      follows = low;
    }
    last = top;
    follow.setAttribute("aria-pressed", String(follows));
  }
  lines.addEventListener("scroll", moved);
  lines.addEventListener("wheel", (event) => {
    if (event.deltaY < 0 && lines.scrollTop > 0) {
      follows = false;
      follow.setAttribute("aria-pressed", "false");
    }
  }, { passive: true });
  // The first line in view, found by halves: each one's place is asked of the page.
  function firstInView() {
    const [all, top] = [text.children, lines.getBoundingClientRect().top];
    let [from, to] = [0, all.length];
    while (from < to) {
      const half = (from + to) >> 1;
      if (all[half].getBoundingClientRect().bottom > top) {
        to = half;
      } else {
        from = half + 1;
      }
    }
    return all[from] || null;
  }
  function keepPlace(change) {
    // A scroll whose event did not come yet counts: the person already left the end.
    moved();
    const mark = follows ? null : firstInView();
    const was = mark ? mark.getBoundingClientRect().top : 0;
    change();
    if (mark) {
      lines.scrollTop = mark.isConnected ? lines.scrollTop + mark.getBoundingClientRect().top - was : 0;
    }
    settle();
  }

  // ---- The lines.
  let kept = keeper();
  // The places in the log of the first line drawn and of the next one to draw.
  let [from, upTo] = [0, 0];
  let [drawing, waiting] = [null, null];
  let took = 0;
  const lineOf = ({ text: said, more }) => {
    const row = h("span", "nk-logs-line", said);
    if (more) {
      row.append(h("span", "nk-logs-more", words.more(more)));
    }
    return row;
  };
  function draw() {
    clearTimeout(drawing);
    drawing = null;
    const began = performance.now();
    keepPlace(() => {
      const gone = Math.min(kept.dropped, upTo) - from;
      if (gone >= text.children.length) {
        text.replaceChildren();
      } else {
        for (let at = 0; at < gone; at += 1) {
          text.firstChild.remove();
        }
      }
      from = Math.max(from, kept.dropped);
      text.append(...kept.lines.slice(Math.max(upTo, from) - kept.dropped).map(lineOf));
      upTo = kept.dropped + kept.lines.length;
      note.hidden = !kept.dropped;
      node.toggleAttribute("data-empty", !kept.lines.length);
    });
    took = performance.now() - began;
  }
  function clear() {
    kept = keeper();
    [from, upTo] = [0, 0];
    text.replaceChildren();
  }

  // ---- What it says of itself: one line, in place of the lines while there are none and under them after.
  const state = h("div", "nk-logs-state");
  const said = h("p", "nk-logs-said");
  said.setAttribute("role", "status");
  let act = null;
  const again = press("nk-button", "", () => act());
  again.dataset.variant = "outlined";
  again.hidden = true;
  state.append(said, again);
  function say(name, sentence, next = "") {
    node.dataset.state = name;
    if (said.textContent !== sentence) {
      said.textContent = sentence;
    }
    act = next === "again" ? start : next === "signin" ? signin : null;
    const held = (node.getRootNode().activeElement || null) === again;
    again.hidden = !act;
    again.dataset.act = next;
    again.textContent = act ? words[next] : "";
    // The button pressed goes away with what it answered: the focus stays in the sheet.
    if (held && !act) {
      lines.focus();
    }
  }

  // ---- The read.
  let stopping = null;
  function stop() {
    if (stopping) {
      stopping.abort();
      stopping = null;
    }
    clearTimeout(waiting);
    clearTimeout(drawing);
    drawing = null;
  }
  async function start() {
    stop();
    const mine = new AbortController();
    stopping = mine;
    follows = true;
    settle();
    // What was read before stays until the API answers with a line, or with none for a while.
    let first = true;
    const begin = () => {
      if (first) {
        first = false;
        clearTimeout(waiting);
        clear();
      }
    };
    say("reading", words.reading);
    const end = await readLines(read, {
      signal: mine.signal,
      opened: () => {
        waiting = setTimeout(() => {
          // The API answered, so what was read before is no longer the log.
          if (first) {
            clear();
            draw();
            say("quiet", words.quiet);
          }
        }, QUIET_MS);
      },
      line: (each) => {
        if (first) {
          begin();
          say("printing", words.printing);
        }
        kept.add(each);
        drawing ??= setTimeout(draw, Math.max(DRAW_MS, 2 * took));
      },
    });
    if (end.state === "stopped" || mine.signal.aborted) {
      return;
    }
    stopping = null;
    clearTimeout(waiting);
    if (end.state === "ended") {
      begin();
    }
    draw();
    if (end.state === "refused") {
      const { why, next } = refusalOf(end.done, lang);
      say("refused", next === "ask" ? `${why.replace(/[.\s]*$/, ".")} ${words.ask}` : why, next);
    } else {
      say(end.state, end.state === "cut" ? words.cut : kept.lines.length ? words.ended : words.silent, "again");
    }
  }

  const bar = h("div", "nk-logs-bar");
  bar.append(follow, termTools(doc, { target: lines, lang, wrap: true, change: keepPlace }));
  if (command) {
    // The kit's modal knows a read by get and list alone, so words.cli.runs says that this command shows.
    bar.append(commandButton(doc, command, { compact: true, words: words.cli }));
  }
  const box = h("div", "nk-logs-box");
  box.append(lines, state);
  node.append(bar, box);
  node.toggleAttribute("data-empty", true);
  // A phone on its side, a line of state that comes: the last line stays in view.
  const sized = new doc.defaultView.ResizeObserver(() => follows && settle());
  sized.observe(lines);
  return {
    node,
    start,
    stop: () => {
      stop();
      sized.disconnect();
    },
    focus: lines,
  };
}

// The sheet, opened from anchor; closing it, however it closes, ends the read. Resolves once it closes.
export function logsSheet(anchor, { name, ...given }) {
  const doc = anchor.ownerDocument;
  const view = logsView(doc, given);
  const words = wordsOf(given.lang === undefined ? doc.documentElement.lang : given.lang);
  const shown = modal(anchor, (box, close) => {
    const title = words.title(shownOf(String(name)).slice(0, NAME_MOST));
    box.className = "nk-sheet nk-logs-sheet";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", title);
    const head = doc.createElement("header");
    head.className = "nk-sheet-head";
    const heading = doc.createElement("h2");
    heading.className = "nk-sheet-title";
    heading.textContent = title;
    const shut = doc.createElement("button");
    shut.type = "button";
    shut.className = "nk-icon-action";
    shut.dataset.act = "close";
    shut.setAttribute("aria-label", words.close);
    shut.title = words.close;
    shut.append(icon(doc, "close"));
    shut.addEventListener("click", () => close(false));
    head.append(heading, shut);
    box.append(head, view.node);
    return view.focus;
  });
  view.start();
  return shown.finally(view.stop);
}
