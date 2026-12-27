// The NDS's one helper for the themes (#3467): every entry page uses it, so a theme added to the portal's list (static/theme.js,
// read here as window.nereusTheme.themes) is shown in every entry with no change to the pages. The page loads theme.js as a
// classic script in its <head>, then imports this module.
//
//   const theme = framedTheme();   // the theme named by ?theme=<id>, shown (not kept) on this page; null on the gallery
//   if (!theme) main.append(head, gallery(document));   // else draw the live entry
//
// The gallery draws one frame per theme, each on a phone (390 px) and on a desktop, and a picker at the top that shows one
// theme alone (or all of them).
//
//   main.append(head, await about(doc), gallery(doc));   // the entry's usage, or a guideline's rules, above the gallery
//
// about reads entry.json beside the page, which the docs build writes from entry.yaml (scripts/docs/nds, #3508): a
// component, a pattern or a screen shows its usage (when, when not, states, content, do, don't, and the guidelines it
// follows), a guideline its rules, one block per rule (data-nds-rule) with its check or its judgement.

// On the site the docs build writes the entry's page (scripts/docs/nds_pages.py, #3672) and publishes the entry's own page
// beside it as live.html, framed once per theme with ?theme=<id>&show=<state or rule>: framedTheme then shows only the part
// that holds the element with that data-nds-state (or data-nds-rule), and gives the frame the height of what it shows.

const SIZES = [["phone", "390 px"], ["desk", "desktop"]];

const h = (doc, tag, cls = "", text = "") => {
  const node = doc.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  return node;
};

// The portal's list of themes: [{ id, name, base, ... }].
export const themes = () => window.nereusTheme.themes;

// The theme the page was opened with (?theme=<id>) when the list has it: it is shown on this page only (theme.js, preview),
// and its id is answered. Without one (or with an id the list lacks) the page is the gallery: null.
export function framedTheme(search = location.search) {
  const asked = new URLSearchParams(search);
  const id = asked.get("theme");
  if (!id || !themes().some((theme) => theme.id === id)) {
    return null;
  }
  window.nereusTheme.preview(id);
  if (asked.get("show")) showAlone(document, asked.get("show"));
  if (window.frameElement) fitFrame(document, window.frameElement);
  return id;
}

// How long a part may take to be drawn before the whole entry shows instead of nothing.
const DRAWN_WITHIN = 4000;

// Only the part of .nds-demo that holds the element named shows; where that part holds others too, the element is outlined.
// Nothing by that name: the whole entry shows.
function showAlone(doc, name) {
  const root = doc.documentElement;
  const named = (node) => node.dataset.ndsState === name || node.dataset.ndsRule === name;
  const mark = () => {
    for (const node of doc.querySelectorAll("[data-nds-state], [data-nds-rule]")) {
      const part = named(node) && node.closest(".nds-demo > *");
      if (!part) continue;
      part.dataset.ndsShown = "";
      const others = [...part.querySelectorAll("[data-nds-state], [data-nds-rule]")].some((each) => !named(each));
      node.toggleAttribute("data-nds-pointed", others && node !== part);
    }
  };
  root.dataset.ndsShow = name;
  new MutationObserver(mark).observe(root, { childList: true, subtree: true, attributes: true, attributeFilter: ["data-nds-state", "data-nds-rule"] });
  mark();
  setTimeout(() => {
    if (!doc.querySelector("[data-nds-shown]")) delete root.dataset.ndsShow;
  }, DRAWN_WITHIN);
}

// The frame is as tall as what it shows, between two bounds: a part sized by its window would grow for ever.
function fitFrame(doc, frame) {
  const main = doc.querySelector("main");
  if (!main || !frame.closest(".nds-pane")) return;
  new ResizeObserver(() => {
    frame.style.height = `${Math.min(1400, Math.max(200, Math.ceil(main.getBoundingClientRect().height)))}px`;
  }).observe(main);
}

// The picker: All, then one button per theme; each press shows that theme's frames alone.
function picker(doc, figures) {
  const bar = h(doc, "div", "nds-picker");
  bar.setAttribute("role", "group");
  bar.setAttribute("aria-label", "Theme");
  const choose = (id) => {
    for (const button of bar.querySelectorAll("button")) {
      button.setAttribute("aria-pressed", String(button.dataset.ndsPick === id));
    }
    for (const figure of figures) {
      figure.hidden = id !== "all" && figure.dataset.ndsTheme !== id;
    }
  };
  for (const [id, name] of [["all", "All themes"], ...themes().map((theme) => [theme.id, theme.name])]) {
    const button = h(doc, "button", "", name);
    button.type = "button";
    button.dataset.ndsPick = id;
    button.addEventListener("click", () => choose(id));
    bar.append(button);
  }
  choose("all");
  return bar;
}

// The gallery: the picker and, for each theme, its frame on a phone and on a desktop (each an iframe of this page, opened with
// ?theme=<id>).
export function gallery(doc) {
  const frames = h(doc, "div", "nds-gallery");
  const figures = [];
  for (const [size, label] of SIZES) {
    for (const theme of themes()) {
      const figure = h(doc, "figure");
      figure.dataset.ndsTheme = theme.id;
      const frame = h(doc, "iframe", `nds-${size}`);
      frame.src = `?theme=${encodeURIComponent(theme.id)}`;
      frame.title = `${theme.name}, ${label}`;
      const scroll = h(doc, "div", "nds-scroll");
      scroll.append(frame);
      figure.append(h(doc, "figcaption", "", frame.title), scroll);
      figures.push(figure);
      frames.append(figure);
    }
  }
  const whole = h(doc, "div", "nds-themes");
  whole.append(picker(doc, figures), frames);
  return whole;
}

// The usage's lists, in the order they are drawn, with their headings.
const USAGE = [["when", "When"], ["not-when", "When not"], ["states", "States"], ["content", "Content"], ["do", "Do"], ["dont", "Don't"]];

// A state is "<name>: <sentence>": the name is drawn as code, the name of its element's data-nds-state.
function stateItem(doc, text) {
  const item = h(doc, "li");
  const at = text.indexOf(": ");
  if (at < 0) {
    item.textContent = text;
    return item;
  }
  item.append(h(doc, "code", "", text.slice(0, at)), doc.createTextNode(` ${text.slice(at + 2)}`));
  return item;
}

// An entry's usage: one list per key, and the guidelines it follows, each a link to its page.
export function usageView(doc, entry) {
  const section = h(doc, "section", "nds-usage");
  section.append(h(doc, "h2", "", "Usage"));
  for (const [key, title] of USAGE) {
    const list = h(doc, "ul");
    for (const text of entry.usage[key] || []) {
      list.append(key === "states" ? stateItem(doc, text) : h(doc, "li", "", text));
    }
    const block = h(doc, "div", `nds-usage-${key}`);
    block.append(h(doc, "h3", "", title), list);
    section.append(block);
  }
  if ((entry.follows || []).length) {
    const follows = h(doc, "p", "nds-follows", "Follows: ");
    for (const [at, name] of entry.follows.entries()) {
      const link = h(doc, "a", "", name);
      link.href = `../../guidelines/${encodeURIComponent(name)}/`;
      follows.append(...(at ? [doc.createTextNode(", ")] : []), link);
    }
    section.append(follows);
  }
  return section;
}

// A guideline's rules: one block per rule, its id, the rule and what holds it (a check, or why only a person can judge it).
export function rulesView(doc, entry) {
  const section = h(doc, "section", "nds-rules");
  section.append(h(doc, "h2", "", "Rules"));
  for (const rule of entry.rules || []) {
    const block = h(doc, "article", "nds-rule");
    block.dataset.ndsRule = rule.id;
    const holds = rule.check ? `Check: ${rule.check}` : `Judgement: ${rule.judgement || "none yet"}`;
    block.append(h(doc, "h3", "", rule.id), h(doc, "p", "nds-rule-text", rule.rule), h(doc, "p", "nds-rule-check", holds));
    section.append(block);
  }
  return section;
}

// The entry, read from entry.json beside the page; null when the page is served without it (the repository's tree, where
// only the docs build writes it).
export async function entryOf(doc, url = new URL("entry.json", doc.location.href)) {
  try {
    const response = await fetch(url);
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}

// The entry's usage or rules, drawn from entryOf; empty without entry.json.
export async function about(doc, url) {
  const box = h(doc, "div", "nds-about");
  const entry = await entryOf(doc, url);
  if (!entry) {
    return box;
  }
  if (entry.kind === "guideline") {
    box.append(rulesView(doc, entry));
  } else if (entry.usage) {
    box.append(usageView(doc, entry));
  }
  return box;
}
