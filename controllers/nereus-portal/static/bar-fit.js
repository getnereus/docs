// The one top bar from 840 px (#4691, nds/patterns/list-and-item): the context, the way back, the path, the opened item's name with its
// stepper, and the search share one row, so something gives way when they do not fit. What, in one order, is STEPS; app.css shortens
// each while its word is in the bar's data-short. The menu button never moves (NDS NV1), and the item's name is the last to be cut.
//   brand    the word Nereus, beside a menu that is away
//   parents  the active Project's parents, behind "…", which opens the context
//   search   the search field, to its first word
//   project  the active Project's and the Organization's names, to 22 characters
//   path     where the item sits, to what is left of the row
//   lens     the search, to its icon
//   name     the Project to 12 characters and the Organization to its icon; then the item's name takes what is left, and is cut
export const STEPS = ["brand", "parents", "search", "project", "path", "lens", "name"];

// The steps a bar takes: one more, in their order, until fits(taken) says that all is in sight, or none is left.
export function fitted(fits, steps = STEPS) {
  const taken = [];
  while (!fits(taken) && taken.length < steps.length) {
    taken.push(steps[taken.length]);
  }
  return taken;
}

// Keeps the bar fitted: on a change of its width or of what it says, and as the search opens its field. titles: the path, the name and the stepper; last: the bar's
// last pieces, the first in sight is measured; wide: the MediaQueryList of the one row. An observer hears a change before the next frame, so nothing is seen moving.
export function followBar(bar, { titles, last, wide }) {
  const view = bar.ownerDocument.defaultView;
  const right = (node) => node.getBoundingClientRect().right;
  const fit = () => {
    if (!wide.matches) {
      bar.removeAttribute("data-short");
      return;
    }
    const before = bar.dataset.short;
    const taken = fitted((steps) => {
      bar.dataset.short = steps.join(" ");
      // A row's overflow counts neither its own padding nor a box that shrank under its words.
      return right([last].flat().find((each) => each.getClientRects().length) ?? titles) <= right(bar) - parseFloat(view.getComputedStyle(bar).paddingRight) + 0.5 && titles.scrollWidth <= titles.clientWidth + 1;
    }).join(" ");
    if (before !== taken) {
      bar.dataset.short = taken;
    }
  };
  const words = new view.MutationObserver(fit);
  words.observe(bar, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["hidden", "data-jump"] });
  new view.ResizeObserver(fit).observe(bar);
  wide.addEventListener("change", fit);
  fit();
}
