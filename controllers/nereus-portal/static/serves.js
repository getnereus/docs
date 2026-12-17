// The Serves card of New environment and Edit Environment (#3296, the mockup docs/specs/0017-user-onboarding/
// project-picker.html): the Projects an Environment serves, ticked by name in the context panel's multi mode. Its count,
// its groups by top-level Project and its rows are environments.js's servesView, the same the detail's card of #3297
// draws (five rows first there, three here); this module only draws it. Up to ten, "Show all" opens the rest in place;
// past ten, the panel's list.
import { servesOf, servesView } from "./environments.js";
import { icon } from "./icons.js";

export const SERVES_DIALOG_FIRST = 3;
export const SERVES_INLINE = 10;

// The card's view: the first three rows, or every one when open and ten or fewer.
export function dialogView(ids, projects, open) {
  const view = servesView(ids, projects, { first: SERVES_DIALOG_FIRST });
  return open && view.count <= SERVES_INLINE ? servesView(ids, projects, { first: SERVES_DIALOG_FIRST, open: true }) : view;
}

// servesBlock(doc, {view, active, wait, note, canChange, required}): the label and the card. view: a dialogView; active:
// the active Project's id, tagged on its row; wait: what the card waits for ("Loading…", a failure to read); note: a
// line in place of the rows (none yet); canChange: whether Change (data-act="change") may open the panel; required: the
// label's star. Show all is data-act="all" in place, and data-act="change" past ten.
export function servesBlock(doc, { view, active = null, wait = "", note = "", canChange = true, required = true }) {
  const make = (tag, className = "", words = null) => {
    const made = doc.createElement(tag);
    if (className) {
      made.className = className;
    }
    if (words !== null) {
      made.textContent = words;
    }
    return made;
  };
  const button = (className, words, data = {}) => {
    const made = make("button", className, words);
    made.type = "button";
    Object.assign(made.dataset, data);
    return made;
  };
  const n = view.count;
  const said = servesOf(view);
  const part = make("div", "env-wiz-serves");
  const label = make("p", "env-wiz-serves-label", "Serves");
  if (required) {
    label.append(make("span", "nk-field-star", "*"));
  }
  const card = make("section", "env-srv-card");
  card.toggleAttribute("data-missing", !n);
  const top = make("div", "env-srv-head");
  const glyph = make("span", "env-srv-icon");
  glyph.setAttribute("aria-hidden", "true");
  glyph.append(icon(doc, "account-tree"));
  const words = make("span", "env-srv-text");
  words.append(make("b", "env-srv-title", said.title), make("small", "env-srv-line", said.line));
  top.append(glyph, words);
  const body = make("div", "env-srv-body");
  if (wait) {
    body.append(make("div", "env-wiz-wait", wait));
  } else if (note) {
    body.append(make("p", "env-srv-note", note));
  }
  for (const each of view.groups.flatMap((group) => group.rows)) {
    const row = make("div", "env-srv-row");
    row.dataset.project = each.id;
    const tile = make("span", "nk-pick-tile", each.letters);
    tile.setAttribute("aria-hidden", "true");
    row.append(tile, make("span", "env-srv-path", each.path.join("/")));
    if (each.id === active) {
      row.append(make("span", "env-srv-tag", "active"));
    }
    body.append(row);
  }
  if (view.fold) {
    body.append(n <= SERVES_INLINE
      ? button("env-srv-more", view.fold.open ? "Show fewer" : `Show all ${n}`, { act: "all" })
      : button("env-srv-more", `+${n - SERVES_DIALOG_FIRST} more · Show all ${n}`, { act: "change" }));
  }
  const bar = make("div", "env-srv-foot");
  const change = button("nk-button", n ? "Change" : "Choose Projects", { act: "change", variant: "text" });
  change.disabled = !canChange;
  change.setAttribute("aria-haspopup", "dialog");
  bar.append(change);
  body.append(bar);
  card.append(top, body);
  part.append(label, card);
  return part;
}
