// The portal's notifications (#2149): the switch in the account sheet that subscribes this device to Web Push with the
// VAPID public key from /config.json, and the same subscribe a reef's screen asks for in context (#2218). Pure but for the
// browser objects it is given (navigator, Notification, storage, the api of screens.js bound()), so node tests it
// (test_push.mjs); app.js draws.
//
// What a person sees, as a state: "unsupported" (the browser has no service worker, PushManager or Notification),
// "not-set-up" (/config.json has no vapidPublicKey: no webpush Nereid), "install-first" (iOS and iPadOS deliver Web Push
// only to a PWA on the home screen, 16.4 or later), "denied" (the browser's permission is blocked: only its settings
// change that), "off" and "on".

export const KEY = "nereus-push-subscription";
export const PATH = "/v1/notifications/subscriptions";

// The results of a subscribe, the ones the nereus-subscribe event's detail.done resolves to (see subscribeEvent).
export const RESULTS = ["granted", "denied", "default", "unsupported", "not-set-up", "install-first", "failed"];

// The VAPID public key (base64url) as the bytes applicationServerKey takes.
export function decodeKey(text) {
  const padded = String(text).replace(/-/g, "+").replace(/_/g, "/");
  const binary = atob(padded + "=".repeat((4 - (padded.length % 4)) % 4));
  return Uint8Array.from(binary, (char) => char.charCodeAt(0));
}

// A short label for the Subscription's agent, such as "Chrome on Android", from the user agent; the Subscription's list
// shows it, so a person tells their devices apart. Never the user agent itself.
export function deviceLabel(userAgent) {
  const agent = String(userAgent || "");
  const system = /Android/i.test(agent) ? "Android"
    : /iPhone|iPad|iPod/i.test(agent) ? "iOS"
    : /Windows/i.test(agent) ? "Windows"
    : /Mac OS X|Macintosh/i.test(agent) ? "macOS"
    : /CrOS/i.test(agent) ? "ChromeOS"
    : /Linux|X11/i.test(agent) ? "Linux"
    : null;
  const browser = /Edg\//i.test(agent) ? "Edge"
    : /OPR\/|Opera/i.test(agent) ? "Opera"
    : /SamsungBrowser/i.test(agent) ? "Samsung Internet"
    : /Firefox|FxiOS/i.test(agent) ? "Firefox"
    : /Chrome|CriOS|Chromium|HeadlessChrome/i.test(agent) ? "Chrome"
    : /Safari/i.test(agent) ? "Safari"
    : null;
  if (browser && system) {
    return `${browser} on ${system}`;
  }
  return browser || system || "Browser";
}

// iOS and iPadOS, also an iPad that says it is a Mac (touch points).
export function isIos(navigator) {
  return /iPhone|iPad|iPod/i.test(navigator.userAgent || "") || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
}

// Why this device cannot subscribe now, or null: the iOS case first, since Safari there hides PushManager and Notification
// until the portal is installed.
export function blocked({ navigator, Notification, config, standalone }) {
  if (isIos(navigator) && !standalone) {
    return "install-first";
  }
  if (!navigator.serviceWorker || typeof Notification === "undefined" || typeof globalThis.PushManager === "undefined") {
    return "unsupported";
  }
  if (!config || !config.vapidPublicKey) {
    return "not-set-up";
  }
  return null;
}

// The notifications of one signed-in person on one device. deps: navigator, Notification, config (/config.json), api
// (screens.js bound()), storage (localStorage), person (the token's sub), standalone (the display mode is standalone).
export function notifications(deps) {
  const { navigator, Notification, config, api, storage } = deps;
  // The Subscription this device holds is kept with the person it belongs to (the token's sub): on a shared device, another
  // person's switch never reads it as theirs.
  // What the device holds: nothing, this person's Subscription (the name), or something not provably theirs: another
  // person's, or a value that is unparseable or ownerless, all foreign.
  const raw = () => {
    try {
      return storage.getItem(KEY);
    } catch (error) {
      return null;
    }
  };
  const stored = () => {
    const text = raw();
    if (text === null || text === undefined) {
      return null;
    }
    try {
      const found = JSON.parse(text);
      return found && typeof found.name === "string" && typeof found.sub === "string" ? found : { foreign: true };
    } catch (error) {
      return { foreign: true };
    }
  };
  const mine = () => {
    const found = stored();
    return found && !found.foreign && found.sub === deps.person ? found.name : null;
  };
  const keep = (name) => {
    try {
      if (name) {
        storage.setItem(KEY, JSON.stringify({ name, sub: deps.person }));
      } else {
        storage.removeItem(KEY);
      }
    } catch (error) {
      // Not kept: the Subscription stays on the server until the person deletes it from the CLI.
    }
  };
  const why = () => blocked({ navigator, Notification, config, standalone: deps.standalone });
  const registration = () => navigator.serviceWorker.ready;
  const current = async () => (await registration()).pushManager.getSubscription();

  // A push subscription left by another person on this device is unsubscribed in the browser, so their pushes stop
  // arriving here. Their Subscription on the server is theirs, not deletable by this person: it stays there until its
  // person removes it (the webpush Nereid marks it Failed when its endpoint answers 404 or 410, and deletes nothing, #2662).
  async function settle() {
    if (stored() === null || mine()) {
      return;
    }
    const subscription = await current();
    if (subscription) {
      await subscription.unsubscribe();
    }
    // The marker goes only once the browser's subscription is gone: a failure leaves it, and the next call tries again.
    keep(null);
  }

  // Before the person signs out: the device is unsubscribed first (so pushes stop even when the sign-out does not wait for
  // the rest), then their Subscription is deleted, best effort, never throwing.
  async function leave() {
    const name = mine();
    const held = stored() !== null;
    try {
      if (held) {
        const subscription = await current();
        if (subscription) {
          await subscription.unsubscribe();
        }
      }
    } catch (error) {
      // Best effort: the sign-out goes on.
    }
    if (name) {
      await api.delete(`${PATH}/${encodeURIComponent(name)}`).catch(() => null);
    }
    keep(null);
  }

  // Whether the Subscription this device holds is one the push service dropped (status.phase Failed, #2662). A Subscription
  // that cannot be read (offline, 404) is not: the switch keeps what the browser says.
  async function dropped(name) {
    try {
      const response = await api.get(`${PATH}/${encodeURIComponent(name)}`);
      const found = response.ok ? await response.json() : null;
      return Boolean(found && found.object && found.object.status && found.object.status.phase === "Failed");
    } catch (error) {
      return false;
    }
  }

  // The switch's state: a blocked reason, "denied", else "on" when this device has a push subscription the portal kept the
  // Subscription's name of and the push service has not dropped, "off" otherwise. A dropped one is forgotten here (the person
  // removes its red card on the Devices screen), so the next subscribe makes a fresh one; the choice is to ask again, not to
  // subscribe on its own.
  async function state() {
    const reason = why();
    if (reason) {
      return reason;
    }
    if (Notification.permission === "denied") {
      return "denied";
    }
    try {
      await settle();
      if (!mine() || !(await current())) {
        return "off";
      }
      if (await dropped(mine())) {
        keep(null);
        return "off";
      }
      return "on";
    } catch (error) {
      return "off";
    }
  }

  // Asks the permission, subscribes the device with the VAPID key and creates the Subscription. Resolves to one of RESULTS:
  // "granted" once the device is subscribed, "denied" or "default" as the permission answered, a blocked reason, or
  // "failed" (the push service or the API refused; nothing is left half done).
  async function subscribe() {
    const reason = why();
    if (reason) {
      return reason;
    }
    try {
      // The nereus-subscribe event may come before the first state(): settle what another person left first.
      await settle();
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        return permission === "denied" ? "denied" : "default";
      }
      const found = await registration();
      // A browser subscription that is not provably this person's goes first, so the browser makes a fresh endpoint (and
      // one made with an older VAPID key no longer makes subscribe throw); if it cannot be removed, nothing is subscribed.
      const existing = await found.pushManager.getSubscription();
      if (existing && !mine()) {
        await existing.unsubscribe();
      }
      const subscription = await found.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: decodeKey(config.vapidPublicKey) });
      const { endpoint, keys } = subscription.toJSON();
      const response = await api.post(PATH, { agent: deviceLabel(navigator.userAgent), endpoint, keys: { p256dh: keys.p256dh, auth: keys.auth } });
      const name = response.ok ? ((await response.json()).object || {}).metadata?.name : null;
      if (!name) {
        await subscription.unsubscribe().catch(() => false);
        return "failed";
      }
      const before = mine();
      keep(name);
      if (before && before !== name) {
        await api.delete(`${PATH}/${encodeURIComponent(before)}`).catch(() => null);
      }
      return "granted";
    } catch (error) {
      return "failed";
    }
  }

  // Deletes the Subscription and unsubscribes the device. Resolves to the new state; "on" again when the API refused the
  // delete (a Subscription left on the server would still be pushed to).
  async function unsubscribe() {
    try {
      const name = mine();
      if (name) {
        const response = await api.delete(`${PATH}/${encodeURIComponent(name)}`);
        if (!response.ok && response.status !== 404) {
          return "on";
        }
        keep(null);
      }
      const subscription = await current();
      if (subscription) {
        await subscription.unsubscribe();
      }
    } catch (error) {
      return "on";
    }
    return "off";
  }

  return { state, subscribe, unsubscribe, leave, name: mine };
}

// The shell's contract for a reef's screen (#2218): to ask the person for notifications in context, the screen dispatches
//   element.dispatchEvent(new CustomEvent("nereus-subscribe", { bubbles: true, composed: true, detail: {} }));
// The portal listens on the document and, synchronously, sets `event.detail.done` to a Promise that resolves (never
// rejects) to one of RESULTS: "granted" (the device is subscribed), "denied" or "default" (the permission as the browser
// answered), "unsupported", "not-set-up", "install-first" (as the switch in the account sheet says them) or "failed". It
// runs exactly the switch's subscribe, and the switch shows the new state. The screen reads detail.done right after the
// dispatch: `const result = await event.detail.done`. A screen never sees the key, the endpoint or the Subscription.
export function subscribeEvent(event, run) {
  if (event.detail && typeof event.detail === "object") {
    event.detail.done = Promise.resolve().then(run).catch(() => "failed");
  }
}

// The shell's second contract for a reef's screen (#2662, the Devices screen): to know this device, the screen dispatches
//   element.dispatchEvent(new CustomEvent("nereus-device", { bubbles: true, composed: true, detail: { action: "state" } }));
// with detail.action "state" (only ask), "unsubscribe" (turn this device's notifications off first), "count-on" or "count-off"
// (#2666), or "sign-out" (#2952: the profile's Devices tab signs the person out of this device; the answer is null). The portal listens on the
// document and, synchronously, sets `event.detail.done` to a Promise that resolves (never rejects) to { state, name }: the switch's
// state (on, off, denied, unsupported, not-set-up, install-first) and the name of the Subscription this device holds, or null.
// `run(action)` does it; an action that is neither is only asked. When `run` throws, the Promise resolves to null (never
// rejects): the screen reads that as no answer. A screen never sees the key, the endpoint or the keys.
export const DEVICE_ACTIONS = ["state", "unsubscribe", "count-on", "count-off", "sign-out"];

export function deviceEvent(event, run) {
  if (event.detail && typeof event.detail === "object") {
    const action = DEVICE_ACTIONS.includes(event.detail.action) ? event.detail.action : "state";
    event.detail.done = Promise.resolve().then(() => run(action)).catch(() => null);
  }
}
