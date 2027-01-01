// Refresh and Commands at the top right of an opened item (#4867, nds/patterns/item-tabs): two icons alone in the shell's top bar, on every
// tab of the item, and the time of the last read beside them, which a desktop says in its status line instead (app.css). While a read is
// on its way the icon turns and says so. The shell draws it from what the screen declares (item, live), never the screen.
import { icon } from "./icons.js";
import { stateOf, whenOf } from "./refresh.js";

const WORDS = {
  en: { refresh: "Refresh", refreshing: "Refreshing", updated: (when) => `Refresh, updated ${when}`, commands: "Commands" },
  "pt-BR": { refresh: "Atualizar", refreshing: "Atualizando", updated: (when) => `Atualizar, lido às ${when}`, commands: "Comandos" },
};
const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

// Draws it once in node. refresh() reads the screen again, commands(from) opens its Commands. draw(what, context): what, { live, commands },
// or null to hide it; context as refresh.js's: { offline, lang, clock }.
export function itemTop(doc, node, { refresh, commands }) {
  const button = (act, glyph, run) => {
    const made = doc.createElement("button");
    made.type = "button";
    made.className = "icon-button";
    made.dataset.act = act;
    made.append(icon(doc, glyph));
    made.addEventListener("click", () => run(made));
    return made;
  };
  const at = doc.createElement("span");
  at.className = "app-item-at";
  // Never disabled while it reads, so it keeps the focus: a press then is the read in flight.
  const again = button("refresh", "refresh", (made) => made.getAttribute("aria-busy") !== "true" && refresh());
  const runs = button("commands", "terminal", commands);
  runs.setAttribute("aria-haspopup", "dialog");
  node.replaceChildren(at, again, runs);
  const name = (made, label, title = label) => {
    made.setAttribute("aria-label", label);
    made.title = title;
  };
  let drawn = "";
  return {
    draw(what, context = {}) {
      node.hidden = !what;
      if (!what) {
        return;
      }
      const words = wordsOf(context.lang);
      const busy = stateOf(what.live, context) === "updating";
      const when = Number.isFinite(what.live.updated) ? whenOf(what.live.updated, context) : "";
      const now = JSON.stringify([context.lang, busy, when, what.commands]);
      if (now === drawn) {
        return;
      }
      drawn = now;
      at.textContent = busy ? words.refreshing : when;
      again.setAttribute("aria-busy", String(busy));
      name(again, busy ? words.refreshing : words.refresh, busy ? words.refreshing : when ? words.updated(when) : words.refresh);
      name(runs, words.commands);
      runs.hidden = !what.commands;
    },
  };
}
