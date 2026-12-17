// The portal's navigation mode (#2943, #2944): where the menu is, known before the first paint, so it does not jump on load.
// The window's width alone gives the menu's place (app.css): under 600 px a bar at the bottom or, with more than five
// destinations, a drawer (the mode, "bar" or "drawer": it follows the count of destinations, which only /v1/screens tells, so
// the mode of the last visit is kept in this browser, localStorage nereus.nav, and the count chooses it again once the API
// answers); from 600 px always at the side, a rail of icons; from 1200 px the person pins it open or folds it to the rail
// (the menu, "pinned" or "rail", kept in localStorage nereus.menu). Storage is a convenience: a first visit falls back to
// the bar and the pinned menu. A classic script loaded in <head> without defer, as theme.js (the CSP allows no inline
// script): it sets data-nav and data-menu on <html>, which app.css reads, and fires nereus-nav on the document when either
// changes. app.js lays the menu out; this file knows nothing of it.
(function (win) {
  const KEY = "nereus.nav";
  const MENU_KEY = "nereus.menu";
  const MODES = ["bar", "drawer"];
  const MENUS = ["pinned", "rail"];
  // The window's widths (#2944): the menu goes to the side at SIDE, and can be pinned from PINS.
  const SIDE = 600;
  const PINS = 1200;
  const doc = win.document;

  function kept(key, known) {
    try {
      const value = win.localStorage.getItem(key);
      return known.includes(value) ? value : known[0];
    } catch (error) {
      // Storage blocked (a private window): as on a first visit.
      return known[0];
    }
  }

  function keep(key, value) {
    try {
      win.localStorage.setItem(key, value);
    } catch (error) {
      // Not kept: the choice still holds for this page.
    }
  }

  let current = null;
  let menu = null;

  function show(next, nextMenu) {
    if (next === current && nextMenu === menu) {
      return;
    }
    current = next;
    menu = nextMenu;
    doc.documentElement.setAttribute("data-nav", current);
    doc.documentElement.setAttribute("data-menu", menu);
    doc.dispatchEvent(new win.CustomEvent("nereus-nav", { detail: { mode: current, menu } }));
  }

  function choose(next) {
    if (!MODES.includes(next)) {
      return;
    }
    keep(KEY, next);
    show(next, menu);
  }

  function pin(next) {
    if (!MENUS.includes(next)) {
      return;
    }
    keep(MENU_KEY, next);
    show(current, next);
  }

  // Where the menu is at a width (the window's, when none is given): "bar", "drawer", "rail" or "pinned".
  function place(width = win.innerWidth) {
    if (width < SIDE) {
      return current;
    }
    return width >= PINS ? menu : "rail";
  }

  win.nereusNav = { modes: MODES, menus: MENUS, side: SIDE, pins: PINS, mode: () => current, menu: () => menu, choose, pin, place };
  show(kept(KEY, MODES), kept(MENU_KEY, MENUS));
})(window);
