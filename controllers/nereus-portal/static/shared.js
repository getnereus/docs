// The public link of a deck (#1704, spec 0012): /d/<link>, no login, no app.js. Anyone with the link sees the
// Presentation's latest revision as the deck engine renders it, with no notes, and moves through it on their own: the
// page at /v1/presentations/links/<link>/deck goes into this one in the engine's own mode (every control, its keys, the
// step in the address), through follow.js's adopt(), and the engine is this origin's /deck.js. A link no Presentation has
// says so; one that expired says that, and neither is asked again.
//
// Under the portal's CSP (default-src 'self'): the deck's page has no inline script or style (the renderer's --split),
// and every text of this file reaches the page through textContent. Tested in node (controllers/nereus-portal/
// test_shared.mjs) and in headless Chromium (docs/presentations/tests/test_shared_browser.py).
import { adopt } from "./follow.js";

export const RETRY_MS = 5000;
const LINK = /^\/d\/([23456789ABCDEFGHJKMNPQRSTUVWXYZ]{26})$/;
const DECKS = "/v1/presentations/links/";
const TEXT = {
  en: { unknown: "This link opens no presentation.", expired: "This link expired: ask the speaker for a new one.", loading: "Loading the presentation…" },
  pt: { unknown: "Este link não abre nenhuma apresentação.", expired: "Este link expirou: peça um novo a quem apresenta.", loading: "Carregando a apresentação…" },
};

export const linkOf = (pathname) => (LINK.exec(String(pathname)) || [])[1] ?? null;

const wordsOf = (language) => TEXT[String(language || "en").toLowerCase().startsWith("pt") ? "pt" : "en"];

// The deck of the link in this page: "ok", "unknown", "expired" or "failed" (ask again later).
export async function open(env) {
  const link = linkOf(env.location.pathname);
  if (!link) {
    return "unknown";
  }
  let response;
  try {
    response = await env.fetch(DECKS + link + "/deck", { cache: "no-store" });
  } catch {
    return "failed";
  }
  if (response.status === 404) {
    return "unknown";
  }
  if (response.status === 410) {
    return "expired";
  }
  if (!response.ok) {
    return "failed";
  }
  return adopt(env, await response.text(), "view");
}

export function run(env) {
  const words = wordsOf(env.language);
  const status = env.document.getElementById("status");
  status.textContent = words.loading;
  const attempt = () => open(env).then((result) => {
    if (result === "ok") {
      status.textContent = "";
    } else if (result === "failed") {
      env.setTimeout(attempt, RETRY_MS);
    } else {
      status.textContent = words[result];
    }
  });
  attempt();
}

if (typeof document !== "undefined" && document.body && document.body.id === "shared") {
  run({ document, location, language: navigator.language, fetch: fetch.bind(globalThis), DOMParser, setTimeout: setTimeout.bind(globalThis) });
}
