// The NDS rows of facts (#4480, nds/components/fact-rows): what is known of one thing, in the kit's card of rows
// (.nk-card.nk-settings), each fact a small label over its value. A row that opens something is a button with a chevron;
// two short facts share a row only while every word of both fits on one line there (fitFacts).
import { agentMark, nameOf } from "./agent-mark.js";
import { icon } from "./icons.js";

const piece = (doc, tag, className, text = "") => {
  const node = doc.createElement(tag);
  node.className = className;
  if (text) {
    node.textContent = text;
  }
  return node;
};

// One fact. `glyph` is its leading icon (icons.js), `line` a sentence under the value, `tone` "warn" for an icon that asks
// for a look; `value` may be a list, one line for each, and a row that goes on from the one over it has no `glyph` and no `label`: `name` says to a screen reader what it is, a button's whole name or the term of the others. With `open` the row is a button that calls it, with a chevron; `end` is a control of its own at the end of
// a row that opens nothing.
export function factRow(doc, { glyph, label, value, line = "", tone = "", name = "", open = null, end = null }) {
  const row = piece(doc, open ? "button" : "div", "nk-fact");
  if (open) {
    row.type = "button";
    row.addEventListener("click", open);
  }
  row.toggleAttribute("data-list", Array.isArray(value) && value.length > 1);
  if (open && name) {
    row.setAttribute("aria-label", name);
  }
  const lead = piece(doc, "span", "nk-setting-lead");
  lead.setAttribute("aria-hidden", "true");
  if (tone) {
    lead.dataset.tone = tone;
  }
  if (glyph) {
    lead.append(icon(doc, glyph));
  }
  // A term and its definition, so a screen reader says them apart; a button is read whole, and holds no list.
  const [box, term, definition] = open ? ["span", "span", "span"] : ["dl", "dt", "dd"];
  const text = piece(doc, box, "nk-fact-text");
  text.append(...(label ? [piece(doc, term, "nk-fact-label", label)] : name && !open ? [piece(doc, term, "nk-said", name)] : []), ...[value].flat().map((each) => piece(doc, definition, "nk-fact-value", each)));
  row.append(lead, text);
  if (line) {
    row.append(piece(doc, "span", "nk-fact-line", line));
  }
  const last = open ? icon(doc, "chevron-right") : end;
  if (last) {
    last.classList.add("nk-fact-end");
    row.append(last);
  }
  return row;
}

// Two short facts on one row; one alone is a row like any other.
export function factPair(doc, ...rows) {
  const shown = rows.filter(Boolean);
  if (shown.length < 2) {
    return shown[0] || null;
  }
  const pair = piece(doc, "div", "nk-fact-pair");
  if (shown.some((row) => row.tagName === "BUTTON")) {
    pair.dataset.target = "";
  }
  pair.append(...shown);
  return pair;
}

// A group of facts under its short heading; an empty row (null) is left out.
export function factCard(doc, title, ...rows) {
  const card = piece(doc, "section", "nk-card nk-settings nk-fact-card");
  if (title) {
    card.append(piece(doc, "h3", "nk-card-title", title));
  }
  card.append(...rows.filter(Boolean));
  return card;
}

// Who the facts are about: the large mark, the name (`kind` as agentMark's), a line and the state (`tone` ok, warn, error
// or neutral); `hue` as agentMark's. The owner is the line's to say.
export function identity(doc, ref, { kind = "agent", line = "", state = "", tone = "neutral", hue } = {}) {
  const head = piece(doc, "div", "nk-identity");
  const text = piece(doc, "div", "nk-identity-text");
  text.append(piece(doc, "b", "nk-identity-name", nameOf(ref, kind)));
  if (line) {
    text.append(piece(doc, "span", "nk-identity-line", line));
  }
  if (state) {
    const word = piece(doc, "span", "nk-item-state", state);
    word.dataset.tone = tone;
    text.append(word);
  }
  head.append(agentMark(doc, ref, { kind, size: "large", hue }), text);
  return head;
}

// Stacks each pair under `root` whose words do not fit side by side, and puts back the ones that do.
export function fitFacts(root) {
  for (const pair of root.querySelectorAll(".nk-fact-pair")) {
    pair.removeAttribute("data-stacked");
    const words = [...pair.querySelectorAll(".nk-fact-label, .nk-fact-value, .nk-fact-line")];
    if (words.some((text) => text.scrollWidth > text.clientWidth)) {
      pair.dataset.stacked = "";
    }
  }
}

// Fits the pairs under `root` now and whenever its size, a pair's (a hidden panel shown) or its words change; answers the
// function that stops it. The fit waits for the next frame, so a pair it stacks never resizes inside the observer's own
// turn, and it writes attributes alone, which the watch of the words does not hear: it settles.
export function watchFacts(root) {
  const view = root.ownerDocument.defaultView;
  let frame = 0;
  const later = () => {
    frame = frame || view.requestAnimationFrame(() => {
      frame = 0;
      fitFacts(root);
    });
  };
  const sizes = new view.ResizeObserver(later);
  const watchSizes = () => {
    sizes.disconnect();
    for (const box of [root, ...root.querySelectorAll(".nk-fact-pair")]) {
      sizes.observe(box);
    }
  };
  const words = new view.MutationObserver(() => {
    watchSizes();
    later();
  });
  words.observe(root, { childList: true, characterData: true, subtree: true });
  watchSizes();
  fitFacts(root);
  return () => {
    sizes.disconnect();
    words.disconnect();
    view.cancelAnimationFrame(frame);
  };
}
