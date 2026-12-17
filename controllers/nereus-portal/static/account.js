// The portal's account (#2024): who is signed in, read from GET /v1/me, as the avatar and the profile say it (#2952). Pure:
// no DOM, so node tests it (test_account.mjs); app.js draws.

// The group the Nereus API already treats as the platform's administrators (api/server.py, ADMINS).
const ADMINS = "nereus-admins";
const PROVIDERS = { google: "Google", github: "GitHub", microsoft: "Microsoft" };

// The avatar's initials: the first letters of the first two words of the name, else of the e-mail, else of the subject.
export function initials(person) {
  const words = String(person.name || person.email || person.sub || "?").split(/[\s@._-]+/).filter(Boolean);
  return words.slice(0, 2).map((word) => [...word][0]).join("").toUpperCase() || "?";
}

// The role, from the groups only (owner, 2026-11-21): "admin" for nereus-admins, else none. Rights per reef, from the
// authorization reef, come later.
export function role(groups) {
  return Array.isArray(groups) && groups.includes(ADMINS) ? "admin" : null;
}

// How the person signed in: the identity provider's name (the ones the portal knows, else as the token gives it), or
// null when the token names none, and the issuer's host.
export function signedInWith(person, issuer) {
  const provider = person.identityProvider;
  return { provider: provider ? PROVIDERS[provider] || provider : null, host: new URL(issuer).host };
}

// The instance's address (#2045): the host the Nereus API is published at and the line that signs the CLI in, from the
// Installation's url in GET /v1/status; null when the instance has none (no Gateway, only port-forward).
export function instance(installation) {
  const url = installation && installation.url;
  return url ? { host: new URL(url).host, login: `nereus login ${url}` } : null;
}
