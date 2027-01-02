// A secret given to a Workload (#4599), three pieces a Reef's contract names
// (ADR 0022: a contract names a piece of the portal's kit and never brings one): `secrets`, the card of a Workload; `used-by`, the
// card of a Secret; and `give`, a Binding's Create, its Edit and the card of the paths its code reads. The three open one form.
//
// The API decides everything (nereus.workload_bindings): a list holds what the person may see, and a refusal is said in its words. A
// Binding is one Workload's in one Environment, named <workload>.<environment>.<name>, and nothing here knows of a namespace or reads
// a value. A write with no sure answer may have been taken, so the next try looks for it before it sends another; an edit never
// writes over somebody else's (meanwhile.js). A key is read as a file, or as a variable when it is given a name (#4612). Lists and answers are untrusted: every value reaches the page through textContent.
//
// The first half is pure, so node runs it (test_reef_secrets.mjs).
import { textOf as meanwhileOf, metOf, sameIds, sayNow } from "./meanwhile.js";
import { sure } from "./onboard.js";
import { boxes, flag, formWords, noticeIn, redOf } from "./reef-form.js";
import { isHeld, isObject, listOf, matches, own, sentenceOf, valueAt } from "./reef-read.js";
import { shellWord } from "./teams.js";
import { yamlLines } from "./yaml.js";

const count = (n, one, more) => `${n} ${n === 1 ? one : more}`;
const TEXTS = {
  en: {
    secrets: "Secrets", noSecret: "No secret yet.", add: "Add a secret", usedBy: "Used by", nobody: "No Workload uses it yet.", giveOne: "Give to a Workload", reading: "Reading…", unread: "It could not be read.",
    files: (n) => count(n, "file", "files"), version: (version) => `version ${version}`, undelivered: "not delivered yet", reads: "Your code reads", replaces: "A new value replaces the files.",
    fresh: "New binding", addTo: (workload) => `Add a secret to ${workload}`, giveIt: (secret) => `Give ${secret} to a Workload`, edit: "Edit",
    workload: "Workload", environment: "Environment", secret: "Secret", keys: "Keys", keyCount: (n) => count(n, "key", "keys"), environments: (n) => count(n, "Environment", "Environments"),
    nowhere: "Not delivered yet", ready: "Ready", making: "Still being made", going: "Being deleted", unready: "Not ready", cannot: "Cannot receive secrets yet",
    noPlace: "It is not delivered to an Environment yet.", noEnvironment: "Choose an Environment it is delivered to.", noKey: "Tick one key at least.", noKeys: "It has no key yet.", noChoice: "Choose a secret.", noWorkload: "Choose a Workload.",
    exists: (workload, name, environment) => `${workload} already has ${name} in ${environment}.`, waits: (name) => `${name} waits for its Approval`, same: "Nothing changed", locked: "Cannot change: create another.", noFolder: "Its name cannot be a folder.",
    readAs: "Read as", versionDelivered: "Version delivered", delivering: "Its Nereid is delivering it.",
    variables: (n) => count(n, "variable", "variables"), only: "My code only reads environment variables", restarts: "A new value restarts the Workload.", lastRestart: (time) => `Last restart: ${time}`, variableFor: (key) => `Variable for ${key}`,
    noVariable: "Use letters, digits and '_', no digit first, 128 at most.", kept: "The platform keeps this name: choose another.", twice: "Another key has this name: choose another.", file: (name) => `A file has this name, ${name}: choose another.`,
    taken: (workload, variable, name, environment) => `${workload} already reads ${variable} from ${name} in ${environment}.`,
    many: (most) => `${most} variables at most: untick a key or empty a name.`, both: "A new value of a variable restarts the Workload; a file is replaced.",
  },
  "pt-BR": {
    secrets: "Segredos", noSecret: "Nenhum segredo ainda.", add: "Adicionar um segredo", usedBy: "Usado por", nobody: "Nenhum Workload o usa ainda.", giveOne: "Dar a um Workload", reading: "Lendo…", unread: "Não foi possível ler.",
    files: (n) => count(n, "arquivo", "arquivos"), version: (version) => `versão ${version}`, undelivered: "ainda não entregue", reads: "Seu código lê", replaces: "Um valor novo troca os arquivos.",
    fresh: "Novo binding", addTo: (workload) => `Adicionar um segredo a ${workload}`, giveIt: (secret) => `Dar ${secret} a um Workload`, edit: "Editar",
    workload: "Workload", environment: "Ambiente", secret: "Segredo", keys: "Chaves", keyCount: (n) => count(n, "chave", "chaves"), environments: (n) => count(n, "ambiente", "ambientes"),
    nowhere: "Ainda não entregue", ready: "Pronto", making: "Ainda em criação", going: "Sendo apagado", unready: "Não está pronto", cannot: "Ainda não recebe segredos",
    noPlace: "Ele ainda não está entregue em um ambiente.", noEnvironment: "Escolha um ambiente em que ele está entregue.", noKey: "Marque ao menos uma chave.", noKeys: "Ainda não há chaves.", noChoice: "Escolha um segredo.", noWorkload: "Escolha um Workload.",
    exists: (workload, name, environment) => `${workload} já tem ${name} em ${environment}.`, waits: (name) => `${name} aguarda a Approval`, same: "Nada mudou", locked: "Não muda: crie outro.", noFolder: "O nome dele não pode ser uma pasta.",
    readAs: "Lido como", versionDelivered: "Versão entregue", delivering: "Sua Nereid está entregando.",
    variables: (n) => count(n, "variável", "variáveis"), only: "Meu código só lê variáveis de ambiente", restarts: "Um valor novo reinicia o Workload.", lastRestart: (time) => `Último reinício: ${time}`, variableFor: (key) => `Variável para ${key}`,
    noVariable: "Use letras, dígitos e '_', sem dígito no início, até 128.", kept: "A plataforma reserva este nome: escolha outro.", twice: "Outra chave já tem este nome: escolha outro.", file: (name) => `Um arquivo tem este nome, ${name}: escolha outro.`,
    taken: (workload, variable, name, environment) => `${workload} já lê ${variable} de ${name} em ${environment}.`,
    many: (most) => `No máximo ${most} variáveis: desmarque uma chave ou apague um nome.`, both: "Um valor novo de uma variável reinicia o Workload; um arquivo é trocado.",
  },
};
const textsOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

export const NAME = /^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$/;
export const FOLDER = /^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/;
const ROOT = "$SERVICE_BINDING_ROOT";
// A variable's name, and those the platform or Kubernetes sets, as the API takes them (nereus.workload_bindings; a test holds the two to one answer).
export const VARIABLE = /^[A-Za-z_][A-Za-z0-9_]{0,127}$/;
export const VARIABLES_MOST = 64;
export const KEPT = { names: ["SERVICE_BINDING_ROOT"], prefixes: ["KUBERNETES_", "NEREUS_"] };
const BINDINGS = "/v1/secrets/bindings";
const SECRETS = "/v1/secrets/secrets";
// Of a Workload with no Delivery there yet, for as long as it has none.
const LASTS = ["NotDeployed", "WaitingForDelivery"];

const textAt = (object, path) => {
  const value = valueAt(object, path);
  return typeof value === "string" ? value : "";
};
const nameOf = (object) => textAt(object, ".metadata.name");
const leaves = (object) => Boolean(valueAt(object, ".metadata.deletionTimestamp"));

// ---- What a Binding is, and what it gives.

const folderOf = (object) => textAt(object, ".spec.name") || textAt(object, ".spec.secret").split("/").at(-1);

// Whether a Binding gives its secret to a Workload, not to a namespace.
export const given = (object) => matches(NAME, valueAt(object, ".spec.workload")) && matches(NAME, valueAt(object, ".spec.environment")) && matches(FOLDER, folderOf(object));

// As a person reads it, hello@shop-dev/smtp; null for one of a namespace.
export const titleOf = (object) => (given(object) ? `${object.spec.workload}@${object.spec.environment}/${folderOf(object)}` : null);

// How the CLI names it, after the verb.
export const flagsOf = (object) => `${shellWord(folderOf(object))} ${flag("workload", object.spec.workload)} ${flag("environment", object.spec.environment)}`;

export const secretOf = (object) => {
  const secret = textAt(object, ".spec.secret");
  return !secret || secret.includes("/") ? secret : `default/${secret}`;
};

// A Secret by its vault and name; "" for one that does not say them.
export const secretName = (object) => {
  const [vault, name] = [textAt(object, ".spec.vault"), nameOf(object)];
  return vault && name.startsWith(`${vault}.`) ? `${vault}/${name.slice(vault.length + 1)}` : "";
};
// The names of its keys, those its Nereid stored first, as the API checks a Binding's (secrets_service.checked_keys): it gives no value.
const keysOf = (object) => [".status.keys", ".spec.keys"].map((path) => listOf(valueAt(object, path)).filter((each) => typeof each === "string" && each)).find((each) => each.length)?.sort() || [];
// Whether a Binding may take the secret's name, which is the folder its code reads (nereus.workload_bindings.FOLDER).
const foldable = (name) => matches(FOLDER, name.split("/").at(-1));
const secretAmong = (secrets, name) => listOf(secrets).find((each) => secretName(each) === name);

// What a Binding asks by name, a file or a variable of a key each: [[name, key]].
const pairsAt = (object, path) => {
  const asked = valueAt(object, path);
  return isObject(asked) ? Object.entries(asked).filter(([, key]) => typeof key === "string").sort(([one], [other]) => (one < other ? -1 : 1)) : [];
};
const variablesOf = (object) => pairsAt(object, ".spec.variables");

// The files a Binding's code reads, null when they are not known: the person may not list the secrets, or it is not there. One that asks
// for variables gives only the files its keys name.
export function filesOf(object, secrets) {
  const named = pairsAt(object, ".spec.keys");
  if (named.length || variablesOf(object).length) {
    return named.map(([file]) => file);
  }
  const secret = secretAmong(secrets, secretOf(object));
  return secret ? keysOf(secret) : null;
}

const pathOf = (folder, file) => `${ROOT}/${folder}/${file}`;

// What the code reads, a variable's name or a file's path, by the key; null when it is not known.
export function readsOf(object, secrets) {
  const files = filesOf(object, secrets);
  return files && [...files.map((file) => [file, pathOf(folderOf(object), file)]), ...variablesOf(object).map(([variable, key]) => [key, variable])].sort(([one], [other]) => (one < other ? -1 : one > other ? 1 : 0)).map(([, read]) => read);
}

// How much of each it reads: "1 file, 1 variable".
const countOf = (files, variables, words) => [files.length || !variables.length ? words.files(files.length) : "", variables.length ? words.variables(variables.length) : ""].filter(Boolean).join(", ");

// What a form chooses of a secret, a text for each key: the key alone, a file, or VARIABLE=key, as the CLI writes it. all: the keys the
// secret has, which a Binding that names none gives.
export function choicesOf(object, all) {
  const [named, variables] = [pairsAt(object, ".spec.keys"), variablesOf(object)];
  return named.length || variables.length ? [...new Set([...named.map(([, key]) => key), ...variables.map(([variable, key]) => `${variable}=${key}`)])] : all;
}
const keyIn = (choice) => choice.slice(choice.indexOf("=") + 1);
const variableIn = (choice) => choice.slice(0, Math.max(choice.indexOf("="), 0));

// What the form has no box for, which is the CLI's to change: a file of another name than its key, and a key given twice.
const beyond = (object) => {
  const [named, variables] = [pairsAt(object, ".spec.keys"), variablesOf(object)];
  const keys = [...named, ...variables].map(([, key]) => key);
  return named.some(([file, key]) => file !== key) || new Set(keys).size < keys.length;
};

// ---- A variable's name.

const isKept = (name) => KEPT.names.includes(name) || KEPT.prefixes.some((each) => name.startsWith(each));

// The name the form proposes for a key: the key when it is one already, else the secret's name before it.
export function proposed(folder, key) {
  const name = (/^[A-Z0-9_]+$/.test(key) ? key : `${folder}_${key}`.toUpperCase().replace(/[^A-Z0-9]+/g, "_")).slice(0, 127);
  return VARIABLE.test(name) && !isKept(name) ? name : `_${name}`;
}

// A name for each key, by the key. Two keys may read alike (a-b and a.b): the later one, in their order, gets a number. had: the names taken.
export function proposals(folder, keys, had = []) {
  const [names, taken] = [new Map(), new Set(had)];
  for (const key of keys) {
    const base = proposed(folder, key);
    let name = base;
    for (let turn = 2; taken.has(name); turn += 1) {
      name = `${base.slice(0, 127 - String(turn).length)}_${turn}`;
    }
    taken.add(name);
    names.set(key, name);
  }
  return names;
}

// Why the API would refuse a name, "" for one it takes. others: the names of the other keys; files: the files given beside them.
export function faultOf(name, others, files, lang) {
  const words = textsOf(lang);
  if (!VARIABLE.test(name)) {
    return words.noVariable;
  }
  // The Nereid keeps a variable's value under this name, beside the files (nereus.workload_bindings.checked_variables).
  const file = `variable.${name}`;
  return isKept(name) ? words.kept : others.includes(name) ? words.twice : files.includes(file) ? words.file(file) : "";
}

// The Binding that gives a Workload this variable there already, null for none in the list.
export const takenBy = (bindings, asked, name) => listOf(bindings).find((each) => given(each) && each.spec.workload === asked.workload && each.spec.environment === asked.environment && nameOf(each) !== objectName(asked)
  && !leaves(each) && variablesOf(each).some(([variable]) => variable === name)) || null;

const TAKEN = /^([^\s@]+)@(\S+) already reads (\S+) from the binding [^\s@]+@[^\s/]+\/([^\s:]+):/;
const NOT_ONE = /^'?([^\s']+)'? is (?:kept by the platform|not a variable's name)/;
// What the API's refusal says of one of these names: { variable, line }; null for a refusal of anything else.
export function refusedOf(answer, names, lang) {
  const message = String(answer.message || "");
  const [, workload, environment, variable, folder] = (answer.code === "VariableTaken" && TAKEN.exec(message)) || [];
  if (variable) {
    return names.includes(variable) ? { variable, line: textsOf(lang).taken(workload, variable, folder, environment) } : null;
  }
  const [, name] = (answer.code === "Invalid" && NOT_ONE.exec(message)) || [];
  return names.includes(name) ? { variable: name, line: sentenceOf(message, formWords(lang).refused) } : null;
}

// ---- Where it may be given.

// Why an Environment cannot be chosen, "" for one that can. One with a kubeconfig of its own is another cluster than the one Nereus runs
// in, the only one the API offers yet (nereus.workload_bindings.offered); its refusal says any other reason.
export function offOf(environment, lang) {
  const words = textsOf(lang);
  const phase = textAt(environment, ".status.phase");
  if (leaves(environment) || phase === "Expiring") {
    return words.going;
  }
  if (phase !== "Ready") {
    return !phase || phase === "Pending" || phase === "Provisioning" ? words.making : words.unready;
  }
  return valueAt(environment, ".status.kubernetes.secretRef") ? words.cannot : "";
}

// The Environments a Workload is delivered to, as choices. One the person may not list is not named, though a Delivery names it.
export function placesOf(workload, deliveries, environments, lang) {
  const at = new Set(listOf(deliveries).filter((each) => textAt(each, ".spec.workload") === workload && !leaves(each)).map((each) => textAt(each, ".spec.environment")));
  return listOf(environments).filter((each) => at.has(nameOf(each)) && matches(NAME, nameOf(each))).map((each) => {
    const off = offOf(each, lang);
    return { value: nameOf(each), title: nameOf(each), line: off || textsOf(lang).ready, off: Boolean(off) };
  }).sort((a, b) => a.title.localeCompare(b.title));
}

export function workloadChoices(workloads, deliveries, environments, lang) {
  const words = textsOf(lang);
  return listOf(workloads).filter((each) => matches(NAME, nameOf(each)) && !leaves(each)).map((each) => {
    const places = placesOf(nameOf(each), deliveries, environments, lang);
    return { value: nameOf(each), title: nameOf(each), line: places.length ? words.environments(places.length) : words.nowhere, open: places.some(({ off }) => !off) };
  }).sort((a, b) => a.title.localeCompare(b.title));
}

// One whose name is no folder's shows and is not offered: the API refuses it.
export function secretChoices(secrets, lang) {
  const words = textsOf(lang);
  return listOf(secrets).filter((each) => secretName(each) && !leaves(each)).map((each) => {
    const [name, off] = [secretName(each), !foldable(secretName(each))];
    return { value: name, title: name, line: off ? words.noFolder : words.keyCount(keysOf(each).length), off };
  }).sort((a, b) => a.title.localeCompare(b.title));
}

// ---- What is written. asked: { workload, environment, secret, name (the secret's when absent), all, keys, variables }, keys the ticked ones
// and variables those of them that have a name: [[key, name]].

const calledIn = ({ name, secret }) => name || secret.split("/").at(-1);
export const objectName = (asked) => `${asked.workload}.${asked.environment}.${calledIn(asked)}`;

// Every key ticked is the whole secret, so a key it gets later comes too. Once one is a variable, each file is asked for.
export function specOf(asked) {
  const { workload, environment, secret, all, keys, variables = [] } = asked;
  const files = keys.filter((key) => !variables.some(([each]) => each === key));
  const some = files.length && (variables.length || files.length < all.length) ? { keys: Object.fromEntries(files.map((key) => [key, key])) } : {};
  return { secret, workload, environment, name: calledIn(asked), ...some, ...(variables.length ? { variables: Object.fromEntries(variables.map(([key, name]) => [name, key])) } : {}) };
}

export function commandOf(asked) {
  const { workload, environment, secret } = asked;
  const { keys = {}, variables = {} } = secret ? specOf(asked) : {};
  const filled = (id, value, missing) => (value ? flag(id, value) : `--${id} ${missing}`);
  return ["nereus secrets binding create", secret ? shellWord(calledIn(asked)) : "<secret>", filled("workload", workload, "<workload>"), filled("environment", environment, "<environment>"), filled("secret", secret, "<vault>/<secret>"),
    ...Object.keys(keys).map((key) => flag("key", `${key}=${key}`)), ...Object.entries(variables).map(([name, key]) => flag("variable", `${name}=${key}`))].join(" ");
}

// The object as `apply --from-file` takes it.
export function fileWith(asked) {
  const [name, file] = [asked.workload && asked.environment && asked.secret ? objectName(asked) : "", asked.secret ? calledIn(asked) : "binding"];
  return { name: name || file, file: `${file}.yaml`, text: `${yamlLines({ apiVersion: "secrets.getnereus.dev/v1alpha1", kind: "SecretBinding", metadata: { name }, spec: specOf(asked) }, "", ["apiVersion", "kind", "metadata", "spec"]).join("\n")}\n` };
}

const sameChoices = (one, other) => (one && other ? sameIds(one, other) : one === other);
// Whether a Binding holds what was sent for it.
const holds = (object, spec) => secretOf(object) === spec.secret && !beyond(object) && sameChoices(choicesOf(object, null), choicesOf({ spec }, null));

// ---- The cards.

const QUESTIONS = [{ verb: "create", reef: "secrets", kinds: "bindings" }];
// One the person may not list is an answer, and says nothing.
const shown = (object, around) => around.has("secrets", "bindings") && around.state("secrets", "bindings") !== "refused";

const versionOf = (object, words) => {
  const version = textAt(object, ".status.version");
  return version ? words.version(version) : words.undelivered;
};

// A card of Bindings: { element, redraw(), end() }. of: { title, none, act, mine(binding), rowOf(binding, secrets, words), start(), can (whether there is anything to open) }.
// deps: { h, lang, items, state, may, served, row(each, { title, lines }) (one that opens the Binding), give(start, from) }
function cardOf({ h, lang, items, state, may, served, row, give: open }, { title, none, act, mine, rowOf, start, can = true }) {
  const words = textsOf(lang);
  const figure = h("span", "nk-card-count");
  const [list, line] = [h("div", "nk-list"), h("p", "nk-card-foot")];
  line.setAttribute("role", "status");
  const button = h("button", "nk-button", act);
  button.addEventListener("click", () => open(start(), button));
  const element = h("div", "nk-card reef-given", h("h3", "nk-card-title", h("span", "", title), figure), list, line, h("div", "reef-given-act", button));
  let drawn = "";
  const redraw = () => {
    const [all, stands] = [items("secrets", "bindings"), state("secrets", "bindings")];
    const mineNow = listOf(all).filter(mine).sort((a, b) => nameOf(a).localeCompare(nameOf(b)));
    button.parentElement.hidden = !can || !all || !served || may() !== "yes";
    figure.textContent = all ? String(mineNow.length) : "";
    const said = all ? (mineNow.length ? "" : none) : { failed: words.unread, slow: words.reading }[stands] || "";
    if (line.textContent !== said) {
      line.textContent = said;
    }
    if (said && !line.parentNode) {
      list.after(line);
    } else if (!said) {
      line.remove();
    }
    list.hidden = !mineNow.length;
    const rows = mineNow.map((each) => rowOf(each, items("secrets", "secrets"), words));
    const now = JSON.stringify([rows, mineNow]);
    if (now === drawn) {
      return;
    }
    drawn = now;
    const had = list.contains(list.ownerDocument.activeElement) ? list.ownerDocument.activeElement.dataset.id : null;
    list.replaceChildren(...rows.map((each, at) => row(mineNow[at], each)));
    [...list.children].find((each) => had && each.dataset.id === had)?.focus({ preventScroll: true });
  };
  redraw();
  return { element, redraw, end: () => {} };
}

const LISTS = ["secrets/bindings", "secrets/secrets"];
// What the two cards share: no button in the bar, and no card drawn from the object alone.
const aCard = { icon: "lock", verb: "create", offered: () => false, read: () => null, shows: shown, gives: "secrets/bindings", questions: () => QUESTIONS };

export const workloadSecrets = {
  ...aCard,
  id: "secrets",
  // What it reads of another Reef.
  lists: LISTS,
  card: (object, deps) => {
    const words = textsOf(deps.lang);
    return cardOf(deps, {
      title: words.secrets, none: words.noSecret, act: words.add, mine: (each) => given(each) && each.spec.workload === nameOf(object), start: () => ({ workload: nameOf(object) }),
      rowOf: (each, secrets) => {
        const files = filesOf(each, secrets);
        const restarted = deps.time(textAt(each, ".status.restartedAt"));
        return { title: folderOf(each), lines: [`${secretOf(each)} · ${each.spec.environment}`, [files && countOf(files, variablesOf(each), words), versionOf(each, words)].filter(Boolean).join(" · "), ...(restarted ? [words.lastRestart(restarted)] : [])] };
      },
    });
  },
};

export const usedBy = {
  ...aCard,
  id: "used-by",
  card: (object, deps) => {
    const words = textsOf(deps.lang);
    return cardOf(deps, {
      title: words.usedBy, none: words.nobody, act: words.giveOne, can: foldable(secretName(object)), mine: (each) => secretOf(each) === secretName(object), start: () => ({ secret: secretName(object), keys: keysOf(object) }),
      // One that gives it to a namespace uses it too, and is called by its own name.
      rowOf: (each) => ({ title: given(each) ? each.spec.workload : nameOf(each), lines: [[textAt(each, ".status.environment"), versionOf(each, words)].filter(Boolean).join(" · ")] }),
    });
  },
};

const readsIn = (h, reads) => h("ul", "reef-paths", ...reads.map((each) => h("li", "", h("code", "", each))));

// What a new value does: a file is replaced where it is, and a variable takes a restart, only when its own value changed (controllers/openbao/openbao.py, stamped).
const restartsIn = (files, variables, words) => (!variables ? words.replaces : files ? words.both : words.restarts);
export const footOf = (object, lang) => restartsIn(pairsAt(object, ".spec.keys").length || !variablesOf(object).length, variablesOf(object).length, textsOf(lang));

function readsCard(object, { h, lang, items }) {
  const words = textsOf(lang);
  const [figure, box] = [h("span", "nk-card-count"), h("div", "")];
  const element = h("div", "nk-card reef-given", h("h3", "nk-card-title", h("span", "", words.reads), figure), box, h("p", "nk-card-foot", footOf(object, lang)));
  let drawn = "";
  const redraw = () => {
    const reads = readsOf(object, items("secrets", "secrets"));
    if (JSON.stringify(reads) !== drawn) {
      drawn = JSON.stringify(reads);
      figure.textContent = reads ? String(reads.length) : "";
      box.replaceChildren(readsIn(h, reads || [pathOf(folderOf(object), "<key>")]));
    }
  };
  redraw();
  return { element, redraw, end: () => {} };
}

// ---- The form.

let ids = 0;
// The keys to tick: { element, get(), set(keys), say(error), focus() }.
function ticksIn(h, { label, none, keys, ticked, changed }) {
  ids += 1;
  const [title, group, error] = [h("span", "nk-field-label", label), h("div", "reef-form-picks reef-form-ticks"), h("span", "nk-field-error")];
  const element = h("div", "nk-field", title, group, error);
  title.id = `reef-ticks-${ids}`;
  error.id = `reef-ticks-${ids}-error`;
  error.hidden = true;
  group.setAttribute("role", "group");
  group.setAttribute("aria-labelledby", title.id);
  group.setAttribute("aria-describedby", error.id);
  let now = new Set(ticked);
  const say = (message) => {
    element.toggleAttribute("data-invalid", Boolean(message));
    error.textContent = message;
    error.hidden = !message;
  };
  const rows = keys.map((key) => {
    const row = h("button", "nk-pick-choose", h("span", "nk-pick-radio"), h("span", "nk-pick-text", h("span", "nk-pick-title", key)));
    row.dataset.value = key;
    row.setAttribute("role", "checkbox");
    row.addEventListener("click", () => {
      if (!now.delete(key)) {
        now.add(key);
      }
      say("");
      draw();
      changed();
    });
    return row;
  });
  const draw = () => rows.forEach((row) => row.setAttribute("aria-checked", String(now.has(row.dataset.value))));
  draw();
  group.append(...(rows.length ? rows.map((row) => h("div", "nk-pick", row)) : [h("p", "nk-field-help", none)]));
  return { element, get: () => keys.filter((key) => now.has(key)), set: (next) => { now = new Set(next); draw(); changed(); }, say, focus: () => rows[0]?.focus() };
}

// The names of the variables, closed until the person asks: { element, isOpen(), get() ([[key, name]], none while closed), draw(), start(choices),
// check(faultAt), at(key) (its box, null while it does not show) }. keys: all of the secret's, in their order; ticked(): those to name; typed(key, value): a box of the form; changed(): a name or the disclosure did; open: whether it is, whatever the choices.
// An emptied name leaves its key a file.
function variablesIn(h, { words, folder, keys, open, choices, ticked, typed, changed }) {
  const [names, restarts] = [h("div", "reef-variables-names"), h("p", "nk-field-help", words.restarts)];
  const element = h("details", "reef-variables", h("summary", "", words.only), restarts, names);
  const fields = new Map();
  let [had, offers] = [[], new Map()];
  // A file of a Binding that has variables stays one, so it opens with no name.
  const first = (key) => {
    const one = had.some(variableIn) ? had.find((each) => keyIn(each) === key) : undefined;
    return one === undefined ? offers.get(key) : variableIn(one);
  };
  const fieldOf = (key) => {
    if (!fields.has(key)) {
      const field = typed(key, first(key));
      // The kit cuts a label, and two long keys would read the same.
      field.element.querySelector(".nk-field-label").textContent = words.variableFor(key);
      field.element.addEventListener("input", changed);
      fields.set(key, field);
    }
    return fields.get(key);
  };
  const get = () => (element.open ? ticked().map((key) => [key, fieldOf(key).get().trim()]).filter(([, name]) => name) : []);
  const draw = () => names.replaceChildren(...(element.open ? ticked().map((key) => fieldOf(key).element) : []));
  const start = (now, opened = false) => {
    had = now;
    offers = proposals(folder, keys, had.map(variableIn).filter(Boolean));
    fields.clear();
    element.open = opened || had.some(variableIn);
    draw();
  };
  start(choices, open);
  element.addEventListener("toggle", () => {
    draw();
    changed();
  });
  // Says at each field what faultAt(name, others) answers; the first one with a fault.
  const check = (faultAt) => {
    const all = get();
    // With no name at all it still says what the section is for.
    restarts.textContent = restartsIn(ticked().length > all.length, all.length, { ...words, replaces: words.restarts });
    return ticked().map((key) => {
      const [, name] = all.find(([each]) => each === key) || [];
      const fault = name ? faultAt(name, all.filter(([each]) => each !== key).map(([, each]) => each)) : "";
      fieldOf(key).say(fault);
      return fault && fieldOf(key);
    }).find(Boolean) || null;
  };
  return { element, isOpen: () => element.open, get, draw, start, check, at: (key) => (element.open && ticked().includes(key) ? fieldOf(key) : null) };
}

// Opens the form over anchor. object: the Binding whose keys are changed, null for a new one. deps, from the screen:
//   start: { workload } or { secret, keys }, what stays fixed in a new one; {} for neither
//   list(path): { state: "read" | "failed" | "refused", items }; items(reef, plural), a list as the screen last read it
//   get(address), put(address, body): the API's answer (onboard.js asked)
//   unsure(): the write may have been taken: nobody answered, or the API failed
// It ends in the outcome that fills the sheet (NDS AF5): green says that the API took the Binding, never that it was delivered.
// Resolves { name, object, said }, name the id the screen gives it (<environment>/<name>), said what a message says in the place of the green; null when closed with nothing written.
async function make(anchor, { doc, kit, lang }, { object, start = {}, cli, list, items, get, put, unsure }) {
  const [words, own_, meanwhile] = [textsOf(lang), formWords(lang), meanwhileOf(lang)];
  const { h, pick, typed, locked } = boxes(doc, kit, own_, lang);
  // The first one that can be is chosen, so none is asked for with a star.
  const entry = (id, more = {}) => ({ id, label: { en: words[id] }, help: null, example: "", required: false, control: "pick", options: [], type: { type: "string", default: "" }, ...more });
  const { element: refusal, refuse, clear } = noticeIn(h);
  const [places, held, paths] = [h("div"), h("div"), h("div", "nk-field")];
  const pathsLabel = h("span", "nk-field-label", words.reads);

  // The lists of the form, each read once for every choice it makes, and again on the person's Try again.
  const reads = new Map();
  const read = (path) => {
    if (!reads.has(path)) {
      reads.set(path, list(path));
    }
    return reads.get(path);
  };
  const all = async (...from) => {
    const found = await Promise.all(from.map(read));
    const wrong = found.find(({ state }) => state !== "read");
    if (wrong) {
      from.forEach((path) => reads.delete(path));
    }
    return wrong ? { state: wrong.state } : { state: "read", lists: found.map((each) => each.items) };
  };
  const delivered = ["/v1/delivery/deliveries", "/v1/environment/environments"];

  let environment = null;
  const at = (workload) => {
    const box = pick(entry("environment", { empty: words.noPlace }), "", async () => {
      const { state, lists } = await all(...delivered);
      const options = state === "read" ? placesOf(workload, ...lists, lang) : [];
      if (!box.get()) {
        box.set(options.find(({ off }) => !off)?.value || "");
        tell();
      }
      return { state, options };
    }, () => tell());
    environment = box;
    places.replaceChildren(box.element);
  };

  const fixed = object ? object.spec : start;
  let [known, ticks, names, tooMany] = [[], null, null, false];
  // The names the API refused, each with its Workload and Environment: said until the next try.
  const refused = new Map();
  const spot = ({ workload: runs, environment: where }, name) => `${runs} ${where} ${name}`;
  // The faults that stop the press; checked with taken too, which only says it: the list may be old, and the API decides.
  const checkNames = (taken) => {
    const now = asked();
    const files = now.keys.filter((key) => !now.variables.some(([each]) => each === key));
    return names.check((name, others) => {
      const other = taken ? takenBy(items("secrets", "bindings"), now, name) : null;
      return faultOf(name, others, files, lang) || (taken && refused.get(spot(now, name))) || (other ? words.taken(now.workload, name, folderOf(other), now.environment) : "");
    });
  };
  const tell = () => {
    if (!names) {
      return;
    }
    const now = asked();
    paths.hidden = !now.keys.length;
    paths.replaceChildren(pathsLabel, readsIn(h, now.keys.map((key) => now.variables.find(([each]) => each === key)?.[1] || pathOf(calledIn(now), key))));
    checkNames(true);
    const over = now.variables.length > VARIABLES_MOST;
    if (over || tooMany) {
      ticks.say(over ? words.many(VARIABLES_MOST) : "");
    }
    tooMany = over;
  };
  const keysIn = (keys, choices = keys) => {
    known = keys;
    const open = Boolean(names?.isOpen());
    names = null;
    ticks = ticksIn(h, { label: words.keys, none: words.noKeys, keys, ticked: choices.map(keyIn), changed: () => { names?.draw(); tell(); } });
    names = variablesIn(h, { words, folder: calledIn(asked()), keys, open, choices, ticked: ticks.get, typed: (key, value) => typed({ id: `variable-${key}`, label: { en: "" }, control: "text", type: { type: "string" }, required: false }, value), changed: tell });
    held.replaceChildren(ticks.element, paths, names.element);
    tell();
  };
  const workload = fixed.workload ? null : pick(entry("workload"), "", async () => {
    const { state, lists } = await all("/v1/catalog/workloads", ...delivered);
    const options = state === "read" ? workloadChoices(...lists, lang) : [];
    if (!workload.get() && options.length) {
      workload.set((options.find(({ open }) => open) || options[0]).value);
      at(workload.get());
    }
    return { state, options };
  }, () => at(workload.get()));
  let secrets = [];
  const secret = fixed.secret ? null : pick(entry("secret"), "", async () => {
    const { state, lists } = await all(SECRETS);
    secrets = state === "read" ? lists[0] : [];
    const options = secretChoices(secrets, lang);
    const best = options.find(({ off }) => !off);
    if (!secret.get() && best) {
      secret.set(best.value);
      keysIn(keysOf(secretAmong(secrets, secret.get())));
    }
    return { state, options };
  }, () => keysIn(keysOf(secretAmong(secrets, secret.get()))));

  const asked = () => ({
    workload: fixed.workload || workload.get(), environment: object ? fixed.environment : environment ? environment.get() : "", secret: object ? secretOf(object) : fixed.secret || secret.get(),
    ...(object ? { name: folderOf(object) } : {}), all: known, keys: ticks ? ticks.get() : [], variables: names ? names.get() : [],
  });
  // What the form holds, as choicesOf gives a Binding's.
  const chosenIn = (now) => choicesOf({ spec: specOf(now) }, now.keys);
  const chosen = () => chosenIn(asked());
  const body = h("div", "reef-form", refusal, workload ? workload.element : locked("workload", words.workload, object ? `${fixed.workload} · ${fixed.environment}` : fixed.workload, object ? words.locked : ""),
    object ? null : places, secret ? secret.element : locked("secret", words.secret, asked().secret, ""), held);
  // A key that is no longer in the secret stays a choice while the Binding names it.
  let first = [];
  if (object) {
    const has = keysOf(secretAmong(items("secrets", "secrets"), secretOf(object)));
    first = choicesOf(object, has);
    keysIn([...new Set([...has, ...first.map(keyIn)])], first);
  } else {
    if (fixed.workload) {
      at(fixed.workload);
    }
    if (fixed.secret) {
      keysIn(fixed.keys);
    }
  }

  // Those there were as the form opened: one of them is never taken for the one this form sent.
  const before = new Set(listOf(items("secrets", "bindings")).map(nameOf));
  // The names whose write had no sure answer, and for an edit the choices each one sent.
  const lost = new Map();
  let [result, called] = [null, object ? titleOf(object) : words.fresh];
  const addressOf = (name, where) => `${BINDINGS}/${name}?environment=${where}`;
  const done = (name, found, said = null) => {
    const waits = said === null && isHeld(found);
    // As the screen's list tells it from the others (idOf).
    result = { name: `${name.split(".")[1]}/${name}`, object: found, said: waits ? words.waits(called) : said };
    return waits ? { held: true } : true;
  };
  // The Binding of a name now: { one }, null when there is none, or { red } when that is not known.
  const latest = async (name, where) => {
    const answer = await get(addressOf(name, where));
    const one = answer.ok ? own(answer.body, "object") : null;
    if (answer.ok ? nameOf(one) === name : answer.status === 404) {
      return { one };
    }
    const doubt = lost.has(name);
    return { red: redOf(answer, own_, lang, { known: !doubt, line: answer.status === 401 || answer.status === 403 ? "" : doubt ? own_.unknown : own_.unchecked, check: doubt ? check : null }) };
  };
  const sayAt = (box, line) => () => {
    box.say(line);
    box.focus();
  };

  // sent: what asked() gave before the write. The boxes stay open while it runs, so what they hold now may be another thing.
  const answered = (answer, name, sent) => {
    const where = sent.environment;
    if (answer.ok) {
      const found = own(answer.body, "object");
      return done(name, nameOf(found) === name ? found : null);
    }
    if (answer.code === "Held") {
      return () => refuse(words.waits(called));
    }
    if (answer.code === "AlreadyExists") {
      return () => refuse(words.exists(sent.workload, calledIn(sent), where));
    }
    if (environment && (answer.code === "NotOffered" || answer.code === "EnvironmentNotReady")) {
      return sayAt(environment, `${where}: ${answer.code === "NotOffered" ? words.cannot : words.unready}.`);
    }
    const wrong = refusedOf(answer, sent.variables.map(([, each]) => each), lang);
    if (wrong) {
      return () => {
        refused.set(spot(sent, wrong.variable), wrong.line);
        checkNames(true);
        const field = names.at(sent.variables.find(([, each]) => each === wrong.variable)[0]);
        if (!field) {
          refuse(wrong.line);
          return;
        }
        field.say(wrong.line);
        field.focus();
      };
    }
    if (!sure(answer)) {
      lost.set(name, [...(lost.get(name) || []), chosenIn(sent)]);
      unsure();
    }
    return redOf(answer, own_, lang, { known: !lost.has(name), check: lost.has(name) ? check : null });
  };

  // What became of a create with no sure answer: what to answer, or null when it is not there and may be sent.
  const landed = async (name, where, spec) => {
    const { one, red } = await latest(name, where);
    if (red || !one || before.has(name)) {
      return red || null;
    }
    return holds(one, spec) ? done(name, one) : () => refuse(own_.other(called));
  };
  const create = async () => {
    const now = asked();
    const [name, where, spec] = [objectName(now), now.environment, specOf(now)];
    called = titleOf({ spec });
    const there = lost.has(name) ? await landed(name, where, spec) : null;
    if (there) {
      return there;
    }
    const answer = await put(addressOf(name, where), { spec, mustNotExist: true, checked: true });
    // One of a try before that landed after it was looked for is still this form's.
    const late = answer.code === "AlreadyExists" && lost.has(name) ? await landed(name, where, spec) : null;
    return late || answered(answer, name, now);
  };

  // The Binding as it is now against what the form opened with: what to answer, or null when the form may be sent.
  const met = async () => {
    const name = nameOf(object);
    const { one, red } = await latest(name, fixed.environment);
    if (red) {
      return red;
    }
    if (!one || leaves(one) || valueAt(one, ".metadata.uid") !== valueAt(object, ".metadata.uid")) {
      return { why: own_.gone(called), next: "" };
    }
    // The form is about the keys of one secret, each a file of its own name or one variable.
    if (secretOf(one) !== secretOf(object) || beyond(one)) {
      return { why: own_.stale, next: "" };
    }
    const [mine, now] = [chosen(), choicesOf(one, known)];
    if (sameIds(now, mine)) {
      return done(name, one);
    }
    const how = metOf({ first, typed: mine, now, sent: lost.get(name) || [] }, sameIds);
    first = now;
    if (!how) {
      return null;
    }
    if (how === "theirs") {
      ticks.set(now.map(keyIn));
      names.start(now);
      tell();
    } else {
      sayNow(doc, ticks.element, meanwhile.nowIs(now.join(", ")));
    }
    return () => refuse(meanwhile.changed);
  };
  const edit = async () => {
    const there = await met();
    if (there) {
      return there;
    }
    const now = asked();
    return answered(await put(addressOf(nameOf(object), now.environment), { spec: specOf(now), mustNotExist: false, checked: true }), nameOf(object), now);
  };
  // Before the form is back from a red with no sure answer: what is there now.
  async function check() {
    const now = asked();
    const found = await (object ? met() : landed(objectName(now), now.environment, specOf(now)));
    return found === true || typeof found === "function" || found?.held ? found : () => refuse(found?.why || (object ? own_.notYet : own_.notMade(called)));
  }

  const save = () => {
    clear();
    refused.clear();
    [workload, environment, secret, ticks].forEach((box) => box?.say(""));
    const now = asked();
    const wrong = [[workload, now.workload, words.noWorkload], [environment, now.environment, words.noEnvironment], [secret, now.secret, words.noChoice], [ticks, now.keys.length, words.noKey], [ticks, now.variables.length <= VARIABLES_MOST, words.many(VARIABLES_MOST)]].filter(([box, value]) => box && !value);
    const misnamed = names ? checkNames(false) : null;
    if (wrong.length || misnamed) {
      wrong.forEach(([box, , line]) => box.say(line));
      (wrong[0]?.[0] || misnamed).focus();
      return false;
    }
    if (object && !lost.size && sameIds(chosen(), first)) {
      done(nameOf(object), object, words.same);
      return true;
    }
    return object ? edit() : create();
  };
  await kit.sheet(anchor, {
    title: object ? own_.edit(called) : fixed.workload ? words.addTo(fixed.workload) : fixed.secret ? words.giveIt(fixed.secret.split("/").at(-1)) : words.fresh,
    body, verb: object ? own_.save : own_.make, words: { ...cli, cancel: own_.cancel, close: own_.close },
    command: () => (object ? `nereus secrets binding apply --from-file ${shellWord(`${folderOf(object)}.yaml`)}` : commandOf(asked())), yaml: () => ({ ...fileWith(asked()), hint: own_.yamlHint }),
    save, feedback: () => own_.ends[object ? "save" : "create"](called),
  });
  return result;
}

export const give = {
  id: "give",
  icon: "edit",
  verb: "create",
  // It makes one from the shell's plus and changes an opened one, by make() in place of an ask.
  makes: true,
  // A Binding has no owner: the API asks for the right on the instance, wherever the bar is.
  owned: false,
  // It writes a kind by its Environment.
  placed: true,
  label: (lang) => textsOf(lang).edit,
  fresh: (lang) => textsOf(lang).fresh,
  called: titleOf,
  flags: flagsOf,
  // One the form would lose something of: the CLI changes it.
  unfit: (object) => !given(object) || beyond(object),
  read: () => null,
  // Edit, for a Binding whose secret the person may list.
  offered: (object, { items }) => given(object) && !beyond(object) && Boolean(secretAmong(items("secrets", "secrets"), secretOf(object))),
  questions: () => [{ ...QUESTIONS[0], verb: "apply" }],
  shows: given,
  // What the notice says while its Nereid has said nothing, "" for one that waits for something else than its Nereid.
  waiting(object, lang) {
    const ready = listOf(valueAt(object, ".status.conditions")).find((each) => own(each, "type") === "Ready");
    return given(object) && !isHeld(object) && !LASTS.includes(own(ready, "reason")) ? textsOf(lang).delivering : "";
  },
  // Its card of fields: other labels, a line after one, and those left out.
  fields: (object, { lang, items = () => null }) => {
    const words = textsOf(lang);
    const files = given(object) ? filesOf(object, items("secrets", "secrets")) : null;
    return { labels: { version: words.versionDelivered }, after: files ? { secret: { label: words.readAs, text: countOf(files, variablesOf(object), words) } } : {}, without: textAt(object, ".status.version") ? [] : ["version"] };
  },
  card: readsCard,
  // Whether its Nereid still has it to deliver: read again until it does not.
  waits(object) {
    const ready = listOf(valueAt(object, ".status.conditions")).find((each) => own(each, "type") === "Ready");
    return !isHeld(object) && (!ready || (valueAt(object, ".status.observedGeneration") !== undefined && valueAt(object, ".status.observedGeneration") !== valueAt(object, ".metadata.generation"))) && !LASTS.includes(own(ready, "reason"));
  },
  make,
};
