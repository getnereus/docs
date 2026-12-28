// What a save, a create or a delete ends in (#4461, the NDS's outcome; the mockup docs/specs/save-feedback/index.html,
// approved by the owner on 2026-12-26): a circle that grows from the pressed button until it fills the form, or the whole screen for a dialog on a phone (#4624), green once the
// API answered, red when nothing was saved, or when no answer says whether it was. Green closes by itself, or at a tap, onto the saved item. Red stays: why, the
// next step, "Try again" and "Back to the form" ("Back" in a dialog, #4470), with what was typed kept. actions.js's sheet and
// confirm run it for a caller that gives feedback, and its settle for a box of the screen's own; a small or repeated action keeps its snack. The motion is of clip-path, transform and opacity alone, and
// there is none under prefers-reduced-motion. Every text goes in as textContent.

const SVG = "http://www.w3.org/2000/svg";
// How far the fill runs behind its wash, how long the green stays once it covers the form, its way out and the red's.
const LAG = 50;
const HOLD = 1200;
const GONE = 220;
const BACK = 280;
const GROW = "cubic-bezier(0.4, 0, 0.2, 1)";
const SETTLE = "cubic-bezier(0.2, 0, 0, 1)";
// How long the words said again to a screen reader stay.
const SAID = 5000;

// Its own words, in the document's language, as the sheet's.
const WORDS = {
  en: { again: "Try again", signin: "Sign in again", form: "Back to the form", dialog: "Back" },
  pt: { again: "Tentar de novo", signin: "Entrar de novo", form: "Voltar ao formulário", dialog: "Voltar" },
};
const wordsOf = (doc) => WORDS[String((doc.documentElement && doc.documentElement.lang) || "").slice(0, 2)] || WORDS.en;

// The marks, a check in a disc and an exclamation in an octagon: each a list of [class, tag, attributes], one svg each.
const MARKS = {
  saved: [
    ["", "circle", { class: "nk-outcome-plate", cx: "48", cy: "48", r: "46" }],
    ["nk-outcome-draw", "path", { class: "nk-outcome-ink", d: "M29 50 L43 63 L68 35" }],
  ],
  failed: [
    ["", "path", { class: "nk-outcome-plate", d: "M31 3h34a6 6 0 0 1 4.2 1.8l22 22A6 6 0 0 1 93 31v34a6 6 0 0 1-1.8 4.2l-22 22A6 6 0 0 1 65 93H31a6 6 0 0 1-4.2-1.8l-22-22A6 6 0 0 1 3 65V31a6 6 0 0 1 1.8-4.2l22-22A6 6 0 0 1 31 3z" }],
    ["nk-outcome-draw", "path", { class: "nk-outcome-ink", d: "M48 25 V53" }],
    ["nk-outcome-dot", "path", { class: "nk-outcome-ink", d: "M48 70 V70.1" }],
  ],
};

const later = (ms) => new Promise((done) => {
  setTimeout(done, ms);
});
const still = (doc) => doc.defaultView.matchMedia("(prefers-reduced-motion: reduce)").matches;
// Plays only when motion is wanted; without it the element is already in its final state.
const play = (node, frames, options) => {
  if (!still(node.ownerDocument)) {
    node.animate(frames, { fill: "backwards", ...options });
  }
};

// The circle over an area, from a point in it: the radius that covers its farthest corner, and how long the way takes.
export function reach(width, height, x, y) {
  const to = Math.hypot(Math.max(x, width - x), Math.max(y, height - y)) + 2;
  return { to, time: Math.min(560, 400 + to / 12) };
}

// The clip at the button and grown over the panel, and the way's time. The panel is measured, never the box under it: on a
// phone a dialog's covers the window (#4624, kit.css). While a phone's keyboard is open it is short (data-keys): it goes
// back to the window's height during the motion, so the circle is made for that.
export function shape(out, button) {
  const area = out.getBoundingClientRect();
  const from = button.getBoundingClientRect();
  const x = from.left + from.width / 2 - area.left;
  const y = from.top + from.height / 2 - area.top;
  const { to, time } = reach(area.width, Math.max(area.height, out.ownerDocument.documentElement.clientHeight - area.top), x, y);
  const circle = (radius) => ({ clipPath: `circle(${radius}px at ${x}px ${y}px)` });
  return { small: circle(0), large: circle(to), time };
}

let drawn = 0;

// The panel at rest, with no motion and nothing wired. kind: saved or failed; what: the title in its parts, [before, name,
// after] (["Team ", "payments", " saved"]), whose name never breaks in two lines; why and next: the red's two sentences; signin: whether
// the sign-in ended, so its first button signs in again; dialog: whether what is under it is a question and no form.
export function drawOutcome(doc, { kind, what, why = "", next = "", signin = false, dialog = false }) {
  const h = (tag, className, said = "") => {
    const node = doc.createElement(tag);
    node.className = className;
    if (said) {
      node.textContent = said;
    }
    return node;
  };
  const failed = kind === "failed";
  drawn += 1;
  const id = `nk-outcome-${drawn}`;
  const out = h("section", "nk-outcome");
  out.dataset.kind = kind;
  out.setAttribute("role", failed ? "alertdialog" : "dialog");
  out.setAttribute("aria-modal", "true");
  out.setAttribute("aria-labelledby", id);
  out.tabIndex = -1;
  const mark = h("div", "nk-outcome-mark");
  mark.setAttribute("aria-hidden", "true");
  mark.append(h("span", "nk-outcome-ring"));
  for (const [className, tag, attributes] of MARKS[kind]) {
    const svg = doc.createElementNS(SVG, "svg");
    svg.setAttribute("viewBox", "0 0 96 96");
    svg.setAttribute("class", className);
    const piece = doc.createElementNS(SVG, tag);
    for (const [key, value] of Object.entries(attributes)) {
      piece.setAttribute(key, value);
    }
    svg.append(piece);
    mark.append(svg);
  }
  const title = h("h2", "nk-outcome-title");
  title.id = id;
  const [before, name, after] = what;
  title.append(before, h("span", "nk-outcome-name", name), after);
  const core = h("div", "nk-outcome-core");
  core.append(mark, title);
  const fill = h("div", "nk-outcome-fill");
  fill.append(core);
  if (failed) {
    const reason = h("div", "nk-outcome-why");
    reason.id = `${id}-why`;
    out.setAttribute("aria-describedby", reason.id);
    reason.append(...[why, next].filter(Boolean).map((line) => h("p", "", line)));
    core.append(reason);
    const ways = h("div", "nk-outcome-ways");
    const words = wordsOf(doc);
    for (const [act, label] of [signin ? ["signin", words.signin] : ["again", words.again], ["form", dialog ? words.dialog : words.form]]) {
      const way = h("button", "nk-button", label);
      way.type = "button";
      way.dataset.act = act;
      ways.append(way);
    }
    fill.append(ways);
  }
  out.append(h("div", "nk-outcome-wash"), fill);
  return out;
}

// What is under the panel takes no focus, no tap and no screen reader; with none, the form has them back. data-outcome is the
// panel's kind: kit.css gives a small dialog the room a red needs.
function cover(box, out) {
  for (const child of box.children) {
    child.toggleAttribute("inert", Boolean(out) && child !== out);
  }
  if (!out) {
    box.removeAttribute("data-outcome");
    return;
  }
  box.setAttribute("data-outcome", out.dataset.kind);
}

// The panel over its box as it is now: one that was scrolled keeps its place, the panel over what is seen of it (kit.css
// reads --nk-outcome-top, but for a panel over the window). A long reason scrolls between the title and the ways out:
// reached with Tab, to scroll it with the keys.
function fit(box, out) {
  out.style.setProperty("--nk-outcome-top", `${box.scrollTop}px`);
  const core = out.querySelector(".nk-outcome-core");
  if (out.dataset.kind === "failed" && core.scrollHeight > core.clientHeight) {
    core.tabIndex = 0;
  } else if (core !== out.getRootNode().activeElement) {
    core.removeAttribute("tabindex");
  }
}

// Puts the panel on box and grows it from button. Until it covers the form (data-growing) a press meant for the button,
// a second click or a key held down, does nothing.
function grow(box, button, spec) {
  const doc = box.ownerDocument;
  const out = drawOutcome(doc, { ...spec, dialog: box.matches(".nk-dialog") });
  const saved = spec.kind === "saved";
  out.setAttribute("data-growing", "");
  box.append(out);
  cover(box, out);
  fit(box, out);
  // A window resized or a phone turned under it, or its keyboard gone: the panel has another size, and may be the dialog's
  // where it was the window's. It fits again; a panel taken away has nothing to fit.
  new doc.defaultView.ResizeObserver(() => {
    if (out.isConnected) {
      fit(box, out);
    }
  }).observe(out);
  const { small, large, time } = shape(out, button);
  const find = (name) => out.querySelector(`.nk-outcome-${name}`);
  play(find("wash"), [small, large], { duration: time, easing: GROW });
  play(find("fill"), [small, large], { duration: time, easing: GROW, delay: LAG });
  // The mark lands as the fill reaches the middle, is drawn, and the words follow it.
  const lands = time * 0.5;
  play(find("mark"), [{ opacity: 0, transform: "scale(.5)" }, { opacity: 1, transform: "scale(1.06)", offset: 0.65 }, { opacity: 1, transform: "none" }], { duration: 340, delay: lands, easing: "ease-out" });
  if (saved) {
    play(find("draw"), [{ clipPath: "inset(0 76% 0 0)" }, { clipPath: "inset(0 20% 0 0)" }], { duration: 280, delay: lands + 160, easing: "cubic-bezier(0.5, 0, 0.2, 1)" });
    play(find("ring"), [{ opacity: 0.7, transform: "scale(1)" }, { opacity: 0, transform: "scale(1.6)" }], { duration: 560, delay: lands + 340, easing: "ease-out", fill: "none" });
  } else {
    play(find("draw"), [{ clipPath: "inset(20% 0 80% 0)" }, { clipPath: "inset(20% 0 38% 0)" }], { duration: 180, delay: lands + 160, easing: "ease-in" });
    play(find("dot"), [{ opacity: 0 }, { opacity: 1 }], { duration: 60, delay: lands + 350 });
    // One short shake, the head's "no".
    play(find("mark"), ["0", "-7px", "6px", "-4px", "2px", "0"].map((x) => ({ transform: `translateX(${x})` })), { duration: 360, delay: lands + 400, easing: "ease-in-out", fill: "none" });
  }
  [...out.querySelectorAll(".nk-outcome-title, .nk-outcome-why p, .nk-button")].forEach((line, index) => {
    play(line, [{ opacity: 0, transform: "translateY(12px)" }, { opacity: 1, transform: "none" }], { duration: 260, delay: time * 0.6 + index * 45, easing: SETTLE });
  });
  const covered = later(time + LAG).then(() => out.removeAttribute("data-growing"));
  return { out, covered, find };
}

// The red goes back into the button it came from.
async function shrink(box, button, { out, find }) {
  const { small, large } = shape(out, button);
  const back = { duration: BACK, easing: GROW, fill: "both" };
  out.setAttribute("data-growing", "");
  play(find("core"), [{ opacity: 1 }, { opacity: 0 }], { duration: 120, fill: "forwards" });
  play(find("fill"), [large, small], back);
  play(find("wash"), [large, small], { ...back, delay: LAG });
  await later(still(box.ownerDocument) ? 0 : BACK + LAG);
  out.remove();
  cover(box, null);
}

// The green goes with the form it covered, its scrim too, and leaves what is under them.
async function fade(box) {
  if (still(box.ownerDocument)) {
    return;
  }
  const out = [[{ opacity: 1 }, { opacity: 0 }], { duration: GONE, easing: "ease-in", fill: "forwards" }];
  box.animate(...out);
  try {
    box.animate(out[0], { ...out[1], pseudoElement: "::backdrop" });
  } catch {
    // A browser that animates no pseudo-element drops the scrim at the end.
  }
  await later(GONE);
}

// Says the words to a screen reader once more, in host, whose reading the move of the focus may have cut.
export function sayAgain(host, words) {
  const doc = host.ownerDocument || host;
  const line = doc.createElement("p");
  line.className = "nk-outcome-said";
  line.setAttribute("role", "status");
  host.append(line);
  doc.defaultView.requestAnimationFrame(() => {
    line.textContent = words;
  });
  setTimeout(() => line.remove(), SAID);
}

// The end of a write sent from button in box, a sheet's <dialog>: answer is what its save() resolved with, true (saved),
// { why, next, known, check, signin } (not saved, or known: false, when no answer says so), false (nothing to show: a field is
// wrong, or an approval holds it; a function in its place says it, called once the form is no longer under a red) or { held: true } (an approval holds it, and the caller says so once the
// box is gone). check(), when given, runs before the form is back: it reads again what the write may have changed, and may
// resolve to what says its news there, called once, to true when it was done after all, then green, or to { held: true }. signin: the
// sign-in ended, so sending again cannot help: "Sign in again" is in the place of Try again, and asks the shell for it (the
// document's nereus-outcome-signin, never a Reef's nereus-signin), the red still there until the page leaves. feedback: { saved,
// failed, unknown }, the titles, or a function that gives them when they are drawn. send() sends the same write again, for Try
// again, through busy (actions.js's). The browser's back over a red is Back to the form; over a green, nothing. Resolves "landed" once the green went, the box then to close; "form" with the form
// back as it was left; "held" for an answer that is; and "gone" when the box went away meanwhile. box holds (data-holding) until it resolves: Escape is
// this one's.
export async function outcome(box, button, { answer, feedback, send, busy }) {
  const doc = box.ownerDocument;
  // What closes the panel shown now; null while there is nothing to close.
  let leave = null;
  const close = (event) => {
    if (leave) {
      event.preventDefault();
      leave();
    }
  };
  const keys = (event) => {
    const green = box.querySelector('.nk-outcome[data-kind="saved"]');
    if (event.key === "Escape" || (green && (event.key === "Enter" || event.key === " "))) {
      close(event);
    }
  };
  // The box went away under its outcome (another place opened): nothing waits for the person any more.
  const gone = () => {
    if (leave && !box.isConnected) {
      leave();
    }
  };
  const back = () => {
    if (leave && red) {
      leave();
    }
  };
  let red = null;
  doc.addEventListener("keydown", keys, true);
  doc.defaultView.addEventListener("hashchange", back);
  box.addEventListener("cancel", close);
  box.addEventListener("close", gone);
  box.setAttribute("data-holding", "");
  let from = button;
  let found = answer;
  // What check() leaves to say once the form is back: under the panel it is inert, and a screen reader would miss it.
  let tell = null;
  try {
    for (;;) {
      if (!box.isConnected) {
        return "gone";
      }
      // Nothing to show, and what the form says of it once it is back.
      if (typeof found === "function") {
        tell = found;
        found = false;
      }
      if (!found) {
        if (red) {
          await shrink(box, button, red);
        }
        if (typeof tell === "function" && box.isConnected) {
          tell();
        }
        return "form";
      }
      if (found.held) {
        if (red) {
          await shrink(box, button, red);
        }
        return box.isConnected ? "held" : "gone";
      }
      const saved = found === true;
      const was = red;
      const titles = typeof feedback === "function" ? feedback() : feedback;
      const shown = grow(box, from, { kind: saved ? "saved" : "failed", what: saved ? titles.saved : found.known === false ? titles.unknown : titles.failed, why: found.why, next: found.next, signin: Boolean(found.signin) });
      if (saved) {
        red = null;
        shown.out.focus({ preventScroll: true });
        await shown.covered;
        await new Promise((done) => {
          leave = done;
          shown.out.addEventListener("click", done);
          setTimeout(done, HOLD);
        });
        leave = null;
        if (box.isConnected) {
          await fade(box);
        }
        return box.isConnected ? "landed" : "gone";
      }
      red = shown;
      const again = red.out.querySelector('[data-act="again"], [data-act="signin"]');
      again.focus({ preventScroll: true });
      await red.covered;
      if (was) {
        was.out.remove();
      }
      // Gone while it grew: its close came before there was anything to leave.
      if (!box.isConnected) {
        return "gone";
      }
      const picked = await new Promise((done) => {
        leave = () => done(false);
        again.addEventListener("click", () => (found.signin ? doc.documentElement.dispatchEvent(new Event("nereus-outcome-signin")) : done(true)));
        red.out.querySelector('[data-act="form"]').addEventListener("click", () => done(false));
      });
      leave = null;
      const other = red.out.querySelector('[data-act="form"]');
      if (!picked) {
        if (found.check && box.isConnected) {
          again.disabled = true;
          tell = await busy(other, found.check).catch(() => null);
          if (tell === true || (tell && tell.held)) {
            found = tell;
            from = other;
            continue;
          }
        }
        found = false;
        continue;
      }
      other.disabled = true;
      found = await busy(again, send).catch(() => false);
      other.disabled = false;
      from = again;
    }
  } finally {
    doc.removeEventListener("keydown", keys, true);
    doc.defaultView.removeEventListener("hashchange", back);
    box.removeEventListener("cancel", close);
    box.removeEventListener("close", gone);
    box.removeAttribute("data-holding");
  }
}
