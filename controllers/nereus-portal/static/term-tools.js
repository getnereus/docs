// The controls of a terminal's text (#3775, first used by the NDS's logs, #3791; the mockup
// docs/specs/0017-user-onboarding/project-picker-v2.html): A− and A+ change its size, Wrap lines turns wrapping on and off.
// The one drawing of them, for whatever shows a terminal's text: termTools(doc, { target }) returns the three buttons
// (.nk-term-tools) and writes what is chosen on target, --nk-term-size and data-wrap ("on", "off"), for kit.css to read.
// What a person chooses is kept in this browser (localStorage nereus.term, "<size>:<1, 0 or nothing>") for the next one.

export const TERM_WORDS = {
  en: { tools: "Text", smaller: "Smaller text", larger: "Larger text", wrap: "Wrap lines" },
  "pt-BR": { tools: "Texto", smaller: "Texto menor", larger: "Texto maior", wrap: "Quebrar linhas" },
};

export const SIZES = Object.freeze({ least: 11, most: 19, first: 13 });

const KEY = "nereus.term";

export const resized = (size, step) => Math.min(SIZES.most, Math.max(SIZES.least, size + step));

// What was kept: { size, wrap }, wrap null when the person never chose; anything else that is stored counts as nothing.
export function termView(kept) {
  const [, size, wrap] = /^(\d\d):([01]?)$/.exec(kept || "") || [];
  const known = Number(size) >= SIZES.least && Number(size) <= SIZES.most;
  return { size: known ? Number(size) : SIZES.first, wrap: known && wrap ? wrap === "1" : null };
}

function load(doc) {
  try {
    return termView(doc.defaultView.localStorage.getItem(KEY));
  } catch {
    // Storage blocked (a private window): as on a first visit.
    return termView(null);
  }
}

function keep(doc, { size, wrap }) {
  try {
    doc.defaultView.localStorage.setItem(KEY, `${size}:${wrap === null ? "" : Number(wrap)}`);
  } catch {
    // It holds while this one is open.
  }
}

// wrap: whether lines wrap until the person chooses. change(apply) runs apply, for a caller that keeps its place in the text.
export function termTools(doc, { target, lang = "en", wrap = false, change = (apply) => apply() }) {
  const words = Object.hasOwn(TERM_WORDS, lang) ? TERM_WORDS[lang] : TERM_WORDS.en;
  const view = load(doc);
  const wraps = () => (view.wrap === null ? wrap : view.wrap);
  const node = doc.createElement("div");
  node.className = "nk-term-tools";
  node.setAttribute("role", "group");
  node.setAttribute("aria-label", words.tools);
  const button = (act, text, label, press) => {
    const each = doc.createElement("button");
    each.type = "button";
    each.className = "nk-term-tool";
    each.dataset.act = act;
    each.textContent = text;
    if (label !== text) {
      each.setAttribute("aria-label", label);
      each.title = label;
    }
    each.addEventListener("click", () => {
      press();
      keep(doc, view);
      change(draw);
    });
    node.append(each);
    return each;
  };
  const smaller = button("smaller", "A−", words.smaller, () => { view.size = resized(view.size, -1); });
  const larger = button("larger", "A+", words.larger, () => { view.size = resized(view.size, 1); });
  const lines = button("wrap", words.wrap, words.wrap, () => { view.wrap = !wraps(); });
  function draw() {
    target.style.setProperty("--nk-term-size", `${view.size}px`);
    target.dataset.wrap = wraps() ? "on" : "off";
    // At a limit it says so and does nothing, but is never disabled: the focus would fall to the page.
    smaller.setAttribute("aria-disabled", String(view.size <= SIZES.least));
    larger.setAttribute("aria-disabled", String(view.size >= SIZES.most));
    lines.setAttribute("aria-pressed", String(wraps()));
  }
  draw();
  return node;
}
