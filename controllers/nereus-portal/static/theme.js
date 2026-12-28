// The portal's theme (#2357, #3467): automatic (the device's scheme) or one theme of THEMES, the only list of them, chosen in
// the portal and kept in this browser (localStorage nereus.theme, like nereus.language). Settings and the NDS read the list
// from window.nereusTheme.themes, so a theme is added with a stylesheet (themes/<id>.css) and a line below, nowhere else.
// A classic script loaded in <head> without defer, so the theme is on <html> before the first paint (the CSP allows no inline
// script). It always sets data-theme-shown (the theme shown, also under automatic, which the stylesheets are scoped to) and
// color-scheme (the theme's base) on <html>; it sets data-theme only for a forced theme (a choice, or a preview); it points both theme-color tags at
// the theme's status bar colour (the PWA's status bar), and fires nereus-theme on the document on every change of the theme
// shown: a choice, or the device's scheme while automatic. app.js draws the controls and passes the theme to the reefs'
// screens; this file knows nothing of them.
(function (win) {
  const KEY = "nereus.theme";
  // The themes, in the order Settings offers them. id: the choice kept and the name of the
  // stylesheet's scope; name: its label (names: the label in another language, when it has one); base: the device's scheme
  // it stands for, which Automatic follows (the FIRST theme of a base is the one Automatic shows) and the browser's
  // color-scheme; bar: the colour of the status bar (the page colour of the theme); sheet: its stylesheet, a path
  // relative to the static files (see BASE).
  const THEMES = [
    { id: "light", name: "Light", base: "light", bar: "#fafafa", sheet: "themes/light.css" },
    { id: "dark", name: "Dark", base: "dark", bar: "#000000", sheet: "themes/dark.css" },
  ].filter(listable);
  // A line that is not a plain theme is dropped: an id that is a word (it goes into an attribute and a selector), a base that
  // is a scheme, and a stylesheet that is a relative path under the static files (never a URL, never up a folder).
  function listable(theme) {
    return /^[a-z][a-z0-9-]*$/.test(theme.id) && (theme.base === "light" || theme.base === "dark") &&
      /^[a-z0-9][a-z0-9._\/-]*$/.test(theme.sheet) && !theme.sheet.includes("..");
  }
  const CHOICES = ["auto", ...THEMES.map((theme) => theme.id)];
  const doc = win.document;
  const device = win.matchMedia("(prefers-color-scheme: light)");

  // The one base every sheet is resolved against: the folder this script was loaded from, today the portal's own origin
  // (or, in the NDS, the portal's folder of the docs site). When the static files move to a CDN, this base and the CSP's
  // style-src change, never the list. The portal's version (?v=, #1911) on this script goes on each sheet.
  const script = doc.currentScript;
  const BASE = script && script.src ? new win.URL(".", script.src).href : "/";
  const VERSION = script && script.src ? new win.URL(script.src).search : "";

  // Every sheet is scoped to its own theme, so all of them load at once and a change of theme needs no wait. While the
  // page is parsed they are written with the parser (document.write), which blocks the first paint until they are in, so
  // the first paint is already in the theme shown; later (a script run after the parse) they are plain links.
  function load() {
    for (const theme of THEMES) {
      const href = new win.URL(theme.sheet, BASE).href + VERSION;
      // Written with the parser only from the classic script that is being parsed now (not async, not a late run).
      if (script && !script.async && doc.readyState === "loading" && typeof doc.write === "function") {
        doc.write(`<link rel="stylesheet" href="${href}" data-theme-sheet="${theme.id}">`);
      } else if (doc.head && doc.createElement) {
        const link = doc.createElement("link");
        link.rel = "stylesheet";
        link.href = href;
        link.setAttribute("data-theme-sheet", theme.id);
        link.setAttribute("blocking", "render");
        doc.head.append(link);
      }
    }
  }

  function kept() {
    try {
      const value = win.localStorage.getItem(KEY);
      return CHOICES.includes(value) ? value : "auto";
    } catch (error) {
      // Storage blocked (a private window): automatic. A theme no longer in the list is automatic too.
      return "auto";
    }
  }

  let choice = kept();
  let previewed = null;

  const find = (id) => THEMES.find((theme) => theme.id === id);

  // Automatic: the first theme whose base is the device's scheme (a list with none of that base shows its first).
  function automatic() {
    const base = device.matches ? "light" : "dark";
    return THEMES.find((theme) => theme.base === base) || THEMES[0];
  }

  function current() {
    return find(previewed || choice) || automatic();
  }

  const shown = () => current().id;
  const base = () => current().base;

  function show() {
    const root = doc.documentElement;
    const theme = current();
    root.setAttribute("data-theme-shown", theme.id);
    if (root.style) {
      root.style.colorScheme = theme.base;
    }
    // data-theme names a forced theme (a choice, or a preview); Automatic leaves it off.
    const forced = previewed || (choice === "auto" ? null : choice);
    if (forced) {
      root.setAttribute("data-theme", forced);
    } else {
      root.removeAttribute("data-theme");
    }
    // Automatic keeps each tag's own scheme (its media), the bar of the theme Automatic shows for it; a forced choice gives
    // both the chosen theme's colour.
    for (const meta of doc.querySelectorAll('meta[name="theme-color"]')) {
      const scheme = /light/.test(meta.getAttribute("media") || "") ? "light" : "dark";
      const own = !forced ? THEMES.find((item) => item.base === scheme) || theme : theme;
      meta.setAttribute("content", own.bar);
    }
    doc.dispatchEvent(new win.CustomEvent("nereus-theme", { detail: { choice, theme: theme.id, base: theme.base } }));
  }

  function choose(next) {
    if (!CHOICES.includes(next)) {
      return;
    }
    choice = next;
    previewed = null;
    try {
      win.localStorage.setItem(KEY, choice);
    } catch (error) {
      // Not kept: the choice still holds for this page.
    }
    show();
  }

  // Shows a theme without keeping it (the NDS's frames and picker): for this page only.
  function preview(id) {
    previewed = find(id) ? id : null;
    show();
  }

  device.addEventListener("change", () => {
    if (choice === "auto") {
      show();
    }
  });

  win.nereusTheme = {
    themes: THEMES,
    choices: CHOICES,
    choice: () => choice,
    shown,
    base,
    choose,
    // The choice after this one, in the list's order (the button beside PT | EN, #4583).
    next: () => CHOICES[(CHOICES.indexOf(choice) + 1) % CHOICES.length],
    preview,
  };
  load();
  show();
})(window);
