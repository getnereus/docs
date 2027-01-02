// New reader, New writer (#3741) and New token (#3746), in the dialog of a New screen (form-dialog.js; the forms of the mockups
// docs/specs/portal-pattern/workload-secrets.html and security-reefs.html): a credential on one Topic, one Queue or one repository, given to one
// Workload in one Environment (#4722). A Reader starts from its Topic and a Writer from its Queue, which is all the API's Writer takes: the opened
// item has the action (reef-screen.js), and says what it made. A Token starts from nothing: its list has the action.
//
// The API decides everything (nereus.workload_credentials): who may, which Environment takes one, whether the Topic does; a refusal is said
// in its words. The Workloads and the Environments are only suggested, from what the person may read: what was typed and not chosen is
// sent as it was typed. No answer has a credential's value, and nothing here asks for one. Every text goes in as textContent.
import { field, mark } from "./actions.js";
import { formDialog, rescope } from "./form-dialog.js";
import { icon } from "./icons.js";
import { CHECK_FOR, NOTHING_CHANGED } from "./onboard.js";
import { flag } from "./reef-form.js";
import { sentenceOf } from "./reef-read.js";
import { FOLDER, NAME, faultOf, objectName, offOf, placesOf, proposed, workloadChoices } from "./reef-secrets.js";
import { creates, failureOf, reasonOf, refusalLine, sameSpec, textOf as roleWords, unreadOf } from "./role-form.js";
import { searchList } from "./search-list.js";
import { shellWord } from "./teams.js";

// What a Writer publishes on, as the API takes it from a person (messaging_service.py: SUBJECT; test_credential_form.mjs holds the two to one answer):
// every subject, '*', is the platform's own Writer's alone.
export const SUBJECT = /^[A-Za-z0-9_-]+$/;
// What a Token takes (token_service.py: REPOSITORY, PERMISSION_NAME and LEVELS; the same test), and the key of its credential a variable holds.
export const REPOSITORY = /^[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9._-]{1,100}$/;
export const PERMISSION = /^([a-z][a-z_]{0,63})=(read|write|admin)$/;
const KEY = "token";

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
const REEFS = { readers: "messaging", writers: "messaging", tokens: "authentication" };
// What the API asks of who creates or deletes one: both on the whole installation, whatever its Topic's or its Queue's owner.
export const rightsTo = (verb, plural) => [{ verb, reef: REEFS[plural], kinds: plural }, { verb, reef: "secrets", kinds: "bindings" }];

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
    tokens: {
      label: "New token", title: ["New ", "Token"], on: () => "for one Workload", discards: "The token is not created.",
      saved: (name, who, where) => `Token ${name} created for ${who} in ${where}`, failed: (name) => ["Token ", name, " was not created"], unknown: (name) => ["Token ", name, " may not have been created"],
    },
    repository: "Repository", repositoryHelp: "One repository, as account/name.", repositoryMissing: "Type a repository.", repositoryInvalid: "A repository is account/name, such as example/app.",
    permissions: "Permissions", permissionsHelp: "One per line, each read, write or admin.", permissionsMissing: "Type a permission, such as contents=read.", permissionsInvalid: (line) => `"${line}" is no permission: write contents=read, with read, write or admin.`, permissionsTwice: (name) => `${name} is there twice: keep one.`,
    mandate: "Mandate", mandateHelp: "Who mints it.", mandateMissing: "Choose a Mandate.", searchMandates: "Search the Mandates", noMandate: (typed) => `No Mandate matches "${typed}".`, mints: (nereid, chief) => (chief ? `${nereid}, the default` : nereid),
    reads: "Its code reads the token from a file. The token is renewed every hour: each renewal changes the file in place, and nothing restarts.",
    only: "My code only reads environment variables", variable: "Variable", variableHelp: "Empty, its code reads the file.",
    restarts: (name) => `Its code reads the token from the variable ${name}. The token is renewed every hour, and each renewal restarts the Workload.`,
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
    tokens: {
      label: "Novo token", title: ["Novo ", "token"], on: () => "para um Workload", discards: "O token não é criado.",
      saved: (name, who, where) => `Token ${name} criado para ${who} em ${where}`, failed: (name) => ["O token ", name, " não foi criado"], unknown: (name) => ["O token ", name, " pode não ter sido criado"],
    },
    repository: "Repositório", repositoryHelp: "Um repositório, como conta/nome.", repositoryMissing: "Digite um repositório.", repositoryInvalid: "Um repositório é conta/nome, como example/app.",
    permissions: "Permissões", permissionsHelp: "Uma por linha, cada uma read, write ou admin.", permissionsMissing: "Digite uma permissão, como contents=read.", permissionsInvalid: (line) => `"${line}" não é uma permissão: escreva contents=read, com read, write ou admin.`, permissionsTwice: (name) => `${name} está duas vezes: deixe uma.`,
    mandate: "Mandate", mandateHelp: "Quem o emite.", mandateMissing: "Escolha um Mandate.", searchMandates: "Busque os Mandates", noMandate: (typed) => `Nenhum Mandate combina com "${typed}".`, mints: (nereid, chief) => (chief ? `${nereid}, o padrão` : nereid),
    reads: "O código dele lê o token de um arquivo. O token é renovado a cada hora: cada renovação muda o arquivo no lugar, e nada reinicia.",
    only: "Meu código só lê variáveis de ambiente", variable: "Variável", variableHelp: "Vazia, o código dele lê o arquivo.",
    restarts: (name) => `O código dele lê o token da variável ${name}. O token é renovado a cada hora, e cada renovação reinicia o Workload.`,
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

// ---- What is sent, and the command that does the same. asked: { name, workload, environment }, a Writer's subject, and a Token's { repository,
// permissions (as typed), mandate, variable }; source: the id of its Topic or its Queue.

// What a person typed, a permission a line: { given: { name: level }, wrong: the first line that is none, twice: the first name said again }.
export function permissionsIn(text) {
  const [given, lines] = [{}, String(text || "").split(/[\n,]/).map((each) => each.trim()).filter(Boolean)];
  let [wrong, twice] = ["", ""];
  for (const line of lines) {
    const [, name, level] = PERMISSION.exec(line) || [];
    wrong ||= name ? "" : line;
    twice ||= name && Object.hasOwn(given, name) ? name : "";
    if (name) {
      given[name] = level;
    }
  }
  return { given, wrong, twice };
}

export const pathOf = (plural, { name, workload, environment }) => `/v1/${REEFS[plural]}/${plural}/${encodeURIComponent(objectName({ name, workload, environment }))}?environment=${encodeURIComponent(environment)}`;
export const specOf = (plural, source, { subject, repository, permissions, mandate }) => ({
  readers: () => ({ topic: source }), writers: () => ({ queue: source, subject }),
  tokens: () => ({ repository, permissions: permissionsIn(permissions).given, ...(mandate ? { mandate } : {}) }),
})[plural]();
export function commandOf(plural, source, { name, workload, environment, subject, repository, permissions, mandate, variable }) {
  const filled = (id, value, hole = `<${id}>`) => (value ? flag(id, value) : `--${id} ${hole}`);
  const given = Object.entries(permissionsIn(permissions).given).map(([id, level]) => flag("permission", `${id}=${level}`));
  const what = {
    readers: () => [flag("topic", source)], writers: () => [flag("queue", source), filled("subject", subject)],
    tokens: () => [filled("repository", repository, "<account>/<name>"), ...(given.length ? given : ["--permission <permission>=<level>"]), ...(mandate ? [flag("mandate", mandate)] : [])],
  }[plural]();
  return [`nereus ${REEFS[plural]} ${plural.slice(0, -1)} create ${name ? shellWord(name) : "<name>"}`, ...what, filled("workload", workload), filled("environment", environment),
    ...(variable ? [flag("variable", `${variable}=${KEY}`)] : [])].join(" ");
}

// Where a refusal of the API turns from what happened to what to do in a terminal: everything from there on is left out (refusalOf) and said in the
// form's words (nextOf).
const FOR_A_TERMINAL = /(?:: (?:see|run|wait for|remove it, then run|name a Mandate of)\b|, see ').*$/;
// What the API says comes next, by the word the form keeps its own line under (TEXTS, next), the first that fits.
const NEXT = [
  [/: wait for\b/, "wait"], [/: run the same command again\b/, "again"], [/: run that command again\b|\. Take it back\b|\. To remove it\b/, "another"],
  [/: run the command again once it is gone\b/, "going"], [/: run the command again\b/, "retry"], [/: run '/, "admin"],
];
// A Token's refusals that only who looks after the installation can end: of its Mandate, of its Nereid, or of that one's right.
const ADMIN = ["NoDefaultMandate", "MandateNotFound", "WrongReef", "NotServed", "NereidRefused", "PolicyKept", "GrantConflict", "ChartOutdated"];
// A 503 of a Token whose own words say that none was written (tokens.py), which the shared rule of a 5xx does not know (onboard.js, sure).
const UNWRITTEN = /\bNo Token was written\.\s*$/;

// The API's words of a refusal, as a person reads them: with neither the path of the object before them nor the command to run after them, a
// flag as a word, no namespace, and the Topic by the name the portal shows, whose id the API says. What to run is a list of commands at the end of a sentence (": run '…', then '…'").
// A name (hello@dev/billing) keeps its own first letter.
export function refusalOf(found, source, ours) {
  const said = String(found.message || "").split("\n")[0].replace(/^(?:messaging|authentication)\/\S+: /, "").replace(/^(?:messaging\/(?:readers|writers)|authentication\/tokens)\/(?=\S)/, "").replace(FOR_A_TERMINAL, "")
    .replace(/ (?:in|of) namespace [a-z0-9-]+/g, "").replace(/(^|\s)--(?=[a-z])/g, "$1");
  const shown = source?.called && source.called !== source.id ? said.replaceAll(source.id, source.called) : said;
  const line = /^[^\s@]*@/.test(shown) ? shown : shown && shown[0].toUpperCase() + shown.slice(1);
  return sentenceOf(!line || /[.!?]$/.test(line) ? line : `${line}.`, ours, REFUSAL_MOST);
}

// The next step the API names, in the form's words; "" when it names none that a person here can take.
export function nextOf({ message, code }, words) {
  const [line] = String(message || "").split("\n");
  const [, step] = ADMIN.includes(code) ? [code, "admin"] : NEXT.find(([pattern]) => pattern.test(line)) || [];
  return step ? words.next[step] : "";
}

// The Environments offered for a Workload: where it is delivered, or every one while it is nowhere or is not known.
export function offered(workload, { deliveries, environments }, lang) {
  const places = placesOf(workload, deliveries, environments, lang);
  return places.length ? places : (environments || []).map((each) => ({ value: each.metadata.name, title: each.metadata.name, line: offOf(each, lang), off: Boolean(offOf(each, lang)) }));
}

// The Mandate a Token goes through unless the person says another ({ name, nereid, default }, as GET /v1/screens gives them): the default, or the
// only one, which then goes with the Token. Of several with no default there is none: the person chooses.
const chiefOf = (mandates) => mandates.find((each) => each.default === true) || (mandates.length === 1 ? mandates[0] : null);

// What a Token asks beside its name and its Workload: { before, after, the nodes around the Workload; boxes: [[box, input]]; asked(); faults(), as the
// form's; named(name), told of its name }.
function tokenFields({ doc, h, words, lang, mandates, textBox, changed }) {
  const [repositoryBox, repository] = textBox({ name: "repository", label: words.repository, help: words.repositoryHelp, placeholder: "example/app" });
  const [permissionsBox, line] = textBox({ name: "permissions", label: words.permissions, help: words.permissionsHelp, placeholder: "contents=read" });
  const permissions = Object.assign(h("textarea", "nk-field-input"), { name: line.name, rows: 3, required: true, placeholder: line.placeholder, autocomplete: "off", spellcheck: false });
  for (const name of ["aria-describedby", "autocapitalize"]) {
    permissions.setAttribute(name, line.getAttribute(name));
  }
  line.replaceWith(permissions);
  const chief = chiefOf(mandates);
  const mandate = mandates.length > 1 ? searchList(doc, {
    name: "mandate", label: words.mandate, required: true, help: words.mandateHelp, placeholder: words.searchMandates, lead: "shield", none: words.noMandate,
    items: () => mandates.map((each) => ({ id: each.name, sub: typeof each.nereid === "string" ? words.mints(each.nereid, each.default === true) : "" })), pick: () => changed(mandate.box),
  }) : null;
  if (chief) {
    mandate?.set(chief.name);
  }
  const shownMandate = !mandate && chief && chief.default !== true ? field(doc, { name: "mandate", label: words.mandate, value: chief.name, readonly: true, help: words.mandateHelp }) : null;
  const mandateNow = () => (mandate ? mandate.input.value.trim() : chief?.name || "");

  // A file unless the person asks: what each does every hour is said where it is chosen.
  const [variableBox, variable] = textBox({ name: "variable", label: words.variable, help: words.variableHelp, required: false });
  const reads = h("p", "nk-field-help");
  reads.setAttribute("role", "status");
  const only = h("details", "reef-variables", "", h("summary", "", words.only), variableBox);
  const variableNow = () => (only.open ? variable.value.trim() : "");
  let [typed, folder] = [false, ""];
  const speak = () => {
    const now = variableNow() ? words.restarts(variableNow()) : words.reads;
    if (reads.textContent !== now) {
      reads.textContent = now;
    }
  };
  // The name the form proposes follows the Token's until the person types one.
  const propose = () => {
    if (!typed) {
      variable.value = FOLDER.test(folder) ? proposed(folder, KEY) : "";
      mark(variableBox, "");
    }
    speak();
  };
  variable.addEventListener("input", () => {
    typed = true;
    speak();
  });
  only.addEventListener("toggle", () => {
    propose();
    changed(variableBox);
  });
  speak();

  const wrongIn = (text) => {
    const { given, wrong, twice } = permissionsIn(text);
    return wrong ? words.permissionsInvalid(wrong) : twice ? words.permissionsTwice(twice) : Object.keys(given).length ? "" : words.permissionsMissing;
  };
  return {
    before: [repositoryBox, permissionsBox, mandate?.node || shownMandate].filter(Boolean), after: [h("div", "credential-reads", "", reads, only)],
    boxes: [[repositoryBox, repository], [permissionsBox, permissions], [variableBox, variable], ...(mandate ? [[mandate.box, mandate.input]] : [])],
    asked: () => ({ repository: repository.value.trim(), permissions: permissions.value, mandate: chief?.default === true && mandateNow() === chief.name ? "" : mandateNow(), variable: variableNow() }),
    typed: () => Boolean(repository.value.trim() || permissions.value.trim() || variableNow() || mandateNow() !== (chief?.name || "")),
    named: (name) => {
      folder = name;
      propose();
    },
    faults: () => [
      [repositoryBox, repository, !repository.value.trim() ? words.repositoryMissing : REPOSITORY.test(repository.value.trim()) ? "" : words.repositoryInvalid],
      [permissionsBox, permissions, wrongIn(permissions.value)],
      ...(mandate ? [[mandate.box, mandate.input, mandates.some((each) => each.name === mandateNow()) ? "" : words.mandateMissing]] : []),
    ],
    last: () => [[variableBox, variable, variableNow() ? faultOf(variableNow(), [], [], lang) : ""]],
  };
}

// ---- The form. Opens it from anchor. source: { id, called }, the Topic or the Queue it is opened from, and the name a person reads, null for a
// Token; mandates: a Token's (chiefOf); cli: the words of the command; ask({ url, body }, wait): the API's answer, a read with no body; signin(); unsure(): a lost write may have left something the
// lists have not. Resolves { uid, title, where, said, action, fresh }, or null when nothing was made.
async function newCredential(plural, anchor, { lang, source = null, mandates = [], cli, ask, signin, unsure }) {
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
    const answer = await ask({ url, body }, wait);
    const found = !answer.ok && UNWRITTEN.test(String(answer.message || "")) ? { ...answer, changed: NOTHING_CHANGED } : answer;
    const object = found.ok && found.body ? found.body.object : null;
    if (object && !body && ["Unfinished", "Deleting"].includes((object.status || {}).phase)) {
      return { ok: false, status: 404, code: "NotFound", message: null };
    }
    if (object && object.metadata) {
      made.set(url, object.metadata.uid);
    }
    // What its code reads it from is of its binding, beside the object: one made as a file is not the one asked for as a variable.
    return object && !body ? { ...found, body: { ...found.body, object: { ...object, spec: { ...object.spec, variables: found.body.variables || [] } } } } : found;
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
  const from = source && field(doc, { name: "source", label: own.from, value: source.called, readonly: true, help: own.fromHelp });
  const more = plural === "tokens" ? tokenFields({ doc, h, words, lang, mandates, textBox, changed }) : null;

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
  form.append(...[refusal.node, nameBox, ...(more?.before || []), workload.node, where, note, from, subjectBox, ...(more?.after || [])].filter(Boolean));

  const asked = () => ({ name: name.value.trim(), workload: typed(workload), environment: typed(environment), subject: subject.value.trim(), ...more?.asked() });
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
    rescope(form, NAME.test(now.environment) ? words.at(now.environment) : own.on(source?.called));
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
  for (const [box, input] of [[nameBox, name], [subjectBox, subject], [workload.box, workload.input], [environment.box, environment.input], ...(more?.boxes || [])].filter(([each]) => each)) {
    input.addEventListener("input", () => changed(box));
  }
  name.addEventListener("input", () => more?.named(name.value.trim()));

  // Every field that may be wrong: [its box, its input, why].
  const faults = () => {
    const now = asked();
    const why = (value, pattern, missing, invalid) => (!value ? missing : pattern.test(value) ? "" : invalid);
    return [
      [nameBox, name, why(now.name, FOLDER, words.nameMissing, words.nameInvalid)],
      ...(more?.faults() || []),
      [workload.box, workload.input, why(now.workload, NAME, words.workloadMissing, words.notOne)],
      [environment.box, environment.input, why(now.environment, NAME, words.environmentMissing, words.notOne)],
      ...(subjectBox ? [[subjectBox, subject, why(now.subject, SUBJECT, words.subjectMissing, words.subjectInvalid)]] : []),
      ...(more?.last() || []),
    ];
  };

  // By its address: two Workloads may each have one of this name.
  const tries = creates(ui, {
    at: (url) => url, create: (url, { variables, ...spec }) => ({ url, body: { spec, ...(variables.length ? { variables: Object.fromEntries(variables.map((each) => [each, KEY])) } : {}) } }), apply: () => ({ kept: true }),
    // The lists say a name of the API's own, so none tells whether it was there: only one made since the try is this form's (since).
    listed: () => false, same: (sent, kept, since) => since && sameSpec(sent, kept),
  });
  let done = null;
  const send = async () => {
    const now = asked();
    const wanted = { name: pathOf(plural, now), spec: { ...specOf(plural, source?.id, now), variables: now.variable ? [now.variable] : [] }, now };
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
    title: own.title, scope: own.on(source?.called), size: "fit", body: form, verb: words.create, busy: words.creating, lost: own.discards, words: { ...cli, cancel: told.cancel, close: told.close },
    touched: () => (more?.typed() ?? false) || ["name", "workload", "environment", "subject"].some((each) => asked()[each]), command: () => commandOf(plural, source?.id, asked()),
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

// The actions of an opened item: from, the kind that has it, null for one that starts from nothing, whose list has it; gives, the kind it makes; questions, what the API asks of who makes one, each on the whole
// installation (api/messaging_routes.py, given).
const giver = (plural, from) => ({
  id: from ? `new ${plural.slice(0, -1)}` : "create", plural, from, gives: `${REEFS[plural]}/${plural}`, icon: "add",
  questions: rightsTo("create", plural),
  label: (lang) => textOf(lang)[plural].label,
  create: (...all) => newCredential(plural, ...all),
});
export const GIVERS = [giver("readers", "messaging/topics"), giver("writers", "messaging/queues"), giver("tokens", null)];
// The one that makes a kind's objects from its list, none for the others.
export const giverOf = (reef, plural) => GIVERS.find((each) => !each.from && each.gives === `${reef}/${plural}`);
