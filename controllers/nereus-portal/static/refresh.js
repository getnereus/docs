// The NDS's refresh (#3510, nds/components/refresh; its rules nds/guidelines/refresh-and-live): one line over a list, and
// over a chosen item when its list is not beside it, that says how old the data is and holds the control that reads it
// again; and the pull on a phone, which calls the same function. The shell draws it (app.js) from what a screen
// declares, never the screen: live { on, every, updated, reading, failed }, its frame (liveFrame) and refresh():
//   on       a poll or a watch runs, every its rhythm in seconds (without it the line never says Live)
//   updated  the time in ms of the last read that worked, null before the first
//   reading  a read is in flight
//   failed   true when the last read failed, "ended" when the sign-in ended
//   event    the time in ms of the last event of a stream the screen follows, which the status bar's chip says (#4436); none, null
import { icon } from "./icons.js";

export const WORDS = {
  en: {
    refresh: "Refresh", retry: "Retry", again: "Sign in again", updating: "Updating…", offline: "Offline", failed: "Could not update", unread: "Could not read", ended: "Your sign-in ended",
    event: (span) => `Live · event ${span} ago`,
    never: "Not read yet", manual: (when) => `Updated ${when}`, live: (every, when) => `Live, every ${every} · updated ${when}`, last: (what, when) => `${what} · last read ${when}`,
  },
  "pt-BR": {
    refresh: "Atualizar", retry: "Tentar de novo", again: "Entrar de novo", updating: "Atualizando…", offline: "Sem conexão", failed: "Não atualizou", unread: "Não foi lido", ended: "Seu login acabou",
    event: (span) => `Ao vivo · evento há ${span}`,
    never: "Ainda não foi lido", manual: (when, day) => `Atualizado ${day ? "em" : "às"} ${when}`, live: (every, when, day) => `Ao vivo, a cada ${every} · atualizado ${day ? "em" : "às"} ${when}`,
    last: (what, when, day) => `${what} · lido ${day ? "em" : "às"} ${when}`,
  },
};
const wordsOf = (lang) => WORDS[lang] || WORDS.en;

// A poll that missed two beats is not live, whatever the screen declares: a timer the browser froze, a read that hangs.
const BEATS = 2;

export function stateOf(live, { offline = false, now = Date.now() } = {}) {
  if (live.reading) {
    return "updating";
  }
  if (offline) {
    return "offline";
  }
  if (live.failed) {
    return "failed";
  }
  const polls = live.on === true && live.every > 0 && Number.isFinite(live.updated) && now - live.updated <= live.every * 1000 * BEATS;
  return polls ? "live" : "manual";
}

// What the status bar's chip says, for a screen with no line of its own and for the Environments, where it switches Live and Manual (#3511): the line's rule, over the mode it shows.
// "stale" is a poll that missed two beats. Before the first answer it is the mode, and so for a screen that says no every.
export function chipOf(live, context) {
  const state = stateOf({ ...live, reading: false }, context);
  if (state !== "manual") {
    return state;
  }
  return live.on !== true ? "manual" : live.every > 0 && Number.isFinite(live.updated) ? "stale" : "live";
}

// What the chip says of a live stream, "" with no event to date: seconds under a minute, else the largest whole unit.
export function eventOf(live, { now = Date.now(), lang = "en" } = {}) {
  if (!Number.isFinite(live.event)) {
    return "";
  }
  const seconds = Math.max(0, Math.floor((now - live.event) / 1000));
  return wordsOf(lang).event(seconds < 60 ? `${seconds} s` : seconds < 3600 ? `${Math.floor(seconds / 60)} min` : seconds < 172800 ? `${Math.floor(seconds / 3600)} h` : `${Math.floor(seconds / 86400)} d`);
}

const sameDay = (one, other) => new Date(one).toDateString() === new Date(other).toDateString();

// When a read was: its time, with its day when that is not today. clock: Settings' { hour12 }, or none.
export function whenOf(time, { now = Date.now(), lang = "en", clock = {} } = {}) {
  const day = sameDay(time, now) ? {} : { month: "short", day: "numeric" };
  return new Date(time).toLocaleString(lang, { ...clock, ...day, hour: "2-digit", minute: "2-digit" });
}

// What the line shows: { state, text, retry }, retry the words of its button, "" for none.
export function lineOf(live, { offline = false, now = Date.now(), lang = "en", clock = {} } = {}) {
  const words = wordsOf(lang);
  const state = stateOf(live, { offline, now });
  const read = Number.isFinite(live.updated);
  const when = read ? whenOf(live.updated, { now, lang, clock }) : "";
  const day = read && !sameDay(live.updated, now);
  const last = (what) => (read ? words.last(what, when, day) : what);
  if (state === "updating") {
    return { state, text: words.updating, retry: "" };
  }
  if (state === "offline") {
    return { state, text: last(words.offline), retry: "" };
  }
  if (state === "failed") {
    const ended = live.failed === "ended";
    return { state, text: last(ended ? words.ended : read ? words.failed : words.unread), retry: ended ? words.again : words.retry };
  }
  if (state === "live") {
    return { state, text: words.live(live.every % 60 ? `${live.every} s` : `${live.every / 60} min`, when, day), retry: "" };
  }
  return { state, text: read ? words.manual(when, day) : words.never, retry: "" };
}

// Whether an answer (onboard.js's asked) is a read that failed, which leaves the data on screen as it was: no answer, one
// that is not the API's (a 200 with no JSON), the server's failure, a token refused. A refusal (403) or a missing Reef (404) is an answer, and the screen shows it.
export const lost = (found) => !found.ok && (found.status === undefined || found.status < 400 || found.status >= 500 || [401, 408, 429].includes(found.status));

// ---- The line.
// One line: its dot, its words, Retry and the control. run(again) reads again; again is true when the button signs in.
export function refreshLine(doc, run) {
  const node = doc.createElement("div");
  node.className = "nk-refresh";
  const dot = doc.createElement("i");
  dot.setAttribute("aria-hidden", "true");
  const text = doc.createElement("span");
  text.className = "nk-refresh-text";
  text.setAttribute("role", "status");
  const retry = doc.createElement("button");
  retry.type = "button";
  retry.className = "nk-refresh-retry";
  retry.dataset.act = "retry";
  retry.hidden = true;
  const control = doc.createElement("button");
  control.type = "button";
  control.className = "nk-icon-action";
  control.dataset.act = "refresh";
  control.append(icon(doc, "refresh"));
  node.append(dot, text, retry, control);
  let again = false;
  retry.addEventListener("click", () => run(again));
  // Never disabled while it reads, so it keeps the focus: a press then is one read, the one in flight.
  control.addEventListener("click", () => {
    if (control.getAttribute("aria-busy") !== "true") {
      run(false);
    }
  });
  let drawn = "";
  return {
    node,
    draw(live, context = {}) {
      const line = lineOf(live, context);
      const label = wordsOf(context.lang).refresh;
      const key = JSON.stringify([line, label]);
      if (key === drawn) {
        return;
      }
      drawn = key;
      again = live.failed === "ended";
      node.dataset.state = line.state;
      // A poll's beat is not read aloud each time; what the person asked for, a failure and offline are.
      text.setAttribute("aria-live", live.on && !live.failed && line.state !== "offline" ? "off" : "polite");
      text.textContent = line.text;
      text.title = line.text;
      control.setAttribute("aria-label", label);
      control.title = label;
      control.setAttribute("aria-busy", String(line.state === "updating"));
      const held = !line.retry && node.getRootNode().activeElement === retry;
      retry.textContent = line.retry;
      retry.hidden = !line.retry;
      // Retry, gone once the read runs, hands the focus to the control.
      if (held) {
        control.focus({ preventScroll: true });
      }
    },
  };
}

const drawnIn = new WeakMap();

// Draws the line in a Split (kit.css's .nk-split): over the list's head, and over the item's body, where the kit shows it
// only when the list is not beside the item. The two are made once per frame, and put back when a redraw took them away; a
// frame without the list or the item's body has no line there. barred: the refresh is the shell's top bar's (#4911), so no
// line stands here but to say a read that failed, with its Retry. tool: the screen's one control that acts on all of it.
export function drawRefresh(frame, live, context, run, { barred = false, tool = null } = {}) {
  let lines = drawnIn.get(frame);
  if (!lines) {
    const doc = frame.ownerDocument;
    lines = [refreshLine(doc, run), refreshLine(doc, run)];
    drawnIn.set(frame, lines);
  }
  const list = frame.querySelector(".nk-pane-list");
  const body = frame.querySelector(".nk-pane-item > .nk-item-body");
  if (list && !frame.contains(lines[0].node)) {
    list.prepend(lines[0].node);
  }
  // A list's head with no summary gives its filter's button to the line over it (#4013, list-head.js), the last one there.
  const fold = list && list.querySelector(".nk-pane-head > .nk-filter-toggle");
  if (fold) {
    fold.parentElement.dataset.handed = "";
    lines[0].node.append(fold);
    lines[0].node.dataset.fold = "";
  }
  if (body && !frame.contains(lines[1].node)) {
    body.before(lines[1].node);
  }
  // A screen alone in its frame gives the line the one control that acts on the whole screen (#4852, the Home's Arrange): before the
  // refresh, which stays where it is on every screen. With the refresh in the top bar it is there too (item-top.js).
  if (tool && body && !barred) {
    tool.className = "nk-icon-action home-gear";
    const control = lines[1].node.querySelector('[data-act="refresh"]');
    // Only when it is not there yet: put in again, a focused one would lose the focus.
    if (tool.nextSibling !== control) {
      control.before(tool);
    }
  }
  // Where the line is back only to say a failure, the read on its way changes nothing of it: the words and Retry stay until a
  // read succeeds, and the top bar's control says that one runs.
  const said = barred && live.failed ? { ...live, reading: false } : live;
  for (const line of lines) {
    line.draw(said, context);
  }
  // Calm, a screen whose refresh is the top bar's (an item in tabs, #4867; a list on a desktop, #4911) has no line.
  const calm = barred && !["failed", "offline"].includes(stateOf(said, context));
  put(lines[0].node, calm);
  // With nothing chosen the item's pane has no data of its own to date.
  put(lines[1].node, !body || body.hidden || calm);
}

// The top bar's refresh, when it shows.
const barRefresh = (doc) => [...(doc.querySelectorAll?.('#app-item [data-act="refresh"]') || [])].find((node) => node.getClientRects().length);

// Hides or shows a line; one that goes with the focus hands it to the top bar's refresh.
function put(node, hidden) {
  const held = hidden && !node.hidden && node.contains(node.getRootNode?.().activeElement);
  node.hidden = hidden;
  if (held) {
    barRefresh(node.ownerDocument)?.focus({ preventScroll: true });
  }
}

// ---- A redraw that keeps the focus.
const KEYS = ["id", "role", "act", "kind", "team", "person", "project"];
export const signature = (node) => {
  const row = node.closest("[data-key]");
  return JSON.stringify([node.tagName, node.id, row ? row.dataset.key : null, ...KEYS.map((key) => node.dataset[key] ?? null)]);
};

// Runs draw(), which replaces rows and cards of the frame; a control that held the focus and was replaced gives it to the
// one drawn in its place, and one that is gone (the row's item was deleted) to the frame's refresh control, or, in an item in
// tabs, whose refresh is the top bar's, to the first button of its header (#4868). A control
// that is still there and has it, and a focus draw() moved itself, are left alone; one put back in the page by draw() lost it, and gets it back.
export function keepFocus(frame, draw) {
  const root = frame.getRootNode();
  const had = root.activeElement;
  if (!had || !frame.contains(had)) {
    draw();
    return;
  }
  const mark = signature(had);
  const alike = () => [...frame.querySelectorAll(had.tagName)].filter((node) => signature(node) === mark);
  const at = alike().indexOf(had);
  draw();
  const now = root.activeElement;
  if (now && now !== frame.ownerDocument.body) {
    return;
  }
  if (had.isConnected) {
    had.focus({ preventScroll: true });
    return;
  }
  const found = alike();
  const control = [...frame.querySelectorAll('.nk-refresh [data-act="refresh"]'), ...frame.querySelectorAll(".nk-itab-acts button")].find((node) => node.getClientRects().length);
  const next = found[at] || found[0] || control || barRefresh(frame.ownerDocument);
  if (next) {
    next.focus({ preventScroll: true });
  }
}

// ---- The pull on a phone.
// How far the mark goes, in px, for a pull to read again on release, and the most it goes: half the finger's distance.
export const PULL = 64;
const PULL_MOST = 96;
// The list row's own slop (listrow.js): under it a touch is still a tap.
const SLOP = 10;

// What a finger at dx, dy from its start means: "wait" (still a tap), "drop" (a swipe or a scroll) or "pull", with how
// far the mark is and whether a release now reads again.
export function pullStep(dx, dy) {
  const offset = Math.min(PULL_MOST, Math.max(0, dy / 2));
  const go = Math.abs(dx) < SLOP && Math.abs(dy) < SLOP ? "wait" : dy <= 0 || Math.abs(dx) >= dy ? "drop" : "pull";
  return { go, offset, ready: offset >= PULL };
}

// Something over the screen that a touch belongs to: a dialog or a sheet, a menu, the drawer, the FAB's choices.
const OVER = 'dialog[open], .nk-menu, [aria-modal="true"], .tabs[data-open], .nk-fab-menu[data-open]';

// Wires the pull once for the page. shown() answers the screen's { frame, refresh } now, or null when it has no refresh;
// bars are the elements over it (the top bar, the tabs) where a pull may start too. It starts with one finger, on a
// frame of one pane, with everything under the finger at its top; its first move down past the slop makes it a pull,
// prevented so the browser neither pans nor pulls the page to reload; when the browser took the touch already, the pull
// is dropped, never both. Answers arm(), which the shell calls when the screen shown changes.
export function pullToRefresh(doc, { shown, bars = "" }) {
  const view = doc.defaultView;
  let mark = null;
  let pull = null;
  // A Reef's sheet is in its screen's shadow root, out of the document's sight.
  const covered = (frame) => Boolean(doc.querySelector(OVER) || frame.getRootNode().querySelector(OVER));
  const show = (top, offset, ready) => {
    if (!mark) {
      mark = doc.createElement("div");
      mark.className = "nk-refresh-pull";
      mark.setAttribute("aria-hidden", "true");
      mark.append(icon(doc, "refresh"));
      doc.body.append(mark);
    }
    mark.style.top = `${top - 36}px`;
    mark.style.transform = `translateY(${offset}px) rotate(${offset * 3}deg)`;
    mark.toggleAttribute("data-on", offset > 4);
    mark.toggleAttribute("data-ready", ready);
  };
  const drop = () => {
    if (!pull) {
      return;
    }
    const was = pull;
    pull = null;
    for (const [type, listener] of heard) {
      was.at.removeEventListener(type, listener);
    }
    if (was.on) {
      show(was.top, 0, false);
    }
  };
  const move = (event) => {
    if (!pull) {
      return;
    }
    const touch = event.touches[0];
    if (event.touches.length !== 1 || covered(pull.frame)) {
      drop();
      return;
    }
    const step = pullStep(touch.clientX - pull.x, touch.clientY - pull.y);
    if (!pull.on) {
      if (step.go === "wait") {
        return;
      }
      if (step.go === "drop" || !event.cancelable) {
        drop();
        return;
      }
      pull.on = true;
    }
    if (event.cancelable) {
      event.preventDefault();
    }
    pull.ready = step.ready;
    show(pull.top, step.offset, step.ready);
  };
  const end = () => {
    const go = pull && pull.on && pull.ready ? pull.refresh : null;
    drop();
    if (go) {
      go();
    }
  };
  // Heard on the element the finger landed on, not on the document: a redraw meanwhile takes that element out of the
  // page, and its touches then reach nothing above it.
  const heard = [["touchmove", move], ["touchend", end], ["touchcancel", drop]];
  // Safari on iOS may refuse to cancel a move whose only active listener was added during the touch (WebKit 184250): this
  // one, which does nothing, is there before the touch and keeps it cancelable. A touch on an element that has it waits for
  // the page, so it is only where a pull can start: the frame and the bars, while the pane shown is at its top.
  const hold = () => {};
  let held = [];
  let watched = null;
  const paneOf = (frame) => frame.querySelector(frame.dataset.pane === "item" ? ".nk-pane-item" : ".nk-pane-rows");
  const arm = () => {
    const found = shown();
    const frame = found ? found.frame : null;
    if (frame !== watched) {
      if (watched) {
        watched.removeEventListener("scroll", arm, true);
      }
      if (frame) {
        frame.addEventListener("scroll", arm, { capture: true, passive: true });
      }
      watched = frame;
    }
    const pane = frame && frame.dataset.panes === "one" ? paneOf(frame) : null;
    const wanted = pane && pane.scrollTop <= 0 ? [frame, ...(bars ? doc.querySelectorAll(bars) : [])] : [];
    for (const node of held.filter((each) => !wanted.includes(each))) {
      node.removeEventListener("touchmove", hold);
    }
    for (const node of wanted.filter((each) => !held.includes(each))) {
      node.addEventListener("touchmove", hold, { passive: false });
    }
    held = wanted;
  };
  doc.addEventListener("touchstart", (event) => {
    drop();
    arm();
    // The element itself: the document sees a touch in a Reef's shadow root as one on its host.
    const path = event.composedPath();
    const at = path[0];
    const found = event.touches.length === 1 && at.closest ? shown() : null;
    if (!found || found.frame.dataset.panes !== "one" || !(found.frame.contains(at) || (bars && at.closest(bars))) || covered(found.frame)) {
      return;
    }
    if (view.visualViewport && view.visualViewport.scale > 1.01) {
      return;
    }
    const pane = paneOf(found.frame);
    if (!pane || pane.scrollTop > 0) {
      return;
    }
    if (path.some((node) => node.scrollTop > 0)) {
      return;
    }
    const touch = event.touches[0];
    pull = { at, x: touch.clientX, y: touch.clientY, top: found.frame.getBoundingClientRect().top, on: false, ready: false, frame: found.frame, refresh: found.refresh };
    for (const [type, listener] of heard) {
      at.addEventListener(type, listener, { passive: false });
    }
  }, { passive: true });
  arm();
  return arm;
}
