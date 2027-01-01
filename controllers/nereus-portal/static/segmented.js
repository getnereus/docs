// The NDS's segmented choice moves (#4904, nds/components/segmented): on a pick, the chosen option's fill slides from the
// option pressed before. One listener for the page, reaching the choices inside a screen's shadow root too, so a screen keeps
// its markup: a button per option with aria-pressed, pressed in its own click handler. The motion is kit.css's; here only
// where it starts. A choice the screen sets by itself (its first draw, a route, the step of history) simply changes.
"use strict";

(() => {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const chosen = (group) => group.querySelector(':scope > [aria-pressed="true"]');
  const ending = new WeakMap();

  const rest = (button) => {
    window.clearTimeout(ending.get(button));
    button.removeAttribute("data-slide");
    button.style.removeProperty("--nk-from-left");
    button.style.removeProperty("--nk-from-right");
  };

  // In the capture phase: the screen's handler has not moved the press yet.
  document.addEventListener("click", (event) => {
    const path = event.composedPath();
    const group = path.find((each) => each.classList && each.classList.contains("nk-segmented"));
    const from = group && chosen(group);
    if (!from || reduced.matches) {
      return;
    }
    const root = group.getRootNode();
    const place = [...root.querySelectorAll(".nk-segmented")].indexOf(group);
    const options = group.children.length;
    const was = { at: [...group.children].indexOf(from), left: from.offsetLeft, right: from.offsetLeft + from.offsetWidth };
    // Still sliding: the next slide starts where its fill is now.
    if (from.hasAttribute("data-slide")) {
      const fill = window.getComputedStyle(from, "::before");
      was.left += parseFloat(fill.left);
      was.right -= parseFloat(fill.right);
    }
    // Before the next paint, after every handler of the click. A screen that drew the choice anew has it at the same place.
    window.requestAnimationFrame(() => {
      const now = group.isConnected ? group : root.querySelectorAll(".nk-segmented")[place];
      const to = now && now.children.length === options ? chosen(now) : null;
      if (!to || [...now.children].indexOf(to) === was.at) {
        return;
      }
      [...now.children].forEach(rest);
      to.style.setProperty("--nk-from-left", `${was.left - to.offsetLeft}px`);
      to.style.setProperty("--nk-from-right", `${to.offsetLeft + to.offsetWidth - was.right}px`);
      to.setAttribute("data-slide", "");
      ending.set(to, window.setTimeout(() => rest(to), 300));
    });
  }, true);
})();
