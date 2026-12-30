// Deletes several items at once (#4688, nds/components/data-table): a question that lists their names, one call each, in turn, and
// what became of each beside its name. The API has no delete of a collection, so a part of them may stay: when all went, the
// green of outcome.js says it (NDS AF5); else the dialog itself names each one, deleted or why not (NDS M2), and waits to be closed.
// Every text through textContent.

const WORDS = {
  en: {
    remove: "Delete", cancel: "Cancel", close: "Close", list: "What will be deleted", ends: "What became of each", sending: (at, all) => `Deleting ${at} of ${all}…`,
    now: "Deleting…", deleted: "Deleted", going: "Being deleted", already: "Already deleted", unknown: "It may have been deleted.", untried: "Not tried", kept: "The ones not deleted are still selected.",
  },
  pt: {
    remove: "Apagar", cancel: "Cancelar", close: "Fechar", list: "O que será apagado", ends: "O que houve com cada um", sending: (at, all) => `Apagando ${at} de ${all}…`,
    now: "Apagando…", deleted: "Apagado", going: "Sendo apagado", already: "Já estava apagado", unknown: "Pode ter sido apagado.", untried: "Não foi tentado", kept: "Os que não foram apagados continuam selecionados.",
  },
};
const wordsOf = (lang) => WORDS[String(lang || "").slice(0, 2)] || WORDS.en;

// Sends one after another. send(item) resolves an end: { done: true, already, going (the API took it, and it is not gone yet) } or { done: false, why, known, stop }: known false when no
// answer says whether it was deleted, and stop when the next ones cannot go either (the session ended, the API is silent): those end
// as { done: false, untried: true }, never sent. heard(item, end, at) hears each one twice: with no end as it is sent, then with it.
// Resolves every { item, end }, in order.
export async function oneByOne(items, send, heard = () => {}) {
  const ends = [];
  let stopped = false;
  for (const [at, item] of items.entries()) {
    let end = { done: false, untried: true, why: "" };
    if (!stopped) {
      heard(item, null, at);
      end = await Promise.resolve().then(() => send(item)).catch(() => ({ done: false, known: false, why: "", stop: true }));
      stopped = Boolean(end.stop);
    }
    ends.push({ item, end });
    heard(item, end, at);
  }
  return ends;
}

// What a row of the ends says.
export function endWords(lang, end) {
  const words = wordsOf(lang);
  if (end.done) {
    return end.already ? words.already : end.going ? words.going : words.deleted;
  }
  return end.untried ? words.untried : [...(end.known === false ? [words.unknown] : []), end.why].filter(Boolean).join(" ");
}

// The dialog. items, nameOf(item), and lineOf(item), what its delete takes with it, under its name until it is sent; title and text, the question; part(done, all), the title once some stayed; saved, the parts of the
// green's title, or a function that gives them once every one ended; send(item) as oneByOne's; ended(item, end) is called as each one ends, under the dialog. none (#4695): not one of them can go, so it only says why, beside each name. Resolves every { item, end },
// or null when nothing was sent.
export async function deleteSeveral(anchor, { doc, kit, lang, icon }, { items, nameOf, lineOf = () => "", title: asks, text: says, part, saved, send, ended, none = false }) {
  const view = doc.defaultView;
  const words = wordsOf(lang);
  let sending = null;
  let leave = () => {};
  await kit.modal(anchor, (box, close) => {
    const h = (tag, className, text = "") => {
      const node = doc.createElement(tag);
      node.className = className;
      node.textContent = text;
      return node;
    };
    const button = (act, label, variant) => {
      const node = h("button", "nk-button", label);
      node.type = "button";
      node.dataset.act = act;
      node.dataset.variant = variant;
      return node;
    };
    box.className = "nk-dialog project-delete nk-several";
    box.dataset.tone = "error";
    box.setAttribute("role", "alertdialog");
    const mark = h("span", "nk-dialog-icon");
    mark.append(icon("delete"));
    const title = h("h2", "nk-dialog-title", asks);
    title.id = "nk-several-title";
    const text = h("p", "nk-dialog-text", says);
    text.id = "nk-several-text";
    text.setAttribute("aria-live", "polite");
    box.setAttribute("aria-labelledby", title.id);
    box.setAttribute("aria-describedby", text.id);
    const list = h("ul", "nk-list project-delete-list");
    list.setAttribute("aria-label", words.list);
    const lines = items.map((item) => {
      const line = h("span", "project-delete-line", lineOf(item));
      const row = h("li", "");
      row.append(h("span", "project-delete-name", nameOf(item)), line);
      list.append(row);
      return { row, line };
    });
    const actions = h("div", "nk-dialog-actions");
    const cancel = button("cancel", words.cancel, "text");
    cancel.classList.add("cancel");
    const ok = button("ok", words.remove, "filled");
    ok.dataset.tone = "error";
    if (none) {
      cancel.textContent = words.close;
    }
    actions.append(cancel, ...(none ? [] : [ok]));
    box.append(mark, title, text, list, actions);

    const heard = (item, end, at) => {
      const { row, line } = lines[at];
      row.dataset.end = !end ? "sending" : end.done ? "deleted" : "kept";
      line.textContent = end ? endWords(lang, end) : words.now;
      if (end) {
        ended(item, end);
      } else {
        text.textContent = words.sending(at + 1, items.length);
        row.scrollIntoView({ block: "nearest" });
      }
    };
    // Some stayed: the names keep their place, each with what became of it.
    const told = (ends) => {
      title.textContent = part(ends.filter(({ end }) => end.done).length, items.length);
      text.textContent = words.kept;
      list.setAttribute("aria-label", words.ends);
      const shut = button("close", words.close, "filled");
      shut.addEventListener("click", () => close(true));
      actions.replaceChildren(shut);
      list.scrollTop = 0;
      shut.focus();
    };
    cancel.addEventListener("click", () => close(false));
    ok.addEventListener("click", () => {
      if (sending) {
        return;
      }
      kit.settle(box, close, ok, {
        waits: [cancel], back: cancel, feedback: () => {
          const parts = typeof saved === "function" ? saved() : saved;
          return { saved: parts, failed: parts, unknown: parts };
        },
        send: async () => {
          sending = oneByOne(items, send, heard);
          const ends = await sending;
          return ends.every(({ end }) => end.done) || (() => told(ends));
        },
      });
    });
    // The person left the screen under it (the browser's back): the question goes too, unless the deletes are on their way.
    const moved = () => {
      if (!box.hasAttribute("data-holding")) {
        close(false);
      }
    };
    view.addEventListener("hashchange", moved);
    leave = () => view.removeEventListener("hashchange", moved);
    // A list longer than its room scrolls, by the keys too.
    view.requestAnimationFrame(() => {
      if (list.scrollHeight > list.clientHeight + 1) {
        list.tabIndex = 0;
      }
    });
    return cancel;
  });
  leave();
  return sending;
}
