// The NDS's segmented choice moves (#4904, nds/components/segmented): on a pick, the chosen option's fill slides from the
// option pressed before. One listener for the page, reaching the choices inside a screen's shadow root too, so a screen keeps
// its markup: a button per option with aria-pressed, pressed in its own click handler. The motion is kit.css's; here only
// where it starts. A choice the screen sets by itself (its first draw, a route, the step of history) simply changes.
"use strict";

(() => {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const chosen = (group) => group.querySelector(':scope > [aria-pressed="true"]');

  const rest = (button) => {
    button.removeAttribute("data-slide");
    button.style.removeProperty("--nk-from");
  };
  // The slide's own end, never a timer: on a busy phone it starts late, and a timer would cut it (#4935).
  const ended = (event) => event.animationName === "nk-segment-slide" && rest(event.currentTarget);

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
    const at = [...group.children].indexOf(from);
    let middle = from.offsetLeft + from.offsetWidth / 2;
    // Still sliding: the next slide starts where its fill is now.
    if (from.hasAttribute("data-slide")) {
      middle += new DOMMatrix(window.getComputedStyle(from, "::before").transform).e;
    }
    // Before the next paint, after every handler of the click. A screen that drew the choice anew has it at the same place.
    window.requestAnimationFrame(() => {
      const now = group.isConnected ? group : root.querySelectorAll(".nk-segmented")[place];
      const to = now && now.children.length === options ? chosen(now) : null;
      // A pick that hides its own choice has nothing to slide, now or when it shows again.
      if (!to || [...now.children].indexOf(to) === at || !to.getClientRects().length) {
        return;
      }
      [...now.children].forEach(rest);
      // The fill has the new option's width from its first frame, and only its place moves: over the middle of the option
      // before, inside the frame when the two are not as wide.
      const [first, last] = [now.firstElementChild, now.lastElementChild];
      const left = Math.max(first.offsetLeft, Math.min(middle - to.offsetWidth / 2, last.offsetLeft + last.offsetWidth - to.offsetWidth));
      to.style.setProperty("--nk-from", `${left - to.offsetLeft}px`);
      to.addEventListener("animationend", ended);
      to.addEventListener("animationcancel", ended);
      to.setAttribute("data-slide", "");
    });
  }, true);
})();
