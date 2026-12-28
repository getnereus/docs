// The portal's expiry field (#3199, for #3154's sheets and its New environment dialog): what a person types for how long
// an Environment lives, read back in words, and what `nereus environment create --expires` takes: one number of 1 to
// 9999 and m, h or d (cli/src/nereus/commands/environment.py). Until #3158 gives every --expires one parser, the field
// converts: weeks go as days, a date as the time left, rounded up and said so when it does not fit. No floor (#3256): any
// positive span goes, as the CLI and the Environment's schema take 1m; the API decides. Pure: no DOM.

const MINUTES = { m: 1, h: 60, d: 1440, w: 10080 };
// The words a person may write for each unit, as typed in lowercase.
const UNIT = {
  m: "m", min: "m", mins: "m", minute: "m", minutes: "m",
  h: "h", hr: "h", hrs: "h", hour: "h", hours: "h",
  d: "d", day: "d", days: "d",
  w: "w", wk: "w", wks: "w", week: "w", weeks: "w",
};
const MOST = 9999;
const SHAPE = "Write a span such as 30m, 4h, 3d or 2w, or a date such as 2026-12-31.";

// The expiry chips (#3413): one list for New environment, Edit Environment and the invitation, each ending on its own
// limit (an Environment may never expire, an invitation lives 30 days at most); Custom follows each.
const SPANS = ["1h", "4h", "1d", "7d"];
export const EXPIRY_CHIPS = [...SPANS, "never"];
export const INVITE_CHIPS = [...SPANS, "30d"];

// The chip drawer (#3438): the one row of chips New environment, Edit Environment and the invitation draw, so none keeps its
// own markup. One button per chip, then Custom; every button carries its id in data-expiry, the one attribute all three
// read. label: the group's name; custom: the word on Custom (a screen in another language passes its own).
export function expiryChipRow(doc, chips, { label = "Expiry", custom = "Custom" } = {}) {
  const row = doc.createElement("div");
  row.className = "nk-chips";
  row.setAttribute("role", "group");
  row.setAttribute("aria-label", label);
  for (const id of [...chips, "custom"]) {
    const button = doc.createElement("button");
    button.type = "button";
    button.className = "nk-chip";
    button.dataset.expiry = id;
    button.textContent = id === "never" ? "Never" : id === "custom" ? custom : id;
    row.append(button);
  }
  return row;
}

// The chip a typed value lights, by its meaning (24h lights 1d, 1w lights 7d, none lights Never): "custom" for any other
// span, a date (its time left changes by the minute) or what is not a span.
const DATED = /^(\d{4})-|^tomorrow$/;
export function chipOf(text) {
  const typed = String(text ?? "").trim().toLowerCase();
  const read = fromNow(typed, new Date(0));
  if (read.never) return "never";
  if (read.error || read.rounded || DATED.test(typed)) return "custom";
  return SPANS.find((chip) => minutesIn(chip) === read.minutes) || "custom";
}

// The table behind "What can I type?" (each example, then what it means).
export const TYPED = [
  ["45m", "minutes"],
  ["4h · 24h", "hours"],
  ["3d", "days"],
  ["2w", "weeks, sent as 14d"],
  ["1d12h", "mixed, read as 36h"],
  ["3 days", "words work too"],
  ["2026-12-31", "a date, at 23:59 that day, sent as the time left"],
  ["2026-12-31 18:00", "a date and a time"],
  ["tomorrow", "tomorrow at 23:59"],
  ["never", "or leave it empty: it stays until deleted"],
];

const plural = (count, unit) => `${count} ${unit}${count === 1 ? "" : "s"}`;

// How long, in words: whole days as days; under two days, hours and minutes; past that, days and hours, "about" when
// minutes are left out.
function wordsOf(minutes) {
  const both = (big, small) => [big, small].filter(([count]) => count).map(([count, unit]) => plural(count, unit)).join(" ");
  if (minutes % 1440 === 0) return plural(minutes / 1440, "day");
  if (minutes < 2880) return both([Math.floor(minutes / 60), "hour"], [minutes % 60, "minute"]);
  const words = both([Math.floor(minutes / 1440), "day"], [Math.floor((minutes % 1440) / 60), "hour"]);
  return minutes % 60 ? `about ${words}` : words;
}

// The CLI's value for a span of minutes: the largest of d, h, m that holds it whole within 9999; past 9999 minutes,
// hours rounded up, then days. null when even days do not fit.
function cliOf(minutes) {
  for (const unit of ["d", "h", "m"]) {
    if (minutes % MINUTES[unit] === 0 && minutes / MINUTES[unit] <= MOST) return { cli: `${minutes / MINUTES[unit]}${unit}`, rounded: false };
  }
  for (const unit of ["h", "d"]) {
    const count = Math.ceil(minutes / MINUTES[unit]);
    if (count <= MOST) return { cli: `${count}${unit}`, rounded: true };
  }
  return null;
}

// A span of minutes from now: the value sent, and when it ends. When the value is rounded up, the time and the words are
// the value's, since that is when the Environment expires.
function spanOf(minutes, at, typed, from) {
  const fit = typed || cliOf(minutes);
  if (!fit) return { error: `The most is ${MOST} days.`, cli: "" };
  const sent = fit.rounded ? minutesIn(fit.cli) : minutes;
  return { minutes: sent, at: fit.rounded ? new Date(from.getTime() + sent * 60000) : at, from, cli: fit.cli, rounded: fit.rounded, words: wordsOf(sent) };
}

const minutesIn = (cli) => Number(cli.slice(0, -1)) * MINUTES[cli.slice(-1)];

// Whether two spec.expires last the same: the API keeps the text it is given, so 9d and 216h are one span (#4545). None is
// the same as none only, and a text that is no span as itself.
export function sameSpan(one, other) {
  const [first, second] = [one || "", other || ""];
  const span = /^[1-9][0-9]{0,3}[mhd]$/;
  return first === second || (span.test(first) && span.test(second) && minutesIn(first) === minutesIn(second));
}

function dateOf(match, now) {
  const [year, month, day] = [+match[1], +match[2] - 1, +match[3]];
  const timed = match[4] !== undefined;
  const at = new Date(year, month, day, timed ? +match[4] : 23, timed ? +match[5] : 59);
  if (at.getFullYear() !== year || at.getMonth() !== month || at.getDate() !== day || (timed && (+match[4] > 23 || +match[5] > 59))) {
    return { error: `${match[0]} is not a date.`, cli: "" };
  }
  if (at <= now) return { error: "That date has passed: pick one ahead of now.", cli: "" };
  return spanOf(Math.ceil((at - now) / 60000), at, null, now);
}

// What the text means, read at now: {never, cli: ""}; {minutes, at, from (now), cli, rounded, words}; or {error, cli: ""}, with a
// fix and its words when one tap mends it.
function fromNow(text, now) {
  const typed = String(text ?? "").trim().toLowerCase();
  if (!typed || typed === "never" || typed === "none") return { never: true, cli: "" };
  if (typed === "tomorrow") {
    const next = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
    const pad = (value) => String(value).padStart(2, "0");
    return fromNow(`${next.getFullYear()}-${pad(next.getMonth() + 1)}-${pad(next.getDate())}`, now);
  }
  const date = typed.match(/^(\d{4})-(\d{2})-(\d{2})(?:[ t](\d{1,2}):(\d{2})(?::\d{2})?)?$/);
  if (date) return dateOf(date, now);
  if (/^\d+(\.\d+)?$/.test(typed)) {
    const count = Number(typed);
    return count > 0
      ? { error: "A number needs its unit.", cli: "", fix: `${count}h`, fixWords: plural(count, "hour") }
      : { error: "A number needs its unit.", cli: "" };
  }
  const term = /(\d+(?:\.\d+)?)\s*([a-z]+)/g;
  const terms = [...typed.matchAll(term)];
  const unknown = terms.find((each) => !(each[2] in UNIT));
  if (unknown) return { error: `"${unknown[2]}" is not a unit: use m, h, d or w.`, cli: "" };
  if (!terms.length || typed.replace(term, "").replace(/\band\b/g, "").replace(/[\s,]+/g, "")) return { error: SHAPE, cli: "" };
  const exact = terms.reduce((sum, each) => sum + parseFloat(each[1]) * MINUTES[UNIT[each[2]]], 0);
  if (exact <= 0) return { error: "Write a span longer than zero.", cli: "" };
  // A fraction of a minute rounds up, and says so.
  const minutes = Math.ceil(exact);
  if (minutes !== exact) {
    const fit = cliOf(minutes);
    return fit ? spanOf(minutes, new Date(now.getTime() + minutes * 60000), { cli: fit.cli, rounded: true }, now) : spanOf(minutes, null, null, now);
  }
  // One whole term in a unit the CLI takes goes as typed (24h stays 24h, never 1d).
  const [only] = terms;
  const count = Number(only[1]);
  const asTyped = terms.length === 1 && UNIT[only[2]] !== "w" && Number.isInteger(count) && count <= MOST ? { cli: `${count}${UNIT[only[2]]}`, rounded: false } : null;
  return spanOf(minutes, new Date(now.getTime() + minutes * 60000), asTyped, now);
}

// What the text means, read at now. With since, the Environment's creation, the value sent counts from it, as its Nereid
// does (expiresAt is creationTimestamp plus spec.expires, #3200), while the words still count from now.
export function expiryOf(text, now = new Date(), since = null) {
  const read = fromNow(text, now);
  if (!since || read.never || read.error) return read;
  const fit = cliOf(Math.ceil((read.at - since) / 60000));
  if (!fit) return { error: `The most is ${MOST} days from its creation.`, cli: "" };
  return { ...read, cli: fit.cli, rounded: fit.rounded, at: new Date(since.getTime() + minutesIn(fit.cli) * 60000) };
}

// The line under the field: the level (ok, never, error), its text, the flag sent, and the fix's button when there is one.
export function expiryRead(read) {
  if (read.never) return { level: "never", text: "Never expires: it stays until someone deletes it.", flag: "" };
  if (read.error) {
    return read.fix
      ? { level: "error", text: read.error, flag: "", fix: read.fix, fixLabel: `Use ${read.fixWords}` }
      : { level: "error", text: read.error, flag: "" };
  }
  const sameDay = read.at.toDateString() === read.from.toDateString();
  const when = sameDay
    ? `today at ${read.at.toLocaleString("en-US", { hour: "2-digit", minute: "2-digit" })}`
    : read.at.toLocaleString("en-US", {
      weekday: "short", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
      ...(read.at.getFullYear() === read.from.getFullYear() ? {} : { year: "numeric" }),
    });
  return { level: "ok", text: `Expires ${when}, in ${read.words}`, flag: `--expires ${read.cli}${read.rounded ? " (rounded up)" : ""}` };
}

// The expiry field (#3200), for the Edit and Extend expiry sheets and #3201's dialog: the kit's field, the line that says
// the value back (with the fix in one tap), the chips (EXPIRY_CHIPS and Custom, #3413) and "What can I type?". since: the Environment's creation, for an
// edit (the value sent counts from it). Returns the element and read(), what the text means now. A preset or the fix
// fills the input and sends an input event, so a sheet draws its command again.
export function expiryField(doc, { value = "", since = null, field } = {}) {
  const box = field(doc, { name: "expires", label: "Expires in, or on", value, optional: "optional: empty, it stays until deleted", placeholder: "4h, 3d, 2w, 2026-12-31 or never" });
  box.classList.add("nk-expiry");
  const input = box.querySelector("input");
  input.autocomplete = "off";
  input.spellcheck = false;
  const line = doc.createElement("span");
  line.className = "nk-expiry-read";
  line.setAttribute("aria-live", "polite");
  const presets = expiryChipRow(doc, EXPIRY_CHIPS);
  presets.classList.add("nk-expiry-presets");
  const help = doc.createElement("details");
  help.className = "nk-expiry-help";
  const summary = doc.createElement("summary");
  summary.textContent = "What can I type?";
  const table = doc.createElement("table");
  for (const [example, meaning] of TYPED) {
    const row = table.insertRow();
    row.insertCell().textContent = example;
    row.insertCell().textContent = meaning;
  }
  help.append(summary, table);
  box.querySelector(".nk-field-error").before(line, presets, help);
  const read = () => expiryOf(input.value, new Date(), since);
  const fill = (text) => {
    input.value = text;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.focus();
  };
  const draw = () => {
    const said = expiryRead(read());
    line.dataset.level = said.level;
    const words = doc.createElement("span");
    words.textContent = said.text;
    const parts = [words];
    if (said.flag) {
      const flag = doc.createElement("code");
      flag.textContent = said.flag;
      parts.push(flag);
    }
    if (said.fix) {
      const fix = doc.createElement("button");
      fix.type = "button";
      fix.className = "nk-button";
      fix.dataset.variant = "text";
      fix.dataset.fix = said.fix;
      fix.textContent = said.fixLabel;
      parts.push(fix);
    }
    line.replaceChildren(...parts);
    // Custom is pressed once tapped, until a chip is, and for a value no chip means, as in New environment.
    const chosen = custom ? "custom" : chipOf(input.value);
    for (const button of presets.children) {
      button.setAttribute("aria-pressed", String(button.dataset.expiry === chosen));
    }
  };
  let custom = false;
  // A click on a preset or on the fix lands on the label, which would focus the input: only the button acts. Custom keeps
  // the text and selects it, to type over.
  box.addEventListener("click", (event) => {
    const preset = event.target.closest("[data-expiry]");
    const fix = event.target.closest("[data-fix]");
    if (preset && preset.dataset.expiry === "custom") {
      event.preventDefault();
      custom = true;
      draw();
      input.focus();
      input.select();
      return;
    }
    if (preset || fix) {
      event.preventDefault();
      custom = false;
      fill(preset ? (preset.dataset.expiry === "never" ? "" : preset.dataset.expiry) : fix.dataset.fix);
    }
  });
  input.addEventListener("input", draw);
  draw();
  return { element: box, read };
}

// New environment's Expiry (#3296): EXPIRY_CHIPS, and Custom's field. Custom takes one number of 1 to 9999 and m, h, d or
// w; weeks go as days, since --expires takes m, h or d. label: what the person chose, as the track and the review say it.
const CUSTOM_UNITS = { m: "minute", h: "hour", d: "day", w: "week" };
const CUSTOM_SHAPE = "Write a number and a unit, such as 90m, 3h, 2d or 2w.";

export function customExpiry(text) {
  const typed = String(text ?? "").trim().toLowerCase();
  // Custom emptied asks for a duration: Never is its own chip, never an empty field (#3296).
  if (!typed) return { error: "A duration is needed.", cli: "" };
  if (typed === "never") return { never: true, cli: "", label: "Never", words: "Never expires: it stays until someone deletes it." };
  if (/^\d+$/.test(typed)) return { error: "A number needs its unit: m, h, d or w.", cli: "" };
  const found = typed.match(/^(\d+)\s*([a-z]+)$/);
  if (!found) return { error: CUSTOM_SHAPE, cli: "" };
  const [, digits, unit] = found;
  if (!Object.hasOwn(CUSTOM_UNITS, unit)) return { error: `"${unit}" is not a unit: use m, h, d or w.`, cli: "" };
  const count = Number(digits);
  if (count < 1 || count > MOST) return { error: `A number from 1 to ${MOST}.`, cli: "" };
  const weeks = unit === "w";
  if (weeks && count * 7 > MOST) return { error: `${count}w is ${count * 7} days: the most is ${MOST} days.`, cli: "" };
  const cli = weeks ? `${count * 7}d` : `${count}${unit}`;
  return { cli, label: `${count}${unit}`, words: `Expires in ${plural(count, CUSTOM_UNITS[unit])}${weeks ? `, sent as ${cli}` : ""}.` };
}

// The invitation's span (`nereus invitation create --invitation-expires`): numbers with s, m, h or d, mixed as in 2d12h,
// more than nothing, at most 30 days. No Never: an invitation always expires. The code is "shape" or "most" (#3476 moved
// it here from teams.js, unchanged).
const INVITE_SPAN = /^(\d+[smhd])+$/;
const INVITE_SECONDS = { s: 1, m: 60, h: 3600, d: 86400 };
const INVITE_MOST = 30 * 86400;

export function inviteExpiryOf(text) {
  const typed = String(text || "").trim();
  if (!INVITE_SPAN.test(typed)) {
    return { error: "shape" };
  }
  const total = [...typed.matchAll(/(\d+)([smhd])/g)].reduce((sum, [, amount, unit]) => sum + Number(amount) * INVITE_SECONDS[unit], 0);
  if (total <= 0) {
    return { error: "shape" };
  }
  return total > INVITE_MOST ? { error: "most" } : { cli: typed };
}

// The invitation's reader for expiryChips (#3476): inviteExpiryOf with its errors turned into the screen's own words.
export const inviteExpiry = (words) => (text) => {
  const read = inviteExpiryOf(text);
  return read.error ? { error: words[read.error], cli: "" } : read;
};

// The chips and Custom (#3296): a chip chooses at once; Custom shows the kit's field, prefilled with the value chosen and
// checked as typed, its error under it. Returns the element and read(), what the reader makes of the value now. Every
// change sends an input event, so the dialog draws its track and its Next again. One component for the Environment
// (the defaults) and the invitation (#3476): each gives only what differs. chips: the list; read: the reader, returning
// {cli, error, words?}; words: the Custom field's label, placeholder and hint, the group's name and Custom's word.
export function expiryChips(doc, { value = "4h", field, chips: list = EXPIRY_CHIPS, read: reader = customExpiry, words = {} } = {}) {
  const { label, custom, fieldLabel = "Or type a duration", placeholder = "90m, 3h, 2d, 2w", hint } = words;
  // quiet: Custom opened empty after Never shows no error until the person types in it (#3466).
  const state = { value, custom: !list.includes(value), quiet: false };
  const box = doc.createElement("div");
  box.className = "nk-expiry-chips";
  const chips = expiryChipRow(doc, list, { label, custom });
  const typed = field(doc, { name: "expires", label: fieldLabel, placeholder, help: hint });
  typed.classList.add("nk-expiry-custom");
  const input = typed.querySelector("input");
  input.autocomplete = "off";
  input.spellcheck = false;
  const said = doc.createElement("span");
  said.className = "nk-expiry-said";
  said.setAttribute("aria-live", "polite");
  typed.querySelector(".nk-field-error").before(said);
  box.append(chips, typed);
  const read = () => reader(state.value);
  const draw = () => {
    for (const each of chips.children) {
      const id = each.dataset.expiry;
      each.setAttribute("aria-pressed", String(state.custom ? id === "custom" : id === state.value));
    }
    typed.hidden = !state.custom;
    const now = read();
    const shown = Boolean(now.error) && !state.quiet;
    said.textContent = state.quiet ? "" : now.error || now.words || "";
    said.dataset.level = shown ? "error" : "ok";
    typed.toggleAttribute("data-invalid", shown);
    input.setAttribute("aria-invalid", String(shown));
  };
  const changed = () => box.dispatchEvent(new doc.defaultView.Event("input", { bubbles: true }));
  chips.addEventListener("click", (event) => {
    const button = event.target.closest("[data-expiry]");
    if (!button) return;
    if (button.dataset.expiry === "custom") {
      // After the Never chip, Custom opens empty with its placeholder: Never is its own chip, not a duration to edit; a "never"
      // typed in Custom stays on a second press (#3466).
      if (!state.custom && state.value === "never") {
        state.value = "";
        state.quiet = true;
      }
      state.custom = true;
      input.value = state.value;
      draw();
      changed();
      input.focus();
      input.select();
      return;
    }
    state.custom = false;
    state.quiet = false;
    state.value = button.dataset.expiry;
    draw();
    changed();
  });
  input.addEventListener("input", () => {
    state.value = input.value;
    state.quiet = false;
    draw();
  });
  input.value = state.custom ? value : "";
  draw();
  return { element: box, read };
}
