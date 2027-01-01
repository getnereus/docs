// The portal's menu of areas (#3787, the approved drawing docs/specs/portal-pattern/your-profile.html, #4374): a few areas, each
// opening its Reefs and their kinds downwards, in place (#4374), one at a time: the area of the open screen is expanded when the menu
// shows. On a phone the menu is a drawer; from 600 px it is pinned beside the content or away behind its button (nav.js), and shows
// over the screen while a mouse is on it. In a phone's bar, with five entries or fewer, there are no areas: each entry is a button of the bar.
// A destination's button (#tabs [data-tab]) is the shell's: whoever adds one to the menu calls arrange(), which puts it in the
// panel of its area (screens.js, areasOf). A Reef with kinds has a row per kind in place of its own button, which stays unseen.
// Every text reaches the page through textContent: a Reef's words come from its contract.

// How long the menu shown by the pointer waits after the pointer left it, so a corner cut on the way to the panel does not close it.
const LEAVE_MS = 250;
// How long the mark slides, how long a pressed row keeps its layer once let go, and how long a kind touched carries the mark
// before its screen says which one it shows.
const SLIDE_MS = 320;
const PRESSED_MS = 220;
const ASKED_MS = 3000;
const EASE = "cubic-bezier(.2, 0, 0, 1)";

// deps: { doc, nav, areasOf, icons (each area's), icon(name), say(key, values), said(words), go(hash), close(), toContent(), peeked() }; close shuts
// the phone's drawer, toContent gives the focus to the screen's content, peeked hears that the pointer showed or left the menu. Answers { reef, drop, arrange, mark, counted, opened, back, failed, landed, redraw }.
export function areaMenu(deps) {
  const { doc, nav, say } = deps;
  const win = doc.defaultView;
  const root = doc.documentElement;
  const tabs = doc.getElementById("tabs");
  const foot = doc.getElementById("menu-foot");
  const pin = doc.getElementById("menu-pin");
  // The account at the foot and its menu over it (#4374): Your profile, the theme, the language, Settings and Sign out.
  const account = doc.getElementById("menu-account");
  const sheet = doc.getElementById("account-menu");
  // As a bar (the setting Your account in the menu): the account opens the profile, and the theme's button its choices in the bar.
  const themes = doc.getElementById("foot-themes");
  const themeButton = doc.getElementById("foot-theme");
  const barred = () => root.dataset.account === "bar";
  // The Reefs of the menu by the id of their button: { area, title, icon, kinds: [{ plural, title }] }.
  const reefs = new Map();
  const areas = new Map();
  const groups = new Map();
  // The words a contract gives, written again on a switch of language.
  const written = [];
  let open = "";
  // The area the open screen opened by itself, so one closed by hand stays closed until the person goes to another.
  let followed = "";
  let current = { id: "status", kind: "" };
  // The kind touched, until its Reef's screen says it shows it or the address is another's.
  let asked = null;
  let landing = null;
  let counts = new Map();
  let paint = () => {};
  let watcher = null;
  let leaving = 0;

  const phone = () => nav.place() === "drawer";
  const calm = () => win.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const peeks = () => root.hasAttribute("data-peek");
  const make = (tag, name) => Object.assign(doc.createElement(tag), { className: name });
  const words = (node, text) => {
    written.push(() => { node.textContent = text(); });
    node.textContent = text();
    return node;
  };

  function row(name, iconName, text) {
    const button = make("button", `menu-row${name ? ` ${name}` : ""}`);
    button.type = "button";
    const indicator = make("span", "indicator");
    indicator.append(deps.icon(iconName));
    button.append(indicator, words(make("span", "label"), text));
    return button;
  }

  // An area's button and its panel, made once.
  function areaOf(id) {
    if (!areas.has(id)) {
      const name = () => say(`area-${id}`);
      const button = row("menu-area", deps.icons[id], name);
      button.dataset.area = id;
      button.setAttribute("aria-controls", `menu-panel-${id}`);
      const arrow = deps.icon("chevron-right");
      arrow.classList.add("menu-arrow");
      button.append(arrow);
      button.addEventListener("click", () => (open === id ? shut() : show(id)));
      const panel = make("div", "menu-panel");
      panel.id = `menu-panel-${id}`;
      panel.dataset.panelOf = id;
      panel.setAttribute("role", "group");
      const inside = make("div", "menu-panel-in");
      panel.append(inside);
      written.push(() => panel.setAttribute("aria-label", name()));
      written.at(-1)();
      areas.set(id, { button, panel, inside });
    }
    return areas.get(id);
  }

  // Whether the person left the address of the kind asked for.
  const gone = () => !`${win.location.hash}/`.startsWith(`#/${asked.id}/${asked.kind}/`);

  // A Reef's kinds under its name, made once.
  function kindsOf(id) {
    if (!groups.has(id)) {
      const { title, icon, kinds } = reefs.get(id);
      const group = make("div", "menu-kinds");
      const heading = words(make("h3", "menu-reef"), () => deps.said(title));
      heading.id = `menu-reef-${id}`;
      group.setAttribute("role", "group");
      group.setAttribute("aria-labelledby", heading.id);
      group.append(heading, ...kinds.map((kind) => {
        const button = row("", icon, () => deps.said(kind.title));
        button.dataset.reef = id;
        button.dataset.kind = kind.plural;
        button.addEventListener("click", () => {
          asked = { id, kind: kind.plural };
          setTimeout(() => {
            // A screen slower than that keeps the mark, as long as its address is still the open one.
            if (asked && asked.id === id && asked.kind === kind.plural && gone()) {
              asked = null;
              draw();
            }
          }, ASKED_MS);
          deps.go(`#/${id}/${kind.plural}`);
        });
        return button;
      }));
      groups.set(id, group);
    }
    return groups.get(id);
  }

  // The same nodes in the same place are left alone, so the focus and a press in flight are kept.
  function fill(node, wanted, before = null) {
    let next = before;
    for (const each of [...wanted].reverse()) {
      if (each.parentNode !== node || each.nextSibling !== next) {
        node.insertBefore(each, next);
      }
      next = each;
    }
  }

  // The Reefs' destinations in the order the shell gave them last.
  let order = [];

  // Every destination in its place, for where the menu is now: the portal's own, then the Reefs' in their order.
  function arrange(wanted = order) {
    order = wanted;
    const had = doc.activeElement;
    const all = [...tabs.querySelectorAll("[data-tab]")].sort((one, two) => order.indexOf(one.dataset.tab) - order.indexOf(two.dataset.tab));
    const buttons = new Map(all.map((button) => [button.dataset.tab, button]));
    const bar = nav.place() === "bar";
    for (const [id, button] of buttons) {
      button.classList.add("menu-row");
      button.hidden = !bar && Boolean(reefs.get(id)?.kinds.length);
    }
    if (bar) {
      [open, followed] = ["", ""];
      fill(tabs, buttons.values(), foot);
      areas.forEach(({ button, panel }) => [button, panel].forEach((node) => node.remove()));
    } else {
      // The Home (#4851) is in no area: its row stands over them.
      const lead = [buttons.get("home")].filter(Boolean);
      const found = deps.areasOf([...buttons.keys()].filter((id) => id !== "home").map((id) => ({ id, area: reefs.get(id)?.area, kinds: Boolean(reefs.get(id)?.kinds.length) })));
      const others = found.some((each) => each.other.ids.length + each.other.reefs.length) ? otherHeading() : null;
      if (!others) {
        other?.remove();
      }
      const shown = found.flatMap(({ area, ids, reefs: own, other }) => {
        const { button, panel, inside } = areaOf(area);
        const rows = (some) => some.map((id) => buttons.get(id));
        const kinds = (some) => some.flatMap((id) => [buttons.get(id), kindsOf(id)]);
        fill(inside, [...rows(ids), ...kinds(own), ...(other.ids.length + other.reefs.length ? [others] : []), ...rows(other.ids), ...kinds(other.reefs)]);
        return [button, panel];
      });
      areas.forEach(({ button, panel }, id) => {
        if (!shown.includes(button)) {
          open = open === id ? "" : open;
          button.remove();
          panel.remove();
        }
      });
      fill(tabs, [...lead, ...shown], tabs.querySelector("#menu-failed") || foot);
      follow();
    }
    draw();
    if (had && had !== doc.activeElement && tabs.contains(had)) {
      had.focus({ preventScroll: true });
    }
  }

  // A Reef that left the menu, or whose name or kinds changed (#4550), before arrange(): the focus its rows had goes to their area.
  function drop(id) {
    const gone = [groups.get(id), tabs.querySelector(`[data-tab="${win.CSS.escape(id)}"]`)].filter(Boolean);
    const held = gone.find((node) => node.contains(doc.activeElement));
    const area = held && areas.get(held.closest(".menu-panel")?.dataset.panelOf);
    gone.forEach((node) => node.remove());
    groups.delete(id);
    reefs.delete(id);
    if (held) {
      (area ? area.button : pin).focus({ preventScroll: true });
    }
  }

  let other = null;
  function otherHeading() {
    other ??= words(make("h3", "menu-reef"), () => say("otherReefs"));
    return other;
  }

  // What is open, where the person is and what waits, on the nodes there are.
  function draw() {
    for (const [id, { button, panel }] of areas) {
      panel.toggleAttribute("data-open", open === id);
      // The screen of another area shuts this one (the browser's Back): a focus in it goes to its row, never to the page.
      if (open !== id && panel.contains(doc.activeElement)) {
        button.focus({ preventScroll: true });
      }
      // Off the keyboard's path at once, not when its rows are gone.
      panel.toggleAttribute("inert", open !== id);
      button.setAttribute("aria-expanded", String(open === id));
      const entries = [...panel.querySelectorAll("[data-tab]")];
      const mine = entries.map((each) => each.dataset.tab);
      // Open, the area gives the mark to its entry; closed by hand, its own row carries it.
      if (mine.includes(current.id) && open !== id) {
        button.setAttribute("aria-current", "true");
      } else {
        button.removeAttribute("aria-current");
      }
      // What waits: its entries say it while it is open, but for a Reef that shows its kinds in place of its own row.
      const unsaid = entries.filter((each) => open !== id || each.hidden);
      paint(button.querySelector(".indicator"), unsaid.reduce((sum, each) => sum + (counts.get(each.dataset.tab) || 0), 0));
    }
    const kind = asked && asked.id === current.id ? asked.kind : current.kind;
    for (const button of tabs.querySelectorAll("[data-kind]")) {
      if (button.dataset.reef === current.id && button.dataset.kind === kind) {
        button.setAttribute("aria-current", "page");
      } else {
        button.removeAttribute("aria-current");
      }
    }
  }

  // The area of the open screen, or none (the profile is in no area).
  const here = () => ([...areas].find(([, { panel }]) => panel.querySelector(`[data-tab="${win.CSS.escape(current.id)}"]`)) || [""])[0];

  // The screen of another area opens it.
  function follow() {
    const at = here();
    if (at && at !== followed) {
      open = at;
    }
    followed = at;
  }

  // The focus stays on the area's own row, and an area longer than the room left starts at the top.
  function show(id) {
    open = id;
    draw();
    const { button, panel } = areas.get(id);
    const landed = panel.getAnimations ? panel.getAnimations().map((each) => each.finished) : [];
    Promise.all(landed).then(() => {
      if (open === id && panel.getBoundingClientRect().bottom > foot.getBoundingClientRect().top) {
        button.scrollIntoView({ block: "start" });
      }
    }, () => {});
  }

  function shut() {
    open = "";
    draw();
  }

  // ---- What a touch shows (#4374): the mark slides from the entry left to the entry touched, over the rows' own marks, and a
  // pressed row shows a layer. Nothing of it with reduced motion.
  function slide(row) {
    const inside = row.closest(".menu-panel-in");
    if (!inside || calm() || typeof row.animate !== "function") {
      return;
    }
    const panel = inside.parentNode;
    const old = inside.querySelector(".menu-ink");
    const from = old || [...inside.querySelectorAll('[aria-current="page"]')].find((each) => !each.hidden);
    if (from === row) {
      return;
    }
    // From where it is now, when another entry is touched on the way.
    const start = old ? win.getComputedStyle(old).transform : `translateY(${(from || row).offsetTop}px)`;
    const ink = make("span", "menu-ink");
    ink.setAttribute("aria-hidden", "true");
    ink.style.height = `${row.offsetHeight}px`;
    if (old) {
      old.remove();
    }
    inside.prepend(ink);
    const end = `translateY(${row.offsetTop}px)`;
    const frames = from ? [{ transform: start }, { transform: end }] : [{ transform: end, opacity: 0 }, { transform: end, opacity: 1 }];
    const lasts = from ? SLIDE_MS : 150;
    panel.setAttribute("data-sliding", "");
    // The clock says it landed, never the animation: one held, cancelled or refused still leaves the row its mark and closes the menu.
    const own = new Promise((done) => setTimeout(done, lasts)).then(() => {
      if (landing === own) {
        landing = null;
      }
      ink.remove();
      panel.toggleAttribute("data-sliding", Boolean(inside.querySelector(".menu-ink")));
    });
    landing = own;
    ink.animate(frames, { duration: lasts, easing: EASE, fill: "forwards" });
  }
  // Before the row's own click, which changes the screen and the mark.
  tabs.addEventListener("click", (event) => {
    const row = event.target.closest(".menu-panel .menu-row");
    if (row) {
      slide(row);
    }
  }, true);

  // An entry chosen by the keyboard gives the focus to the screen it opens (#3250), or Tab would walk the rest of the menu first.
  // After the row's own click: one that asked something in a dialog has the focus there, and keeps it; a phone's drawer that
  // closed has just given it to the menu button.
  tabs.addEventListener("click", (event) => {
    const leads = event.target.closest("[data-tab], [data-kind], #menu-profile, #menu-settings, #foot-settings") || (barred() && event.target.closest("#menu-account"));
    if (leads && event.detail === 0 && (tabs.contains(doc.activeElement) || doc.activeElement === doc.getElementById("menu"))) {
      deps.toContent();
    }
  });

  tabs.addEventListener("pointerdown", (event) => {
    const row = event.target.closest(".menu-row, .menu-account, .foot-button");
    if (!row || calm()) {
      return;
    }
    row.setAttribute("data-pressed", "");
    const off = new win.AbortController();
    for (const end of ["pointerup", "pointercancel"]) {
      doc.addEventListener(end, () => {
        off.abort();
        setTimeout(() => row.removeAttribute("data-pressed"), PRESSED_MS);
      }, { capture: true, signal: off.signal });
    }
  });

  // What the foot opens, the account's menu or the bar's themes, opened or shut; shut, the focus that was in it goes back to what
  // opened it. Answers whether anything changed.
  const opens = () => (barred() ? [themeButton, themes] : [account, sheet]);
  function unfold(on, { focus = true } = {}) {
    const [opener, held] = opens();
    if (on === held.hasAttribute("data-open")) {
      return false;
    }
    const inside = held.contains(doc.activeElement);
    held.toggleAttribute("data-open", on);
    opener.setAttribute("aria-expanded", String(on));
    if (!on && inside && focus) {
      opener.focus({ preventScroll: true });
    }
    // Off the keyboard's path at once, not when it has faded.
    held.toggleAttribute("inert", !on);
    // The bar's choices come before their button in the page, so the keyboard would pass them by: the focus goes to the one in force.
    if (on && held === themes) {
      (themes.querySelector('[aria-pressed="true"]') || themes.querySelector("button")).focus({ preventScroll: true });
    }
    return true;
  }
  const turn = () => unfold(!opens()[1].hasAttribute("data-open"));
  // The setting changed: what was open is shut, and the account says it opens a menu only when it does.
  function footed() {
    for (const [opener, held] of [[account, sheet], [themeButton, themes]]) {
      held.removeAttribute("data-open");
      held.setAttribute("inert", "");
      opener.setAttribute("aria-expanded", "false");
    }
    if (barred()) {
      account.removeAttribute("aria-expanded");
      account.removeAttribute("aria-controls");
    } else {
      account.setAttribute("aria-controls", sheet.id);
    }
  }
  footed();
  doc.addEventListener("nereus-prefs", (event) => {
    if (event.detail?.name === "account") {
      footed();
    }
  });
  account.addEventListener("click", () => (barred() ? deps.go("#/profile") : turn()));
  themeButton.addEventListener("click", turn);
  themes.addEventListener("click", (event) => {
    if (event.target.closest("[data-theme-choice]")) {
      unfold(false);
    }
  });
  for (const id of ["menu-profile", "menu-settings", "menu-signout"]) {
    doc.getElementById(id).addEventListener("click", () => unfold(false));
  }
  doc.addEventListener("focusin", (event) => {
    if (!foot.contains(event.target)) {
      unfold(false, { focus: false });
    }
  });
  doc.addEventListener("pointerdown", (event) => {
    if (!foot.contains(event.target)) {
      unfold(false);
    }
  }, true);

  // ---- The pointer on the button (from 600 px, the menu away): only a mouse can leave, so only a mouse shows it.
  function peek(on) {
    clearTimeout(leaving);
    if (on === peeks()) {
      return;
    }
    if (on) {
      open = here();
      draw();
    } else {
      unfold(false);
      if (tabs.contains(doc.activeElement) && nav.menu() === "away") {
        pin.focus({ preventScroll: true });
      }
    }
    root.toggleAttribute("data-peek", on);
    deps.peeked();
  }
  pin.addEventListener("pointerenter", (event) => {
    if (event.pointerType === "mouse" && nav.place() === "away") {
      peek(true);
    }
  });
  tabs.addEventListener("pointerenter", () => clearTimeout(leaving));
  tabs.addEventListener("pointerleave", (event) => {
    clearTimeout(leaving);
    if (peeks() && event.pointerType === "mouse") {
      leaving = setTimeout(() => peek(false), LEAVE_MS);
    }
  });
  // Pinned, put away or moved by the window's width: nothing is shown by the pointer any more.
  doc.addEventListener("nereus-nav", () => peek(false));
  // A press outside, by any pointer, puts away what covers the screen from 600 px.
  doc.addEventListener("pointerdown", (event) => {
    if (!phone() && !tabs.contains(event.target)) {
      peek(false);
    }
  }, true);

  // One step back (Escape): the account's menu, then what the pointer showed. Answers whether there was one: an open area is no step
  // of its own, since the menu shows with one.
  function back() {
    if (unfold(false)) {
      return true;
    }
    if (peeks()) {
      peek(false);
      return true;
    }
    return false;
  }

  // The phone's drawer opened or closed. It opens with the area of the open screen expanded and the focus on its entry.
  function opened(on) {
    unfold(false);
    if (on) {
      open = here();
      draw();
      const entry = [...tabs.querySelectorAll('[aria-current="page"]')].find((each) => !each.hidden && !foot.contains(each)) || [...areas.values()].map((each) => each.button)[0];
      if (entry) {
        entry.focus({ preventScroll: true });
        entry.scrollIntoView({ block: "nearest" });
      }
    } else {
      // An entry chosen puts away the menu shown by the pointer too, which would cover the screen it opened.
      peek(false);
    }
    watch(on);
  }

  // A browser that gives its Back to the page (CloseWatcher, Chrome on Android) shuts the account's menu, then the drawer; any
  // other leaves the page as before, and the shell closes the drawer on the way.
  function watch(on) {
    if (watcher) {
      watcher.destroy();
      watcher = null;
    }
    if (on && typeof win.CloseWatcher === "function") {
      watcher = new win.CloseWatcher();
      watcher.addEventListener("close", () => {
        watcher = null;
        if (unfold(false)) {
          watch(true);
        } else {
          deps.close();
        }
      });
    }
  }

  // The installed Reefs' read failed: the menu says so under its areas, and again() reads them once more. null takes it away.
  function failed(again) {
    const old = doc.getElementById("menu-failed");
    const held = Boolean(old) && old.contains(doc.activeElement);
    if (old) {
      old.remove();
    }
    if (again) {
      const line = make("div", "menu-failed");
      line.id = "menu-failed";
      line.setAttribute("role", "status");
      const retry = words(make("button", "menu-retry"), () => say("retry"));
      retry.type = "button";
      retry.addEventListener("click", again);
      line.append(words(make("p", ""), () => say("reefsUnread")), retry);
      foot.before(line);
      if (held) {
        retry.focus({ preventScroll: true });
      }
    } else if (held) {
      const first = [...areas.values()][0];
      (first ? first.button : pin).focus({ preventScroll: true });
    }
  }

  return {
    // A Reef of the menu, before arrange(): { area, title, icon, kinds }.
    reef: (id, found) => reefs.set(id, found),
    drop, arrange,
    // Where the person is: a destination's id and, in a Reef with kinds, the kind.
    mark: (id, kind = "") => {
      current = { id, kind };
      // The kind touched is shown, or the person left its address before its screen answered.
      if (asked && ((asked.id === id && asked.kind === kind) || gone())) {
        asked = null;
      }
      follow();
      draw();
    },
    // What waits for the person by destination, a Map; painter(indicator, count) draws one.
    counted: (found, painter) => {
      [counts, paint] = [found, painter];
      draw();
    },
    opened, back, failed,
    // The mark on its way to the entry touched, a promise; null once it landed.
    landed: () => landing,
    redraw: () => written.forEach((write) => write()),
  };
}
