// The form of a Reef's kind (#3786, nds/patterns/reef-screen, ADR 0022): Create and Edit in the kit's sheet, drawn from the form the
// Reef's contract declares and the types GET /v1/screens gives from the CRD. reef-screen.js opens it.
//
// What it never does: write what is not on the form (an edit sends the spec the object has now, with the changed fields
// alone), write over a change made meanwhile without a word, or ask for a secret's value (createWith: command shows the
// command instead). A form with anything it does not know is not drawn: a form half understood could write a wrong object.
//
// A required list may be empty, and says so in the contract's word (none): a chip of its own, so "nobody" is never what an
// untouched box means. A choice that may be left out says it in the same word.
//
// A kind the API only changes (#4075, the Installation) has no Create, and its Edit sends the changed fields alone. Before a change
// that asks for the name, the API's dry run says whether it takes it and how it would write it, so no rule of a value is here.
//
// The first half is pure, so node runs it (test_reef_form.mjs). Every text through textContent.
import { textOf as meanwhileOf } from "./meanwhile.js";
import { linesOf } from "./text-diff.js";
import { nextOf, sure, whyOf } from "./onboard.js";
import { isHeld, isObject, listOf, matches, own, said, sentenceOf, textOf, valueAt } from "./reef-read.js";
import { shellWord } from "./teams.js";
import { yamlLines } from "./yaml.js";

const TEXT = {
  en: {
    create: (one) => `New ${one}`, edit: (name) => `Edit ${name}`, make: "Create", save: "Save", change: "Edit", cancel: "Cancel", close: "Close",
    name: "Name", nameHelp: "Lowercase letters, digits and '-'.", nameless: "Empty, the platform makes one.", taken: "This name is taken: choose another.", unusable: "This name cannot be used: choose another.", star: "required",
    locked: "It cannot change.", perLine: "One per line.", pairs: "One key=value per line.", yes: "Yes", no: "No", none: "None", mandate: "Mandate", owner: "Owner", placed: "The place chosen in the bar.", unplaced: "This place is gone, or you may not see it: cancel, and choose another in the bar.",
    wrong: { name: "A name takes lowercase letters, digits and '-'.", required: (label) => `${label} is required.`, integer: "It takes a whole number.", number: "It takes a number.", pair: "Each line is key=value.", twice: "Each key goes once.", long: (most, has) => `It takes ${most} characters at most, and has ${has}.` },
    reading: "Reading the list…", unread: "The list could not be read.", refusedList: "You may not see this list: ask an administrator.", empty: "There is none to choose yet.",
    retry: "Try again", find: (label) => `Filter ${label}`, noMatch: "None matches.", more: (n) => `And ${n} more: filter them.`, unlisted: "Not in the list", now: "The one it has now",
    looks: (nereid, first) => `Looked after by ${nereid}${first ? ", the default" : ""}`,
    leave: "Discard what you changed?", unsaved: "What you typed is not saved.", discard: "Discard", goOn: "Keep editing", changes: "What changes", unchanged: "Nothing yet.", moreLines: (many) => `And ${many} more lines.`, stale: "It changed meanwhile: copy your text, close this and edit it again.", tooLong: "The text is too long.", rebuilt: "Comments and what Nereus does not keep are not here.", unopened: (name) => `${name} was not opened.`, unreadText: "The API did not give its text.", later: "Try again in a moment.", gone: (name) => `${name} was deleted meanwhile.`, several: "More than one item has this name: ask an administrator.",
    unchecked: "The API could not check it: try again.", forbidden: "You may not do this: ask an administrator.", refused: "The API refused it.",
    kept: (labels) => `The API kept its own value of ${labels}.`, madeWith: (labels) => `The API created it with its own value of ${labels}.`,
    ask: (name) => `Change ${name}?`, typeName: (name) => `Type ${name} to confirm`,
    yamlHint: "The file the command takes.", yamlChanges: "What this form writes: the rest stays as it is.", yamlReplaces: "The file the command takes: it replaces one of the same name.", replaces: "This command replaces one of the same name.", copyRuns: "Run it in your terminal: the portal never asks for the value.",
    ends: {
      create: (name) => ({ saved: ["", name, " created"], failed: ["", name, " was not created"], unknown: ["", name, " may not have been created"] }),
      save: (name) => ({ saved: ["", name, " saved"], failed: ["", name, " was not saved"], unknown: ["", name, " may not have been saved"] }),
    },
    after: {
      check: "Check the list before you try again.", change: "What you typed is still in the form.", again: "What you typed is still in the form.", ask: "What you typed is still in the form.",
      signin: "What you typed is still in the form: copy it, then sign in again.",
    },
    unknown: "The list could not be read, so it is not known whether it was done.", notYet: "It is not saved yet.", notMade: (name) => `${name} does not exist yet.`,
    other: (name) => `${name} exists now with other values: close this and edit it.`, waits: (name) => `${name} waits for an approval: nothing changes before it is given.`,
  },
  // A contract's words come with no gender, so no sentence here agrees with one.
  "pt-BR": {
    create: (one) => `Criar ${one}`, edit: (name) => `Editar ${name}`, make: "Criar", save: "Salvar", change: "Editar", cancel: "Cancelar", close: "Fechar",
    name: "Nome", nameHelp: "Letras minúsculas, dígitos e '-'.", nameless: "Vazio, a plataforma cria um.", taken: "Este nome já existe: escolha outro.", unusable: "Este nome não pode ser usado: escolha outro.", star: "obrigatório",
    locked: "Este campo não muda.", perLine: "Um por linha.", pairs: "Um chave=valor por linha.", yes: "Sim", no: "Não", none: "Nada", mandate: "Mandate", owner: "Dono", placed: "O lugar escolhido na barra.", unplaced: "Este lugar não existe mais, ou você não pode vê-lo: cancele e escolha outro na barra.",
    wrong: { name: "Um nome leva letras minúsculas, dígitos e '-'.", required: (label) => `Falta preencher: ${label}.`, integer: "Este campo leva um número inteiro.", number: "Este campo leva um número.", pair: "Cada linha é chave=valor.", twice: "Cada chave aparece uma vez.", long: (most, has) => `Este campo leva até ${most} caracteres, e tem ${has}.` },
    reading: "Lendo a lista…", unread: "Não foi possível ler a lista.", refusedList: "Você não pode ver esta lista: peça a um administrador.", empty: "Ainda não há o que escolher.",
    retry: "Tentar de novo", find: (label) => `Filtrar ${label}`, noMatch: "Nada combina com o filtro.", more: (n) => `E mais ${n}: use o filtro.`, unlisted: "Fora da lista", now: "O valor de agora",
    looks: (nereid, first) => `Nereid ${nereid}${first ? ", a padrão" : ""}`,
    leave: "Descartar o que você mudou?", unsaved: "O que você digitou não foi salvo.", discard: "Descartar", goOn: "Continuar editando", changes: "O que muda", unchanged: "Nada ainda.", moreLines: (many) => `E mais ${many} linhas.`, stale: "Houve uma mudança nesse meio-tempo: copie o seu texto, feche e edite de novo.", tooLong: "O texto é longo demais.", rebuilt: "Comentários e o que o Nereus não guarda não estão aqui.", unopened: (name) => `Não foi possível abrir: ${name}.`, unreadText: "A API não deu o texto.", later: "Tente de novo daqui a pouco.", gone: (name) => `${name} não existe mais.`, several: "Há mais de um item com este nome: peça a um administrador.",
    unchecked: "A API não conseguiu verificar: tente de novo.", forbidden: "Você não pode fazer isto: peça a um administrador.", refused: "A API recusou.",
    kept: (labels) => `A API manteve o valor dela em ${labels}.`, madeWith: (labels) => `A API criou com o valor dela em ${labels}.`,
    ask: (name) => `Alterar ${name}?`, typeName: (name) => `Digite ${name} para confirmar`,
    yamlHint: "O arquivo que o comando recebe.", yamlChanges: "O que este formulário escreve: o resto fica como está.", yamlReplaces: "O arquivo que o comando recebe: ele substitui um item de mesmo nome.", replaces: "Este comando substitui um item de mesmo nome.", copyRuns: "Rode no seu terminal: o portal nunca pede o valor.",
    ends: {
      create: (name) => ({ saved: ["Item criado: ", name, ""], failed: ["Item não criado: ", name, ""], unknown: ["Item talvez não criado: ", name, ""] }),
      save: (name) => ({ saved: ["Item salvo: ", name, ""], failed: ["Item não salvo: ", name, ""], unknown: ["Item talvez não salvo: ", name, ""] }),
    },
    after: {
      check: "Confira a lista antes de tentar de novo.", change: "O que você digitou continua no formulário.", again: "O que você digitou continua no formulário.", ask: "O que você digitou continua no formulário.",
      signin: "O que você digitou continua no formulário: copie e entre de novo.",
    },
    unknown: "Não foi possível ler a lista, então não se sabe se foi feito.", notYet: "Ainda não foi salvo.", notMade: (name) => `${name} ainda não existe.`,
    other: (name) => `${name} já existe com outros valores: feche e edite o item.`, waits: (name) => `${name} espera uma aprovação: nada muda antes dela.`,
  },
};
export const formWords = (lang) => TEXT[lang] || TEXT.en;

// ---- The declaration.

// What a confirmation says: when the field changes, in its place when the box is emptied, and after either when there was a value.
const CONFIRMS = ["confirm", "cleared", "replaced"];
const ENTRY = ["field", "help", "example", "once", "from", ...CONFIRMS];
const DOCUMENT = ["field", "document", "help", "confirm"];
const MADE = ["create", "apply", "file", "command"];
const APPLIED = ["reef", "kind"];
const BUILT_IN = ["name", "owner", "mandate"];
const SCALARS = ["string", "integer", "number", "boolean", "int-or-string"];
const LISTED = /^[a-z][a-z0-9-]{0,62}\/[a-z][a-z0-9-]{0,62}$/;
const COMMAND = /^[a-z][a-z0-9-]*( [a-z][a-z0-9-]*){0,3}$/;
const KEY = /^[A-Za-z][A-Za-z0-9]{0,62}$/;
const HIDDEN = /namespaces?$/i;
const SECRET = /(password|passphrase|token|apikey|privatekey|secretkey|accesskey|secret|secretvalue|credential)s?$/i;
const API_VERSION = /^[a-z0-9.-]{1,253}\/v[a-z0-9]{1,20}$/;
// An object's name as Kubernetes takes one, so it is always one step of an address; what the kind asks beyond it, the API says.
const NAME = /^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?$/;
const OPTIONS_MOST = 100;
// What the chips hold when the person pressed the one that says "none of them": no option is an empty text.
const NONE = "";
// From this many, a list of choices has a filter.
const MANY = 8;

function listedOf(value) {
  const keys = (name) => (own(value, name) === undefined ? [] : Array.isArray(value[name]) && value[name].every((each) => matches(KEY, each) && !HIDDEN.test(each)) ? value[name] : null);
  const [parts, line] = [keys("value"), keys("line")];
  const known = isObject(value) && Object.keys(value).every((key) => ["list", "value", "line"].includes(key));
  return known && matches(LISTED, own(value, "list")) && !HIDDEN.test(value.list) && parts && line ? { list: value.list, value: parts, line } : null;
}

// How a field is asked: "pick" one, "ticks" of the Environments an object lists (#3743), "chips" that stay pressed, "lines" (one element a line) or "text"; null for what no box holds.
function controlOf(field, type, from, lists) {
  const values = field.options.length || type.enum.length;
  if (type.type === "array") {
    return !SCALARS.includes(type.items) ? null : lists ? "ticks" : values ? "chips" : "lines";
  }
  if (type.type === "object") {
    return SCALARS.includes(type.items) ? "lines" : null;
  }
  return !SCALARS.includes(type.type) ? null : field.to || from || values || type.type === "boolean" ? "pick" : "text";
}

function optionsOf(field, type) {
  const options = field.options.length ? field.options : type.enum.map((value) => ({ value: String(value), label: null, line: null }));
  const missing = type.type === "boolean" ? ["false", "true"].filter((value) => !options.some((each) => each.value === value)) : [];
  return [...missing.map((value) => ({ value, label: null, line: null })), ...options];
}

// One entry with its field and what the CRD says of it, null when anything of it is not known.
function entryOf(value, fields, joined) {
  const types = own(joined, "form");
  const texts = ["help", ...CONFIRMS].map((key) => (own(value, key) === undefined ? undefined : textOf(value[key])));
  const [id, once, example] = ["field", "once", "example"].map((key) => own(value, key));
  const from = own(value, "from") === undefined ? undefined : listedOf(value.from);
  if (!isObject(value) || Object.keys(value).some((key) => !ENTRY.includes(key)) || texts.includes(null) || from === null
    || !["undefined", "boolean"].includes(typeof once) || !["undefined", "string"].includes(typeof example)) {
    return null;
  }
  const [help = null, confirm = null, cleared = null, replaced = null] = texts;
  if (!confirm && (cleared || replaced)) {
    return null;
  }
  if (BUILT_IN.includes(id)) {
    return { id, help, example: example || "", builtIn: true };
  }
  const [field, given] = [fields.find((each) => each.id === id), own(types, id)];
  if (!field || !field.path.startsWith(".spec.") || !isObject(given) || (field.as === "reference" ? !field.to : [...field.path.split("."), id.replaceAll("-", "")].some((key) => SECRET.test(key)))) {
    return null;
  }
  const type = { type: given.type, items: given.items, enum: listOf(given.enum), default: given.default };
  const control = controlOf(field, type, from, field.to && field.path === own(joined, "environments"));
  return control ? { id, path: field.path, label: field.label, help, example: example || "", once: once === true, confirm, cleared, replaced, link: field.as === "link", from: from || null, to: field.to || null, type, control, required: given.required === true, options: optionsOf(field, type), none: control === "pick" || (control === "chips" && given.required === true) ? field.none || null : null } : null;
}

// The entry of a form that is one document, which the API reads whole (reef-document.js): null when anything of it is not known,
// something else is asked, or the API does not say it takes one.
function documentOf(given, joined) {
  const [value] = given;
  const [id, label] = ["field", "document"].map((key) => own(value, key));
  const texts = ["help", "confirm"].map((key) => (own(value, key) === undefined ? undefined : textOf(value[key])));
  const known = given.length === 1 && Object.keys(value).every((key) => DOCUMENT.includes(key)) && matches(KEY, id) && !HIDDEN.test(id) && !SECRET.test(id) && textOf(label) && !texts.includes(null);
  return known && own(own(own(joined, "form"), id), "type") === "document" ? { id, label: textOf(label), help: texts[0] || null, confirm: texts[1] || null, required: true } : null;
}

// Whether two entries write one place, one path the other's or under it, or an entry writes what the portal asks itself: one box
// would win over the other without a word.
function twiceAsked(entries, identified) {
  const paths = [".spec.owner", ".spec.mandate", ...(identified ? [".spec.name"] : []), ...entries.filter((each) => !each.builtIn).map((each) => each.path)];
  return paths.some((one, at) => paths.some((other, index) => index !== at && `${one}.`.startsWith(`${other}.`)));
}

// Whether an entry is a text of the spec's own, which an emptied box clears by an empty one.
const isText = (entry) => !entry.builtIn && !entry.once && entry.type.type === "string" && entry.path.split(".").length === 3;

// The form of a kind, from its declaration and what the API joins (GET /v1/screens): { create, edit, made, entries, flags,
// apiVersion, mandates, owned, applied, nameless, at }, and document for one that is a document. at: the entry that names the object a create is asked at (a Product), whose list says where the person may; null for a kind asked elsewhere. applied: whose `apply` takes the file, the "reef"'s or the "kind"'s own. changes: the command of an Edit of a kind the API only changes, "" for another. nameless: with no name given, the API makes one. owned: a person gives the owner, the bar's place; else the API writes it. create is "form", "command" (the + is the command to copy) or "" for none; null when it has neither.
export function formOf(value, { fields, joined, parts }) {
  const made = own(value, "createWith") === undefined ? "create" : value.createWith;
  const applied = own(value, "applyWith") === undefined ? "reef" : value.applyWith;
  const given = listOf(own(value, "form"));
  if (!MADE.includes(made) || !APPLIED.includes(applied)) {
    return null;
  }
  if (made === "command") {
    const flags = given.map((each) => ({ id: own(each, "field"), example: typeof own(each, "example") === "string" ? each.example : "" }));
    return flags.every(({ id }) => BUILT_IN.includes(id) || fields.some((each) => each.id === id)) ? { create: "command", edit: false, made, entries: [], flags: flags.filter(({ id }) => id !== "name"), apiVersion: "", mandates: [] } : null;
  }
  if (given.some((each) => own(each, "document") !== undefined)) {
    const [entry, of] = [documentOf(given, joined), own(joined, "createOf")];
    return !entry || parts.length || !matches(API_VERSION, own(joined, "apiVersion")) || (of !== undefined && !matches(LISTED, of)) ? null
      : { create: "form", edit: own(value, "fixed") === undefined, made, entries: [], flags: [], apiVersion: joined.apiVersion, mandates: [], owned: false, applied, nameless: false, changes: "", at: of ? { to: of } : null, document: entry };
  }
  const entries = given.map((each) => entryOf(each, fields, joined));
  const [apiVersion, mandates] = [own(joined, "apiVersion"), own(joined, "mandate") === true ? listOf(own(joined, "mandates")).filter((each) => typeof own(each, "name") === "string") : []];
  if (!entries.length || entries.includes(null) || new Set(entries.map((each) => each.id)).size !== entries.length || twiceAsked(entries, own(joined, "identified") === true) || parts.length || !matches(API_VERSION, apiVersion)) {
    return null;
  }
  const at = own(joined, "createAt") === undefined ? null : entries.find((each) => each.path === joined.createAt && each.to);
  if (at === undefined) {
    return null;
  }
  // The API says that it only changes the kind, and the contract with what command: one without the other is a form half understood.
  const only = own(joined, "changes") === true;
  const change = own(value, "changeWith");
  if (only ? !matches(COMMAND, change) || !entries.every(isText) : change !== undefined) {
    return null;
  }
  const edits = own(value, "fixed") === undefined && entries.some((each) => !each.builtIn && !each.once);
  return { create: only ? "" : "form", edit: edits, changes: only ? change : "", made, entries, flags: [], apiVersion, mandates, owned: entries.some((each) => each.id === "owner"), applied, nameless: own(joined, "nameless") === true, at };
}

// ---- What a box holds, and the spec it makes. A box holds a text (a choice's value, an element a line), chips a list of them.

const scalar = (value) => ["string", "number", "boolean"].includes(typeof value);
const sameText = (one, other) => JSON.stringify(one) === JSON.stringify(other);

// Whether two values of a spec are the same, whatever the order of their keys.
export function same(one, other) {
  if (Array.isArray(one) || Array.isArray(other)) {
    return Array.isArray(one) && Array.isArray(other) && one.length === other.length && one.every((each, at) => same(each, other[at]));
  }
  if (isObject(one) && isObject(other)) {
    const keys = Object.keys(one);
    return keys.length === Object.keys(other).length && keys.every((key) => Object.hasOwn(other, key) && same(one[key], other[key]));
  }
  return one === other;
}

// What the box of an entry shows of a spec, null when it cannot hold what is there: the field is then left as it is.
export function boxOf(entry, spec) {
  const value = valueAt({ spec }, entry.path);
  const { control, type } = entry;
  if (value === undefined || value === null) {
    return control === "chips" || control === "ticks" ? [] : control !== "pick" ? "" : type.default !== undefined ? String(type.default) : type.type === "boolean" ? "false" : "";
  }
  if (control === "ticks") {
    return Array.isArray(value) && value.every((each) => typeof each === "string") ? [...value] : null;
  }
  if (control === "chips") {
    return !Array.isArray(value) || !value.every(scalar) ? null : !value.length && entry.none ? [NONE] : value.map(String);
  }
  if (control === "lines") {
    const lines = type.type === "array" ? Array.isArray(value) && value.every(scalar) && value.map(String)
      : isObject(value) && Object.entries(value).every(([key, each]) => scalar(each) && !key.includes("=")) && Object.entries(value).map(([key, each]) => `${key}=${each}`);
    return lines && lines.every((each) => each && each === each.trim() && !each.includes("\n")) ? lines.join("\n") : null;
  }
  // A page of text, asked by a screen's own piece (room-latest.js): with its lines, as the box writes their ends.
  if (control === "page") {
    return typeof value === "string" ? value.replaceAll("\r\n", "\n") : null;
  }
  return scalar(value) && !String(value).includes("\n") ? String(value) : null;
}

// How many lines of a comparison are drawn, whatever was pasted.
const LINES_MOST = 500;

// How many characters a text has, as the API counts them.
const lengthOf = (text) => [...text].length;

function cast(type, text) {
  if (type === "integer" || type === "number") {
    const number = Number(text);
    return (type === "integer" ? /^-?\d+$/.test(text) && Number.isSafeInteger(number) : /^[-+.\deE]+$/.test(text) && Number.isFinite(number)) ? { value: number } : { error: type };
  }
  return { value: type === "boolean" ? text === "true" : type === "int-or-string" && /^\d{1,15}$/.test(text) ? Number(text) : text };
}

// { value }, undefined for an empty box, or { error }, a key of the words' wrong.
export function valueIn(entry, box) {
  const { control, type } = entry;
  if (control === "ticks") {
    // None is said, not left out: what is there would else be taken for kept.
    return entry.required && !box.length ? { value: undefined } : { value: box };
  }
  if (control === "page") {
    // Emptied, it is sent empty: left out, the API would keep the one it has.
    const text = box.trimEnd();
    return lengthOf(text) > entry.most ? { error: "long" } : { value: text };
  }
  if (control !== "chips" && control !== "lines") {
    const text = box.trim();
    return text ? cast(type.type, text) : { value: undefined };
  }
  if (control === "chips" && box.includes(NONE)) {
    return { value: [] };
  }
  const lines = control === "chips" ? box : box.split("\n").map((each) => each.trim()).filter(Boolean);
  if (!lines.length) {
    return { value: undefined };
  }
  if (type.type === "array") {
    const found = lines.map((each) => cast(type.items, each));
    return found.find((each) => each.error) || { value: found.map((each) => each.value) };
  }
  const pairs = lines.map((each) => [each.slice(0, each.indexOf("=")).trim(), each.includes("=") ? cast(type.items, each.slice(each.indexOf("=") + 1).trim()) : { error: "pair" }]);
  const wrong = pairs.find(([key, each]) => each.error || !key);
  if (wrong) {
    return { error: wrong[1].error || "pair" };
  }
  return new Set(pairs.map(([key]) => key)).size < pairs.length ? { error: "twice" } : { value: Object.fromEntries(pairs.map(([key, each]) => [key, each.value])) };
}

// Writes a value at a path of a spec, or takes it away, with what it leaves empty over it.
function put(spec, path, value) {
  const keys = path.split(".").slice(2);
  const over = [spec];
  for (const key of keys.slice(0, -1)) {
    const at = over.at(-1);
    if (!isObject(own(at, key))) {
      if (value === undefined) {
        return;
      }
      at[key] = {};
    }
    over.push(at[key]);
  }
  if (value !== undefined) {
    over.at(-1)[keys.at(-1)] = value;
    return;
  }
  delete over.at(-1)[keys.at(-1)];
  for (let depth = over.length - 1; depth > 0 && !Object.keys(over[depth]).length; depth -= 1) {
    delete over[depth - 1][keys[depth - 1]];
  }
}

// The spec a form makes: base with the changed boxes alone. asked: [{ entry, first, now }], first what the box held when it
// opened. { spec, changed: [entry], errors: [{ id, error }] }; a box with an error changes nothing.
export function made(base, asked) {
  const spec = structuredClone(base);
  const [changed, errors] = [[], []];
  for (const { entry, first, now } of asked) {
    const { value, error } = valueIn(entry, now);
    // A page is compared as it is sent, with no blank at its end.
    const had = entry.control === "page" ? (boxOf(entry, base) ?? "").trimEnd() : valueAt({ spec: base }, entry.path);
    if (error || (value === undefined && entry.required)) {
      errors.push({ id: entry.id, error: error || "required" });
    } else if (!sameText(first, now) || (entry.required && had === undefined)) {
      put(spec, entry.path, value);
      if (!same(value, had)) {
        changed.push(entry);
      }
    }
  }
  return { spec, changed, errors };
}

// The boxes ticked, when the list changed under the form: what is there now, with what the person ticked and without what they
// took away, so nothing that somebody else took away comes back with another's tick (#3743).
export const metTicks = (first, typed, held) => [...new Set([...held, ...typed.filter((each) => !first.includes(each))])].filter((each) => typed.includes(each) || !first.includes(each)).sort();

// What a change sends to an API that takes the changed fields alone: an emptied one as the empty text that clears it.
export const changesIn = ({ spec, changed }) => Object.fromEntries(changed.map(({ path }) => [path.split(".")[2], valueAt({ spec }, path) ?? ""]));

// What made() gave with each changed value as the API would write it, given the spec of its dry run: a value it writes as the one of
// base is no change.
export function asGiven({ spec, changed }, given, base) {
  const [next, value] = [structuredClone(spec), ({ path }) => valueAt({ spec: given }, path)];
  changed.forEach((entry) => put(next, entry.path, value(entry)));
  return { spec: next, changed: changed.filter((entry) => !same(value(entry), valueAt({ spec: base }, entry.path))), errors: [] };
}

// The changed entries of what made() gave whose value an object does not hold; an emptied one holds the default of its type.
export function keptIn(object, { spec, changed }) {
  return changed.filter(({ path, type }) => {
    const [wanted, has] = [valueAt({ spec }, path), valueAt(object, path)];
    return !same(wanted, has) && !(wanted === undefined && type.default !== undefined && same(has, type.default));
  });
}

// ---- The command and the file.

export const flag = (id, text) => (text.startsWith("-") ? `--${id}=${shellWord(text)}` : `--${id} ${shellWord(text)}`);

function flagsOf(entry, spec) {
  const value = valueAt({ spec }, entry.path);
  if (value === undefined) {
    return entry.required ? [`--${entry.id} <${entry.id}>`] : [];
  }
  if (entry.none && Array.isArray(value) && !value.length) {
    return [`--${entry.id} none`];
  }
  if (typeof value === "boolean") {
    return value ? [`--${entry.id}`] : entry.type.default === true ? [`--no-${entry.id}`] : [];
  }
  return (Array.isArray(value) ? value.map(String) : isObject(value) ? Object.entries(value).map(([key, each]) => `${key}=${each}`) : [String(value)]).map((each) => flag(entry.id, each));
}

// What the confirmation of a changed field says: had and now, its value before and after as a person reads it, null for none.
export function confirmLines({ confirm, cleared, replaced, link }, had, now, lang) {
  const host = (value) => value.replace(/^https?:\/\//, "");
  // Two addresses of one host differ in what the host leaves out, so they are said whole.
  const short = link && !(had !== null && now !== null && host(had) === host(now));
  const read = (value) => (short ? host(value) : value);
  const fill = (text, key, value) => said(text, lang).replaceAll(`{${key}}`, () => read(value ?? ""));
  return [now === null && cleared ? said(cleared, lang) : fill(confirm, "new", now), ...(had !== null && replaced ? [fill(replaced, "old", had)] : [])];
}

const fileOf = (kind, name) => `${name || kind.command.split(" ").at(-1)}.yaml`;

// The command that does the same as the form. An edit is by the file, which holds what is not on the form too, but for a kind the API
// only changes: every field of the form, an empty one too, which clears it. owner: a new
// one's, as --owner takes it.
export function commandWith(reef, kind, { name = "", spec = {}, entries = [], edit = false, owner = "" }) {
  const { made: verb, flags } = kind.form;
  if (verb === "command") {
    return ["nereus", kind.command, "create <name>", ...flags.map(({ id, example }) => (example ? flag(id, example) : `--${id} <${id}>`))].join(" ");
  }
  if (edit && kind.form.changes) {
    return ["nereus", kind.form.changes, ...entries.map((entry) => flag(entry.id, String(valueAt({ spec }, entry.path) ?? "")))].join(" ");
  }
  if (edit || verb === "file") {
    return `nereus ${kind.form.applied === "kind" ? kind.command : reef.name} apply --from-file ${shellWord(fileOf(kind, name))}`;
  }
  return ["nereus", kind.command, verb, ...(name ? [shellWord(name)] : kind.form.nameless ? [] : ["<name>"]), ...(owner ? [flag("owner", owner)] : []), ...entries.flatMap((entry) => flagsOf(entry, spec))].join(" ");
}

// Whether the command a new one shows writes over one of the same name, which the form itself refuses: it is said beside it.
export const replaces = (kind, edit = false) => !edit && ["apply", "file"].includes(kind.form.made);

// The object the form writes, as the file `apply --from-file` takes: its name and its spec, nothing the cluster keeps. Of a kind
// whose name is an id, the NAME is the file's name, once, and the id is not in it (messaging_kinds.as_file). Of one the API only
// changes, no command takes a file: it is what the form writes, and nothing the API writes after it.
export const fileWith = (kind, name, spec) => ({
  name: name || kind.name, file: fileOf(kind, name),
  text: `${yamlLines({ apiVersion: kind.form.apiVersion, kind: kind.name, metadata: { name: name || (kind.form.nameless ? "<name>" : "") }, spec: Object.fromEntries(Object.entries(spec).filter(([key]) => (kind.form.changes ? kind.form.entries.some(({ path }) => path === `.spec.${key}`) : !kind.identified || key !== "name"))) }, "", ["apiVersion", "kind", "metadata", "spec"]).join("\n")}\n`,
});

// ---- A refusal.

// The field a refusal names, by the flag the API's line starts with or the path the cluster gives: { id, text }, the line
// with the field's own word in the flag's place, or whole beside words of another language, since the API speaks English; null when
// it names none of the form.
export function blamed(message, entries, lang) {
  const line = message || "";
  if (/^'[^']*' is not a valid [\w -]*name\b/.test(line)) {
    return { id: "name", text: line };
  }
  const [head, dashes, id, end] = /^(--)?([a-z][a-z0-9-]*)(:| takes\b)/.exec(line) || [];
  const entry = entries.find((each) => each.id === id);
  if (entry && (dashes || end === " takes")) {
    const rest = line.slice(head.length);
    return { id, text: end !== ":" && lang !== "en" ? line : end === ":" ? rest.trim().replace(/^./, (first) => first.toUpperCase()) : `${said(entry.label, lang)} takes${rest}` };
  }
  const path = (/(?:^|[\s"'(])spec((?:\.[A-Za-z][A-Za-z0-9]*)+)/.exec(line) || [])[1];
  const at = path && entries.find((each) => `.spec${path}` === each.path || `.spec${path}`.startsWith(`${each.path}.`));
  return at ? { id: at.id, text: line } : null;
}

// ---- The choices.

// The choice of none, in the field's own word for it (a Target with no Environment: "This cluster"), else in the form's.
export const leftOut = (entry, words, lang) => ({ value: "", title: entry.none ? said(entry.none, lang) : words.none, line: "" });

// What a list of the API that is no kind of a screen offers: [{ value, title, line }], a value once. An item with no value of its
// own offers nothing, nor one with a slash inside a part of several: two items would then give one value.
export function listedIn(items, { value, line }) {
  const text = (item, key) => (["string", "number"].includes(typeof own(item, key)) ? String(item[key]) : "");
  const found = new Map();
  for (const item of items) {
    const parts = value.length ? value.map((key) => text(item, key)) : [text(item, "name") || text(own(item, "metadata"), "name") || (typeof item === "string" ? item : "")];
    const whole = parts.every((each) => each.trim() && (parts.length === 1 || !each.includes("/"))) ? parts.join("/") : "";
    if (whole && !found.has(whole)) {
      found.set(whole, { value: whole, title: whole, line: line.map((key) => text(item, key)).filter(Boolean).join(" · ") });
    }
  }
  return [...found.values()];
}

// ---- The sheet.

// How many choices were drawn, for the ids of their words.
let count = 0;

// The boxes of the form: each { element, get(), set(value), say(error), focus() }.
export function boxes(doc, kit, words, lang) {
  const h = (tag, className = "", ...inside) => {
    const node = doc.createElement(tag);
    node.className = className;
    node.append(...inside.filter((each) => each !== null));
    if (tag === "button") {
      node.type = "button";
    }
    return node;
  };
  const marks = (element, node) => (message) => {
    const error = element.querySelector(".nk-field-error");
    element.toggleAttribute("data-invalid", Boolean(message));
    if (node.getAttribute("role") !== "group") {
      node.setAttribute("aria-invalid", String(Boolean(message)));
    }
    error.textContent = message;
    error.hidden = !message;
  };

  // A page beside what changes in it, against(text) being what it is compared with: the text as it was read, line by line and as text.
  const compared = (entry, box, value) => {
    const [said_, lines] = [h("p", "reef-form-diff-said"), h("div", "reef-form-diff-lines")];
    const title = h("h3", "nk-field-label", words.changes);
    count += 1;
    title.id = `reef-form-diff-${count}`;
    said_.setAttribute("role", "status");
    // It scrolls by itself, so the keyboard reaches it.
    Object.assign(lines, { tabIndex: 0 });
    lines.setAttribute("role", "region");
    lines.setAttribute("aria-labelledby", title.id);
    let from = value;
    const draw = () => {
      const [before, after] = [from.trimEnd(), box.get().trimEnd()];
      const all = before === after ? [] : linesOf(before, after);
      said_.textContent = before === after ? words.unchanged : after ? "" : said(entry.emptied, lang);
      said_.hidden = !said_.textContent;
      lines.hidden = !all.length;
      lines.replaceChildren(...all.slice(0, LINES_MOST).map(({ is, text }) => h({ same: "p", out: "del", in: "ins" }[is], "", { same: "", out: "− ", in: "+ " }[is] + text)),
        ...(all.length > LINES_MOST ? [h("p", "", words.moreLines(all.length - LINES_MOST))] : []));
    };
    box.element.addEventListener("input", draw);
    draw();
    return {
      element: h("div", "reef-form-compare", box.element, h("div", "reef-form-diff", title, said_, lines)),
      set: (next) => { box.set(next); draw(); },
      against: (text) => { from = text; draw(); },
    };
  };

  const typed = (entry, value) => {
    const lines = ["lines", "page"].includes(entry.control);
    const help = entry.help ? said(entry.help, lang) : lines ? words[entry.type.type === "object" ? "pairs" : "perLine"] : "";
    const element = kit.field(doc, { name: entry.id, label: said(entry.label, lang), required: entry.required, help, placeholder: entry.example || (entry.type.default === undefined ? "" : String(entry.type.default)) });
    let input = element.querySelector("input");
    if (lines) {
      const area = h("textarea", "nk-field-input");
      Object.assign(area, { name: input.name, rows: entry.rows || 3, required: input.required, placeholder: input.placeholder });
      area.setAttribute("aria-describedby", input.getAttribute("aria-describedby"));
      input.replaceWith(area);
      input = area;
    }
    Object.assign(input, { value, autocomplete: "off", spellcheck: false });
    input.setAttribute("autocapitalize", "none");
    if (["integer", "number"].includes(entry.type.type)) {
      input.inputMode = "decimal";
    }
    const say = marks(element, input);
    input.addEventListener("input", () => say(""));
    const box = { element, get: () => input.value, set: (next) => { input.value = next; }, say, focus: () => input.focus() };
    if (entry.control !== "page") {
      return box;
    }
    element.classList.add("reef-form-document");
    // The sheet gives it the focus: a long text stays at its top.
    input.addEventListener("focus", () => { input.setSelectionRange(0, 0); input.scrollTop = 0; }, { once: true });
    return { ...box, ...compared(entry, box, value) };
  };

  // The frame of a choice: its label, what is chosen from, its help and its error.
  const frame = (entry, role) => {
    count += 1;
    const id = `reef-form-${count}`;
    const [label, group, error] = [h("span", "nk-field-label", said(entry.label, lang)), h("div"), h("span", "nk-field-error")];
    const help = entry.help ? h("span", "nk-field-help", said(entry.help, lang)) : null;
    const element = h("div", "nk-field", label, group, help, error);
    element.toggleAttribute("data-required", entry.required);
    label.id = `${id}-label`;
    error.id = `${id}-error`;
    error.hidden = true;
    group.setAttribute("role", role);
    group.setAttribute("aria-labelledby", label.id);
    if (help) {
      help.id = `${id}-help`;
    }
    group.setAttribute("aria-describedby", [help && help.id, error.id].filter(Boolean).join(" "));
    if (role === "radiogroup" && entry.required) {
      group.setAttribute("aria-required", "true");
    }
    return { element, group, say: marks(element, group) };
  };

  const chips = (entry, value) => {
    const { element, group, say } = frame(entry, "group");
    group.className = "nk-chips reef-form-chips";
    let now = value;
    const draw = () => {
      const known = [...entry.options.map((each) => ({ value: each.value, title: each.label ? said(each.label, lang) : each.value })), ...(entry.none ? [{ value: NONE, title: said(entry.none, lang) }] : [])];
      const others = now.filter((each) => !known.some((one) => one.value === each)).map((each) => ({ value: each, title: each }));
      const at = [...group.children].indexOf(doc.activeElement);
      group.replaceChildren(...[...known, ...others].map((option) => {
        const chip = h("button", "nk-chip", option.title);
        chip.dataset.value = option.value;
        chip.setAttribute("aria-pressed", String(now.includes(option.value)));
        chip.addEventListener("click", () => {
          // "None of them" and the others put each other out.
          now = now.includes(option.value) ? now.filter((each) => each !== option.value) : [...now.filter((each) => (each === NONE) === (option.value === NONE)), option.value];
          [...group.children].forEach((each) => each.setAttribute("aria-pressed", String(now.includes(each.dataset.value))));
          say("");
        });
        return chip;
      }));
      group.children[at]?.focus();
    };
    draw();
    return { element, get: () => now, set: (next) => { now = next; draw(); }, say, focus: () => group.querySelector("button")?.focus() };
  };

  // One of several, exactly, or with many any of them, ticked, whose value is their list in order: a value of the contract, or one of a list of the API, which may still be on its way, not be read or be
  // refused; each is said, and the value the object has stays chosen. load() reads the list, null when there is none to read;
  // chosen() hears of each choice of the person's. An option with `off` shows, its line saying why, and cannot be chosen; entry.empty
  // is what a list with nothing in it says.
  const pick = (entry, value, load, chosen = () => {}, many = false) => {
    const { element, group, say } = frame(entry, many ? "group" : "radiogroup");
    group.className = many ? "reef-form-picks reef-form-ticks" : "reef-form-picks";
    const role = many ? "checkbox" : "radio";
    const holds = (held, one) => (many ? held.includes(one) : held === one);
    const status = h("div", "reef-form-status");
    status.setAttribute("role", "status");
    const find = h("input", "nk-field-input reef-form-find");
    Object.assign(find, { type: "search", autocomplete: "off", spellcheck: false, placeholder: words.find(said(entry.label, lang)), hidden: true });
    find.setAttribute("aria-label", find.placeholder);
    group.before(find);
    group.after(status);
    const fixed = entry.options.map((each) => ({ value: each.value, title: each.label ? said(each.label, lang) : entry.type.type === "boolean" ? words[each.value === "true" ? "yes" : "no"] : each.value, line: each.line ? (typeof each.line === "string" ? each.line : said(each.line, lang)) : "" }));
    let [now, state, listed] = [value, load ? "reading" : "read", load ? [] : fixed];
    const first = value;
    const options = () => {
      const none = many || entry.required || entry.type.default !== undefined || (!load && entry.type.type === "boolean") ? [] : [leftOut(entry, words, lang)];
      // The value the object has stays a choice, listed or not.
      const lost = [...new Set([now, first].flat())].filter((each) => each && !listed.some((one) => one.value === each)).map((each) => ({ value: each, title: each, line: state === "read" ? words.unlisted : words.now }));
      return [...none, ...lost, ...listed];
    };
    const draw = () => {
      const all = options();
      find.hidden = all.length <= MANY;
      const query = find.hidden ? "" : find.value.trim().toLowerCase();
      const found = all.filter((each) => `${each.title} ${each.line}`.toLowerCase().includes(query));
      // The one chosen and the one the object has are drawn from beyond the most too: with none checked, an arrow would change it unseen.
      const far = found.slice(OPTIONS_MOST).filter((each) => [now, first].some((held) => holds(held, each.value)));
      const shown = [...far, ...found.slice(0, OPTIONS_MOST)];
      const had = group.contains(doc.activeElement) ? doc.activeElement.dataset.value : null;
      const stop = (shown.find((each) => each.value === now) || shown.find((each) => !each.off) || shown[0])?.value;
      group.replaceChildren(...shown.map((option) => {
        const row = h("button", "nk-pick-choose", h("span", "nk-pick-radio"), h("span", "nk-pick-text", h("span", "nk-pick-title", option.title), option.line ? h("span", "nk-pick-line", option.line) : null));
        row.dataset.value = option.value;
        row.setAttribute("role", role);
        row.setAttribute("aria-checked", String(holds(now, option.value)));
        row.tabIndex = many || option.value === stop ? 0 : -1;
        if (option.off) {
          row.setAttribute("aria-disabled", "true");
        } else {
          row.addEventListener("click", () => choose(option.value));
        }
        return h("div", "nk-pick", row);
      }));
      group.hidden = !shown.length;
      if (had !== null) {
        rowOf(had)?.focus();
      }
      const line = { reading: words.reading, failed: words.unread, refused: words.refusedList }[state] || (!listed.length ? entry.empty || words.empty : !found.length ? words.noMatch : found.length > shown.length ? words.more(found.length - shown.length) : "");
      const again = state === "failed" ? h("button", "nk-button", words.retry) : null;
      again?.addEventListener("click", () => read());
      status.replaceChildren(...(line ? [h("span", "", line)] : []), ...(again ? [again] : []));
      status.hidden = !line;
    };
    const rowOf = (of) => [...group.querySelectorAll(`[role=${role}]`)].find((each) => each.dataset.value === of);
    const choose = (next) => {
      now = !many ? next : now.includes(next) ? now.filter((each) => each !== next) : [...now, next].sort();
      say("");
      draw();
      rowOf(next)?.focus();
      chosen();
    };
    const read = async () => {
      state = "reading";
      const waited = status.contains(doc.activeElement);
      draw();
      ({ state, options: listed } = await load());
      draw();
      if (waited && element.isConnected && (!doc.activeElement || doc.activeElement === doc.body)) {
        (group.querySelector('[tabindex="0"]') || status.querySelector("button"))?.focus();
      }
    };
    find.addEventListener("input", draw);
    group.addEventListener("keydown", (event) => {
      const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[event.key];
      const rows = [...group.querySelectorAll("[role=radio]")];
      const at = rows.indexOf(doc.activeElement);
      if (step && at >= 0 && !many) {
        event.preventDefault();
        const next = rows.map((_, turn) => rows[(at + step * (turn + 1) + rows.length * 2) % rows.length]).find((each) => each.getAttribute("aria-disabled") !== "true");
        if (next) {
          choose(next.dataset.value);
        }
      }
    });
    if (load) {
      read();
    } else {
      draw();
    }
    return { element, get: () => now, set: (next) => { now = next; draw(); }, say, focus: () => (group.querySelector('[tabindex="0"]') || status.querySelector("button"))?.focus() };
  };

  const locked = (id, label, value, help = words.locked) => kit.field(doc, { name: id, label, value, readonly: true, help });
  // A value the form writes and nobody chooses: seen, and a refusal of it is said there.
  const told = (entry, value, help) => {
    const element = locked(entry.id, said(entry.label, lang), value, help);
    const input = element.querySelector("input");
    return { element, get: () => value, set: () => {}, say: marks(element, input), focus: () => input.focus() };
  };
  return { h, typed, chips, pick, locked, told };
}

// The line over a form's boxes that says why nothing was written: { element, refuse(line), clear() }; refuse answers false, as save() does.
export function noticeIn(h) {
  const element = h("p", "nk-notice reef-form-refusal");
  element.dataset.tone = "error";
  element.setAttribute("role", "alert");
  element.hidden = true;
  const refuse = (line) => {
    element.textContent = line;
    element.hidden = false;
    element.scrollIntoView({ block: "nearest" });
    return false;
  };
  return { element, refuse, clear: () => { element.hidden = true; } };
}

// The tries of a write whose answer never came: { name, spec }, the spec each one sent. What of it a person took back since is a
// difference as much as what they typed, so an object that holds it is not the one of the form.
export function leftOf(object, { spec, changed }, tries, entries) {
  return entries.filter((entry) => !changed.includes(entry) && tries.some((each) => {
    const [sent, has, wanted] = [valueAt({ spec: each.spec }, entry.path), valueAt(object, entry.path), valueAt({ spec }, entry.path)];
    return sent !== undefined && same(has, sent) && !same(sent, wanted) && !(wanted === undefined && same(sent, entry.type.default));
  }));
}

// The entries that tries before may have changed from base.
export const triedOf = (base, tries, entries) => entries.filter(({ path }) => tries.some((each) => !same(valueAt({ spec: each.spec }, path), valueAt({ spec: base }, path))));

// Whether what makes spec differ from base is those tries' own: each of their entries holds what was there or what one of them
// sent, and nothing else changed. A value nobody here sent is somebody else's, on the same field too.
export function ownChange(spec, base, tries, entries) {
  const tried = triedOf(base, tries, entries);
  const bare = (from) => {
    const left = structuredClone(from);
    tried.forEach((entry) => put(left, entry.path, undefined));
    return left;
  };
  return tried.length > 0 && same(bare(spec), bare(base))
    && tried.every(({ path, type }) => {
      const [has, sent] = [valueAt({ spec }, path), tries.map((each) => valueAt({ spec: each.spec }, path))];
      // An emptied one lands with the default of its type.
      return [valueAt({ spec: base }, path), ...sent, ...(sent.includes(undefined) ? [type.default] : [])].some((each) => same(each, has));
    });
}

// The red of a write that was not done, or of a read before it (#4473, NDS AF5): why in the API's words, and what comes next.
// known: whether what was sent is known not to be there. line: its own reason, when it has one.
export function redOf(answer, words, lang, { known = true, line = "", check = null } = {}) {
  const ended = answer.status === 401;
  const refusal = answer.status >= 400 && answer.status < 500 && !ended;
  const why = line || (answer.status === 403 ? words.forbidden : refusal ? sentenceOf(answer.message, words.refused) : whyOf({ ...answer, message: null }, lang));
  return { known, signin: ended, why, next: known || ended ? words.after[nextOf(answer)] : words.after.check, check };
}

// Whether a Create was told that its own name does not exist: the API's answer for an object the person may not see (ADR 0039), and for
// a name they may not create. Its sentence starts with the kind's own word, the last of its command: any other names another object.
export const unusable = (answer, { command }, name) => answer.code === "NotFound" && Boolean(name) && String(answer.message || "").startsWith(`${command.split(" ").pop()} ${name} does not exist`);

// Opens the form of a kind over anchor. object: the one to edit, null to create. deps: { doc, kit (actions.js), lang }.
//   shown(entry, object): what a field that stays says; owner, its owner's words
//   place: whose a new one is, { kind, id, path }: kept as given, whatever the bar says later
//   start: what a new one's boxes begin with, by the entry's id: sent as if the person had chosen it
//   choices(entry): the options of a list of the API: a promise of { state: "read" | "failed" | "refused", options }
//   beside(entry, object): what a field's box does not show of the object and a write keeps, "" for nothing
//   read(): the kind's objects now: { items }, or { answer } when they were not read
//   is(one, other): whether two reads give the same object
//   called(object): the name a person reads, which two objects of a kind whose name is an id may share
//   had(object): whether the list had it when the form opened
//   send(name, body, dryRun): the write, a promise of the API's answer (onboard.js asked); name is the object's own, or a new one's as typed, none for a kind the API names: a create
//   unsure(): the write may have been taken: nobody answered
// The write ends in the outcome that fills the sheet (#4473, NDS AF5), but for an edit that changes nothing, a write that an approval
// holds and a value the API kept.
// Resolves { name, called, object, changed, kept, held }, name the object's own ("" when it is an id the answer did not give), object the one written, null when the answer has none, kept when the form said that the
// API kept a value of its own, so nobody says "saved" after it, held when an approval holds it; null when closed with nothing written.
export async function formSheet(anchor, { doc, kit, lang }, { reef, kind, object, cli, owner = "", place = null, start = {}, shown, choices, beside = null, read, is, called, had, send, unsure }) {
  const words = formWords(lang);
  const { form } = kind;
  const { h, typed, chips, pick, locked, told } = boxes(doc, kit, words, lang);
  const nameOf = (each) => valueAt(each, ".metadata.name");
  const { element: refusal, refuse, clear } = noticeIn(h);

  // The object under the form: its spec now, which a change made meanwhile replaces.
  let base = object ? object.spec || {} : form.owned ? { owner: { kind: place.kind, id: place.id } } : {};
  const asked = [];
  const body = h("div", "reef-form");
  const add = (entry, box, first = box.get()) => {
    asked.push({ entry, first, box });
    body.append(box.element);
  };
  const special = (id) => form.entries.find((each) => each.id === id) || { help: null, example: "" };
  const named = object ? null : typed({ id: "name", label: { en: words.name }, help: special("name").help || { en: form.nameless ? words.nameless : words.nameHelp }, example: special("name").example, required: !form.nameless, control: "text", type: { type: "string" } }, "");
  const starred = () => asked.some(({ entry }) => entry.required && !entry.locked) || Boolean(named && !form.nameless);
  body.append(refusal, named ? named.element : locked("name", words.name, called(object)));
  const whose = !object && form.owned ? told({ id: "owner", label: { en: words.owner } }, place.path, words.placed) : null;
  for (const entry of form.entries) {
    if (entry.builtIn) {
      if (entry.id === "owner" && (whose || owner)) {
        body.append(whose ? whose.element : locked("owner", words.owner, owner));
      }
      continue;
    }
    const held = boxOf(entry, base);
    const more = object && beside ? beside(entry, object) : "";
    const asks = more ? { ...entry, help: { en: [entry.help && said(entry.help, lang), more].filter(Boolean).join(" ") } } : entry;
    if (object && (entry.once || held === null)) {
      body.append(locked(entry.id, said(entry.label, lang), shown(entry, object) || ""));
    } else if (entry.control === "pick") {
      const given = object ? undefined : own(start, entry.id);
      const box = pick(entry, given ?? held, entry.to || entry.from ? () => choices(entry) : null);
      add(entry, box, given === undefined ? box.get() : held);
    } else if (entry.control === "ticks") {
      add(entry, pick(asks, held, () => choices(entry), () => {}, true));
    } else {
      add(entry, (entry.control === "chips" ? chips : typed)(entry, held));
    }
  }
  // Who looks after it, asked only when there is a choice, the default chosen; the one there is, when it is no default, is shown and goes with it.
  const [chief, ...others] = form.mandates;
  const mandate = chief && { id: "mandate", path: ".spec.mandate", label: { en: words.mandate }, help: special("mandate").help, control: "pick", required: true, type: { type: "string" },
    options: form.mandates.map((each) => ({ value: each.name, label: { en: each.name }, line: typeof each.nereid === "string" ? words.looks(each.nereid, each.default === true) : "" })) };
  if (object && others.length) {
    body.append(locked("mandate", words.mandate, String(valueAt(object, ".spec.mandate") || valueAt(object, ".status.mandate") || "")));
  } else if (!object && others.length) {
    add(mandate, pick(mandate, chief.name, null));
  } else if (!object && chief && chief.default !== true) {
    add({ ...mandate, locked: true }, told(mandate, chief.name));
  }
  const legend = starred() ? kit.legend(doc, words.star) : "";
  body.prepend(legend);

  const now = () => made(base, asked.map(({ entry, first, box }) => ({ entry, first, now: box.get() })));
  const name = () => (object ? called(object) : named.get().trim());
  // Whether an object is the one of this form: the one it edits, or one called as the new one, of its owner when two may share a name.
  const itself = (each) => (object ? nameOf(each) === nameOf(object) : called(each) === name() && (!kind.identified || !whose || same(valueAt(each, ".spec.owner"), base.owner)));
  const entries = asked.map(({ entry }) => entry);
  const boxNamed = (id) => (id === "name" ? named : asked.find(({ entry }) => entry.id === id)?.box);
  let result = null;
  // The writes whose answer never came, { name, spec }: what is there is read before anything is sent again, or said to be done.
  let tries = [];
  const check = () => looked();
  // given: what the API named one created with no name.
  const written = (found, given = "") => ({ name: found ? nameOf(found) : object ? nameOf(object) : kind.identified ? "" : name() || given, called: found ? called(found) : name() || given, object: found });
  const done = (found, changed = true, given = "", held = false) => {
    const waits = !object && (held || isHeld(found));
    result = { ...written(found, given), changed, kept: false, held: waits };
    return waits ? { held: true } : true;
  };
  // The API took the write and holds another value than one asked for: the sheet stays, says so and shows the object as it is.
  const settled = (found, entriesKept) => {
    const [creating, labels] = [!object, entriesKept.map((entry) => said(entry.label, lang)).join(", ")];
    result = { ...written(found), changed: true, kept: true, held: false };
    tries = [];
    return () => {
      if (creating) {
        // It is made, so nothing here writes any more: a change of it is its own Edit.
        named.element.replaceWith(locked("name", words.name, name(), ""));
        for (const { entry, box } of asked.splice(0)) {
          box.element.replaceWith(locked(entry.id, said(entry.label, lang), shown(entry, found) || "", ""));
        }
        legend && legend.remove();
        const buttons = body.closest("dialog").querySelector(".nk-sheet-actions");
        buttons.querySelector('[data-act="ok"]').textContent = words.close;
        buttons.querySelector('[data-act="cancel"]').remove();
      }
      object = seen = found;
      base = found.spec || {};
      for (const each of asked) {
        const held = boxOf(each.entry, base);
        if (held !== null) {
          each.box.set(held);
        }
        each.first = each.box.get();
      }
      return refuse(creating ? words.madeWith(labels) : words.kept(labels));
    };
  };
  const wrong = (faults) => {
    for (const { id, error } of faults) {
      const label = id === "name" ? words.name : said(entries.find((each) => each.id === id).label, lang);
      boxNamed(id).say(error === "required" ? words.wrong.required(label) : error === "long" ? words.wrong.long(entries.find((each) => each.id === id).most, lengthOf(boxNamed(id).get().trimEnd())) : words.wrong[error]);
    }
    boxNamed(faults[0].id).focus();
    return false;
  };
  const at = (box, line) => () => {
    box.say(line);
    box.focus();
  };
  // A refusal of what was typed says how to change it: its reason is on the form too once that is back.
  const red = (answer, more) => {
    const found = redOf(answer, words, lang, { check: tries.length ? check : null, ...more });
    return !found.check && nextOf(answer) === "change" ? { ...found, check: async () => () => refuse(found.why) } : found;
  };
  const answered = (answer, wanted) => {
    if (answer.ok) {
      const came = own(answer.body, "object");
      // A change's answer has the spec, and less of the metadata than what is there.
      const given = object && form.changes && isObject(came) ? { ...seen, ...came, metadata: { ...seen.metadata, ...came.metadata } } : came;
      const made = name() ? "" : String(nameOf(given) || own(answer.body, "name") || "");
      const found = isObject(given) && (name() ? itself(given) : nameOf(given) === made) ? given : null;
      const held = Boolean(own(answer.body, "held"));
      const others = found && !held ? keptIn(found, wanted) : [];
      return others.length ? settled(found, others) : done(found, true, made, held);
    }
    if (answer.code === "Held") {
      return () => refuse(words.waits(name()));
    }
    if (named && (answer.code === "AlreadyExists" || unusable(answer, kind, name()))) {
      return at(named, answer.code === "AlreadyExists" ? words.taken : words.unusable);
    }
    if (answer.code === "OwnerNotFound" && whose) {
      // Not the API's own sentence: it names an id, and says how to write the place in a command.
      return at(whose, words.unplaced);
    }
    if (!(answer.status < 500)) {
      // No answer, one of a gateway in between, or a failure of the API's own: it may have been taken, unless onboard.js's rule knows
      // better. A 4xx is not asked about: a 409 Refused, not sure from an older API (#4546), is mostly a check that names a field.
      if (!sure(answer)) {
        tries.push({ name: name(), spec: wanted.spec });
        unsure();
      }
      return red(answer, { known: !tries.length });
    }
    const place = answer.status === 401 || answer.status === 403 ? null : blamed(answer.message, entries, lang);
    const box = place && boxNamed(place.id);
    return box ? at(box, sentenceOf(place.text, words.refused)) : red(answer);
  };
  // What the form says of a read that failed: nothing was sent now, and what a write before did stays unknown.
  const unread = (answer) => red(answer, tries.length ? { known: false, line: answer.status === 401 ? "" : words.unknown } : { line: answer.status === 401 || answer.status === 403 ? "" : words.unchecked });
  // The kind's objects of this name now: { one }, null when there is none, or { red } when that cannot be told.
  const latest = async () => {
    const { items, answer } = await read();
    const all = listOf(items).filter(itself);
    return !items ? { red: unread(answer || {}) } : all.length > 1 ? { red: red({}, { line: words.several }) } : { one: all[0] || null };
  };
  // Whether an object already holds what the form asks for, and nothing of a try before that the person took back.
  const holds = (one, wanted) => !keptIn(one, wanted).length && !leftOf(one, wanted, tries, entries).length;

  // What became of a create whose answer never came: what to answer, or null when it is not there and may be sent.
  const lookedNew = async (wanted) => {
    if (!name() || tries.some((each) => !each.name)) {
      // Nobody knows the name it would have: one made since the form opened that holds what was asked is the one sent.
      const { items, answer } = await read();
      if (!items) {
        return unread(answer || {});
      }
      const one = items.find((each) => !had(each) && holds(each, wanted));
      if (one) {
        return done(one);
      }
    }
    if (!name() || !tries.some((each) => each.name === name())) {
      return null;
    }
    const found = await latest();
    if (found.red) {
      return found.red;
    }
    // One that was there before, or of another owner, is another's, whatever it holds: sent again, the API says that the name is taken.
    if (!found.one || had(found.one) || (whose && !same(valueAt(found.one, ".spec.owner"), wanted.spec.owner))) {
      return null;
    }
    return holds(found.one, wanted) ? done(found.one) : () => refuse(words.other(name()));
  };
  const create = async (wanted) => {
    const before = tries.length ? await lookedNew(wanted) : null;
    if (before) {
      return before;
    }
    const answer = await send(name(), { spec: wanted.spec, mustNotExist: true });
    // One of a try before that landed after the list was read is still this form's.
    const late = answer.code === "AlreadyExists" && tries.length ? await lookedNew(wanted) : null;
    return late || answered(answer, wanted);
  };
  const misnamed = () => named && !NAME.test(name()) && (name() || !form.nameless);
  // The changes confirmed by the object's name, which Try again asks for no more.
  let agreed = "";
  // The object as the last read gave it: what a save with nothing left to send shows.
  let seen = object;
  // How the API writes a value typed here, as its dry run said, by the field and the value: what is there is compared with that.
  const writings = new Map();
  const typedAs = (entry, spec) => JSON.stringify([entry.id, valueAt({ spec }, entry.path) ?? ""]);
  const asWritten = (wanted) => {
    if (!form.changes) {
      return wanted;
    }
    const given = structuredClone(wanted.spec);
    wanted.changed.filter((entry) => writings.has(typedAs(entry, wanted.spec))).forEach((entry) => put(given, entry.path, writings.get(typedAs(entry, wanted.spec))));
    return asGiven(wanted, given, base);
  };
  // The object as it is now against what the form opened with: what to answer, or null when the form may be sent.
  const lookedOld = async () => {
    const { one, red: unknown } = await latest();
    if (unknown) {
      return unknown;
    }
    if (!one || !is(one, object) || valueAt(one, ".metadata.deletionTimestamp")) {
      return { why: words.gone(name()), next: "" };
    }
    seen = one;
    const [spec, wanted] = [one.spec || {}, asWritten(now())];
    if (same(spec, base)) {
      return tries.length && !wanted.changed.length ? done(one) : null;
    }
    if (holds(one, wanted)) {
      return done(one);
    }
    // What a try before of this form's own may have changed: there the person's choice stands, whatever the box began with.
    const ours = triedOf(base, tries, entries);
    const mine = ownChange(spec, base, tries, entries);
    base = spec;
    for (const each of asked) {
      const [held, box] = [boxOf(each.entry, spec), each.box];
      const touched = ours.includes(each.entry) || !sameText(each.first, box.get());
      if (touched && held !== null && each.entry.control === "ticks") {
        box.set(metTicks(each.first, box.get(), held));
      }
      if (held !== null) {
        // The page's comparison is with what is there now.
        box.against?.(held);
      }
      each.first = held === null ? each.first : held;
      if (!touched && held !== null) {
        box.set(held);
      }
    }
    if (mine) {
      return null;
    }
    // Another's change: what this form did not touch shows it, what the person typed stays, and nothing is sent yet. What was
    // confirmed was a change of the object as it was.
    agreed = "";
    return () => refuse(meanwhileOf(lang).changed);
  };
  const reads = (entry, spec) => shown(entry, { ...object, spec }) ?? null;
  // What a change that asks for the name would write, by the API's dry run: { wanted }, or { no }, what to answer when it is refused, so nobody types
  // the name for a value the API does not take. Asked once for the same change.
  let dry = "";
  const foreseen = async (wanted) => {
    if (!form.changes || !wanted.changed.some((entry) => entry.confirm)) {
      return { wanted };
    }
    const spec = changesIn(wanted);
    const key = JSON.stringify(spec);
    if (key !== dry) {
      const answer = await send(nameOf(object), { spec }, true);
      if (!answer.ok) {
        return { no: answer.status >= 400 && answer.status < 500 ? answered(answer, wanted) : unread(answer) };
      }
      const given = own(own(answer.body, "object"), "spec");
      if (isObject(given)) {
        wanted.changed.forEach((entry) => writings.set(typedAs(entry, wanted.spec), valueAt({ spec: given }, entry.path)));
      }
      dry = key;
    }
    return { wanted: asWritten(wanted) };
  };
  const agrees = async (wanted) => {
    const asking = wanted.changed.filter((entry) => entry.confirm);
    const key = JSON.stringify(asking.map((entry) => [entry.id, valueAt({ spec: wanted.spec }, entry.path)]));
    if (!asking.length || key === agreed) {
      return true;
    }
    const yes = await kit.confirm(doc.activeElement && body.contains(doc.activeElement) ? doc.activeElement : body, {
      verb: "save", name: name(), title: words.ask(name()), what: [...new Set(asking.flatMap((entry) => confirmLines(entry, reads(entry, base), reads(entry, wanted.spec), lang)))], button: words.save, cancel: words.cancel,
      typeName: true, typeLabel: words.typeName(name()), icon: "edit", tone: "primary",
    });
    agreed = yes ? key : agreed;
    return Boolean(yes) || (() => boxNamed(asking[0].id).focus());
  };
  const edit = async (typedNow) => {
    const { wanted, no } = await foreseen(typedNow);
    if (no) {
      return no;
    }
    if (!wanted.changed.length && !tries.length) {
      return done(seen, false);
    }
    const yes = await agrees(wanted);
    if (yes !== true) {
      return yes;
    }
    const before = await lookedOld();
    if (before) {
      return before;
    }
    const { wanted: still, no: late } = await foreseen(now());
    if (late) {
      return late;
    }
    const again = await agrees(still);
    if (again !== true) {
      return again;
    }
    if (form.changes) {
      return still.changed.length ? answered(await send(nameOf(object), { spec: changesIn(still) }), still) : done(seen, tries.length > 0);
    }
    // The Environments this edit was made from go with it, so the API refuses one made from others (#3743).
    // Said, not left out: a route may take a body that says nothing for a create.
    return answered(await send(nameOf(object), { spec: still.spec, mustNotExist: false, ...(kind.environments ? { readEnvironments: valueAt({ spec: base }, kind.environments) || [] } : {}) }), still);
  };
  // Before the form is back from a red: what is there now, said on it when it is no news.
  const looked = async () => {
    const found = await (object ? lookedOld() : lookedNew(now()));
    return found === true || (found && found.held) || typeof found === "function" ? found : () => refuse(found ? found.why : object || !name() ? words.notYet : words.notMade(name()));
  };

  // A Create stays one in its words, also once the API kept a value of its own.
  const fresh = !object;
  const over = replaces(kind, Boolean(object));
  // Of a form that shows what changes, Save waits for a change: but a try before, whose end nobody knows, may be asked about.
  const ready = () => {
    const box = body.closest(".nk-sheet");
    const button = box?.querySelector('.nk-sheet-actions [data-act="ok"]');
    if (button && form.compares && !box.hasAttribute("data-holding")) {
      const { changed, errors } = now();
      button.disabled = !tries.length && !changed.length && !errors.length;
    }
  };
  body.addEventListener("input", ready);
  // A page typed is not lost by a key: what would be is asked about once, in the kit's own question, whose Cancel, to go on, has the focus.
  const leaving = form.compares ? {
    holds: () => {
      const { changed, errors } = now();
      return !result && changed.length + errors.length > 0;
    },
    ask: () => kit.confirm(body.querySelector("textarea"), { verb: "discard", name: name(), title: words.leave, what: [words.unsaved], button: words.discard, cancel: words.goOn }),
  } : undefined;
  const closed = kit.sheet(anchor, {
    leaving,
    title: object ? (form.titled || words.edit)(name()) : words.create(said(kind.one, lang)), body, verb: object ? words.save : words.make, words: { ...cli, ...(over ? { runs: words.replaces } : {}), cancel: words.cancel, close: words.close },
    command: () => commandWith(reef, kind, { name: name(), spec: now().spec, entries, edit: Boolean(object), owner: whose ? place.path : "" }),
    yaml: () => ({ ...fileWith(kind, name(), now().spec), hint: over ? words.yamlReplaces : form.changes ? words.yamlChanges : words.yamlHint }),
    save: () => {
      if (result && !asked.length) {
        return true;
      }
      clear();
      [named, whose, ...asked.map(({ box }) => box)].forEach((box) => box?.say(""));
      const wanted = now();
      const faults = [...(misnamed() ? [{ id: "name", error: name() ? "name" : "required" }] : []), ...wanted.errors];
      if (faults.length) {
        return wrong(faults);
      }
      return !object ? create(wanted) : wanted.changed.length || tries.length ? edit(wanted) : result ? true : done(seen, false);
    },
    feedback: () => (fresh ? words.ends.create : words.ends.save)((result && result.called) || name() || said(kind.one, lang)),
  });
  ready();
  await closed;
  return result;
}
