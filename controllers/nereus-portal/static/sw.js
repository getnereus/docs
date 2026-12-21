// The portal's service worker (spec 0008): it caches only the app's shell, the static files below, and answers from
// the network first, so a new version shows at once. /v1/*, /config.json and the login never go through the cache, nor
// do the screens of other reefs (/reefs/<reef>/ui/*, ADR 0022): the worker leaves them to the network, answered with
// Cache-Control no-cache, so a new version of a reef's screen shows on the next load.
// It also shows each push (#2149): the webpush Nereid sends {title, text, url, kind, tag}; a decision (kind "decision")
// gets Approve and Reject buttons and raises the app's badge (#2666), which only open the approval with ?action=approve or ?action=reject after the hash,
// never decide anything: the person decides on the screen. A tap opens the url only on the portal's own origin.
"use strict";

const CACHE = "nereus-portal-shell-31";
// The switch "Count on Approvals" and the last total, which the page mirrors here (badge.js): the worker has no localStorage.
const PREFS = "nereus-prefs";
const PREFS_URL = "/prefs/count";

const SHELL = [
  "/",
  "/app.css",
  "/kit.css",
  "/theme.js",
  "/themes/light.css",
  "/themes/dark.css",
  "/nav.js",
  "/prefs.js",
  "/install.js",
  "/app.js",
  "/screens.js",
  "/icons.js",
  "/login.js",
  "/status.js",
  "/director.js",
  "/environments.js",
  "/wall-settings.js",
  "/split.js",
  "/actions.js",
  "/expiry.js",
  "/env-create.js",
  "/serves.js",
  "/settings.js",
  "/profile.js",
  "/jump.js",
  "/account.js",
  "/push.js",
  "/badge.js",
  "/accept.js",
  "/onboard.js",
  "/organizations.js",
  "/projects.js",
  "/teams.js",
  "/listview.js",
  "/listrow.js",
  "/state.js",
  "/item-header.js",
  "/switcher.js",
  "/context.js",
  "/vendor/oidc-client-ts-3.5.0.min.js",
  "/manifest.webmanifest",
  "/icons/honeycomb.svg",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE && key !== PREFS).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  const page = event.request.mode === "navigate";
  // The public pages, follow (/p/<code>) and a shared deck (/d/<link>), are not the app: they always come from the
  // network, never the cached shell.
  if (url.pathname.startsWith("/p/") || url.pathname.startsWith("/d/")) {
    return;
  }
  if (event.request.method !== "GET" || url.origin !== self.location.origin || !(page || SHELL.includes(url.pathname))) {
    return;
  }
  // A page of the app (/, /callback, /signed-out, /invitations/accept) is index.html: offline, the cached shell answers for it. A file comes
  // as /app.js?v=<version> (#1911): the shell holds it without the version.
  event.respondWith(fetch(event.request).catch(() => caches.match(page ? "/" : event.request, { ignoreSearch: true })));
});

// A push (#2149): the payload is JSON {title, text, url, kind, tag}; one that is not JSON still shows, its text as the body.
self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch (error) {
    data = { text: event.data ? event.data.text() : "" };
  }
  // JSON that is not an object (null, a string, a number): a string is the text, anything else nothing.
  if (typeof data === "string") {
    data = { text: data };
  } else if (!data || typeof data !== "object" || Array.isArray(data)) {
    data = {};
  }
  const decision = data.kind === "decision";
  const options = {
    body: typeof data.text === "string" ? data.text : "",
    icon: "/icons/icon-192.png",
    data: { url: typeof data.url === "string" ? data.url : "", kind: typeof data.kind === "string" ? data.kind : "note" },
    actions: decision ? [{ action: "approve", title: "Approve" }, { action: "reject", title: "Reject" }] : [],
  };
  // One Notification replaces its own earlier push.
  if (typeof data.tag === "string" && data.tag) {
    options.tag = data.tag;
  }
  const shown = self.registration.showNotification(typeof data.title === "string" && data.title ? data.title : "Nereus", options);
  event.waitUntil(decision ? Promise.all([shown, badge(data)]) : shown);
});

// A push that waits for the person's decision marks the app's badge (#2666): with the push's own count when it carries one, else with
// the Badging API's no-number form (a dot), never a guessed number; the page sets the exact count the next time it reads. Nothing
// when the switch is off or the browser has no Badging API; never rejects.
async function badge(data) {
  try {
    if (!self.navigator || typeof self.navigator.setAppBadge !== "function") {
      return;
    }
    const cache = await caches.open(PREFS);
    const found = await cache.match(PREFS_URL);
    const prefs = found ? await found.json() : {};
    if (prefs.on === false) {
      return;
    }
    if (Number.isInteger(data.count) && data.count >= 0) {
      await self.navigator.setAppBadge(data.count);
      await cache.put(PREFS_URL, new Response(JSON.stringify({ on: true, count: data.count })));
    } else {
      await self.navigator.setAppBadge();
    }
  } catch (error) {
    // The push is shown all the same.
  }
}

// Where a tap goes: the url when it is on this origin, else the portal's start; Approve and Reject add ?action=<it> to the
// hash (#/authorization/approvals/x?action=reject, read by the Approvals screen, #2218).
function target(url, action) {
  let found = new URL("/", self.location.origin);
  try {
    const asked = new URL(url, self.location.origin);
    if (asked.origin === self.location.origin) {
      found = asked;
    }
  } catch (error) {
    // Not a URL: the start.
  }
  if ((action === "approve" || action === "reject") && found.hash.startsWith("#/")) {
    found.hash = `${found.hash.split("?")[0]}?action=${action}`;
  }
  return found.href;
}

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const href = target((event.notification.data || {}).url, event.action);
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((open) => {
      // Never a projector or a follower (/p/, /d/): a tap must not navigate it away.
      const portal = open.find((client) => {
        const where = new URL(client.url);
        return where.origin === self.location.origin && !where.pathname.startsWith("/p/") && !where.pathname.startsWith("/d/");
      });
      if (portal) {
        // focus() then navigate(); navigate() rejects on a client this worker does not control: a new window then.
        return portal.focus()
          .then((focused) => (focused || portal).navigate(href))
          .catch(() => self.clients.openWindow(href));
      }
      return self.clients.openWindow(href);
    }),
  );
});
