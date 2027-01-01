// A choice among a few, each with the line that says what it does and, under it, what it needs, and an amount with its unit (#4872, the NDS's
// form-dialog; the mockup docs/specs/portal-pattern/new-screens.html). Native radios and a native select: the arrows, a phone and a reader
// know them. Every word given is text, drawn through textContent.
import { mark } from "./actions.js";

function builder(doc) {
  return (tag, className = "", text = "", ...nodes) => {
    const node = Object.assign(doc.createElement(tag), { className });
    node.textContent = text;
    node.append(...nodes);
    return node;
  };
}

// options: [{ value, title, line, inner }], inner a node shown while its option is the one chosen; id: unique in the page. Answers
// { box, error, value() }: box takes mark() of actions.js, whose complaint goes when another option is chosen.
export function choices(doc, { id, label, options, chosen }) {
  const h = builder(doc);
  const box = h("div", "nk-field nk-choices");
  const title = h("span", "nk-field-label", label);
  title.id = id;
  box.setAttribute("role", "radiogroup");
  box.setAttribute("aria-labelledby", id);
  const error = h("span", "nk-field-error");
  error.id = `${id}-error`;
  error.hidden = true;
  const all = options.map(({ value, title: says, line, inner = null }) => {
    const radio = Object.assign(h("input"), { type: "radio", name: id, value, checked: value === chosen });
    const under = h("span", "nk-choice-line", line);
    under.id = `${id}-${value}`;
    radio.setAttribute("aria-describedby", under.id);
    // The line is the choice's too, to a finger.
    under.addEventListener("click", () => radio.click());
    return { radio, inner, card: h("div", "nk-choice", "", h("label", "nk-choice-pick", "", radio, h("span", "nk-choice-title", says)), under, ...(inner ? [inner] : [])) };
  });
  const show = () => all.filter(({ inner }) => inner).forEach(({ radio, inner }) => {
    inner.hidden = !radio.checked;
  });
  box.append(title, ...all.map(({ card }) => card), error);
  box.addEventListener("change", (event) => {
    if (event.target.type === "radio") {
      if (box.hasAttribute("data-invalid")) {
        mark(box, "");
      }
      show();
    }
  });
  show();
  return { box, error, value: () => all.find(({ radio }) => radio.checked).radio.value };
}

// A number and its unit, and a few amounts said whole. units: { letter: words }; quick: [[number, letter]]; said(number, letter): an amount
// whole. Answers { inner, count, get(), press() }: inner for an option of choices(), count the number's input, get() [number, letter] as
// typed, and press() marks the amount said whole that it is now.
export function amount(doc, { name, value, letter, units, quick, label, unit, said }) {
  const h = builder(doc);
  const count = Object.assign(h("input", "nk-field-input nk-amount-number"), { type: "text", name, value, inputMode: "numeric", autocomplete: "off" });
  count.setAttribute("aria-label", label);
  const pick = Object.assign(h("select", "nk-amount-unit"), { name: `${name}-unit` });
  pick.setAttribute("aria-label", unit);
  pick.append(...Object.entries(units).map(([each, text]) => Object.assign(h("option", "", text), { value: each })));
  pick.value = letter;
  const chips = quick.map(([much, of]) => {
    const chip = Object.assign(h("button", "nk-chip", said(much, of)), { type: "button" });
    chip.dataset.amount = `${much}${of}`;
    chip.addEventListener("click", () => {
      count.value = much;
      pick.value = of;
      count.dispatchEvent(new doc.defaultView.Event("input", { bubbles: true }));
    });
    return chip;
  });
  const get = () => [count.value.trim(), pick.value];
  return {
    inner: h("div", "nk-choice-inner", "", h("div", "nk-amount", "", count, pick), h("div", "nk-chips nk-amount-quick", "", ...chips)), count, get,
    press: () => chips.forEach((chip) => chip.setAttribute("aria-pressed", String(chip.dataset.amount === get().join("")))),
  };
}
