// Where Back returns (#3513, NDS NV2 to NV4, nds/guidelines/navigation): one from-stack for the shell, in place of the
// from-route each screen kept. The browser's history is the stack: each of its entries carries, in history.state, its
// place (at), the hash of the entry before it (prev) and, on what one screen opened from another (an opened Organization,
// Project or team, an Environment, a section of the profile), the entry it was opened from. So the arrow and the browser's own back walk the same
// entries: an entry holds one step only, never a list that grows, and each step leads to an earlier entry, never in a loop.
// A reload keeps history.state; one that crosses the sign-in's redirect finds the step in this tab's sessionStorage. A
// link opened cold has no step: Back puts its parent in the hierarchy in its place.

const NAME = "nereusBack";
const KEPT = "nereus.back";
// The steps over an address (#4430, #4484): the names an entry holds, the one under first: a screen's own step, its full screen, a sheet.
const LAYERS = "nereusLayers";
// What a screen's list looks like (#4689, NDS NV7), by the screen's name: the page, sort, filter and ticks to bring back. Kept as
// { of, by }: whose they are, the subject signed in, and what each screen left. Another account on the same tab never gets them.
const VIEWS = "nereusViews";
// The Reef's screen an entry with no address shows (#4851): the menu opens one without giving it an address.
const SCREEN = "nereusScreen";
// How long a move back may take before the arrow answers again.
const MOVE_MS = 500;

// What a step belongs to: an opened Organization, Project or team with all its tabs and items, a section of the profile (#4373), one Environment, or one Nereid whatever its range (#4851). ""
// for any other hash: a list has no step.
export function openedOf(hash) {
  // An opened Project by its address, whatever its tab (#4869), is the one its address of before opens.
  const project = /^#\/projects\/projects\/([^/?]+)(?:\?|$)/.exec(hash || "");
  if (project) {
    return `#/projects/open/${project[1]}`;
  }
  const nereid = /^#\/nereids\/[^/]+\/[^/]+(?=\/|$)/.exec(hash || "");
  if (nereid) {
    return nereid[0];
  }
  const match = /^#\/(?:(?:(?:organizations|projects|teams)\/open|profile)\/[^/]+(?=\/|$)|environments\/[^/]+$)/.exec(hash || "");
  return match ? match[0] : "";
}

const layersOf = (win) => {
  const held = win.history.state && win.history.state[LAYERS];
  return Array.isArray(held) ? held : [];
};
const ownedBy = (subject, kept) => Boolean(subject && kept && typeof kept === "object" && kept.of === subject && kept.by && typeof kept.by === "object");
// By window, what its from-stack hears of an entry pushed at the same address: the entry's mark.
const stacks = new WeakMap();

// One more step at the same address, named: a place of its own in the stack, so a move back counts it, that comes from where
// the entry under it does; base is the place of the address's first entry.
function over(win, name, more = {}) {
  const { history } = win;
  const state = history.state || {};
  const mark = state[NAME] && { ...state[NAME], at: state[NAME].at + 1, base: state[NAME].base ?? state[NAME].at };
  history.pushState({ ...state, ...more, ...(mark ? { [NAME]: mark } : {}), [LAYERS]: [...layersOf(win), name] }, "", win.location.href);
  if (mark && stacks.has(win)) {
    stacks.get(win)(mark);
  }
}

// The moves this page asks of a window's history, one at a time (#4484): the browser makes each later, so two in the same tick
// would add up, and a step pushed meanwhile would be the one left. go(by, failed) asks for one, failed() when the browser says
// nothing of it; still(run) runs now, or once the moves asked before landed; ours() says whether the last popstate was one of them.
const movers = new WeakMap();
function movesOf(win) {
  if (movers.has(win)) {
    return movers.get(win);
  }
  const waiting = [];
  let timer = null;
  let ours = false;
  let settled = () => {};
  let landing = () => {};
  const next = () => {
    timer = null;
    while (!timer && waiting.length) {
      waiting.shift()();
    }
  };
  const moves = {
    moving: () => timer !== null,
    ours: () => ours,
    // Whom to tell of a move that never came.
    told: (run) => { settled = run; },
    // Whom to ask as any move lands, before what waited for it runs.
    landed: (run) => { landing = run; },
    still(run) {
      if (timer || waiting.length) {
        waiting.push(run);
      } else {
        run();
      }
    },
    go(by, failed = () => {}) {
      timer = setTimeout(() => {
        failed();
        next();
        settled();
      }, MOVE_MS);
      win.history.go(by);
    },
  };
  win.addEventListener("popstate", () => {
    // A new address of the browser's own has no state yet: the move asked for is still to come.
    ours = timer !== null && win.history.state !== null;
    landing();
    if (ours) {
      clearTimeout(timer);
      next();
    }
  });
  movers.set(win, moves);
  return moves;
}

// Back to under a step, with every step over it; false when the entry shown does not hold it.
function under(win, name, failed) {
  const layers = layersOf(win);
  const index = layers.indexOf(name);
  if (index >= 0) {
    movesOf(win).go(index - layers.length, failed);
  }
  return index >= 0;
}

// A sheet over the screen takes one step of the history at the same address, so a phone's back closes the sheet and leaves
// the screen where it is (#4430). A step under it (a screen in full screen, another sheet) stays (#4484). gone() runs once,
// when the step is left by the browser's back or by the function answered, which the sheet's own ways to close call.
let sheets = 0;
export function layer(win, gone) {
  const moves = movesOf(win);
  sheets += 1;
  const name = `sheet ${Date.now()} ${sheets}`;
  let state = "waiting";
  const end = () => {
    if (state === "over") {
      return;
    }
    state = "over";
    win.removeEventListener("popstate", left);
    gone();
  };
  const left = () => {
    if (!layersOf(win).includes(name)) {
      end();
    }
  };
  moves.still(() => {
    state = "open";
    win.addEventListener("popstate", left);
    // nereusLayer says a sheet is over the screen, whatever its name.
    over(win, name, { nereusLayer: true });
  });
  let asked = false;
  return () => {
    if (asked) {
      return;
    }
    asked = true;
    moves.still(() => {
      if (state === "open" && !under(win, name, end)) {
        end();
      }
    });
  };
}

// The stack over a window's history, made once, before the screens listen to hashchange. who(): the subject signed in, or null. Answers from() (the hash the
// opened item came from, or null), to(parent) (where back(parent) leads), open(hash, here), back(parent), up(list), step(hash),
// view(name), keepView(name, value), leave(home) and link(anchor, here); and, for the steps over an address (full.js, #4484), place(), enter(name), out(name),
// drop(names), keepAddress(hash), before(), and moving(), ours(), told(run) and landed(run) of the moves
// on their way.
export function fromStack(win, who = () => null) {
  const { history, location } = win;
  const viewed = () => (history.state || {})[VIEWS];
  const views = () => (ownedBy(who(), viewed()) ? viewed().by : {});
  // The entry shown loses what another account left in it, or anybody when nobody says who is signed in.
  const disown = () => {
    if (viewed() && !ownedBy(who(), viewed())) {
      const left = { ...history.state };
      delete left[VIEWS];
      history.replaceState(left, "", location.href);
    }
  };
  const entry = () => (history.state && typeof history.state === "object" ? history.state[NAME] : null) || null;
  const address = (hash) => hash || location.pathname + location.search;
  const marked = (mark) => ({ ...(history.state || {}), [NAME]: mark });
  let now = null;
  let last = location.hash;
  // The highest place given: with the history's length, the places the browser no longer keeps (it caps its length).
  let tip = 0;
  // A move back on its way: { at, hash, since }.
  let move = null;
  // The entry before what is shown: under the address's first entry, whatever steps are over it.
  const previous = () => (now.base ?? now.at) - 1;

  const step = () => (now.from && now.from.of === openedOf(location.hash) ? now.from : null);
  const keep = () => {
    try {
      const from = step();
      const layers = layersOf(win);
      const mine = ownedBy(who(), viewed());
      if (from || layers.length || mine) {
        win.sessionStorage.setItem(KEPT, JSON.stringify({ hash: location.hash, ...(from ? { from: from.hash } : {}), ...(layers.length ? { layers } : {}), ...(mine ? { views: viewed() } : {}) }));
      } else {
        win.sessionStorage.removeItem(KEPT);
      }
    } catch {
      // A browser that refuses its storage: a reload through the sign-in falls back to the parent.
    }
  };
  // The step a sign-in's redirect left in the tab, for the same address only; its entry is another page's by now.
  const kept = () => {
    try {
      const found = JSON.parse(win.sessionStorage.getItem(KEPT));
      const of = openedOf(location.hash);
      return found && of && found.hash === location.hash && /^#\//.test(found.from) ? { at: null, hash: found.from, of } : null;
    } catch {
      return null;
    }
  };
  const lostLayers = () => {
    try {
      const found = JSON.parse(win.sessionStorage.getItem(KEPT));
      return found && found.hash === location.hash && Array.isArray(found.layers) ? found.layers.filter((each) => typeof each === "string") : [];
    } catch {
      return [];
    }
  };
  const lostViews = () => {
    try {
      const found = JSON.parse(win.sessionStorage.getItem(KEPT));
      return found && found.hash === location.hash && ownedBy(who(), found.views) ? { [VIEWS]: found.views } : {};
    } catch {
      return {};
    }
  };
  // The entry shown now: one met before says its own place; a new one comes after the last, and keeps the step while it
  // stays inside what was opened (another tab, an item).
  const read = (before) => {
    disown();
    const met = entry();
    if (met) {
      now = met;
      tip = Math.max(tip, now.at);
      // The entry returned to was given another address meanwhile (the menu writes over it): it is the one left again.
      if (move && move.at === now.at && location.hash !== move.hash) {
        history.replaceState(history.state, "", address(move.hash));
      }
    } else {
      const of = openedOf(location.hash);
      now = { at: now.at + 1, prev: before, from: now.from && now.from.of === of && openedOf(before) === of ? now.from : null };
      tip = now.at;
      history.replaceState(marked(now), "", address(location.hash));
    }
    move = null;
    last = location.hash;
    keep();
  };
  const told = (oldURL) => win.dispatchEvent(new win.HashChangeEvent("hashchange", { oldURL, newURL: location.href }));
  // The entry shown becomes hash, with nothing of what it was left in the history. The screens hear of it after the tap, as
  // of a move of the browser's: every screen listens to the arrow, and the one it leads to would take the same tap too.
  const replace = (hash) => {
    const old = location.href;
    move = null;
    now = { ...now, from: now.from && now.from.of === openedOf(hash) ? now.from : null };
    history.replaceState(marked(now), "", address(hash));
    setTimeout(() => told(old));
  };
  const moveTo = (at, hash) => {
    if (move && Date.now() - move.since < MOVE_MS) {
      // A second tap while the first is on its way moves no further.
      return;
    }
    // An entry the browser dropped, or a move that never came: its address, here.
    if (move || at === null || at <= tip - history.length) {
      replace(hash);
      return;
    }
    move = { at, hash, since: Date.now() };
    moves.go(at - now.at);
  };

  // The steps the sign-in's redirect took with the entry they were in: named once more for the same address (before()).
  let lost = [];
  disown();
  now = entry();
  if (now) {
    tip = now.at;
  } else {
    lost = lostLayers();
    now = { at: 0, prev: null, from: kept() };
    history.replaceState({ ...marked(now), ...lostViews() }, "", address(location.hash));
  }
  keep();
  stacks.set(win, (mark) => {
    now = mark;
    tip = now.at;
    keep();
  });
  win.addEventListener("hashchange", (event) => read(event.oldURL ? new URL(event.oldURL).hash : last));
  // The browser's back or forward between two entries with the same address fires popstate alone. An entry with no mark is
  // a new one, read on its hashchange.
  win.addEventListener("popstate", () => {
    if (!entry()) {
      return;
    }
    const old = location.href;
    const same = location.hash === last;
    read(last);
    if (same && location.href !== old) {
      // Given its own address again, with no hashchange of the browser's to tell the screens.
      told(old);
    }
  });

  // After the entry was read: what waited for a move is counted from where it landed.
  const moves = movesOf(win);
  // The arrow's own move on its way takes a second tap (moveTo); any other is waited for.
  const still = (run) => (move ? run() : moves.still(run));

  const stack = {
    from: () => (step() ? step().hash : null),
    to: (parent) => stack.from() ?? parent,
    // Opens hash from the screen shown, whose own address (its tab and the item chosen) is here.
    open(hash, here = location.hash) {
      if (moves.moving()) {
        moves.still(() => stack.open(hash, here));
        return;
      }
      if (here !== location.hash) {
        history.replaceState(history.state, "", address(here));
      }
      const old = location.href;
      now = { at: now.at + 1, prev: here, from: { at: now.at, hash: here, of: openedOf(hash) } };
      tip = now.at;
      history.pushState({ [NAME]: now }, "", hash);
      told(old);
    },
    // A new entry with no address, for a screen that has none (a Reef's, from the menu): the one left stays for the browser's back.
    away() {
      now = { at: now.at + 1, prev: location.hash, from: null };
      tip = now.at;
      last = "";
      history.pushState({ [NAME]: now }, "", address(""));
      keep();
    },
    // The Reef's screen shown in an entry with no address, by its id, and the one it keeps, or null.
    keepScreen: (id) => history.replaceState({ ...(history.state || {}), [SCREEN]: id }, "", location.href),
    screen: () => (!location.hash && (history.state || {})[SCREEN]) || null,
    // A link of a screen to something opened on another: a plain tap opens it from here(); one that stays inside what is
    // open, and a tap that asks for a new tab or window, are the browser's.
    link(anchor, here) {
      anchor.addEventListener("click", (event) => {
        const hash = new URL(anchor.href).hash;
        const of = openedOf(hash);
        if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || !of || of === openedOf(location.hash)) {
          return;
        }
        event.preventDefault();
        stack.open(hash, here());
      });
    },
    // The arrow on what was opened: where it was opened from, else its parent in the hierarchy.
    back: (parent) => still(() => {
      const from = step();
      if (from) {
        moveTo(from.at, from.hash);
      } else {
        stack.up(parent);
      }
    }),
    // The arrow on an item alone: its list, the entry before when it is that list, else in the item's place.
    up: (list) => still(() => {
      if (now.prev === list) {
        moveTo(previous(), list);
      } else {
        replace(list);
      }
    }),
    // From an item to the one before or after it in its list's order (#4689, NDS NV7): in its place, so it is no step of Back.
    step: (hash) => still(() => replace(hash)),
    // What a screen keeps of its list in the entry shown, by its name: null, or what keepView was last given there by the account signed in
    // now. A reload finds it. Nothing is kept while nobody is known.
    view: (name) => views()[name] ?? null,
    keepView(name, value) {
      const [of, by] = [who(), views()];
      if (!of || JSON.stringify(by[name]) === JSON.stringify(value)) {
        return;
      }
      try {
        history.replaceState({ ...(history.state || {}), [VIEWS]: { of, by: { ...by, [name]: value } } }, "", location.href);
      } catch {
        // A browser that caps the writes of a page: the next change writes it.
      }
      keep();
    },
    // Out of a screen over the others (the wall): the entry before, else home when it was the first or
    // was opened by an address typed over the bare portal (prev is null or empty).
    leave: (home) => still(() => {
      if (!now.prev) {
        replace(home);
      } else {
        moveTo(previous(), now.prev);
      }
    }),
    // The entry shown: { at, layers }, or null for a new one its hashchange has not read yet.
    place: () => (entry() ? { at: entry().at, layers: layersOf(win) } : null),
    enter: (name) => over(win, name),
    // A browser that says nothing of the move is not asked again: the entry shown is no longer that step.
    out: (name) => under(win, name, () => stack.drop([name])),
    moving: moves.moving,
    ours: moves.ours,
    told: moves.told,
    landed: moves.landed,
    // The entry shown is another screen's now (the menu writes over it): the steps named are not its own.
    drop(names) {
      history.replaceState({ ...history.state, [LAYERS]: layersOf(win).filter((name) => !names.includes(name)) }, "", location.href);
      keep();
    },
    // The entry shown takes the address the step over it was given (another item chosen there).
    keepAddress(hash) {
      history.replaceState(history.state, "", address(hash));
    },
    before() {
      const found = lost;
      lost = [];
      return found;
    },
  };
  return stack;
}
