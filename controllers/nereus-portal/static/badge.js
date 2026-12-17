// The counts a reef's screen reports (#2666, ADR 0022 `nereus-count`): the small number on the screen's destination in the
// navigation, and the same total on the installed app's icon through the Badging API. Pure but for the browser objects it is given
// (storage, navigator, caches), so node tests it (test_badge.mjs); app.js draws.
//
// The switch "Count on Approvals" (the Devices screen, through `nereus-device`) is kept in this browser, per device (localStorage): it
// is about this screen. Off hides the number and clears the badge; nothing else changes. The service worker cannot read localStorage,
// so the same switch and the last total are mirrored to a cache it reads when a push of a decision arrives.

export const KEY = "nereus-count-badge";
export const PREFS = "nereus-prefs";
export const PREFS_URL = "/prefs/count";
// The screens (reef/element) mounted at start, so their count shows before the person opens them.
export const COUNTING = ["authorization/nereus-approvals"];

// A count as a whole number from 0, else null (a bad value never changes what is shown).
export function whole(value) {
  return Number.isInteger(value) && value >= 0 ? value : null;
}

// 1 to 99, then "99+": the bar's badge is small.
export const label = (count) => (count > 99 ? "99+" : String(count));

// deps: storage (localStorage), navigator, draw(source, count) (the number on a destination, 0 hides it), title(total) (the fallback
// where the browser has no Badging API), caches (the mirror for the service worker).
export function counter(deps) {
  const counts = new Map();
  const enabled = () => {
    try {
      return deps.storage.getItem(KEY) !== "off";
    } catch (error) {
      return true;
    }
  };
  const shown = (source) => (enabled() ? counts.get(source) || 0 : 0);
  const total = () => [...counts.keys()].reduce((sum, source) => sum + shown(source), 0);
  const badging = () => Boolean(deps.navigator && typeof deps.navigator.setAppBadge === "function");

  // Draws every destination and the app's icon; resolves to "badge" (the Badging API took it), "title" (the fallback) or "none".
  async function apply() {
    for (const source of counts.keys()) {
      deps.draw(source, shown(source));
    }
    const sum = total();
    mirror(sum);
    if (badging()) {
      try {
        if (sum > 0) {
          await deps.navigator.setAppBadge(sum);
        } else if (typeof deps.navigator.clearAppBadge === "function") {
          await deps.navigator.clearAppBadge();
        }
        return "badge";
      } catch (error) {
        // The browser refused (no permission, not installed): the title says it.
      }
    }
    if (deps.title) {
      deps.title(sum);
      return "title";
    }
    return "none";
  }

  function mirror(sum) {
    if (!deps.caches || typeof deps.caches.open !== "function") {
      return;
    }
    const body = JSON.stringify({ on: enabled(), count: sum });
    Promise.resolve()
      .then(() => deps.caches.open(PREFS))
      .then((cache) => cache.put(PREFS_URL, new Response(body)))
      .catch(() => {});
  }

  return {
    enabled,
    shown,
    total,
    apply,
    // A screen's count: a value that is not a whole number from 0 is left out.
    report(source, count) {
      const found = whole(count);
      if (found === null) {
        return Promise.resolve("none");
      }
      counts.set(source, found);
      return apply();
    },
    setEnabled(on) {
      try {
        if (on) {
          deps.storage.removeItem(KEY);
        } else {
          deps.storage.setItem(KEY, "off");
        }
      } catch (error) {
        // Not kept: the switch holds until the page reloads.
      }
      return apply();
    },
  };
}
