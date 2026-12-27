// The NDS state chip (#3515, nds/components/state-chip): a state is one chip, said once, the same in a row and in a
// header. One function from a state to a chip: its word, filled in its tone (kit.css's .nk-state-chip), never outlined,
// so it never reads as a button. The tone comes from the state, never from the screen that shows it.

// The tones: ok (it works), warning (it needs a look: expired, under pressure), error (it fails, it cannot), quiet
// (on its way, waiting, gone by hand), info (a fact with no fault: a day under its limit) and over (a limit passed, which
// is no error: a day over its limit, the error's recipe in --nereus-over; #3622).
export const TONES = ["ok", "warning", "error", "quiet", "info", "over"];

// A state's tone, by its name as the API or a screen writes it (any case): Ready is ok, Expired warns, a failure is an
// error, a day under its limit is info and over it over, anything else (on its way, or a state this list does not know)
// is quiet.
const BY_STATE = {
  ready: "ok", bound: "ok", accepted: "ok", deploys: "ok",
  expired: "warning", pressure: "warning", attention: "warning",
  failed: "error", failing: "error", error: "error", rejected: "error", notbound: "error",
  // A day against its limit and the week's pace (Usage, #3622): under is info, within ok, over its own tone; a steady
  // pace is ok, a slow one an error, push quiet.
  under: "info", within: "ok", over: "over", steady: "ok", slow: "error",
  // A room's ask and a claim in a live conversation (#4480): one that waits asks for a look; decided and given back are quiet.
  "ask-open": "warning", "ask-answered": "info", "ask-decided-open": "info", "claim-held": "info",
};
export function toneOf(state) {
  return BY_STATE[String(state || "").toLowerCase()] || "quiet";
}

// An Environment's state from its object, one derivation for every screen (#3515): expired when its phase says so or its
// expiresAt has passed, deleting once Kubernetes marks it, else its phase (Pending when it has none), lowercase.
export function envStateOf(item, now = Date.now()) {
  const status = (item && item.status) || {};
  const at = typeof status.expiresAt === "string" ? Date.parse(status.expiresAt) : NaN;
  if (status.phase === "Expired" || (Number.isFinite(at) && at <= now)) {
    return "expired";
  }
  if (item && item.metadata && item.metadata.deletionTimestamp) {
    return "deleting";
  }
  return String(status.phase || "Pending").toLowerCase();
}

// Whether an Environment in this state (envStateOf's) is a live one: the one rule of every count and of the Live chip (#3586).
// An expired one is listed behind the Expired chip, a rejected one nowhere.
export function isLive(state) {
  return state !== "expired" && state !== "rejected";
}

// The chip: a span with the word and data-tone. `state` names the tone (toneOf); `word` is what the person reads, in their
// language, the state's own name when not given. `into` draws it on an element a page already holds (a header's). With
// no word there is no chip: an empty fragment (nothing where it is put), or `into` hidden.
export function stateChip(doc, state, word = state, into = null) {
  if (!word) {
    if (into) {
      into.hidden = true;
      return into;
    }
    return doc.createDocumentFragment();
  }
  const chip = into || doc.createElement("span");
  chip.className = "nk-state-chip";
  chip.textContent = word;
  chip.dataset.tone = toneOf(state);
  chip.dataset.state = String(state || "").toLowerCase();
  return chip;
}
