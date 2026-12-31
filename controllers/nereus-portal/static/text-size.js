// The size of the text a person reads, one setting of this browser (#4753; localStorage nereus.text-size, a percentage), first used by the window of a
// message. A module of its own: the controls of the whole portal's text (#3318) are to read and change the same setting.
import { iconAction } from "./dialog.js";

// In percent.
export const TEXT_SIZES = Object.freeze([88, 100, 113, 125, 150, 175]);
const FIRST = 100;
const KEY = "nereus.text-size";

const WORDS = {
  en: { size: "Text size", smaller: "Smaller text", larger: "Larger text" },
  "pt-BR": { size: "Tamanho do texto", smaller: "Texto menor", larger: "Texto maior" },
};

// What was kept, or the first size for anything else that is stored.
export function sizeOf(kept) {
  return TEXT_SIZES.find((each) => String(each) === kept) || FIRST;
}

// The setting of this browser: value(), and step(by), which answers whether there was another size that way.
export function textSize(win) {
  let size = FIRST;
  try {
    size = sizeOf(win.localStorage.getItem(KEY));
  } catch {
    // Storage blocked (a private window): as on a first visit.
  }
  return {
    value: () => size,
    step(by) {
      const next = TEXT_SIZES[TEXT_SIZES.indexOf(size) + by];
      if (!next) {
        return false;
      }
      size = next;
      try {
        win.localStorage.setItem(KEY, String(size));
      } catch {
        // It holds while this one is open.
      }
      return true;
    },
  };
}

// Smaller and larger, and the percentage for a screen reader alone, said when it changes; they write the size on `target` as --nk-text-size, a number that kit.css multiplies by.
// Answers { node, step(by), keys }: keys, what + and - do, for windowIn.
export function sizeControl(doc, { target, lang }) {
  const words = Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en;
  const setting = textSize(doc.defaultView);
  const node = doc.createElement("div");
  node.className = "nk-text-size";
  node.setAttribute("role", "group");
  node.setAttribute("aria-label", words.size);
  const said = doc.createElement("output");
  said.className = "nk-said";
  const show = () => {
    said.textContent = `${setting.value()}%`;
    target.style.setProperty("--nk-text-size", String(setting.value() / 100));
    smaller.disabled = setting.value() === TEXT_SIZES[0];
    larger.disabled = setting.value() === TEXT_SIZES.at(-1);
  };
  const step = (by) => setting.step(by) && show();
  const press = (by, label, key) => {
    const button = iconAction(doc, { label, key, at: `text ${by}`, run: () => step(by) });
    button.textContent = "A";
    return button;
  };
  const [smaller, larger] = [press(-1, words.smaller, "-"), press(1, words.larger, "+")];
  node.append(smaller, larger, said);
  show();
  return { node, step, keys: { "-": () => step(-1), "+": () => step(1), "=": () => step(1) } };
}
