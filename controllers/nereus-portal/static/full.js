// The whole window for a screen, by the person's choice, and a screen's own step (#4484, NDS NV6, nds/guidelines/navigation).
// A screen declares full ("off" or "on") in its nereus-heading and draws the button (fullButton) in a row of its own, which
// stays when the shell's bars go; the shell answers full(on). It may declare step too, the id of a view of its own (a room's
// Live), and answers step(id), "" when it was left. Each is one step of the history at the same address (back.js), so the
// browser's back, a phone's gesture and Escape leave the last one first; the button takes the same step, and none is left
// behind. Full screen is only the shell's bars, never the browser's own (the wall keeps that one), so it opens again on a
// reload. The choice is kept in this browser per screen; nothing is full the first time.
import { icon } from "./icons.js";

export const WORDS = {
  en: { enter: "Full screen", leave: "Leave full screen" },
  "pt-BR": { enter: "Tela cheia", leave: "Sair da tela cheia" },
};

const KEPT = "nereus.full.";
// What takes Escape before the screen under it does.
const OVER = "dialog, [aria-modal=true], [role=menu], [aria-haspopup][aria-expanded=true], [role=combobox][aria-expanded=true]";
const TYPED = "input:not([type=checkbox]):not([type=radio]), textarea";
const OPEN = "dialog[open], [role=menu]:not([hidden])";

// The button: press(on) is what it asks for; set(on, lang) draws it. It is one node for good, so the focus stays on it and
// a screen reader hears its new name.
export function fullButton(doc, { on = false, lang = "en", press }) {
  const button = doc.createElement("button");
  button.type = "button";
  button.className = "nk-icon-action";
  button.dataset.role = "full";
  let state = on;
  const set = (next, language = lang) => {
    state = next;
    lang = language;
    const words = WORDS[lang] || WORDS.en;
    const name = state ? words.leave : words.enter;
    button.setAttribute("aria-label", name);
    button.title = name;
    button.replaceChildren(icon(doc, state ? "fullscreen-exit" : "fullscreen"));
  };
  button.addEventListener("click", () => press(!state));
  set(on);
  return { button, set };
}

// The shell's side, made once, before the shell listens to the hash. trail is back.js's stack; shown() the screen shown,
// { id, element, full, step }, or null; bars(away) takes the shell's bars away or gives them back. Answers draw(), which the
// shell calls whenever what is shown, or what it declares, may have changed.
export function wholeWindow(win, { trail, shown, bars, storage = null, later = (run) => setTimeout(run) }) {
  // What holds for the screen shown: step and full are null until it is known; said is what the screen last declared.
  // and told the last full(on) it was given.
  const fresh = (id) => ({ id, step: null, full: null, told: null, said: { step: undefined, full: undefined } });
  let on = fresh("");
  // The entry last seen, { at, layers, hash }, to tell a step left from a move elsewhere.
  let seen = null;
  // An address whose screen is not shown yet.
  let settling = false;
  let drawing = false;
  let again = false;

  const fullOf = (id) => `${id} full`;
  const stepOf = (id, step) => `${id} step ${step}`;
  const stepIn = (layers, id) => {
    const found = layers.find((name) => name.startsWith(stepOf(id, "")));
    return found ? found.slice(stepOf(id, "").length) : "";
  };
  const chosen = (id) => {
    try {
      return (storage || win.localStorage).getItem(KEPT + id) === "on";
    } catch {
      return false;
    }
  };
  const choose = (id, full) => {
    try {
      (storage || win.localStorage).setItem(KEPT + id, full ? "on" : "off");
    } catch {
      // A browser that keeps nothing: the choice lasts while the screen is shown.
    }
  };
  // A screen that throws keeps nothing of the shell's away: false, and the error goes to the page's own.
  const answer = (screen, name, value) => {
    try {
      if (typeof screen.element[name] === "function") {
        screen.element[name](value);
      }
      return true;
    } catch (error) {
      if (typeof win.reportError === "function") {
        win.reportError(error);
      }
      return false;
    }
  };
  const tell = (screen, full) => {
    on.told = full;
    if (!answer(screen, "full", full) && full) {
      // It cannot draw its way out: the bars stay.
      on.full = false;
      on.told = false;
      choose(screen.id, false);
    }
  };
  // A dialog or a menu open over the screen, in the page or in the screen's own root.
  const covered = (screen) => [win.document, screen.element.shadowRoot].some((root) => Boolean(root && root.querySelector(OPEN)));
  const offers = (screen) => Boolean(screen.full) && typeof screen.element.full === "function";
  const note = () => {
    const place = trail.place();
    seen = place && { ...place, hash: win.location.hash };
  };

  // What the screen shown says now: its first word, or a change of it, which is the person's press or the screen's own.
  function hear(screen) {
    const { layers } = trail.place();
    const step = screen.step || "";
    if (on.step === null) {
      const held = stepIn(layers, screen.id) || stepIn(trail.before(), screen.id);
      on.said.step = step;
      on.step = step || held;
      if (held && !step) {
        answer(screen, "step", held);
        return;
      }
    } else if (step !== on.said.step) {
      on.said.step = step;
      on.step = step;
    }
    if (!offers(screen)) {
      // No longer offered: its step goes, the choice stays. One it never offered yet (a reload) waits for it.
      on.full = on.full === null ? null : false;
      on.said.full = undefined;
      on.told = null;
      return;
    }
    if (on.said.full === undefined) {
      on.full = layers.includes(fullOf(screen.id)) || chosen(screen.id);
    } else if (screen.full !== on.said.full && (screen.full === "on") !== on.full) {
      on.full = !on.full;
      choose(screen.id, on.full);
      on.said.full = screen.full;
      tell(screen, on.full);
      return;
    }
    on.said.full = screen.full;
    if ((screen.full === "on") !== on.full && on.told !== on.full) {
      tell(screen, on.full);
    }
  }

  // The entry shown holds a step for each: one missing is pushed, one too many is left.
  function settle(screen) {
    const { layers } = trail.place();
    const held = stepIn(layers, screen.id);
    if (held && held !== on.step) {
      trail.out(stepOf(screen.id, held));
      return;
    }
    if (on.step && !held) {
      trail.enter(stepOf(screen.id, on.step));
    }
    const full = layers.includes(fullOf(screen.id));
    if (on.full && !full) {
      trail.enter(fullOf(screen.id));
    } else if (on.full === false && full) {
      trail.out(fullOf(screen.id));
    }
  }

  function pass() {
    const screen = shown();
    const id = screen ? screen.id : "";
    if (id !== on.id) {
      const place = trail.place();
      const left = place && on.id ? place.layers.filter((name) => name === fullOf(on.id) || name.startsWith(stepOf(on.id, ""))) : [];
      if (left.length) {
        trail.drop(left);
      }
      on = fresh(id);
    }
    if (screen && !settling && trail.place()) {
      hear(screen);
      // What the screen answered is heard first, and a move on its way lands first, whoever asked for it.
      if (!again && !trail.moving()) {
        settle(screen);
      }
    }
    bars(on.full === true);
  }

  // A screen answers with a heading, which draws again: one pass at a time.
  function draw() {
    again = true;
    if (drawing) {
      return;
    }
    drawing = true;
    try {
      for (let turn = 0; again && turn < 8; turn += 1) {
        again = false;
        pass();
      }
    } finally {
      drawing = false;
      note();
    }
  }

  // The browser's back or forward at the same address: the entry says what is open now.
  function walked(screen) {
    const { layers } = trail.place();
    const held = stepIn(layers, screen.id);
    const full = layers.includes(fullOf(screen.id));
    const same = held === (on.step || "");
    if (on.full && !full) {
      on.full = false;
      if (same) {
        choose(screen.id, false);
      }
      tell(screen, false);
    }
    if (!same) {
      // Full screen over a view that opens again is taken once the screen offers it there.
      if (full) {
        on.full = null;
        on.said.full = undefined;
      }
      on.step = held;
      answer(screen, "step", held);
    } else if (full && !on.full && offers(screen)) {
      on.full = true;
      choose(screen.id, true);
      tell(screen, true);
    }
  }

  // A step left for the entry under it, whose address the person changed meanwhile (another item): it stays.
  trail.landed(() => {
    const place = trail.place();
    const over = seen && place ? seen.layers.length - place.layers.length : 0;
    if (over > 0 && seen.at - place.at === over && place.layers.every((name, index) => name === seen.layers[index]) && win.location.hash !== seen.hash) {
      trail.keepAddress(seen.hash);
    }
    // Where a move of the page's own landed at the same address is known already: what waited for it may write another address
    // over this entry, which is then not one met again.
    if (trail.ours() && seen && win.location.hash === seen.hash) {
      note();
    }
  });

  win.addEventListener("popstate", () => {
    if (!trail.place()) {
      return;
    }
    const screen = shown();
    // Another address: its hashchange comes next.
    if (!screen || screen.id !== on.id || !seen || win.location.hash !== seen.hash) {
      return;
    }
    // A move the page asked for says nothing new: what the screen declared holds, and the entry follows it.
    if (trail.ours()) {
      draw();
    } else {
      drawing = true;
      try {
        walked(screen);
      } finally {
        drawing = false;
      }
      draw();
    }
  });

  // Another address: the shell shows its screen first. An entry that holds steps is asked again what is open.
  win.addEventListener("hashchange", () => {
    settling = true;
    const { at = 0, layers = [] } = trail.place() || {};
    const met = layers.length > 0 && !(seen && seen.at === at);
    later(() => {
      settling = false;
      if (met) {
        on = fresh(on.id);
      }
      draw();
    });
  });

  const taken = new WeakSet();
  win.addEventListener("keydown", (event) => {
    // Before the pieces' own keys: a menu closed, or a filter emptied, by this very key is no longer so after them.
    if (event.key !== "Escape") {
      return;
    }
    const path = event.composedPath();
    const typed = path[0] && path[0].matches && path[0].matches(TYPED) && path[0].value;
    const screen = shown();
    if (typed || path.some((each) => each.matches && each.matches(OVER)) || (screen && covered(screen))) {
      taken.add(event);
    }
  }, true);
  win.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || event.defaultPrevented || taken.has(event) || on.full !== true) {
      return;
    }
    if (leave()) {
      event.preventDefault();
    }
  });

  // Out of full screen as by the button; false when the screen shown is not in it, or something is open over it.
  function leave() {
    const screen = shown();
    if (on.full !== true || !screen || screen.id !== on.id || covered(screen)) {
      return false;
    }
    on.full = false;
    choose(on.id, false);
    tell(screen, false);
    draw();
    return true;
  }

  trail.told(draw);
  return { draw, leave };
}
