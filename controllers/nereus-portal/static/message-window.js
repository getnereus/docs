// A message of a room whole, in the NDS dialog (#4753, #4781; the mockup docs/specs/portal-pattern/message-cards.html): who sent it to whom, then three cards
// (its text, what its kind says, its delivery), and at the foot the steps to the others. Where the window has 900 px inside (a screen of 996 px), the cards stand in two columns, whole;
// under it they fold, and a long text is cut: kit.css decides which. From one message to the next the window, its cards and its steps stay the same elements: only
// what they say changes, with no motion. It draws what room-sheet.js gives it, and reads nothing.
import { foldingCard, keepLayout, readLayout } from "./card.js";
import { iconAction, nameAction, windowIn } from "./dialog.js";
import { icon } from "./icons.js";
import { copy } from "./onboard.js";

// Past this many characters a message opens large.
export const LONG = 1200;
const SAID_MS = 1600;
// The cards, the name the browser keeps their folds under, and which are folded for one who chose nothing.
const CARDS = ["message", "kind", "delivery"];
const KEPT = "room-message";
const FOLDED = ["kind", "delivery"];
// A longer text is cut after this many lines (the clamp of kit.css's .nk-window-said).
const LINES = 7;

const WORDS = {
  en: { earlier: "Previous message", later: "Next message", keys: ["left arrow", "right arrow"], steps: "Messages", place: (at, of) => `Message ${at} of ${of}`, alone: "Message", copy: "Copy the message", copied: "Copied", uncopied: "The browser refused the copy",
    show: "Show in the conversation", showing: "Close this window and go to the message in the room", delivery: "Delivery", more: "Show more", less: "Show less" },
  "pt-BR": { earlier: "Mensagem anterior", later: "Próxima mensagem", keys: ["seta para a esquerda", "seta para a direita"], steps: "Mensagens", place: (at, of) => `Mensagem ${at} de ${of}`, alone: "Mensagem", copy: "Copiar a mensagem", copied: "Copiado", uncopied: "O navegador recusou a cópia",
    show: "Mostrar na conversa", showing: "Fechar esta janela e ir até a mensagem na sala", delivery: "Entrega", more: "Mostrar mais", less: "Mostrar menos" },
};

// Fills the box. Options: lang, close(), large, step(by), goBack(), and tools, what changes the text alone, for the header of its card, with textKeys, what a key
// does to it, which is nothing while that card is folded. draw() takes a message:
// { id, label, name, back (its label, "" for none), route (nodes), kind, means, day, today, time, exact, show() or null, copy, body (nodes), summary (its text on one
// line), whole (a long one starts shown whole), at, of, before, after, card, delivery }: name, said in place of the route when there is none; day is before the time, and leaves on a phone when it is `today`;
// copy, "" where the body is no message's text; card, what its kind says, { name, summary, tone, fields, more (a node under them) }, and delivery, { summary, wait,
// fields }, each null for none. A field is { label, value (or a list of them), line, tone, title, wait, whole, open, key }: whole takes the two columns, wait keeps
// its place and says nothing. Answers { box: the dialog's places, panel, isWhole(), draw(message) }: isWhole says whether the person showed a cut text
// whole, draw whether the card of the kind was drawn again.
export function messageWindow(box, { h, lang, close, large, step, goBack, textKeys = {}, tools = [] }) {
  const doc = box.ownerDocument;
  const view = doc.defaultView;
  const t = Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en;
  let now = null;
  const move = (by) => () => (now && (by < 0 ? now.before : now.after) ? step(by) : false);
  const over = (event, run) => !event.shiftKey && run();
  const onText = Object.fromEntries(Object.entries(textKeys).map(([key, run]) => [key, (event) => {
    const done = said.getClientRects().length > 0 && run(event);
    fit();
    return done;
  }]));
  const win = windowIn(box, { lang, close, large, keys: { ArrowLeft: (event) => over(event, move(-1)), ArrowRight: (event) => over(event, move(1)), ...onText } });

  const kind = h("span", "nk-message-kind");
  const [day, time] = [h("span", "nk-window-day"), h("span", "")];
  const when = h("span", "nk-window-when", day, " ", time);
  const show = h("button", "nk-window-show", icon(doc, "forum"), h("span", "", t.show));
  show.dataset.key = "show";
  show.title = t.showing;
  show.addEventListener("click", () => now.show());
  // What scrolls: the line and the cards.
  const panel = win.body;
  panel.tabIndex = 0;
  panel.setAttribute("role", "region");
  let saying = 0;
  const copied = iconAction(doc, { glyph: "copy", label: t.copy, at: "copy", run: async () => {
    const said = await copy(view.navigator, now.copy) === "copied";
    copied.toggleAttribute("data-done", said);
    copied.replaceChildren(icon(doc, said ? "check" : "copy"));
    nameAction(copied, said ? t.copied : t.uncopied);
    view.clearTimeout(saying);
    saying = view.setTimeout(uncopied, SAID_MS);
  } });
  const uncopied = () => {
    view.clearTimeout(saying);
    copied.removeAttribute("data-done");
    copied.replaceChildren(icon(doc, "copy"));
    nameAction(copied, t.copy);
  };
  copied.classList.add("nk-window-copy");
  const line = h("div", "nk-window-line", kind, when, show);

  const layout = readLayout(KEPT, CARDS, undefined, FOLDED);
  const cardOf = (id, ...inside) => {
    const made = foldingCard(doc, { id, folded: layout.collapsed.includes(id), onFold: (folded) => {
      layout.collapsed = folded ? [...layout.collapsed, id] : layout.collapsed.filter((each) => each !== id);
      keepLayout(KEPT, layout);
      // Before it is painted, so no frame shows another cut.
      fit();
    } });
    made.body.append(...inside);
    return made;
  };
  const said = h("div", "nk-window-said");
  const more = h("button", "nk-window-more");
  more.dataset.key = "more";
  const [text, own, delivery] = [cardOf("message", said, more), cardOf("kind"), cardOf("delivery")];
  const ofText = h("div", "nk-window-text-tools", ...tools, copied);
  text.head.append(ofText);
  // A control changed the text: what is cut of it is told in the same turn.
  ofText.addEventListener("click", () => fit());
  const side = h("div", "nk-window-side", own.node, delivery.node);
  panel.append(h("div", "nk-window-cards", line, text.node, side));

  // The text is cut until the person shows the rest, and the button is there only for one that the lines do cut.
  let [cut, isText] = [true, false];
  function fit() {
    const first = said.firstElementChild;
    if (!first || !said.getClientRects().length) {
      return;
    }
    const over = isText && said.scrollHeight > (LINES + 0.5) * parseFloat(view.getComputedStyle(first).lineHeight);
    said.toggleAttribute("data-cut", over && cut);
    more.hidden = !over;
    more.textContent = cut ? t.more : t.less;
  }
  more.addEventListener("click", () => {
    cut = !cut;
    fit();
    more.scrollIntoView({ block: "nearest" });
  });
  // A link past the cut that takes the focus shows the rest.
  said.addEventListener("focusin", (event) => {
    const ends = event.target.getBoundingClientRect().bottom - said.getBoundingClientRect().top + said.scrollTop;
    if (said.hasAttribute("data-cut") && ends > said.clientHeight + 1) {
      cut = false;
      fit();
    }
    said.scrollTop = 0;
  });

  const place = h("span", "nk-steps-place");
  place.setAttribute("aria-live", "polite");
  const [before, after] = [[-1, "chevron-left", t.earlier], [1, "chevron-right", t.later]].map(([by, glyph, label], which) => iconAction(doc, { glyph, label, key: t.keys[which], at: `move ${by}`, run: move(by) }));
  const steps = h("div", "nk-steps", before, place, after);
  steps.setAttribute("role", "group");
  steps.setAttribute("aria-label", t.steps);
  win.foot.append(steps);
  win.rest = panel;

  const fieldNode = ({ label, value, line: under = "", tone = "", title = "", wait = false, whole = false, open = null, key = "" }) => {
    const values = [value].flat().map((each) => {
      if (!open) {
        return h("dd", "", each);
      }
      const link = h("button", "nk-field-link", each);
      link.dataset.key = key;
      link.addEventListener("click", open);
      return h("dd", "", link);
    });
    const node = h("div", "nk-field", h("dt", "", label), ...values, under ? h("dd", "nk-field-line", under) : null, title ? h("dd", "nk-said", title) : null);
    if (tone) {
      node.dataset.tone = tone;
    }
    node.title = title;
    node.toggleAttribute("data-wait", wait);
    node.toggleAttribute("data-whole", whole);
    return node;
  };
  const fieldsOf = (fields) => (fields.some(Boolean) ? h("dl", "nk-fields", ...fields.filter(Boolean).map(fieldNode)) : null);
  // The text's width and size change how many lines it takes, and a window that turns from one form to the other hides what may have the focus.
  let frame = 0;
  const watch = new view.ResizeObserver(() => {
    frame = frame || view.requestAnimationFrame(() => {
      frame = 0;
      fit();
      win.hold();
    });
  });
  watch.observe(box);
  watch.observe(said);

  // What says the same is not drawn again, so the focus stays on what had it.
  const drawn = new Map();
  function put(node, key, all) {
    const inside = all.filter(Boolean);
    const same = `${key} ${inside.map((each) => each.outerHTML).join("")}`;
    if (drawn.get(node) === same) {
      return false;
    }
    drawn.set(node, same);
    const had = node.contains(box.getRootNode().activeElement) ? box.getRootNode().activeElement.dataset.key : "";
    node.replaceChildren(...inside);
    if (had) {
      [...node.querySelectorAll("[data-key]")].find((each) => each.dataset.key === had)?.focus({ preventScroll: true });
    }
    return true;
  }
  function draw(message) {
    const other = now?.id !== message.id;
    now = message;
    if (other) {
      uncopied();
    }
    box.setAttribute("aria-label", message.label);
    panel.setAttribute("aria-label", message.name);
    const back = message.back ? iconAction(doc, { glyph: "back", label: message.back, at: "back", run: goBack }) : null;
    put(win.title, "", [back, ...(message.route.length ? message.route : [h("h2", "nk-window-name", message.name)])]);
    line.hidden = !message.route.length;
    kind.textContent = message.kind;
    kind.title = message.means;
    [day.textContent, time.textContent, when.title] = [message.day, message.time, message.exact];
    day.toggleAttribute("data-today", message.today);
    show.hidden = !message.show;
    before.disabled = !message.before;
    after.disabled = !message.after;
    const where = message.of ? t.place(message.at, message.of) : t.alone;
    // The widest of them holds the place, so no step moves the buttons.
    place.dataset.widest = message.of ? t.place(message.of, message.of) : "";
    if (place.textContent !== where) {
      place.textContent = where;
    }
    const top = other ? 0 : panel.scrollTop;
    [cut, isText] = [other ? !message.whole : cut, Boolean(message.copy)];
    ofText.hidden = !isText;
    text.says(t.alone, { summary: message.summary });
    put(said, message.id, message.body);
    const { card, delivery: known } = message;
    if (!card && own.node.contains(box.getRootNode().activeElement)) {
      panel.focus({ preventScroll: true });
    }
    own.node.hidden = !card;
    own.says(card?.name || "", card || {});
    const again = put(own.body, message.id, card ? [fieldsOf(card.fields), card.more] : []);
    delivery.node.hidden = !known;
    delivery.says(t.delivery, known || {});
    put(delivery.body, "", known ? [fieldsOf(known.fields)] : []);
    side.hidden = !card && !known;
    fit();
    panel.scrollTop = top;
    win.hold();
    return again;
  }
  return { ...win, panel, isWhole: () => !cut, draw, end() {
    view.clearTimeout(saying);
    view.cancelAnimationFrame(frame);
    watch.disconnect();
    win.end();
  } };
}
