// The dialog of a New screen (#4870, nds/components/form-dialog; the mockup docs/specs/portal-pattern/new-screens.html, approved by the
// owner on 2026-12-31): over most of the window, or as tall as a short form, and the whole screen on a phone. Its header, in the colour of
// a table's header, names the action with the kind in bold; the form scrolls under it, over the way to save. It is actions.js's modal: the
// focus stays in it, and goes back to what opened it. What was saved is told by the list it leaves to (a marked row and a snackbar),
// never by the dialog; what was not is said over the form, which keeps all that was typed. Every text goes in as textContent.
import { codeButtons, commandList, confirm, guard, modal, snack } from "./actions.js";
import { icon } from "./icons.js";
import { signature } from "./refresh.js";

// Its own words, in the document's language, as the sheet's.
const WORDS = {
  en: {
    close: "Close", cancel: "Cancel", again: "Try again", signin: "Sign in again", locked: "The form is locked until the API answers.",
    faults: (n) => (n === 1 ? "1 field to fix" : `${n} fields to fix`), leave: "Discard what you typed?", discard: "Discard", keep: "Keep editing",
  },
  pt: {
    close: "Fechar", cancel: "Cancelar", again: "Tentar de novo", signin: "Entrar de novo", locked: "O formulário fica travado até a API responder.",
    faults: (n) => (n === 1 ? "1 campo a corrigir" : `${n} campos a corrigir`), leave: "Descartar o que você digitou?", discard: "Descartar", keep: "Continuar editando",
  },
};
const wordsOf = (doc) => WORDS[String((doc.documentElement && doc.documentElement.lang) || "").slice(0, 2)] || WORDS.en;

let opened = 0;

// The header's place, said again once the form's own choice of it changes; body: what formDialog was given.
export function rescope(body, text) {
  const head = body.closest("dialog")?.querySelector(".nk-form-dialog-scope");
  if (head) {
    head.textContent = text;
  }
}

// How long the notice of what was made stays, its Open being a way there.
const NOTICE_MS = 10_000;

// What was made is told by the list it is in: a notice that names it, and, the list read again, the focus on its row, which the screen
// draws marked (data-fresh, a .nk-fresh). anchor: a control of the screen; said: the notice, none when empty; action and open(): its button, and what
// it does; read: the promise of the list read again; row(): the new row, brought into what is shown, or null; stays(): whether the person is
// still on the list. Who went on to another place, or to another control, meanwhile stays there.
export async function landed(anchor, { said, action, open, read, row, stays = () => true }) {
  const doc = anchor.ownerDocument;
  const root = anchor.getRootNode();
  // In a Reef's screen the root has none of its own while the focus is in the shell, which the document says (#4872).
  const focused = () => root.activeElement || doc.activeElement;
  const had = focused();
  if (said) {
    snack(anchor, said, { action, timeout: NOTICE_MS }).then(async (pressed) => {
      if (pressed) {
        await read;
        open();
      }
    });
  }
  await read;
  const made = stays() ? row() : null;
  const now = focused();
  // What had the focus may be drawn again meanwhile, the same control.
  if (made && (!now || now === had || now === doc.body || (had && !had.isConnected && signature(now) === signature(had)))) {
    made.focus({ preventScroll: true });
    made.scrollIntoView({ block: "nearest" });
  }
}

// Opens it from anchor. title: its parts, ["New ", "Role"], the kind last, in bold; scope: where the person is; size: "large", or "fit"
// for a short form; body: the form's fields; verb and busy: the button, and its words while it saves ("Create", "Creating…"); command,
// yaml and words: a sheet's. touched(): whether leaving would lose something, which is asked first, lost being what it says is lost.
// save() and feedback are a sheet's too: false keeps the form, which says what is wrong beside its fields; its promise ends in true, in
// { held: true } (an approval holds it, for the caller to say), in a function that says in the form what it found, or in
// { why, next, known, signin }: why nothing was saved, or, known being false, why nobody knows. With no verb there is nothing to save, and
// no foot. Resolves true, "held", or false when it was left.
export function formDialog(anchor, { title, scope = "", size = "large", body, verb, busy, command, yaml, words = {}, save, feedback, touched = () => false, lost = "" }) {
  const doc = anchor.ownerDocument;
  const said = { ...wordsOf(doc), ...words };
  const h = (tag, className, text = "") => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    node.textContent = text;
    return node;
  };
  const button = (act, text, variant) => {
    const node = h("button", "nk-button", text);
    node.type = "button";
    node.dataset.act = act;
    node.dataset.variant = variant;
    return node;
  };
  return modal(anchor, (box, close, dismiss) => {
    box.className = "nk-form-dialog";
    box.dataset.size = size;
    opened += 1;
    const head = h("header", "nk-form-dialog-head");
    const shut = h("button", "nk-icon-action");
    shut.type = "button";
    shut.dataset.act = "close";
    shut.setAttribute("aria-label", said.close);
    shut.append(icon(doc, "close"));
    const name = h("h2", "nk-form-dialog-title");
    name.id = `nk-form-dialog-${opened}`;
    name.append(title[0], h("b", "", title[1]));
    box.setAttribute("aria-labelledby", name.id);
    head.append(shut, name, h("span", "nk-form-dialog-scope", scope));

    const form = h("form", "nk-form-dialog-form");
    form.noValidate = true;
    const fail = h("div", "nk-form-dialog-fail");
    fail.setAttribute("role", "alert");
    fail.tabIndex = -1;
    fail.hidden = true;
    const content = h("div", "nk-form-dialog-body");
    const shows = command ? codeButtons(doc, { command, yaml, words }) : null;
    content.append(body, ...(shows ? [shows] : []));
    const foot = h("footer", "nk-form-dialog-foot");
    const status = h("p", "nk-form-dialog-status");
    status.setAttribute("role", "status");
    const cancel = button("cancel", said.cancel, "text");
    const ok = button("ok", verb, "filled");
    ok.type = "submit";
    foot.append(status, cancel, ok);
    form.append(fail, content, ...(verb ? [foot] : []));
    box.append(head, form);

    shut.addEventListener("click", dismiss);
    cancel.addEventListener("click", dismiss);
    guard(box, {
      holds: () => touched(),
      ask: () => confirm(box.contains(box.getRootNode().activeElement) ? box.getRootNode().activeElement : shut, { verb: "discard", name: title[1], title: said.leave, what: lost ? [lost] : [], button: said.discard, cancel: said.keep }),
    });

    // How many fields are wrong, as long as some are.
    const count = () => {
      const wrong = [...content.querySelectorAll(".nk-field-error")].filter((each) => !each.hidden && each.textContent).length;
      status.textContent = wrong ? said.faults(wrong) : "";
    };
    const recount = () => status.textContent && !box.hasAttribute("data-holding") && doc.defaultView.queueMicrotask(count);
    for (const event of ["input", "change", "click"]) {
      content.addEventListener(event, recount);
    }

    const hold = (on) => {
      box.toggleAttribute("data-holding", on);
      content.inert = on;
      shut.disabled = on;
      cancel.disabled = on;
      ok.toggleAttribute("aria-busy", on);
      if (on) {
        ok.setAttribute("aria-busy", "true");
      }
      ok.textContent = on ? busy : verb;
      status.toggleAttribute("data-calm", on);
      status.textContent = on ? said.locked : "";
    };
    const refuse = (found) => {
      const titles = typeof feedback === "function" ? feedback() : feedback;
      const text = h("div", "nk-form-dialog-why");
      text.append(h("b", "", (found.known === false ? titles.unknown : titles.failed).join("")), ...[found.why, found.next].filter(Boolean).map((line) => h("p", "", line)));
      const again = button(found.signin ? "signin" : "again", found.signin ? said.signin : said.again, "outlined");
      // Sent again it would be refused again: the shell signs in, and the page leaves with the form as it is.
      again.addEventListener("click", () => (found.signin ? doc.documentElement.dispatchEvent(new Event("nereus-outcome-signin")) : send()));
      fail.replaceChildren(icon(doc, "attention"), text, again);
      fail.hidden = false;
      fail.focus();
    };
    async function send() {
      if (box.hasAttribute("data-holding")) {
        return;
      }
      fail.hidden = true;
      const answer = save();
      if (!answer) {
        count();
        return;
      }
      hold(true);
      const found = await Promise.resolve(answer).catch(() => false);
      if (!box.isConnected) {
        return;
      }
      hold(false);
      if (found === true) {
        close(true);
      } else if (typeof found === "function") {
        found();
        count();
      } else if (found && found.held) {
        close("held");
      } else if (found) {
        refuse(found);
      }
      if (box.isConnected && !box.contains(box.getRootNode().activeElement)) {
        ok.focus();
      }
    }
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      send();
    });
    return content.querySelector("input:not([readonly]), select, textarea") || shut;
  });
}

// An opened item's Commands (#4909): the same dialog, headed by the item's name, with its commands and no foot. On a phone it stays the
// panel it was (kit.css's .nk-commands). commands and words: commandList's, and words: { commands, close }. Resolves once it closes.
export function commandsDialog(anchor, commands, { name, words }) {
  const body = commandList(anchor.ownerDocument, commands, words);
  const shown = formDialog(anchor, { title: ["", words.commands], scope: name, body, words: { close: words.close } });
  body.closest("dialog").classList.add("nk-commands");
  return shown;
}
