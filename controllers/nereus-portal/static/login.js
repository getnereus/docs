// The silent return (spec 0008, #1256): the tokens live in memory only, so a new load of the portal (a new tab, a
// reload, the installed app reopened) finds no user. It then tries a login that shows nothing, prompt=none, which
// Keycloak answers at once: a code while its session lives, login_required when none does. Plain functions, run by
// app.js and by test_login.mjs in node.

// Set in the tab's sessionStorage before the silent redirect, cleared by a login that works: one attempt per tab, so a
// refusal never loops.
export const SILENT_KEY = "nereus.silentTried";

// The answers of prompt=none that only say "nobody is signed in here": the start screen, with no error line.
const QUIET = new Set(["login_required", "interaction_required", "consent_required"]);

function read(storage) {
  try {
    return storage.getItem(SILENT_KEY) !== null;
  } catch {
    return true; // storage blocked: never risk a loop
  }
}

// The pages that never try it: /callback (the login's own answer), /signed-out (a sign-out stays a sign-out) and the
// invitation's accept screen (#2890), whose token would cross the redirect in the login's state and whose card shows
// before any sign-in.
const NEVER = new Set(["/callback", "/signed-out", "/invitations/accept"]);

// Whether this load tries the silent login, marking the attempt when it does. Never on a page of NEVER, never with a
// user, never twice in a tab, never offline (the service worker's cached shell).
export function silentLogin({ path, user, storage, online }) {
  if (NEVER.has(path) || (user && !user.expired) || !online || read(storage)) {
    return false;
  }
  try {
    storage.setItem(SILENT_KEY, "1");
  } catch {
    return false;
  }
  return true;
}

// A login that worked: the next load of the tab may try again after a sign-out elsewhere ends Keycloak's session.
export function signedInOnce(storage) {
  try {
    storage.removeItem(SILENT_KEY);
  } catch {
    // nothing to clear
  }
}

// An error of signinRedirectCallback that is only Keycloak saying no session lives (oidc-client-ts's ErrorResponse).
export function quietRefusal(error) {
  return Boolean(error) && QUIET.has(error.error);
}
