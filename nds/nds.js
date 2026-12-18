// The NDS's one helper for the themes (#3467): every entry page uses it, so a theme added to the portal's list (static/theme.js,
// read here as window.nereusTheme.themes) is shown in every entry with no change to the pages. The page loads theme.js as a
// classic script in its <head>, then imports this module.
//
//   const theme = framedTheme();   // the theme named by ?theme=<id>, shown (not kept) on this page; null on the gallery
//   if (!theme) main.append(head, gallery(document));   // else draw the live entry
//
// The gallery draws one frame per theme, each on a phone (390 px) and on a desktop, and a picker at the top that shows one
// theme alone (or all of them).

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
  const id = new URLSearchParams(search).get("theme");
  if (!id || !themes().some((theme) => theme.id === id)) {
    return null;
  }
  window.nereusTheme.preview(id);
  return id;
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
