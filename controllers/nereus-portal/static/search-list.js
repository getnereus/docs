// A list one searches, for a choice among many in a form (#4870, nds/components/form-dialog; the mockup
// docs/specs/portal-pattern/new-screens.html): the kit's field, and its options under it in the form's own flow, so a phone's keyboard
// never covers them. Typing narrows them, the arrows and Enter choose, and Escape closes the list and not the form (actions.js's modal
// leaves it that key). What an option says may come from a Reef: every text goes in as textContent.
import { field } from "./actions.js";
import { icon } from "./icons.js";

// The options what was typed leaves: by their name or by what they say under it; the one that takes them all by its name alone.
export function narrowed(items, typed) {
  const asked = typed.trim().toLowerCase();
  return items.filter(({ id, title = id, sub = "", every }) => !asked || (every ? [title] : [id, title, sub]).some((each) => each.toLowerCase().includes(asked)));
}

// The option that what was typed names whole, or undefined.
const named = (items, typed) => {
  const asked = typed.trim().toLowerCase();
  return asked ? items.find(({ id, title = id, every }) => !every && [id, title].some((each) => each.toLowerCase() === asked)) : undefined;
};

// The one Enter takes after typing: the one named whole, or the first, never the one that takes them all, which only a press or the arrows
// choose; -1 when there is none.
export const ledTo = (shown, typed) => (typed.trim() ? shown.indexOf(named(shown, typed) || shown.find((each) => !each.every)) : -1);

// How many options are drawn: thousands would freeze the field.
const MOST = 50;
const WORDS = {
  en: { more: `The first ${MOST} are shown. Type more to narrow the list.` },
  pt: { more: `Aparecem só ${MOST}. Digite mais para reduzir a lista.` },
};
const wordsOf = (doc) => WORDS[String(doc.documentElement.lang || "").slice(0, 2)] || WORDS.en;

// What is drawn of the options that match, and whether more do; the one named whole is always among them.
export function drawn(items, typed) {
  const all = narrowed(items, typed);
  if (all.length <= MOST) {
    return { shown: all, more: false };
  }
  const first = all.slice(0, MOST);
  const whole = named(all, typed);
  return { shown: whole && !first.includes(whole) ? [whole, ...first.slice(0, -1)] : first, more: true };
}

// What changes the form's height as a field loses the focus waits until the button pressed for it is up: it would go from under the
// pointer, and the press would do nothing.
const presses = new WeakMap();
export function afterPress(doc, run) {
  const waiting = presses.get(doc);
  if (waiting && waiting.down) {
    waiting.runs.push(run);
  } else {
    run();
  }
}
function watchPress(doc) {
  if (presses.has(doc)) {
    return;
  }
  const waiting = { down: false, runs: [] };
  presses.set(doc, waiting);
  doc.addEventListener("mousedown", () => {
    waiting.down = true;
  }, true);
  // After the click, which comes right behind it.
  doc.addEventListener("mouseup", () => doc.defaultView.setTimeout(() => {
    waiting.down = false;
    waiting.runs.splice(0).forEach((run) => run());
  }), true);
}

let lists = 0;

// field: the kit's field ({ name, label, required, help, placeholder }); items(): the options, { id, title (id when left out), sub, every },
// every being the one that takes them all, drawn apart from the others; none(typed): what an empty list says, shut when it says nothing; pick(id): told of each change, null once what
// is typed is no option. least: how many letters open the list; lead: the icon at the field's start; found(item): said under the field,
// with a check, of the one chosen, before its sub. Answers { node, box (the field, for mark), input, value(), set(id) }, set saying nothing to pick; refresh(), once
// items() answers others; and plain(), which leaves a text field that suggests nothing.
export function searchList(doc, { items, none, pick, least = 0, lead = "search", found = null, ...spec }) {
  watchPress(doc);
  const node = doc.createElement("div");
  node.className = "nk-search-list";
  const box = field(doc, spec);
  const input = box.querySelector("input");
  const list = doc.createElement("ul");
  lists += 1;
  list.id = `nk-search-list-${lists}`;
  list.className = "nk-search-list-options";
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", spec.label);
  list.hidden = true;
  for (const [name, value] of [["role", "combobox"], ["aria-expanded", "false"], ["aria-controls", list.id], ["aria-autocomplete", "list"], ["autocomplete", "off"], ["autocapitalize", "none"], ["spellcheck", "false"], ["enterkeyhint", "done"]]) {
    input.setAttribute(name, value);
  }
  const glyph = doc.createElement("span");
  glyph.className = "nk-search-list-glyph";
  glyph.append(icon(doc, lead));
  if (found) {
    const check = icon(doc, "check");
    check.setAttribute("class", "nk-search-list-check");
    glyph.append(check);
  }
  input.before(glyph);
  const said = doc.createElement("p");
  said.className = "nk-search-list-found";
  said.setAttribute("role", "status");
  // Beside the list and not in it: it is no option, and a screen reader says it as it changes.
  const more = doc.createElement("p");
  more.className = "nk-field-help nk-search-list-more";
  more.setAttribute("role", "status");
  const rest = (text) => {
    if (more.textContent !== text) {
      more.textContent = text;
    }
  };
  node.append(box, list, more, ...(found ? [said] : []));

  let value = null;
  let suggests = true;
  let shown = [];
  let at = -1;
  const nameOf = (item) => item.title || item.id;
  // The field and its options to the top of what scrolls, when the options would end under its edge.
  const lift = () => {
    const pane = node.closest(".nk-form-dialog-body, .nk-sheet-body");
    if (pane && !list.hidden && (more.textContent ? more : list).getBoundingClientRect().bottom > pane.getBoundingClientRect().bottom) {
      pane.scrollTop += node.getBoundingClientRect().top - pane.getBoundingClientRect().top - 8;
    }
  };
  const seen = doc.defaultView.visualViewport;
  const close = () => {
    list.hidden = true;
    rest("");
    at = -1;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    seen?.removeEventListener("resize", lift);
  };
  const confirm = (item) => {
    if (!found) {
      return;
    }
    node.toggleAttribute("data-found", Boolean(item));
    const name = doc.createElement("b");
    name.textContent = item ? found(item) : "";
    said.replaceChildren(...(item ? [icon(doc, "ready"), name, ` ${item.sub || ""}`] : []));
  };
  const point = (next) => {
    at = next;
    shown.forEach((_, index) => list.children[index].setAttribute("aria-selected", String(index === at)));
    if (at >= 0) {
      input.setAttribute("aria-activedescendant", list.children[at].id);
      list.children[at].scrollIntoView({ block: "nearest" });
    }
  };
  const take = (item) => {
    value = item.id;
    input.value = nameOf(item);
    afterPress(doc, () => {
      close();
      confirm(value === item.id ? item : null);
    });
  };
  const choose = (item) => {
    take(item);
    pick(value);
  };
  const open = (led = true) => {
    if (!suggests || input.value.trim().length < least) {
      close();
      return;
    }
    // One chosen narrows nothing: to choose another, all of them are there.
    const typed = value === null ? input.value.trim() : "";
    const matches = drawn(items(), typed);
    shown = matches.shown;
    const empties = shown.length ? "" : none(typed);
    if (!shown.length && !empties) {
      close();
      return;
    }
    list.replaceChildren(...shown.map((item, index) => {
      const option = doc.createElement("li");
      option.id = `${list.id}-${index}`;
      option.setAttribute("role", "option");
      option.setAttribute("aria-selected", "false");
      option.dataset.id = item.id;
      option.toggleAttribute("data-every", Boolean(item.every));
      const name = doc.createElement("b");
      name.textContent = nameOf(item);
      const sub = doc.createElement("small");
      sub.textContent = item.sub || "";
      option.append(name, ...(item.sub ? [sub] : []));
      option.addEventListener("click", () => {
        choose(item);
        input.focus();
      });
      return option;
    }));
    if (!shown.length) {
      const empty = doc.createElement("li");
      empty.className = "nk-search-list-none";
      empty.setAttribute("role", "option");
      empty.setAttribute("aria-disabled", "true");
      empty.textContent = empties;
      list.append(empty);
    }
    if (list.hidden) {
      list.hidden = false;
      seen?.addEventListener("resize", lift);
    }
    rest(matches.more ? wordsOf(doc).more : "");
    input.setAttribute("aria-expanded", "true");
    input.removeAttribute("aria-activedescendant");
    list.scrollTop = 0;
    point(led ? ledTo(shown, typed) : -1);
    lift();
  };
  // What was typed whole is that one, chosen.
  const settle = () => {
    const same = suggests && value === null && named(items(), input.value);
    if (same) {
      choose(same);
    }
  };
  // The field keeps the focus while an option is pressed.
  list.addEventListener("mousedown", (event) => event.preventDefault());
  input.addEventListener("input", () => {
    if (value !== null) {
      value = null;
      confirm(null);
      pick(null);
    }
    open();
  });
  const focused = () => input.getRootNode().activeElement === input;
  input.addEventListener("focus", () => value === null && open());
  input.addEventListener("click", () => list.hidden && open());
  input.addEventListener("blur", () => {
    afterPress(doc, () => focused() || close());
    settle();
  });
  input.addEventListener("keydown", (event) => {
    // One that suggests nothing is a text field: its Enter is the form's.
    if (!suggests || event.isComposing) {
      return;
    }
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (list.hidden) {
        open();
      } else if (shown.length) {
        point(event.key === "ArrowDown" ? (at + 1) % shown.length : at <= 0 ? shown.length - 1 : at - 1);
      }
    } else if (event.key === "Enter") {
      // Never the form's: a choice here saves nothing.
      event.preventDefault();
      if (!list.hidden && at >= 0) {
        choose(shown[at]);
      } else {
        close();
      }
    } else if (event.key === "Escape" && !list.hidden) {
      event.preventDefault();
      event.stopPropagation();
      close();
    }
  });
  return {
    node, box, input, value: () => value,
    set: (id) => {
      const item = items().find((each) => each.id === id);
      if (item) {
        take(item);
      }
    },
    // Nothing is led to: what Enter takes never changes under the person's hand.
    refresh: () => {
      if (!focused()) {
        settle();
      } else if (!list.hidden) {
        open(false);
      }
    },
    plain: () => {
      suggests = false;
      close();
      for (const name of ["role", "aria-expanded", "aria-controls", "aria-autocomplete"]) {
        input.removeAttribute(name);
      }
      glyph.replaceChildren(icon(doc, "lock"));
    },
  };
}
