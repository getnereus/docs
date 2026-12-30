// A message of a room whole, in the NDS dialog (#4753; the mockup docs/specs/portal-pattern/message-window.html): who sent it to whom, its text, the one part
// that scrolls, and at the foot the steps to the others and what is known of it. From one message to the next the window, its panel and its steps stay the
// same elements in the same place: only what they say changes, with no motion. It draws what room-sheet.js gives it, and reads nothing.
import { iconAction, nameAction, windowIn } from "./dialog.js";
import { icon } from "./icons.js";
import { copy } from "./onboard.js";

// Past this many characters a message opens large.
export const LONG = 1200;
const SAID_MS = 1600;
const GAP = 16;

const WORDS = {
  en: { earlier: "Previous message", later: "Next message", keys: ["left arrow", "right arrow"], steps: "Messages", place: (at, of) => `Message ${at} of ${of}`, alone: "Message", copy: "Copy the message", copied: "Copied", uncopied: "The browser refused the copy",
    show: "Show in the conversation", showing: "Close this window and go to the message in the room", facts: "Delivery" },
  "pt-BR": { earlier: "Mensagem anterior", later: "Próxima mensagem", keys: ["seta para a esquerda", "seta para a direita"], steps: "Mensagens", place: (at, of) => `Mensagem ${at} de ${of}`, alone: "Mensagem", copy: "Copiar a mensagem", copied: "Copiado", uncopied: "O navegador recusou a cópia",
    show: "Mostrar na conversa", showing: "Fechar esta janela e ir até a mensagem na sala", facts: "Entrega" },
};

// How many lines the facts take over the steps, 0 beside them, for the widest that each of the three may be: { steps, facts, gap, width } in px.
export function linesOf({ steps, facts, gap, width }) {
  const shown = facts.filter(Boolean);
  const all = shown.reduce((sum, each) => sum + each, 0) + gap * (shown.length - 1);
  if (!shown.length || steps + gap + all <= width) {
    return 0;
  }
  let [lines, used] = [1, 0];
  for (const each of shown) {
    if (used && used + gap + each > width) {
      [lines, used] = [lines + 1, 0];
    }
    used += (used ? gap : 0) + each;
  }
  return lines;
}

// Fills the box. Options: lang, close(), large, step(by), back (its label, "" for none) and goBack(). draw() takes a message: { id, label, name, route (nodes), kind, means, day, today, time, exact, show()
// or null, copy, body (nodes), at, of, before, after, facts, others }: name, said in place of the route when there is none; day is before the time, and leaves on a phone when it is `today`; a fact is { glyph, text, more, tone, wait }; others,
// the facts of the other messages at hand, so that the foot is as high for one as for another.
// Answers { box: the dialog's places, panel, draw(message) }: draw says whether the panel's text was drawn again.
export function messageWindow(box, { h, lang, close, large, step, goBack, keys = {}, tools = [] }) {
  const doc = box.ownerDocument;
  const view = doc.defaultView;
  const t = Object.hasOwn(WORDS, lang) ? WORDS[lang] : WORDS.en;
  let now = null;
  const move = (by) => () => (now && (by < 0 ? now.before : now.after) ? step(by) : false);
  const over = (event, run) => !event.shiftKey && run();
  const win = windowIn(box, { lang, close, large, keys: { ArrowLeft: (event) => over(event, move(-1)), ArrowRight: (event) => over(event, move(1)), ...keys } });

  const kind = h("span", "nk-message-kind");
  const [day, time] = [h("span", "nk-window-day"), h("span", "")];
  const when = h("span", "nk-window-when", day, " ", time);
  const show = h("button", "nk-window-show", icon(doc, "forum"), h("span", "", t.show));
  show.dataset.key = "show";
  show.title = t.showing;
  show.addEventListener("click", () => now.show());
  const panel = h("div", "nk-paper-text");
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
  copied.classList.add("nk-paper-copy");
  const line = h("div", "nk-window-line", kind, when, show);
  win.body.append(line, h("div", "nk-paper", panel, h("i", "nk-paper-edge"), copied));

  const place = h("span", "nk-steps-place");
  place.setAttribute("aria-live", "polite");
  const [before, after] = [[-1, "chevron-left", t.earlier], [1, "chevron-right", t.later]].map(([by, glyph, label], which) => iconAction(doc, { glyph, label, key: t.keys[which], at: `move ${by}`, run: move(by) }));
  const steps = h("div", "nk-steps", before, place, after);
  steps.setAttribute("role", "group");
  steps.setAttribute("aria-label", t.steps);
  const facts = h("div", "nk-window-facts");
  facts.setAttribute("role", "group");
  facts.setAttribute("aria-label", t.facts);
  win.foot.append(steps, facts);
  win.tools.append(...tools);
  win.rest = panel;

  const factNode = ({ glyph, text, more = "", tone = "", wait = false }) => {
    const node = h("div", "nk-window-fact", icon(doc, glyph), h("span", "", text), more ? h("span", "nk-said", more) : null);
    node.dataset.tone = tone;
    node.toggleAttribute("data-wait", wait);
    node.title = more || text;
    return node;
  };
  // The foot's height follows the widest of every message at hand, and only grows while the window keeps its width: no step moves the panel.
  let [width, lines] = [0, 0];
  function fit() {
    if (!now || !box.isConnected) {
      return;
    }
    const probe = h("div", "nk-window-probe");
    const columns = [0, 1, 2].map((which) => {
      const found = new Map([now.facts, ...now.others].map((all) => all[which]).filter(Boolean).map((each) => [each.text, each]));
      return h("div", "", ...[...found.values()].map(factNode));
    });
    const widest = h("div", "nk-steps-place", now.of ? t.place(now.of, now.of) : t.alone);
    probe.append(...columns, widest);
    win.foot.append(probe);
    const style = view.getComputedStyle(win.foot);
    const across = win.foot.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    const [all, label] = [columns.map((each) => Math.ceil(each.getBoundingClientRect().width)), Math.ceil(widest.getBoundingClientRect().width)];
    probe.remove();
    place.style.minWidth = `${label}px`;
    const said = linesOf({ steps: steps.getBoundingClientRect().width, facts: all, gap: GAP, width: across });
    lines = across === width ? Math.max(lines, said) : said;
    width = across;
    win.foot.dataset.lines = String(lines);
  }
  const watch = view.ResizeObserver ? new view.ResizeObserver(() => fit()) : null;
  watch?.observe(box);

  // What says the same is not drawn again, so the focus stays on what had it.
  const drawn = new Map();
  function put(node, key, all) {
    const inside = all.filter(Boolean);
    const said = `${key} ${inside.map((each) => each.outerHTML).join("")}`;
    if (drawn.get(node) === said) {
      return false;
    }
    drawn.set(node, said);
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
    copied.hidden = !message.copy;
    kind.textContent = message.kind;
    kind.title = message.means;
    [day.textContent, time.textContent, when.title] = [message.day, message.time, message.exact];
    day.toggleAttribute("data-today", message.today);
    show.hidden = !message.show;
    before.disabled = !message.before;
    after.disabled = !message.after;
    const said = message.of ? t.place(message.at, message.of) : t.alone;
    if (place.textContent !== said) {
      place.textContent = said;
    }
    put(facts, "", message.facts.map((each) => each && factNode(each)));
    const top = other ? 0 : panel.scrollTop;
    const again = put(panel, message.id, message.body);
    if (again) {
      panel.scrollTop = top;
    }
    fit();
    win.hold();
    return again;
  }
  return { ...win, panel, draw, end() {
    view.clearTimeout(saying);
    watch?.disconnect();
    win.end();
  } };
}
