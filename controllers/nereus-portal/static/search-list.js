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

// The one Enter takes after typing: the first, never the one that takes them all, which only a press or the arrows choose; -1 when there is none.
export const ledTo = (shown, typed) => (typed.trim() ? shown.findIndex((each) => !each.every) : -1);

let lists = 0;

// field: the kit's field ({ name, label, required, help, placeholder }); items(): the options, { id, title (id when left out), sub, every },
// every being the one that takes them all, drawn apart from the others; none(typed): what an empty list says; pick(id): told of each change, null once what
// is typed is no option. Answers { node, box (the field, for mark), input, value(), set(id) }, set saying nothing to pick.
export function searchList(doc, { items, none, pick, ...spec }) {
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
  glyph.append(icon(doc, "search"));
  input.before(glyph);
  node.append(box, list);

  let value = null;
  let shown = [];
  let at = -1;
  const nameOf = (item) => item.title || item.id;
  // The field and its options to the top of what scrolls, when the options would end under its edge.
  const lift = () => {
    const pane = node.closest(".nk-form-dialog-body, .nk-sheet-body");
    if (pane && !list.hidden && list.getBoundingClientRect().bottom > pane.getBoundingClientRect().bottom) {
      pane.scrollTop += node.getBoundingClientRect().top - pane.getBoundingClientRect().top - 8;
    }
  };
  const seen = doc.defaultView.visualViewport;
  const close = () => {
    list.hidden = true;
    at = -1;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    seen?.removeEventListener("resize", lift);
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
    close();
  };
  const choose = (item) => {
    take(item);
    pick(value);
  };
  const open = () => {
    // One chosen narrows nothing: to choose another, all of them are there.
    const typed = value === null ? input.value.trim() : "";
    shown = narrowed(items(), typed);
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
      empty.textContent = none(typed);
      list.append(empty);
    }
    if (list.hidden) {
      list.hidden = false;
      seen?.addEventListener("resize", lift);
    }
    input.setAttribute("aria-expanded", "true");
    input.removeAttribute("aria-activedescendant");
    list.scrollTop = 0;
    point(ledTo(shown, typed));
    lift();
  };
  // The field keeps the focus while an option is pressed.
  list.addEventListener("mousedown", (event) => event.preventDefault());
  input.addEventListener("input", () => {
    if (value !== null) {
      value = null;
      pick(null);
    }
    open();
  });
  input.addEventListener("focus", () => value === null && open());
  input.addEventListener("click", () => list.hidden && open());
  input.addEventListener("blur", () => {
    close();
    const typed = input.value.trim().toLowerCase();
    const same = value === null && typed && items().find((item) => !item.every && [item.id, nameOf(item)].some((each) => each.toLowerCase() === typed));
    if (same) {
      choose(same);
    }
  });
  input.addEventListener("keydown", (event) => {
    if (event.isComposing) {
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
  };
}
