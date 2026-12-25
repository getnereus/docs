// A Registry's purge (#3728; the mockup docs/specs/portal-pattern/ship-reefs.html), the piece `purge` a Reef's contract names
// (ADR 0022: a contract names a piece of the portal's kit and never brings one): the button in the item's bar and the card of
// what a purge deletes, keeps and waits for. reef-screen.js draws both for a kind that asks for it, and sends the ask.
//
// The API and the Nereid decide: POST /v1/registry/registries/{name}/purge asks (api/registry_routes.py) and
// controllers/zot/purge.py deletes, then says what it found in status.purge. This module only says it. Every value is
// untrusted: it is checked here and reaches the page through textContent.

const TEXTS = {
  en: {
    act: "Purge", card: "What a purge deletes", note: (after) => `Images no delivery runs go once older than ${after}.`,
    checked: (time) => `Last checked on ${time}.`, never: "Not checked yet.", asked: "A purge was asked for and is not done yet.",
    parts: { waiting: "Waiting", kept: "Kept", deleted: "Deleted last" }, due: (time) => `Goes on ${time}`, gone: (time) => `Deleted on ${time}`,
    runs: (name) => `${name} runs it`, ran: (name) => `${name} ran it just before`, newest: "The newest of its repository", unknown: "Its age is not known",
    lines: (after) => [`Images no delivery runs, older than ${after}, are deleted for good.`, "The newest of each repository stays."],
    dialog: {
      remove: "Purge", title: (name) => `Purge ${name}?`, failedTitle: (name) => `${name} was not purged`, look: "Purge again", forbidden: (name) => `You may not purge ${name}: ask an administrator.`,
      done: (name) => `Purge of ${name} requested`, already: (name) => `${name} does not exist any more`,
    },
  },
  "pt-BR": {
    act: "Fazer purge", card: "O que um purge apaga", note: (after) => `Imagens que nenhuma Delivery usa saem com mais de ${after}.`,
    checked: (time) => `Última verificação: ${time}.`, never: "Ainda sem verificação.", asked: "Um purge foi pedido e ainda não terminou.",
    parts: { waiting: "Aguardando", kept: "Mantidas", deleted: "Apagadas por último" }, due: (time) => `Sai em ${time}`, gone: (time) => `Apagada em ${time}`,
    runs: (name) => `${name} usa esta imagem`, ran: (name) => `${name} usou esta imagem logo antes`, newest: "A mais nova do repositório", unknown: "A idade não é conhecida",
    lines: (after) => [`Imagens que nenhuma Delivery usa, com mais de ${after}, são apagadas de vez.`, "A mais nova de cada repositório fica."],
    dialog: {
      remove: "Fazer purge", title: (name) => `Fazer o purge de ${name}?`, failedTitle: (name) => `O purge de ${name} não foi feito`, look: "Fazer purge de novo", forbidden: (name) => `Você não pode fazer o purge de ${name}: peça a um administrador.`,
      done: (name) => `Purge pedido: ${name}`, already: (name) => `${name} não existe mais`,
    },
  },
};
const textsOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

const ROWS_MOST = 100;
const VALUE_MOST = 2000;
const PARTS = [["waiting", "timer"], ["kept", "lock"], ["deleted", "history"]];

const own = (value, key) => (value && typeof value === "object" && !Array.isArray(value) && Object.hasOwn(value, key) ? value[key] : undefined);
const at = (object, ...keys) => keys.reduce(own, object);
const textAt = (object, ...keys) => {
  const value = at(object, ...keys);
  return typeof value === "string" ? value : "";
};
const listAt = (object, key) => (Array.isArray(own(object, key)) ? own(object, key) : []);

const afterOf = (object) => textAt(object, "spec", "purge", "unusedAfter");

// A reason of status.purge.kept, "; " between several, in the person's language; one this module does not know, as written.
function reasonOf(written, words) {
  return written.split("; ").map((reason) => {
    const [, delivery, previous] = /^Delivery ([^\s,]+)(, previous)?$/.exec(reason) || [];
    if (delivery) {
      return previous ? words.ran(delivery) : words.runs(delivery);
    }
    return reason === "the newest of its Repository" ? words.newest : reason === "its creation time is unknown" ? words.unknown : reason;
  }).join(" · ");
}

export const purge = {
  id: "purge",
  icon: "cleaning-services",
  // The right the API asks for it: a purge deletes a Registry's images.
  verb: "delete",
  label: (lang) => textsOf(lang).act,
  command: (group, name) => `nereus ${group} purge ${name}`,
  words: (lang) => textsOf(lang).dialog,

  // Whether there is a purge to ask for: images go once old, and the Registry serves, or its Nereid checks nothing. The Ready
  // condition of an older generation counts, for the Nereid too: the ask itself makes a new one.
  offered: (object) => Boolean(afterOf(object)) && listAt(at(object, "status"), "conditions").some((each) => own(each, "type") === "Ready" && own(each, "status") === "True"),

  // Whether the last purge asked for has no answer yet.
  waits: (object) => Boolean(afterOf(object)) && textAt(object, "spec", "purge", "requestedAt") !== "" && textAt(object, "spec", "purge", "requestedAt") !== textAt(object, "status", "purge", "requestedAt"),

  // What the confirmation says, none when no image goes any more.
  lines: (object, lang) => (afterOf(object) ? textsOf(lang).lines(afterOf(object)) : []),

  // What the card says, null when no image goes. read(value, as) gives a time or a digest as a person reads it, or null.
  read(object, lang, read) {
    if (!afterOf(object)) {
      return null;
    }
    const [words, found] = [textsOf(lang), at(object, "status", "purge")];
    // A check made with another age says nothing of what waits: its dates are that age's.
    const stale = textAt(found, "unusedAfter") !== "" && textAt(found, "unusedAfter") !== afterOf(object);
    const cut = (each) => ({ title: each.title.slice(0, VALUE_MOST), line: each.line.slice(0, VALUE_MOST) });
    const time = (value) => read(value, "time");
    const image = (value) => {
      const [, name, digest] = /^([^@]+)@(sha256:[a-f0-9]{64})$/.exec(value) || [];
      return name ? `${name}@${read(digest, "digest")}` : value;
    };
    const deletedOn = time(textAt(found, "deletedAt"));
    const rows = {
      waiting: (each) => ({ title: image(each.image), line: time(textAt(each, "due")) ? words.due(time(textAt(each, "due"))) : "" }),
      kept: (each) => ({ title: image(each.image), line: reasonOf(textAt(each, "reason"), words) }),
      deleted: (each) => {
        const tags = listAt(each, "tags").filter((tag) => typeof tag === "string").join(", ");
        return { title: tags ? `${each.image.split("@")[0]}:${tags}` : image(each.image), line: deletedOn ? words.gone(deletedOn) : "" };
      },
    };
    const parts = PARTS.map(([id, icon]) => {
      const all = (stale && id === "waiting" ? [] : listAt(found, id)).filter((each) => textAt(each, "image"));
      return { id, icon, title: words.parts[id], count: all.length, rows: all.slice(0, ROWS_MOST).map((each) => cut(rows[id](each))) };
    }).filter((each) => each.count);
    const checked = stale ? null : time(textAt(found, "checkedAt"));
    return { title: words.card, note: words.note(afterOf(object)), checked: this.waits(object) ? words.asked : checked ? words.checked(checked) : words.never, message: (stale ? "" : textAt(found, "message")).slice(0, VALUE_MOST) || null, parts };
  },

  // The card's inside. h(tag, className, ...inside), icon(name) and more(count), the screen's line for what is not shown.
  draw: ({ note, checked, message, parts }, { h, icon, more }) => [
    ...[note, checked, message].filter(Boolean).map((line) => h("p", "nk-card-foot", line)),
    ...parts.flatMap(({ title, count, icon: glyph, rows }) => [
      h("h4", "nk-card-part", `${title} · ${count}`),
      h("ul", "nk-list", ...rows.map(({ title: name, line }) => h("li", "nk-row", h("span", "nk-row-icon", icon(glyph)), h("div", "nk-row-text", h("div", "nk-row-title", name), h("div", "nk-row-line", line))))),
      ...more(count),
    ]),
  ],
};
