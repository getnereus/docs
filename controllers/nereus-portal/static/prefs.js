// The settings of the profile's Preferences kept here (#2951): Density (the row height of every Split), Open the first
// item (a Split side by side opens with its first item chosen), Clock (12 or 24 hours, else the language's own) Live
// updates (lists read again every 30 seconds while visible) and Your account in the menu (#4374: a small menu over it, or a bar); and
// Zebra rows, on until turned off in a data table's Display options (#4692, #4836, data-table.js). Each is kept in this browser (localStorage nereus.density,
// nereus.first-item, nereus.clock, nereus.live, nereus.account, nereus.zebra): no store holds them for the account yet. A classic script loaded in
// <head> without defer, as nav.js and theme.js (the CSP allows no inline script): it sets data-density, data-first-item,
// data-clock, data-live, data-account and data-zebra on <html> before the first paint, and fires nereus-prefs on the document on every change.
// split.js reads data-density and data-first-item for every Split, a Reef's too; app.js reads the clock and live updates.
(function (win) {
  const KNOWN = {
    density: { key: "nereus.density", attribute: "data-density", values: ["comfortable", "compact"] },
    first: { key: "nereus.first-item", attribute: "data-first-item", values: ["on", "off"] },
    // "" is the language's own clock.
    clock: { key: "nereus.clock", attribute: "data-clock", values: ["", "12", "24"] },
    live: { key: "nereus.live", attribute: "data-live", values: ["on", "off"] },
    // What the account at the menu's foot is: a small menu over it, or a bar with the theme and Settings beside it.
    account: { key: "nereus.account", attribute: "data-account", values: ["menu", "bar"] },
    zebra: { key: "nereus.zebra", attribute: "data-zebra", values: ["on", "off"] },
  };
  const doc = win.document;
  const current = {};

  function kept(found) {
    try {
      const value = win.localStorage.getItem(found.key);
      return found.values.includes(value) ? value : found.values[0];
    } catch (error) {
      // Storage blocked (a private window): as on a first visit.
      return found.values[0];
    }
  }

  function get(name) {
    return Object.hasOwn(KNOWN, name) ? current[name] : undefined;
  }

  function set(name, value) {
    const found = Object.hasOwn(KNOWN, name) ? KNOWN[name] : null;
    if (!found || !found.values.includes(value)) {
      return;
    }
    try {
      win.localStorage.setItem(found.key, value);
    } catch (error) {
      // Not kept: the choice still holds for this page.
    }
    current[name] = value;
    doc.documentElement.setAttribute(found.attribute, value);
    doc.dispatchEvent(new win.CustomEvent("nereus-prefs", { detail: { name, value } }));
  }

  // The options a time of day is written with: none for the language's own clock, else hour12.
  function hours() {
    return current.clock ? { hour12: current.clock === "12" } : {};
  }

  for (const [name, found] of Object.entries(KNOWN)) {
    current[name] = kept(found);
    doc.documentElement.setAttribute(found.attribute, current[name]);
  }
  win.nereusPrefs = { names: Object.keys(KNOWN), values: (name) => [...KNOWN[name].values], get, set, hours };
})(window);
