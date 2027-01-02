// New reader and New writer (#3741), in the dialog of a New screen (form-dialog.js; the forms of the mockup
// docs/specs/portal-pattern/workload-secrets.html): a credential on one Topic or one Queue, given to one Workload in one Environment (#4722).
// A Reader starts from its Topic and a Writer from its Queue, which is all the API's Writer takes. The opened item has the action
// (reef-screen.js), and says what it made.
//
// The API decides everything (nereus.workload_credentials): who may, which Environment takes one, whether the Topic does; a refusal is said
// in its words. The Workloads and the Environments are only suggested, from what the person may read: what was typed and not chosen is
// sent as it was typed. No answer has a credential's value, and nothing here asks for one. Every text goes in as textContent.
import { field, mark } from "./actions.js";
import { formDialog, rescope } from "./form-dialog.js";
import { icon } from "./icons.js";
import { CHECK_FOR } from "./onboard.js";
import { flag } from "./reef-form.js";
import { sentenceOf } from "./reef-read.js";
import { FOLDER, NAME, objectName, offOf, placesOf, workloadChoices } from "./reef-secrets.js";
import { creates, failureOf, reasonOf, refusalLine, sameSpec, textOf as roleWords, unreadOf } from "./role-form.js";
import { searchList } from "./search-list.js";
import { shellWord } from "./teams.js";

// What a Writer publishes on, as the API takes it from a person (messaging_service.py: SUBJECT; test_credential_form.mjs holds the two to one answer):
// every subject, '*', is the platform's own Writer's alone.
export const SUBJECT = /^[A-Za-z0-9_-]+$/;

// Whose a credential in a list is, as the API says it (status.givenTo): { workload, environment, name }, null for one given to no Workload and
// for one whose Workload or Environment the person may not see, of which it says status.given alone (unseen).
export function givenTo(object) {
  const { workload, environment, name } = object?.status?.givenTo || {};
  const names = (pattern, value) => typeof value === "string" && pattern.test(value);
  return names(NAME, workload) && names(NAME, environment) && names(FOLDER, name) ? { workload, environment, name } : null;
}
export const unseen = (object) => object?.status?.given === true && !givenTo(object);
// How a person names it, how the CLI does, and its name in an address.
export const GIVEN = {
  called: (object) => `${givenTo(object).workload}@${givenTo(object).environment}/${givenTo(object).name}`,
  flags: (object) => `${shellWord(givenTo(object).name)} ${flag("workload", givenTo(object).workload)} ${flag("environment", givenTo(object).environment)}`,
  address: (object) => objectName(givenTo(object)),
};
// What the API asks of who creates or deletes one: both on the whole installation, whatever its Topic's or its Queue's owner.
export const rightsTo = (verb, plural) => [{ verb, reef: "messaging", kinds: plural }, { verb, reef: "secrets", kinds: "bindings" }];

const LISTS = { workloads: "/v1/catalog/workloads", deliveries: "/v1/delivery/deliveries", environments: "/v1/environment/environments" };
// How long a refusal may be: the API's name the object, which a card's line has no room for.
const REFUSAL_MOST = 400;

const TEXTS = {
  en: {
    readers: {
      label: "New reader", title: ["New ", "Reader"], from: "Topic", on: (name) => `for Topic ${name}`, fromHelp: "The topic it reads.", discards: "The reader is not created.",
      saved: (name, who, where) => `Reader ${name} created for ${who} in ${where}`, failed: (name) => ["Reader ", name, " was not created"], unknown: (name) => ["Reader ", name, " may not have been created"],
    },
    writers: {
      label: "New writer", title: ["New ", "Writer"], from: "Queue", on: (name) => `for Queue ${name}`, fromHelp: "The queue it publishes on.", discards: "The writer is not created.",
      saved: (name, who, where) => `Writer ${name} created for ${who} in ${where}`, failed: (name) => ["Writer ", name, " was not created"], unknown: (name) => ["Writer ", name, " may not have been created"],
    },
    at: (where) => `in Environment ${where}`, create: "Create", creating: "Creating…", open: "Open", fresh: "New",
    name: "Name", nameHelp: "The folder where its code finds the credential.", nameMissing: "Type a name.", nameInvalid: "A name takes lowercase letters, digits and '-', at most 63.",
    workload: "Workload", workloadHelp: "Only its code gets the credential.", searchWorkloads: "Search the Workloads", workloadMissing: "Choose a Workload.", noWorkload: (typed) => `No Workload matches "${typed}".`,
    environment: "Environment", environmentHelp: "Where that code runs.", searchEnvironments: "Search the Environments", environmentMissing: "Choose an Environment.", noEnvironment: (typed) => `No Environment matches "${typed}".`,
    nowhere: (who) => `${who} is not delivered to an Environment yet: the credential arrives with its first delivery.`, notThere: (who, where) => `${who} is not delivered to ${where} yet: the credential arrives with its first delivery there.`,
    notOne: "A name takes lowercase letters, digits and '-', starting with a letter.",
    subject: "Subject", subjectHelp: "One word, such as orders.", subjectMissing: "Type a subject.", subjectInvalid: "A subject is one word of letters, digits, '-' and '_'.",
    looking: "Looking them up…", found: (name) => `${name}:`, unlisted: "You may not list them all here. Type the whole name: it is checked when you create.", unread: "They could not all be read. Type the whole name, or try again.", lookAgain: "Try again",
    before: (name, who, where) => `${name} was created for ${who} in ${where} by the try before this one. Create again to make this one too.`,
    kept: (name) => `${name} was created by the try before this one, and never changes. Give this one another name.`,
    refused: "The platform did not take it: check the fields.",
    next: {
      again: "Create again to finish it.", another: "Use another name, or delete the half-made one.", going: "Create again once it is gone.", wait: "Wait a moment, then create again.", retry: "Create again.",
      admin: "Ask an administrator.",
    },
  },
  "pt-BR": {
    readers: {
      label: "Novo leitor", title: ["Novo ", "leitor"], from: "Tópico", on: (name) => `para o tópico ${name}`, fromHelp: "O tópico que ele lê.", discards: "O leitor não é criado.",
      saved: (name, who, where) => `Leitor ${name} criado para ${who} em ${where}`, failed: (name) => ["O leitor ", name, " não foi criado"], unknown: (name) => ["O leitor ", name, " pode não ter sido criado"],
    },
    writers: {
      label: "Novo escritor", title: ["Novo ", "escritor"], from: "Fila", on: (name) => `para a fila ${name}`, fromHelp: "A fila em que ele publica.", discards: "O escritor não é criado.",
      saved: (name, who, where) => `Escritor ${name} criado para ${who} em ${where}`, failed: (name) => ["O escritor ", name, " não foi criado"], unknown: (name) => ["O escritor ", name, " pode não ter sido criado"],
    },
    at: (where) => `no ambiente ${where}`, create: "Criar", creating: "Criando…", open: "Abrir", fresh: "Novo",
    name: "Nome", nameHelp: "A pasta onde o código dele encontra a credencial.", nameMissing: "Digite um nome.", nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', até 63.",
    workload: "Workload", workloadHelp: "Só o código dele recebe a credencial.", searchWorkloads: "Busque os Workloads", workloadMissing: "Escolha um Workload.", noWorkload: (typed) => `Nenhum Workload combina com "${typed}".`,
    environment: "Ambiente", environmentHelp: "Onde esse código roda.", searchEnvironments: "Busque os ambientes", environmentMissing: "Escolha um ambiente.", noEnvironment: (typed) => `Nenhum ambiente combina com "${typed}".`,
    nowhere: (who) => `${who} ainda não está entregue em um ambiente: a credencial chega com a primeira entrega.`, notThere: (who, where) => `${who} ainda não está entregue em ${where}: a credencial chega com a primeira entrega ali.`,
    notOne: "Um nome leva letras minúsculas, dígitos e '-', e começa com uma letra.",
    subject: "Assunto", subjectHelp: "Uma palavra, como orders.", subjectMissing: "Digite um assunto.", subjectInvalid: "Um assunto é uma palavra de letras, dígitos, '-' e '_'.",
    looking: "Buscando…", found: (name) => `${name}:`, unlisted: "Você não pode listar todos aqui. Digite o nome inteiro: ele é verificado quando você criar.", unread: "Não foi possível ler todos. Digite o nome inteiro, ou tente de novo.", lookAgain: "Tentar de novo",
    before: (name, who, where) => `${name} foi criado para ${who} em ${where} pela tentativa anterior. Crie de novo para fazer este também.`,
    kept: (name) => `${name} foi criado pela tentativa anterior, e nunca muda. Dê outro nome a este.`,
    refused: "A plataforma não aceitou: confira os campos.",
    next: {
      again: "Crie de novo para terminar.", another: "Use outro nome, ou apague o que ficou pela metade.", going: "Crie de novo quando ele sumir.", wait: "Espere um momento e crie de novo.", retry: "Crie de novo.",
      admin: "Peça a um administrador.",
    },
  },
};
export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

// ---- What is sent, and the command that does the same. asked: { name, workload, environment, subject }; source: the id of its Topic or its Queue.

export const pathOf = (plural, { name, workload, environment }) => `/v1/messaging/${plural}/${encodeURIComponent(objectName({ name, workload, environment }))}?environment=${encodeURIComponent(environment)}`;
export const specOf = (plural, source, { subject }) => (plural === "readers" ? { topic: source } : { queue: source, subject });
export function commandOf(plural, source, { name, workload, environment, subject }) {
  const filled = (id, value) => (value ? flag(id, value) : `--${id} <${id}>`);
  const what = plural === "readers" ? [flag("topic", source)] : [flag("queue", source), filled("subject", subject)];
  return [`nereus messaging ${plural === "readers" ? "reader" : "writer"} create ${name ? shellWord(name) : "<name>"}`, ...what, filled("workload", workload), filled("environment", environment)].join(" ");
}

// Where a refusal of the API turns from what happened to what to do in a terminal: everything from there on is left out (refusalOf) and said in the
// form's words (nextOf).
const FOR_A_TERMINAL = /: (?:see|run|wait for)\b.*$/;
// What the API says comes next, by the word the form keeps its own line under (TEXTS, next), the first that fits.
const NEXT = [
  [/: wait for\b/, "wait"], [/: run the same command again\b/, "again"], [/: run that command again\b|\. Take it back\b|\. To remove it\b/, "another"],
  [/: run the command again once it is gone\b/, "going"], [/: run the command again\b/, "retry"], [/: run '/, "admin"],
];

// The API's words of a refusal, as a person reads them: with neither the path of the object before them nor the command to run after them, and the
// Topic by the name the portal shows, whose id the API says. What to run is a list of commands at the end of a sentence (": run '…', then '…'").
// A name (hello@dev/billing) keeps its own first letter.
export function refusalOf(found, source, ours) {
  const said = String(found.message || "").split("\n")[0].replace(/^messaging\/\S+: /, "").replace(/^messaging\/(?:readers|writers)\/(?=\S)/, "").replace(FOR_A_TERMINAL, "");
  const shown = source.called && source.called !== source.id ? said.replaceAll(source.id, source.called) : said;
  const line = /^[^\s@]*@/.test(shown) ? shown : shown && shown[0].toUpperCase() + shown.slice(1);
  return sentenceOf(!line || /[.!?]$/.test(line) ? line : `${line}.`, ours, REFUSAL_MOST);
}

// The next step the API names, in the form's words; "" when it names none that a person here can take.
export function nextOf({ message }, words) {
  const [line] = String(message || "").split("\n");
  const [, step] = NEXT.find(([pattern]) => pattern.test(line)) || [];
  return step ? words.next[step] : "";
}

// The Environments offered for a Workload: where it is delivered, or every one while it is nowhere or is not known.
export function offered(workload, { deliveries, environments }, lang) {
  const places = placesOf(workload, deliveries, environments, lang);
  return places.length ? places : (environments || []).map((each) => ({ value: each.metadata.name, title: each.metadata.name, line: offOf(each, lang), off: Boolean(offOf(each, lang)) }));
}

// ---- The form. Opens it from anchor. source: { id, called }, the Topic or the Queue it is opened from, and the name a person reads; cli: the words
// of the command; ask({ url, body }, wait): the API's answer, a read with no body; signin(); unsure(): a lost write may have left something the
// lists have not. Resolves { uid, title, where, said, action, fresh }, or null when nothing was made.
async function newCredential(plural, anchor, { lang, source, cli, ask, signin, unsure }) {
  const doc = anchor.ownerDocument;
  const [words, told] = [textOf(lang), roleWords(lang)];
  const own = words[plural];
  const h = (tag, className = "", text = "", ...nodes) => {
    const node = Object.assign(doc.createElement(tag), { className, textContent: text });
    node.append(...nodes);
    return node;
  };
  const button = (className, text, data = {}) => {
    const node = Object.assign(h("button", className, text || ""), { type: "button" });
    Object.assign(node.dataset, data);
    return node;
  };
  const made = new Map();
  // What creates (role-form.js) asks of the API. One left half made is not there: the same create finishes it. And one of an earlier try is never
  // changed, so nothing is sent to change it.
  const sends = async ({ url, body, kept }, wait) => {
    if (kept) {
      return { ok: false, status: 409, code: "Kept", message: null };
    }
    const found = await ask({ url, body }, wait);
    const object = found.ok && found.body ? found.body.object : null;
    if (object && !body && ["Unfinished", "Deleting"].includes((object.status || {}).phase)) {
      return { ok: false, status: 404, code: "NotFound", message: null };
    }
    if (object && object.metadata) {
      made.set(url, object.metadata.uid);
    }
    return found;
  };
  const ui = { doc, h, button, ask: sends, words: () => told, deps: { lang: () => lang, icon: (name) => icon(doc, name), token: () => "", again: signin } };

  const form = h("div", "role-form credential-form");
  const refusal = refusalLine(ui);
  const textBox = (spec) => {
    const box = field(doc, { required: true, ...spec });
    const input = box.querySelector("input");
    Object.assign(input, { autocomplete: "off", spellcheck: false });
    input.setAttribute("autocapitalize", "none");
    return [box, input];
  };
  const [nameBox, name] = textBox({ name: "name", label: words.name, help: words.nameHelp });
  const [subjectBox, subject] = plural === "writers" ? textBox({ name: "subject", label: words.subject, help: words.subjectHelp }) : [null, { value: "" }];
  const from = field(doc, { name: "source", label: own.from, value: source.called, readonly: true, help: own.fromHelp });

  // What the lists gave: { items, state }, by name; none while they are on their way.
  let known = {};
  const items = (list) => (known[list] && known[list].items) || [];
  const typed = (box) => box.input.value.trim();
  const none = (list, line) => (word) => (!known[list] ? words.looking : known[list].state === "read" ? line(word) : "");
  const environment = searchList(doc, {
    name: "environment", label: words.environment, required: true, help: words.environmentHelp, placeholder: words.searchEnvironments, lead: "cloud", none: none("environments", words.noEnvironment), found: (item) => words.found(item.id),
    items: () => offered(typed(workload), { deliveries: items("deliveries"), environments: items("environments") }, lang).map(({ value, line }) => ({ id: value, sub: line })),
    pick: () => {
      filledIn = "";
      picked(environment);
    },
  });
  // The Environment the form filled in by itself, until the person touches it.
  let filledIn = "";
  // A line under the Environment, for a Workload that is not delivered there.
  const hint = h("p", "nk-field-help");
  hint.setAttribute("role", "status");
  const workload = searchList(doc, {
    name: "workload", label: words.workload, required: true, help: words.workloadHelp, placeholder: words.searchWorkloads, lead: "menu-book", none: none("workloads", words.noWorkload), found: (item) => words.found(item.id),
    items: () => workloadChoices(items("workloads"), items("deliveries"), items("environments"), lang).map(({ value, line }) => ({ id: value, sub: known.deliveries?.state === "read" ? line : "" })),
    pick: (who) => {
      if (who) {
        const open = placesOf(who, items("deliveries"), items("environments"), lang).filter(({ off }) => !off);
        // With one place it is that one. What the form filled in follows the Workload; what the person chose stays, as the API takes it (speak says
        // that nothing runs there yet).
        if (filledIn && !open.some(({ value }) => value === filledIn)) {
          environment.input.value = "";
          environment.input.dispatchEvent(new Event("input", { bubbles: true }));
          // Nobody is typing there: its options stay shut.
          environment.input.dispatchEvent(new Event("blur"));
        }
        if (!typed(environment) && open.length === 1) {
          environment.set(open[0].value);
          filledIn = open[0].value;
          mark(environment.box, "");
        }
        environment.refresh();
      }
      picked(workload);
    },
  });
  const note = h("div", "role-lookup");
  note.setAttribute("role", "status");
  const look = async () => {
    known = {};
    note.replaceChildren();
    const found = await Promise.all(Object.entries(LISTS).map(async ([list, url]) => {
      const answer = await ask({ url }, CHECK_FOR);
      const read = answer.ok && answer.body && Array.isArray(answer.body.items);
      return [list, { items: read ? answer.body.items : [], state: read ? "read" : answer.status === 403 ? "refused" : "failed" }];
    }));
    known = Object.fromEntries(found);
    const states = found.map(([, { state }]) => state);
    const failed = states.includes("failed");
    if (failed || states.includes("refused")) {
      note.append(icon(doc, failed ? "attention" : "lock"), h("span", "", failed ? words.unread : words.unlisted));
    }
    if (failed) {
      const again = button("nk-button", words.lookAgain, { variant: "text", act: "look-again" });
      again.addEventListener("click", () => {
        look();
        workload.input.focus();
      });
      note.append(again);
    }
    workload.refresh();
    environment.refresh();
    speak();
  };
  const where = h("div", "", "", environment.node, hint);
  form.append(refusal.node, nameBox, workload.node, where, note, from, ...(subjectBox ? [subjectBox] : []));

  const asked = () => ({ name: name.value.trim(), workload: typed(workload), environment: typed(environment), subject: subject.value.trim() });
  function speak() {
    const now = asked();
    const places = workload.value() && known.deliveries?.state === "read" ? placesOf(now.workload, items("deliveries"), items("environments"), lang) : null;
    // A whole name, chosen or typed: never one half typed.
    const whole = environment.value() || items("environments").some(({ metadata }) => metadata.name === now.environment);
    const line = !places ? "" : !places.length ? words.nowhere(now.workload) : whole && !places.some(({ value }) => value === now.environment) ? words.notThere(now.workload, now.environment) : "";
    if (hint.textContent !== line) {
      hint.textContent = line;
    }
    hint.hidden = !line;
    rescope(form, NAME.test(now.environment) ? words.at(now.environment) : own.on(source.called));
  }
  function changed(box) {
    mark(box, "");
    refusal.say("");
    speak();
  }
  // A choice by the keyboard fires no event of its own, and the dialog counts again what is wrong on one.
  function picked(list) {
    changed(list.box);
    list.input.dispatchEvent(new Event("change", { bubbles: true }));
  }
  for (const [box, input] of [[nameBox, name], [subjectBox, subject], [workload.box, workload.input], [environment.box, environment.input]].filter(([each]) => each)) {
    input.addEventListener("input", () => changed(box));
  }

  // Every field that may be wrong: [its box, its input, why].
  const faults = () => {
    const now = asked();
    const why = (value, pattern, missing, invalid) => (!value ? missing : pattern.test(value) ? "" : invalid);
    return [
      [nameBox, name, why(now.name, FOLDER, words.nameMissing, words.nameInvalid)],
      [workload.box, workload.input, why(now.workload, NAME, words.workloadMissing, words.notOne)],
      [environment.box, environment.input, why(now.environment, NAME, words.environmentMissing, words.notOne)],
      ...(subjectBox ? [[subjectBox, subject, why(now.subject, SUBJECT, words.subjectMissing, words.subjectInvalid)]] : []),
    ];
  };

  // By its address: two Workloads may each have one of this name.
  const tries = creates(ui, {
    at: (url) => url, create: (url, spec) => ({ url, body: { spec } }), apply: () => ({ kept: true }),
    // The lists say a name of the API's own, so none tells whether it was there: only one made since the try is this form's (since).
    listed: () => false, same: (sent, kept, since) => since && sameSpec(sent, kept),
  });
  let done = null;
  const send = async () => {
    const now = asked();
    const wanted = { name: pathOf(plural, now), spec: specOf(plural, source.id, now), now };
    const { done: saved, other, unread, found } = await tries.send(wanted);
    if (saved) {
      done = { uid: made.get(wanted.name) || "", said: own.saved(now.name, now.workload, now.environment), action: words.open, fresh: words.fresh };
      return true;
    }
    if (other) {
      unsure();
      return () => refusal.say(words.before(other.now.name, other.now.workload, other.now.environment));
    }
    // One whose end nobody knows: its next try reads the API before it sends anything (creates).
    const reads = (end) => (end.known === false && !end.signin ? { ...end, next: told.after.reads } : end);
    if (unread) {
      return reads(unreadOf(unread, told));
    }
    if (found.code === "Kept") {
      return () => refusal.say(words.kept(now.name));
    }
    const ours = [400, 404, 409, 422].includes(found.status) ? words.refused : reasonOf(found, told.reasons);
    const why = found.status === 401 ? ours : refusalOf(found, source, ours);
    const next = nextOf(found, words);
    // Made, and no code can read it: the API says so.
    if (found.code === "Unfinished") {
      return { why, next: next || words.next.another };
    }
    const end = reads(failureOf(found, told, { why }));
    return next && end.known !== false && !end.signin ? { ...end, next } : end;
  };

  const closed = formDialog(anchor, {
    title: own.title, scope: own.on(source.called), size: "fit", body: form, verb: words.create, busy: words.creating, lost: own.discards, words: { ...cli, cancel: told.cancel, close: told.close },
    touched: () => Object.values(asked()).some(Boolean), command: () => commandOf(plural, source.id, asked()),
    feedback: () => ({ failed: own.failed(name.value.trim()), unknown: own.unknown(name.value.trim()) }),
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
  speak();
  look();
  await closed;
  if (!done && tries.unsure()) {
    unsure();
  }
  return done;
}

// The actions of an opened item: from, the kind that has it; gives, the kind it makes; questions, what the API asks of who makes one, each on the whole
// installation (api/messaging_routes.py, given).
const giver = (plural, from) => ({
  id: `new ${plural.slice(0, -1)}`, plural, from, gives: `messaging/${plural}`, icon: "add",
  questions: rightsTo("create", plural),
  label: (lang) => textOf(lang)[plural].label,
  create: (...all) => newCredential(plural, ...all),
});
export const GIVERS = [giver("readers", "messaging/topics"), giver("writers", "messaging/queues")];
