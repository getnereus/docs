// The portal's actions (#3153, ADR 0038 amended, the mockup docs/specs/portal-pattern/actions.html): one place for each
// kind of action. Creating starts from the FAB at the bottom right, which the shell draws from the actions a screen
// declares (fabOf); changing and deleting live on the item, in its header and its rows' ⋮, as the kit's menu (menu):
// Material 3 Expressive's groups, the destructive entries last, in red, in a group of their own. kit.css draws both
// (.nk-fab-menu, .nk-menu); this file decides what they hold and how the menu behaves.
import { icon } from "./icons.js";
import { outcome, sayAgain } from "./outcome.js";

const LABEL_MOST = 40;
const ID_MOST = 64;

const text = (value, most) => (typeof value === "string" ? value.trim().slice(0, most) : "");

// The shell's FAB for a screen's declared actions (screens.js declared(): a list of {id, label, icon}), the NDS's fab
// (#3509, nds/components/fab): none, no FAB; one, the round plus that acts at once, the action's name its label (its
// aria-label and tooltip); or the speed dial, the plus opening at most six labelled choices. Closed it is always the plus
// alone, whether an item is chosen or not: the extended FAB of #3153 is retired. A screen that says its list is a table now
// (list, #4690) has no FAB: the table draws these same actions as buttons over it (data-table.js).
const FAB_MOST = 6;

export function fabOf(actions, list = "") {
  const entries = (Array.isArray(actions) && list !== "table" ? actions : []).slice(0, FAB_MOST);
  if (!entries.length) {
    return { kind: "none", label: "", entries: [] };
  }
  return entries.length === 1 ? { kind: "one", label: entries[0].label, entries } : { kind: "dial", label: "", entries };
}

// A menu's groups as kit.menu draws them: each entry {id, label, icon, danger, checked, disabled}, disabled drawn faint and never picked, checked true or false for an
// entry of a radio group (Live or Manual) and null otherwise; each id once; an empty group dropped; every destructive
// entry moved to one last group, whatever group it came in.
export function groupsOf(groups) {
  const seen = new Set();
  const kept = [];
  const danger = [];
  for (const group of Array.isArray(groups) ? groups : []) {
    const entries = [];
    for (const each of Array.isArray(group) ? group : []) {
      const id = text(each && each.id, ID_MOST);
      const label = text(each && each.label, LABEL_MOST);
      if (!id || !label || seen.has(id)) {
        continue;
      }
      seen.add(id);
      const entry = { id, label, icon: text(each.icon, LABEL_MOST), danger: each.danger === true, checked: typeof each.checked === "boolean" ? each.checked : null, ...(each.toggle === true ? { toggle: true } : {}), ...(each.disabled === true ? { disabled: true } : {}) };
      (entry.danger ? danger : entries).push(entry);
    }
    if (entries.length) {
      kept.push(entries);
    }
  }
  return danger.length ? [...kept, danger] : kept;
}

// The menu open now, at most one in a document: opening another closes it.
let shown = null;

// Closes the menu open now, if any, when what it acts on goes away; the focus is the caller's.
export function closeMenu() {
  if (shown) {
    shown.close(null, false);
  }
}

// Opens the kit's menu under its anchor (a ⋮, a chip), aligned to its right edge and above it when there is no room
// under it, in the anchor's own root (a Reef's shadow root or the page). The first entry takes the focus; the arrows,
// Home and End move it; Escape, Tab or a click elsewhere closes it and gives the focus back. Resolves with the id
// picked, or null when the menu closed with no pick.
// long: a list with no known end scrolls inside the window.
export function menu(anchor, groups, { over = false, long = false } = {}) {
  if (shown) {
    shown.close(null);
  }
  const doc = anchor.ownerDocument;
  const root = anchor.getRootNode();
  // In a form's sheet the menu goes in it: a modal dialog leaves everything out of it inert, and under it (#3418).
  const host = anchor.closest("dialog[open]") || (root.nodeType === 11 ? root : doc.body);
  const sheet = doc.createElement("div");
  sheet.className = "nk-menu";
  sheet.toggleAttribute("data-long", long);
  sheet.setAttribute("role", "menu");
  const label = anchor.getAttribute("aria-label") || anchor.textContent.trim();
  if (label) {
    sheet.setAttribute("aria-label", label);
  }
  const items = [];
  for (const group of groupsOf(groups)) {
    const box = doc.createElement("div");
    box.className = "nk-menu-group";
    box.setAttribute("role", "group");
    for (const entry of group) {
      const item = doc.createElement("button");
      item.type = "button";
      item.className = "nk-menu-item";
      item.dataset.id = entry.id;
      item.setAttribute("role", entry.checked === null ? "menuitem" : entry.toggle ? "menuitemcheckbox" : "menuitemradio");
      if (entry.checked !== null) {
        item.setAttribute("aria-checked", String(entry.checked));
      }
      if (entry.danger) {
        item.dataset.danger = "";
      }
      if (entry.disabled) {
        item.setAttribute("aria-disabled", "true");
      }
      if (entry.icon) {
        item.append(icon(doc, entry.icon));
      }
      const words = doc.createElement("span");
      words.textContent = entry.label;
      item.append(words);
      items.push(item);
      box.append(item);
    }
    sheet.append(box);
  }
  return new Promise((resolve) => {
    const outside = (event) => {
      if (!event.composedPath().includes(sheet) && !event.composedPath().includes(anchor)) {
        close(null);
      }
    };
    const close = (id, focus = true) => {
      if (shown !== state) {
        return;
      }
      shown = null;
      sheet.remove();
      doc.removeEventListener("click", outside, true);
      anchor.setAttribute("aria-expanded", "false");
      if (focus) {
        anchor.focus();
      }
      resolve(id);
    };
    const state = { close, anchor };
    shown = state;
    sheet.addEventListener("click", (event) => {
      const item = event.target.closest(".nk-menu-item");
      if (item && item.getAttribute("aria-disabled") !== "true") {
        close(item.dataset.id);
      }
    });
    sheet.addEventListener("keydown", (event) => {
      const at = items.indexOf(root.activeElement || doc.activeElement);
      const to = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: items.length - 1 }[event.key];
      if (to !== undefined) {
        event.preventDefault();
        items[(to + items.length) % items.length].focus();
      } else if (event.key === "Escape") {
        // The menu's own Escape: whatever is behind it (a Split's whole width) stays as it is.
        event.preventDefault();
        event.stopPropagation();
        close(null);
      } else if (event.key === "Tab") {
        close(null, false);
      }
    });
    host.append(sheet);
    place(sheet, anchor, over);
    anchor.setAttribute("aria-expanded", "true");
    doc.addEventListener("click", outside, true);
    const first = items.find((item) => item.getAttribute("aria-checked") === "true") || items[0];
    if (first) {
      first.focus();
    }
  });
}

// Under the anchor, its right edge on the anchor's; above it when the window has no room under it, or with over (#4754, a table's foot)
// while there is room above; never off the window.
function place(sheet, anchor, over) {
  const view = anchor.ownerDocument.defaultView;
  const at = anchor.getBoundingClientRect();
  const width = sheet.offsetWidth;
  const height = sheet.offsetHeight;
  const below = at.bottom + 4 + height <= view.innerHeight - 8 && !(over && at.top - 4 - height >= 8);
  const top = below ? at.bottom + 4 : Math.max(8, at.top - 4 - height);
  const left = Math.min(Math.max(8, at.right - width), view.innerWidth - width - 8);
  sheet.style.top = `${top}px`;
  sheet.style.left = `${Math.max(8, left)}px`;
}

// ---------- The busy button (#3397): one request per click ----------
// Every button that sends a request goes through busy (or busyClick): the click disables the button and marks it
// aria-busy until the request ends, with success or failure, and a second click while it runs sends nothing. The
// pressed and running animation is the NDS component's (kit.css's [aria-busy]); this only stops the double request.

const running = new WeakMap();
// Requests in flight by key, each with the buttons drawn for it: a row redrawn by the live refresh is a new button.
const flying = new Map();

const press = (button) => {
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
};

// Whether the request of key is in flight. A screen calls it when it draws a button, passing the button: a busy one is
// drawn busy (disabled, aria-busy) and comes back with the request.
export function isBusy(key, button) {
  const flight = flying.get(key);
  if (flight && button) {
    press(button);
    flight.buttons.add(button);
  }
  return Boolean(flight);
}

// Runs run() for a click on button. A button (or, with key, any button of that key) already running returns the request
// in flight, with no new one. The button comes back (enabled as it was before, no aria-busy) once the request ends, and a
// failure is thrown again to the caller. run(hold): a handler that calls hold() leaves the button disabled (a Save with
// nothing left to save). A button the handler changed meanwhile (enabled again) is left as it set it.
export async function busy(button, run, { key } = {}) {
  const flight = key === undefined ? null : flying.get(key);
  if (flight) {
    press(button);
    flight.buttons.add(button);
    return flight.sent;
  }
  if (running.has(button)) {
    return running.get(button);
  }
  const wasDisabled = button.disabled;
  press(button);
  let held = false;
  const buttons = new Set([button]);
  // In flight before run starts: a screen that draws again before its first await draws the button busy.
  const started = { sent: null, buttons };
  if (key !== undefined) {
    flying.set(key, started);
  }
  const sent = (async () => run(() => {
    held = true;
  }))();
  started.sent = sent;
  running.set(button, sent);
  try {
    return await sent;
  } finally {
    running.delete(button);
    if (key !== undefined) {
      flying.delete(key);
    }
    for (const each of buttons) {
      const stillBusy = each.getAttribute("aria-busy") === "true" && each.disabled === true;
      each.removeAttribute("aria-busy");
      if (stillBusy) {
        each.disabled = held || (each === button ? wasDisabled : false);
      }
    }
  }
}

// A click listener for button that runs handler(event) through busy; a failure is logged, the button comes back.
export function busyClick(button, handler, options) {
  button.addEventListener("click", (event) => busy(button, (hold) => handler(event, hold), options).catch((error) => console.error(error)));
}

// The request that deletes the object at url (#3722), for a screen to send through busy: the kit's own write (NDS AF1).
export function deletion(url, accessToken) {
  return { url, init: { method: "DELETE", headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {}, cache: "no-store" } };
}

// The same for a Reef's screen (#3786), which holds the portal's api (screens.js bound) and never the token: the delete of
// the object at path, its write, and a can-i question at url, which changes nothing.
export const deleteBy = (api, path) => api.delete(path);
export const putBy = (api, path, body) => api.put(path, body);
// Makes an object whose name the API gives (ADR 0039): its NAME goes in the body.
export const createBy = (api, path, body) => api.post(path, body);
export const questionBy = (api, url, question) => api.post(url, question);
// What a kind's own button asks of the object at path (a Registry's purge, #3728), or a create with no name, by its body.
export const askBy = (api, path, body = {}) => api.post(path, body);

// The requests that change the object at url (#3723), as deletion's: its whole spec, or only the fields given.
const changing = (method, url, body, accessToken) => ({
  url, init: { method, headers: { "Content-Type": "application/json", ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) }, cache: "no-store", body: JSON.stringify(body) },
});
export const replacement = (url, body, accessToken) => changing("PUT", url, body, accessToken);
export const amendment = (url, body, accessToken) => changing("PATCH", url, body, accessToken);

// ---------- The item's dialogs (#3153, PR 2): the confirmation, the side sheet, the snackbar and the terminal ----------
// The mockup's .dialog, .sheet, .snack and .term, as kit.css's .nk-dialog, .nk-sheet, .nk-snack and .nk-term. Like menu,
// each is drawn in its anchor's root (a Reef's shadow root or the page), so the kit linked there styles it.

const NAME_MOST = 120;
const LINE_MOST = 400;

const capital = (word) => word.charAt(0).toUpperCase() + word.slice(1);

// The delete confirmation's words: the item's name in the title, what goes with it, the command it runs, and a button
// that repeats the verb ("Delete", never "OK"). With typeName (a delete that takes other things along, #3200), the name
// to type before the button wakes. A confirmation with no verb or no name asks about nothing: refused.
export function confirmOf(spec) {
  const verb = text(spec && spec.verb, LABEL_MOST).toLowerCase();
  if (!verb) {
    throw new Error("a confirmation needs its verb");
  }
  const name = text(spec.name, NAME_MOST);
  if (!name) {
    throw new Error("a confirmation needs the item's name");
  }
  const what = Array.isArray(spec.what) ? spec.what : [spec.what];
  return {
    // title, button, cancel (#3797) and typeLabel: a screen that speaks the person's language gives its own words.
    title: text(spec.title, NAME_MOST + LABEL_MOST) || `${capital(verb)} ${name}?`,
    lines: what.map((line) => text(line, LINE_MOST)).filter(Boolean),
    command: typeof spec.command === "string" ? spec.command.trim() : "",
    button: text(spec.button, LABEL_MOST) || capital(verb),
    ...(spec.cancel ? { cancel: text(spec.cancel, LABEL_MOST) } : {}),
    typeName: spec.typeName ? name : "",
    typeLabel: spec.typeName ? text(spec.typeLabel, NAME_MOST + LABEL_MOST) || `Type ${name} to confirm` : "",
    // What the dialog draws: a delete by default (#3527); "primary" is the filled button with no tone.
    icon: typeof spec.icon === "string" && spec.icon ? spec.icon : "delete",
    tone: spec.tone === "primary" ? "primary" : "error",
  };
}

const PAST = { run: "ran", set: "set", stop: "stopped", put: "put" };

// What the snackbar says once an action is done: the thing and the action's own verb ("Environment deleted").
export function doneText(noun, verb) {
  const word = text(verb, LABEL_MOST).toLowerCase();
  let past = PAST[word];
  if (!past) {
    if (word.endsWith("e")) {
      past = `${word}d`;
    } else if (/[^aeiou]y$/.test(word)) {
      past = `${word.slice(0, -1)}ied`;
    } else {
      past = `${word}ed`;
    }
  }
  return `${text(noun, NAME_MOST)} ${past}`;
}

// The one formatter every command the portal shows passes through (#3410, the bash scripts' convention): the command
// words and its first argument on the first line, then one flag with its value per line, four spaces in, every line but
// the last ending in " \\". A command with no flag is short and stays on one line. A quoted value is never split; a
// pipe or a redirect stays at the end of the last line; several commands, one per line, are each formatted on their
// own; a command already broken with backslashes comes out the same (idempotent); a leading "$ " is dropped (the
// terminal draws its own prompt). What Copy copies is this text, as shown.
const SHELL_OPERATORS = new Set(["|", "||", "&&", ";", ">", ">>", "<", "2>", "2>&1"]);

// The commands of a text, read as bash reads words: outside quotes a backslash takes the next character literally (before a
// newline it continues the line), inside single quotes nothing is special, inside double quotes a backslash keeps the next
// character (so \" does not close them); whitespace and newlines split only outside quotes, and a quoted value keeps every
// byte. Each command is a list of its words, as written, or { comment } for a line that starts with "#"; a leading "$" word
// (a prompt) is dropped on every line.
function commandsOf(text) {
  const out = [];
  let words = [];
  let word = null;
  let quote = "";
  const endWord = () => {
    if (word !== null) {
      words.push(word);
      word = null;
    }
  };
  const endCommand = () => {
    endWord();
    if (words[0] === "$") {
      words.shift();
    }
    if (words.length) {
      out.push(words);
    }
    words = [];
  };
  for (let at = 0; at < text.length; at += 1) {
    const char = text[at];
    if (quote) {
      word += char;
      if (char === "\\" && quote === '"') {
        at += 1;
        word += text[at] || "";
      } else if (char === quote) {
        quote = "";
      }
    } else if (char === "\\" && text[at + 1] === "\n") {
      at += 1;
    } else if (char === "\\") {
      at += 1;
      word = (word || "") + char + (text[at] || "");
    } else if (char === "'" || char === '"') {
      quote = char;
      word = (word || "") + char;
    } else if (char === "\n") {
      endCommand();
    } else if (/\s/.test(char)) {
      endWord();
    } else if (char === "#" && word === null && (!words.length || words.join("") === "$")) {
      let end = text.indexOf("\n", at);
      end = end < 0 ? text.length : end;
      out.push({ comment: text.slice(at, end).trimEnd() });
      words = [];
      at = end - 1;
    } else {
      word = (word || "") + char;
    }
  }
  endCommand();
  return out;
}

const isFlag = (word) => /^--?[A-Za-z]/.test(word);

function formatOne(words) {
  const end = words.findIndex((word) => SHELL_OPERATORS.has(word));
  const tail = end < 0 ? [] : words.slice(end);
  const head = end < 0 ? words : words.slice(0, end);
  const first = head.findIndex(isFlag);
  if (first < 0) {
    return words.join(" ");
  }
  const lines = [head.slice(0, first).join(" ")];
  for (const word of head.slice(first)) {
    if (isFlag(word)) {
      lines.push(`    ${word}`);
    } else {
      lines[lines.length - 1] += ` ${word}`;
    }
  }
  if (tail.length) {
    lines[lines.length - 1] += ` ${tail.join(" ")}`;
  }
  return lines.join(" \\\n");
}

export function formatCommand(command) {
  return typeof command === "string" ? commandsOf(command).map((each) => (Array.isArray(each) ? formatOne(each) : each.comment)).join("\n") : "";
}

// A command's tokens as the decks colour them, one list of [kind, text] per line: the prompt, the CLI, its group and
// verb, then names and options; a continued line's option takes its value as a name. Joined, less the prompt, the
// tokens are the command as typed, which is what Copy copies.
export function tokensOf(command) {
  const typed = typeof command === "string" ? command.trim() : "";
  if (!typed) {
    return [];
  }
  let start = true;
  let prompted = false;
  return typed.split("\n").map((line) => {
    if (start && line.startsWith("#")) {
      return [["comment", line]];
    }
    const begins = start;
    start = !line.trimEnd().endsWith("\\");
    const out = prompted ? [] : [["prompt", "$ "]];
    prompted = true;
    const parts = line.split(/(\s+)/);
    let word = 0;
    let option = false;
    for (const part of parts) {
      if (!part) {
        continue;
      }
      if (/^\s+$/.test(part)) {
        out.push(["plain", part]);
        continue;
      }
      let kind;
      if (begins && word < 3) {
        kind = ["cli", "group", "verb"][word];
      } else if (part === "\\") {
        kind = "plain";
      } else if (part.startsWith("--")) {
        kind = "opt";
      } else {
        kind = begins || option ? "name" : "plain";
      }
      option = kind === "opt";
      word += 1;
      out.push([kind, part]);
    }
    return out;
  });
}

const COPIED_MS = 2000;

// The terminal: the decks' palette, three dots and where it runs in its title bar, and Copy, which says "Copied" for two
// seconds once the command is on the clipboard. When the clipboard refuses, the command is selected for a copy by hand,
// and the button says so: it never says "Copied" for what was not.
// comment: a line over the command, which Copy leaves out.
export function terminal(doc, command, where = "~", comment = "") {
  const shown = formatCommand(command);
  const { box, bar, pre } = termOf(doc, [...(comment ? [[["comment", `# ${comment}`]]] : []), ...tokensOf(shown)], where);
  const copy = doc.createElement("button");
  copy.type = "button";
  copy.className = "nk-term-copy";
  const word = doc.createElement("b");
  word.textContent = "Copy";
  copy.append(icon(doc, "copy"), word);
  bar.append(copy);
  let timer = null;
  const say = (words, done) => {
    word.textContent = words;
    copy.toggleAttribute("data-done", done);
    clearTimeout(timer);
    timer = setTimeout(() => {
      word.textContent = "Copy";
      copy.removeAttribute("data-done");
    }, COPIED_MS);
  };
  copy.addEventListener("click", () => {
    const typed = shown;
    const refused = () => {
      const range = doc.createRange();
      range.selectNodeContents(pre);
      // The command alone, as Copy writes it: not the comment over it nor the break after that.
      if (comment) {
        range.setStart(pre, 2);
      }
      const chosen = doc.defaultView.getSelection();
      chosen.removeAllRanges();
      chosen.addRange(range);
      say("Selected", false);
    };
    const board = doc.defaultView.navigator.clipboard;
    if (!board) {
      refused();
      return;
    }
    board.writeText(typed).then(() => say("Copied", true), refused);
  });
  return box;
}

// ---------- The CLI command (#3295, the mockup docs/specs/0017-user-onboarding/project-picker.html) ----------
// A form and an item show the command the CLI runs for them behind one button, the terminal glyph (>_ in a rounded
// square, outlined, low emphasis): "Show CLI command" beside it in a form, the glyph alone in an item's header. It opens
// the "CLI command" modal: the whole command in the terminal, scrolling inside only when it does not fit, Copy ("Copied"
// for 2 s, announced) and Close; Escape and the scrim close it, the focus stays inside and goes back to the button. A
// bottom sheet under 600 px, a centred dialog above, over the form that opened it; 200 ms in, 150 ms out, none under
// reduced motion (kit.css's .nk-cli).
//
// A form with a YAML too (#3409, the mockup project-picker-v2.html's Edit Environment) has a button for each, "Show YAML"
// and "Show CLI command", drawn by codeButtons; both open the one modal, titled "<name> as code", on the view of the
// button pressed, its two views (YAML, CLI) switched at the top. Copy copies the view shown.

export const COMMAND_WORDS = {
  show: "Show CLI command",
  title: "CLI command",
  runs: "The portal runs the same as this command.",
  shows: "The portal shows the same as this command.",
  command: "The command",
  // With a YAML beside the command (#3409).
  showYaml: "Show YAML",
  asCode: "{name} as code",
  view: "What to show",
  yamlView: "YAML",
  cliView: "CLI",
  file: "The file: what Save applies, as the CLI takes it.",
  yaml: "The YAML",
  copy: "Copy",
  copied: "Copied",
  selected: "Selected",
  close: "Close",
};

// The CLI's verbs: the first of them among a command's words, before its first flag, is its verb; a word after it is a
// value (a member named get, a file named list) and never decides.
const VERBS = new Set(["get", "list", "create", "delete", "apply", "update", "leave", "kubeconfig", "add", "remove", "set", "edit", "patch", "approve", "reject", "login", "logout", "rename"]);

// Whether the modal says the portal shows (a get or a list) or runs (any other verb) the same as the command: of several
// (Edit team's get, then apply), one that writes is enough to run.
export function readsOnly(command) {
  const commands = commandsOf(String(command || "")).filter(Array.isArray);
  return commands.length > 0 && commands.every((each) => {
    const words = each.slice(1);
    const ending = words.findIndex((word) => word.startsWith("-"));
    const verb = (ending < 0 ? words : words.slice(0, ending)).find((word) => VERBS.has(word));
    return verb === "get" || verb === "list";
  });
}

// A YAML's tokens, one list of [kind, text] per line (#3409): a comment, a mapping's key, a value, and a number for what
// is not a string (a number, a boolean, null); the indent, the dashes, the colons and an empty [] or {} are plain.
// Joined, the tokens are the text as given, which is what Copy copies; the s flag takes any character a line holds.
export function yamlTokens(yaml) {
  return String(yaml || "").split("\n").map((line) => {
    if (/^\s*#/.test(line)) {
      return [["comment", line]];
    }
    const [, lead, key = "", colon = "", value] = /^(\s*(?:- +)*)(?:([^\s"'#:][^\s:]*)(:(?: +|$)))?(.*)$/s.exec(line);
    const kind = /^(\[\]|\{\}|-)$/.test(value) ? "plain" : /^(-?\d+(\.\d+)?|true|false|null)$/.test(value) ? "number" : "value";
    return [["plain", lead], ["key", key], ["plain", colon], [kind, value]].filter(([, part]) => part);
  });
}

const SVG = "http://www.w3.org/2000/svg";

const TERMINAL_GLYPH = [["rect", { x: "3", y: "4", width: "18", height: "16", rx: "3" }], ["path", { d: "M7.5 9.5 10 12l-2.5 2.5M12 15h4.5" }]];
const FILE_GLYPH = [["path", { d: "M6.5 3.5h7l4 4v13h-11z" }], ["path", { d: "M13.5 3.5v4h4M9 12h6M9 15.5h4" }]];

// A Show button's glyph, the terminal (a rounded square with >_ inside) or the YAML's file, drawn with the DOM (the CSP
// stays default-src 'self').
function showGlyph(doc, shapes) {
  const svg = doc.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", "nk-cli-glyph");
  // Stroked on the shapes themselves: a container's svg { fill } (an item's header) never fills the square.
  const line = { fill: "none", stroke: "currentColor", "stroke-width": "1.8", "stroke-linecap": "round", "stroke-linejoin": "round" };
  for (const [tag, attributes] of shapes) {
    const node = doc.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries({ ...attributes, ...line })) {
      node.setAttribute(key, value);
    }
    svg.append(node);
  }
  return svg;
}

// Writes a text's tokens (tokensOf's or yamlTokens') into pre, a span per colour, always as text.
function writeTokens(doc, pre, lines) {
  lines.forEach((line, at) => {
    if (at) {
      pre.append("\n");
    }
    for (const [kind, part] of line) {
      if (kind === "plain") {
        pre.append(part);
      } else {
        const span = doc.createElement("span");
        span.className = `nk-term-${kind}`;
        span.textContent = part;
        pre.append(span);
      }
    }
  });
}

function termOf(doc, lines, where) {
  const box = doc.createElement("div");
  box.className = "nk-term";
  const bar = doc.createElement("div");
  bar.className = "nk-term-bar";
  for (let dot = 0; dot < 3; dot += 1) {
    bar.append(doc.createElement("i"));
  }
  const place = doc.createElement("span");
  place.className = "nk-term-where";
  place.textContent = where;
  bar.append(place);
  const pre = doc.createElement("pre");
  writeTokens(doc, pre, lines);
  box.append(bar, pre);
  return { box, bar, pre, place };
}

// The "CLI command" modal for a command, opened from anchor. words: COMMAND_WORDS's, in the screen's language. yaml
// ({ name, file, text, hint }, #3409): the YAML the command takes, the modal's other view, hint a line in place of
// words.file when Save would not apply it; view: the one it opens on, "cli" or
// "yaml". Resolves once it closes.
export function commandModal(anchor, command, words = {}, { yaml = null, view = "cli" } = {}) {
  const doc = anchor.ownerDocument;
  const said = { ...COMMAND_WORDS, ...words };
  const typed = formatCommand(command);
  const views = {
    ...(yaml ? { yaml: { tab: said.yamlView, hint: yaml.hint || said.file, label: said.yaml, where: yaml.file, text: yaml.text, lines: yamlTokens(yaml.text) } } : {}),
    cli: { tab: said.cliView, hint: readsOnly(typed) ? said.shows : said.runs, label: said.command, where: "~", text: typed, lines: tokensOf(typed) },
  };
  let on = views[view] || views.cli;
  // Copied's way back to Copy: cleared once the modal closes, so it never writes into a box that is gone.
  let timer = null;
  const shown = modal(anchor, (box, close) => {
    box.className = "nk-cli";
    box.dataset.leave = "150";
    box.setAttribute("role", "dialog");
    const id = `nk-cli-${Date.now().toString(36)}`;
    box.setAttribute("aria-labelledby", `${id}-title`);
    box.setAttribute("aria-describedby", `${id}-hint`);
    const handle = doc.createElement("div");
    handle.className = "nk-cli-handle";
    handle.setAttribute("aria-hidden", "true");
    const head = doc.createElement("header");
    head.className = "nk-cli-head";
    const title = doc.createElement("h2");
    title.className = "nk-cli-title";
    title.id = `${id}-title`;
    title.textContent = yaml ? said.asCode.replace("{name}", () => yaml.name) : said.title;
    const hint = doc.createElement("p");
    hint.className = "nk-cli-hint";
    hint.id = `${id}-hint`;
    hint.textContent = on.hint;
    head.append(title, hint);
    const body = doc.createElement("div");
    body.className = "nk-cli-body";
    const term = termOf(doc, on.lines, on.where);
    term.pre.tabIndex = 0;
    term.pre.setAttribute("aria-label", on.label);
    body.append(term.box);
    const foot = doc.createElement("footer");
    foot.className = "nk-cli-actions";
    const shut = actionButton(doc, said.close, "close", "outlined");
    const copy = actionButton(doc, "", "copy", "filled");
    const word = doc.createElement("span");
    word.textContent = said.copy;
    copy.append(icon(doc, "copy"), word);
    const status = doc.createElement("span");
    status.className = "nk-cli-said";
    status.setAttribute("role", "status");
    foot.append(shut, copy, status);
    box.append(handle, head, body, foot);
    const quiet = () => {
      clearTimeout(timer);
      word.textContent = said.copy;
      status.textContent = "";
      copy.removeAttribute("data-done");
    };
    const say = (words, done) => {
      word.textContent = words;
      status.textContent = words;
      copy.toggleAttribute("data-done", done);
      clearTimeout(timer);
      timer = setTimeout(quiet, COPIED_MS);
    };
    if (yaml) {
      const tabs = doc.createElement("div");
      tabs.className = "nk-cli-views";
      tabs.setAttribute("role", "group");
      tabs.setAttribute("aria-label", said.view);
      for (const each of Object.values(views)) {
        const tab = doc.createElement("button");
        tab.type = "button";
        tab.textContent = each.tab;
        tab.setAttribute("aria-pressed", String(each === on));
        tab.addEventListener("click", () => {
          if (each === on) {
            return;
          }
          on = each;
          for (const other of tabs.children) {
            other.setAttribute("aria-pressed", String(other === tab));
          }
          hint.textContent = on.hint;
          term.place.textContent = on.where;
          term.pre.setAttribute("aria-label", on.label);
          term.pre.replaceChildren();
          writeTokens(doc, term.pre, on.lines);
          term.pre.scrollTop = 0;
          // "Copied" was the other view's.
          quiet();
        });
        tabs.append(tab);
      }
      head.after(tabs);
    }
    // A clipboard that refuses: the text is selected for a copy by hand, and the button says so, never "Copied".
    const refused = () => {
      const range = doc.createRange();
      range.selectNodeContents(term.pre);
      const chosen = doc.defaultView.getSelection();
      chosen.removeAllRanges();
      chosen.addRange(range);
      say(said.selected, false);
    };
    copy.addEventListener("click", () => {
      const board = doc.defaultView.navigator.clipboard;
      if (!board) {
        refused();
        return;
      }
      const copied = on;
      // Answered after a switch to the other view, it says nothing of the one shown now.
      board.writeText(copied.text).then(() => copied === on && say(said.copied, true), () => copied === on && refused());
    });
    shut.addEventListener("click", () => close(false));
    doc.defaultView.requestAnimationFrame(() => box.setAttribute("data-in", ""));
    return copy;
  });
  return shown.then((answer) => {
    clearTimeout(timer);
    return answer;
  });
}

// An item's Commands (#4867, nds/patterns/item-tabs): each command with what it is for, in the terminal, a comment before it and one
// option a line. commands: [{ title, line, command, comment }], words: { commands, copy, copied, selected, close }. At the top right on a desktop, the whole width on
// a phone. Resolves once it closes, and the focus goes back to from.
export function commandsPanel(from, commands, words) {
  const doc = from.ownerDocument;
  const made = (tag, className, text = "") => {
    const node = doc.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
  };
  return modal(from, (box, close) => {
    box.className = "nk-commands";
    box.setAttribute("aria-label", words.commands);
    const shut = made("button", "nk-icon-action");
    shut.type = "button";
    shut.append(icon(doc, "close"));
    shut.setAttribute("aria-label", words.close);
    shut.title = words.close;
    shut.addEventListener("click", () => close(false));
    const head = made("header", "nk-commands-head");
    head.append(made("h2", "", words.commands), shut);
    const body = made("div", "nk-commands-body");
    for (const { title, line, command, comment } of commands) {
      const shown = terminal(doc, command, "bash", comment);
      shown.querySelector(".nk-term-copy").setAttribute("aria-label", `${words.copy}: ${title}`);
      const part = made("section", "");
      part.append(made("h3", "", title), made("p", "", line), shown);
      body.append(part);
    }
    box.append(head, body);
    return shut;
  });
}

// A command in the place of a form (#3743), for what only the CLI does, in a dialog opened on demand (form-dialog.js): { body, foot }. body:
// words.lines, each a paragraph, the command in the terminal, and what Copy did. foot: what formDialog takes for its buttons, Close and Copy,
// whose save copies the command as shown and resolves in what says so. The terminal's own Copy is left out, so there is one. A clipboard
// that refuses leaves the command selected, and never says Copied. words: COMMAND_WORDS's too.
export function commandBody(doc, command, words = {}) {
  const said = { ...COMMAND_WORDS, lines: [], ...words };
  const line = (className, text) => {
    const node = doc.createElement("p");
    node.className = className;
    node.textContent = text;
    return node;
  };
  const term = terminal(doc, command, "~");
  term.querySelector(".nk-term-copy").remove();
  const done = line("nk-command-done", "");
  done.setAttribute("role", "status");
  const body = doc.createElement("div");
  body.className = "nk-command";
  body.append(...said.lines.map((text) => line("nk-command-line", text)), term, done);
  const copied = () => {
    done.textContent = said.copied;
  };
  const refused = () => {
    const range = doc.createRange();
    range.selectNodeContents(term.querySelector("pre"));
    const chosen = doc.defaultView.getSelection();
    chosen.removeAllRanges();
    chosen.addRange(range);
    done.textContent = said.selected;
  };
  const save = () => {
    done.textContent = "";
    const board = doc.defaultView.navigator.clipboard;
    return board ? board.writeText(formatCommand(command)).then(() => copied, () => refused) : Promise.resolve(refused);
  };
  return { body, foot: { verb: said.copy, busy: said.copy, words: { cancel: said.close, locked: "" }, save } };
}

// A button that opens the modal, act naming it ("cli", "yaml"): its glyph and words, or the glyph alone (compact).
function showButton(doc, { act, label, shapes, compact = false }, open) {
  const button = doc.createElement("button");
  button.type = "button";
  button.className = compact ? "nk-icon-action nk-cli-button" : "nk-cli-button";
  button.dataset.act = act;
  button.setAttribute("aria-haspopup", "dialog");
  button.title = label;
  button.append(showGlyph(doc, shapes));
  if (compact) {
    button.setAttribute("aria-label", label);
  } else {
    const words = doc.createElement("span");
    words.textContent = label;
    button.append(words);
  }
  button.addEventListener("click", () => open(button));
  return button;
}

const answerOf = (value) => (typeof value === "function" ? value() : value);

// The button that opens it: labelled in a form, the glyph alone (compact) in an item's header. command: the text, or a
// function that answers it when the button is pressed (a form's command follows its fields).
export function commandButton(doc, command, { compact = false, words = {} } = {}) {
  const said = { ...COMMAND_WORDS, ...words };
  return showButton(doc, { act: "cli", label: said.show, shapes: TERMINAL_GLYPH, compact }, (button) => commandModal(button, answerOf(command), said));
}

// A form's Show buttons in one row (#3409): "Show YAML", when it has one, then "Show CLI command", each opening the one
// modal on its own view. command: as commandButton's; yaml: { name, file, text, hint }, or a function that answers it when a
// button is pressed.
export function codeButtons(doc, { command, yaml = null, words = {} }) {
  const said = { ...COMMAND_WORDS, ...words };
  const row = doc.createElement("div");
  row.className = "nk-cli-show";
  const opens = (view) => (button) => commandModal(button, answerOf(command), said, { yaml: answerOf(yaml), view });
  if (yaml) {
    row.append(showButton(doc, { act: "yaml", label: said.showYaml, shapes: FILE_GLYPH }, opens("yaml")));
  }
  row.append(showButton(doc, { act: "cli", label: said.show, shapes: TERMINAL_GLYPH }, opens("cli")));
  return row;
}

// The modals open now, the last on top: a modal opened from another (the CLI command over a form, #3295, the context
// panel's multi mode over a sheet, #3296) takes Escape and Tab while it is open, and the one under it gets them back
// once it closes.
const modals = [];

// What Tab stops on inside a node, drawn and enabled, in the document's order.
const focusables = (node) => [...node.querySelectorAll("button, input, select, textarea, summary, [href], [tabindex]:not([tabindex='-1'])")].filter((each) => !each.disabled && !each.closest("[inert]") && each.getClientRects().length);

// The least height a modal shrinks to, in px.
const VIEW_LEAST = 300;

// NDS PS3 (#3517): with a phone's keyboard open a modal keeps to what is in view. The keyboard shortens the visual viewport
// alone: a fixed box as tall as the window goes on behind it, its actions too. While it is open the box has data-keys and
// where it may be, --nk-view-top and --nk-view-height, for kit.css (the Safari of iPadOS 15 has visualViewport). With
// less than VIEW_LEAST px left (a phone on its side) its title and actions would leave the field no room, and on a zoomed
// page the view is a piece of the window: the box stays as it is and the browser's own panning reaches it all. Returns
// what stops it.
function followKeyboard(box, root) {
  const doc = box.ownerDocument;
  const seen = doc.defaultView.visualViewport;
  if (!seen) {
    return () => {};
  }
  let shown = 0;
  const follow = () => {
    const tall = Math.round(seen.height);
    if (seen.scale !== 1 || tall < VIEW_LEAST || tall >= doc.documentElement.clientHeight - 1) {
      shown = 0;
      box.removeAttribute("data-keys");
      box.style.removeProperty("--nk-view-top");
      box.style.removeProperty("--nk-view-height");
      return;
    }
    box.style.setProperty("--nk-view-top", `${Math.max(0, Math.round(seen.offsetTop))}px`);
    box.style.setProperty("--nk-view-height", `${tall}px`);
    box.setAttribute("data-keys", "");
    // The box is shorter now: the field being typed in stays in view, with its hint.
    const active = root.activeElement || doc.activeElement;
    if (tall !== shown && active && box.contains(active)) {
      (active.closest(".nk-field") || active).scrollIntoView({ block: "nearest" });
    }
    shown = tall;
  };
  seen.addEventListener("resize", follow);
  seen.addEventListener("scroll", follow);
  follow();
  return () => {
    seen.removeEventListener("resize", follow);
    seen.removeEventListener("scroll", follow);
  };
}

// A modal <dialog> in the anchor's root: the rest of the page out of reach, and Tab going round inside it. Escape is its
// own (a Split behind it keeps its whole width), a click on the scrim closes it, and on closing the focus
// goes back to the anchor. A box with data-holding (a sheet while its save runs, #3417, #3434) stays: Escape, the scrim
// and the browser's own back wait for the save. Resolves with what close was given. Exported for a screen's own large dialog (Environments'
// New environment, #3201): build(box, close) fills the <dialog> and returns what takes the focus first. A box with
// data-leave (a number of ms) stays that long after it closes, without data-in, for its way out (none under reduced motion).
// build's third argument, dismiss(), is the person leaving it, as Escape does. A box in guards (a sheet's leaving, #4755) that
// holds() what would be lost asks first, once, and the scrim, which is touched by accident, does nothing.
const guards = new WeakMap();
// The same for a box another module fills (form-dialog.js): leaving is a sheet's.
export const guard = (box, leaving) => guards.set(box, leaving);

export function modal(anchor, build) {
  const doc = anchor.ownerDocument;
  const root = anchor.getRootNode();
  const host = root.nodeType === 11 ? root : doc.body;
  const box = doc.createElement("dialog");
  return new Promise((resolve) => {
    let open = true;
    let gone = null;
    let unfollow = () => {};
    const close = (answer) => {
      if (!open) {
        return;
      }
      open = false;
      if (gone) {
        gone.disconnect();
      }
      // The box keeps its place on modals and its keys until it is gone: during its way out an Escape or a Tab is
      // swallowed, never given to what is under it (#3295).
      const finish = () => {
        const at = modals.indexOf(box);
        if (at >= 0) {
          modals.splice(at, 1);
        }
        doc.removeEventListener("keydown", keys, true);
        unfollow();
        if (box.open) {
          box.close();
        }
        box.remove();
        if (anchor.isConnected) {
          anchor.focus();
        }
      };
      // Its way out: the box stays modal while it leaves, and the focus goes back once it is gone.
      const leave = Number(box.dataset.leave) || 0;
      const still = doc.defaultView.matchMedia && doc.defaultView.matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (leave && !still && box.isConnected) {
        box.removeAttribute("data-in");
        box.inert = true;
        setTimeout(finish, leave);
      } else {
        finish();
      }
      resolve(answer);
    };
    // The person leaves it: not while it holds, since nothing is written into a box that is gone.
    let asks = false;
    const holds = () => Boolean(guards.get(box)?.holds());
    const dismiss = (scrim = false) => {
      if (box.hasAttribute("data-holding") || asks) {
        return;
      }
      if (!holds()) {
        close(false);
      } else if (!scrim) {
        asks = true;
        guards.get(box).ask().then((yes) => {
          asks = false;
          if (yes) {
            close(false);
          }
        });
      }
    };
    const first = build(box, close, () => dismiss());
    // On the document, in capture: Escape and Tab are the modal's even when the focus fell to the page (a click on its
    // text, Safari's click that focuses no button), and a Split behind it never sees the Escape.
    const keys = (event) => {
      // A menu opened in the modal (#3418) takes its own keys: its Escape closes it alone.
      if (modals[modals.length - 1] !== box || (shown && box.contains(shown.anchor))) {
        return;
      }
      if (!open) {
        if (event.key === "Escape" || event.key === "Tab") {
          event.preventDefault();
          event.stopPropagation();
        }
        return;
      }
      const at = root.activeElement || doc.activeElement;
      if (event.key === "Escape" && at && at.matches('[role="combobox"][aria-expanded="true"]')) {
        // The list open under a field (search-list.js) closes alone.
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        dismiss();
      } else if (event.key === "Tab") {
        // The browser would let Tab leave a modal for its own bar: the focus goes round inside it.
        const stops = focusables(box);
        const at = stops.indexOf(root.activeElement || doc.activeElement);
        const last = stops.length - 1;
        if (stops.length && (event.shiftKey ? at <= 0 : at === last || at < 0)) {
          event.preventDefault();
          stops[event.shiftKey ? last : 0].focus();
        }
      }
    };
    doc.addEventListener("keydown", keys, true);
    box.addEventListener("cancel", (event) => {
      event.preventDefault();
      dismiss();
    });
    // The browser may close it with no cancel to refuse (Android's back pressed twice): one that holds opens again.
    box.addEventListener("close", () => {
      if (open && box.isConnected && !box.open) {
        // Back before it asks, or it would cover its own question.
        if (holds()) {
          box.showModal();
        }
        dismiss();
        if (open && !box.open) {
          box.showModal();
        }
      }
    });
    // The scrim: a press and its release both outside the box (a drag that selects text and ends outside closes nothing).
    const outside = (event) => {
      const at = box.getBoundingClientRect();
      return event.target === box && (event.clientX < at.left || event.clientX > at.right || event.clientY < at.top || event.clientY > at.bottom);
    };
    let pressed = false;
    box.addEventListener("mousedown", (event) => {
      pressed = outside(event);
    });
    box.addEventListener("click", (event) => {
      if (pressed && outside(event)) {
        dismiss(true);
      }
      pressed = false;
    });
    host.append(box);
    // A screen that draws itself again takes the box away: the promise answers no rather than never.
    gone = new doc.defaultView.MutationObserver(() => {
      if (!box.isConnected) {
        close(false);
      }
    });
    gone.observe(host, { childList: true, subtree: true });
    modals.push(box);
    box.showModal();
    unfollow = followKeyboard(box, root);
    if (first) {
      first.focus();
    }
  });
}

function actionButton(doc, label, act, variant, tone) {
  const button = doc.createElement("button");
  button.type = "button";
  button.className = "nk-button";
  button.dataset.act = act;
  button.dataset.variant = variant;
  if (tone) {
    button.dataset.tone = tone;
  }
  button.textContent = label;
  return button;
}

// The confirmation (.nk-dialog): an icon, "Delete <name>?", what goes with it, the command behind a button, and Cancel
// beside a button that repeats the verb. words: COMMAND_WORDS's, in the screen's language. send() and feedback (#4470, NDS AF5): the dialog stays while the write runs and
// ends in the outcome that fills it, green or red (settle's); it then resolves "held" for a write an approval holds, which
// the caller says. By default a delete: the trash icon and a red button (spec.icon and spec.tone
// "primary" draw another icon and the filled primary button, #3527). Cancel holds the focus first, so Enter never
// confirms by accident. Resolves true when confirmed, false otherwise.
export function confirm(anchor, spec) {
  const { send, feedback } = spec || {};
  const said = confirmOf(spec);
  const doc = anchor.ownerDocument;
  return modal(anchor, (box, close) => {
    box.className = "nk-dialog";
    box.dataset.tone = said.tone;
    box.setAttribute("role", "alertdialog");
    const title = doc.createElement("h2");
    title.className = "nk-dialog-title";
    title.id = `nk-dialog-${Date.now().toString(36)}`;
    title.textContent = said.title;
    box.setAttribute("aria-labelledby", title.id);
    const mark = doc.createElement("span");
    mark.className = "nk-dialog-icon";
    mark.append(icon(doc, said.icon));
    box.append(mark, title);
    for (const line of said.lines) {
      const p = doc.createElement("p");
      p.className = "nk-dialog-text";
      p.textContent = line;
      box.append(p);
    }
    const shows = said.command ? commandButton(doc, said.command, { words: spec.words || {} }) : null;
    if (shows) {
      box.append(shows);
    }
    // The name to type: the button sleeps until it is exact, and Enter in the field confirms then.
    let typed = null;
    if (said.typeName) {
      const named = field(doc, { name: "confirm-name", label: said.typeLabel });
      typed = named.querySelector("input");
      typed.dataset.act = "name";
      typed.autocomplete = "off";
      typed.spellcheck = false;
      box.append(named);
    }
    const actions = doc.createElement("div");
    actions.className = "nk-dialog-actions";
    const cancel = actionButton(doc, said.cancel || "Cancel", "cancel", "text");
    cancel.className = "nk-button cancel";
    const ok = actionButton(doc, said.button, "ok", "filled", said.tone === "primary" ? undefined : "error");
    actions.append(cancel, ok);
    box.append(actions);
    cancel.addEventListener("click", () => close(false));
    const act = () => (send
      ? settle(box, close, ok, { send, feedback, waits: [cancel, shows, typed], back: typed || cancel })
      : close(true));
    ok.addEventListener("click", act);
    if (typed) {
      const right = () => typed.value.trim() === said.typeName;
      ok.disabled = true;
      typed.addEventListener("input", () => {
        ok.disabled = !right();
      });
      typed.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && right()) {
          event.preventDefault();
          act();
        }
      });
      return typed;
    }
    return cancel;
  });
}

// The end of a write sent from button in box, one of modal's, once it answered: outcome's, then the box closes with true
// (green) or "held", or is back with the focus on back.
async function ended(box, close, button, { answer, feedback, send, back = button }) {
  const host = box.parentNode;
  const end = await outcome(box, button, { answer, feedback, send, busy });
  if (end === "landed") {
    close(true);
    sayAgain(host, (typeof feedback === "function" ? feedback() : feedback).saved.join(""));
  } else if (end === "held") {
    close("held");
  } else if (end === "form" && !box.contains(box.getRootNode().activeElement)) {
    back.focus();
  }
  return end;
}

// A write in a box of the screen's own, or in confirm's, from its button to the outcome that fills it, or a phone's screen (#4470, #4624, NDS AF5):
// button is busy, box holds and waits (its other controls) wait while send() runs, one at a time; send resolves as a
// sheet's save does, and feedback is a sheet's. close: modal's. back: what has the focus when the box is back. Resolves
// "landed", "held" (box closed), "form" (box as it was) or "gone".
export async function settle(box, close, button, { send, feedback, waits = [], back = button }) {
  if (box.hasAttribute("data-holding")) {
    return "form";
  }
  const still = waits.filter((node) => node && !node.disabled);
  const hold = (on) => {
    box.toggleAttribute("data-holding", on);
    for (const node of still) {
      node.disabled = on;
    }
  };
  hold(true);
  const answer = await busy(button, async () => send()).catch(() => false);
  hold(false);
  return ended(box, close, button, { answer, feedback, send: async () => send(), back });
}

let fields = 0;

// A field of the kit (.nk-field, #3200): its label (a red asterisk after it when required), the input, a line of help or
// why an optional one may stay empty, and its message when refused. A read-only field is drawn as one: transparent, with
// a dashed border. Returns the label element; its input is inside.
export function field(doc, { name, label, value = "", required = false, readonly = false, help = "", optional = "", placeholder = "" } = {}) {
  const box = doc.createElement("label");
  box.className = "nk-field";
  box.toggleAttribute("data-required", Boolean(required));
  const words = doc.createElement("span");
  words.className = "nk-field-label";
  words.textContent = text(label, LABEL_MOST);
  box.append(words);
  if (optional) {
    const why = doc.createElement("span");
    why.className = "nk-field-optional";
    why.textContent = text(optional, LINE_MOST);
    box.append(why);
  }
  const input = doc.createElement("input");
  input.className = "nk-field-input";
  input.name = name || "";
  input.value = value;
  input.readOnly = Boolean(readonly);
  input.required = Boolean(required);
  if (placeholder) {
    input.placeholder = placeholder;
  }
  fields += 1;
  const id = `nk-field-${fields}`;
  const error = doc.createElement("span");
  error.className = "nk-field-error";
  error.id = `${id}-error`;
  error.hidden = true;
  const described = [error.id];
  box.append(input);
  if (help) {
    const line = doc.createElement("span");
    line.className = "nk-field-help";
    line.id = `${id}-help`;
    line.textContent = text(help, LINE_MOST);
    box.append(line);
    described.unshift(line.id);
  }
  box.append(error);
  input.setAttribute("aria-describedby", described.join(" "));
  // Typed again, a refused field is mended at once.
  input.addEventListener("input", () => {
    if (box.hasAttribute("data-invalid") && input.value.trim()) {
      mark(box, "");
    }
  });
  return box;
}

export function mark(box, message) {
  const input = box.querySelector(".nk-field-input");
  const error = box.querySelector(".nk-field-error");
  const help = box.querySelector(".nk-field-help");
  box.toggleAttribute("data-invalid", Boolean(message));
  input.setAttribute("aria-invalid", String(Boolean(message)));
  error.textContent = message;
  error.hidden = !message;
  // The error in place of the help, one sentence at a time, to the eye and to a screen reader (#3723).
  if (help) {
    help.hidden = Boolean(message);
    input.setAttribute("aria-describedby", [message ? "" : help.id, error.id].filter(Boolean).join(" "));
  }
}

// The one "* required" legend of a sheet or a step.
export function legend(doc, word = "required") {
  const line = doc.createElement("p");
  line.className = "nk-field-legend";
  const star = doc.createElement("span");
  star.className = "nk-field-star";
  star.textContent = "*";
  line.append(star, ` ${word}`);
  return line;
}

// Whether every required field of root is filled: each empty one is marked with its message, and the focus goes to the
// first. A sheet's save returns it, so Save refuses.
export function checked(root) {
  const empty = [...root.querySelectorAll(".nk-field[data-required]")].filter((box) => !box.querySelector(".nk-field-input").value.trim());
  for (const box of root.querySelectorAll(".nk-field[data-required]")) {
    mark(box, empty.includes(box) ? `${box.querySelector(".nk-field-label").textContent} is required.` : "");
  }
  if (empty.length) {
    empty[0].querySelector(".nk-field-input").focus();
  }
  return empty.length === 0;
}

// The sheet's own words, in the document's language, as the snackbar's (#3723).
const SHEET_WORDS = { en: { cancel: "Cancel", close: "Close" }, pt: { cancel: "Cancelar", close: "Fechar" } };
const sheetWords = (doc) => SHEET_WORDS[String((doc.documentElement && doc.documentElement.lang) || "").slice(0, 2)] || SHEET_WORDS.en;

// A side sheet (.nk-sheet) for a change to the item: its title and a close, the screen's body (its fields), the command
// it runs and, when given, the YAML it applies, each behind its Show button (codeButtons, #3409; a function is read when
// the button is pressed; words: COMMAND_WORDS's, in the screen's language, with cancel and close, the sheet's own), and Cancel beside the verb. save(), when
// given, may return false to keep the sheet open (a required field is empty), or a promise of it (a write the API may
// refuse, said in the sheet): while it runs the verb is busy, the sheet's buttons and Escape wait, one write at a time. On a
// desktop it slides in at the right; on a phone it takes the whole window. Resolves true once saved, false when closed.
// feedback, { saved, failed, unknown } (#4461, NDS AF5): save()'s promise ends in the outcome that fills the sheet
// (outcome.js), green with the title saved, or red when it resolves { why, next }, with failed, or with unknown when no
// answer of the API says whether it was saved (known: false). A title is its parts, [before, name, after]. false still
// keeps the form, with what it says itself (an approval that holds the write), and { held: true } closes the sheet, which
// resolves "held", for the caller to say it. feedback may be a function, read when the outcome is drawn (#4470). The browser's back closes no sheet whose
// write runs. leaving, { holds(), ask() } (#4755): while holds() says that closing it would lose what was typed, Escape, Cancel and the close ask
// first, ask() being a promise of yes, and a click outside does nothing.
export function sheet(anchor, { title, body, verb = "Save", command, yaml, words, save, feedback, leaving } = {}) {
  const doc = anchor.ownerDocument;
  const name = text(title, NAME_MOST);
  const said = { ...sheetWords(doc), ...words };
  return modal(anchor, (box, close, dismiss) => {
    if (leaving) {
      guards.set(box, leaving);
    }
    box.className = "nk-sheet";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", name);
    const head = doc.createElement("header");
    head.className = "nk-sheet-head";
    const heading = doc.createElement("h2");
    heading.className = "nk-sheet-title";
    heading.textContent = name;
    const shut = doc.createElement("button");
    shut.type = "button";
    shut.className = "nk-icon-action";
    shut.dataset.act = "close";
    shut.setAttribute("aria-label", said.close);
    shut.append(icon(doc, "close"));
    head.append(heading, shut);
    const content = doc.createElement("div");
    content.className = "nk-sheet-body";
    if (body) {
      content.append(body);
    }
    const shows = command ? codeButtons(doc, { command: typeof command === "function" ? () => command(body) : command, yaml, words }) : null;
    if (shows) {
      content.append(shows);
    }
    const actions = doc.createElement("footer");
    actions.className = "nk-sheet-actions";
    const cancel = actionButton(doc, said.cancel, "cancel", "text");
    const ok = actionButton(doc, text(verb, LABEL_MOST) || "Save", "ok", "filled");
    actions.append(cancel, ok);
    box.append(head, content, actions);
    shut.addEventListener("click", dismiss);
    cancel.addEventListener("click", dismiss);
    // What waits while a save runs: the Show buttons too, so no modal opens over a sheet about to go away.
    const waits = [ok, cancel, shut, ...(shows ? shows.children : [])];
    let saving = false;
    ok.addEventListener("click", async () => {
      if (saving) {
        return;
      }
      const answer = save ? save(body) : true;
      if (!answer || typeof answer.then !== "function") {
        if (answer !== false) {
          close(true);
        }
        return;
      }
      saving = true;
      box.setAttribute("data-holding", "");
      for (const node of waits) {
        node.disabled = true;
      }
      ok.setAttribute("aria-busy", "true");
      let kept = false;
      try {
        kept = await answer;
      } catch {
        kept = false;
      }
      saving = false;
      box.removeAttribute("data-holding");
      for (const node of waits) {
        node.disabled = false;
      }
      ok.removeAttribute("aria-busy");
      if (feedback) {
        await ended(box, close, ok, { answer: kept, feedback, send: async () => save(body) });
        return;
      }
      if (kept !== false && box.isConnected) {
        close(true);
      } else if (box.isConnected && !box.contains(box.getRootNode().activeElement)) {
        // Disabled while it ran, the button lost the focus: refused, it has it again, unless save() gave it to a field.
        ok.focus();
      }
    });
    return content.querySelector("input:not([readonly]), select, textarea") || shut;
  });
}

// The snackbar shown now, at most one in a document: a new one replaces it, which then resolves null.
let snacked = null;
let snackBar = null;

// Material 3: a snackbar sits above the FAB, which rises while it shows (#3253), only when the two would meet. Checked
// when the snackbar shows and when a FAB appears under one (a delete that goes back to the list, where the FAB is).
export function snackRoom(doc) {
  const fab = doc.querySelector(".nk-fab-menu:not([hidden])");
  const bar = snackBar && snackBar.isConnected ? snackBar : null;
  if (bar && fab && fab.getBoundingClientRect().left < bar.getBoundingClientRect().right) {
    doc.documentElement.style.setProperty("--nk-snack-room", `${bar.offsetHeight + 8}px`);
  } else {
    doc.documentElement.style.removeProperty("--nk-snack-room");
  }
}

// The snackbar's own words, in the document's language, as item-header.js reads them.
const SNACK_WORDS = { en: { dismiss: "Dismiss" }, pt: { dismiss: "Fechar" } };
const snackWords = (doc) => SNACK_WORDS[String((doc.documentElement && doc.documentElement.lang) || "").slice(0, 2)] || SNACK_WORDS.en;

// What takes an Escape before a refusal does: an open dialog, a sheet a screen draws itself, the shell's drawer and the
// wall's sheet. A menu, the FAB's dial and a field take theirs on their own node and prevent it.
const OVER = 'dialog[open], [aria-modal="true"], .tabs[data-open], .wall-sheet';
const over = (root) => [...root.querySelectorAll("*")].some((each) => (each.matches(OVER) && each.getClientRects().length) || (each.shadowRoot && over(each.shadowRoot)));

// A node and everything around it, out of its shadow roots too, the nearest first.
function around(node) {
  const found = [];
  for (let at = node; at; at = at.parentNode || at.host) {
    found.push(at);
  }
  return found;
}

// A refusal's ways to end that a snack, which goes by itself, does not need: Escape, when nothing over it takes it, its
// own place gone (a redraw, its dialog closed), another screen shown (the shell's nereus-screen, #3516) and another
// language, since its words are the caller's and would stay in the one before. Calls end once; answers what stops the watch.
function watchRefusal(bar, dialog, end) {
  const doc = bar.ownerDocument;
  // On the root element, after the pieces' own keys and before the document's (a Split's whole width, the wall): one
  // Escape does one thing. The path is asked too: a sheet that hid itself on this very key is no longer open.
  const keys = (event) => {
    if (event.key !== "Escape" || event.defaultPrevented || !bar.getClientRects().length) {
      return;
    }
    if (event.composedPath().some((each) => each.matches && each.matches(OVER)) || over(doc)) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    end();
  };
  const closed = () => {
    if (!dialog.open) {
      end();
    }
  };
  const gone = new doc.defaultView.MutationObserver(() => {
    if (!bar.isConnected) {
      end();
    }
  });
  // An observer does not see out of a shadow root: each root up to the document is watched.
  for (const root of around(bar).filter((each) => each.nodeType === 11 || each === doc)) {
    gone.observe(root, { childList: true, subtree: true });
  }
  const spoken = doc.documentElement.lang;
  const translated = new doc.defaultView.MutationObserver(() => {
    if (doc.documentElement.lang !== spoken) {
      end();
    }
  });
  translated.observe(doc.documentElement, { attributes: true, attributeFilter: ["lang"] });
  doc.documentElement.addEventListener("nereus-screen", end);
  doc.documentElement.addEventListener("keydown", keys);
  if (dialog) {
    dialog.addEventListener("close", closed);
  }
  return () => {
    gone.disconnect();
    translated.disconnect();
    doc.documentElement.removeEventListener("nereus-screen", end);
    doc.documentElement.removeEventListener("keydown", keys);
    if (dialog) {
      dialog.removeEventListener("close", closed);
    }
  };
}

// Gives the focus to the first of the places (around the anchor, nearest first) that takes it: the anchor itself, else a
// control inside it, else one beside it. Never the page's body while a control can take it.
function focusNear(places) {
  const takes = (node) => {
    node.focus();
    return node.getRootNode().activeElement === node;
  };
  const here = places.filter((each) => each.isConnected);
  if (here[0] === places[0] && takes(places[0])) {
    return;
  }
  here.some((each) => each.querySelectorAll && focusables(each).some(takes));
}

// After a box whose anchor's screen was left while it held (#4471), and nothing took the focus: something of the screen shown.
export function focusShown(anchor) {
  if (anchor.isConnected && !anchor.getClientRects().length && anchor.ownerDocument.activeElement === anchor.ownerDocument.body) {
    focusNear(around(anchor));
  }
}

// The one message on screen (.nk-snack) that snack and refused draw: its text, its one button (label) and its close, in
// the anchor's root. A new one replaces it. Resolves true when the button is picked, false when it closed any other way,
// and gives the focus back to the anchor when the focus was in it. With a timeout it goes by itself, waiting while
// pointed at or focused; with none it stays. A refusal goes in the anchor's open dialog, since the page under a modal
// cannot be used, and in the page when the anchor's screen has left it.
function message(anchor, { role, label, refusal = false, lines, timeout = 0 }) {
  if (snacked) {
    snacked(false);
  }
  const doc = anchor.ownerDocument;
  const root = anchor.getRootNode();
  const dialog = refusal && anchor.isConnected ? anchor.closest("dialog[open]") : null;
  const host = dialog || (root.nodeType === 11 && (!refusal || anchor.isConnected) ? root : doc.body);
  // Kept now: a redraw may take the anchor away while the refusal shows.
  const places = refusal ? around(anchor) : [];
  const bar = doc.createElement("div");
  bar.className = "nk-snack";
  bar.setAttribute("role", role);
  if (refusal) {
    bar.dataset.refused = "";
  }
  const words = doc.createElement(refusal ? "div" : "span");
  words.className = "nk-snack-text";
  // Filled a frame later, so a live region that just appeared announces it.
  const filled = lines.map(([name, said]) => {
    if (!name) {
      return [words, said];
    }
    const line = doc.createElement("p");
    line.className = name;
    words.append(line);
    return [line, said];
  });
  bar.append(words);
  let button = null;
  if (label) {
    button = doc.createElement("button");
    button.type = "button";
    button.className = "nk-snack-action";
    button.dataset.act = "action";
    button.textContent = label;
    bar.append(button);
  }
  const shut = doc.createElement("button");
  shut.type = "button";
  shut.className = "nk-snack-close";
  shut.dataset.act = "close";
  shut.setAttribute("aria-label", snackWords(doc).dismiss);
  shut.append(icon(doc, "close"));
  bar.append(shut);
  return new Promise((resolve) => {
    let timer = null;
    let unwatch = () => {};
    const done = (picked) => {
      if (snacked !== done) {
        return;
      }
      snacked = null;
      snackBar = null;
      clearTimeout(timer);
      unwatch();
      doc.documentElement.style.removeProperty("--nk-snack-room");
      const held = bar.contains(root.activeElement || doc.activeElement);
      bar.remove();
      if (held && refusal) {
        focusNear(places);
      } else if (held && anchor.isConnected) {
        anchor.focus();
      }
      resolve(picked);
    };
    snacked = done;
    if (button) {
      button.addEventListener("click", () => done(true));
    }
    shut.addEventListener("click", () => done(false));
    const wait = () => clearTimeout(timer);
    // It goes after the whole timeout once left.
    const go = () => {
      clearTimeout(timer);
      timer = setTimeout(() => done(false), timeout);
    };
    if (timeout) {
      bar.addEventListener("pointerenter", wait);
      bar.addEventListener("pointerleave", go);
      bar.addEventListener("focusin", wait);
      bar.addEventListener("focusout", go);
    }
    host.append(bar);
    snackBar = bar;
    if (refusal) {
      unwatch = watchRefusal(bar, dialog, () => done(false));
    }
    snackRoom(doc);
    doc.defaultView.requestAnimationFrame(() => {
      for (const [line, said] of filled) {
        line.textContent = said;
      }
      // Measured again with its words in: a refusal takes several lines, and the FAB rises above all of them.
      if (snacked === done) {
        snackRoom(doc);
      }
    });
    if (timeout) {
      go();
    }
  });
}

// The snackbar (.nk-snack): one line that says what was done in the action's own verb (doneText), an optional action
// (Undo) and a close, above the status bar. It goes by itself after timeout ms. Resolves with the action's label when
// it is picked, null otherwise.
export function snack(anchor, words, { action, timeout = 5000 } = {}) {
  const label = text(action, LABEL_MOST);
  return message(anchor, { role: "status", label, lines: [["", text(words, LINE_MOST)]], timeout }).then((picked) => (picked ? label : null));
}

// A refusal, or "nothing changed" (NDS M2): what did not happen, why, and what comes next. next is { label, run }, the
// message's button, or a sentence when the step is another person's. A field missing throws a TypeError that names it.
// It stays until it is closed (its button, Escape) or its step is taken, and goes with the dialog it is in, with the screen
// it was said on and with the language.
// Resolves true once the step was taken, run called once, and rejects with run's own error; else false.
export function refused(anchor, { what, why, next } = {}) {
  const need = (value, name, most = LINE_MOST) => {
    const said = text(value, most);
    if (!said) {
      throw new TypeError(`refused needs ${name}`);
    }
    return said;
  };
  const lines = [["nk-snack-what", need(what, "what: what did not happen")], ["nk-snack-why", need(why, "why")]];
  if (!anchor) {
    throw new TypeError("refused needs an anchor: the control pressed");
  }
  let label = "";
  if (typeof next === "string") {
    lines.push(["nk-snack-next", need(next, "next: the step")]);
  } else if (next && typeof next.run === "function") {
    label = need(next.label, "next.label", LABEL_MOST);
  } else {
    throw new TypeError("refused needs next: { label, run }, or a sentence when the step is another person's");
  }
  return message(anchor, { role: "alert", label, refusal: true, lines }).then(async (picked) => {
    if (!picked) {
      return false;
    }
    if (label) {
      await next.run();
    }
    return true;
  });
}
