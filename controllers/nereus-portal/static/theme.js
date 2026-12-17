// The portal's theme (#2357): automatic (the device's scheme), light or dark, chosen in the portal and kept in this
// browser (localStorage nereus.theme, like nereus.language). A classic script loaded in <head> without defer, so the
// choice is on <html> before the first paint (the CSP allows no inline script). It sets data-theme on <html> only for a
// forced choice, points both theme-color tags at the chosen palette (the PWA's status bar), and fires nereus-theme on the
// document on every change of the theme shown: a choice, or the device's scheme while automatic. app.js draws the
// controls and passes the theme to the reefs' screens; this file knows nothing of them.
(function (win) {
  const KEY = "nereus.theme";
  const CHOICES = ["auto", "light", "dark"];
  // The page colour of each palette (app.css --page), the colour of the status bar.
  const BAR = { dark: "#000000", light: "#fafafa" };
  const doc = win.document;
  const device = win.matchMedia("(prefers-color-scheme: light)");

  function kept() {
    try {
      const value = win.localStorage.getItem(KEY);
      return CHOICES.includes(value) ? value : "auto";
    } catch (error) {
      // Storage blocked (a private window): automatic.
      return "auto";
    }
  }

  let choice = kept();

  function shown() {
    return choice === "auto" ? (device.matches ? "light" : "dark") : choice;
  }

  function apply() {
    const root = doc.documentElement;
    if (choice === "auto") {
      root.removeAttribute("data-theme");
    } else {
      root.setAttribute("data-theme", choice);
    }
    // Automatic keeps each tag's own scheme (its media); a forced choice gives both the chosen palette's colour.
    for (const meta of doc.querySelectorAll('meta[name="theme-color"]')) {
      const scheme = /light/.test(meta.getAttribute("media") || "") ? "light" : "dark";
      meta.setAttribute("content", BAR[choice === "auto" ? scheme : choice]);
    }
    doc.dispatchEvent(new win.CustomEvent("nereus-theme", { detail: { choice, theme: shown() } }));
  }

  function choose(next) {
    if (!CHOICES.includes(next)) {
      return;
    }
    choice = next;
    try {
      win.localStorage.setItem(KEY, choice);
    } catch (error) {
      // Not kept: the choice still holds for this page.
    }
    apply();
  }

  device.addEventListener("change", () => {
    if (choice === "auto") {
      apply();
    }
  });

  win.nereusTheme = {
    choices: CHOICES,
    choice: () => choice,
    shown,
    choose,
    next: () => CHOICES[(CHOICES.indexOf(choice) + 1) % CHOICES.length],
  };
  apply();
})(window);
