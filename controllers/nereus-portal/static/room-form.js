// New room (#4872), in the dialog of a New screen (form-dialog.js; the mockup docs/specs/portal-pattern/new-screens.html): whose the room is,
// what it is for, how long each message is kept and how much space they may take, each a number and its unit, what becomes of them once the
// room is deleted, and the protocol its agents get. The piece `protocol` of a Reef's contract opens it (room-latest.js); the list says what it made.
//
// It says what the API holds and no more: the installation's limit has no number here, since no route gives one. Whoever may create a room
// may write its protocol, one of its fields; the API decides, and a refusal shows in the field it names. What the API gives, and what is
// typed, is text: every one through textContent.
import { field, mark, menu } from "./actions.js";
import { amount, choices } from "./choices.js";
import { formDialog, rescope } from "./form-dialog.js";
import { icon } from "./icons.js";
import { CHECK_FOR } from "./onboard.js";
import { blamed, flag, formWords, unusable } from "./reef-form.js";
import { creates, failureOf, nodeIcon, pickField, reasonOf, refusalLine, sameSpec, textOf as roleWords, unreadOf } from "./role-form.js";
import { placeWords, sameNode } from "./role-rules.js";
import { shellWord } from "./teams.js";
import { yamlLines } from "./yaml.js";

// What the API takes (rooms_service.py: PROTOCOL_MAX, DESCRIPTION_MAX and ROOM_NAME).
export const PROTOCOL_MOST = 2000;
const DESCRIPTION_MOST = 200;
const NAME = /^[a-z][a-z0-9-]{0,35}$/;
const PROTOCOL = "/v1/rooms/protocol";
// A whole number above 0, and the longest a stream keeps a message (controllers/nats/messaging.py, MAX_AGE_SECONDS): past it the room fails.
const WHOLE = /^[1-9][0-9]{0,5}$/;
const DAYS_MOST = 3650;
// The letters the contract's maxAge and maxBytes take, of those a person picks: NATS's sizes are decimal, so M is the MB and G the GB.
const AGES = { h: "hour", d: "day" };
const SIZES = { M: "megabyte", G: "gigabyte" };
const AGES_QUICK = [["1", "d"], ["7", "d"], ["30", "d"]];
// None is the whole space an owner has (local_nereids.py, NATS_OWNER_MAX_BYTES): a room that asks for it seldom opens.
export const SIZES_QUICK = [["16", "M"], ["256", "M"]];

const TEXT = {
  en: {
    title: ["New ", "Room"], create: "Create", creating: "Creating…", discards: "The room is not created.", fresh: "new", open: "Open",
    name: "Name", nameHelp: "Lowercase letters, digits and '-', starting with a letter.", nameMissing: "Type a name.", nameInvalid: "A name takes lowercase letters, digits and '-', starting with a letter, at most 36.",
    nameTaken: "Another room has this name: choose another.",
    owner: "Owner", ownerHelp: "Whose room it is. Its messages take this owner's space.", ownerBar: "It is the place chosen in the bar.",
    description: "Description", optional: "optional", descriptionHelp: "What the room is for.", long: (most, has) => `It takes ${most} characters at most, and has ${has}.`,
    kept: "Messages kept", keptLine: "the room itself stays until it is deleted",
    age: "How long each message is kept", always: "Always", alwaysLine: "No message is dropped for being old.", set: "For a set time", setLine: "Each message is dropped this long after it was posted.",
    ageNumber: "How long", ageUnit: "Unit of time", ages: { h: "hours", d: "days" }, ageWrong: "Type a whole number above 0, such as 30.", ageMost: (most) => `A message is kept for ${most} at most: choose Always to keep it for longer.`,
    size: "How much space they may take", shared: "The installation's limit", sharedLine: "A room with no size of its own has it. When it is full, the room drops its oldest messages to make space.",
    own: "At most a set size", ownLine: "All the room's messages together. When it is full, the room drops its oldest messages to make space. The space comes out of the owner's: a room that asks for more than is free does not open.",
    sizeNumber: "How much", sizeUnit: "Unit of space", sizeWrong: "Type a whole number above 0, such as 16.",
    after: "After the room is deleted, its messages are", retain: "Kept", retainLine: "They stay stored for the room's owner, and no screen shows them.", delete: "Deleted", deleteLine: "They go with the room and cannot come back.",
    protocol: "Protocol", protocolLine: "what the room's agents are told", which: "Which protocol its agents get",
    theirs: "The installation's", theirsLine: "The room gets the installation's protocol as it is now. It can be changed later, on the room's Protocol card.",
    read: "Read the installation's protocol", reading: "Reading it…", none: "The installation has none.", mayNot: "You may not read it here. The room gets it all the same.", unread: "It could not be read. The room gets it all the same.", again: "Try again",
    ours: "This room's own", oursLine: (most) => `Written here, ${most} characters at most.`, ourText: "The room's own protocol", example: "What every agent of this room is told, one rule per line.",
    protocolMissing: "Write the protocol, or choose the installation's.", protocolLong: (most, has) => `A protocol takes ${most} characters at most: this one has ${has}.`,
    sum: "What it will be",
    sums: {
      always: "Messages are never dropped for their age.", age: (said) => `Each message is kept for ${said}, then dropped.`, ageUnset: "Each message is kept for a time to be set.",
      shared: "They take at most the installation's limit; when full, the oldest are dropped first.", size: (said) => `All together they take at most ${said}; when full, the oldest are dropped first.`, sizeUnset: "All together they take at most a size to be set; when full, the oldest are dropped first.",
      retain: "After the room is deleted, its messages stay stored.", delete: "After the room is deleted, its messages are deleted too.",
      theirs: "Its agents get the installation's protocol.", ours: "Its agents get this room's own protocol.",
    },
    ends: (name) => ({ saved: `Room ${name} created`, failed: ["Room ", name, " was not created"], unknown: ["Room ", name, " may not have been created"] }),
    part: (name) => ({ failed: ["Room ", name, " was created, without the last change"], unknown: ["Room ", name, " was created, but may not have the last change"] }),
    waits: (name) => `Room ${name} waits for approval`,
    before: (name) => `Room ${name} was created by the try before this one. Create again to make this one too.`, beforeWaits: (name) => `Room ${name} was asked for by the try before this one, and waits for approval. Create again to ask for this one too.`,
    asItWas: (name) => `Room ${name} was asked for by the try before this one, and waits for approval as it was: it takes no change until then.`,
    full: "The installation has all the rooms it may have: delete one, or ask an administrator.", invalid: "The platform did not take it: check the fields.",
  },
  "pt-BR": {
    title: ["Nova ", "sala"], create: "Criar", creating: "Criando…", discards: "A sala não é criada.", fresh: "nova", open: "Abrir",
    name: "Nome", nameHelp: "Letras minúsculas, dígitos e '-', começando com uma letra.", nameMissing: "Digite um nome.", nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', começa com uma letra e tem no máximo 36.",
    nameTaken: "Outra sala tem este nome: escolha outro.",
    owner: "Dono", ownerHelp: "De quem é a sala. As mensagens dela ocupam o espaço deste dono.", ownerBar: "É o lugar escolhido na barra.",
    description: "Descrição", optional: "opcional", descriptionHelp: "Para que serve a sala.", long: (most, has) => `Este campo leva até ${most} caracteres, e tem ${has}.`,
    kept: "Mensagens guardadas", keptLine: "a sala em si fica até ser apagada",
    age: "Por quanto tempo cada mensagem é guardada", always: "Sempre", alwaysLine: "Nenhuma mensagem é descartada por ser antiga.", set: "Por um tempo definido", setLine: "Cada mensagem é descartada quando completa este tempo.",
    ageNumber: "Quanto tempo", ageUnit: "Unidade de tempo", ages: { h: "horas", d: "dias" }, ageWrong: "Digite um número inteiro acima de 0, como 30.", ageMost: (most) => `Uma mensagem é guardada por até ${most}: escolha Sempre para guardar por mais tempo.`,
    size: "Quanto espaço elas podem ocupar", shared: "O limite da instalação", sharedLine: "É o de uma sala sem tamanho próprio. Quando enche, a sala descarta as mensagens mais antigas para abrir espaço.",
    own: "No máximo um tamanho definido", ownLine: "Todas as mensagens da sala juntas. Quando enche, a sala descarta as mensagens mais antigas para abrir espaço. O espaço sai do espaço do dono: uma sala que pede mais do que há livre não abre.",
    sizeNumber: "Quanto espaço", sizeUnit: "Unidade de espaço", sizeWrong: "Digite um número inteiro acima de 0, como 16.",
    after: "Depois que a sala é apagada, as mensagens dela são", retain: "Mantidas", retainLine: "Continuam armazenadas para o dono da sala, e nenhuma tela as mostra.", delete: "Apagadas", deleteLine: "Vão junto com a sala e não voltam.",
    protocol: "Protocolo", protocolLine: "o que se diz aos agentes da sala", which: "Qual protocolo os agentes dela recebem",
    theirs: "O da instalação", theirsLine: "A sala recebe o protocolo da instalação como ele está agora. Pode ser mudado depois, no cartão Protocolo da sala.",
    read: "Ler o protocolo da instalação", reading: "Lendo…", none: "A instalação não tem nenhum.", mayNot: "Você não pode ler o protocolo aqui. A sala o recebe do mesmo jeito.", unread: "Não foi possível ler o protocolo. A sala o recebe do mesmo jeito.", again: "Tentar de novo",
    ours: "Um próprio desta sala", oursLine: (most) => `Escrito aqui, com até ${most} caracteres.`, ourText: "O protocolo próprio da sala", example: "O que se diz a todo agente desta sala, uma regra por linha.",
    protocolMissing: "Escreva o protocolo, ou escolha o da instalação.", protocolLong: (most, has) => `Um protocolo leva até ${most} caracteres: este tem ${has}.`,
    sum: "Como ela será",
    sums: {
      always: "Nenhuma mensagem é descartada pela idade.", age: (said) => `Cada mensagem é guardada por ${said}, e depois descartada.`, ageUnset: "Cada mensagem é guardada por um tempo a definir.",
      shared: "Ocupam no máximo o limite da instalação; quando enche, as mais antigas saem primeiro.", size: (said) => `Juntas, ocupam no máximo ${said}; quando enche, as mais antigas saem primeiro.`, sizeUnset: "Juntas, ocupam no máximo um tamanho a definir; quando enche, as mais antigas saem primeiro.",
      retain: "Depois que a sala é apagada, as mensagens continuam armazenadas.", delete: "Depois que a sala é apagada, as mensagens são apagadas também.",
      theirs: "Os agentes dela recebem o protocolo da instalação.", ours: "Os agentes dela recebem o protocolo próprio da sala.",
    },
    ends: (name) => ({ saved: `Sala ${name} criada`, failed: ["A sala ", name, " não foi criada"], unknown: ["A sala ", name, " pode não ter sido criada"] }),
    part: (name) => ({ failed: ["A sala ", name, " foi criada, sem a última mudança"], unknown: ["A sala ", name, " foi criada, mas pode não ter a última mudança"] }),
    waits: (name) => `A sala ${name} espera aprovação`,
    before: (name) => `A sala ${name} foi criada pela tentativa anterior. Crie de novo para fazer esta também.`, beforeWaits: (name) => `A sala ${name} foi pedida pela tentativa anterior, e espera aprovação. Crie de novo para pedir esta também.`,
    asItWas: (name) => `A sala ${name} foi pedida pela tentativa anterior, e espera aprovação como estava: não aceita mudança até lá.`,
    full: "A instalação tem todas as salas que pode ter: apague uma, ou peça a um administrador.", invalid: "A plataforma não aceitou: confira os campos.",
  },
};
export const textOf = (lang) => (Object.hasOwn(TEXT, lang) ? TEXT[lang] : TEXT.en);

// A text's length as the API counts it: an emoji is one.
const lengthOf = (text) => [...text].length;
// An amount as the opened room says it (reef-screen.js, a field as duration or size).
export const saidAge = (number, letter, lang) => new Intl.NumberFormat(lang, { style: "unit", unit: AGES[letter], unitDisplay: "long" }).format(Number(number));
export const saidSize = (number, letter, lang) => new Intl.NumberFormat(lang, { style: "unit", unit: SIZES[letter], unitDisplay: "short" }).format(Number(number));

// What the form sends. age and size: each [number, letter], or null for none of its own; protocol: null for the installation's.
export const specOf = ({ owner, description, age, size, after, protocol }) => ({
  owner: { kind: owner.kind, id: owner.id }, ...(description ? { description } : {}), ...(age ? { maxAge: age.join("") } : {}), ...(size ? { maxBytes: size.join("") } : {}),
  deletionPolicy: after, ...(protocol === null ? {} : { protocol }),
});

// The command that makes the same room. No flag takes a protocol, so a room with its own is made from the file the YAML shows; with no name
// typed yet it has none, which the CLI takes.
export function createCommand(name, spec, owner) {
  if (spec.protocol !== undefined) {
    return `nereus rooms apply --from-file ${shellWord(`${name || "room"}.yaml`)}`;
  }
  const flags = [["owner", owner], ["description", spec.description], ["max-age", spec.maxAge], ["max-bytes", spec.maxBytes], ["deletion-policy", spec.deletionPolicy]];
  return ["nereus rooms create", ...(name ? [shellWord(name)] : []), ...flags.filter(([, value]) => value).map(([id, value]) => flag(id, value))].join(" ");
}

// Whether the room the API holds is the one sent: it writes the installation's protocol in one sent with none. tried: the protocols this
// form sent before, none of which is the installation's. since: whether it was made since the try: with no protocol sent, one made before it is
// another person's, whose protocol nobody can tell from the installation's.
export function sameRoom(sent, kept, tried = [], since = false) {
  const [{ protocol: asked, ...wanted }, { protocol: held, ...rest }] = [sent, kept || {}];
  return sameSpec(wanted, rest) && (asked === undefined ? since && !tried.includes(held) : asked === held);
}

// The bar's place, then what it is in, up to its Organization, each { kind, id, path }. paths: the path of each owner the person reads
// (context.js's pathsOf).
export function ownersOf(place, paths) {
  const steps = place.path.split("/").slice(1);
  const above = steps.slice(0, -1).map((_, at) => `${at ? "project" : "organization"}/${steps.slice(0, at + 1).join("/")}`).reverse();
  return [{ kind: place.kind, id: place.id, path: place.path }, ...above.flatMap((path) => {
    const key = Object.keys(paths).find((each) => paths[each] === path);
    return key ? [{ kind: key.startsWith("project/") ? "Project" : "Organization", id: key.slice(key.indexOf("/") + 1), path }] : [];
  })];
}

let forms = 0;

// Opens it from anchor. place: the bar's (context.js's placeOf), and paths; apiVersion: the kind's; cli: the words of the command; taken: the
// names the list has; may(owner): a promise, whether the person may create a room there; at(name, create): where a room is written;
// ask(request, wait): the API's answer to { url, body }, a read with no body; unsure(): a lost write may have left something the list has not.
// Resolves { name, held, said, action, fresh, waits }, or null when nothing was made.
export async function newRoom(anchor, { lang, place, paths, apiVersion, cli, taken, may, at, ask, signin, unsure }) {
  const doc = anchor.ownerDocument;
  const words = textOf(lang);
  const shared = formWords(lang);
  const told = roleWords(lang);
  const number = (value) => new Intl.NumberFormat(lang).format(value);
  forms += 1;
  const ids = `nk-room-${forms}`;
  const h = (tag, className = "", text = "", ...nodes) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    node.textContent = text;
    node.append(...nodes);
    return node;
  };
  const button = (className, text, data = {}) => {
    const node = h("button", className, text || "");
    node.type = "button";
    Object.assign(node.dataset, data);
    return node;
  };
  const ui = { doc, h, button, ask, words: () => told, deps: { lang: () => lang, icon: (name) => icon(doc, name), token: () => "", again: signin } };

  const form = h("div", "role-form room-form");
  const refusal = refusalLine(ui);
  const nameBox = field(doc, { name: "name", label: words.name, required: true, help: words.nameHelp });
  const name = nameBox.querySelector("input");
  const aboutBox = field(doc, { name: "description", label: words.description, optional: words.optional, help: words.descriptionHelp });
  const about = aboutBox.querySelector("input");
  Object.assign(name, { autocomplete: "off", spellcheck: false });
  name.setAttribute("autocapitalize", "none");
  about.autocomplete = "off";

  const choose = (id, label, options, chosen) => choices(doc, { id: `${ids}-${id}`, label, options, chosen });
  const ageOf = amount(doc, { name: "max-age", value: "30", letter: "d", units: words.ages, quick: AGES_QUICK, label: words.ageNumber, unit: words.ageUnit, said: (much, of) => saidAge(much, of, lang) });
  const sizeOf = amount(doc, { name: "max-bytes", value: "16", letter: "M", units: { M: "MB", G: "GB" }, quick: SIZES_QUICK, label: words.sizeNumber, unit: words.sizeUnit, said: (much, of) => saidSize(much, of, lang) });
  const age = choose("age", words.age, [{ value: "always", title: words.always, line: words.alwaysLine }, { value: "set", title: words.set, line: words.setLine, inner: ageOf.inner }], "always");
  const size = choose("size", words.size, [{ value: "shared", title: words.shared, line: words.sharedLine }, { value: "own", title: words.own, line: words.ownLine, inner: sizeOf.inner }], "shared");
  const after = choose("after", words.after, [{ value: "retain", title: words.retain, line: words.retainLine }, { value: "delete", title: words.delete, line: words.deleteLine }], "retain");

  // The installation's protocol, read only when it is asked for.
  const peek = h("details", "nk-choice-inner room-peek", "", h("summary", "", words.read));
  const peeked = h("div", "room-peeked");
  peeked.setAttribute("role", "status");
  peek.append(peeked);
  const look = async () => {
    peek.dataset.read = "reading";
    peeked.replaceChildren(h("p", "", words.reading));
    const found = await ask({ url: PROTOCOL }, CHECK_FOR);
    const read = found.ok && found.body && typeof found.body.protocol === "string" ? found.body.protocol.trim() : null;
    peek.dataset.read = read === null ? "failed" : "done";
    if (read) {
      const shown = h("div", "nk-room-protocol", read);
      shown.dir = "auto";
      peeked.replaceChildren(shown);
      return;
    }
    const again = button("nk-button", words.again, { variant: "text", act: "read-protocol" });
    again.addEventListener("click", look);
    const refused = found.status === 403;
    peeked.replaceChildren(h("p", "", read === "" ? words.none : refused ? words.mayNot : words.unread), ...(read === null && !refused ? [again] : []));
  };
  peek.addEventListener("toggle", () => peek.open && !peek.dataset.read && look());
  const text = h("textarea", "nk-field-input");
  Object.assign(text, { name: "protocol", rows: 5, placeholder: words.example });
  text.setAttribute("aria-label", words.ourText);
  const count = h("p", "nk-count");
  count.id = `${ids}-count`;
  const protocol = choose("protocol", words.which, [
    { value: "theirs", title: words.theirs, line: words.theirsLine, inner: peek }, { value: "ours", title: words.ours, line: words.oursLine(number(PROTOCOL_MOST)), inner: h("div", "nk-choice-inner", "", text, count) },
  ], "theirs");
  for (const [input, described] of [[ageOf.count, [age.error]], [sizeOf.count, [size.error]], [text, [count, protocol.error]]]) {
    input.setAttribute("aria-describedby", described.map((each) => each.id).join(" "));
  }

  // Whose: the bar's place, or what it is in, where the person may create one too.
  const ownerSlot = h("div");
  let owner = { kind: place.kind, id: place.id, path: place.path };
  let offered = [owner];
  // A Project by its path in its Organization: two may have one name.
  const placed = (of) => placeWords({ name: () => of.path.split("/").slice(of.kind === "Project" ? 2 : 1).join("/") }, of, lang);
  const drawOwner = (focused = ownerSlot.contains(ownerSlot.getRootNode().activeElement)) => {
    const alone = offered.length < 2;
    ownerSlot.replaceChildren(pickField(ui, {
      name: "owner", label: words.owner, value: placed(owner).title, tile: nodeIcon(owner), help: alone ? `${words.ownerHelp} ${words.ownerBar}` : words.ownerHelp, locked: alone,
      open: async (from) => {
        const picked = await menu(from, [offered.map((each, index) => ({ id: `owner:${index}`, label: placed(each).title, checked: sameNode(each, owner) }))]);
        if (picked) {
          owner = offered[Number(picked.slice(6))];
          drawOwner(true);
        }
      },
    }));
    if (alone) {
      // Its button takes no focus, which is what tells a refusal elsewhere: the line is announced itself.
      ownerSlot.querySelector(".nk-field-error").setAttribute("role", "alert");
    }
    if (focused) {
      ownerSlot.querySelector("button").focus();
    }
    rescope(form, placed(owner).at);
  };

  const made = () => ({
    owner, description: about.value.trim(), age: age.value() === "set" ? ageOf.get() : null, size: size.value() === "own" ? sizeOf.get() : null,
    after: after.value(), protocol: protocol.value() === "ours" ? text.value.trimEnd() : null,
  });
  const typed = () => name.value.trim();
  const lines = h("ul");
  const speak = () => {
    const [now, { sums }, long] = [made(), words, lengthOf(text.value.trimEnd())];
    count.textContent = `${number(long)} / ${number(PROTOCOL_MOST)}`;
    count.toggleAttribute("data-over", long > PROTOCOL_MOST);
    lines.replaceChildren(...[
      !now.age ? sums.always : WHOLE.test(now.age[0]) ? sums.age(saidAge(...now.age, lang)) : sums.ageUnset,
      !now.size ? sums.shared : WHOLE.test(now.size[0]) ? sums.size(saidSize(...now.size, lang)) : sums.sizeUnset,
      sums[now.after], now.protocol === null ? sums.theirs : sums.ours,
    ].map((line) => h("li", "", line)));
    ageOf.press();
    sizeOf.press();
  };
  const sum = h("aside", "role-sum", "", h("h3", "", words.sum), lines);
  sum.setAttribute("aria-label", words.sum);
  const section = (title, ...beside) => h("h3", "room-section", title, ...beside.map((line) => h("small", "", line)));
  const pair = (...nodes) => h("div", "role-pair", "", ...nodes);
  form.append(refusal.node, h("div", "role-main", "",
    pair(nameBox, ownerSlot), aboutBox, section(words.kept, words.keptLine), pair(age.box, size.box), after.box, section(words.protocol, words.protocolLine, words.optional), protocol.box), sum);

  const misnamed = () => (!typed() ? words.nameMissing : !NAME.test(typed()) ? words.nameInvalid : taken.includes(typed()) ? words.nameTaken : "");
  // Every field that may be wrong: [its box, what has the focus, why].
  const faults = () => {
    const now = made();
    const [aboutLong, textLong] = [lengthOf(now.description), lengthOf(now.protocol || "")];
    const tooOld = now.age && Number(now.age[0]) > DAYS_MOST * (now.age[1] === "h" ? 24 : 1);
    return [
      [nameBox, name, misnamed()], [aboutBox, about, aboutLong > DESCRIPTION_MOST ? words.long(number(DESCRIPTION_MOST), number(aboutLong)) : ""],
      [age.box, ageOf.count, !now.age ? "" : !WHOLE.test(now.age[0]) ? words.ageWrong : tooOld ? words.ageMost(saidAge(DAYS_MOST, "d", lang)) : ""],
      [size.box, sizeOf.count, now.size && !WHOLE.test(now.size[0]) ? words.sizeWrong : ""],
      [protocol.box, text, now.protocol === null ? "" : !now.protocol.trim() ? words.protocolMissing : textLong > PROTOCOL_MOST ? words.protocolLong(number(PROTOCOL_MOST), number(textLong)) : ""],
    ];
  };
  name.addEventListener("blur", () => typed() && mark(nameBox, misnamed()));
  for (const box of [age.box, size.box, protocol.box, aboutBox]) {
    box.addEventListener("input", (event) => event.target.type !== "radio" && box.hasAttribute("data-invalid") && mark(box, ""));
  }
  let touched = false;
  for (const event of ["input", "change"]) {
    form.addEventListener(event, () => {
      touched = true;
      refusal.say("");
      speak();
    });
  }

  // The protocols of its own this form sent.
  const own = [];
  const tries = creates(ui, {
    at: (of) => at(of, false), create: (of, spec) => ({ url: at(of, true), body: { spec, mustNotExist: true } }),
    // A room keeps the protocol it has when none is sent: an empty one gives it the installation's again.
    apply: (of, spec) => ({ url: at(of, false), body: { spec: { protocol: "", ...spec }, mustNotExist: false } }),
    listed: (of) => taken.includes(of), same: (sent, kept, since) => sameRoom(sent, kept, own, since),
  });
  const fields = [["description", aboutBox, about, ".spec.description"], ["max-age", age.box, ageOf.count, ".spec.maxAge"], ["max-bytes", size.box, sizeOf.count, ".spec.maxBytes"], ["protocol", protocol.box, text, ".spec.protocol"], ["name", nameBox, name]];
  const entries = fields.filter(([, , , path]) => path).map(([id, , , path]) => ({ id, path, label: { en: id } }));
  const atField = (box, input, why) => () => {
    mark(box, why);
    input.focus();
  };
  const reason = (found) => (found.code === "LimitReached" ? words.full : ["Invalid", "NotFound"].includes(found.code) ? words.invalid : reasonOf(found, told.reasons));
  let part = false;
  let done = null;
  const send = async () => {
    const wanted = { name: typed(), spec: specOf(made()) };
    if (wanted.spec.protocol !== undefined) {
      own.push(wanted.spec.protocol);
    }
    const { done: saved, held, other, unread, mine, found } = await tries.send(wanted);
    part = Boolean(mine);
    if (saved) {
      done = { name: wanted.name, held, said: words.ends(wanted.name).saved, action: words.open, fresh: words.fresh, waits: words.waits(wanted.name) };
      return held ? { held: true } : true;
    }
    if (other) {
      unsure();
      return () => refusal.say(words[held ? "beforeWaits" : "before"](other.name));
    }
    if (mine && held) {
      return () => refusal.say(words.asItWas(wanted.name));
    }
    // One whose end nobody knows: its next try reads the API before it sends anything (creates).
    const reads = (end) => (end.known === false && !end.signin ? { ...end, next: told.after.reads } : end);
    if (unread) {
      return reads(unreadOf(unread, told));
    }
    if (found.code === "AlreadyExists") {
      return atField(nameBox, name, words.nameTaken);
    }
    if (unusable(found, { command: "room" }, wanted.name)) {
      return atField(nameBox, name, shared.unusable);
    }
    if (found.code === "OwnerNotFound") {
      return atField(ownerSlot.firstElementChild, ownerSlot.querySelector("button"), shared.unplaced);
    }
    if (found.code === "Held") {
      return () => refusal.say(words.asItWas(wanted.name));
    }
    const named = found.status >= 400 && found.status < 500 && ![401, 403].includes(found.status) ? blamed(found.message, entries, lang) : null;
    const [, box, input] = (named && fields.find(([id]) => id === named.id)) || [];
    return box ? atField(box, input, named.text) : reads(failureOf(found, told, { why: reason(found) }));
  };

  const closed = formDialog(anchor, {
    title: words.title, scope: placed(owner).at, body: form, verb: words.create, busy: words.creating, lost: words.discards, touched: () => touched || !sameNode(owner, place),
    words: { ...cli, cancel: told.cancel, close: told.close },
    command: () => createCommand(typed(), specOf(made()), owner.path),
    yaml: () => ({
      name: typed() || words.title.join(""), file: `${typed() || "room"}.yaml`, hint: made().protocol === null ? shared.yamlHint : shared.yamlReplaces,
      text: `${yamlLines({ apiVersion, kind: "Room", metadata: { name: typed() }, spec: specOf(made()) }, "", ["apiVersion", "kind", "metadata", "spec"]).join("\n")}\n`,
    }),
    feedback: () => words[part ? "part" : "ends"](typed()),
    save: () => {
      refusal.say("");
      const all = faults();
      all.forEach(([box, , why]) => mark(box, why));
      const first = all.find(([, , why]) => why);
      if (first) {
        first[1].focus();
        return false;
      }
      return send();
    },
  });
  drawOwner();
  speak();
  const above = ownersOf(place, paths).slice(1);
  Promise.all(above.map((each) => may(each).catch(() => false))).then((answers) => {
    offered = [offered[0], ...above.filter((_, index) => answers[index])];
    if (offered.length > 1 && form.isConnected) {
      drawOwner();
    }
  });
  await closed;
  if (!done && tries.unsure()) {
    unsure();
  }
  return done;
}
