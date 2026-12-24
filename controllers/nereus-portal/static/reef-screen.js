// The one screen of every Reef (#3786, nds/patterns/reef-screen, ADR 0022): a tab per kind, the kind's list beside the chosen
// item, drawn from what the Reef's contract declares as data (spec.screen of the Reef, GET /v1/screens). It names no Reef
// and no Nereid. Read only so far: nothing that writes is drawn, nor hinted at.
//
// A declaration and an object are both untrusted. Every text reaches the page through textContent; a path is plain keys,
// walked over own properties; a link opens only an https address; the addresses asked of the API are built here, from the
// Reef's name and the kind's plural. Reading degrades: what is not understood is left out, never half-shown.
//
// The first half is pure, so node runs it (test_reef_screen.mjs); the element after it draws.
import { commandButton, commandModal, menu, snack } from "./actions.js";
import { icon } from "./icons.js";
import { itemHeader } from "./item-header.js";
import { factsFold, released } from "./listrow.js";
import { SORT_DEFAULT, compare, nextSort, sortMenu } from "./listview.js";
import { asked } from "./onboard.js";
import { keepFocus, lost } from "./refresh.js";
import { loading, settle, splitFrame } from "./split.js";
import { stateChip } from "./state.js";
import { shellWord } from "./teams.js";
import { yamlLines } from "./yaml.js";

const TEXT = {
  en: {
    yes: "Yes", no: "No", name: "Name", owner: "Owner", mandate: "Mandate", nereid: "Nereid", created: "Created", state: "State",
    states: { ready: "Ready", pending: "Pending", failed: "Failed", rejected: "Rejected", expired: "Expired", deleting: "Deleting" },
    list: (many) => `The list of ${many.toLowerCase()}`, item: (one) => `The chosen ${one}`,
    filter: (many) => `Filter ${many.toLowerCase()}`, sort: (field) => `Sort: ${field}`, sortLabel: (field, dir) => `Sort: ${field}, ${dir}`,
    sortFields: { name: "Name", state: "State", created: "Created" }, dirNames: { asc: "Ascending", desc: "Descending" },
    none: (many) => `No ${many.toLowerCase()} yet`, noMatch: (many, one) => `No ${one} matches`,
    failed: (many) => `The ${many.toLowerCase()} could not be read`, failedText: "Nothing was changed: the Nereus API did not answer.", retry: "Retry",
    refused: (many) => `You have no access to ${many} here.`,
    unserved: (many) => `Nothing looks after ${many} here yet: ask an administrator.`, unservedAdmin: (many) => `Nothing looks after ${many} here yet.`, install: "The command that installs a Nereid for this Reef.",
    pick: (one) => `No ${one} chosen`, pickText: (one) => `Choose ${article(one)} in the list to open it here.`,
    nothing: "Nothing to open yet", nothingText: (one) => `${article(one, true)} opens here once there is one.`,
    unread: "Nothing to open", unreadText: "The list was not read.",
    gone: (one, name) => `There is no ${one} ${name}`,
    fields: "Fields", back: (many) => `All ${many}`, close: "Close", widen: "Hide the list", narrow: "Show the list",
    yaml: "Show YAML", yamlHint: "The object as the API gives it.",
    command: {
      show: "Show CLI command", title: "CLI command", runs: "The portal runs the same as this command.", shows: "The portal shows the same as this command.", command: "The command",
      showYaml: "Show YAML", asCode: "{name} as code", view: "What to show", yamlView: "YAML", cliView: "CLI", yaml: "The YAML", copy: "Copy", copied: "Copied", selected: "Selected", close: "Close",
    },
  },
  // A contract's words come with no gender, so no sentence here agrees with one.
  "pt-BR": {
    yes: "Sim", no: "Não", name: "Nome", owner: "Dono", mandate: "Mandate", nereid: "Nereid", created: "Criação", state: "Estado",
    states: { ready: "Pronto", pending: "Pendente", failed: "Falhou", rejected: "Rejeitado", expired: "Expirado", deleting: "Apagando" },
    list: (many) => `A lista: ${many}`, item: () => "O item escolhido",
    filter: (many) => `Filtrar ${many}`, sort: (field) => `Ordem: ${field}`, sortLabel: (field, dir) => `Ordem: ${field}, ${dir}`,
    sortFields: { name: "Nome", state: "Estado", created: "Criação" }, dirNames: { asc: "Crescente", desc: "Decrescente" },
    none: (many) => `Ainda não há nada em ${many}`, noMatch: (many) => `Nada em ${many} combina com o filtro`,
    failed: (many) => `Não foi possível ler ${many}`, failedText: "Nada foi alterado: a API do Nereus não respondeu.", retry: "Tentar de novo",
    refused: (many) => `Você não tem acesso a ${many} aqui.`,
    unserved: (many) => `Ninguém cuida de ${many} aqui ainda: peça a um administrador.`, unservedAdmin: (many) => `Ninguém cuida de ${many} aqui ainda.`, install: "O comando que instala uma Nereid para este Reef.",
    pick: () => "Nada escolhido", pickText: () => "Escolha um item da lista para abrir aqui.",
    nothing: "Ainda não há o que abrir", nothingText: () => "O item escolhido abre aqui quando houver algum.",
    unread: "Não há o que abrir", unreadText: "A lista não foi lida.",
    gone: (one, name) => `${name} não existe mais na lista`,
    fields: "Campos", back: (many) => `Voltar a ${many}`, close: "Fechar", widen: "Esconder a lista", narrow: "Mostrar a lista",
    yaml: "Mostrar o YAML", yamlHint: "O objeto como a API o entrega.",
    command: {
      show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal faz o mesmo que este comando.", shows: "O portal mostra o mesmo que este comando.", command: "O comando",
      showYaml: "Mostrar o YAML", asCode: "{name} como código", view: "O que mostrar", yamlView: "YAML", cliView: "CLI", yaml: "O YAML", copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar",
    },
  },
};
const wordsOf = (lang) => TEXT[lang] || TEXT.en;
function article(word, first = false) {
  const said = `${/^[aeiou]/i.test(word) ? "an" : "a"} ${word}`;
  return first ? said[0].toUpperCase() + said.slice(1) : said;
}

// ---- The declaration.

const NAME = /^[a-z][a-z0-9-]{0,62}$/;
const ID = /^[a-z]([a-z0-9-]{0,38}[a-z0-9])?$/;
const PATH = /^\.(metadata\.name|(spec|status)(\.[A-Za-z][A-Za-z0-9]*){1,7})$/;
const COMMAND = /^[a-z][a-z0-9-]*( [a-z][a-z0-9-]*){0,3}$/;
const SORTS = ["text", "reference", "digest", "link", "time"];
const BUILT_IN = ["name", "owner", "mandate", "nereid", "created"];
const IS = ["Pending", "Ready", "Failed"];
// The shell's row holds six tabs, the header three facts; a text and a value are cut where no screen shows more.
const KINDS_MOST = 6;
const FIELDS_MOST = 32;
const FACTS_MOST = 3;
const TEXT_MOST = 200;
const VALUE_MOST = 2000;

const isObject = (value) => Boolean(value) && typeof value === "object" && !Array.isArray(value);
const own = (value, key) => (isObject(value) && Object.hasOwn(value, key) ? value[key] : undefined);
const matches = (pattern, value) => typeof value === "string" && pattern.test(value);
const listOf = (value) => (Array.isArray(value) ? value : []);

// A text of the contract: an object of languages, en required. null when it is none.
function textOf(value) {
  const words = isObject(value) ? Object.entries(value).filter(([, each]) => typeof each === "string" && each.trim()) : [];
  const text = Object.fromEntries(words.map(([lang, each]) => [lang, each.trim().slice(0, TEXT_MOST)]));
  return Object.hasOwn(text, "en") ? text : null;
}

export const said = (text, lang) => (Object.hasOwn(text, lang) ? text[lang] : text.en);

function fieldOf(value) {
  const label = textOf(own(value, "label"));
  if (!label || !matches(ID, own(value, "id")) || BUILT_IN.includes(value.id) || !matches(PATH, own(value, "path"))) {
    return null;
  }
  const options = listOf(own(value, "options")).map((each) => ({ value: own(each, "value"), label: textOf(own(each, "label")) })).filter((each) => typeof each.value === "string" && each.label);
  // A sort of a newer platform shows as text.
  return { id: value.id, path: value.path, label, as: SORTS.includes(own(value, "as")) ? value.as : "text", none: textOf(own(value, "none")), options };
}

function kindOf(reef, value, joined) {
  const [title, one, empty] = ["title", "one", "empty"].map((key) => textOf(own(value, key)));
  const plural = own(value, "kind");
  const name = matches(NAME, plural) ? own(own(joined, plural), "kind") : null;
  const command = own(value, "command");
  if (!title || !one || !empty || typeof name !== "string" || !matches(COMMAND, command) || command.split(" ")[0] !== reef) {
    return null;
  }
  const fields = [];
  for (const each of listOf(own(value, "fields")).slice(0, FIELDS_MOST)) {
    const field = fieldOf(each);
    if (field && !fields.some((had) => had.id === field.id)) {
      fields.push(field);
    }
  }
  if (!fields.length) {
    return null;
  }
  const known = [...fields.map((each) => each.id), ...BUILT_IN];
  const row = listOf(own(value, "row")).map(textOf).filter(Boolean);
  const facts = Array.isArray(own(value, "facts")) ? value.facts.filter((id) => known.includes(id)) : fields.map((each) => each.id);
  const states = listOf(own(value, "states")).filter((each) => typeof own(each, "when") === "string" && IS.includes(own(each, "is")))
    .map((each) => ({ when: each.when, is: each.is.toLowerCase(), word: textOf(own(each, "word")) }));
  return { plural, name: name.slice(0, 63), title, one, empty, command, fields, row: row.length ? row : [{ en: `{${fields[0].id}}` }], facts: facts.slice(0, FACTS_MOST), states, served: own(own(joined, plural), "served") !== false };
}

// One entry of GET /v1/screens' reefs, checked again: { name, icon, title, kinds }, null for a Reef that declares no screen
// or none that can be read. A kind that cannot be read loses its tab, the others stay.
export function declarationOf(entry) {
  const [name, screen] = [own(entry, "name"), own(entry, "screen")];
  if (!matches(NAME, name) || !isObject(screen)) {
    return null;
  }
  const kinds = [];
  for (const each of listOf(own(screen, "kinds"))) {
    const kind = kindOf(name, each, own(entry, "kinds"));
    if (kind && kinds.length < KINDS_MOST && !kinds.some((had) => had.plural === kind.plural)) {
      kinds.push(kind);
    }
  }
  const capitalised = name.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
  return kinds.length ? { name, icon: typeof own(entry, "icon") === "string" ? entry.icon : "default", title: textOf(own(screen, "title")) || { en: capitalised }, kinds } : null;
}

// ---- An object's values. context: { lang, clock, timeZone }, clock Settings' { hour12 } or none.

// What a path leads to, by own properties only: __proto__ and constructor find nothing.
export function valueAt(object, path) {
  return path.split(".").slice(1).reduce((value, key) => own(value, key), object);
}

const plain = (value, words) => (typeof value === "boolean" ? words[value ? "yes" : "no"] : typeof value === "string" || Number.isFinite(value) ? String(value) : "");

function asText(value, words) {
  if (Array.isArray(value)) {
    return value.map((each) => plain(each, words)).filter(Boolean).join(", ");
  }
  if (isObject(value)) {
    return Object.entries(value).map(([key, each]) => [key, plain(each, words)]).filter(([, each]) => each).map(([key, each]) => `${key}=${each}`).join(", ");
  }
  return plain(value, words);
}

// How an RFC 3339 date and time starts: Date.parse alone reads a year, or a "1", as one.
const TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;

function asTime(value, { lang, clock = {}, timeZone }) {
  const time = TIME.test(value) ? Date.parse(value) : NaN;
  return Number.isNaN(time) ? "" : new Date(time).toLocaleString(lang, { ...clock, timeZone, day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

const cut = (value) => (value.startsWith("sha256:") ? `${value.slice(0, 13)}…${value.slice(-4)}` : value.slice(0, 7));

// A field's value as a person reads it, null when it has none: an absent one, an empty one, one of the wrong type.
// context.whole: as Fields shows it, a digest not cut and a link with its https://.
export function valueOf(object, field, context) {
  const words = wordsOf(context.lang);
  const value = valueAt(object, field.path);
  // Only these have a word of their own: an object's own toString may throw, and a list of one reads as its item.
  const key = ["string", "number", "boolean"].includes(typeof value) ? String(value) : null;
  const option = (field.options || []).find((each) => each.value === key);
  let text = "";
  if (option) {
    text = said(option.label, context.lang);
  } else if (!field.as || field.as === "text") {
    text = asText(value, words);
  } else if (typeof value === "string") {
    text = field.as === "time" ? asTime(value, context) : field.as === "digest" && !context.whole ? cut(value) : field.as === "link" && !context.whole ? value.replace(/^https:\/\//, "") : value;
  }
  return text.trim() ? text.slice(0, VALUE_MOST) : null;
}

// The address a link opens, null for one that only shows as text: https, whole, and with no user in it, which would dress
// one host as another (accept.js's rule).
export function linkOf(value) {
  if (typeof value !== "string" || !value.startsWith("https://") || /[\s\\\u0000-\u001f]/.test(value)) {
    return null;
  }
  try {
    const to = new URL(value);
    return to.protocol === "https:" && to.hostname && !to.username && !to.password && !/^https:\/\/[^/?#]*@/.test(value) ? to.href : null;
  } catch {
    return null; // not an address
  }
}

// What the portal gives every object, by its id; null when this one has it not.
function builtIn(object, id, context) {
  const text = (path) => valueOf(object, { path }, context);
  if (id === "owner") {
    const [kind, name] = [text(".spec.owner.kind"), text(".spec.owner.id")];
    return kind && name ? `${kind.toLowerCase()}/${name}` : null;
  }
  return {
    name: () => text(".metadata.name"),
    mandate: () => text(".status.mandate") || text(".spec.mandate"),
    nereid: () => text(".status.nereid"),
    created: () => valueOf(object, { path: ".metadata.creationTimestamp", as: "time" }, context),
  }[id]();
}

function named(object, kind, id, context) {
  const field = kind.fields.find((each) => each.id === id);
  return field ? valueOf(object, field, context) : BUILT_IN.includes(id) ? builtIn(object, id, context) : null;
}

// A text with its {id}s filled in, null when one has no value: the line is not drawn.
function filled(text, object, kind, context) {
  let whole = true;
  const line = said(text, context.lang).replace(/\{([a-z][a-z0-9-]*)\}/g, (_, id) => {
    const value = named(object, kind, id, context);
    whole = whole && value !== null;
    return value ?? "";
  });
  return whole ? line : null;
}

// A row's line of facts: the lines the contract declares that have their values, else the first field's none.
export function metaOf(object, kind, context) {
  const lines = kind.row.map((text) => filled(text, object, kind, context)).filter((line) => line !== null);
  const [first] = kind.fields;
  return lines.length ? lines.join(" · ") : first.none ? said(first.none, context.lang) : "";
}

const labelled = (kind, id, context) => {
  const field = kind.fields.find((each) => each.id === id);
  return { label: field ? said(field.label, context.lang) : wordsOf(context.lang)[id], none: field && field.none ? said(field.none, context.lang) : null };
};

// The header's facts, [label, value]; one with no value and no none is left out.
export function factsOf(object, kind, context) {
  return kind.facts.map((id) => {
    const { label, none } = labelled(kind, id, context);
    return [label, named(object, kind, id, context) ?? none];
  }).filter(([, value]) => value !== null);
}

// The card Fields: Name, the declared fields, then what every kind may have: [{ label, text, href }], href for a link.
export function fieldsOf(object, kind, context) {
  const whole = { ...context, whole: true };
  const words = wordsOf(context.lang);
  const line = (id) => {
    const { label, none } = labelled(kind, id, context);
    const field = kind.fields.find((each) => each.id === id);
    const text = named(object, kind, id, whole);
    return { label, text: text ?? none, href: text !== null && field && field.as === "link" ? linkOf(valueAt(object, field.path)) : null };
  };
  const { reason } = readyOf(object);
  return [...["name", ...kind.fields.map((each) => each.id), "owner", "mandate", "created"].map(line), { label: words.state, text: reason || null, href: null }].filter((each) => each.text !== null);
}

// ---- The state, by the contract every kind follows (interfaces/common.yaml).

const PHASES = ["Pending", "Ready", "Failed", "Rejected", "Expired"];

function readyOf(object) {
  const found = listOf(valueAt(object, ".status.conditions")).find((each) => own(each, "type") === "Ready");
  const text = (key) => (typeof own(found, key) === "string" ? found[key].slice(0, VALUE_MOST) : "");
  return { status: text("status"), reason: text("reason"), message: text("message"), generation: own(found, "observedGeneration") };
}

// { key, word, reason, message }: key names the tone (state.js), word is what the chip says. Being deleted first; then the
// contract's word for the Ready condition's reason, then for the phase; then the phase; then the condition, where a True
// for an older generation is not done yet.
export function stateOf(object, kind, { lang }) {
  const words = wordsOf(lang).states;
  const { status, reason, message, generation } = readyOf(object);
  const phase = valueAt(object, ".status.phase");
  const of = (key, word = null) => ({ key, word: word ? said(word, lang) : words[key], reason, message });
  if (valueAt(object, ".metadata.deletionTimestamp")) {
    return of("deleting");
  }
  const declared = [reason, phase].map((each) => each && kind.states.find((state) => state.when === each)).find(Boolean);
  if (declared) {
    return of(declared.is, declared.word);
  }
  if (PHASES.includes(phase)) {
    return of(phase.toLowerCase());
  }
  const made = valueAt(object, ".metadata.generation");
  const old = Number.isFinite(generation) && Number.isFinite(made) && generation < made;
  return of(status === "True" && !old ? "ready" : status === "False" ? "failed" : "pending");
}

// ---- What is asked of the API, the route, and the item as code.

export const addressOf = (reef, kind) => `/v1/${reef.name}/${kind.plural}`;
// Whether a hash is the Reef's own address, with no kind: #/scm or #/scm/.
const isReefs = (hash, reef) => hash === `#/${reef.name}` || hash === `#/${reef.name}/`;
export const hashFor = (reef, tab, name = "") => `#/${reef.name}/${tab}${name ? `/${encodeURIComponent(name)}` : ""}`;

// The tab and the item a hash names, null when it is not of this Reef's screen. The Reef's own address is its first kind's.
export function placeOf(hash, reef) {
  if (isReefs(hash, reef)) {
    return { tab: reef.kinds[0].plural, name: "" };
  }
  const found = /^#\/([a-z0-9-]+)\/([a-z0-9-]+)(?:\/([^/]+))?\/?$/.exec(hash || "");
  if (!found || found[1] !== reef.name || !reef.kinds.some((kind) => kind.plural === found[2])) {
    return null;
  }
  try {
    return { tab: found[2], name: found[3] ? decodeURIComponent(found[3]) : "" };
  } catch {
    return null; // a broken escape
  }
}

export const commandFor = (kind, verb, name) => `nereus ${kind.command} ${verb} ${shellWord(name)}`;

// The object as the API gave it, but the fields' bookkeeping, which nobody reads.
export function yamlOf(object) {
  const { managedFields, ...metadata } = isObject(object.metadata) ? object.metadata : {};
  return `${yamlLines({ ...object, metadata }, "", ["apiVersion", "kind", "metadata", "spec", "status"]).join("\n")}\n`;
}

// ---- The element.

const SORT_KEYS = ["name", "state", "created"];
const WAIT_MS = 15000;
const nameOf = (object) => valueAt(object, ".metadata.name");

// The portal's loader (screens.js) creates it and sets api, lang, reef (declarationOf's), clock (Settings', a function) and
// trail (back.js, for the way back on a phone), and admin, a function that says whether the person is an administrator. With no trail nothing is routed: the screen keeps its place to itself, as
// on the NDS's page, and start names the tab and the item it opens on.
class ReefElement extends (globalThis.HTMLElement ?? class {}) {
  #ui = { tab: "", name: "", query: "", sort: SORT_DEFAULT, closed: false };
  #lists = new Map();
  #live = { on: false, updated: null, reading: false, failed: false };
  #turn = 0;
  #parts = null;
  #drawn = "";
  #leaving = [];

  connectedCallback() {
    if (this.#parts) {
      return;
    }
    this.dataset.frame = "split";
    this.#ui = { ...this.#ui, tab: this.reef.kinds[0].plural, ...(this.start || {}) };
    this.#build();
    this.#route(true);
    const view = this.ownerDocument.defaultView;
    const listen = (target, name, run) => {
      target.addEventListener(name, run);
      this.#leaving.push(() => target.removeEventListener(name, run));
    };
    if (this.trail) {
      listen(view, "hashchange", () => this.#route() && this.#draw());
      // Shown again from the menu, or the page itself back from the background: read again.
      listen(this, "nereus-screen-shown", () => {
        this.#route(true);
        this.#draw();
        this.refresh();
      });
      listen(this.ownerDocument, "visibilitychange", () => this.ownerDocument.visibilityState === "visible" && this.#seen() && this.refresh());
    }
    this.refresh();
  }

  disconnectedCallback() {
    this.#leaving.splice(0).forEach((stop) => stop());
  }

  set lang(value) {
    this.setAttribute("lang", value);
    if (this.#parts) {
      this.#drawn = "";
      this.#draw();
    }
  }

  get lang() {
    return this.getAttribute("lang") || "en";
  }

  // The frame the shell draws the refresh line in (refresh.js).
  get liveFrame() {
    return this.#parts && this.#parts.split;
  }

  // The shell's tabs row.
  tab(id) {
    if (this.#kinds().some((kind) => kind.plural === id)) {
      this.#go(id, "");
    }
  }

  // The shell's back arrow, on an item alone.
  back() {
    this.#close();
  }

  // Reads every kind's list, for the tabs' counts too. What is on screen stays until the answers are in, and stays as it is
  // when a read fails (NDS RL3, RL5); a refusal is an answer.
  async refresh() {
    const turn = ++this.#turn;
    this.#live = { ...this.#live, reading: true };
    this.#draw();
    const answers = await Promise.all(this.#kinds().map(async (kind) => {
      const path = addressOf(this.reef, kind);
      const found = await asked(() => this.api.get(path), { url: path }, WAIT_MS);
      return [kind.plural, found.ok && !Array.isArray(found.body.items) ? { ok: false, message: null } : found];
    }));
    await released(this.ownerDocument);
    if (turn !== this.#turn) {
      return;
    }
    let failed = false;
    for (const [plural, found] of answers) {
      // Any other refusal than the right to list (a kind gone meanwhile) is a list that was not read.
      if (lost(found) || (!found.ok && found.status !== 403)) {
        failed = failed === "ended" || found.status === 401 ? "ended" : true;
        this.#lists.set(plural, { ...this.#lists.get(plural), failed: true });
      } else {
        this.#lists.set(plural, found.ok ? { items: found.body.items.filter((each) => typeof nameOf(each) === "string") } : { refused: true });
      }
    }
    this.#live = { ...this.#live, reading: false, failed, updated: failed ? this.#live.updated : Date.now() };
    this.#settleRoute();
    this.#draw();
  }

  // ---- What is shown.
  #kinds() {
    return this.reef.kinds;
  }

  #kind() {
    return this.#kinds().find((kind) => kind.plural === this.#ui.tab);
  }

  #context() {
    return { lang: this.lang, clock: this.clock ? this.clock() : {} };
  }

  #list() {
    return this.#lists.get(this.#ui.tab) || {};
  }

  #seen() {
    return !this.closest("[hidden]");
  }

  #sorted() {
    const [kind, context, { key, dir }] = [this.#kind(), this.#context(), this.#ui.sort];
    const by = { name: nameOf, state: (each) => stateOf(each, kind, context).word, created: (each) => Date.parse(valueAt(each, ".metadata.creationTimestamp")) || null }[key];
    return [...(this.#list().items || [])].sort(compare(by, dir, nameOf));
  }

  // The item open: the one asked for, else, beside its list, the first, unless the person closed it.
  #chosen() {
    const all = this.#list().items || [];
    const asked = this.#ui.name && all.find((each) => nameOf(each) === this.#ui.name);
    return asked || (!this.#ui.name && !this.#ui.closed && this.#parts.frame.first() ? this.#sorted()[0] : null) || null;
  }

  // ---- The way around. opened: the menu opened the screen, whatever address the last one left.
  #route(opened = false) {
    if (!this.trail) {
      return false;
    }
    const view = this.ownerDocument.defaultView;
    const place = placeOf(view.location.hash, this.reef);
    if (!place) {
      // Opened from the menu: the tab last seen, at its own address, so a link to it can be copied.
      if (opened && this.#seen()) {
        this.#ui = { ...this.#ui, name: "" };
        view.history.replaceState(view.history.state, "", hashFor(this.reef, this.#ui.tab));
      }
      return false;
    }
    const other = place.tab !== this.#ui.tab;
    this.#ui = { ...this.#ui, ...place, ...(other ? { query: "" } : {}), closed: !other && this.#ui.closed && !place.name };
    if (isReefs(view.location.hash, this.reef) && this.#seen()) {
      view.history.replaceState(view.history.state, "", hashFor(this.reef, place.tab));
    }
    this.#settleRoute();
    return true;
  }

  // An item the list does not hold (deleted, or a link from elsewhere): its list, said in a snack, its address replaced.
  #settleRoute() {
    const { items } = this.#list();
    const { tab, name } = this.#ui;
    if (!name || !items || items.some((each) => nameOf(each) === name)) {
      return;
    }
    this.#ui = { ...this.#ui, name: "" };
    if (this.trail && this.#seen()) {
      const view = this.ownerDocument.defaultView;
      view.history.replaceState(view.history.state, "", hashFor(this.reef, tab));
      snack(this, wordsOf(this.lang).gone(said(this.#kind().one, this.lang), name.slice(0, 63)));
    }
  }

  #go(tab, name) {
    const other = tab !== this.#ui.tab;
    this.#ui = { ...this.#ui, tab, name, closed: false, ...(other ? { query: "" } : {}) };
    const view = this.ownerDocument.defaultView;
    const hash = hashFor(this.reef, tab, name);
    if (this.trail && view.location.hash !== hash) {
      view.location.hash = hash;
    }
    this.#draw();
  }

  #close() {
    const was = this.#chosen();
    const alone = !this.#parts.frame.two();
    this.#ui = { ...this.#ui, name: "", closed: true };
    if (this.trail) {
      this.trail.up(hashFor(this.reef, this.#ui.tab));
    }
    this.#draw();
    const row = was && [...this.#parts.rows.children].find((each) => each.dataset.id === nameOf(was));
    if (row) {
      row.focus({ preventScroll: !alone });
    }
  }

  // ---- The pieces, made once.
  #h(tag, className = "", ...inside) {
    const node = this.ownerDocument.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (tag === "button") {
      node.type = "button";
    }
    node.append(...inside.filter((each) => each !== null));
    return node;
  }

  #button(label, run) {
    const node = this.#h("button", "nk-button", label);
    node.addEventListener("click", () => run(node));
    return node;
  }

  #build() {
    const doc = this.ownerDocument;
    const find = this.#h("input");
    Object.assign(find, { type: "search", autocomplete: "off", spellcheck: false });
    const sort = this.#h("button", "nk-chip");
    sort.setAttribute("aria-haspopup", "menu");
    const listHead = this.#h("div", "nk-pane-head", this.#h("label", "nk-find", this.#h("span", "nk-find-icon", icon(doc, "search")), find), this.#h("div", "nk-chips", sort));
    const rows = this.#h("div", "nk-pane-rows");
    const list = this.#h("section", "nk-pane-list", listHead, rows);
    const head = itemHeader(doc, { ids: { facts: `${this.id || `reef-${this.reef.name}`}-facts` } });
    const notice = this.#h("div", "nk-notice");
    head.head.append(notice);
    const body = this.#h("div", "nk-item-body");
    const nothing = this.#h("div", "nk-nothing");
    const pane = this.#h("section", "nk-pane-item", head.head, head.bar, body, nothing);
    const split = this.#h("div", "nk-split", list, pane);
    const unserved = this.#h("div", "nk-notice nk-reef-unserved");
    this.replaceChildren(unserved, split);
    this.#parts = { unserved, find, sort, listHead, rows, list, head, notice, body, nothing, pane, split, fold: factsFold(doc, head.facts) };
    this.#parts.frame = splitFrame(split, {
      onClose: () => this.#close(), onLayout: () => this.#draw(),
      words: () => ({ widen: wordsOf(this.lang).widen, narrow: wordsOf(this.lang).narrow }),
    });
    find.addEventListener("input", () => {
      this.#ui.query = find.value;
      this.#drawList();
    });
    sort.addEventListener("click", async () => {
      const words = wordsOf(this.lang);
      const picked = await menu(sort, sortMenu(SORT_KEYS, this.#ui.sort, { fields: words.sortFields, dirNames: words.dirNames }));
      if (picked) {
        this.#ui.sort = nextSort(this.#ui.sort, picked);
        this.#draw();
      }
    });
  }

  #draw() {
    if (!this.#parts || !this.isConnected) {
      return;
    }
    const chosen = this.#chosen();
    const { frame, split } = this.#parts;
    keepFocus(split, () => {
      frame.set({ chosen: Boolean(chosen) });
      this.#drawList();
      this.#drawItem(chosen);
    });
    this.#drawUnserved();
    // The skeleton only on a kind's first read.
    const first = this.#reads();
    if (first !== split.hasAttribute("data-loading")) {
      loading(split, first);
    }
    this.#declare(chosen);
  }

  // A kind nothing looks after: its objects stay in sight, and the notice says why they do not move (owner, 2026-12-24).
  #drawUnserved() {
    const [words, kind, { unserved }] = [wordsOf(this.lang), this.#kind(), this.#parts];
    unserved.hidden = kind.served || this.#reads() || Boolean(this.#list().refused);
    const admin = Boolean(this.admin && this.admin());
    const now = unserved.hidden ? "" : [this.lang, kind.plural, admin].join();
    if (now === (unserved.dataset.shown || "")) {
      return;
    }
    unserved.dataset.shown = now;
    unserved.replaceChildren();
    if (!now) {
      return;
    }
    const many = said(kind.title, this.lang);
    // The Nereid's name is the administrator's to choose: the portal names none.
    const command = `nereus nereid apply <nereid> --reef ${this.reef.name}`;
    unserved.append(this.#h("span", "", admin ? words.unservedAdmin(many) : words.unserved(many)), ...(admin ? [commandButton(this.ownerDocument, command, { words: { ...words.command, runs: words.install } })] : []));
  }

  #reads() {
    const { items, refused, failed } = this.#list();
    return !items && !refused && !failed;
  }

  // What the shell draws: the path, the back arrow, the tabs with their counts and the refresh line. No action: read only.
  #declare(chosen) {
    const words = wordsOf(this.lang);
    const title = said(this.#kind().title, this.lang);
    this.dispatchEvent(new CustomEvent("nereus-heading", {
      detail: {
        title: chosen ? nameOf(chosen) : "",
        back: chosen && !this.#parts.frame.two() ? words.back(title) : false,
        tabs: this.#kinds().map((kind) => ({ id: kind.plural, label: said(kind.title, this.lang), count: (this.#lists.get(kind.plural)?.items || { length: null }).length })),
        tab: this.#ui.tab,
        actions: [],
        live: this.#live,
      },
    }));
  }

  // ---- The list.
  #blank(name, title, text = "", action = null) {
    return this.#h("div", "nk-empty", this.#h("span", "nk-empty-icon", icon(this.ownerDocument, name)), this.#h("h2", "nk-empty-title", title), text ? this.#h("p", "nk-empty-text", text) : null, action);
  }

  #drawList() {
    const [doc, words, kind, context] = [this.ownerDocument, wordsOf(this.lang), this.#kind(), this.#context()];
    const { find, sort, listHead, rows, list } = this.#parts;
    const { items, refused, failed } = this.#list();
    const [many, one] = [said(kind.title, this.lang), said(kind.one, this.lang)];
    const { key, dir } = this.#ui.sort;
    list.setAttribute("aria-label", words.list(many));
    find.placeholder = words.filter(many);
    find.setAttribute("aria-label", find.placeholder);
    if (find.value !== this.#ui.query) {
      find.value = this.#ui.query;
    }
    sort.replaceChildren(words.sort(words.sortFields[key]), icon(doc, dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sort.setAttribute("aria-label", words.sortLabel(words.sortFields[key], words.dirNames[dir]));
    listHead.hidden = !this.#reads() && !(items && items.length);
    if (this.#reads()) {
      rows.replaceChildren(...["placeholder", "another-one", "third-item"].map((name) => this.#h("div", "nk-pane-row", this.#h("span", "nk-pane-row-tile"), this.#h("span", "nk-pane-row-name", name), this.#h("span", "nk-pane-row-meta", "one line of its facts"))));
    } else if (refused) {
      rows.replaceChildren(this.#blank("lock", words.refused(many)));
    } else if (!items && failed) {
      rows.replaceChildren(this.#blank("attention", words.failed(many), words.failedText, this.#button(words.retry, () => this.refresh())));
    } else if (!items.length) {
      rows.replaceChildren(this.#blank(this.reef.icon, words.none(many), said(kind.empty, this.lang)));
    } else {
      const query = this.#ui.query.trim().toLowerCase();
      const open = this.#chosen();
      const found = this.#sorted().map((each) => ({ each, name: nameOf(each), state: stateOf(each, kind, context), meta: metaOf(each, kind, context) }))
        .filter(({ name, state, meta }) => `${name} ${state.word} ${meta}`.toLowerCase().includes(query));
      rows.replaceChildren(...(found.length ? found.map((row) => this.#row(row, row.each === open)) : [this.#h("p", "nk-pane-none", words.noMatch(many, one))]));
    }
  }

  #row({ name, state, meta }, open) {
    const doc = this.ownerDocument;
    const row = this.#h("button", "nk-pane-row", this.#h("span", "nk-pane-row-tile", icon(doc, this.reef.icon)), this.#h("span", "nk-pane-row-name", name), stateChip(doc, state.key, state.word), this.#h("span", "nk-pane-row-meta", meta));
    row.dataset.id = name;
    if (open) {
      row.setAttribute("aria-current", "true");
    }
    row.addEventListener("click", () => {
      settle(this.#parts.pane);
      this.#go(this.#ui.tab, name);
      // Alone on a phone, the item takes the focus the hidden row had.
      if (!this.#parts.frame.two()) {
        this.#parts.pane.focus({ preventScroll: true });
      }
    });
    return row;
  }

  // ---- The item.
  #drawItem(object) {
    const [doc, words, kind, context] = [this.ownerDocument, wordsOf(this.lang), this.#kind(), this.#context()];
    const { head, notice, body, nothing, pane, fold, frame } = this.#parts;
    const one = said(kind.one, this.lang);
    pane.setAttribute("aria-label", words.item(one));
    pane.tabIndex = -1;
    head.head.hidden = body.hidden = !object;
    nothing.hidden = Boolean(object);
    fold.set(!frame.two());
    if (!object) {
      this.#drawn = "";
      const { items, refused } = this.#list();
      const [title, text] = refused || (!items && !this.#reads()) ? [words.unread, words.unreadText] : items && items.length ? [words.pick(one), words.pickText(one)] : [words.nothing, words.nothingText(one)];
      nothing.replaceChildren(this.#h("span", "nk-nothing-icon", icon(doc, this.reef.icon)), this.#h("h2", "", title), this.#h("p", "", text));
      return;
    }
    // The same object drawn again would take the open menu, the focus and a text being selected with it.
    const now = JSON.stringify([kind.plural, context, object]);
    if (now === this.#drawn) {
      return;
    }
    this.#drawn = now;
    const [name, state] = [nameOf(object), stateOf(object, kind, context)];
    head.tile.replaceChildren(icon(doc, this.reef.icon));
    head.name.textContent = name;
    head.tags.replaceChildren(stateChip(doc, state.key, state.word));
    head.line.textContent = kind.name;
    head.say({ close: words.close, back: words.back(said(kind.title, this.lang)) });
    const command = commandFor(kind, "get", name);
    head.act({
      yaml: this.#button(words.yaml, (from) => commandModal(from, command, words.command, { yaml: { name, file: `${name}.yaml`, text: yamlOf(object), hint: words.yamlHint }, view: "yaml" })),
      command: commandButton(doc, command, { compact: true, words: words.command }),
    });
    const pair = (label, value) => [this.#h("dt", "", label), this.#h("dd", "", value)];
    head.facts.replaceChildren(...factsOf(object, kind, context).map(([label, value]) => this.#h("div", "", ...pair(label, value))));
    // Why it is not Ready, in its Nereid's words.
    notice.hidden = state.key === "ready" || !(state.reason || state.message);
    notice.dataset.tone = state.key === "failed" ? "error" : "neutral";
    notice.replaceChildren(this.#h("span", "", state.reason ? this.#h("b", "", `${state.reason}. `) : null, state.message));
    const pairs = fieldsOf(object, kind, context).flatMap(({ label, text, href }) => pair(label, href ? this.#link(href, text) : text));
    body.replaceChildren(this.#h("div", "nk-item-main", this.#h("div", "nk-card", this.#h("h3", "nk-card-title", words.fields), this.#h("dl", "nk-pairs", ...pairs))));
  }

  #link(href, text) {
    const link = this.#h("a", "", text);
    Object.assign(link, { href, target: "_blank", rel: "noopener noreferrer" });
    return link;
  }
}

export const ELEMENT = "nereus-reef-screen";
if (globalThis.customElements && !customElements.get(ELEMENT)) {
  customElements.define(ELEMENT, ReefElement);
}
