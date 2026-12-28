// An edit never writes over somebody else's change in silence (#4545): what the forms of the portal and of the Reefs share to
// tell it. A form reads the object just before it writes, and holds each field against what it was when the form opened: one
// that only somebody else changed is taken as it is now; one that both changed, each to another value, stops the Save, with
// the value it has now under it and what was typed kept. The next Save is on purpose: what was read is what it is held against.
//
// Between the read and the write a small window stays: only the API can close it, by the version an edit was made from.
//
// The first part is pure and runs in node (test_meanwhile.mjs); sayNow draws. Every value is written through textContent.

const TEXTS = {
  en: { changed: "It changed meanwhile: check it and save again.", unchecked: "The API could not check it: try again.", nowIs: (value) => `Now: ${value}`, none: "none", never: "never" },
  "pt-BR": { changed: "Houve uma mudança nesse meio-tempo: confira e salve de novo.", unchecked: "A API não conseguiu verificar: tente de novo.", nowIs: (value) => `Agora: ${value}`, none: "nenhum", never: "nunca" },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// What became of a field while its form was open. first: what it was when the form opened, or when it was last read; typed:
// what the form has; now: what the API holds; sent: what a Save of this form sent for it with no sure answer, which is this
// form's own change when it is there, and makes the first value typed back a choice.
//   "": nothing to say, the form's value stands; "theirs": only somebody else changed it, so the form takes it;
//   "both": each changed it to another value, so the person chooses.
export function metOf({ first, typed, now, sent = [] }, same = Object.is) {
  if (same(now, first) || same(now, typed) || sent.some((each) => same(each, now))) {
    return "";
  }
  return same(typed, first) && !sent.length ? "theirs" : "both";
}

// Two sets of ids, whatever their order.
export const sameIds = (one, other) => [...new Set(one)].sort().join(" ") === [...new Set(other)].sort().join(" ");

const helps = new WeakMap();

// The value a field has now, under it, in place of its help; "" puts the help back. box: a field of the kit, or any other
// piece of a form, which gets a line of its own.
export function sayNow(doc, box, line) {
  let help = box.querySelector(".nk-field-help");
  if (!help) {
    if (!line) {
      return;
    }
    help = doc.createElement("span");
    help.className = "nk-field-help";
    const input = box.querySelector(".nk-field-input");
    if (input) {
      help.id = `${input.getAttribute("aria-describedby").split(" ")[0]}-now`;
      input.after(help);
      input.setAttribute("aria-describedby", `${help.id} ${input.getAttribute("aria-describedby")}`);
    } else {
      box.append(help);
    }
  }
  if (!helps.has(help)) {
    helps.set(help, help.textContent);
  }
  help.textContent = line || helps.get(help);
  help.toggleAttribute("data-now", Boolean(line));
  help.hidden = !help.textContent;
}
