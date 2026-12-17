// The public follow page (#1697, #1760, ADR 0028, spec 0012): /p/<code>, no login, no app.js. It shows the Session's deck as
// the deck engine renders it (docs/presentations/render-outline): mount() reads the page at /v1/presentations/follow/<code>/deck,
// puts its body in this page in the engine's follow mode (data-mode="follow": the controls that change the step are hidden,
// A−/A+, the theme, the language and the animations stay, per device) and loads the engine's own /deck.js. Then start()
// opens one same-origin EventSource at /v1/presentations/follow/<code> (the entrance sends /v1 straight to the API, never
// through the portal's forward) and moves the engine to the step each event names (a `nereus-goto` event): the next step
// animates as the speaker's press did, any other is reached at once. The step comes only from the server.
//
// Under the portal's CSP (default-src 'self'): the deck's page has no inline script or style (the renderer's --split) and
// its scripts are dropped but its words (JSON); every text of this file reaches the page through textContent and every
// change of look through a class on <body> (projector, reconnecting), never a style attribute. A burst of events moves the
// engine once, to the last one (requestAnimationFrame). The API's heartbeat is a named event (`hb`, every 15 s), since an
// EventSource hides comments: it resets the watchdog, and after WATCHDOG_MS with no event at all the stream is opened again;
// the server's first event is the state. ?projector adds a full-screen button (from its click, as browsers ask).
//
// The questions' turn on the speaker's action (#1876; before it, the talk's clock of #1709): a state carries
// `questions_open`, set when the speaker reaches the deck's last step or opens them from the drive screen, so the page
// turns to the questions then (a `questions` class on <body> and the #questions mark), whatever the talk's time says, and
// back when the Session ends. With a questions' time the mark counts it down from the opening, with the API's time (`now`)
// against the device's, as a reference only: at zero it says the word alone and closes nothing.
//
// The device's anonymous id (#1714): a random UUID made on the first visit and kept in localStorage (DEVICE_KEY; every read
// and write in a try/catch, and with no storage it lives in memory for the page), so a returning device keeps it and a
// cleared one gets a new one. No login. An EventSource cannot set a header, so the stream gets it in a cookie (DEVICE_COOKIE)
// written before each open, on the follow routes' path only and SameSite=Strict: never in a URL, so never in an access
// log, the history or a Referer, and no other route receives it. The API counts the followers by it; it is never shown.
//
// The question (#1716): at the questions' turn a phone shows a short text box (#ask, never on the projector); a question
// is posted with the device's id to /v1/presentations/follow/<code>/questions, trimmed, at most MAX_QUESTION characters
// (counted as the API counts them, by code point), and the box says what happened: sent, too many (the wait the API
// gives), closed, or not sent. The speaker's phone lists it; no follower ever sees another's question.
//
// The feedback (#1717): once the speaker asks the room to rate (the state carries `rating_open`, #1876) or the Session has
// ended (`ended`, the moment the speaker presses End), a phone shows five ratings (#rate, big buttons)
// and an optional comment, posted with the device's id to /v1/presentations/follow/<code>/feedback. The device may answer
// again: its answer replaces the first, and the box says so.
//
// Question slides (#1722): a state's `poll` is the poll the speaker opened from the drive screen ({name, kind, opened,
// closes, closed, answers, result}). The speaker closes it (#1917): `closes` is only the reference of its seconds, and the
// poll is open until `closed`. drawPoll() fills the slide's `.poll[data-poll=<name>]` the renderer left for it: the clock
// (counting down to the reference, then the word Open: a follower never sees a negative clock; the speaker's stage counts
// the time over instead, +00:12) and the count, then once closed each option's bar (its width in steps of 5% as data-w, drawn by the engine's CSS, never a
// style) and its votes; the projector, the phones and the speaker's stage draw it the same way. While it is open a phone
// (never the projector) may tap an option on the slide (choice, scale) or write a few words (#poll, for a text poll),
// posted with the device's id to /v1/presentations/follow/<code>/polls/<name>/answers; a second answer replaces the first
// while the poll is open. A text answer never reaches another follower: the state carries only the count.
//
// The QR code on demand (#1859): a state with `sharing` true (the speaker's Show on the projector) puts the `qr-asked`
// class on <body>, from which follow-qr.js shows the projector's QR card on any slide. A reference's QR code on demand
// (#1875): a state with `shared`, the http(s) URL of a reference the speaker shows to the room, puts the `ref-asked` class
// on <body> and the URL in its `data-ref`, from which follow-qr.js draws that reference's card instead.
//
// The room's pace thermometer (#1723): while a state has `thermometer` true and the Session has not ended, a phone (never
// the projector) shows Too slow and Too fast (#thermometer) above the engine's bar; a tap posts {device, vote} to
// /v1/presentations/follow/<code>/pace and marks the tapped button until the tap fades (`fades` in the answer, on the
// API's clock), a new tap replacing the old one. The counts are the speaker's: a follower sees only its own tap.
// The room's word cloud (#2790, from the state of #2788): a state's `cloud` is {published: false, removed: 0} until the speaker
// publishes the comments' and questions' cloud, then {published: true, removed, words: [{word, count}]}, curated; the room
// is never told which words were removed, only how many, and a word removed later is missing from the next state. While it
// is published a phone shows the cloud (#cloud, words sized w1..w5 by their count against the biggest, biggest first) and
// "N words were removed by the speaker" below it, and a small cloud icon (#cloud-open, named Word cloud) that opens it
// again after Done, next to the rating's folded line; the projector shows it as a full-screen layer over the slide
// (the `cloud-asked` class on <body>, follow.css), with the QR code and the follow link at its bottom (follow-qr.js). While
// unpublished nothing of it shows, and nothing changes on the page.
// Every dependency is passed in, so tests run start() in node (controllers/nereus-portal/test_follow.mjs) and the whole page
// in headless Chromium (docs/presentations/tests/test_follow_browser.py).

export const WATCHDOG_MS = 35000;
// A stream the server closed (an unknown code is 404), or a deck that did not load, is asked again after this, never at once.
export const RETRY_MS = 5000;
// ...plus a random 0 to JITTER_MS, so a room that reloaded together does not come back together (#1762); a deck fetch the server
// told to wait (Retry-After) waits at least that long.
export const JITTER_MS = 2000;
export const DEVICE_KEY = "nereus-device";
export const DEVICE_COOKIE = "nereus_device";
// About 400 days, the longest a browser keeps a cookie: localStorage is what keeps the id, the cookie only carries it.
const DEVICE_AGE = 34560000;
const DEVICE = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const CODE = /^\/p\/([23456789ABCDEFGHJKMNPQRSTUVWXYZ]{4})$/;
const STREAM = "/v1/presentations/follow/";
const ENGINE = "/deck.js";
const CLOSED = 2;
export const MAX_QUESTION = 280;
export const MAX_COMMENT = 280;
const TICK_MS = 1000;
const TEXT = {
  en: {
    reconnecting: "Reconnecting…", unknown: "This address is not a presentation code.", loading: "Loading the presentation…", questions: "Questions",
    label: "Your question", placeholder: "Ask the speaker…", send: "Send", sending: "Sending…", sent: "Sent. The speaker sees it now.",
    empty: "Write a question first.", long: (n) => `At most ${n} characters.`, wait: (s) => `Too many questions: try again in ${s} s.`,
    reloads: (s) => `Too many reloads: back in ${s} s.`,
    closed: "The questions are closed.", failed: "Not sent: try again.",
    rate: "How was the talk?", comment: "A short comment (optional)", rating: (n) => `${n} of 5`, choose: "Choose a rating from 1 to 5 first.",
    thanks: "Thanks! You may change your answer.", updated: "Your answer was updated.", early: "The feedback opens when the talk ends.",
    rated: (s) => `Too many answers: try again in ${s} s.`,
    answers: (n) => `${n} answer${n === 1 ? "" : "s"}`, average: (value) => `average ${value.toFixed(1)}`, pollClosed: "Closed", pollOpen: "Open",
    pollTap: "Tap an option on the slide. You may change it while the question is open.", pollLabel: "Your answer", pollPlaceholder: "A few words…",
    pollSent: "Answer sent. You may change it while the question is open.", pollLate: "The question is closed.",
    pace: "Pace", tooSlow: "Too slow", tooFast: "Too fast",
    done: "Done", again: "Thanks for your rating. Tap to change it.", later: "Rate the talk: tap to open.",
    cloud: "Word cloud", removed: (n) => (n === 0 ? "" : n === 1 ? "1 word was removed by the speaker" : `${n} words were removed by the speaker`),
  },
  pt: {
    reconnecting: "Reconectando…", unknown: "Este endereço não é o código de uma apresentação.", loading: "Carregando a apresentação…", questions: "Perguntas",
    label: "Sua pergunta", placeholder: "Pergunte a quem apresenta…", send: "Enviar", sending: "Enviando…", sent: "Enviada. Quem apresenta já vê.",
    empty: "Escreva uma pergunta antes.", long: (n) => `No máximo ${n} caracteres.`, wait: (s) => `Muitas perguntas: tente de novo em ${s} s.`,
    reloads: (s) => `Muitas recargas: volta em ${s} s.`,
    closed: "As perguntas foram encerradas.", failed: "Não enviada: tente de novo.",
    rate: "Como foi a palestra?", comment: "Um comentário curto (opcional)", rating: (n) => `${n} de 5`, choose: "Escolha uma nota de 1 a 5 antes.",
    thanks: "Obrigado! Você pode mudar sua resposta.", updated: "Sua resposta foi atualizada.", early: "A avaliação abre quando a palestra termina.",
    rated: (s) => `Muitas respostas: tente de novo em ${s} s.`,
    answers: (n) => `${n} resposta${n === 1 ? "" : "s"}`, average: (value) => `média ${value.toFixed(1).replace(".", ",")}`, pollClosed: "Encerrada", pollOpen: "Aberta",
    pollTap: "Toque numa opção do slide. Dá para mudar enquanto a pergunta estiver aberta.", pollLabel: "Sua resposta", pollPlaceholder: "Poucas palavras…",
    pollSent: "Resposta enviada. Dá para mudar enquanto a pergunta estiver aberta.", pollLate: "A pergunta está encerrada.",
    pace: "Ritmo", tooSlow: "Muito lento", tooFast: "Muito rápido",
    done: "Pronto", again: "Obrigado pela avaliação. Toque para mudar.", later: "Avalie a palestra: toque para abrir.",
    cloud: "Nuvem de palavras", removed: (n) => (n === 0 ? "" : n === 1 ? "1 palavra foi removida por quem apresenta" : `${n} palavras foram removidas por quem apresenta`),
  },
};

export const MAX_ANSWER = 280;
const POLL_NAME = /^[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?$/;
const POLL_KINDS = ["choice", "scale", "text"];

export const codeOf = (pathname) => (CODE.exec(String(pathname)) || [])[1] ?? null;

export const wordsOf = (language) => TEXT[String(language || "en").toLowerCase().startsWith("pt") ? "pt" : "en"];

// The page's own words (#1906) in the deck's language: the root's data-lang, which the engine sets and the reader's
// EN | PT switch changes, else the browser's. `words` is one object refilled in place at each switch, so a part reads the
// language on screen whenever it speaks; `heard(redraw)` runs redraw after a switch, for the words already on the page.
export function tongueOf(env) {
  const root = env.document.documentElement;
  const words = {};
  const redraws = [];
  const fill = () => Object.assign(words, wordsOf((root && root.dataset && root.dataset.lang) || env.language));
  fill();
  if (env.MutationObserver && root) {
    new env.MutationObserver(() => {
      fill();
      redraws.forEach((redraw) => redraw());
    }).observe(root, { attributes: true, attributeFilter: ["data-lang"] });
  }
  return { words, heard: (redraw) => redraws.push(redraw) };
}

// A status line that keeps what it says (a word's key and its arguments), so a switch says it again in the new language.
function teller(out, words) {
  let said = null;
  const tell = (key, ...args) => {
    said = key ? { key, args } : null;
    if (out) {
      out.textContent = key ? (typeof words[key] === "function" ? words[key](...args) : words[key]) : "";
    }
  };
  tell.again = () => said && tell(said.key, ...said.args);
  tell.said = () => (said ? said.key : null);
  return tell;
}

// The bottom sheets (#1907): one at a time, never two over each other. The poll's box first (it goes when the speaker closes it),
// then the rating, the question box, and last the rating folded to its thanks. The pace buttons sit above the engine's
// bar, where an open sheet would cover them: they step aside while one is open, and stay beside the folded thanks.
function stacker(document, paced) {
  const node = (id) => document.getElementById(id);
  const wanted = { poll: false, rate: false, ask: false };
  const steps = [];
  let pace = false;
  const draw = () => {
    const rate = node("rate");
    const folded = Boolean(rate) && rate.classList.contains("folded");
    const open = wanted.poll ? "poll" : wanted.rate && !folded ? "rate" : wanted.ask ? "ask" : wanted.rate ? "rate" : null;
    for (const name of ["poll", "rate", "ask"]) {
      if (node(name)) {
        node(name).hidden = open !== name;
      }
    }
    paced(pace && (open === null || (open === "rate" && folded)));
    // The cloud icon (#2790) steps aside while a sheet is open, and sits on the folded line's row when that is all there is.
    document.body.classList.toggle("sheet-open", open !== null && !(open === "rate" && folded));
    document.body.classList.toggle("sheet-folded", open === "rate" && folded);
  };
  return {
    want: (name, on) => {
      wanted[name] = on;
      draw();
    },
    pace: (on) => {
      pace = on;
      draw();
    },
    // The speaker moved to another step (#1912): each sheet that listens decides what to do.
    stepped: (listener) => steps.push(listener),
    moved: () => steps.forEach((listener) => listener()),
    draw,
  };
}

const whole = (value) => Number.isInteger(value) && value >= 0;

// The step of an event, checked: a state outside its deck is dropped.
function checked(data) {
  let found;
  try {
    found = JSON.parse(data);
  } catch {
    return null;
  }
  if (!found || typeof found !== "object" || !whole(found.step) || !whole(found.steps) || found.steps < 1 || found.step >= found.steps) {
    return null;
  }
  return { step: found.step, steps: found.steps };
}

// The questions' turn of a state, checked (#1876): {opened, questions, skew} in milliseconds (questions null with no
// questions' time; skew: the API's time against the device's), or null before the questions open and once ended.
function turnOf(data, now) {
  let found;
  try {
    found = JSON.parse(data);
  } catch {
    return null;
  }
  const opened = Date.parse(found && typeof found.questions_open === "string" ? found.questions_open : "");
  // An ended Session (#1710) closes the questions (#1876, owner): the mark and the box go away.
  if (!Number.isFinite(opened) || typeof found.ended === "string") {
    return null;
  }
  const questions = Number.isInteger(found.questions) && found.questions > 0 ? found.questions * 1000 : null;
  const said = Date.parse(typeof found.now === "string" ? found.now : "");
  return { opened, questions, skew: Number.isFinite(said) ? said - now : 0 };
}

// The poll of a state (#1722), checked: {name, kind, closes (ms, the reference), closed (ms, or null while open, #1917),
// answers, result ({counts, average} or null)}, or null.
export function pollOf(found) {
  const poll = found && typeof found === "object" ? found.poll : null;
  if (!poll || typeof poll !== "object" || !POLL_NAME.test(String(poll.name)) || !POLL_KINDS.includes(poll.kind) || !whole(poll.answers)) {
    return null;
  }
  const closes = Date.parse(typeof poll.closes === "string" ? poll.closes : "");
  if (!Number.isFinite(closes)) {
    return null;
  }
  const given = poll.result;
  const counts = given && Array.isArray(given.counts) && given.counts.every(whole) ? given.counts : null;
  const average = given && typeof given.average === "number" && Number.isFinite(given.average) ? given.average : null;
  const closed = Date.parse(typeof poll.closed === "string" ? poll.closed : "");
  return { name: poll.name, kind: poll.kind, closes, closed: Number.isFinite(closed) ? closed : null, answers: poll.answers, result: counts ? { counts, average } : null };
}

// Whether a checked poll is closed (#1917): by the speaker (`closed`), or, from an API before it, with its result in.
export function pollClosed(poll) {
  return Boolean(poll) && (poll.closed != null || poll.result !== null);
}

// A poll drawn on its slide (#1722): `left` the milliseconds to its reference (its seconds), which closes nothing (#1917):
// past it a follower reads Open, the speaker's stage (`over`) the time over, highlighted. The same drawing on the
// projector, a phone and the speaker's stage; a slide that is not on screen keeps it for when the speaker goes back.
export function drawPoll(document, poll, left, words, over = false) {
  if (!poll || !POLL_NAME.test(poll.name)) {
    return [];
  }
  const closed = pollClosed(poll);
  const past = !closed && !(left > 0);
  const places = [...document.querySelectorAll(`.poll[data-poll="${poll.name}"]`)];
  for (const place of places) {
    place.classList.toggle("poll-open", !closed);
    place.classList.toggle("poll-closed", closed);
    const live = place.querySelector("[data-poll-live]");
    if (live) {
      live.hidden = false;
    }
    const clockOut = place.querySelector("[data-poll-clock]");
    if (clockOut) {
      clockOut.textContent = closed ? words.pollClosed : !past ? clock(left) : over ? `+${clock(-left)}` : words.pollOpen;
      clockOut.classList.toggle("poll-over", past && over);
    }
    const count = place.querySelector("[data-poll-count]");
    if (count) {
      const average = poll.result && poll.result.average !== null ? ` · ${words.average(poll.result.average)}` : "";
      count.textContent = `${words.answers(poll.answers)}${average}`;
    }
    const counts = poll.result ? poll.result.counts : null;
    const most = counts ? Math.max(1, ...counts) : 1;
    for (const list of place.querySelectorAll(".po")) {
      [...list.querySelectorAll("li[data-option]")].forEach((option, index) => {
        const votes = counts && Number.isInteger(counts[index]) ? counts[index] : null;
        const bar = option.querySelector("[data-poll-bar]");
        if (bar) {
          bar.dataset.w = votes === null ? "0" : String(Math.round((votes / most) * 20) * 5);
        }
        const out = option.querySelector("[data-poll-votes]");
        if (out) {
          out.textContent = votes === null ? "" : String(votes);
        }
      });
    }
  }
  return places;
}

// A phone's answers (#1722): a tap on an option of the poll open on the slide, or the text box for a text poll; each
// posted at once with the device's id. Returns the function that draws a state's poll.
function poller(env, code, device, tongue, sheet, projecting) {
  const { document } = env;
  const { words } = tongue;
  const node = (id) => document.getElementById(id);
  const form = node("poll");
  const text = node("poll-text");
  const send = node("poll-send");
  const status = node("poll-status");
  const count = node("poll-count");
  const say = teller(status, words);
  const chosen = {};
  let current = null;
  let open = false;
  const answering = !projecting && Boolean(device);
  const labelled = () => {
    node("poll-label").textContent = words.pollLabel;
    text.placeholder = words.pollPlaceholder;
    send.textContent = words.send;
    say.again();
  };
  if (form) {
    labelled();
    tongue.heard(labelled);
    for (const type of ["keydown", "click", "touchstart", "touchend"]) {
      form.addEventListener(type, (event) => event.stopPropagation());
    }
  }
  const length = () => [...(text ? text.value.trim() : "")].length;
  const counted = () => {
    if (count) {
      count.textContent = `${length()}/${MAX_ANSWER}`;
      count.classList.toggle("over", length() > MAX_ANSWER);
    }
  };
  counted();
  text?.addEventListener("input", counted);
  const post = async (answer) => {
    const poll = current;
    if (!poll || !open) {
      return false;
    }
    say("sending");
    try {
      const response = await env.fetch(`${STREAM}${code}/polls/${poll.name}/answers`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ device, answer }), cache: "no-store",
      });
      if (response.status === 201 || response.status === 200) {
        say("pollSent");
        return true;
      }
      if (response.status === 429) {
        const wait = Number.parseInt(response.headers.get("Retry-After"), 10);
        say("rated", Number.isInteger(wait) && wait > 0 ? wait : 2);
      } else if (response.status === 409) {
        say("pollLate");
      } else {
        say("failed");
      }
    } catch {
      say("failed");
    }
    return false;
  };
  const marked = () => {
    for (const option of document.querySelectorAll(".poll li[data-option]")) {
      const name = option.closest(".poll")?.dataset.poll;
      const on = name in chosen && String(chosen[name]) === option.dataset.option;
      option.classList.toggle("chosen", on);
      option.ariaPressed = on ? "true" : "false";
    }
  };
  const tapped = (event) => {
    const option = event.target && event.target.closest ? event.target.closest(".poll.poll-answering li[data-option]") : null;
    if (!option || (event.type === "keydown" && event.key !== "Enter" && event.key !== " ")) {
      return;
    }
    event.stopPropagation();
    event.preventDefault();
    const name = option.closest(".poll").dataset.poll;
    const value = Number.parseInt(option.dataset.option, 10);
    if (!current || current.name !== name || !Number.isInteger(value)) {
      return;
    }
    chosen[name] = value;
    marked();
    post(value);
  };
  if (answering) {
    document.addEventListener("click", tapped, true);
    document.addEventListener("keydown", tapped, true);
    form?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const answer = text.value.trim();
      if (!answer) {
        say("empty");
        return;
      }
      if (length() > MAX_ANSWER) {
        say("long", MAX_ANSWER);
        return;
      }
      send.disabled = true;
      if (await post(answer)) {
        chosen[current.name] = answer;
      }
      send.disabled = false;
    });
  }
  return (poll, left) => {
    const changed = !current || !poll || current.name !== poll.name;
    current = poll;
    open = Boolean(poll) && !pollClosed(poll);
    const places = drawPoll(document, poll, left, words);
    for (const place of document.querySelectorAll(".poll")) {
      const on = answering && open && places.includes(place) && poll.kind !== "text";
      place.classList.toggle("poll-answering", on);
      for (const option of place.querySelectorAll("li[data-option]")) {
        option.tabIndex = on ? 0 : -1;
        option.setAttribute("role", on ? "button" : "listitem");
      }
    }
    marked();
    // The box goes with the poll's slide (#1907): an answer already sent still counts until the speaker closes the poll.
    const seen = places.some((place) => place.closest(".slide.on"));
    sheet.want("poll", Boolean(form) && answering && open && seen);
    if (form) {
      form.classList.toggle("tap", Boolean(poll) && poll.kind !== "text");
      if (changed) {
        say(poll && poll.kind !== "text" ? "pollTap" : null);
      }
      if (!open && poll && say.said() === "pollTap") {
        say(null);
      }
    }
  };
}

// A version 4 UUID: crypto.randomUUID() where the page is a secure context, else made from crypto.getRandomValues().
export function uuid(crypto) {
  if (typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

const fallback = {};

// The device's anonymous id (#1714): the one kept on the device, else a new one, kept when the device lets it; null when
// the page has no way to make one.
export function deviceOf(env) {
  const memory = env.memory || fallback;
  if (memory.id) {
    return memory.id;
  }
  let storage = null;
  try {
    storage = env.storage();
    const kept = storage ? storage.getItem(DEVICE_KEY) : null;
    if (typeof kept === "string" && DEVICE.test(kept)) {
      memory.id = kept;
      return kept;
    }
  } catch {
    storage = null;
  }
  if (typeof env.randomUUID !== "function") {
    return null;
  }
  const made = env.randomUUID();
  memory.id = made;
  try {
    if (storage) {
      storage.setItem(DEVICE_KEY, made);
    }
  } catch {
    // the id stays in memory for this page
  }
  return made;
}

// The cookie that carries the id to the stream: the follow routes' path only, never sent cross-site.
function carry(document, location, device) {
  const secure = location.protocol === "https:" ? "; Secure" : "";
  document.cookie = `${DEVICE_COOKIE}=${device}; path=/v1/presentations/follow/; max-age=${DEVICE_AGE}; SameSite=Strict${secure}`;
}

// Milliseconds as mm:ss, or h:mm:ss from an hour on (the speaker's phone shows the same).
export function clock(ms) {
  const total = Math.max(0, Math.floor(ms / 1000));
  const two = (n) => String(n).padStart(2, "0");
  const hours = Math.floor(total / 3600);
  const rest = `${two(Math.floor((total % 3600) / 60))}:${two(total % 60)}`;
  return hours ? `${hours}:${rest}` : rest;
}

// When to ask again: RETRY_MS (or the seconds the server asked for, when more) and a random 0 to JITTER_MS (#1762).
export function retryIn(env, seconds = 0) {
  const random = env.random || Math.random;
  return Math.max(RETRY_MS, Number.isFinite(seconds) ? seconds * 1000 : 0) + Math.floor(random() * JITTER_MS);
}

// The deck's page in this one: result "ok", "unknown" (no Session has the code), "limited" (429: wait seconds, as the server
// said) or "failed" (ask again later). The device's cookie goes first, so the API counts this reload by its device (#1762).
export async function mount(env) {
  const { fetch } = env;
  const code = codeOf(env.location.pathname);
  const device = env.device || deviceOf(env);
  if (device) {
    carry(env.document, env.location, device);
  }
  let response;
  try {
    response = await fetch(STREAM + code + "/deck", { cache: "no-store" });
  } catch {
    return { result: "failed" };
  }
  if (response.status === 404) {
    return { result: "unknown" };
  }
  if (response.status === 429) {
    const wait = Number.parseInt(response.headers.get("Retry-After"), 10);
    return { result: "limited", wait: Number.isInteger(wait) && wait > 0 ? wait : Math.ceil(RETRY_MS / 1000) };
  }
  if (!response.ok) {
    return { result: "failed" };
  }
  return { result: await adopt(env, await response.text(), "follow") };
}

// A deck's page put in this one, in the engine's mode (follow, or drive for the speaker's Sessions tab, #1761), and the
// engine (/deck.js) loaded: "ok", or "failed" when the engine did not load. Shared by follow.js and present.js.
export function adopt(env, page, mode) {
  const { document, DOMParser } = env;
  const parsed = new DOMParser().parseFromString(page, "text/html");
  const root = document.documentElement;
  for (const name of ["lang", "data-lang", "data-deck"]) {
    const value = parsed.documentElement.getAttribute(name);
    if (value !== null) {
      root.setAttribute(name, value);
    }
  }
  root.dataset.mode = mode;
  document.title = parsed.title || document.title;
  // Only the engine's words (JSON) stay: a script of the page never runs here, the engine is this origin's /deck.js.
  parsed.body.querySelectorAll("script").forEach((script) => {
    if (script.type !== "application/json") {
      script.remove();
    }
  });
  const kept = [...document.body.children];
  document.body.replaceChildren(...[...parsed.body.childNodes].map((node) => document.importNode(node, true)), ...kept);
  return new Promise((resolve) => {
    const engine = document.createElement("script");
    engine.src = ENGINE;
    engine.addEventListener("load", () => resolve("ok"));
    engine.addEventListener("error", () => resolve("failed"));
    document.body.append(engine);
  });
}

// The question box (#1716): its words, its count, and the post of a question with the device's id.
function asker(env, code, device, tongue) {
  const { words } = tongue;
  const node = (id) => env.document.getElementById(id);
  const form = node("ask");
  const text = node("ask-text");
  const send = node("ask-send");
  const status = node("ask-status");
  const count = node("ask-count");
  if (!form || !text || !send) {
    return;
  }
  const tell = teller(status, words);
  const labelled = () => {
    node("ask-label").textContent = words.label;
    text.placeholder = words.placeholder;
    send.textContent = words.send;
    tell.again();
  };
  labelled();
  tongue.heard(labelled);
  const length = () => [...text.value.trim()].length;
  const counted = () => {
    count.textContent = `${length()}/${MAX_QUESTION}`;
    count.classList.toggle("over", length() > MAX_QUESTION);
  };
  counted();
  text.addEventListener("input", counted);
  // The engine listens on the document (M, L, +, − and its swipes): what happens in the box stays in the box.
  for (const type of ["keydown", "click", "touchstart", "touchend"]) {
    form.addEventListener(type, (event) => event.stopPropagation());
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const question = text.value.trim();
    if (!question) {
      tell("empty");
      return;
    }
    if (length() > MAX_QUESTION) {
      tell("long", MAX_QUESTION);
      return;
    }
    send.disabled = true;
    tell("sending");
    try {
      const response = await env.fetch(`${STREAM}${code}/questions`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ device, text: question }), cache: "no-store",
      });
      if (response.status === 201) {
        text.value = "";
        counted();
        tell("sent");
      } else if (response.status === 429) {
        const wait = Number.parseInt(response.headers.get("Retry-After"), 10);
        tell("wait", Number.isInteger(wait) && wait > 0 ? wait : 30);
      } else if (response.status === 409) {
        tell("closed");
      } else {
        tell("failed");
      }
    } catch {
      tell("failed");
    } finally {
      send.disabled = false;
    }
  });
}

// The feedback (#1717): five ratings, a comment and the post of both with the device's id; the device may answer again.
function rater(env, code, device, tongue, sheet) {
  const { words } = tongue;
  const node = (id) => env.document.getElementById(id);
  const form = node("rate");
  const text = node("rate-text");
  const send = node("rate-send");
  const status = node("rate-status");
  const count = node("rate-count");
  if (!form || !text || !send) {
    return;
  }
  const tell = teller(status, words);
  let chosen = null;
  const buttons = [1, 2, 3, 4, 5].map((n) => node(`rate-${n}`));
  const done = node("rate-done");
  const again = node("rate-again");
  let sent = false;
  const labelled = () => {
    node("rate-label").textContent = words.rate;
    done.textContent = words.done;
    again.textContent = sent ? words.again : words.later;
    text.placeholder = words.comment;
    send.textContent = words.send;
    buttons.forEach((button, index) => {
      button.ariaLabel = words.rating(index + 1);
    });
    tell.again();
  };
  labelled();
  tongue.heard(labelled);
  const shown = () => buttons.forEach((button, index) => {
    button.classList.toggle("chosen", chosen === index + 1);
    button.ariaPressed = String(chosen === index + 1);
  });
  buttons.forEach((button, index) => {
    button.textContent = String(index + 1);
    button.addEventListener("click", () => {
      chosen = index + 1;
      shown();
    });
  });
  shown();
  // Once sent, the sheet may fold to a line of thanks (#1907), which opens it again to change the answer.
  const fold = (on) => {
    form.classList.toggle("folded", on);
    again.hidden = !on;
    sheet.draw();
  };
  done.hidden = true;
  again.hidden = true;
  done.addEventListener("click", () => fold(true));
  again.addEventListener("click", () => fold(false));
  // The speaker moving on folds an open rating to its line (#1912), sent or not: the slide shows again, and a tap on the
  // line opens the rating while its turn lasts.
  sheet.stepped(() => {
    if (!form.hidden && !form.classList.contains("folded")) {
      fold(true);
    }
  });
  const length = () => [...text.value.trim()].length;
  const counted = () => {
    count.textContent = `${length()}/${MAX_COMMENT}`;
    count.classList.toggle("over", length() > MAX_COMMENT);
  };
  counted();
  text.addEventListener("input", counted);
  // The engine listens on the document: what happens in the box stays in the box.
  for (const type of ["keydown", "click", "touchstart", "touchend"]) {
    form.addEventListener(type, (event) => event.stopPropagation());
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (chosen === null) {
      tell("choose");
      return;
    }
    if (length() > MAX_COMMENT) {
      tell("long", MAX_COMMENT);
      return;
    }
    send.disabled = true;
    tell("sending");
    try {
      const response = await env.fetch(`${STREAM}${code}/feedback`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ device, rating: chosen, comment: text.value.trim() }), cache: "no-store",
      });
      if (response.status === 201 || response.status === 200) {
        tell(response.status === 201 ? "thanks" : "updated");
        done.hidden = false;
        sent = true;
        again.textContent = words.again;
      } else if (response.status === 429) {
        const wait = Number.parseInt(response.headers.get("Retry-After"), 10);
        tell("rated", Number.isInteger(wait) && wait > 0 ? wait : 10);
      } else if (response.status === 409) {
        tell("early");
      } else {
        tell("failed");
      }
    } catch {
      tell("failed");
    } finally {
      send.disabled = false;
    }
  });
}

// Whether a state shows the pace thermometer's buttons (#1723): the speaker has it on and the Session has not ended.
function thermometerOf(data) {
  try {
    const found = JSON.parse(data);
    return Boolean(found) && found.thermometer === true && typeof found.ended !== "string";
  } catch {
    return false;
  }
}

// The API's time against the device's, from a state's `now` (#1709), in milliseconds; 0 without one.
function skewOf(data, now) {
  try {
    const found = JSON.parse(data);
    const said = Date.parse(found && typeof found.now === "string" ? found.now : "");
    return Number.isFinite(said) ? said - now : 0;
  } catch {
    return 0;
  }
}

// The pace thermometer's two buttons (#1723): a tap posts the vote and marks its button until the tap fades; the answer's
// `fades` is on the API's clock, `skew()` the API's time against the device's. Returns show(on), which shows or hides them.
export function pacer(env, code, device, tongue, skew) {
  const { words } = tongue;
  const { document } = env;
  const box = document.getElementById("thermometer");
  if (!box) {
    return () => {};
  }
  const buttons = { slow: document.getElementById("thermometer-slow"), fast: document.getElementById("thermometer-fast") };
  const labelled = () => {
    box.ariaLabel = words.pace;
    buttons.slow.textContent = words.tooSlow;
    buttons.fast.textContent = words.tooFast;
  };
  labelled();
  tongue.heard(labelled);
  let chosen = null;
  let fading = null;
  const mark = () => {
    for (const [vote, button] of Object.entries(buttons)) {
      button.classList.toggle("chosen", chosen === vote);
      button.ariaPressed = String(chosen === vote);
    }
  };
  for (const [vote, button] of Object.entries(buttons)) {
    button.addEventListener("click", async () => {
      try {
        const response = await env.fetch(`${STREAM}${code}/pace`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ device, vote }), cache: "no-store",
        });
        if (response.status !== 200) {
          return;
        }
        const body = await response.json();
        const fades = Date.parse(body && typeof body.fades === "string" ? body.fades : "");
        if (!body || body.vote !== vote || !Number.isFinite(fades)) {
          return;
        }
        chosen = vote;
        mark();
        env.clearTimeout(fading);
        fading = env.setTimeout(() => {
          chosen = null;
          mark();
        }, Math.max(0, fades - (env.now() + skew())));
      } catch {
        // not kept: the button stays as it was
      }
    });
  }
  // The engine listens on the document: a tap here never moves the slide.
  for (const type of ["keydown", "click", "touchstart", "touchend"]) {
    box.addEventListener(type, (event) => event.stopPropagation());
  }
  mark();
  // `pacing` on <body> while they show (#2770): follow.css ends the slide's stage above their row.
  return (on) => {
    box.hidden = !on;
    document.body.classList.toggle("pacing", on);
  };
}

// The word cloud a state carries (#2790), or null while unpublished or malformed: {removed, words: [{word, count}]}, the words
// as the API sends them (curated), biggest first, each with its size 1 to 5 against the biggest count.
export function cloudOf(data) {
  try {
    const found = JSON.parse(data);
    const cloud = found && found.cloud;
    if (!cloud || cloud.published !== true || !Array.isArray(cloud.words)) {
      return null;
    }
    const words = cloud.words
      .filter((item) => item && typeof item.word === "string" && item.word !== "" && Number.isInteger(item.count) && item.count > 0)
      .sort((a, b) => b.count - a.count);
    const top = words.length ? words[0].count : 1;
    return {
      removed: Number.isInteger(cloud.removed) && cloud.removed > 0 ? cloud.removed : 0,
      words: words.map((item) => ({ word: item.word, count: item.count, size: Math.max(1, Math.ceil((5 * item.count) / top)) })),
    };
  } catch {
    return null;
  }
}

// The cloud's place on the page (#2790): drawn from each state's cloud (null while unpublished: nothing shows). A phone shows
// it on publishing and after the cloud icon's tap until Done; the projector while it is published.
function clouder(env, tongue, projecting) {
  const { document } = env;
  const { words } = tongue;
  const node = (id) => document.getElementById(id);
  const layer = node("cloud");
  const button = node("cloud-open");
  if (!layer) {
    return () => {};
  }
  const list = node("cloud-words");
  let current = null;
  let opened = false;
  const show = () => {
    const published = current !== null;
    document.body.classList.toggle("cloud-asked", published);
    layer.hidden = !(published && (projecting || opened));
    if (button) {
      button.hidden = !published || projecting;
    }
  };
  const label = () => {
    node("cloud-title").textContent = words.cloud;
    node("cloud-close").textContent = words.done;
    if (button) {
      button.ariaLabel = words.cloud;
    }
    node("cloud-removed").textContent = current ? words.removed(current.removed) : "";
  };
  if (button) {
    button.addEventListener("click", () => {
      opened = true;
      show();
    });
    node("cloud-close").addEventListener("click", () => {
      opened = false;
      show();
    });
    for (const type of ["keydown", "click", "touchstart", "touchend"]) {
      layer.addEventListener(type, (event) => event.stopPropagation());
    }
  }
  label();
  tongue.heard(label);
  return (cloud) => {
    const was = current !== null;
    const key = JSON.stringify(cloud);
    const drawn = JSON.stringify(current);
    current = cloud;
    if (!was && cloud) {
      opened = true;
    }
    if (!cloud) {
      opened = false;
    }
    if (key !== drawn) {
      list.replaceChildren(...(cloud ? cloud.words : []).map((item) => {
        const li = document.createElement("li");
        li.classList.add(`w${item.size}`);
        li.textContent = item.word;
        return li;
      }));
    }
    label();
    show();
  };
}

// Whether a state says the speaker asked for the projector's QR code (#1859).
function sharingOf(data) {
  try {
    const found = JSON.parse(data);
    return Boolean(found) && found.sharing === true;
  } catch {
    return false;
  }
}

// The reference a state says the speaker shows to the room (#1875): an http(s) address, else null.
function sharedOf(data) {
  try {
    const found = JSON.parse(data);
    return found && typeof found.shared === "string" && /^https?:\/\/\S+$/.test(found.shared) ? found.shared : null;
  } catch {
    return null;
  }
}

// Whether a state opens the feedback (#1717): the speaker asked the room to rate (#1876) or the Session has ended (#1710).
function ratingOf(data) {
  const given = (value) => typeof value === "string" && value !== "";
  try {
    const found = JSON.parse(data);
    return Boolean(found) && (given(found.rating_open) || given(found.ended));
  } catch {
    return false;
  }
}

// A state's poll with the API's time against the device's (#1722), or null.
function polledOf(data, now) {
  try {
    const found = JSON.parse(data);
    const poll = pollOf(found);
    const said = Date.parse(found && typeof found.now === "string" ? found.now : "");
    return poll ? { poll, skew: Number.isFinite(said) ? said - now : 0 } : null;
  } catch {
    return null;
  }
}

// The stream of the Session: each state or step moves the engine (env.move).
export function start(env) {
  const { document, EventSource, location, setTimeout, clearTimeout, requestAnimationFrame } = env;
  const tongue = tongueOf(env);
  const { words } = tongue;
  const node = (id) => document.getElementById(id);
  const code = codeOf(location.pathname);
  if (!code) {
    node("status").textContent = words.unknown;
    return;
  }

  const device = env.device || deviceOf(env);
  // The projector is the wall: the question box is a phone's.
  const projecting = new URLSearchParams(location.search || "").has("projector");
  // The pace thermometer (#1723): a phone's, as the question box is.
  let skew = 0;
  const paced = !projecting && device ? pacer(env, code, device, tongue, () => skew) : () => {};
  if (node("thermometer")) {
    node("thermometer").hidden = true;
  }
  const sheet = stacker(document, paced);
  if (!projecting && device) {
    asker(env, code, device, tongue);
    rater(env, code, device, tongue, sheet);
  }
  sheet.draw();
  const cloudShown = clouder(env, tongue, projecting);
  const pollShown = poller(env, code, device, tongue, sheet, projecting);
  let polled = null;
  let pollTicking = null;
  const pollTick = () => {
    clearTimeout(pollTicking);
    pollTicking = null;
    if (!polled) {
      pollShown(null, 0);
      return;
    }
    const left = polled.poll.closes - (env.now() + polled.skew);
    pollShown(polled.poll, left);
    // On the second's boundary (#2203): the clock turns to Open at the reference, as the speaker's stage does.
    if (left > 0 && polled.poll.result === null) {
      pollTicking = setTimeout(pollTick, left % TICK_MS || TICK_MS);
    }
  };
  let stream = null;
  let watchdog = null;
  let waiting = null;
  let latest = null;
  let scheduled = false;
  let turned = null;
  let ticking = null;

  const move = () => {
    scheduled = false;
    env.move(latest.step);
  };
  const reconnecting = (on) => {
    document.body.classList.toggle("reconnecting", on);
    node("status").textContent = on ? words.reconnecting : "";
  };
  const watch = () => {
    clearTimeout(watchdog);
    watchdog = setTimeout(open, WATCHDOG_MS);
  };
  const heard = () => {
    reconnecting(false);
    watch();
  };
  // The questions' mark: shown from the opening, with the questions' time left when there is one, then the word alone.
  const turn = () => {
    const mark = node("questions");
    const asking = turned !== null;
    document.body.classList.toggle("asking", asking);
    sheet.want("ask", asking && !projecting && Boolean(device));
    if (mark) {
      mark.hidden = !asking;
      const left = asking && turned.questions !== null ? turned.opened + turned.questions - (env.now() + turned.skew) : 0;
      mark.textContent = asking ? (left > 0 ? `${words.questions} · ${clock(left)}` : words.questions) : "";
    }
  };
  const tick = () => {
    turn();
    ticking = turned === null || turned.questions === null ? null : setTimeout(tick, TICK_MS);
  };
  const received = (event) => {
    heard();
    const state = checked(event.data);
    if (state) {
      // Before the rating is wanted: a rating that opens with the step it comes on stays open.
      if (latest && latest.step !== state.step) {
        sheet.moved();
      }
      sheet.want("rate", ratingOf(event.data) && !projecting && Boolean(device));
      document.body.classList.toggle("qr-asked", sharingOf(event.data));
      cloudShown(cloudOf(event.data));
      const reference = sharedOf(event.data);
      document.body.classList.toggle("ref-asked", reference !== null);
      if (reference !== null) {
        document.body.dataset.ref = reference;
      } else {
        delete document.body.dataset.ref;
      }
      skew = skewOf(event.data, env.now());
      sheet.pace(thermometerOf(event.data));
      polled = polledOf(event.data, env.now());
      pollTick();
      turned = turnOf(event.data, env.now());
      clearTimeout(ticking);
      tick();
      latest = state;
      if (!scheduled) {
        scheduled = true;
        requestAnimationFrame(move);
      }
    }
  };

  function open() {
    clearTimeout(waiting);
    if (stream) {
      stream.close();
    }
    if (device) {
      carry(document, location, device);
    }
    const current = new EventSource(STREAM + code);
    stream = current;
    current.addEventListener("open", heard);
    current.addEventListener("hb", heard);
    current.addEventListener("state", received);
    current.addEventListener("step", received);
    current.addEventListener("error", () => {
      if (stream !== current) {
        return;
      }
      reconnecting(true);
      if (current.readyState === CLOSED) {
        // The browser gives up on a stream the server refused: ask again later, and keep what is on the screen.
        clearTimeout(watchdog);
        waiting = setTimeout(open, retryIn(env));
      }
    });
    watch();
  }

  // A switch of language redraws what the stream drew: the reconnecting mark, the questions' mark and the poll's lines.
  tongue.heard(() => {
    reconnecting(document.body.classList.contains("reconnecting"));
    turn();
    pollTick();
  });
  // The engine on another slide (its nereus-step): the poll's box shows only on its own slide (#1907).
  document.addEventListener("nereus-step", pollTick);
  open();
}

// ?projector: the same page, with a button that asks for the full screen from its click. The button steps aside while
// the page is in full screen, so nothing but the deck is on the wall (the owner, 2026-11-17), and comes back when the
// person leaves it the browser's way (Esc, a swipe, the back button).
export function projector(env) {
  const { document, location } = env;
  const on = new URLSearchParams(location.search).has("projector");
  document.body.classList.toggle("projector", on);
  const full = document.getElementById("full");
  const shown = () => {
    full.hidden = !(on && document.fullscreenEnabled) || Boolean(document.fullscreenElement);
  };
  shown();
  document.addEventListener("fullscreenchange", shown);
  full.addEventListener("click", () => {
    // Asked from the click: a browser refuses a full screen that no gesture asked for.
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen();
    }
  });
}

// The page: the projector's button, the deck, then the stream; a deck that did not load is asked again later.
export function run(env) {
  const words = wordsOf(env.language);
  const status = env.document.getElementById("status");
  projector(env);
  if (!codeOf(env.location.pathname)) {
    status.textContent = words.unknown;
    return;
  }
  status.textContent = words.loading;
  const attempt = () => mount(env).then(({ result, wait }) => {
    if (result === "ok") {
      status.textContent = "";
      start(env);
    } else if (result === "unknown") {
      status.textContent = words.unknown;
      env.setTimeout(attempt, retryIn(env));
    } else if (result === "limited") {
      status.textContent = words.reloads(wait);
      env.setTimeout(attempt, retryIn(env, wait));
    } else {
      status.textContent = words.loading;
      env.setTimeout(attempt, retryIn(env));
    }
  });
  attempt();
}

// In a page, run at once; in node (tests) there is no document to run on.
if (typeof document !== "undefined" && typeof EventSource !== "undefined" && document.body && document.body.id === "follow") {
  run({
    document, EventSource, location, language: navigator.language, MutationObserver, fetch: fetch.bind(globalThis), DOMParser,
    setTimeout: setTimeout.bind(globalThis), clearTimeout: clearTimeout.bind(globalThis), requestAnimationFrame: requestAnimationFrame.bind(globalThis),
    now: () => Date.now(),
    storage: () => globalThis.localStorage, randomUUID: () => uuid(globalThis.crypto), memory: {},
    move: (step) => document.dispatchEvent(new CustomEvent("nereus-goto", { detail: { step } })),
  });
}
