// Search or jump to (#2953, the redesign #2942): the one field of the top bar. It searches a small index the page
// already holds, never the API: the shell gives the entries it knows when a person types (the destinations, the tabs the
// screens declared, the items of the lists in memory, the settings), and asks each mounted screen that has a
// search(text) method for up to five of its own, after a short wait. An entry is { kind, title, line, route | open }:
// a kind of KINDS, the name the text is compared with, where it is ("Environment in shop"), and a route of the portal
// (a hash) or a function that opens it. The pure part (the ranking, what a screen may offer, the keys) has a node test
// (test_jump.mjs); jumpField() is the field's behaviour, a combobox over a listbox, with every text through textContent.

// The order of two entries that match alike: a screen, a tab, an item of a list, a setting.
export const KINDS = ["screen", "tab", "item", "setting"];
// How many results show.
export const MOST = 8;
// How many items one screen may offer, and how long a text of its own may be.
export const OFFERED_MOST = 5;
const TEXT_MOST = 120;
const ROUTE_MOST = 300;
// How long the field waits, after the last key, before it asks the screens.
export const DEBOUNCE_MS = 150;

// A text as it is compared: no case, no accent, no space around it.
export function fold(text) {
  return (typeof text === "string" ? text : "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
}

// How a name holds the text: 0 the same, 1 at its start, 2 at a word's start, 3 inside it, -1 not at all (or no text).
export function score(title, text) {
  const name = fold(title);
  const wanted = fold(text);
  if (!wanted || !name) {
    return -1;
  }
  if (name === wanted) {
    return 0;
  }
  const at = name.indexOf(wanted);
  if (at < 0) {
    return -1;
  }
  if (at === 0) {
    return 1;
  }
  for (let from = at; from >= 0; from = name.indexOf(wanted, from + 1)) {
    if (!/[a-z0-9]/.test(name[from - 1])) {
      return 2;
    }
  }
  return 3;
}

// The results for a text: the entries whose name holds it, the best match first (a prefix before a substring), then by
// kind, then by name; MOST at most. Nothing typed finds nothing.
export function ranked(entries, text, most = MOST) {
  const found = [];
  for (const entry of Array.isArray(entries) ? entries : []) {
    const points = entry ? score(entry.title, text) : -1;
    if (points >= 0) {
      found.push({ entry, points, kind: KINDS.indexOf(entry.kind) < 0 ? KINDS.length : KINDS.indexOf(entry.kind), name: fold(entry.title) });
    }
  }
  found.sort((a, b) => a.points - b.points || a.kind - b.kind || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  return found.slice(0, most).map((each) => each.entry);
}

// What a screen's search(text) answered, checked: a screen is not the shell's code, so only a list counts, of up to
// OFFERED_MOST items with a title, a line and a route that is a hash of the portal the shell accepts (the screen's own).
export function offered(answer, accepts = () => true) {
  const clean = (value, most) => (typeof value === "string" ? value.trim().slice(0, most) : "");
  const found = [];
  for (const item of Array.isArray(answer) ? answer : []) {
    const title = item ? clean(item.title, TEXT_MOST) : "";
    const route = item && typeof item.route === "string" && item.route.length <= ROUTE_MOST ? item.route : "";
    if (title && route.startsWith("#/") && accepts(route)) {
      found.push({ kind: "item", title, line: clean(item.line, TEXT_MOST), route });
    }
    if (found.length === OFFERED_MOST) {
      break;
    }
  }
  return found;
}

// Ctrl K, and Cmd K on a Mac.
export function shortcut(event) {
  return Boolean(event) && (event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey && String(event.key).toLowerCase() === "k";
}

// How the shortcut is written beside the field.
export function shortcutName(platform) {
  return /mac|iphone|ipad/i.test(String(platform || "")) ? "⌘K" : "Ctrl K";
}

const NOT_TEXT = new Set(["button", "checkbox", "color", "file", "hidden", "image", "radio", "range", "reset", "submit"]);

// Whether a person types in this element: the shortcut leaves a text field alone.
export function typing(node) {
  if (!node) {
    return false;
  }
  const tag = String(node.tagName || "").toUpperCase();
  if (tag === "INPUT") {
    return !NOT_TEXT.has(String(node.type || "").toLowerCase());
  }
  return tag === "TEXTAREA" || tag === "SELECT" || node.isContentEditable === true;
}

// The result an arrow moves to, turning around at the ends.
export function moved(active, count, key) {
  if (count < 1) {
    return 0;
  }
  if (key === "ArrowDown") {
    return (active + 1) % count;
  }
  if (key === "ArrowUp") {
    return (active - 1 + count) % count;
  }
  return active;
}

// The element the keyboard is in, through the open shadow roots of the screens.
function focused(doc) {
  let at = doc.activeElement;
  while (at && at.shadowRoot && at.shadowRoot.activeElement) {
    at = at.shadowRoot.activeElement;
  }
  return at;
}

const same = (a, b) => Boolean(a && b) && a.kind === b.kind && a.title === b.title && a.line === b.line && (a.route || "") === (b.route || "");

// The field's behaviour. root holds everything (focus leaving it closes the results); bar gets data-jump="open" while
// the field is in use (it shows over the bar's title row then, #3323); field is the combobox, results the box under it
// with the listbox (list) and the "nothing matches" line (none); opener (the bar's search icon) and closer open and close it. entries() gives the
// shell's index now, asks(text) the promises of what the screens offer, glyph(entry) an entry's icon, go(entry) opens it;
// covered() says something lies over the bar (a dialog, a wall), and the shortcut then does nothing.
export function jumpField({ doc, root, bar, field, results, list, none, opener, closer, entries, asks = () => [], glyph, go, covered = () => false, wait = DEBOUNCE_MS }) {
  let found = [];
  let offers = [];
  let active = 0;
  let asked = 0;
  let timer = null;
  // Where the keyboard was when the field opened: closing gives it back there.
  let from = null;

  const mark = () => {
    const options = [...list.children];
    options.forEach((option, n) => option.setAttribute("aria-selected", String(n === active)));
    const chosen = options[active];
    if (chosen) {
      field.setAttribute("aria-activedescendant", chosen.id);
      if (typeof chosen.scrollIntoView === "function") {
        chosen.scrollIntoView({ block: "nearest" });
      }
    } else {
      field.removeAttribute("aria-activedescendant");
    }
  };

  const close = () => {
    asked += 1;
    clearTimeout(timer);
    field.value = "";
    offers = [];
    active = 0;
    draw();
    bar.removeAttribute("data-jump");
    opener.removeAttribute("tabindex");
  };

  // The field covers the icon that opens it: off the keyboard's path while the field is open.
  const opened = (came) => {
    if (bar.getAttribute("data-jump") !== "open") {
      from = came && came !== field && came !== opener ? came : null;
    }
    bar.setAttribute("data-jump", "open");
    opener.setAttribute("tabindex", "-1");
  };

  // Closed by Escape or its button, the field gives the keyboard back to where it came from, else to the icon that
  // opens it, while it shows.
  const back = () => {
    const to = from;
    from = null;
    field.blur();
    if (to && to.isConnected && typeof to.focus === "function") {
      to.focus();
    } else if (opener.offsetParent !== null) {
      opener.focus();
    }
  };

  const pick = (entry) => {
    close();
    field.blur();
    go(entry);
  };

  const option = (entry, n) => {
    const row = doc.createElement("div");
    row.className = "jump-option";
    row.id = `jump-option-${n}`;
    row.setAttribute("role", "option");
    row.dataset.kind = entry.kind;
    const icon = doc.createElement("span");
    icon.className = "jump-option-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.append(glyph(entry));
    const name = doc.createElement("span");
    name.className = "jump-option-name";
    name.textContent = entry.title;
    const line = doc.createElement("span");
    line.className = "jump-option-line";
    line.textContent = entry.line || "";
    row.append(icon, name, line);
    // A press keeps the keyboard in the field; the click opens the entry.
    row.addEventListener("mousedown", (event) => event.preventDefault());
    row.addEventListener("click", () => pick(entry));
    return row;
  };

  function draw() {
    const typed = Boolean(fold(field.value));
    found = typed ? ranked([...entries(), ...offers], field.value) : [];
    active = Math.min(active, Math.max(found.length - 1, 0));
    list.replaceChildren(...found.map(option));
    results.hidden = !typed;
    list.hidden = found.length === 0;
    none.hidden = found.length > 0;
    field.setAttribute("aria-expanded", String(typed));
    mark();
  }

  const open = () => {
    opened(focused(doc));
    field.focus();
    field.select();
  };

  field.addEventListener("focus", (event) => opened(event.relatedTarget));
  field.addEventListener("input", () => {
    asked += 1;
    const ticket = asked;
    clearTimeout(timer);
    offers = [];
    active = 0;
    draw();
    if (!fold(field.value)) {
      return;
    }
    const text = field.value;
    timer = setTimeout(() => {
      for (const asking of asks(text)) {
        Promise.resolve(asking).then((more) => {
          if (ticket !== asked || !Array.isArray(more) || more.length === 0) {
            return;
          }
          // The result the arrows are on stays the chosen one when more arrive.
          const chosen = found[active];
          offers.push(...more);
          draw();
          const at = found.findIndex((each) => same(each, chosen));
          active = at < 0 ? 0 : at;
          mark();
        }).catch(() => {});
      }
    }, wait);
  });
  field.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      active = moved(active, found.length, event.key);
      mark();
    } else if (event.key === "Enter") {
      event.preventDefault();
      if (found[active]) {
        pick(found[active]);
      }
    } else if (event.key === "Escape") {
      // The field's own Escape: the screen under it (a Split at the whole width) does not take it too.
      event.preventDefault();
      event.stopPropagation();
      close();
      back();
    }
  });
  root.addEventListener("focusout", (event) => {
    if (!event.relatedTarget || !root.contains(event.relatedTarget)) {
      close();
    }
  });
  opener.addEventListener("click", open);
  closer.addEventListener("mousedown", (event) => event.preventDefault());
  closer.addEventListener("click", () => {
    close();
    back();
  });
  doc.addEventListener("keydown", (event) => {
    // From anywhere but a text field, and only while the top bar shows with nothing over it.
    if (!shortcut(event) || bar.hidden || bar.offsetParent === null || covered()) {
      return;
    }
    const at = focused(doc);
    if (at !== field && typing(at)) {
      return;
    }
    event.preventDefault();
    open();
  });
  draw();
  return { open, close };
}
