// Add widget, the Home's gallery (#4853; the approved mockup docs/specs/portal-pattern/home.html, its screen gallery): what the
// installed Reefs offer this person, by Reef, each card with what it shows now, its sizes and one sentence. Add puts it at the end of
// the last group and Remove takes it off, each a step of Undo in Arrange under it; the gallery stays open until Done.
//
// It is the kit's modal over Arrange, and a step of the history, so a phone's back returns to Arrange. What a Reef wrote is drawn as
// text, and a preview is out of a screen reader's way: the sentence says what the card is for.
import { modal } from "./actions.js";
import { MOST_CARDS } from "./card-groups.js";
import { chipOf, widgetBody, wordsOf as widgetWords } from "./home-widgets.js";
import { stateChip } from "./state.js";

const WORDS = {
  en: {
    title: "Add widget", about: "What the installed Reefs offer you.", sizes: (all) => `Sizes ${all.join(" ")}`, on: "On your Home", add: "Add", remove: "Remove", done: "Done", named: (act, name, reef) => `${act} ${name}, ${reef}`,
    full: `Your Home has ${MOST_CARDS} cards. Remove one to add another.`, reading: "Reading what the Reefs offer.", lost: "What the Reefs offer was not read.", retry: "Try again",
  },
  "pt-BR": {
    title: "Adicionar widget", about: "O que os Reefs instalados oferecem a você.", sizes: (all) => `Tamanhos ${all.join(" ")}`, on: "No seu Início", add: "Adicionar", remove: "Remover", done: "Concluir", named: (act, name, reef) => `${act} ${name}, ${reef}`,
    full: `Seu Início tem ${MOST_CARDS} cartões. Remova um para adicionar outro.`, reading: "Lendo o que os Reefs oferecem.", lost: "O que os Reefs oferecem não foi lido.", retry: "Tentar de novo",
  },
};
const wordsOf = (lang) => (Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en);

// What a card shows at the size it is added with (home-widgets.js's face): a list says how many here, where no header does.
function previewOf(doc, face, size, lang) {
  if (face.state === "lost") {
    return [stateChip(doc, "error", widgetWords(lang).lost)];
  }
  return [...(face.chip ? [chipOf(doc, face.chip)] : []), ...widgetBody(doc, face.draw === "list" ? { ...face, draw: "stat", rows: face.rows.slice(0, 1) } : face, size, lang)];
}

// deps: lang; offers(), what there is now, [{ reef, name, icon() (its glyph), cards: [{ card, name, about, sizes, face }] }]; list(), how the
// Reefs' widgets were read ("reading", "read" or "lost"); retry(), which reads them again; watch(draw), called with what draws the
// gallery again when something came; layer(gone), one step of the history (back.js); and board, card-groups.js's: placed(card),
// add(card) and remove(card), which give the words of what was done, "" for nothing. Resolves once it is closed.
export async function chooseWidgets(anchor, { lang, offers, list, retry, watch, layer, board }) {
  const doc = anchor.ownerDocument;
  const t = wordsOf(lang);
  const h = (tag, className = "", ...inside) => {
    const node = doc.createElement(tag);
    node.className = className;
    node.append(...inside);
    return node;
  };
  const button = (words, variant) => {
    const node = h("button", "nk-button", words);
    node.type = "button";
    node.dataset.variant = variant;
    return node;
  };
  let over = () => {};
  await modal(anchor, (box, close) => {
    box.className = "nk-dialog home-gallery";
    box.setAttribute("aria-labelledby", "home-gallery-title");
    const title = h("h2", "nk-dialog-title", t.title);
    title.id = "home-gallery-title";
    const said = h("p", "nk-dialog-text", t.about);
    said.setAttribute("role", "status");
    const all = h("div", "home-gallery-list");
    const done = button(t.done, "filled");
    done.dataset.act = "done";
    done.addEventListener("click", () => close(true));
    // Each card keeps its node while it is offered, so a read that ends takes neither the focus nor a press.
    const cells = new Map();
    const cellOf = ({ card }) => {
      if (!cells.has(card)) {
        const act = button("", "outlined");
        act.dataset.card = card;
        act.addEventListener("click", () => {
          const words = board.placed(card) ? board.remove(card) : board.add(card);
          said.textContent = words || t.full;
          draw();
        });
        const preview = h("div", "home-preview");
        preview.setAttribute("aria-hidden", "true");
        const [name, sizes, about, foot] = [h("span"), h("small"), h("p", "home-quiet"), h("div", "home-gallery-foot")];
        foot.append(act);
        cells.set(card, { act, preview, name, sizes, about, foot, node: h("li", "", preview, h("h4", "", name, " ", sizes), about, foot) });
      }
      return cells.get(card);
    };
    const note = h("p", "home-quiet");
    const again = button(t.retry, "text");
    again.addEventListener("click", () => retry());
    const unread = h("div", "home-lost", note, again);
    let drawn = "";
    function draw() {
      const reefs = offers();
      for (const { name: reef, cards } of reefs) {
        for (const each of cards) {
          const { act, preview, name, sizes, about, foot } = cellOf(each);
          const on = board.placed(each.card);
          preview.replaceChildren(...previewOf(doc, each.face, each.sizes[0], lang));
          name.textContent = each.name;
          sizes.textContent = t.sizes(each.sizes);
          about.textContent = each.about;
          act.textContent = on ? t.remove : t.add;
          act.dataset.variant = on ? "text" : "outlined";
          act.setAttribute("aria-label", t.named(act.textContent, each.name, reef));
          foot.querySelector(".nk-state-chip")?.remove();
          if (on) {
            foot.prepend(stateChip(doc, "ready", t.on));
          }
        }
      }
      // The sections are made again only when what is offered changed.
      const shape = JSON.stringify(reefs.map(({ reef, name, cards }) => [reef, name, cards.map(({ card }) => card)]));
      if (shape !== drawn) {
        drawn = shape;
        const held = doc.activeElement;
        const inside = all.contains(held);
        const { scrollTop } = all;
        all.replaceChildren(...reefs.map(({ name, icon, cards }) => {
          const glyph = h("span", "home-gallery-icon", icon());
          glyph.setAttribute("aria-hidden", "true");
          return h("section", "", h("h3", "", glyph, name), h("ul", "", ...cards.map((each) => cellOf(each).node)));
        }), unread);
        all.scrollTop = scrollTop;
        if (inside) {
          (held.isConnected ? held : done).focus({ preventScroll: true });
        }
      }
      const is = list();
      if (is === "read" && unread.contains(doc.activeElement)) {
        done.focus();
      }
      unread.hidden = is === "read";
      note.textContent = is === "lost" ? t.lost : t.reading;
      again.hidden = is !== "lost";
    }
    box.append(title, said, all, h("div", "nk-dialog-actions", done));
    draw();
    watch(draw);
    over = layer(() => close(false));
    return all.querySelector("[data-card]") || done;
  });
  watch(() => {});
  over();
}
