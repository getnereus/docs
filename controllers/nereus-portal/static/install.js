// The install prompt (#2894, spec 0017 "The PWA, phone and desktop"): the portal is installable (manifest.webmanifest, sw.js), and
// Chromium offers it with a beforeinstallprompt event. This keeps the event (preventDefault: no banner of the browser's, none of
// our own), and the profile's This session offers "Install the portal" only while one is kept and the portal is not running
// installed; the person's click calls its prompt(), once, and the offer goes after the choice or once the portal is installed
// (appinstalled). Safari and Firefox fire no such event, so nothing is ever offered there. A classic script loaded in <head>
// without defer, as prefs.js (the CSP allows no inline script), so its listener is there before the browser fires the event;
// app.js hands window.nereusInstall to the profile. The decision is pure; the whole has a node test (test_install.mjs).
(function (win) {
  // Shown only while an event is kept and the portal runs in a browser's tab, not installed.
  function decide(state) {
    return Boolean(state && state.kept) && !(state && state.standalone);
  }

  let kept = null;
  let asking = false;
  const listeners = new Set();

  function standalone() {
    const media = typeof win.matchMedia === "function" && win.matchMedia("(display-mode: standalone)").matches;
    return Boolean(media || (win.navigator && win.navigator.standalone === true));
  }

  function changed() {
    for (const listener of [...listeners]) {
      try {
        listener();
      } catch (error) {
        // One listener's failure never stops the others.
      }
    }
  }

  function drop() {
    kept = null;
    asking = false;
    changed();
  }

  win.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    kept = event;
    asking = false;
    changed();
  });
  win.addEventListener("appinstalled", drop);

  // The person's click: the browser's prompt, once per event; the outcome ("accepted", "dismissed", "failed"), or null when
  // there is nothing to prompt or the browser is already asking.
  async function install() {
    if (!kept || asking) {
      return null;
    }
    const event = kept;
    asking = true;
    try {
      await event.prompt();
      const choice = await event.userChoice;
      return (choice && choice.outcome) || "dismissed";
    } catch (error) {
      return "failed";
    } finally {
      // An event prompts once: the offer goes whatever the person chose.
      if (kept === event) {
        drop();
      }
    }
  }

  win.nereusInstall = {
    decide,
    offered: () => decide({ kept: Boolean(kept), standalone: standalone() }),
    install,
    // fn runs on every change of the offer; the returned function stops it.
    onChange(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
  };
})(window);
