// The one screen of every Reef (#3786, nds/patterns/reef-screen, ADR 0022): a tab per kind, the kind's list in a table whose names
// open the item on its own screen (#4694, TABLE_REEFS) or, for the Reefs not there yet, beside the chosen item, drawn from what the Reef's contract declares as data (spec.screen of the Reef, GET /v1/screens). It names no Reef
// and no Nereid. Create, Edit (reef-form.js) and Delete are drawn where the kind declares them, and the button of a piece it
// names (a Registry's purge, purge.js; a Delivery's deploy and logs, reef-deploy.js and reef-logs.js), each where can-i allows it; a
// Table's rows (reef-rows.js) are a card, where the API allows each read; a Room's messages live (reef-live.js) are a card, a button and a view that takes the item's pane; the Installation's MCP tools (reef-tools.js) are a card of switches.
//
// A declaration and an object are both untrusted. Every text reaches the page through textContent; a path is plain keys,
// walked over own properties; a link opens only an https address; the addresses asked of the API are built here, from the
// Reef's name and the kind's plural. Reading degrades: what is not understood is left out, never half-shown.
//
// The first half is pure, so node runs it (test_reef_screen.mjs); the element after it draws.
import { askBy, busy, commandButton, commandModal, confirm, createBy, deleteBy, field, legend, menu, modal, putBy, questionBy, refused, settle as settled, sheet, snack } from "./actions.js";
import { dataTable } from "./data-table.js";
import { dotted, rowsFilter, writeLine } from "./table-filter.js";
import { deleteSeveral } from "./delete-several.js";
import { GIVEN, GIVERS, giverOf, givenTo, rightsTo, unseen } from "./credential-form.js";
import { commandsDialog, landed } from "./form-dialog.js";
import { icon } from "./icons.js";
import { itemHeader } from "./item-header.js";
import { itemLevels, levelsOf } from "./item-levels.js";
import { blockOf, hubOf, itemTabs, noticeOf, pairsOf, panelHead, tableOf } from "./item-tabs.js";
import { factsFold, released } from "./listrow.js";
import { SORT_DEFAULT, compare, nextSort, sortMenu } from "./listview.js";
import { ACT_FOR, CAN_I, CHECK_FOR, asked, sayHeld, sure } from "./onboard.js";
import { deleteDialog, nextRow, reasonOf, textOf as deleteTextOf } from "./project-delete.js";
import { outsideLink } from "./outside-link.js";
import { purge } from "./purge.js";
import { deploy } from "./reef-deploy.js";
import { documentSheet } from "./reef-document.js";
import { commandWith, formOf, formSheet, formWords, listedIn } from "./reef-form.js";
import { live } from "./reef-live.js";
import { protocol } from "./room-latest.js";
import { logs } from "./reef-logs.js";
import { rows as tableRows } from "./reef-rows.js";
import { LINE_MOST, VALUE_MOST, isObject, listOf, matches, own, said, sentenceOf, textOf, valueAt } from "./reef-read.js";
import { give, usedBy, workloadSecrets } from "./reef-secrets.js";
import { tools } from "./reef-tools.js";
import { value } from "./reef-value.js";
import { keepFocus, lost } from "./refresh.js";
import { loading, measure, settle, splitFrame } from "./split.js";
import { stateChip } from "./state.js";
import { stepperIn } from "./stepper.js";
import { shellWord } from "./teams.js";
import { yamlLines } from "./yaml.js";

export { said, valueAt };

const TEXT = {
  en: {
    yes: "Yes", no: "No", name: "Name", environment: "Environment", nowhere: "Not in an Environment", unseen: "Given to a Workload you may not see", unseenText: "It is given to a Workload you may not see.", platformOwn: "Platform", givenStays: "One given to a Workload never changes: delete it and create another.", allows: { only: "The platform only", platform: "the platform", others: "others not shown" }, keeps: (what) => `It also allows ${what}: that stays.`, where: "Where it runs", owner: "Owner", mandate: "Mandate", nereid: "Nereid", created: "Created",
    states: { ready: "Ready", pending: "Pending", failed: "Failed", rejected: "Rejected", expired: "Expired", deleting: "Deleting" },
    list: (many) => `The list of ${many.toLowerCase()}`, item: (one) => `The chosen ${one}`,
    filter: (many) => `Filter ${many.toLowerCase()}`, sort: (field) => `Sort: ${field}`, sortLabel: (field, dir) => `Sort: ${field}, ${dir}`,
    sortFields: { name: "Name", state: "State", created: "Created" }, dirNames: { asc: "Ascending", desc: "Descending" },
    none: (many) => `No ${many.toLowerCase()} yet`, noMatch: (many, one, nereid) => `No ${one}${nereid ? ` of ${nereid}` : ""} matches`, all: "All",
    failed: (many) => `The ${many.toLowerCase()} could not be read`, failedText: "Nothing was changed: the Nereus API did not answer.", retry: "Retry",
    refused: (many) => `You have no access to ${many} here.`,
    unserved: (many) => `Nothing looks after ${many} here yet: ask an administrator.`, unservedAdmin: (many) => `Nothing looks after ${many} here yet.`, install: "The command that installs a Nereid for this Reef.",
    noMandate: (names) => `The Nereid${names.length > 1 ? "s" : ""} ${names.join(", ")} ${names.length > 1 ? "are" : "is"} installed, and no Mandate gives ${names.length > 1 ? "them" : "it"} this Reef.`, give: "The command that gives the Nereid this Reef.",
    notReady: (names) => `The Nereid${names.length > 1 ? "s" : ""} ${names.join(", ")} ${names.length > 1 ? "are" : "is"} installed and not Ready yet.`, whyNot: "The command that shows why.",
    ownNereid: "It needs a Nereid of your own.", writeNereid: "How to write one:",
    pick: (one) => `No ${one} chosen`, pickText: (one) => `Choose ${article(one)} in the list to open it here.`,
    nothing: "Nothing to open yet", nothingText: (one) => `${article(one, true)} opens here once there is one.`,
    byCli: (command) => `To change it, use nereus ${command} apply.`, away: (command) => `The CLI looks after it: nereus ${command} list.`, unread: "Nothing to open", unreadText: "The list was not read.",
    gone: (one, name) => `There is no ${one} ${name}`,
    fields: "Fields", used: "Used by", unreadUse: "What uses it could not be read.", unreadRest: "The rest could not be read.", readsUse: "Reading what uses it…", readsRest: "Reading the rest…", points: "Points at", looks: "The Nereid that looks after it", lookedAfter: "Looked after by", details: "Details", overview: "Overview", what: "What it is", needs: "needs you", see: (tab) => `See ${tab}`, acts: "More actions", commands: "Commands", since: (time) => `since ${time}`, more: (n) => `And ${n} more.`, back: (many) => `All ${many}`, close: "Close", widen: "Hide the list", narrow: "Show the list",
    yaml: "Show YAML", yamlHint: "The object as the API gives it.",
    command: {
      show: "Show CLI command", title: "CLI command", runs: "The portal runs the same as this command.", shows: "The portal shows the same as this command.", command: "The command",
      showYaml: "Show YAML", asCode: "{name} as code", view: "What to show", yamlView: "YAML", cliView: "CLI", yaml: "The YAML", copy: "Copy", copied: "Copied", selected: "Selected", close: "Close",
    },
    write: { same: "Nothing changed" }, cli: "Command", to: (name) => `Back to ${name}`,
    // The table's (#4694): things, n of a kind by its own words.
    table: {
      things: (n, one, many) => `${n} ${n === 1 ? one : many.toLowerCase()}`, able: (n, all) => (n ? `${n} of ${all} can be deleted` : all === 1 ? "you cannot delete it" : "you cannot delete any of them"),
      remove: (things) => `Delete ${things}`, title: (things) => `Delete ${things}?`, text: "Nothing brings them back.", leftOut: (n) => `${n} selected ${n === 1 ? "is" : "are"} left out: you cannot delete ${n === 1 ? "it" : "them"}.`,
      part: (done, things) => `${done} of ${things} deleted`, notDeleted: "Not deleted",
      saved: (what) => ["", what, " deleted"], going: (what) => ["Deleting ", what, ""],
    },
    bare: "This Reef has no screen yet: use it with the CLI.", help: "Every command of this Reef.",
    // Over a Project's (project-delete.js), whose other words serve any object.
    delete: {
      holds: "These still use it: change or delete them first.", holdsSome: "Something still uses it.", list: "What uses it",
      hidden: (n) => `${n} more ${n === 1 ? "is" : "are"} hidden from you.`,
      hiddenOnly: (n) => `${n} ${n === 1 ? "object you may not see still uses" : "objects you may not see still use"} it: ask an administrator.`,
      going: (name) => `Deleting ${name}`, changed: "It changed meanwhile.", look: "Delete again", idle: "There is nothing to do now.",
      forbidden: (name) => `You may not delete ${name}: ask an administrator.`, refused: "The API refused it: ask an administrator.", refusedWhy: "The API refused it.", ask: "Ask an administrator.",
      several: "More than one item has this name: ask an administrator.", unread: "The API could not check it: try again.",
      heldTitle: (name) => `${name} cannot be deleted yet`, failedTitle: (name) => `${name} was not deleted`, conflict: "It changed meanwhile: try again.",
      done: (name) => `${name} deleted`, already: (name) => `${name} was already deleted`,
      broke: "The API failed before it confirmed.",
      ends: (name) => ({ saved: ["", name, " deleted"], failed: ["", name, " was not deleted"], unknown: ["", name, " may not have been deleted"], already: ["", name, " was already deleted"], going: ["Deleting ", name, ""] }),
      partly: "Only a part of it was deleted: try again to finish.",
    },
  },
  // A contract's words come with no gender, so no sentence here agrees with one.
  "pt-BR": {
    yes: "Sim", no: "Não", name: "Nome", environment: "Ambiente", nowhere: "Fora de um Ambiente", unseen: "Dado a um Workload que você não pode ver", unseenText: "Ele foi dado a um Workload que você não pode ver.", platformOwn: "Plataforma", givenStays: "O que é dado a um Workload nunca muda: apague e crie outro.", allows: { only: "Só a plataforma", platform: "a plataforma", others: "outros não mostrados" }, keeps: (what) => `Ele também permite ${what}: isso continua.`, where: "Onde ele roda", owner: "Dono", mandate: "Mandate", nereid: "Nereid", created: "Criação",
    states: { ready: "Pronto", pending: "Pendente", failed: "Falhou", rejected: "Rejeitado", expired: "Expirado", deleting: "Apagando" },
    list: (many) => `A lista: ${many}`, item: () => "O item escolhido",
    filter: (many) => `Filtrar ${many}`, sort: (field) => `Ordem: ${field}`, sortLabel: (field, dir) => `Ordem: ${field}, ${dir}`,
    sortFields: { name: "Nome", state: "Estado", created: "Criação" }, dirNames: { asc: "Crescente", desc: "Decrescente" },
    none: (many) => `Ainda não há nada em ${many}`, noMatch: (many, one, nereid) => `Nada em ${many}${nereid ? ` com ${nereid}` : ""} combina com o filtro`, all: "Todas",
    failed: (many) => `Não foi possível ler ${many}`, failedText: "Nada foi alterado: a API do Nereus não respondeu.", retry: "Tentar de novo",
    refused: (many) => `Você não tem acesso a ${many} aqui.`,
    unserved: (many) => `Ninguém cuida de ${many} aqui ainda: peça a um administrador.`, unservedAdmin: (many) => `Ninguém cuida de ${many} aqui ainda.`, install: "O comando que instala uma Nereid para este Reef.",
    noMandate: (names) => (names.length > 1 ? `As Nereids ${names.join(", ")} estão instaladas, e nenhum Mandate dá este Reef a elas.` : `A Nereid ${names[0]} está instalada, e nenhum Mandate dá este Reef a ela.`), give: "O comando que dá este Reef à Nereid.",
    notReady: (names) => (names.length > 1 ? `As Nereids ${names.join(", ")} estão instaladas e ainda não estão prontas.` : `A Nereid ${names[0]} está instalada e ainda não está pronta.`), whyNot: "O comando que mostra o motivo.",
    ownNereid: "Falta uma Nereid sua.", writeNereid: "Como escrever uma:",
    pick: () => "Nada escolhido", pickText: () => "Escolha um item da lista para abrir aqui.",
    nothing: "Ainda não há o que abrir", nothingText: () => "O item escolhido abre aqui quando houver algum.",
    byCli: (command) => `Para alterar, use nereus ${command} apply.`, away: (command) => `A CLI cuida dele: nereus ${command} list.`, unread: "Não há o que abrir", unreadText: "A lista não foi lida.",
    gone: (one, name) => `${name} não existe mais na lista`,
    fields: "Campos", used: "Usado por", unreadUse: "Não foi possível ler o que usa este item.", unreadRest: "Não foi possível ler o resto.", readsUse: "Lendo o que usa este item…", readsRest: "Lendo o resto…", points: "Aponta para", looks: "A Nereid responsável", lookedAfter: "Quem cuida", details: "Detalhes", overview: "Visão geral", what: "O que é", needs: "precisa de você", see: (tab) => `Ver ${tab}`, acts: "Mais ações", commands: "Comandos", since: (time) => `desde ${time}`, more: (n) => `E mais ${n}.`, back: (many) => `Voltar a ${many}`, close: "Fechar", widen: "Esconder a lista", narrow: "Mostrar a lista",
    yaml: "Mostrar o YAML", yamlHint: "O objeto como a API o entrega.",
    write: { same: "Nada mudou" }, cli: "Comando", to: (name) => `Voltar a ${name}`,
    table: {
      things: (n, one, many) => `${n} ${(n === 1 ? one : many).toLowerCase()}`, able: (n, all) => (n ? `dá para apagar ${n} de ${all}` : "não dá para você apagar"),
      remove: (things) => `Apagar: ${things}`, title: (things) => `Apagar ${things}?`, text: "Não dá para desfazer.", leftOut: (n) => `${n} da seleção ${n === 1 ? "fica" : "ficam"} de fora: não dá para você apagar.`,
      part: (done, things) => `Itens apagados: ${done} de ${things}`, notDeleted: "Não apagado",
      saved: (what) => ["Itens apagados: ", what, ""], going: (what) => ["Apagando ", what, ""],
    },
    bare: "Este Reef ainda não tem tela: use pela CLI.", help: "Todos os comandos deste Reef.",
    command: {
      show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal faz o mesmo que este comando.", shows: "O portal mostra o mesmo que este comando.", command: "O comando",
      showYaml: "Mostrar o YAML", asCode: "{name} como código", view: "O que mostrar", yamlView: "YAML", cliView: "CLI", yaml: "O YAML", copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar",
    },
    delete: {
      holds: "Estes ainda usam este item: altere ou apague antes.", holdsSome: "Este item ainda está em uso.", list: "O que usa este item",
      hidden: (n) => `Há mais ${n} que você não pode ver.`,
      hiddenOnly: (n) => `${n === 1 ? "1 objeto que você não pode ver ainda usa" : `${n} objetos que você não pode ver ainda usam`} este item: peça a um administrador.`,
      going: (name) => `Apagando ${name}`, changed: "Houve uma mudança nesse meio-tempo.", look: "Apagar de novo", idle: "Não há o que fazer agora.",
      forbidden: (name) => `Você não pode apagar ${name}: peça a um administrador.`, refused: "A API recusou: peça a um administrador.", refusedWhy: "A API recusou.", ask: "Peça a um administrador.",
      several: "Há mais de um item com este nome: peça a um administrador.", unread: "A API não conseguiu verificar: tente de novo.",
      heldTitle: (name) => `Ainda não dá para apagar ${name}`, failedTitle: (name) => `Não foi possível apagar ${name}`, conflict: "Houve uma mudança nesse meio-tempo: tente de novo.",
      done: (name) => `Item apagado: ${name}`, already: (name) => `${name} já não existia`,
      broke: "A API falhou antes de confirmar.",
      ends: (name) => ({ saved: ["Item apagado: ", name, ""], failed: ["Item não apagado: ", name, ""], unknown: ["Item talvez não apagado: ", name, ""], already: ["", name, " já não existia"], going: ["Apagando ", name, ""] }),
      partly: "Só uma parte foi apagada: tente de novo para terminar.",
    },
  },
};
const wordsOf = (lang) => TEXT[lang] || TEXT.en;
// The language those words are in: one the portal has none in reads English.
const spokenIn = (lang) => (TEXT[lang] ? lang : "en");
function article(word, first = false) {
  const said = `${/^[aeiou]/i.test(word) ? "an" : "a"} ${word}`;
  return first ? said[0].toUpperCase() + said.slice(1) : said;
}

// ---- The declaration.

const NAME = /^[a-z][a-z0-9-]{0,62}$/;
const ID = /^[a-z]([a-z0-9-]{0,38}[a-z0-9])?$/;
const PATH = /^\.(metadata\.name|(spec|status)(\.[A-Za-z][A-Za-z0-9]*){1,7})$/;
// Where an object sits is the platform's own business: no screen shows a namespace (owner, 2026-12-24).
const HIDDEN = /namespaces?$/i;
const COMMAND = /^[a-z][a-z0-9-]*( [a-z][a-z0-9-]*){0,3}$/;
const SORTS = ["text", "reference", "digest", "link", "time", "list", "duration", "size"];
const TARGET = /^[a-z][a-z0-9-]{0,62}\/[a-z][a-z0-9-]{0,62}$/;
// A part of a shown name: never a flag, a path or two words, since the command names the object by it.
const PART = /^[A-Za-z0-9][A-Za-z0-9._-]{0,252}$/;
// The pieces of the portal's kit a kind may ask for by name (ADR 0022); one a newer contract names is not drawn.
// The Reefs whose kinds are listed in a table on a desktop (#4694, nds/patterns/list-and-item), by name: never a field of the contract. The
// others' lists stand beside their item until their turn (#4696); scripts/checks/frame-ratchet reads it.
export const TABLE_REEFS = ["rooms", "messaging", "authentication"];
// What the shell draws of an opened item (app.js), whose focus this screen takes over when it goes.
const SHELL = ["app-back", "app-step", "shell-commands"];

const PIECES = [purge, deploy, live, protocol, logs, tableRows, workloadSecrets, usedBy, give, value, tools];
// Of a kind in an Environment, only one that knows its objects by it (#4599), and that one of no other kind.
const piecesOf = (names, scoped) => PIECES.filter((each) => Boolean(each.placed) === scoped && names.includes(each.id));
const BUILT_IN = ["name", "owner", "mandate", "nereid", "created"];
// What a kind in an Environment has besides them (#4584). Its contract and the API must both say it is in one.
const ENVIRONMENT = "environment";
const WHERE = { path: ".status.environment", to: "environment/environments" };
const builtInOf = (scoped) => (scoped ? [...BUILT_IN, ENVIRONMENT] : BUILT_IN);
const IS = ["Pending", "Ready", "Failed"];
// The shell's row holds six tabs, the header three facts; a text and a value are cut where no screen shows more.
const KINDS_MOST = 6;
const FIELDS_MOST = 32;
const FACTS_MOST = 3;
// How many of them a table keeps in a narrow frame.
const COLUMNS_NARROW = 2;
const PARTS_MOST = 3;
const ROWS_MOST = 100;
// What a delete says beside the name to type: two sentences (owner, 2026-12-24), each cut where a phone still shows its buttons.
const LINES_MOST = 2;

function fieldOf(value, scoped) {
  const label = textOf(own(value, "label"));
  if (!label || !matches(ID, own(value, "id")) || builtInOf(scoped).includes(value.id) || !matches(PATH, own(value, "path")) || HIDDEN.test(value.id) || HIDDEN.test(value.path)) {
    return null;
  }
  const options = listOf(own(value, "options")).map((each) => ({ value: own(each, "value"), label: textOf(own(each, "label")), line: textOf(own(each, "line")), said: textOf(own(each, "said")) })).filter((each) => typeof each.value === "string" && each.label);
  // A sort of a newer platform shows as text.
  const as = SORTS.includes(own(value, "as")) ? value.as : "text";
  // A reference with no kind to name, or no line, is a value of Fields alone.
  const [to, line] = [own(value, "to"), textOf(own(value, "line"))];
  const points = as === "reference" && matches(TARGET, to) && line ? { to, line, used: textOf(own(value, "used")), linkOnly: own(value, "linkOnly") === true } : {};
  return { id: value.id, path: value.path, label, as, none: textOf(own(value, "none")), options, ...points };
}

// What is missing where nothing looks after a kind (#4549): { missing: "mandate", "ready" or "nereid", steps: [{ nereid, command }] }, null
// when the API does not say it. A command shown runs as it is copied, so one with a value to fill in is left out.
const STEPS_MOST = 6;
const WHOLE = /^nereus [^<>\u0000-\u001f]{1,400}$/;
function unservedOf(value) {
  const missing = own(value, "missing");
  const steps = listOf(own(value, "steps")).filter((each) => matches(NAME, own(each, "nereid")) && matches(WHOLE, own(each, "command")));
  return ["mandate", "ready", "nereid"].includes(missing) ? { missing, none: !listOf(own(value, "steps")).length, steps: steps.slice(0, STEPS_MOST).map(({ nereid, command }) => ({ nereid, command })) } : null;
}
// How a Nereid of one's own is written.
const OWN_NEREID = "https://docs.getnereus.dev/guides/build/new-nereid/";

function kindOf(reef, value, joined) {
  const [title, one, empty] = ["title", "one", "empty"].map((key) => textOf(own(value, key)));
  const declared = own(value, "kind");
  const joins = matches(NAME, declared) ? own(joined, declared) : null;
  const name = own(joins, "kind");
  // Its place in the API's addresses, and here in the portal's: its plural, unless the API says another.
  const plural = own(joins, "route") ?? declared;
  // An older API that knows no Environment of it, or a contract that does not say it, would show objects with no word of where they are.
  const scoped = own(value, "in") === ENVIRONMENT;
  if (!matches(NAME, plural) || own(value, "in") !== own(joins, "in") || (own(value, "in") !== undefined && !scoped)) {
    return null;
  }
  const lists = own(joins, "environments");
  const environments = !scoped && matches(PATH, lists) && lists.startsWith(".spec.") ? lists : null;
  const command = own(value, "command");
  if (!title || !one || !empty || typeof name !== "string" || !matches(COMMAND, command) || command.split(" ")[0] !== reef) {
    return null;
  }
  const fields = [];
  for (const each of listOf(own(value, "fields")).slice(0, FIELDS_MOST)) {
    const field = fieldOf(each, scoped);
    if (field && !fields.some((had) => had.id === field.id)) {
      fields.push(field);
    }
  }
  if (!fields.length) {
    return null;
  }
  const known = [...fields.map((each) => each.id), ...builtInOf(scoped)];
  const row = listOf(own(value, "row")).map(textOf).filter(Boolean);
  const facts = Array.isArray(own(value, "facts")) ? value.facts.filter((id) => known.includes(id)) : fields.map((each) => each.id);
  const states = listOf(own(value, "states")).filter((each) => typeof own(each, "when") === "string" && IS.includes(own(each, "is")))
    .map((each) => ({ when: each.when, is: each.is.toLowerCase(), word: textOf(own(each, "word")) }));
  const parts = listOf(own(value, "name")).slice(0, PARTS_MOST);
  // The object's own name ends it, or two objects would read the same.
  const whole = parts.at(-1) === "name" && new Set(parts).size === parts.length && parts.every((id) => id === "name" || fields.some((each) => each.id === id));
  const nereids = listOf(own(joins, "mandates")).map((each) => own(each, "nereid")).filter((each) => matches(NAME, each));
  return {
    // Its objects may be given to a Workload (credential-form.js): each of a kind in an Environment, and a Token beside the platform's own.
    given: scoped || Boolean(giverOf(reef, plural)),
    scoped, environments, parts: whole && !scoped ? parts : [], form: scoped ? null : formOf(value, { fields, joined: joins, parts: listOf(own(value, "name")) }), nereids: [...new Set(nereids)], deletes: listOf(own(value, "delete")).map(textOf).filter(Boolean), fixed: textOf(own(value, "fixed")), note: textOf(own(value, "note")),
    stateless: own(value, "stateless") === true, identified: own(joins, "identified") === true,
    pieces: piecesOf(listOf(own(value, "pieces")), scoped), levels: levelsOf(value),
    plural, name: name.slice(0, 63), title, one, empty, command, fields, row: row.length ? row : [{ en: `{${fields[0].id}}` }], facts: facts.slice(0, FACTS_MOST), states, served: own(joins, "served") !== false, unserved: unservedOf(own(joins, "unserved")),
  };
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
  return kinds.length ? { ...plainOf(entry), title: textOf(own(screen, "title")) || plainOf(entry).title, kinds } : null;
}

const plainOf = ({ name, icon: of }) => ({ name, icon: typeof of === "string" ? of : "default", title: { en: name.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ") } });

// What the page of an installed Reef with no screen draws: declarationOf's shape with no kind; null for what is no Reef.
export const bareOf = (entry) => (matches(NAME, own(entry, "name")) ? { ...plainOf(entry), kinds: [] } : null);

// ---- An object's values. context: { lang, clock, timeZone }, clock Settings' { hour12 } or none.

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

// The rows of a list: { name, value } per element, for a list of values, a map, or a list of things that have a name, whose
// other values are said beside it. A yes or no of a thing has no word of its own in the contract, so it is left to the YAML.
function elementsOf(value, words) {
  const of = (each) => (isObject(each)
    ? { name: plain(own(each, "name"), words), value: Object.entries(each).filter(([key, held]) => key !== "name" && typeof held !== "boolean").map(([, held]) => plain(held, words)).filter(Boolean).join(" · ") }
    : { name: plain(each, words), value: "" });
  const rows = Array.isArray(value) ? value.map(of) : isObject(value) ? Object.entries(value).map(([key, each]) => ({ name: plain(each, words) && key, value: plain(each, words) })) : [];
  return rows.filter((each) => each.name.trim()).map((each) => ({ name: each.name.slice(0, VALUE_MOST), value: each.value.slice(0, VALUE_MOST) }));
}

// How an RFC 3339 date and time starts: Date.parse alone reads a year, or a "1", as one.
const TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/;

function asTime(value, { lang, clock = {}, timeZone }) {
  const time = TIME.test(value) ? Date.parse(value) : NaN;
  return Number.isNaN(time) ? "" : new Date(time).toLocaleString(lang, { ...clock, timeZone, day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

// A duration (5d) and a size in the decimal units NATS takes (32G), in the language's own words; anything else shows as it is.
const UNITS = { duration: { s: "second", m: "minute", h: "hour", d: "day" }, size: { "": "byte", K: "kilobyte", M: "megabyte", G: "gigabyte" } };
function asAmount(value, as, lang) {
  const [, count, letter] = /^(\d{1,15})([smhdKMG]?)$/.exec(value) || [];
  const unit = own(UNITS[as], letter);
  return unit ? new Intl.NumberFormat(lang, { style: "unit", unit, unitDisplay: as === "size" && letter ? "short" : "long" }).format(Number(count)) : value;
}

const cut = (value) => (value.startsWith("sha256:") ? `${value.slice(0, 13)}…${value.slice(-4)}` : value.slice(0, 7));

// A field's value as a person reads it, null when it has none: an absent one, an empty one, one of the wrong type.
// context.whole: as Fields shows it, a digest not cut and a link with its https://. context.saying: inside a sentence, an option's words for one.
export function valueOf(object, field, context) {
  const words = wordsOf(context.lang);
  const value = valueAt(object, field.path);
  // Only these have a word of their own: an object's own toString may throw, and a list of one reads as its item.
  const key = ["string", "number", "boolean"].includes(typeof value) ? String(value) : null;
  const option = (field.options || []).find((each) => each.value === key);
  // A sentence is written around the values its contract knows.
  if (context.saying && field.options?.length && !option) {
    return null;
  }
  let text = "";
  if (option) {
    text = said((context.saying && option.said) || option.label, context.lang);
  } else if (!field.as || field.as === "text") {
    text = asText(value, words);
  } else if (field.as === "list") {
    text = elementsOf(value, words).map((each) => each.name).join(", ");
  } else if (typeof value === "string") {
    text = Object.hasOwn(UNITS, field.as) ? asAmount(value, field.as, context.saying ? context.lang : spokenIn(context.lang)) : field.as === "time" ? asTime(value, context) : field.as === "digest" && !context.whole ? cut(value) : field.as === "link" && !context.whole ? value.replace(/^https:\/\//, "") : value;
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

// An id, as the API gives one (cli/src/nereus/identity.py, ID).
const OBJECT_ID = /^[a-z]{3}-[0-9a-hjkmnp-tv-z]{10}$/;

const metaName = (object) => valueAt(object, ".metadata.name");

// The Environment an object of a kind in one sits in, or the one of the Workload it was given to (#3741), null for one in none, and for any other kind.
const placeIn = (object, kind) => (!kind.scoped ? null : matches(NAME, valueAt(object, WHERE.path)) ? valueAt(object, WHERE.path) : givenTo(object)?.environment ?? null);
// The id of a fact's column in the kind's table.
const factColumn = (id) => `fact-${id}`;
const nowhere = (object, kind) => Boolean(kind.scoped) && !placeIn(object, kind);
// Given to a Workload: one the person may see, and one they may not.
const isGiven = (object, kind) => Boolean(kind.given && givenTo(object));
const isHidden = (object, kind) => Boolean(kind.given && unseen(object));
// The Environment its code runs in: where it sits, or that of the Workload a Token was given to (#3746), which its address does not say.
const runsIn = (object, kind) => placeIn(object, kind) ?? (isGiven(object, kind) ? givenTo(object).environment : null);
// What is said of one in no Environment: that it is in none, that it is the platform's own, or that the person may not see whose it is.
const nowhereSaid = (object, kind, lang) => wordsOf(lang)[unseen(object) ? "unseen" : kind.scoped ? "nowhere" : "platformOwn"];

// What tells an object from the others of its kind, here and in its address: its own name, with its Environment before it, which another of
// its name does not share. One in no Environment is told by its uid, since nothing it shows tells two apart.
export const idOf = (object, kind) => (placeIn(object, kind) ? `${placeIn(object, kind)}/${metaName(object)}` : nowhere(object, kind) ? valueAt(object, ".metadata.uid") ?? metaName(object) : metaName(object));

// The name a person reads and the CLI takes: the object's own, or the kind's parts joined by a slash, where the object's own
// name is what it holds past the parts before it (default.oauth of vault default is default/oauth). A part with no value, one
// that is no name, or one the object's own name does not start with, gives the object's own name alone. Of a kind whose name is an
// id (ADR 0039), its NAME, which another owner's may share; one made before ids has its own name alone. A piece of a kind in an
// Environment may say another (hello@shop-dev/smtp).
// The piece that says how a person and the CLI name this object, none for most.
const flagged = (object, kind) => kind.pieces.find((each) => each.called?.(object)) ?? (isGiven(object, kind) ? GIVEN : undefined);

function nameShown(object, kind) {
  const name = String(metaName(object) ?? "");
  const place = placeIn(object, kind);
  if (place || isGiven(object, kind)) {
    return flagged(object, kind)?.called(object) ?? `${place}/${name}`;
  }
  if (kind.identified) {
    const called = valueAt(object, ".spec.name");
    return matches(PART, called) ? called : name;
  }
  const said = [];
  for (const id of kind.parts) {
    const before = said.length ? `${said.join(".")}.` : "";
    const value = id !== "name" ? valueAt(object, kind.fields.find((each) => each.id === id).path) : name.startsWith(before) ? name.slice(before.length) : "";
    if (!matches(PART, value)) {
      return name;
    }
    said.push(value);
  }
  return said.length ? said.join("/") : name;
}

// One made before its kind had ids: the API's routes take an id, so nothing here writes it, and the CLI does by its NAME.
export const beforeIds = (object, kind) => Boolean(kind.identified) && !matches(OBJECT_ID, metaName(object));

// What the portal gives every object, by its id; null when this one has it not.
function builtIn(object, kind, id, context) {
  const text = (path) => valueOf(object, { path }, context);
  if (id === "owner") {
    const [kind, name] = [text(".spec.owner.kind"), text(".spec.owner.id")];
    const address = kind && name ? `${kind.toLowerCase()}/${name}` : null;
    // By its path (#4311), and by its id when the person reads none of it.
    return address && (own(context.owners, address) ?? address);
  }
  return {
    name: () => nameShown(object, kind).slice(0, VALUE_MOST) || null,
    mandate: () => text(".status.mandate") || text(".spec.mandate"),
    nereid: () => text(".status.nereid"),
    environment: () => runsIn(object, kind),
    created: () => valueOf(object, { path: ".metadata.creationTimestamp", as: "time" }, context),
  }[id]();
}

// What an object that lists Environments allows beside the ones it names (#3743), as the API tells it: never which. [] for nothing.
const besides = (object, { lang }) => [["allowsPlatform", "platform"], ["allowsOthers", "others"]].filter(([key]) => valueAt(object, `.status.${key}`) === true).map(([, word]) => wordsOf(lang).allows[word]);

const namesListed = (object, kind) => listOf(valueAt(object, kind.environments)).filter((each) => matches(NAME, each));

// The Environments it allows, then the rest in words; null when the API tells of none.
function allowed(object, kind, context) {
  const [names, rest] = [namesListed(object, kind).join(", "), besides(object, context)];
  const { only, platform } = wordsOf(context.lang).allows;
  const line = !names && rest.length === 1 && rest[0] === platform ? only : [names, ...rest].filter(Boolean).join(", ");
  return line ? (names ? line : line.replace(/^./, (first) => first.toUpperCase())).slice(0, VALUE_MOST) : null;
}
// The fields that name them: one line of an item, whatever a form calls the second.
const listsThem = (kind, field) => kind.environments !== null && field.path === kind.environments;
const drawnOnce = (kind) => kind.fields.filter((field) => !listsThem(kind, field) || kind.fields.find((each) => each.path === field.path) === field);

function named(object, kind, id, context) {
  const field = kind.fields.find((each) => each.id === id);
  if (field && listsThem(kind, field)) {
    return allowed(object, kind, context);
  }
  const value = field ? valueOf(object, field, context) : null;
  return field ? (field.to && value !== null && context.called?.(field, value)) || value : builtInOf(kind.given).includes(id) ? builtIn(object, kind, id, context) : null;
}

// A text with its {id}s filled in, as the pieces of a line (table-filter.js), each value by its column of the table; null when one has no
// value: the line is not drawn.
function pieced(text, object, kind, context) {
  const pieces = said(text, context.lang).split(/\{([a-z][a-z0-9-]*)\}/).map((each, at) => (at % 2 ? [factColumn(each), named(object, kind, each, context)] : [null, each]));
  return pieces.some(([, value]) => value === null) ? null : pieces.filter(([, value]) => value !== "");
}
const textOfPieces = (pieces) => pieces.map(([, text]) => text).join("");
function filled(text, object, kind, context) {
  const pieces = pieced(text, object, kind, context);
  return pieces && textOfPieces(pieces);
}

// A row's line of facts: the lines the contract declares that have their values, else the first field's none. Before them its
// Nereid, when the kind has several.
function metaPieces(object, kind, context, several = false) {
  const lines = kind.row.map((text) => pieced(text, object, kind, context)).filter((line) => line !== null);
  const [first] = kind.fields;
  const facts = lines.length ? lines : first.none ? [[[factColumn(first.id), said(first.none, context.lang)]]] : [];
  const nereid = several ? named(object, kind, "nereid", context) : null;
  const all = [...(nowhere(object, kind) || isHidden(object, kind) ? [[[factColumn(ENVIRONMENT), nowhereSaid(object, kind, context.lang)]]] : []), ...(nereid === null ? [] : [[[factColumn("nereid"), nereid]]]), ...facts];
  return all.flatMap((line, at) => (at ? [[null, " · "], ...line] : line));
}
export const metaOf = (object, kind, context, several = false) => textOfPieces(metaPieces(object, kind, context, several));

const labelled = (kind, id, context, object) => {
  const field = kind.fields.find((each) => each.id === id);
  return { label: field ? said(field.label, context.lang) : wordsOf(context.lang)[id], none: field && field.none ? said(field.none, context.lang) : id === ENVIRONMENT ? nowhereSaid(object, kind, context.lang) : null };
};

// The header's facts, [label, value]; one with no value and no none is left out.
export function factsOf(object, kind, context) {
  return kind.facts.map((id) => {
    const { label, none } = labelled(kind, id, context, object);
    return [label, named(object, kind, id, context) ?? none];
  }).filter(([, value]) => value !== null);
}

// The columns of a kind's table between the name and the state: its facts, as factsOf reads them, after its Nereid when the kind has
// several. Each { id, label(context), text(object, context), value(object, context), wide }: value is what it sorts by, a time or a number
// as one, null when there is none; the first says whose each is, of a kind whose objects may be given to a Workload and are in no Environment
// (a Token); wide, past what a tablet has room for; find(object, context), its filter's (data-table.js).
export function columnsOf(kind, several = false) {
  const ids = [...(several && !kind.facts.includes("nereid") ? ["nereid"] : []), ...(kind.given && !kind.scoped ? [ENVIRONMENT] : []), ...kind.facts];
  return ids.map((id, at) => {
    const field = kind.fields.find((each) => each.id === id);
    const time = field?.as === "time" ? field.path : id === "created" && !field ? ".metadata.creationTimestamp" : null;
    return {
      id: factColumn(id), wide: at >= COLUMNS_NARROW, label: (context) => labelled(kind, id, context).label,
      text: (object, context) => named(object, kind, id, context) ?? labelled(kind, id, context, object).none ?? "",
      value: (object, context) => {
        const raw = field || time ? valueAt(object, time || field.path) : null;
        return time ? Date.parse(raw) || null : typeof raw === "number" ? raw : named(object, kind, id, context);
      },
      // Its owner's id too, as a YAML or the CLI gives it: the cell shows the path.
      ...(id === "owner" ? { find: (object) => String(valueAt(object, ".spec.owner.id") ?? "") } : {}),
    };
  });
}

// The cards of a kind's lists: [{ label, count, none, rows: [{ name, value }] }]; one that is empty and has no none is left out.
export function listsOf(object, kind, { lang }) {
  return kind.fields.filter((field) => field.as === "list").map((field) => {
    const rows = elementsOf(valueAt(object, field.path), wordsOf(lang));
    return { label: said(field.label, lang), count: rows.length, none: field.none ? said(field.none, lang) : null, rows: rows.slice(0, ROWS_MOST) };
  }).filter((each) => each.count || each.none);
}

// The card Fields: Name, the declared fields with no place of their own, then what every kind may have: [{ label, text, href }], href for a link.
// Its state is the chip's to say. told: the ids that are said somewhere else.
export function fieldsOf(object, kind, context, told = []) {
  const whole = { ...context, whole: true };
  // A piece may give a field another label here, a line after it, or leave it out.
  const { labels = {}, after = {}, without = [] } = kind.pieces.find((each) => each.fields)?.fields(object, context) || {};
  const line = (id) => {
    const { label: declared, none } = labelled(kind, id, context, object);
    const label = own(labels, id) ?? declared;
    const field = kind.fields.find((each) => each.id === id);
    const text = named(object, kind, id, whole);
    return { label, text: text ?? none, href: text !== null && field && field.as === "link" ? linkOf(valueAt(object, field.path)) : null };
  };
  // What was asked and what it got, under one label, is one line: what it got (a Build's commit).
  const got = (field) => field.path.startsWith(".spec.") && kind.fields.some((each) => each.path === `.status.${field.path.slice(6)}` && each.label.en === field.label.en);
  const fields = drawnOnce(kind).filter((each) => each.as !== "list" && !each.linkOnly && !got(each)).map((each) => each.id);
  return ["name", ...(kind.scoped || isGiven(object, kind) || isHidden(object, kind) ? [ENVIRONMENT] : []), ...fields, "owner", "mandate", "created"].filter((id) => !without.includes(id) && !told.includes(id))
    .flatMap((id) => [line(id), ...(own(after, id) ? [{ ...after[id], href: null }] : [])]).filter((each) => each.text !== null);
}

// ---- The state, by the contract every kind follows (interfaces/common.yaml).

const PHASES = ["Pending", "Ready", "Failed", "Rejected", "Expired"];

function readyOf(object) {
  const found = listOf(valueAt(object, ".status.conditions")).find((each) => own(each, "type") === "Ready");
  const text = (key) => (typeof own(found, key) === "string" ? found[key].slice(0, VALUE_MOST) : "");
  return { status: text("status"), reason: text("reason"), message: text("message"), generation: own(found, "observedGeneration") ?? valueAt(object, ".status.observedGeneration") };
}

// { key, word, why, message }: key names the tone (state.js), word is what the chip says, why the contract's word for the reason, ""
// with none: a reason is a code, and no screen shows one (Show YAML does). Being deleted first; then the
// contract's word for the Ready condition's reason, then for the phase; then the phase; then the condition. Ready by
// any of them for an older generation is not done yet: what it says is of the spec before, so it is left out. The generation is the
// condition's own or, as most Nereids write it, the status's. A phase of the contract's own that it calls Ready (a Build's Succeeded)
// is final: its Nereid does not look at it again, so it stays done. null for an object with no state, of a kind that says it has none:
// one being deleted, held by a gate or with a Ready condition shows it, whatever its kind says.
export function stateOf(object, kind, { lang }) {
  const words = wordsOf(lang).states;
  const { status, reason, message, generation } = readyOf(object);
  const phase = valueAt(object, ".status.phase");
  if (kind.stateless && !status && !phase && !valueAt(object, ".metadata.deletionTimestamp")) {
    return null;
  }
  const declared = [reason, phase].map((each) => each && kind.states.find((state) => state.when === each)).find(Boolean);
  const why = declared?.word ? said(declared.word, lang) : "";
  // Of one its Nereid said nothing of, its piece may, where a Nereid looks after the kind and the object is somewhere.
  const waits = (kind.served && !nowhere(object, kind) && kind.pieces.find((each) => each.waiting)?.waiting(object, lang)) || "";
  const of = (key, word = words[key]) => ({ key, word, why, message: message || (key === "pending" ? waits : "") });
  // What it was doing before the delete is not why it is still there.
  if (valueAt(object, ".metadata.deletionTimestamp")) {
    return { ...of("deleting"), why: "" };
  }
  const byCondition = status === "True" ? "ready" : status === "False" ? "failed" : "pending";
  const found = declared ? of(declared.is, why || undefined) : of(PHASES.includes(phase) ? phase.toLowerCase() : byCondition);
  const made = valueAt(object, ".metadata.generation");
  const old = Number.isFinite(generation) && Number.isFinite(made) && generation < made;
  const final = declared && declared.when === phase && !PHASES.includes(phase);
  return found.key === "ready" && old && !final ? { ...of("pending"), why: "", message: waits } : found;
}

// Whether the sentence of a state's reason is said: of one that is not Ready, its Nereid's; of one being deleted, only what is wrong with it.
const explains = (state, object) => Boolean(state && state.message) && state.key !== "ready" && !(state.key === "deleting" && readyOf(object).status === "True");

// What an opened item says of itself (#4755, item-levels.js), null for a kind that declares no sentence. unused: nothing names the object, and
// every list that could was read; reef: whose kinds its commands may list.
export function levelsFor(object, kind, context, { unused = false, reef = null } = {}) {
  if (!kind.levels) {
    return null;
  }
  const state = stateOf(object, kind, context);
  // A phase that says Ready beside a condition that says it is not, with no word of the contract for either.
  const { status, reason, message: why } = readyOf(object);
  const torn = state?.key === "ready" && Boolean(status) && status !== "True" && !kind.states.some((each) => [reason, valueAt(object, ".status.phase")].includes(each.when));
  const levels = itemLevels(kind.levels, {
    state, torn, unused, helper: said(kind.empty, context.lang), lang: context.lang,
    valueOf: (id, lang) => named(object, kind, id, { ...context, lang, saying: true }), commandOf: runOf(reef, kind, object),
  });
  const message = torn ? why : explains(state, object) ? state.message : "";
  const found = state?.key === "failed" && message ? listOf(valueAt(object, ".status.conditions")).find((each) => own(each, "type") === "Ready") : null;
  const at = found && valueOf(found, { path: ".lastTransitionTime", as: "time" }, { ...context, lang: spokenIn(context.lang) });
  return { ...levels, state: state && { key: state.key, word: state.word }, why: state?.why && state.why !== state.word ? state.why : "", message, since: at ? wordsOf(context.lang).since(at) : "" };
}

// ---- What an object points at and what uses it, from the lists the person may read. around: { reefs, items }, the Reefs that
// declare a screen, items(reef, plural), a kind's objects or null when they were not read, and state(reef, plural), how that
// read stands: "read", "refused" (the person may not list it), "failed", "waiting", or "slow" once it takes more than a moment. A row is { icon, title, line,
// hash }, hash null for one that opens nothing.

const targetOf = ({ to }, reefs) => {
  const [name, plural] = to.split("/");
  const reef = reefs.find((each) => each.name === name);
  const kind = reef && reef.kinds.find((each) => each.plural === plural);
  return kind ? { reef, kind } : null;
};

// The NAME of what a reference points at by its id (ADR 0039), null for one that has none or was not read.
export function calledBy(field, value, around) {
  const target = targetOf(field, around.reefs);
  const found = target?.kind.identified && (around.items(target.reef.name, target.kind.plural) || []).find((each) => metaName(each) === value);
  return found ? nameShown(found, target.kind) : null;
}

// Whether a reference's value names an object: by its own name or by the one shown, unless several may show that one.
const names = (value, object, kind) => typeof value === "string" && value !== "" && (kind.scoped ? value === idOf(object, kind) : value === metaName(object) || (!kind.identified && value === nameShown(object, kind)));
// What an object of a kind may point at: the references its contract declares, and its Environment.
const pointing = (kind, lang) => [...drawnOnce(kind).filter((each) => each.to), ...(kind.given ? [{ ...WHERE, line: { en: wordsOf(lang).where } }] : [])];

const nereidRow = (nereid, reef, context) => ({ icon: "shield", title: nereid, line: wordsOf(context.lang).looks, hash: matches(NAME, nereid) ? `#/nereids/${reef.name}/${nereid}` : null });

export function pointsOf(object, kind, reef, around, context) {
  const rows = [];
  // A list of Environments points at each.
  const named = pointing(kind, context.lang).flatMap((field) => (listsThem(kind, field) ? namesListed(object, kind).slice(0, ROWS_MOST) : [field.path === WHERE.path ? runsIn(object, kind) : valueOf(object, { path: field.path, as: "reference" }, context)]).map((value) => [field, value]));
  for (const [field, value] of named) {
    if (value === null) {
      continue;
    }
    const target = targetOf(field, around.reefs);
    const found = target && (around.items(target.reef.name, target.kind.plural) || []).find((each) => names(value, each, target.kind));
    if (found || !field.linkOnly) {
      rows.push({
        icon: target ? target.reef.icon : "default", line: said(field.line, context.lang),
        title: target ? `${said(target.kind.one, context.lang)}/${found ? nameShown(found, target.kind) : value}` : `${field.to}/${value}`,
        hash: found ? hashFor(target.reef, target.kind.plural, idOf(found, target.kind)) : null,
      });
    }
  }
  const nereid = builtIn(object, kind, "nereid", context);
  // In three levels the rest says it, on one line.
  return nereid && !kind.levels ? [...rows, nereidRow(nereid, reef, context)] : rows;
}

export function usedOf(object, kind, reef, around, context) {
  const rows = [];
  for (const each of around.reefs) {
    for (const from of each.kinds) {
      for (const field of from.fields.filter((one) => one.used && one.to === `${reef.name}/${kind.plural}`)) {
        for (const user of (around.items(each.name, from.plural) || []).filter((one) => names(valueAt(one, field.path), object, kind))) {
          rows.push({ icon: each.icon, title: `${said(from.one, context.lang)}/${nameShown(user, from)}`, hash: hashFor(each, from.plural, idOf(user, from)), line: [said(field.used, context.lang), ...(unseen(user) ? [wordsOf(context.lang).unseen] : [])].join(" · ") });
        }
      }
    }
  }
  return rows.sort((a, b) => a.title.localeCompare(b.title));
}

// The kinds that name this one and say so: [{ reef, kind }].
const namingOf = (kind, reef, reefs) => reefs.flatMap((each) => each.kinds.filter((from) => from.fields.some((field) => field.used && field.to === `${reef.name}/${kind.plural}`)).map((from) => ({ reef: each, kind: from })));

// Why Used by may not be whole: "failed" when a list that could name the object was not read, else "slow" or "waiting" while
// one is on its way, "" when every one answered. One the person may not read is an answer, and says nothing (owner, 2026-12-24).
export function gapOf(kind, reef, around) {
  const states = namingOf(kind, reef, around.reefs).map((each) => around.state(each.reef.name, each.kind.plural));
  return ["failed", "slow", "waiting"].find((each) => states.includes(each)) || "";
}

// Whether nothing uses an object, which only a kind that others name can tell, once every list that could name it was read: one the
// person may not read says nothing.
export function unusedOf(object, kind, reef, around, context) {
  const naming = namingOf(kind, reef, around.reefs);
  return naming.length > 0 && naming.every((each) => around.state(each.reef.name, each.kind.plural) === "read") && !usedOf(object, kind, reef, around, context).length;
}

// The kinds of other Reefs whose lists an item of this kind needs: [{ reef, kind }], those it names, those that name it and those a
// piece of it draws.
export function relatedOf(reef, kind, reefs) {
  const pointed = pointing(kind).map((each) => targetOf(each, reefs)).filter(Boolean);
  const drawn = kind.pieces.flatMap((each) => each.lists || []).map((to) => targetOf({ to }, reefs)).filter(Boolean);
  return [...new Map([...pointed, ...drawn, ...namingOf(kind, reef, reefs)].filter((each) => each.reef.name !== reef.name).map((each) => [addressOf(each.reef, each.kind), each])).values()];
}

// Who looks after a kind: the Nereids that serve it, the default Mandate's first, then any other its objects name.
export const nereidsOf = (kind, items) => [...new Set([...kind.nereids, ...items.map((each) => valueAt(each, ".status.nereid")).filter((each) => matches(NAME, each))])];

// Why an object of a kind that never changes has no Edit, null when its kind says nothing of it or a value it names is not there.
export const fixedOf = (object, kind, context) => (kind.fixed ? filled(kind.fixed, object, kind, context) : null);

// ---- Delete: who may, what it says, and what the API answers.

// The can-i question of a verb on an object, at its owner, or at the instance when it has none; null when there is none to
// ask: it is being deleted already, its name makes no address, or its owner is none that can be read. One in an Environment with no owner of
// its own may be asked at another's, which the API says in its status (a Reader, at its Topic's). One of a person is no place's
// (a Peer): the API is asked about it by its name, and tells whose it is.
function questionOf(verb, reef, kind, object) {
  if (valueAt(object, ".metadata.deletionTimestamp") || !matches(PART, metaName(object)) || nowhere(object, kind) || isHidden(object, kind)) {
    return null;
  }
  const question = { verb, reef: reef.name, kinds: kind.plural };
  const its = valueAt(object, ".spec.owner");
  const owner = its === undefined && kind.scoped ? valueAt(object, ".status.owner") : its;
  if (owner === undefined) {
    return question;
  }
  if (own(owner, "kind") === "User") {
    return { ...question, name: metaName(object) };
  }
  const key = ["id", "name"].find((each) => typeof own(owner, each) === "string");
  return key && typeof own(owner, "kind") === "string" ? { ...question, owner: { kind: owner.kind, [key]: owner[key] } } : null;
}

// The one of its delete, null too when its kind declares none.
export const deletionQuestion = (reef, kind, object) => (kind.deletes.length ? questionOf("delete", reef, kind, object) : null);

// The one of its edit, null too when its kind declares no form that changes one, and of one given to a Workload, which the API never changes.
export const editQuestion = (reef, kind, object) => (kind.form && kind.form.edit && !isGiven(object, kind) ? questionOf("apply", reef, kind, object) : null);

// The piece that makes a kind's objects in the place of a form (a Delivery's deploy), none for the others.
const makerOf = (kind) => kind.pieces.find((each) => each.makes);
// The rights a + may stand on: a failed answer draws none.
const MAKING = ["create", "deploy"];

// The can-i question of a new one, null when its kind declares no way to make one or nothing looks after it. One whose owner a person
// gives is asked at the bar's place, and not at all while the bar has none; one made of another object is asked of that object's list (of),
// wherever the bar is; one a piece makes is asked there by the piece's right, or at the instance.
export function creationQuestion(reef, kind, place = null) {
  const piece = makerOf(kind);
  if (piece) {
    return kind.served ? { verb: piece.verb, reef: reef.name, kinds: kind.plural, ...(place && piece.owned !== false ? { owner: { kind: place.kind, id: place.id } } : {}) } : null;
  }
  if (!kind.form || !kind.form.create || !kind.served || (kind.form.owned && !place)) {
    return null;
  }
  if (kind.form.at) {
    return { verb: "create", reef: reef.name, kinds: kind.plural, of: kind.form.at.to };
  }
  return { verb: "create", reef: reef.name, kinds: kind.plural, ...(kind.form.owned ? { owner: { kind: place.kind, id: place.id } } : {}) };
}

// The objects a new one may be made of, for this person: one read, whatever their number (api/creatable.py).
export const creatableAt = ({ reef, kinds, of }) => `/v1/${of}?creates=${reef}/${kinds}`;

// What the confirmation says: the first of the declared lines that have their values.
export const deletionLines = (object, kind, context) => kind.deletes.map((text) => filled(text, object, kind, context)).filter((line) => line !== null).slice(0, LINES_MOST)
  .map((line) => (line.length > LINE_MOST ? `${line.slice(0, LINE_MOST - 1)}…` : line));

const deletionWords = (lang) => ({ ...deleteTextOf(lang), ...wordsOf(lang).delete });

// One name of a 409's usedBy, <reef>/<kind>/<name>, as a row that opens it when its Reef has a screen of that kind. A name
// may have its namespace before it, which no screen shows; and one of a kind in an Environment is told by that alone, so it opens nothing.
function userOf(path, reefs, lang) {
  const steps = typeof path === "string" ? path.split("/") : [];
  if (steps.length < 3 || steps.length > 4 || steps.some((each) => !each)) {
    return null;
  }
  const [word, name] = [steps[1], steps.at(-1).slice(0, VALUE_MOST)];
  const reef = reefs.find((each) => each.name === steps[0]);
  const kind = reef && reef.kinds.find((each) => each.command === `${reef.name} ${word}` || each.name.toLowerCase() === word.replaceAll("-", ""));
  return { name: `${word}/${name}`, line: said((reef || plainOf({ name: steps[0] })).title, lang), hash: kind && !kind.scoped ? hashFor(reef, kind.plural, name) : null };
}

// Why a delete failed. A 409 the portal has no words for says what the API says (#3786's amendment).
function failureOf(answer, name, words) {
  if (answer.code === "Several" || answer.code === "Unread") {
    return answer.code === "Several" ? words.several : words.unread;
  }
  const why = reasonOf(answer, name, words);
  return answer.status === 409 && why === words.refused ? sentenceOf(answer.message, why) : why;
}

// What the API answers to a delete it may have done: a failure of its own says no more than a silence, but for onboard.js's
// rule and the two that say what became of it.
const SURE = new Set(["ReefMissing", "Incomplete"]);
const unsureOf = (answer) => !(answer.status < 500) && !sure(answer) && !SURE.has(answer.code);

const DELETION_STATES = new Map([["NotFound", "gone"], ["Changed", "changed"], ["InUse", "held"]]);

// What the dialog says of an answer that is no yes (project-delete.js's read): "held" with what uses the object, "gone",
// "changed" (this module's own, as the code Several, see #send) or "failed" with why and the next step. words: a piece's own.
export function deletionRead(answer, name, { lang, reefs, words: ours = {} }) {
  const words = { ...deletionWords(lang), ...ours };
  const state = DELETION_STATES.get(answer.code) || "failed";
  if (state !== "held") {
    return { state, lines: state === "failed" ? [failureOf(answer, name, words)] : [], rows: [], tab: null };
  }
  const users = listOf(answer.usedBy).map((each) => userOf(each, reefs, lang)).filter(Boolean);
  const hidden = Number.isInteger(answer.usedByHidden) && answer.usedByHidden > 0 ? answer.usedByHidden : 0;
  const lines = users.length ? [words.holds, ...(hidden ? [words.hidden(hidden)] : [])] : [hidden ? words.hiddenOnly(hidden) : sentenceOf(answer.message, words.holdsSome)];
  const more = users.length > ROWS_MOST ? [{ name: wordsOf(lang).more(users.length - ROWS_MOST), line: "", hash: null }] : [];
  return { state, lines, rows: [...users.slice(0, ROWS_MOST), ...more], tab: null };
}

// Whether two reads give the same object, not one made again under its name.
const sameObject = (one, other) => ["uid", "creationTimestamp"].every((key) => valueAt(one, `.metadata.${key}`) === valueAt(other, `.metadata.${key}`));

// ---- What is asked of the API, the route, and the item as code.

// A kind's list, of every Environment the person sees when it is in one or lists them, and one of its objects.
export const addressOf = (reef, kind) => `/v1/${reef.name}/${kind.plural}${kind.scoped || kind.environments ? "?environment=*" : ""}`;
// Where a form writes one by its name: with the Environments it lists by name, for a kind that lists them.
export const writeAt = (reef, kind, name, create, dryRun = false) => {
  const asks = [...(kind.environments ? ["environment=*"] : []), ...(create ? ["create=true"] : []), ...(dryRun ? ["dryRun=true"] : [])].join("&");
  return `/v1/${reef.name}/${kind.plural}/${name}${asks && `?${asks}`}`;
};
export const objectAt = (reef, kind, object) => `/v1/${reef.name}/${kind.plural}/${isGiven(object, kind) ? GIVEN.address(object) : metaName(object)}${kind.scoped || isGiven(object, kind) ? `?environment=${runsIn(object, kind) ?? ""}` : ""}`;
// Whether a hash is the Reef's own address, with no kind: #/scm or #/scm/.
const isReefs = (hash, reef) => hash === `#/${reef.name}` || hash === `#/${reef.name}/`;
const isScoped = (reef, tab) => Boolean(reef.kinds.find((kind) => kind.plural === tab)?.scoped);
// name: idOf's, whose Environment is a step of its own; view: the opened item's tab (#4867), none for its first.
const VIEW = /^[a-z][a-z0-9-]{0,62}$/;
export const hashFor = (reef, tab, name = "", view = "") => `#/${reef.name}/${tab}${name ? `/${(isScoped(reef, tab) ? name.split("/") : [name]).map(encodeURIComponent).join("/")}${view ? `?tab=${view}` : ""}` : ""}`;

// The tab and the item a hash names, and the opened item's own tab when it says one, null when it is not of this Reef's screen. The Reef's own address is its first kind's.
export function placeOf(address, reef) {
  const [hash, query = ""] = String(address || "").split("?");
  if (isReefs(hash, reef)) {
    return { tab: reef.kinds[0].plural, name: "" };
  }
  const found = /^#\/([a-z0-9-]+)\/([a-z0-9-]+)(?:\/([^/]+)(?:\/([^/]+))?)?\/?$/.exec(hash || "");
  if (!found || found[1] !== reef.name || !reef.kinds.some((kind) => kind.plural === found[2]) || (found[4] && !isScoped(reef, found[2]))) {
    return null;
  }
  try {
    const view = new URLSearchParams(query).get("tab");
    return { ...(found[3] && matches(VIEW, view) ? { view } : {}), tab: found[2], name: [found[3] || "", ...(found[4] ? [found[4]] : [])].map(decodeURIComponent).join("/") };
  } catch {
    return null; // a broken escape
  }
}

// By the id of a kind that has one: its NAME alone may be two objects'. No command takes an Environment, so of a kind in one it is the list's, but for an
// object whose piece knows the command's flags.
export const commandFor = (kind, verb, object) => (flagged(object, kind) ? `nereus ${kind.command} ${verb} ${flagged(object, kind).flags(object)}` : kind.scoped ? `nereus ${kind.command} list` : `nereus ${kind.command} ${verb} ${shellWord(kind.identified ? metaName(object) : nameShown(object, kind))}`);

// A command an item's contract declares (#4867): of the object, or the list of another of its Reef's kinds; null for a kind it does not have.
const runOf = (reef, kind, object) => (verb, plural) => {
  if (verb !== "list") {
    return commandFor(kind, verb, object);
  }
  const listed = plural ? reef?.kinds.find((each) => each.plural === plural) : kind;
  return listed ? `nereus ${listed.command} list` : null;
};

// The object as the API gave it, but the fields' bookkeeping, which nobody reads.
export function yamlOf(object) {
  const { managedFields, ...metadata } = isObject(object.metadata) ? object.metadata : {};
  return `${yamlLines({ ...object, metadata }, "", ["apiVersion", "kind", "metadata", "spec", "status"]).join("\n")}\n`;
}

// ---- The element.

// The filter of what is in no Environment: no Environment's name.
const NOWHERE = "-";
const UNSEEN = "?";
// What an object of a kind in an Environment is filtered by.
const groupOf = (object, kind) => placeIn(object, kind) ?? (unseen(object) ? UNSEEN : NOWHERE);
// The tabs every opened item in tabs has (#4867); the others come from what its Reefs declare.
const OVERVIEW = "overview";
const DETAILS = "details";
const SORT_KEYS = ["name", "state", "created"];
const sortKeysOf = (kind) => SORT_KEYS.filter((key) => key !== "state" || !kind.stateless);
const WAIT_MS = 15000;
// After this, a list still on its way is said.
const MOMENT_MS = 1000;
// How often, and how many times, what is being deleted is read again until it is gone, and what is Pending until it is not (#4833).
const FOLLOW_MS = 3000;
const FOLLOWS_MOST = 40;
// After this, a right to create that could not be asked is asked once more: nothing says why the + is away.
const AGAIN_MS = 4000;
// From this width an item's own cards stand beside what it holds.
const ROOMY = 760;
const itemsIn = (found) => found.body.items.filter((each) => typeof metaName(each) === "string");
// Those a new object may name: one being deleted is none.
const standing = (found) => itemsIn(found).filter((each) => !valueAt(each, ".metadata.deletionTimestamp"));

// A form another Reef's screen led to, opened once that kind's list is in and the person may: { hash, path, start }, start what its boxes begin with.
let wanted = null;

// The portal's loader (screens.js) creates it and sets api, lang, reef (declarationOf's), clock (Settings', a function) and
// trail (back.js, for the way back on a phone), admin, a function that says whether the person is an administrator, and reefs, one
// that gives every Reef's declaration, for what an item points at and what uses it; place, one that gives whose a new object is
// (context.js placeOf), owners, one that gives the path of each owner the person reads (pathsOf), and calls rescope() when either changes; ownersNow, a promise of them by a tree read now, null when it was not read; ownersDue, told that the screen is read again; placeGone, one that reads the bar's places again. With no trail nothing is routed: the screen keeps its place to itself, as
// on the NDS's page, and start names the tab and the item it opens on.
class ReefElement extends (globalThis.HTMLElement ?? class {}) {
  #ui = { tab: "", name: "", view: "", query: "", nereid: "", environment: "", sort: SORT_DEFAULT, closed: false };
  #lists = new Map();
  // The lists of other Reefs' kinds that an open item needs, by address: { items, refused, failed, slow, turn }.
  #others = new Map();
  #live = { on: false, updated: null, reading: false, failed: false };
  #turn = 0;
  #parts = null;
  // What the item's header and its cards were drawn from.
  #drawn = { head: "", cards: "" };
  #leaving = [];
  // can-i's answers by question: { value, names, pending, again, last }, names the objects a new one may be made of, again for one to ask anew at the next draw, last for one asked by
  // itself after a failure, which is not repeated.
  #rights = new Map();
  // The form or the dialog of a write is open, or its answer on its way: one at a time.
  #asking = false;
  // What the API agreed to delete and a read may still hold, by address: { kind, name, shown, object, rows, told, left }.
  #going = new Map();
  // What a piece asked and its object has not answered yet.
  #asked = new Map();
  // What is Pending in the lists in sight, by kind and uid: one that stays so is let go of, and never followed again.
  #pending = new Map();
  #follow = null;
  // The card of a piece that reads by itself (a Table's rows), of the open item alone: { key, card }.
  #own = null;
  // The view of a piece that took the item's pane (a Room's messages live): { key, id, view }.
  #view = null;
  // How many reads of the lists were answered.
  #answers = 0;
  // What the person opened whole in the open item's cards, and the item it is of.
  #opened = { of: "", what: new Set() };
  // Whether the screen has the whole window, while a view is open (full.js, #4484); and the view the browser's history asks for
  // (a reload, or forward), { id, of }, until its object is read and the person may; of is that object, when it is known.
  #full = false;
  #wants = null;
  // A table per kind (#4694), by its plural, with what it is drawn from: { key, table, context, open }.
  #tables = new Map();
  // The item the last draw showed, { tab, id }, to tell one opened, closed or stepped to.
  #was = null;
  // The opened item's buttons, which the shell draws over a table's item: [{ id, label, icon, danger, run(from) }].
  #commands = [];
  // The commands of its panel Commands (#4867): [{ title, line, command, comment }].
  #runs = [];
  #runsOf = "";
  // What a dialog just made, marked in the list until an item opens (#4872): { tab, name, word }, and uid for one the list names otherwise (#freshId).
  #fresh = null;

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
      listen(view, "hashchange", (event) => {
        if (wanted && wanted.hash !== view.location.hash) {
          wanted = null;
        }
        // By the address left: the arrow empties the name before its move lands here.
        const was = event.oldURL && placeOf(new URL(event.oldURL).hash, this.reef)?.name;
        if (this.#route()) {
          this.#draw();
          // Back on the list from an item: what it says may be of before that item was opened, or made.
          if (was && !this.#ui.name && this.#seen()) {
            this.#read();
          } else {
            this.#followOn();
          }
        }
      });
      // Shown again from the menu, or the page itself back from the background: read again.
      listen(this, "nereus-screen-shown", () => {
        this.#route(true);
        this.#askAgain(() => true);
        this.#draw();
        this.#read();
      });
      listen(this.ownerDocument, "visibilitychange", () => this.ownerDocument.visibilityState === "visible" && this.#seen() && this.#read());
    }
    this.#read();
  }

  disconnectedCallback() {
    this.#leaving.splice(0).forEach((stop) => stop());
    this.ownerDocument.defaultView.clearTimeout(this.#follow);
    this.#keepOwn("");
    this.#endView();
    this.#drawn = { head: "", cards: "" };
  }

  set lang(value) {
    this.setAttribute("lang", value);
    if (this.#parts) {
      this.#drawn = { head: "", cards: "" };
      this.#draw();
    }
  }

  get lang() {
    return this.getAttribute("lang") || "en";
  }

  // The frame the shell draws the refresh line in (refresh.js).
  // None while a view has the item's pane: it says itself how live it is.
  get liveFrame() {
    return this.#parts && !this.#view && this.#parts.split;
  }

  // The bar's place changed: what was answered at the ones left is forgotten, so back there it is asked anew, with no + until the
  // answer. An open form keeps the place it shows.
  rescope() {
    const now = JSON.stringify(creationQuestion(this.reef, this.#kind(), this.#place()));
    for (const key of [...this.#rights.keys()].filter((each) => each !== now)) {
      const { verb, owner } = JSON.parse(key);
      if (MAKING.includes(verb) && owner) {
        this.#rights.delete(key);
      }
    }
    if (this.#seen()) {
      this.#draw();
    }
  }

  // The same Reef as the API answers it now (#4550): who looks after its kinds and what its contract declares. An open form goes on
  // with the kind it was opened for.
  revise(reef) {
    const [had, now] = [this.reef, reef].map((each) => JSON.stringify(each));
    if (had === now) {
      return;
    }
    const contract = (each) => JSON.stringify({ ...each, kinds: each.kinds.map(({ served, unserved, nereids, ...rest }) => rest) });
    const plurals = (each) => each.kinds.map((kind) => kind.plural).join();
    const [redeclared, others] = [contract(reef) !== contract(this.reef), plurals(reef) !== plurals(this.reef)];
    this.reef = reef;
    if (!this.#kind()) {
      this.#endView();
      this.#ui = { ...this.#ui, tab: reef.kinds[0].plural, name: "", query: "", nereid: "", environment: "", closed: false };
    }
    if (redeclared) {
      this.#drawn = { head: "", cards: "" };
    }
    // Out of sight it is drawn, and its lists are read, once it is shown again.
    if (this.#seen()) {
      this.#draw();
      if (others) {
        this.#read();
      }
    }
  }

  // The shell's tabs row.
  tab(id) {
    if (this.#kinds().some((kind) => kind.plural === id)) {
      this.#go(id, "");
    }
  }

  // The shell's back arrow, on an item alone.
  back() {
    if (this.#view) {
      this.#leaveView();
    } else {
      this.#close();
    }
  }

  // The shell's answers (full.js): the window given or taken back, and the view the history leads to, "" when back left it.
  full(on) {
    if (this.#view && on !== this.#full) {
      this.#full = on;
      this.#view.view.full?.(on);
      this.#declare(this.#chosen());
    }
  }

  step(id) {
    this.#wants = null;
    if (!id && this.#view) {
      this.#leaveView();
    } else if (id && this.#view?.id !== id) {
      this.#wants = { id, of: this.#ui.name ? [this.#ui.tab, this.#ui.name].join() : "" };
      this.#draw();
    }
  }

  // The bar's search while a view that has one of its own is open.
  find() {
    this.#view?.view.find?.();
  }

  // The person's own refresh, from the shell's line or a phone's pull: a table's rows take the sort's order again.
  refresh() {
    return this.#read({ person: true });
  }

  // Reads every kind's list, for the tabs' counts too. What is on screen stays until the answers are in, and stays as it is
  // when a read fails (NDS RL3, RL5); a refusal is an answer.
  async #read({ person = false } = {}) {
    const turn = ++this.#turn;
    this.#live = { ...this.#live, reading: true };
    this.ownersDue?.();
    this.#askAgain((right) => right.failed);
    this.#draw();
    if (this.#others.size) {
      this.#relate(true);
    }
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
        this.#lists.set(plural, found.ok ? { items: itemsIn(found) } : { refused: true });
      }
    }
    this.#live = { ...this.#live, reading: false, failed, updated: failed ? this.#live.updated : Date.now() };
    this.#answers += failed ? 0 : 1;
    const left = this.#settleGoing();
    this.#settleRoute();
    if (person) {
      this.#tables.forEach(({ table }) => table.sorted());
    }
    this.#draw(left);
    if (left) {
      this.#focusAfter(left);
    }
  }

  // Reads the lists of other Reefs' kinds the open item needs, once each, or all again. One the person may not read names
  // nothing; one that fails is no failure of this screen: its card says so, and what an earlier read gave stays.
  async #relate(again = false) {
    const needed = relatedOf(this.reef, this.#kind(), this.#around().reefs).map((each) => ({ ...each, path: addressOf(each.reef, each.kind) }));
    // Read again, the lists of a tab not in sight are forgotten: the next item that needs one reads it.
    for (const path of again ? [...this.#others.keys()].filter((held) => !needed.some((each) => each.path === held)) : []) {
      this.#others.delete(path);
    }
    const due = needed.filter(({ path }) => again || !this.#others.has(path));
    const reads = due.map(async ({ path }) => {
      const held = this.#others.get(path) || {};
      const turn = (held.turn || 0) + 1;
      this.#others.set(path, { ...held, turn });
      const found = await asked(() => this.api.get(path), { url: path }, WAIT_MS);
      if (this.#others.get(path)?.turn === turn) {
        const now = found.ok && Array.isArray(found.body.items) ? { items: itemsIn(found) } : found.status === 403 ? { refused: true } : { items: held.items, refused: held.refused, failed: true };
        this.#others.set(path, { ...now, turn });
      }
    });
    const slow = this.ownerDocument.defaultView.setTimeout(async () => {
      for (const path of due.map((each) => each.path).filter((each) => this.#others.has(each))) {
        this.#others.set(path, { ...this.#others.get(path), slow: true });
      }
      await released(this.ownerDocument);
      this.#draw();
    }, MOMENT_MS);
    await Promise.all(reads);
    this.ownerDocument.defaultView.clearTimeout(slow);
    if (due.length) {
      await released(this.ownerDocument);
      this.#draw();
    }
  }

  #around() {
    const reefs = this.reefs ? this.reefs() : [this.reef];
    const held = (name, plural) => {
      const target = targetOf({ to: `${name}/${plural}` }, reefs);
      return (name === this.reef.name ? this.#lists.get(plural) : target && this.#others.get(addressOf(target.reef, target.kind))) || {};
    };
    return {
      reefs,
      has: (reef, plural) => Boolean(targetOf({ to: `${reef}/${plural}` }, reefs)),
      items: (reef, plural) => held(reef, plural).items || null,
      state: (reef, plural) => {
        const { items, refused, failed, slow } = held(reef, plural);
        return items ? "read" : refused ? "refused" : failed ? "failed" : slow ? "slow" : "waiting";
      },
    };
  }

  // ---- What is shown.
  #kinds() {
    return this.reef.kinds;
  }

  #kind() {
    return this.#kinds().find((kind) => kind.plural === this.#ui.tab);
  }

  #context() {
    return { lang: this.lang, clock: this.clock ? this.clock() : {}, owners: this.owners ? this.owners() : {}, called: (field, value) => calledBy(field, value, this.#around()) };
  }

  // The paths of the owners for a sheet that says whose an object is: by a tree read now, since a Project may have been renamed and
  // another given its name. None, so the owner shows by its id, when that is not read in a moment.
  async #ownersNow(object) {
    if (!this.ownersNow || !valueAt(object, ".spec.owner")) {
      return this.#context().owners;
    }
    const late = new Promise((done) => this.ownerDocument.defaultView.setTimeout(() => done(null), MOMENT_MS));
    return (await Promise.race([this.ownersNow().catch(() => null), late])) || {};
  }

  // Whether the item a sheet was asked for is still the one open: the person may have gone elsewhere while it was read.
  // One deleted from the table is still in it, with none open.
  #stays(object) {
    const [kind, open] = [this.#kind(), this.#chosen()];
    const here = open ? [open] : this.#parts.frame.table() ? this.#list().items || [] : [];
    return this.#seen() && here.some((each) => idOf(each, kind) === idOf(object, kind));
  }

  #list() {
    return this.#lists.get(this.#ui.tab) || {};
  }

  #seen() {
    return !this.closest("[hidden]");
  }

  // The sort chosen, kept from tab to tab; by state on a kind that has none, the first one.
  #sort() {
    return sortKeysOf(this.#kind()).includes(this.#ui.sort.key) ? this.#ui.sort : SORT_DEFAULT;
  }

  #sorted() {
    const [kind, context, { key, dir }] = [this.#kind(), this.#context(), this.#sort()];
    // By its name, then by its Environment, where the shown name begins with this one.
    const name = (each) => (kind.scoped ? `${givenTo(each)?.name ?? metaName(each)} ${placeIn(each, kind) ?? "\uffff"}` : nameShown(each, kind));
    const by = { name, state: (each) => stateOf(each, kind, context).word, created: (each) => Date.parse(valueAt(each, ".metadata.creationTimestamp")) || null }[key];
    return [...(this.#list().items || [])].sort(compare(by, dir, name));
  }

  // The Nereids to choose from, none when one looks after the whole kind.
  #nereids() {
    const all = nereidsOf(this.#kind(), this.#list().items || []);
    return all.length > 1 ? all : [];
  }

  // The Environments to choose from, the empty name first for all, and none when every object is in the same one.
  #environments() {
    const kind = this.#kind();
    const all = kind.scoped ? [...new Set((this.#list().items || []).map((each) => groupOf(each, kind)))].sort() : [];
    return all.length > 1 ? [...all.filter((each) => ![UNSEEN, NOWHERE].includes(each)), ...[UNSEEN, NOWHERE].filter((each) => all.includes(each))] : [];
  }

  // The item open: the one asked for, else, beside its list, the first, unless the person closed it.
  #chosen() {
    const all = this.#list().items || [];
    const asked = this.#ui.name && all.find((each) => idOf(each, this.#kind()) === this.#ui.name);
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
      this.#endView();
      // Opened from the menu: the tab last seen, at its own address, so a link to it can be copied.
      if (opened && this.#seen()) {
        this.#ui = { ...this.#ui, name: "" };
        view.history.replaceState(view.history.state, "", hashFor(this.reef, this.#ui.tab));
      }
      return false;
    }
    const other = place.tab !== this.#ui.tab;
    this.#ui = { ...this.#ui, view: "", ...place, ...(other ? { query: "", nereid: "", environment: "" } : {}), closed: !other && this.#ui.closed && !place.name };
    // Back at another kind's entry: its table as it was left there, which this kind's draw would else write over.
    const [held, kept] = other ? [this.#tables.get(place.tab), this.trail.view(this.#viewOf(place.tab))] : [];
    if (held && kept) {
      held.table.restore(kept);
    }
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
    if (!name || !items || items.some((each) => idOf(each, this.#kind()) === name)) {
      return;
    }
    this.#ui = { ...this.#ui, name: "" };
    if (this.trail && this.#seen()) {
      const view = this.ownerDocument.defaultView;
      view.history.replaceState(view.history.state, "", hashFor(this.reef, tab));
      snack(this, wordsOf(this.lang).gone(said(this.#kind().one, this.lang), name.slice(0, 127)));
    }
  }

  // An item opened by hand, from its row or from another that names it.
  #open(tab, name, view = "") {
    settle(this.#parts.pane);
    this.#go(tab, name, view);
    // Alone on a phone, the item takes the focus the hidden row had; so it does when the row that led to it is gone.
    if (!this.#parts.frame.two() || !this.ownerDocument.activeElement?.isConnected || this.ownerDocument.activeElement === this.ownerDocument.body) {
      this.#parts.pane.focus({ preventScroll: true });
    }
  }

  #go(tab, name, view = "") {
    this.#endView();
    const other = tab !== this.#ui.tab;
    this.#ui = { ...this.#ui, tab, name, view, closed: false, ...(other ? { query: "", nereid: "", environment: "" } : {}) };
    const { location } = this.ownerDocument.defaultView;
    const hash = hashFor(this.reef, tab, name, view);
    if (this.trail && location.hash !== hash) {
      location.hash = hash;
    }
    this.#draw();
  }

  // A tab of the opened item, which takes the address's place: a link to it opens it, and Back leaves the item, not the tab.
  #picked(view) {
    const [chosen, { history }] = [this.#chosen(), this.ownerDocument.defaultView];
    if (!chosen) {
      return;
    }
    const name = idOf(chosen, this.#kind());
    this.#ui = { ...this.#ui, view, name };
    if (this.trail && this.#seen()) {
      history.replaceState(history.state, "", hashFor(this.reef, this.#ui.tab, name, view === OVERVIEW ? "" : view));
    }
    // Where the + makes what the open tab lists, another tab has another +, or none.
    if (this.#givers(this.#kind(), chosen).length) {
      this.#declare(chosen);
    }
  }

  #close() {
    this.#endView();
    const was = this.#chosen();
    const alone = !this.#parts.frame.two();
    this.#ui = { ...this.#ui, name: "", closed: true };
    if (this.trail) {
      this.trail.up(hashFor(this.reef, this.#ui.tab));
    }
    this.#draw();
    const row = was && this.#rowOf(idOf(was, this.#kind()));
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
    const owners = this.#h("div", "nk-chips");
    owners.setAttribute("role", "group");
    owners.setAttribute("aria-label", "Nereid");
    const rows = this.#h("div", "nk-pane-rows");
    // A Reef on the data table has the table's filter over its rows too (#4887), and the others a field of their own.
    const over = TABLE_REEFS.includes(this.reef.name) ? rowsFilter(doc, { lang: () => this.lang, rows, filter: () => this.#heldNow().filter, redraw: () => this.#drawList() }) : null;
    const field = over ? over.node : this.#h("label", "nk-find", this.#h("span", "nk-find-icon", icon(doc, "search")), find);
    const listHead = this.#h("div", "nk-pane-head", field, this.#h("div", "nk-chips", sort), owners);
    const list = this.#h("section", "nk-pane-list", listHead, rows);
    const head = itemHeader(doc, { inWords: false, ids: { facts: `${this.id || `reef-${this.reef.name}`}-facts` } });
    const notice = this.#h("div", "nk-notice");
    head.head.append(notice);
    const body = this.#h("div", "nk-item-body nk-subjects-body");
    const nothing = this.#h("div", "nk-nothing");
    const pane = this.#h("section", "nk-pane-item", head.head, head.bar, body, nothing);
    const tabs = itemTabs(doc, { ids: `${this.id || `reef-${this.reef.name}`}-item`, picked: (id) => this.#picked(id) });
    const split = this.#h("div", "nk-split", list, pane);
    const unserved = this.#h("div", "nk-notice nk-reef-unserved");
    this.replaceChildren(unserved, split);
    this.#parts = { unserved, find: over ? over.input : find, over, sort, owners, listHead, rows, list, head, notice, body, tabs, nothing, pane, split, fold: factsFold(doc, head.facts) };
    this.#parts.frame = splitFrame(split, {
      list: TABLE_REEFS.includes(this.reef.name) ? "table" : undefined,
      onClose: () => this.#close(), onLayout: () => this.#draw(),
      words: () => ({ widen: wordsOf(this.lang).widen, narrow: wordsOf(this.lang).narrow }),
    });
    // A name in the table is a link, which the browser follows; with no address of its own (the NDS's page) the screen does.
    rows.addEventListener("click", (event) => {
      const named = event.target.closest("a[data-kind]");
      if (named && !this.trail) {
        event.preventDefault();
        this.#open(this.#ui.tab, named.dataset.id);
      }
    });
    // The cards are written in the order they are seen, which the width changes.
    measure(pane, [ROOMY], () => this.#drawn.cards && this.#draw());
    find.addEventListener("input", () => {
      this.#ui.query = find.value;
      this.#drawList();
    });
    sort.addEventListener("click", async () => {
      const words = wordsOf(this.lang);
      const picked = await menu(sort, sortMenu(sortKeysOf(this.#kind()), this.#sort(), { fields: words.sortFields, dirNames: words.dirNames }));
      if (picked) {
        this.#ui.sort = nextSort(this.#sort(), picked);
        this.#draw();
      }
    });
  }

  // left: what a read says is gone, for the focus.
  #draw(left = null) {
    if (!this.#parts || !this.isConnected) {
      return;
    }
    const chosen = this.#chosen();
    const turn = this.#turns(chosen);
    // What was just made stays marked while the person is where it was made: on the list, or in the item it was made from (inside).
    this.#fresh = (this.#fresh?.inside ?? "") === this.#keyOf(chosen) ? this.#fresh : null;
    const { frame, split } = this.#parts;
    if (this.#view && this.#view.key !== this.#keyOf(chosen)) {
      this.#endView();
    }
    this.#view?.view.redraw(this.#context());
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
    if (this.#wants) {
      this.#resume(chosen);
    }
    if (chosen) {
      this.#relate();
    }
    this.#own?.card.redraw(chosen);
    turn(left);
    this.#lead();
  }

  // Over a table an item is a screen of its own (#4694, as Roles' are): what a draw that opens, closes or steps to one does with the focus
  // and the scroll. Asked before the draw, which takes what had the focus away; answers what to run after it.
  #turns(chosen) {
    const [doc, { frame, rows, pane, find }] = [this.ownerDocument, this.#parts];
    const [was, now] = [this.#was, { tab: this.#ui.tab, id: chosen ? idOf(chosen, this.#kind()) : "" }];
    this.#was = now;
    if (!frame.table() || !this.#seen() || !was || was.tab !== now.tab || was.id === now.id) {
      return () => {};
    }
    const at = doc.activeElement;
    const listed = rows.contains(at);
    const held = at === doc.body || pane.contains(at) || SHELL.some((id) => doc.getElementById(id)?.contains(at));
    return (left) => {
      if (now.id) {
        pane.scrollTop = 0;
        settle(pane);
        const back = doc.getElementById("app-back");
        if (!was.id && listed) {
          (back?.getClientRects().length ? back : pane).focus({ preventScroll: true });
        }
      } else if (held) {
        // On the name that was open, in sight; on the row in its place when it was deleted here, else on the filter.
        const row = this.#rowOf(was.id) || (left && this.#rowOf(nextRow(left.rows, left.name, this.#rowsNow())));
        (row || (this.#parts.frame.table() && this.#tables.get(now.tab)?.table.rest()) || find).focus({ preventScroll: true });
        row?.scrollIntoView({ block: "nearest" });
      }
    };
  }

  // Opens the form another screen led to, over this one.
  #lead() {
    const [kind, at] = [this.#kind(), wanted];
    if (at && this.#seen() && at.path === addressOf(this.reef, kind) && this.#mayCreate()) {
      wanted = null;
      this.#write(kind, null, this.ownerDocument.getElementById("shell-fab") || this.#parts.pane, this.#place(), at.start);
    }
  }

  // What leads to a new object of the kind a piece needs, null when the person may not make one or it has no form here.
  #leads({ reef: name, plural, start }, object) {
    const target = targetOf({ to: `${name}/${plural}` }, this.#around().reefs);
    if (!this.trail || !target || target.kind.form?.create !== "form" || !this.#may(creationQuestion(target.reef, target.kind, this.#place()), own(start(object), target.kind.form.at?.id))) {
      return null;
    }
    return () => {
      const hash = hashFor(target.reef, plural);
      wanted = { hash, path: addressOf(target.reef, target.kind), start: start(object) };
      this.ownerDocument.defaultView.location.hash = hash;
    };
  }

  // The open item's own card, made anew for another item, spec or language: what the last one read goes with it. One whose piece follows
  // its object (follows) stays over another spec, which redraw(object) gives it.
  #keepOwn(key, make = null, item = "") {
    if ((this.#own?.key ?? "") === key) {
      return;
    }
    this.#own?.card.end();
    this.#own?.card.element.remove();
    this.#own = key ? { key, item, card: make() } : null;
  }

  #ownCard(kind, object, context) {
    const piece = object && kind.pieces.find((each) => each.card && each.shows(object, this.#around()));
    // The same item in another language: its card takes over what the last one had to say.
    const item = piece ? JSON.stringify([piece.id, kind.plural, metaName(object), valueAt(object, ".metadata.uid")]) : "";
    const kept = piece && this.#own?.item === item ? this.#own.card.kept?.() : null;
    this.#keepOwn(piece ? JSON.stringify([kind.plural, metaName(object), valueAt(object, ".metadata.uid"), piece.follows ? null : object.spec, context.lang, context.clock]) : "", () => piece.card(object, {
      h: (...all) => this.#h(...all), doc: this.ownerDocument, api: this.api, lang: this.lang, cli: wordsOf(this.lang).command,
      clock: context.clock, answers: () => this.#answers, reread: () => this.#read(), changed: () => this.#draw(), signin: () => this.dispatchEvent(new CustomEvent("nereus-signin", { detail: {} })),
      time: (value) => asTime(value, context), ask: () => this.#leads(piece.needs, object),
      path: objectAt(this.reef, kind, object), may: () => this.#answered(piece, object), items: (reef, plural) => this.#around().items(reef, plural),
      state: (reef, plural) => this.#around().state(reef, plural), label: (reef, plural) => this.#called(reef, plural), link: (hash, text) => this.#opens(hash, text),
      ...(piece.follows ? { kit: { confirm, field, legend, sheet }, again: () => this.#read(), say: (line) => snack(this, line), kept } : {}),
      ...(piece.gives ? this.#giving(piece.gives) : {}),
    }), item);
  }

  // What a card needs of the kind whose objects it lists and makes (gives, <reef>/<kind>): its lists' states, a row that opens one, and
  // the form of its own piece, which starts with this item. No form while nothing looks after that kind.
  #giving(gives) {
    const { reef, kind } = targetOf({ to: gives }, this.#around().reefs);
    return {
      state: (...of) => this.#around().state(...of), served: kind.served,
      row: (each, { title, lines }) => this.#linkRow({ icon: "lock", title, lines, hash: hashFor(reef, kind.plural, idOf(each, kind)), state: stateOf(each, kind, this.#context()) }, "given"),
      give: (start, from) => this.#make(makerOf(kind), kind, null, from, { reef, start }),
    };
  }

  // ---- A piece's view in the item's pane, which hides the item's own (app.css, data-live) until the person leaves it.
  #keyOf(object) {
    return object ? JSON.stringify([this.#ui.tab, idOf(object, this.#kind()), valueAt(object, ".metadata.uid")]) : "";
  }

  #fill(piece, kind, object) {
    this.#endView();
    const view = piece.view({
      h: (...all) => this.#h(...all), doc: this.ownerDocument, api: this.api, ...this.#context(), path: objectAt(this.reef, kind, object), name: nameShown(object, kind), items: (reef, plural) => this.#around().items(reef, plural),
      leave: () => this.#leaveView(), changed: () => this.#view && this.#declare(this.#chosen()),
      signin: () => this.dispatchEvent(new CustomEvent("nereus-signin", { detail: {} })), full: (on) => this.full(on),
    });
    this.#view = { key: this.#keyOf(object), id: piece.id, view };
    this.#parts.pane.dataset.live = "";
    this.#parts.pane.append(view.node);
    view.start();
    this.#draw();
  }

  // Opens again the view the history holds, once can-i answered; one that cannot open leaves its step as a view closed at once does.
  #resume(object) {
    const kind = this.#kind();
    // Another object was chosen meanwhile: the view is not its own.
    const here = [this.#ui.tab, object ? idOf(object, kind) : this.#ui.name].join();
    this.#wants.of = this.#wants.of || (object ? here : "");
    const other = this.#wants.of && here !== this.#wants.of;
    const piece = object && !other && kind.pieces.find((each) => each.view && each.id === this.#wants.id && each.offered(object));
    const may = piece ? this.#answered(piece, object) : this.#reads() && !other ? "asked" : "no";
    if (may === "yes") {
      this.#wants = null;
      this.#fill(piece, kind, object);
    } else if (may === "no") {
      const step = this.#wants.id;
      this.#wants = null;
      this.dispatchEvent(new CustomEvent("nereus-heading", { detail: { step } }));
      this.dispatchEvent(new CustomEvent("nereus-heading", { detail: { step: null } }));
    }
  }

  #endView() {
    this.#full = false;
    if (this.#view) {
      const { view } = this.#view;
      this.#view = null;
      delete this.#parts.pane.dataset.live;
      view.stop();
      view.node.remove();
    }
  }

  #leaveView() {
    const { id } = this.#view;
    this.#endView();
    this.#draw();
    (this.#barButton(id) || this.#parts.pane).focus({ preventScroll: true });
  }

  // A kind nothing looks after: its objects stay in sight, and the notice says why they do not move (owner, 2026-12-24).
  #drawUnserved() {
    const [words, kind, { unserved }] = [wordsOf(this.lang), this.#kind(), this.#parts];
    unserved.hidden = kind.served || this.#reads() || Boolean(this.#list().refused);
    // The API gives what is missing to who may read it (#4549); an older one gives none, and an administrator is told to ask nobody.
    const admin = Boolean(kind.unserved) || Boolean(this.admin && this.admin());
    const now = unserved.hidden ? "" : JSON.stringify([this.lang, kind.plural, admin, kind.unserved]);
    if (now === (unserved.dataset.shown || "")) {
      return;
    }
    unserved.dataset.shown = now;
    unserved.replaceChildren();
    if (!now) {
      return;
    }
    const many = said(kind.title, this.lang);
    if (!admin) {
      unserved.append(this.#h("span", "", words.unserved(many)));
      return;
    }
    // The API says which of the two is missing, and each command whole (#4549).
    const { missing, none, steps } = kind.unserved || { steps: [] };
    const nobody = none ? `${words.unservedAdmin(many)} ${words.ownNereid}` : words.unservedAdmin(many);
    const [line, runs] = (steps.length && { mandate: [words.noMandate, words.give], ready: [words.notReady, words.whyNot] }[missing]) || [() => nobody, words.install];
    const show = (nereid) => (steps.length > 1 ? `${words.command.show}: ${nereid}` : words.command.show);
    unserved.append(
      this.#h("span", "", line(steps.map((each) => each.nereid))),
      ...steps.map(({ nereid, command }) => commandButton(this.ownerDocument, command, { words: { ...words.command, show: show(nereid), runs, shows: runs } })),
      ...(none ? [outsideLink(this.ownerDocument, OWN_NEREID, words.writeNereid)] : []),
    );
  }

  #reads() {
    const { items, refused, failed } = this.#list();
    return !items && !refused && !failed;
  }

  // What the shell draws: the path, the back arrow, the tabs with their counts the refresh line, and Create, for who may.
  #declare(chosen) {
    const words = wordsOf(this.lang);
    const title = said(this.#kind().title, this.lang);
    const { frame } = this.#parts;
    // An item over a table: the shell has its buttons and the ones beside it, and no tab, which are the list's.
    const alone = Boolean(chosen) && frame.table();
    const from = alone && !this.#view && this.trail ? this.#tables.get(this.#ui.tab)?.table.ids() || [] : [];
    const named = (id) => (this.#list().items || []).find((each) => idOf(each, this.#kind()) === id);
    this.dispatchEvent(new CustomEvent("nereus-heading", {
      detail: {
        title: chosen ? nameShown(chosen, this.#kind()) : "",
        back: chosen && !frame.two() ? (this.#view && alone ? words.to : words.back)(this.#view ? nameShown(chosen, this.#kind()) : title) : false,
        // Alone on a phone, a view and an item in tabs have the tabs' place too; and nothing is created from them.
        tabs: alone || ((this.#view || this.#tabbed(chosen)) && !frame.two()) ? [] : this.#kinds().map((kind) => ({ id: kind.plural, label: said(kind.title, this.lang), count: (this.#lists.get(kind.plural)?.items || { length: null }).length })),
        tab: this.#ui.tab,
        actions: this.#view ? [] : [...this.#gives(chosen).map((each) => ({ id: each.id, label: each.label(this.lang), icon: each.icon })), ...(this.#tabbed(chosen) && !frame.two() ? [] : this.#makes())],
        list: frame.table() ? "table" : "rows",
        // An item in tabs (#4867) has its name and its buttons in its own header; the bar has its kind's name, refresh and Commands.
        item: this.#tabbed(chosen) ? { kind: title, commands: this.#runs.length > 0 } : null,
        room: !chosen && Boolean(this.#kind().levels),
        commands: alone && !this.#view && !this.#tabbed(chosen) ? this.#commands.map(({ id, label, icon: glyph, danger }) => ({ id, label, icon: glyph, danger })) : [],
        stepper: alone ? stepperIn(from, idOf(chosen, this.#kind()), (id) => hashFor(this.reef, this.#ui.tab, id), (id) => nameShown(named(id), this.#kind())) : null,
        live: this.#view ? this.#view.view.live() : this.#live,
        // A view is a step of its own, which back leaves; it alone offers the whole window, and a search in the bar's place.
        full: this.#view?.view.full ? (this.#full ? "on" : "off") : null,
        step: this.#view ? this.#view.id : null,
        find: this.#view?.view.find ? this.#view.view.finds() : null,
      },
    }));
  }

  // Whether the item is drawn in tabs: of a kind that declares its sentence, while no view has its pane.
  #tabbed(object) {
    return Boolean(object && this.#kind().levels && !this.#view);
  }

  // What may be made here, one list for both: the shell's + and, over a table, its button.
  #makes() {
    const kind = this.#kind();
    return this.#mayCreate() ? [{ id: "create", label: this.#giver(kind)?.label(this.lang) || makerOf(kind)?.fresh(this.lang) || formWords(this.lang).create(said(kind.one, this.lang)), icon: "add" }] : [];
  }

  // What makes a kind's objects from its list, each given to a Workload (a Token, #3746).
  #giver(kind) {
    return giverOf(this.reef.name, kind.plural);
  }

  // What the open item gives a Workload (#3741, credential-form.js), for who may: a Topic's Reader, a Queue's Writer. The API asks for every right of it.
  #givers(kind, object) {
    return object ? GIVERS.filter((each) => each.from === `${this.reef.name}/${kind.plural}` && targetOf({ to: each.gives }, this.#around().reefs)?.kind.served && this.#mayAll(each.questions)) : [];
  }

  // Those of the shell's +, which a phone has: of an item in tabs, the one whose objects the open tab lists. Over a table it is a button, of that tab or of the bar.
  #gives(chosen) {
    return this.#parts.frame.table() ? [] : this.#givers(this.#kind(), chosen).filter((each) => !this.#tabbed(chosen) || this.#ui.view === each.plural);
  }

  // ---- The list.
  #blank(name, title, text = "", action = null) {
    return this.#h("div", "nk-empty", this.#h("span", "nk-empty-icon", icon(this.ownerDocument, name)), this.#h("h2", "nk-empty-title", title), text ? this.#h("p", "nk-empty-text", text) : null, action);
  }

  #drawList() {
    const [doc, words, kind, context] = [this.ownerDocument, wordsOf(this.lang), this.#kind(), this.#context()];
    const { find, over, sort, owners, listHead, rows, list, frame } = this.#parts;
    const { items, refused, failed } = this.#list();
    const tabled = frame.table() && this.#tableOf(kind);
    const [many, one] = [said(kind.title, this.lang), said(kind.one, this.lang)];
    const { key, dir } = this.#sort();
    list.setAttribute("aria-label", words.list(many));
    if (!over) {
      find.placeholder = words.filter(many);
      find.setAttribute("aria-label", find.placeholder);
      if (find.value !== this.#ui.query) {
        find.value = this.#ui.query;
      }
    }
    sort.replaceChildren(words.sort(words.sortFields[key]), icon(doc, dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sort.setAttribute("aria-label", words.sortLabel(words.sortFields[key], words.dirNames[dir]));
    // A kind in an Environment is filtered by it, and any other by its Nereids: one row of chips.
    const by = kind.scoped ? ENVIRONMENT : "nereid";
    const nereids = kind.scoped ? [] : this.#nereids();
    const choices = kind.scoped ? this.#environments() : nereids;
    const chipName = (name) => ({ [NOWHERE]: words.nowhere, [UNSEEN]: words.unseen })[name] ?? name;
    // One that is gone since it was chosen filters nothing.
    const chosen = choices.includes(this.#ui[by]) ? this.#ui[by] : "";
    const [nereid, environment] = kind.scoped ? ["", chosen] : [chosen, ""];
    // A table is sorted by its headers.
    sort.parentNode.hidden = Boolean(tabled);
    owners.hidden = Boolean(tabled) || !choices.length;
    owners.replaceChildren(...(choices.length ? ["", ...choices] : []).map((name) => {
      const chip = this.#h("button", "nk-chip", chipName(name) || words.all);
      chip.dataset.id = `${by}-${name}`;
      chip.setAttribute("aria-pressed", String(name === chosen));
      chip.addEventListener("click", () => {
        this.#ui[by] = name;
        this.#draw();
      });
      return chip;
    }));
    // How many rows the filter leaves, of all: none of a list that is not there.
    let counted = [];
    listHead.hidden = !this.#reads() && !(items && (items.length || tabled));
    if (tabled && (this.#reads() || items)) {
      this.#drawTable(tabled, kind, context);
    } else if (this.#reads()) {
      rows.replaceChildren(...["placeholder", "another-one", "third-item"].map((name) => this.#h("div", "nk-pane-row", this.#h("span", "nk-pane-row-tile"), this.#h("span", "nk-pane-row-name", name), this.#h("span", "nk-pane-row-meta", "one line of its facts"))));
    } else if (refused) {
      rows.replaceChildren(this.#blank("lock", words.refused(many)));
    } else if (!items && failed) {
      rows.replaceChildren(this.#blank("attention", words.failed(many), words.failedText, this.#button(words.retry, () => this.#read())));
    } else if (!items.length) {
      rows.replaceChildren(this.#blank(this.reef.icon, words.none(many), said(kind.empty, this.lang)));
    } else {
      const open = this.#chosen();
      const filter = over && this.#heldNow().filter;
      const chosenIn = (each) => (!nereid || valueAt(each, ".status.nereid") === nereid) && (!environment || groupOf(each, kind) === environment);
      const found = this.#sorted().map((each) => ({ each, name: nameShown(each, kind), state: stateOf(each, kind, context), meta: metaPieces(each, kind, context, nereids.length > 0) }))
        .filter(({ each, name, state, meta }) => chosenIn(each) && (filter ? filter.keeps(each) : this.#matches(each, name, state, textOfPieces(meta))));
      rows.replaceChildren(...(found.length ? found.map((row) => this.#row(row, row.each === open)) : [this.#h("p", "nk-pane-none", words.noMatch(many, one, chipName(chosen)))]));
      counted = [found.length, items.filter(chosenIn).length];
    }
    if (!tabled) {
      over?.draw(...counted);
    }
  }

  // Whether the filter's words leave an object. Its owner's id too, as a YAML or the CLI gives it: the row shows the path.
  #matches(each, name, state, meta) {
    return `${name} ${state ? state.word : ""} ${meta} ${valueAt(each, ".spec.owner.id") ?? ""}`.toLowerCase().includes(this.#ui.query.trim().toLowerCase());
  }

  // The name a kind's table is kept by in the browser's entry.
  #viewOf(plural) {
    return `reef ${this.reef.name}/${plural}`;
  }

  // ---- The list as a table (#4694). One per kind, kept while the screen is, so its sort, page and ticks are there on the way back; a
  // contract that changed makes another, which goes on from it. The first starts as the browser's entry kept it (NDS NV7).
  #tableOf(kind) {
    const { plural } = kind;
    const several = this.#nereids().length > 0;
    const key = JSON.stringify([several, { ...kind, served: null, unserved: null, nereids: null }]);
    const had = this.#tables.get(plural);
    if (had?.key === key) {
      return had;
    }
    const held = { key, table: null, context: this.#context(), open: false };
    const [now, view] = [() => this.#kinds().find((each) => each.plural === plural) || kind, this.#viewOf(plural)];
    const state = (object) => stateOf(object, now(), held.context);
    const within = (reads) => reads && ((object) => reads(object, held.context));
    const missed = (why) => {
      const chip = stateChip(this.ownerDocument, "failed", wordsOf(this.lang).table.notDeleted);
      chip.title = why;
      return [chip];
    };
    held.table = dataTable(this.ownerDocument, {
      kind: plural, fit: true, lang: () => this.lang, idOf: (object) => idOf(object, now()), hrefOf: (object) => hashFor(this.reef, plural, idOf(object, now())),
      act: (id, from, ticked) => (id === "delete" ? this.#deleteTicked(now(), ticked, from) : this.#create(from)),
      things: (n) => this.#things(now(), n),
      // Nothing is ticked of a kind whose contract declares no delete.
      select: kind.deletes.length ? {
        acts: (ticked) => this.#tickedActs(now(), ticked), madeOf: (object) => String(valueAt(object, ".metadata.uid") ?? ""),
        offers: (object) => this.#mayTick(now(), object, held.open),
      } : null,
      columns: [
        { id: "name", label: () => wordsOf(this.lang).name, value: (object) => nameShown(object, now()), wraps: (object) => isGiven(object, now()), marks: (object) => [...this.#freshChip(plural, idOf(object, now())), ...(held.table.why(object) ? missed(held.table.why(object)) : [])] },
        ...columnsOf(kind, several).map((each) => ({
          id: each.id, wide: each.wide, label: () => each.label(held.context), value: within(each.value), text: within(each.text), find: within(each.find),
        })),
        ...(kind.stateless ? [] : [{ id: "state", label: () => wordsOf(this.lang).sortFields.state, value: (object) => state(object)?.word ?? null, chip: (object) => {
          const { key: tone, word } = state(object);
          return stateChip(this.ownerDocument, tone, word);
        } }]),
      ],
      // The table as it is stays in the browser's entry, for a reload.
      onChange: () => {
        if (this.trail && this.#seen() && placeOf(this.ownerDocument.defaultView.location.hash, this.reef)?.tab === plural) {
          this.trail.keepView(view, held.table.state());
        }
      },
    });
    const kept = had ? had.table.state() : this.trail?.view(view);
    if (kept) {
      held.table.restore(kept);
    }
    this.#tables.set(plural, held);
    return held;
  }

  // The table of the kind shown, which its rows are filtered by on a phone, with what its columns read now.
  #heldNow() {
    const held = this.#tableOf(this.#kind());
    held.context = this.#context();
    return held.table;
  }

  #things(kind, n) {
    return wordsOf(this.lang).table.things(n, said(kind.one, this.lang), said(kind.title, this.lang));
  }

  #drawTable(held, kind, context) {
    const { rows, listHead } = this.#parts;
    const [words, { table }] = [wordsOf(this.lang), held];
    const many = said(kind.title, this.lang);
    const open = this.#chosen();
    Object.assign(held, { context, open: Boolean(open) });
    table.draw({
      items: this.#list().items || [], fresh: this.#fresh?.tab === kind.plural ? this.#freshId() : null, current: open && idOf(open, kind), loading: this.#reads(), label: many, actions: this.#makes().map((each) => ({ ...each, main: true })),
      empty: `${words.none(many)}. ${said(kind.empty, this.lang)}`,
    });
    if (table.node.parentNode !== rows) {
      rows.replaceChildren(table.node);
    }
  }

  // Whether the person may delete an object from the table; null until can-i answered. Asked of the rows in sight, never of a list behind
  // an open item; one that is being deleted already is offered nothing.
  #mayTick(kind, object, behind) {
    const asks = this.#deletion(kind, object);
    if (!asks || beforeIds(object, kind)) {
      return false;
    }
    const answers = () => asks.flat().map((each) => this.#rights.get(JSON.stringify(each)));
    const may = behind ? asks.every((each) => [each].flat().some((one) => this.#rights.get(JSON.stringify(one))?.value)) : this.#mayAll(asks);
    return may || (answers().every((each) => each?.known) ? false : null);
  }

  // What the strip offers for the ticked objects, and for how many of them.
  #tickedActs(kind, ticked) {
    const words = wordsOf(this.lang).table;
    const able = ticked.filter((each) => this.#mayTick(kind, each, false)).length;
    return {
      note: able < ticked.length ? words.able(able, ticked.length) : "",
      actions: able ? [{ id: "delete", label: ticked.length === 1 ? deletionWords(this.lang).remove : words.remove(this.#things(kind, able)), icon: "delete", danger: true }] : [],
    };
  }

  #row({ each, name, state, meta }, open) {
    const doc = this.ownerDocument;
    const row = this.#h("button", "nk-pane-row", this.#h("span", "nk-pane-row-tile", icon(doc, this.reef.icon)), this.#h("span", "nk-pane-row-name", name), state && stateChip(doc, state.key, state.word), writeLine(this.#h("span", "nk-pane-row-meta"), meta));
    row.dataset.id = idOf(each, this.#kind());
    row.dataset.kind = this.#kind().plural;
    const chip = this.#freshChip(this.#kind().plural, row.dataset.id);
    row.toggleAttribute("data-fresh", chip.length > 0);
    row.querySelector(".nk-pane-row-name").toggleAttribute("data-wraps", isGiven(each, this.#kind()));
    row.querySelector(".nk-pane-row-name").append(...chip);
    if (open) {
      row.setAttribute("aria-current", "true");
    }
    row.addEventListener("click", () => this.#open(this.#ui.tab, row.dataset.id));
    return row;
  }

  // ---- The item.
  #drawItem(object) {
    const [doc, words, kind, context] = [this.ownerDocument, wordsOf(this.lang), this.#kind(), this.#context()];
    const { head, notice, body, nothing, pane, fold, frame } = this.#parts;
    const one = said(kind.one, this.lang);
    pane.setAttribute("aria-label", words.item(one));
    pane.tabIndex = -1;
    body.hidden = !object;
    nothing.hidden = Boolean(object);
    fold.set(!frame.two());
    // Over a table the shell has its name and its buttons (#4691), and its cards the rest; with no shell (the NDS's page) its head stays.
    const own = frame.table() && Boolean(this.trail);
    const tabbed = Boolean(object && kind.levels);
    pane.toggleAttribute("data-tabs", tabbed);
    head.head.hidden = !object || own || tabbed;
    head.bar.hidden = tabbed;
    this.#ownCard(kind, object, context);
    const card = this.#own?.card;
    const levels = object ? levelsFor(object, kind, context, { unused: Boolean(kind.levels) && (card?.empty ? card.empty() : unusedOf(object, kind, this.reef, this.#around(), context)), reef: this.reef }) : null;
    if (!object) {
      this.#drawn = { head: "", cards: "" };
      const { items, refused } = this.#list();
      const [title, text] = refused || (!items && !this.#reads()) ? [words.unread, words.unreadText] : items && items.length ? [words.pick(one), words.pickText(one)] : [words.nothing, words.nothingText(one)];
      nothing.replaceChildren(this.#h("span", "nk-nothing-icon", icon(doc, this.reef.icon)), this.#h("h2", "", title), this.#h("p", "", text));
      return;
    }
    // The same object drawn again would take the open menu, the focus and a text being selected with it; so what uses it,
    // which comes later, draws the cards alone.
    const around = this.#around();
    const older = beforeIds(object, kind);
    const mayApply = this.#may(editQuestion(this.reef, kind, object));
    const mayEdit = mayApply && !older;
    const may = this.#mayDelete(kind, object);
    const pieces = this.#offered(kind, object);
    const cards = { roomy: pane.dataset.width !== "", gap: gapOf(kind, this.reef, around), used: this.#marked(usedOf(object, kind, this.reef, around, context)), lists: listsOf(object, kind, context), points: pointsOf(object, kind, this.reef, around, context), fields: fieldsOf(object, kind, { ...context, items: around.items }, levels ? ["name", ...levels.alone] : []) };
    cards.own = this.#own?.key;
    cards.mayEdit = mayEdit;
    cards.pieces = kind.pieces.map((each) => [each.id, each.read(object, this.lang, (value, as) => valueOf({ value }, { path: ".value", as }, context))]).filter(([, read]) => read);
    // What to do in the place of an edit is said to who may do it: not to who only reads (the pattern's mockup).
    cards.fixed = isHidden(object, kind) ? words.unseenText : nowhere(object, kind) ? words.away(kind.command) : isGiven(object, kind) && kind.form ? (may ? words.givenStays : null) : older ? (mayApply ? words.byCli(kind.command) : null) : this.#byHand(kind, object) ? words.byCli(kind.command) : mayEdit && kind.note ? said(kind.note, this.lang) : may || !kind.deletes.length ? fixedOf(object, kind, context) : null;
    const acts = [mayEdit ? "edit" : "", ...pieces.map((each) => each.id), may ? "delete" : "", ...this.#givers(kind, object).map((each) => each.id), this.#parts.frame.table() ? "table" : ""].join();
    // The owner as shown, not every path there is; and the facts, where a name may come after the object.
    const facts = factsOf(object, kind, context);
    const state = stateOf(object, kind, context);
    if (levels) {
      const nereid = builtIn(object, kind, "nereid", context);
      cards.levels = levels;
      cards.tabs = this.#tabsOf(object, kind, context, around);
      cards.view = pieces.filter((each) => each.view).map((each) => each.id);
      cards.nereid = nereid && nereidRow(nereid, this.reef, context);
    } else if (own) {
      cards.table = true;
      cards.fields = [...(state ? [{ label: words.sortFields.state, text: state.word, state: state.key }] : []), ...cards.fields,
        ...facts.filter(([label]) => !cards.fields.some((each) => each.label === label)).map(([label, text]) => ({ label, text, href: null }))];
    }
    const by = { lang: context.lang, clock: context.clock, owner: builtIn(object, kind, "owner", context), facts };
    const now = { head: JSON.stringify([kind.plural, by, object, own]), acts, cards: JSON.stringify([kind.plural, by, idOf(object, kind), cards]) };
    const was = this.#drawn;
    this.#drawn = now;
    if (levels) {
      this.#drawTabs({ object, kind, changed: now.cards !== was.cards, redrawn: now.head !== was.head || now.acts !== was.acts, state, mayEdit, may, pieces, cards }, words);
      return;
    }
    if (now.cards !== was.cards) {
      this.#drawCards(cards, words);
    }
    if (now.head === was.head) {
      if (now.acts !== was.acts) {
        this.#drawBar(kind, object, { mayEdit, may, pieces });
      }
      return;
    }
    const name = nameShown(object, kind);
    head.tile.replaceChildren(icon(doc, this.reef.icon));
    head.name.textContent = name;
    head.tags.replaceChildren(...(state ? [stateChip(doc, state.key, state.word)] : []));
    head.line.textContent = kind.name;
    head.say({ close: words.close, back: words.back(said(kind.title, this.lang)) });
    const command = commandFor(kind, "get", object);
    const showYaml = this.#yaml(kind, object, words);
    this.#parts.standard = { yaml: this.#button(words.yaml, showYaml), command: commandButton(doc, command, { compact: true, words: words.command }) };
    this.#parts.shown = [{ id: "yaml", label: words.yaml, icon: "code", run: showYaml }, { id: "command", label: words.cli, icon: "terminal", run: (from) => commandModal(from, command, words.command) }];
    this.#drawBar(kind, object, { mayEdit, may, pieces });
    const pair = (label, value) => [this.#h("dt", "", label), this.#h("dd", "", value)];
    head.facts.replaceChildren(...facts.map(([label, value]) => this.#h("div", "", ...pair(label, value))));
    // Again with the facts in: folded, it says their names.
    fold.set(!frame.two());
    if (!own && notice.parentNode !== head.head) {
      head.head.append(notice);
    }
    // Why it is not Ready, in its Nereid's sentence, after the contract's word; of one being deleted, only what is wrong with it.
    notice.hidden = !explains(state, object);
    notice.dataset.tone = state?.key === "failed" ? "error" : "neutral";
    notice.replaceChildren(this.#h("span", "", state?.why ? this.#h("b", "", `${state.why}. `) : null, state ? state.message : ""));
  }

  #yaml(kind, object, words) {
    return (from) => commandModal(from, commandFor(kind, "get", object), words.command, { yaml: { name: nameShown(object, kind), file: `${metaName(object)}.yaml`, text: yamlOf(object), hint: words.yamlHint }, view: "yaml" });
  }

  // ---- An item in tabs (#4867, nds/patterns/item-tabs, item-tabs.js).
  // A kind's name, by its Reef's contract.
  #called(reef, plural) {
    const target = targetOf({ to: `${reef}/${plural}` }, this.#around().reefs);
    return target ? said(target.kind.title, this.lang) : plural;
  }

  // The tabs between Overview and Details, from what the Reefs declare: the ones the item's own card draws (a Room's), then one for each
  // kind that names it (a Queue's Writers). Each is { id, label, sub, count, line, rows }, rows of the second sort alone.
  #tabsOf(object, kind, context, around) {
    const words = wordsOf(this.lang);
    const own = (this.#own?.card.tabs?.() || []).map(({ node, ...rest }) => rest);
    const naming = namingOf(kind, this.reef, around.reefs).map(({ reef, kind: from }) => {
      const stands = around.state(reef.name, from.plural);
      const field = from.fields.find((each) => each.used && each.to === `${this.reef.name}/${kind.plural}`);
      const users = (around.items(reef.name, from.plural) || []).filter((one) => names(valueAt(one, field.path), object, kind));
      const many = said(from.title, this.lang);
      const line = stands === "read" ? (users.length ? said(field.used, this.lang) : words.none(many)) : { refused: words.refused(many), failed: words.unreadUse }[stands] || words.readsUse;
      return {
        id: own.some((each) => each.id === from.plural) || [OVERVIEW, DETAILS].includes(from.plural) ? `${reef.name}-${from.plural}` : from.plural, label: many, count: stands === "read" ? users.length : null, line, scoped: from.scoped, stateless: from.stateless,
        rows: users.map((each) => ({ name: nameShown(each, from), hash: hashFor(reef, from.plural, idOf(each, from)), where: placeIn(each, from) ?? (unseen(each) ? words.unseen : ""), state: stateOf(each, from, context) })).sort((a, b) => a.name.localeCompare(b.name)),
        gives: `${reef.name}/${from.plural}`,
      };
    });
    return [...own, ...naming.map((each) => ({ ...each, rows: this.#marked(each.rows) }))];
  }

  // The rows of an item's users, each { hash }, with the one just made from this item first and marked.
  #marked(rows) {
    const { inside, tab, name: uid, word } = this.#fresh || {};
    const kind = inside && this.#kinds().find((each) => each.plural === tab);
    const made = kind && (this.#lists.get(tab)?.items || []).find((each) => uid && valueAt(each, ".metadata.uid") === uid);
    const hash = made && hashFor(this.reef, tab, idOf(made, kind));
    const row = hash && rows.find((each) => each.hash === hash);
    return row ? [{ ...row, fresh: word }, ...rows.filter((each) => each !== row)] : rows;
  }

  // A kind's users, a row each: the name opens it.
  #usersOf({ label, line, rows, scoped, stateless }, words) {
    if (!rows.length) {
      return [this.#h("p", "nk-card-foot", line)];
    }
    const heads = [words.sortFields.name, ...(stateless ? [] : [words.sortFields.state]), ...(scoped ? [words.environment] : [])];
    const table = tableOf(this.ownerDocument, label, heads, rows.slice(0, ROWS_MOST).map(({ name, hash, where, state, fresh }) => [
      fresh ? this.#h("span", "nk-itab-made", this.#opens(hash, name), this.#h("span", "nk-fresh", fresh)) : this.#opens(hash, name), ...(stateless ? [] : [state ? stateChip(this.ownerDocument, state.key, state.word) : ""]), ...(scoped ? [where] : []),
    ]));
    table.querySelector(".nk-itab-made")?.closest("tr").setAttribute("data-fresh", "");
    return [table, ...(rows.length > ROWS_MOST ? [this.#h("p", "nk-card-foot", words.more(rows.length - ROWS_MOST))] : [])];
  }

  #drawTabs({ object, kind, changed, redrawn, state, mayEdit, may, pieces, cards }, words) {
    const [doc, { body, tabs }] = [this.ownerDocument, this.#parts];
    const { levels } = cards;
    if (!body.contains(tabs.nodes[0])) {
      body.replaceChildren(...tabs.nodes);
    }
    this.#runsOf = nameShown(object, kind);
    this.#runs = levels.commands.map(({ line, ...rest }) => ({ ...rest, line: line.map((each) => each.text).join("") }));
    const views = pieces.filter((each) => each.view);
    if (redrawn) {
      tabs.head({ name: nameShown(object, kind), state, acts: this.#headActs(kind, object, { mayEdit, may, pieces: pieces.filter((each) => !each.view) }, words) });
    }
    const wrong = state && state.key !== "ready";
    const all = [
      { id: OVERVIEW, label: words.overview, count: null },
      ...cards.tabs,
      { id: DETAILS, label: words.details, count: null, line: levels.message || metaOf(object, kind, this.#context()), alert: state?.key === "failed" ? words.needs : "" },
    ];
    tabs.draw({ tabs: all, tab: this.#ui.view, item: this.#keyOf(object) });
    if (this.#ui.view && !all.some((each) => each.id === this.#ui.view)) {
      // A tab the item does not have: the address is put right, and one that comes back later takes nobody to it.
      this.#picked(OVERVIEW);
    }
    if (!changed && !redrawn) {
      return;
    }
    const spoken = (sentences) => sentences.map((parts) => parts.map((each) => each.text).join("")).join(" ");
    const about = this.#own?.card.about?.();
    const tone = state?.key === "failed" ? "error" : "neutral";
    const why = [levels.why ? `${levels.why}.` : "", levels.message].filter(Boolean).join(" ");
    const fill = (id, ...inside) => tabs.panel(id).replaceChildren(...inside.filter(Boolean));
    fill(OVERVIEW,
      wrong || levels.message ? noticeOf(doc, { tone, title: spoken(levels.sentences), text: why, more: { label: words.see(words.details), run: () => tabs.go(DETAILS, { focus: true }) } }) : null,
      this.#h("div", "nk-itab-overview",
        hubOf(doc, all.slice(1), (id) => tabs.go(id, { focus: true })),
        this.#h("div", "nk-itab-about", this.#h("h2", "", words.what), this.#h("p", "nk-itab-lead", spoken(levels.what)), levels.under ? this.#h("p", "nk-itab-quiet", levels.under) : null, ...(about ? [this.#h("h2", "", about.title), about.node] : []))));
    const nodes = new Map((this.#own?.card.tabs?.() || []).map((each) => [each.id, each.node]));
    cards.tabs.forEach((each, at) => {
      // What watches the item, in the first tab of its own card, which shows the same at rest.
      const act = at === 0 && nodes.size && views.length ? views[0] : null;
      const button = act && { id: act.id, label: act.label(this.lang), icon: act.icon, run: () => this.#fill(act, kind, object) };
      const giver = this.#parts.frame.table() && this.#givers(kind, object).find((one) => one.gives === each.gives);
      const made = giver && { id: giver.id, label: giver.label(this.lang), icon: giver.icon, run: (from) => this.#give(giver, object, from) };
      const head = panelHead(doc, button ? each.sub : made && each.rows.length ? each.line : "", button || made);
      if (made) {
        head.querySelector("button").dataset.variant = "filled";
      }
      fill(each.id, head, ...(nodes.has(each.id) ? [nodes.get(each.id)] : this.#usersOf(each, words)));
    });
    fill(DETAILS, ...this.#detailsOf(cards, { state, why, tone }, words));
  }

  // Edit, and in the more menu Show YAML, then Delete, with what else a piece offers.
  #headActs(kind, object, { mayEdit, may, pieces }, words) {
    const doc = this.ownerDocument;
    this.#drawBar(kind, object, { mayEdit, may, pieces, shown: [{ id: "yaml", label: words.yaml, icon: "code", run: this.#yaml(kind, object, words) }] });
    const button = (id, label, glyph, run, ...inside) => {
      const node = this.#h("button", id === "edit" ? "nk-button nk-itab-edit" : "nk-icon-action", icon(doc, glyph), ...inside);
      node.dataset.act = id;
      node.title = label;
      node.setAttribute("aria-label", label);
      node.addEventListener("click", () => run(node));
      return node;
    };
    const edit = this.#commands.find((each) => each.id === "edit");
    const more = button("more", words.acts, "more", async (from) => {
      const groups = this.#commands.filter((each) => each !== edit);
      const picked = await menu(from, [groups.map(({ id, label, icon: glyph, danger }) => ({ id, label, icon: glyph, danger }))]);
      this.#commands.find((each) => each.id === picked)?.run(from.isConnected ? from : this.#barButton("more") || from);
    });
    more.setAttribute("aria-haspopup", "menu");
    return [edit ? button("edit", edit.label, "edit", edit.run, this.#h("span", "", edit.label)) : null, more].filter(Boolean);
  }

  // Everything else the item is: why it is not Ready, its fields, what it points at, its lists, and what a piece says of it.
  #detailsOf({ fields, nereid, fixed, points, lists, pieces, mayEdit, levels }, { state, why, tone }, words) {
    const doc = this.ownerDocument;
    const pairs = fields.map(({ label, text, href }) => ({ label, value: href ? this.#link(href, text) : text }));
    if (nereid) {
      pairs.splice(fields.at(-1)?.label === words.created ? -1 : pairs.length, 0, { label: words.lookedAfter, value: nereid.hash ? this.#opens(nereid.hash, nereid.title) : nereid.title });
    }
    const opened = this.#openedOf();
    const more = (count) => (count > ROWS_MOST ? [this.#h("p", "nk-card-foot", words.more(count - ROWS_MOST))] : []);
    return [
      why ? noticeOf(doc, { tone, title: state ? [state.word, levels.since].filter(Boolean).join(", ") : "", text: why }) : null,
      pairsOf(doc, pairs),
      fixed ? this.#h("p", "nk-card-foot", fixed) : null,
      points.length ? blockOf(doc, words.points, null, this.#h("div", "nk-list", ...points.slice(0, ROWS_MOST).map((each) => this.#linkRow(each, "points"))), ...more(points.length)) : null,
      ...lists.map((each) => blockOf(doc, each.label, null, each.count
        ? this.#h("ul", "nk-elements", ...each.rows.map(({ name, value }) => this.#h("li", "", this.#h("span", "nk-element-name", name), value ? this.#h("span", "nk-element-value", value) : null)))
        : this.#h("p", "nk-card-foot", each.none), ...more(each.count))),
      ...pieces.map(([id, read]) => {
        const piece = PIECES.find((each) => each.id === id);
        const edit = mayEdit && piece.form ? (from) => this.#editPiece(piece, from) : null;
        const drawn = piece.draw(read, { h: (...all) => this.#h(...all), icon: (name) => icon(doc, name), more, opened, edit }).filter(Boolean);
        const act = drawn.find((each) => each.dataset?.act);
        return blockOf(doc, read.title, act || null, ...drawn.filter((each) => each !== act));
      }),
    ];
  }

  // The item's commands. Edit, Delete and a piece's button come with can-i's answers, a moment after the others, which stay the same buttons: one may
  // have a dialog open that gives the focus back to it.
  #drawBar(kind, object, { mayEdit, may, pieces, shown = null }) {
    const edit = { id: "edit", label: formWords(this.lang).change, icon: "edit", run: (from) => this.#write(kind, object, from) };
    const own = pieces.map((each) => ({ id: each.id, label: each.label(this.lang), icon: each.icon, danger: !each.reads && !each.makes, run: (from) => (each.view ? this.#fill(each, kind, object) : each.reads ? this.#look(each, kind, object, from) : each.makes ? this.#make(each, kind, object, from) : this.#ask(each, kind, object, from)) }));
    const remove = { id: "delete", label: deletionWords(this.lang).remove, icon: "delete", danger: true, run: (from) => this.#delete(kind, object, from) };
    const had = this.ownerDocument.activeElement;
    const gives = shown || !this.#parts.frame.table() ? [] : this.#givers(kind, object).map((each) => ({ id: each.id, label: each.label(this.lang), icon: each.icon, run: (from) => this.#give(each, object, from) }));
    const others = [...gives, ...own.filter((each, at) => pieces[at].leads), ...(mayEdit ? [edit] : []), ...own.filter((each, at) => !pieces[at].leads), ...(may ? [remove] : [])];
    this.#commands = shown ? [...others.filter((each) => each !== remove), ...shown, ...(may ? [remove] : [])] : [...others, ...this.#parts.shown];
    // An item in tabs has them in its own header (#headActs).
    if (shown) {
      return;
    }
    this.#parts.head.act({ item: idOf(object, kind), others, ...this.#parts.standard });
    if (this.#parts.head.bar.contains(had)) {
      had.focus({ preventScroll: true });
    }
  }

  // ---- What the person may do.
  // Whether the person may change an object that its kind's piece has no form for.
  #byHand(kind, object) {
    return Boolean(makerOf(kind)?.unfit?.(object)) && this.#may(questionOf("apply", this.reef, kind, object));
  }

  // A piece may say where its kind's Delete is asked (a Delivery's, at its Workload's owner), in the place of the object's own owner.
  #mayDelete(kind, object) {
    return this.#mayAll(this.#deletion(kind, object)) && !beforeIds(object, kind);
  }

  // The questions of an object's delete, null when there is none to ask.
  #deletion(kind, object) {
    const question = deletionQuestion(this.reef, kind, object);
    const piece = kind.pieces.find((each) => each.deletion);
    // One given to a Workload is deleted as the CLI does, by both rights its create takes.
    return question && (isGiven(object, kind) ? rightsTo("delete", kind.plural) : piece ? piece.deletion(object, this.#around()) : [question]);
  }

  // Whether can-i allows every one of the questions, each asked at once; of one that is a list, any will do. No for none to ask.
  #mayAll(questions) {
    return Boolean(questions) && questions.map((one) => [one].flat().map((each) => this.#may(each)).some(Boolean)).every(Boolean);
  }

  // The pieces whose button an item gets: every right it asks for is there. One that makes objects needs a Nereid, as the + does.
  #offered(kind, object) {
    return kind.pieces.filter((each) => {
      const question = each.offered(object, this.#around()) && (kind.served || !each.makes) ? questionOf(each.verb, this.reef, kind, object) : null;
      return this.#mayAll(question && (each.questions ? each.questions(object, this.#around()) : [question]));
    });
  }

  // What can-i answered to a piece's questions: "yes", "no", "failed", or "asked" while one is on its way.
  #answered(piece, object) {
    const all = piece.questions(object, this.#around());
    if (this.#mayAll(all)) {
      return "yes";
    }
    const held = all.flat().map((each) => this.#rights.get(JSON.stringify(each)));
    return held.some((each) => !each || each.pending) ? "asked" : held.some((each) => each.failed) ? "failed" : "no";
  }

  // Whether can-i allows it, asked once per question; no until the answer, and one that failed is asked again with the next read,
  // with no + meanwhile, though what an item's bar had stays; the +'s own is asked once more before that.
  // data-can-delete says whether every answer is in, for a test before an absence.
  // of: the object it would be made of; with none, any will do.
  #may(question, of) {
    if (!question) {
      return false;
    }
    const key = JSON.stringify(question);
    const held = this.#rights.get(key) || { value: false, names: [], again: true };
    if (held.again) {
      const right = { value: held.value, names: held.names, pending: true, known: Boolean(held.known), last: Boolean(held.last) };
      this.#rights.set(key, right);
      this.dataset.canDelete = "asked";
      const ask = question.of ? this.#offers(question) : asked(() => questionBy(this.api, CAN_I, question), {}, CHECK_FOR);
      ask.then(async (found) => {
        if (this.#rights.get(key) !== right) {
          return;
        }
        Object.assign(right, { pending: false, known: true, failed: !found.ok, value: found.ok ? found.body.allowed === true : right.value && !MAKING.includes(question.verb), names: found.names || [] });
        if (right.failed && MAKING.includes(question.verb) && !right.last) {
          this.ownerDocument.defaultView.setTimeout(() => this.#onceMore(key, right), AGAIN_MS);
        }
        await released(this.ownerDocument);
        this.#draw();
        this.dataset.canDelete = [...this.#rights.values()].some((each) => each.pending) ? "asked" : "known";
      });
    }
    return held.value && (of === undefined || held.names.includes(of));
  }

  // can-i's answer from the list of what a new one may be made of: yes when there is any.
  async #offers(question) {
    const url = creatableAt(question);
    const found = await asked(() => this.api.get(url), { url }, WAIT_MS);
    const names = found.ok && Array.isArray(found.body.items) ? standing(found).map(metaName) : [];
    return { ...found, names, body: { allowed: names.length > 0 } };
  }

  #askAgain(which) {
    for (const right of [...this.#rights.values()].filter((each) => !each.pending && which(each))) {
      Object.assign(right, { again: true, last: false });
    }
  }

  // Nothing when a read or another place asked meanwhile.
  #onceMore(key, right) {
    if (this.#rights.get(key) === right) {
      Object.assign(right, { again: true, last: true });
      if (this.#seen()) {
        this.#draw();
      }
    }
  }

  // ---- Create and Edit.
  // The shell's FAB, or, from the button pressed, one of the opened item's (commands).
  act(id, from = null) {
    if (from && id === "commands") {
      const words = { ...wordsOf(this.lang).command, commands: wordsOf(this.lang).commands };
      commandsDialog(from, this.#runs, { name: this.#runsOf, words });
    } else if (from) {
      this.#commands.find((each) => each.id === id)?.run(from);
    } else {
      const [plus, giver] = [this.ownerDocument.getElementById("shell-fab") || this.#parts.pane, this.#gives(this.#chosen()).find((each) => each.id === id)];
      if (giver) {
        this.#give(giver, this.#chosen(), plus);
      } else if (id === "create") {
        this.#create(plus);
      }
    }
  }

  #create(from) {
    const kind = this.#kind();
    const place = this.#place();
    if (!this.#mayCreate(place)) {
      return;
    }
    if (this.#giver(kind)) {
      this.#compose(this.#giver(kind), kind, from, place);
      return;
    }
    if (makerOf(kind)) {
      this.#make(makerOf(kind), kind, null, from);
      return;
    }
    if (kind.form.create === "command") {
      commandModal(from, commandWith(this.reef, kind, {}), { ...wordsOf(this.lang).command, runs: formWords(this.lang).copyRuns });
      return;
    }
    const piece = kind.pieces.find((each) => each.create);
    if (piece) {
      this.#compose(piece, kind, from, place);
      return;
    }
    this.#write(kind, null, from, place);
  }

  // The id in a list of what was just made, null for one it does not have: a Token's is a name the API drew, told by the uid its create answered.
  #idBy(tab, uid) {
    const kind = this.#kinds().find((each) => each.plural === tab);
    const found = uid && (this.#lists.get(tab)?.items || []).find((each) => valueAt(each, ".metadata.uid") === uid);
    return kind && found ? idOf(found, kind) : null;
  }

  #freshId() {
    const { tab, name, uid } = this.#fresh || {};
    return uid ? this.#idBy(tab, uid) : name ?? null;
  }

  #freshChip(tab, name) {
    return this.#fresh?.tab === tab && this.#freshId() === name ? [this.#h("span", "nk-fresh", this.#fresh.word)] : [];
  }

  // What a form of its own asks of the API: a read, or with a body a write.
  async #sends({ url, body }, wait) {
    const done = await asked(() => (body ? putBy(this.api, url, body) : this.api.get(url)), { url }, wait);
    // The place is gone, or no longer the person's to see: the right to create there is too.
    if (body && (done.status === 403 || done.code === "OwnerNotFound")) {
      this.#askAgain(() => true);
    }
    if (done.code === "OwnerNotFound") {
      this.placeGone?.();
    }
    return done;
  }

  // The form of what the open item gives a Workload (#3741). The item says what it made: its row among the ones that use it, marked and with the
  // focus, and a notice opens it.
  async #give(giver, object, from) {
    if (this.#asking) {
      return;
    }
    this.#asking = true;
    const [lang, kind, inside] = [this.lang, this.#kind(), this.#keyOf(object)];
    let made = null;
    try {
      made = await giver.create(from.isConnected ? from : this.#parts.pane, {
        lang, source: { id: metaName(object), called: nameShown(object, kind) }, cli: wordsOf(lang).command, ask: (...all) => this.#sends(...all),
        signin: () => this.dispatchEvent(new CustomEvent("nereus-signin", { detail: {} })), unsure: () => this.#read(),
      });
    } finally {
      this.#asking = false;
    }
    if (!made) {
      this.#giveBack(from, giver.id);
      return;
    }
    const stays = () => this.#seen() && this.#keyOf(this.#chosen()) === inside;
    const { uid, fresh: word } = made;
    this.#fresh = stays() ? { inside, tab: giver.plural, name: uid, word } : this.#fresh;
    // One the lists do not give is looked for among its kind's.
    const open = () => this.#open(giver.plural, this.#idBy(giver.plural, uid) ?? "");
    await landed(this.#parts.pane, {
      said: made.said, action: made.action, open, read: this.#read(), stays,
      row: () => this.#parts.body.querySelector("a[data-fresh], [data-fresh] a"),
    });
  }

  // The form a piece makes its kind's object in (a Room's, #4872), or one given to a Workload from its list (a Token, #3746), a dialog of its own: the list says what it made, its row marked and
  // with the focus, and a notice opens it. One that waits for an approval is told as waiting, and marked as nothing.
  async #compose(piece, kind, from, place) {
    if (this.#asking) {
      return;
    }
    this.#asking = true;
    const [lang, anchor, left] = [this.lang, from.isConnected ? from : this.#parts.pane, this.ownerDocument.defaultView.location.hash];
    let made = null;
    try {
      made = await piece.create(anchor, {
        lang, place, paths: this.owners ? this.owners() : {}, apiVersion: kind.form?.apiVersion, mandates: kind.form?.mandates || [], cli: wordsOf(lang).command, taken: (this.#lists.get(kind.plural)?.items || []).map(metaName),
        may: async (owner) => (await asked(() => questionBy(this.api, CAN_I, creationQuestion(this.reef, kind, owner)), {}, CHECK_FOR)).body?.allowed === true,
        at: (name, create) => writeAt(this.reef, kind, name, create),
        ask: (...all) => this.#sends(...all),
        signin: () => this.dispatchEvent(new CustomEvent("nereus-signin", { detail: {} })),
        unsure: () => this.#read(),
      });
    } finally {
      this.#asking = false;
    }
    if (!made) {
      this.#giveBack(from, "create");
      return;
    }
    const { name = null, uid = "", held = false } = made;
    const listed = () => this.#seen() && this.#ui.tab === kind.plural && !this.#ui.name && this.ownerDocument.defaultView.location.hash === left;
    this.#fresh = held ? null : { tab: kind.plural, name, uid, word: made.fresh };
    const id = () => (uid ? this.#idBy(kind.plural, uid) : name) ?? "";
    if (listed()) {
      this.#ui = { ...this.#ui, query: "", nereid: "", environment: "" };
    }
    await landed(this.#parts.pane, {
      said: held ? "" : made.said, action: made.action, open: () => this.#open(kind.plural, id()), read: this.#read(),
      stays: () => !held && listed(), row: () => this.#freshRow(id()),
    });
    if (held) {
      sayHeld({ snack, refused }, this, { hold: held, name, waits: made.waits, lang });
    }
  }

  // The control of a row of the list, brought into what is shown; null when it is not there.
  #freshRow(name) {
    if (this.#parts.frame.table()) {
      this.#tables.get(this.#ui.tab)?.table.reveal(name);
    } else if (this.#parts.over && !this.#rowOf(name)) {
      this.#heldNow().filter.set("");
      this.#drawList();
    }
    return this.#rowOf(name);
  }

  // Whose a new one is, null when the bar says nobody's.
  #place() {
    return this.place ? this.place() : null;
  }

  // Not before the list was read, nor where the person may not see it.
  #mayCreate(place = this.#place()) {
    const giver = this.#giver(this.#kind());
    if (giver) {
      return Boolean(this.#list().items) && this.#kind().served && this.#mayAll(giver.questions);
    }
    return Boolean(this.#list().items) && this.#may(creationQuestion(this.reef, this.#kind(), place));
  }

  // The options of a field: the objects of the kind it names, but one being deleted, or the items of a list of the API.
  // Of what a new one of kind is made of, only those where the person may.
  async #choices(entry, kind = null) {
    const path = kind?.form.at === entry ? creatableAt(creationQuestion(this.reef, kind)) : `/v1/${entry.to || entry.from.list}`;
    const found = await asked(() => this.api.get(path), { url: path }, WAIT_MS);
    if (!found.ok || !Array.isArray(found.body.items)) {
      return { state: found.status === 403 ? "refused" : "failed", options: [] };
    }
    if (entry.from) {
      return { state: "read", options: listedIn(found.body.items, entry.from) };
    }
    const target = targetOf(entry, this.#around().reefs);
    const options = standing(found)
      .map((each) => ({ value: metaName(each), title: target ? nameShown(each, target.kind) : metaName(each), line: target ? metaOf(each, target.kind, this.#context()) : "" }));
    return { state: "read", options: options.sort((a, b) => a.title.localeCompare(b.title)) };
  }

  // The form a piece has of its own, on the object as the last read gave it.
  #editPiece(piece, from) {
    const [kind, object] = [this.#kind(), this.#chosen()];
    if (object) {
      this.#write(kind, object, from, null, {}, piece.form(kind.form, this.lang));
    }
  }

  async #write(kind, object, from, place = null, start = {}, form = kind.form) {
    if (this.#asking) {
      return;
    }
    this.#asking = true;
    const [doc, lang, path] = [this.ownerDocument, this.lang, addressOf(this.reef, kind)];
    const act = form.act || "edit";
    let context = this.#context();
    const names = new Set((this.#lists.get(kind.plural)?.items || []).map(metaName));
    const had = (each) => names.has(metaName(each));
    const read = async () => {
      const list = await asked(() => this.api.get(path), { url: path }, CHECK_FOR);
      return list.ok && Array.isArray(list.body.items) ? { items: itemsIn(list) } : { answer: list };
    };
    let saved = null;
    try {
      if (object) {
        context = { ...context, owners: await this.#ownersNow(object) };
        if (!this.#stays(object)) {
          return;
        }
      }
      saved = kind.form.document ? await this.#document(kind, object, from, { read, had }) : await formSheet(from.isConnected ? from : this.#barButton(act) || this.#parts.pane, { doc, kit: { confirm, field, legend, sheet }, lang }, {
        reef: this.reef, kind: { ...kind, form }, object, cli: wordsOf(lang).command, owner: object ? builtIn(object, kind, "owner", context) || "" : "", place, start,
        shown: (entry, of) => named(of, kind, entry.id, { ...context, whole: true }),
        choices: (entry) => this.#choices(entry, object ? null : kind),
        beside: (entry, of) => (listsThem(kind, entry) && besides(of, context).length ? wordsOf(lang).keeps(besides(of, context).join(", ")) : ""),
        read, had,
        is: sameObject,
        called: (each) => nameShown(each, kind),
        send: async (name, body, dryRun = false) => {
          // The API gives the id of a kind that has one, and refuses a NAME its owner has (ADR 0039). Else both marks of a create: a route reads one alone, some the address's, and would take a create with the other for an apply,
          // which writes over the object of that name (api/test_screen_forms.py).
          // With no name, the API makes one for the kinds it names: it takes the spec alone.
          const write = () => {
            if (!name && kind.form.nameless) {
              return askBy(this.api, path, { spec: body.spec });
            }
            return kind.identified && body.mustNotExist ? createBy(this.api, path, { name, spec: body.spec }) : putBy(this.api, writeAt(this.reef, kind, name, body.mustNotExist, dryRun), body);
          };
          const done = await asked(write, {}, ACT_FOR);
          // The place is gone, or no longer the person's to see: the right to create there is too.
          if (done.status === 403 || done.code === "OwnerNotFound") {
            this.#askAgain(() => true);
          }
          if (done.code === "OwnerNotFound" && this.placeGone) {
            this.placeGone();
          }
          return done;
        },
        unsure: () => this.#read(),
      });
    } finally {
      this.#asking = false;
    }
    if (!saved) {
      this.#giveBack(from, act);
      return;
    }
    const words = wordsOf(lang).write;
    if (saved.held || (!saved.kept && !saved.changed)) {
      snack(this, saved.held ? formWords(lang).waits(saved.called || said(kind.one, lang)) : words.same);
    }
    await this.#land(kind, saved, !object);
    if (object) {
      this.#giveBack(from, act);
    }
    if (saved.changed) {
      await this.#read();
    }
  }

  // The form of a kind the API makes from a document. An Edit starts from the text the API gives of it, read before the sheet opens.
  async #document(kind, object, from, { read: list, had }) {
    const [lang, path, { id }] = [this.lang, addressOf(this.reef, kind), kind.form.document];
    const at = object ? `${path}/${metaName(object)}/${id}` : "";
    const read = () => asked(() => this.api.get(at), { url: at }, CHECK_FOR);
    const text = object ? await read() : null;
    if (object && !this.#stays(object)) {
      return null;
    }
    if (text && typeof own(text.body, "text") !== "string") {
      const words = formWords(lang);
      refused(from.isConnected ? from : this.#parts.pane, { what: words.unopened(metaName(object)), why: text.status === 403 ? words.forbidden : text.status === 404 ? words.gone(metaName(object)) : words.unreadText, next: words.later });
      return null;
    }
    return documentSheet(from.isConnected ? from : this.#barButton("edit") || this.#parts.pane, { doc: this.ownerDocument, kit: { confirm, field, legend, sheet }, lang }, {
      reef: this.reef, kind, object, cli: wordsOf(lang).command, read, list, had, is: sameObject, ...(text ? { text: text.body.text } : {}),
      send: async (name, body, dryRun = false) => {
        const done = await asked(() => (name ? putBy(this.api, `${path}/${name}${dryRun ? "?dryRun=true" : ""}`, body) : askBy(this.api, `${path}${dryRun ? "?dryRun=true" : ""}`, body)), {}, ACT_FOR);
        if (done.status === 403) {
          this.#askAgain(() => true);
        }
        return done;
      },
      unsure: () => this.#read(),
    });
  }

  // Where a kind's list is held: [the map, its key].
  #heldAt(reef, kind) {
    return reef.name === this.reef.name ? [this.#lists, kind.plural] : [this.#others, addressOf(reef, kind)];
  }

  // Puts what a write gave in the list, by its id (idOf). One just made opens, whatever filter hid it, when the person is still here; read first when the
  // answer did not hold it.
  async #land(kind, { name, object }, fresh, reef = this.reef) {
    const [lists, at] = this.#heldAt(reef, kind);
    const held = lists.get(at);
    if (object && held?.items) {
      lists.set(at, { ...held, items: [...held.items.filter((each) => idOf(each, kind) !== name), object] });
    }
    if (fresh && !object) {
      await this.#read();
    }
    if (fresh && reef.name === this.reef.name && this.#seen() && this.#ui.tab === kind.plural && (this.#lists.get(kind.plural)?.items || []).some((each) => idOf(each, kind) === name)) {
      this.#ui = { ...this.#ui, query: "", nereid: "", environment: "" };
      if (this.#parts.over && !this.#parts.frame.table()) {
        this.#heldNow().filter.set("");
      }
      this.#open(kind.plural, name);
    } else {
      this.#draw();
    }
  }

  // The sheet of a piece that makes an object, or changes the one open (object), and what it wrote, followed until its Nereid is done.
  // reef, whose kind it is; start, what the card of another object fixes in the form.
  async #make(piece, kind, object, from, { reef = this.reef, start = {} } = {}) {
    if (this.#asking) {
      return;
    }
    this.#asking = true;
    const [doc, lang, path, context] = [this.ownerDocument, this.lang, addressOf(reef, kind), this.#context()];
    let done = null;
    try {
      done = await piece.make(from, { doc, kit: { confirm, field, legend, sheet }, lang }, {
        path, object, start, items: (...of) => this.#around().items(...of), cli: wordsOf(lang).command, choices: (entry) => this.#choices(entry),
        list: async (of) => {
          const found = await asked(() => this.api.get(of), { url: of }, CHECK_FOR);
          // A Reef that is not installed has none.
          const none = found.code === "ReefMissing" || found.status === 404;
          return found.ok && Array.isArray(found.body.items) ? { state: "read", items: itemsIn(found) } : { state: none ? "read" : found.status === 403 ? "refused" : "failed", items: [] };
        },
        send: async (body, dryRun) => {
          const answer = await asked(() => askBy(this.api, `${path}${dryRun ? "?dryRun=true" : ""}`, body), {}, ACT_FOR);
          if (answer.status === 403) {
            this.#askAgain(() => true);
          }
          return answer;
        },
        get: (at) => asked(() => this.api.get(at), { url: at }, CHECK_FOR),
        put: async (at, body) => {
          const answer = await asked(() => putBy(this.api, at, body), {}, ACT_FOR);
          if (answer.status === 403) {
            this.#askAgain(() => true);
          }
          return answer;
        },
        unsure: () => this.#read(),
        time: (value) => valueOf({ value }, { path: ".value", as: "time" }, context) || "",
      });
    } finally {
      this.#asking = false;
    }
    if (!done) {
      this.#giveBack(from, piece.id);
      return;
    }
    if (done.said) {
      snack(this, done.said);
    }
    this.#asked.set(`${piece.id} ${kind.plural}/${done.name}`, { piece, reef, kind, name: done.name, left: FOLLOWS_MOST });
    await this.#land(kind, done, !object, reef);
    if (object) {
      this.#giveBack(from, piece.id);
    }
    await this.#read();
  }

  // ---- Delete, and what a piece asks.
  // Sends a delete or what a piece asks, by act(path), once the list is read again: what the person agreed to may be gone by
  // now, or be another object of the same name, or one of which the dialog, by lines(object), would say something else. The
  // address says the name alone: of two that have it, none is touched. going is the answer for one already being deleted.
  async #send(kind, object, { lines, act, going }) {
    const path = addressOf(this.reef, kind);
    const name = idOf(object, kind);
    const list = await asked(() => this.api.get(path), { url: path }, CHECK_FOR);
    if (!list.ok || !Array.isArray(list.body.items)) {
      // Whatever the list's code, it says nothing of the object: its NotFound is a path the API does not have.
      return list.ok ? { ok: false, status: 502, code: "", message: null } : { ...list, code: list.code === "NotFound" ? "" : list.code };
    }
    const [now, ...others] = itemsIn(list).filter((each) => idOf(each, kind) === name);
    if (others.length) {
      return { ok: false, status: 409, code: "Several", message: null };
    }
    if (!now) {
      return { ok: false, status: 404, code: "NotFound", message: null };
    }
    if (!sameObject(now, object) || lines(now).join("\n") !== lines(object).join("\n")) {
      return { ok: false, status: 409, code: "Changed", message: null };
    }
    if (valueAt(now, ".metadata.deletionTimestamp")) {
      return going;
    }
    const done = await asked(() => act(objectAt(this.reef, kind, object)), {}, ACT_FOR);
    if (done.status === 403) {
      this.#askAgain(() => true);
    }
    return done;
  }

  // The dialog of a delete or of what a piece asks (id, the button's in the bar), one at a time, up to its answer: { deleted },
  // true when the API did it, false when the object was gone already; null when there is nothing more to do here. What changed
  // meanwhile is said, with run(object, from) as its next step while offered(object), the button's own rule. unsure() hears of an ask with no answer, which may have been done.
  // ends: { send(lines), check(), feedback, landed }, a delete that ends in the outcome that fills the dialog (#4473, NDS AF5).
  async #confirmed(kind, object, from, { id, words, command, heldCommand, glyph, lines, act, going, run, offered = () => true, unsure = () => {}, ends = null }) {
    if (this.#asking) {
      return null;
    }
    this.#asking = true;
    const [doc, lang, name] = [this.ownerDocument, this.lang, nameShown(object, kind)];
    let answer = null;
    let doubt = false;
    try {
      const owners = await this.#ownersNow(object);
      if (!this.#stays(object)) {
        return null;
      }
      const told = (each) => lines(each, owners);
      const said = told(object);
      answer = await deleteDialog(from.isConnected ? from : this.#barButton(id) || this.#parts.pane, { doc, kit: { busy, commandButton, field, modal, settle: settled }, lang, icon: (each) => icon(doc, each) }, {
        name, shown: name, command: kind.scoped && !flagged(object, kind) ? null : command, heldCommand, cli: wordsOf(lang).command, words, exact: true, glyph,
        known: { lines: said.length ? said : [words.final], rows: [] },
        knows: (done) => !unsureOf(done),
        read: (done) => deletionRead(done, name, { lang, reefs: this.#around().reefs, words }),
        send: () => (ends ? ends.send(told) : this.#send(kind, object, { lines: told, act, going })),
        ...(ends ? { check: ends.check, feedback: ends.feedback, landed: ends.landed } : {}),
        unsure: () => {
          doubt = true;
          unsure();
          this.#read();
        },
      });
    } finally {
      this.#asking = false;
    }
    if (answer && answer.hash) {
      const here = placeOf(answer.hash, this.reef);
      if (here) {
        this.#open(here.tab, here.name);
      } else if (this.trail) {
        doc.defaultView.location.hash = answer.hash;
      }
      return null;
    }
    if (answer && !answer.changed) {
      return answer;
    }
    this.#giveBack(from, id);
    if (answer) {
      await this.#read();
      const current = () => (this.#lists.get(kind.plural)?.items || []).find((each) => idOf(each, kind) === idOf(object, kind) && offered(each));
      const again = () => {
        const now = current();
        return now && run(now, this.#barButton(id) || this.#parts.pane);
      };
      refused(this.#parts.pane, { what: words.failedTitle(name), why: words.changed, next: current() ? { label: words.look, run: again } : words.idle });
    } else if (!doubt) {
      this.#draw();
    }
    return null;
  }

  // Whether the object a delete is about is there: "there", "going" (being deleted), "gone" (also one made again under its name), or the API's
  // answer when the list was not read.
  async #standing(kind, object) {
    const path = addressOf(this.reef, kind);
    const list = await asked(() => this.api.get(path), { url: path }, CHECK_FOR);
    if (!list.ok || !Array.isArray(list.body.items)) {
      return list.ok ? { ok: false, status: 0 } : list;
    }
    const now = itemsIn(list).find((each) => idOf(each, kind) === idOf(object, kind));
    return !now || !sameObject(now, object) ? "gone" : valueAt(now, ".metadata.deletionTimestamp") ? "going" : "there";
  }

  async #delete(kind, object, from) {
    const [doc, name] = [this.ownerDocument, nameShown(object, kind)];
    const command = commandFor(kind, "delete", object);
    const rows = this.#rowsNow();
    const own = deletionWords(this.lang);
    const titles = own.ends(name);
    // lost: an answer of the delete never came, so what is there is read before another is sent. still: whether its Nereid works on it yet.
    let [lost, still, entry, read] = [false, false, null, null];
    const gone = { ok: false, status: 404, code: "NotFound", message: null };
    const unread = (answer) => (answer.status === 401 ? answer : { ok: false, status: 409, code: "Unread", message: null });
    const send = async (lines) => {
      if (lost) {
        const now = await this.#standing(kind, object);
        if (typeof now !== "string") {
          return unread(now);
        }
        // Another made under its name since is not touched: the one the person deleted is gone.
        if (now !== "there") {
          still = now === "going";
          return gone;
        }
      }
      let asks = false;
      const done = await this.#send(kind, object, { lines, going: { ok: true, body: {} }, act: (path) => {
        asks = true;
        return deleteBy(this.api, path);
      } });
      if (!asks) {
        still = done.ok;
        return done.ok || ["NotFound", "Changed", "Several"].includes(done.code) ? done : unread(done);
      }
      if (unsureOf(done)) {
        lost = true;
        return { ok: false, status: done.status, late: done.late, message: null };
      }
      if (!done.ok && done.code !== "NotFound") {
        return done;
      }
      const now = await this.#standing(kind, object);
      still = now !== "gone";
      // The list held it a moment before: what the API did not find is the address, and nothing was deleted.
      return !done.ok && now === "there" ? { ok: false, status: 409, code: "Refused", message: null } : done;
    };
    const follow = (already, said) => {
      // Being deleted until a read no longer holds it; one the API did not find is not drawn so, since the read may hold it still.
      entry = this.#goes(kind, object, { rows, already, told: said, quiet: said && !still });
    };
    const answer = await this.#confirmed(kind, object, from, {
      id: "delete", words: { ...own, look: deleteTextOf(this.lang).look, waits: formWords(this.lang).waits(name) }, command, heldCommand: `${command} --dry-run`,
      lines: (each, owners) => deletionLines(each, kind, { ...this.#context(), owners }), run: (now, button) => this.#delete(kind, now, button),
      ends: {
        send,
        check: async () => {
          const now = await this.#standing(kind, object);
          still = now === "going";
          return now === "gone" || now === "going" ? gone : { ok: false, status: 409, code: "Unread", message: null };
        },
        feedback: (byOther) => ({ ...titles, saved: still ? titles.going : byOther ? titles.already : titles.saved }),
        landed: () => {
          follow(false, true);
          read = this.#read();
        },
      },
    });
    if (!answer) {
      return;
    }
    if (!entry) {
      // The dialog was taken away before its answer: a message says it.
      follow(!answer.deleted, false);
    }
    const inBar = [this.#parts.head.bar, doc.getElementById("shell-commands")].some((bar) => bar?.contains(doc.activeElement)) || doc.activeElement === doc.body;
    this.#draw();
    if (inBar && this.#chosen()) {
      this.#parts.pane.focus({ preventScroll: true });
    }
    await (read || this.#read());
    // Under the green nothing takes the focus: the row in its place has it once the dialog is gone.
    if (read && this.#going.get(`${kind.plural}/${idOf(object, kind)}`) !== entry && this.#seen()) {
      this.#focusAfter(entry);
    }
  }

  // What the API agreed to delete, being deleted until a read no longer holds it. Its tick, if any, goes with it.
  #goes(kind, object, { rows, already, told, quiet }) {
    const name = idOf(object, kind);
    const entry = { kind, name, shown: nameShown(object, kind), object, rows, already, told, quiet, left: FOLLOWS_MOST };
    this.#going.set(`${kind.plural}/${name}`, entry);
    const held = this.#lists.get(kind.plural);
    if (!already && held?.items) {
      const metadata = { ...object.metadata, deletionTimestamp: new Date().toISOString() };
      this.#lists.set(kind.plural, { ...held, items: held.items.map((each) => (idOf(each, kind) === name && sameObject(each, object) ? { ...each, metadata } : each)) });
    }
    this.#tables.get(kind.plural)?.table.ended(name, { done: true });
    return entry;
  }

  // ---- Delete of the ticked ones (#4694): one is asked about as on its own screen; several in one question that lists each with what goes
  // with it, one call each (delete-several.js).
  #deleteTicked(kind, ticked, from) {
    const able = ticked.filter((each) => this.#mayTick(kind, each, false));
    return able.length === 1 ? this.#delete(kind, able[0], from) : able.length ? this.#deleteSeveral(kind, able, ticked.length - able.length, from) : null;
  }

  async #deleteSeveral(kind, objects, left, from) {
    if (this.#asking) {
      return;
    }
    this.#asking = true;
    const [doc, lang, words, rows, { table }] = [this.ownerDocument, this.lang, wordsOf(this.lang).table, this.#rowsNow(), this.#tables.get(kind.plural)];
    const [things, names] = [this.#things(kind, objects.length), objects.map((each) => nameShown(each, kind))];
    let [slow, ends] = [false, null];
    try {
      // One read of the tree gives every owner's path.
      const owners = await this.#ownersNow(objects.find((each) => valueAt(each, ".spec.owner")) || objects[0]);
      // The person went on meanwhile: nothing opens over another screen, kind or item.
      if (!this.#seen() || this.#ui.tab !== kind.plural || this.#chosen()) {
        return;
      }
      const lines = (each) => deletionLines(each, kind, { ...this.#context(), owners });
      ends = await deleteSeveral(from, { doc, kit: { modal, settle: settled }, lang, icon: (name) => icon(doc, name) }, {
        items: objects, nameOf: (each) => nameShown(each, kind), lineOf: (each) => lines(each).join(" "),
        title: words.title(things), text: [words.text, ...(left ? [words.leftOut(left)] : [])].join(" "), part: (done) => words.part(done, things),
        saved: () => words[slow ? "going" : "saved"](names.length > 3 ? things : names.join(", ")),
        send: (each) => this.#deleteOne(kind, each, lines),
        ended: (each, end) => {
          slow = slow || Boolean(end.going);
          if (end.done) {
            this.#goes(kind, each, { rows, already: false, told: true, quiet: true });
          } else {
            table.ended(idOf(each, kind), end);
          }
          this.#draw();
        },
      });
    } finally {
      this.#asking = false;
    }
    if (!ends) {
      return;
    }
    // On the first that stayed, else on the row in the place of the first that went.
    const next = () => table.toTick() || this.#rowOf(nextRow(rows, idOf(objects[0], kind), this.#rowsNow())) || table.rest();
    if (this.#seen() && this.#ui.tab === kind.plural && !this.#chosen()) {
      next().focus({ preventScroll: true });
    }
    await this.#read();
  }

  // The delete of one of several, as delete-several.js's end: read right before, as the delete of one (#send).
  async #deleteOne(kind, object, lines) {
    const [name, words] = [nameShown(object, kind), deletionWords(this.lang)];
    let asks = false;
    const done = await this.#send(kind, object, { lines, going: { ok: true, body: {} }, act: (path) => {
      asks = true;
      return deleteBy(this.api, path);
    } });
    if (!asks) {
      // Nothing was sent: it goes already, it is gone, it is another by now, or the read before it failed.
      const why = { NotFound: "", Changed: words.changed, Several: words.several }[done.code] ?? (done.status === 401 ? words.ended : words.unread);
      return done.ok ? { done: true, going: true } : done.code === "NotFound" ? { done: true, already: true } : { done: false, why, stop: !done.status || done.status === 401 };
    }
    if (done.ok && done.body?.held) {
      return { done: false, why: formWords(this.lang).waits(name) };
    }
    const doubt = unsureOf(done);
    const now = done.ok || doubt || done.code === "NotFound" ? await this.#standing(kind, object) : "there";
    if (now === "gone" || now === "going") {
      return { done: true, going: now === "going", already: done.code === "NotFound" };
    }
    if (done.ok) {
      return { done: true, going: true };
    }
    if (doubt) {
      return { done: false, known: false, why: done.status ? words.broke : "", stop: !done.status };
    }
    const found = deletionRead(done.code === "NotFound" ? { ...done, status: 409, code: "Refused", message: null } : done, name, { lang: this.lang, reefs: this.#around().reefs });
    return { done: false, why: [...found.lines, ...found.rows.map((each) => each.name)].join(" "), stop: done.status === 401 };
  }

  // What a piece that only reads opens of the object. The button may be drawn again meanwhile.
  async #look(piece, kind, object, from) {
    await piece.open(from, { api: this.api, path: objectAt(this.reef, kind, object), object, name: nameShown(object, kind), lang: this.lang });
    this.#giveBack(from, piece.id);
  }

  // What a piece's button asks of the object, POST <object>/<piece>; its card follows until the Nereid answered.
  async #ask(piece, kind, object, from) {
    const name = nameShown(object, kind);
    const command = piece.command(kind.command, shellWord(name));
    const words = { ...deletionWords(this.lang), ...piece.words(this.lang) };
    const follow = () => this.#asked.set(`${piece.id} ${kind.plural}/${metaName(object)}`, { piece, kind, name: metaName(object), left: FOLLOWS_MOST });
    const answer = await this.#confirmed(kind, object, from, {
      id: piece.id, words, command, heldCommand: command, glyph: piece.icon, lines: (each) => piece.lines(each, this.lang),
      act: (path) => askBy(this.api, `${path}/${piece.id}`), going: { ok: false, status: 404, code: "NotFound", message: null }, run: (now, button) => this.#ask(piece, kind, now, button), unsure: follow,
      offered: (now) => this.#offered(kind, now).includes(piece),
    });
    if (!answer) {
      return;
    }
    snack(this, answer.deleted ? words.done(name) : words.already(name));
    if (answer.deleted) {
      follow();
    }
    await this.#read();
    this.#giveBack(from, piece.id);
  }

  // After a read: what is gone is said, and its item gives way to the list; what still goes is said once, and read again soon.
  // One the API did not find and the list still holds was not deleted: its address is not the one the API knows.
  // Gives back the one whose row had the person's place, for the focus.
  #settleGoing() {
    let left = null;
    const words = deletionWords(this.lang);
    for (const [key, each] of this.#going) {
      const { items, failed } = this.#lists.get(each.kind.plural) || {};
      const now = (items || []).find((one) => idOf(one, each.kind) === each.name);
      if (items && !failed && !(now && sameObject(now, each.object))) {
        this.#going.delete(key);
        // Said by the green already, but for one that was still going then.
        if (!each.quiet) {
          snack(this, each.already ? words.already(each.shown) : words.done(each.shown));
        }
        if (this.#ui.tab === each.kind.plural) {
          left = each;
          if (this.#ui.name === each.name) {
            this.#ui = { ...this.#ui, name: "", closed: false };
            if (this.trail && this.#seen()) {
              this.trail.up(hashFor(this.reef, this.#ui.tab));
            }
          }
        }
      } else if (each.already && items && !failed && !valueAt(now, ".metadata.deletionTimestamp")) {
        this.#going.delete(key);
        refused(this.#parts.pane, { what: words.failedTitle(each.shown), why: words.refusedWhy, next: words.ask });
      } else if (!each.told && !(each.already && failed)) {
        each.told = true;
        snack(this, words.going(each.shown));
      }
    }
    // What a piece asked is followed until its object says it was done, or is gone.
    // One of another Reef too, for as long as an item that reads its list is open.
    for (const [key, each] of this.#asked) {
      const [lists, at] = this.#heldAt(each.reef || this.reef, each.kind);
      const { items, failed } = lists.get(at) || {};
      const now = (items || []).find((one) => idOf(one, each.kind) === each.name);
      if ((lists === this.#others && !lists.has(at)) || (items && !failed && !(now && each.piece.waits(now)))) {
        this.#asked.delete(key);
      }
    }
    this.#settlePending();
    this.#followOn();
    return left;
  }

  // What is still to be read again. A Pending one counts only while it is in sight: in the list, or as the item open alone.
  #waiting() {
    const { tab, name } = this.#ui;
    const alone = name && !this.#parts.frame.two();
    // Nor once the session ended, nor in a tab of the browser nobody looks at: back in it, the list is read.
    const still = this.#live.failed === "ended" || this.ownerDocument.visibilityState === "hidden";
    const pending = [...this.#pending.values()].filter((each) => !still && each.tab === tab && (!alone || each.name === name));
    return [...this.#going.values(), ...this.#asked.values(), ...pending].filter((each) => each.left > 0);
  }

  #followOn() {
    const view = this.ownerDocument.defaultView;
    view.clearTimeout(this.#follow);
    if (!this.#waiting().length || !this.isConnected) {
      return;
    }
    this.#follow = view.setTimeout(() => {
      // Asked again: the person may have opened another item meanwhile.
      const waiting = this.#waiting();
      if (waiting.length && this.#seen()) {
        waiting.forEach((each) => { each.left -= 1; });
        this.#read();
      }
    }, FOLLOW_MS);
  }

  #settlePending() {
    const kind = this.#kind();
    // A list refused holds none: nothing in it is followed.
    const { items = [], failed } = this.#list();
    if (failed) {
      return;
    }
    const pending = items.filter((each) => stateOf(each, kind, { lang: this.lang })?.key === "pending");
    const now = new Map(pending.map((each) => [`${kind.plural}/${valueAt(each, ".metadata.uid") || idOf(each, kind)}`, idOf(each, kind)]));
    for (const key of this.#pending.keys()) {
      if (key.startsWith(`${kind.plural}/`) && !now.has(key)) {
        this.#pending.delete(key);
      }
    }
    now.forEach((name, key) => this.#pending.has(key) || this.#pending.set(key, { tab: kind.plural, name, left: FOLLOWS_MOST }));
  }

  // An item's row in the list: in a table its name, the link.
  #rowOf(id) {
    const all = this.#parts.frame.table() ? this.#parts.rows.querySelectorAll("a[data-kind]") : this.#parts.rows.children;
    return [...all].find((each) => id && each.dataset.id === id) || null;
  }

  #rowsNow() {
    if (this.#parts.frame.table()) {
      return this.#tables.get(this.#ui.tab)?.table.ids() || [];
    }
    return [...this.#parts.rows.children].map((each) => each.dataset.id).filter(Boolean);
  }

  #barButton(id) {
    const bar = this.#parts.frame.table() && this.trail ? this.ownerDocument.getElementById("shell-commands") : this.#parts.head.bar;
    return bar?.querySelector(`[data-act="${id}"]`) || this.#parts.body.querySelector(`[data-act="${id}"]`);
  }

  // Cancelled after the bar was drawn again under the dialog: the button that opened it is gone.
  #giveBack(from, id) {
    const now = this.ownerDocument.activeElement;
    if (!from.isConnected && (!now || now === this.ownerDocument.body)) {
      (this.#barButton(id) || this.#parts.pane).focus({ preventScroll: true });
    }
  }

  // The row after the one that is gone takes the focus it had, unless the person is elsewhere by now.
  #focusAfter({ name, rows }) {
    const [doc, { pane, rows: list }] = [this.ownerDocument, this.#parts];
    if (!this.#seen() || (doc.activeElement !== doc.body && doc.activeElement !== pane)) {
      return;
    }
    const next = nextRow(rows, name, this.#rowsNow());
    list.tabIndex = -1;
    (this.#rowOf(next) || list).focus();
  }

  // One card per subject (owner, 2026-12-24, look A): what the object holds leads; what it is and what it points at stand
  // aside, beside it where there is room, where Fields comes first. What was not read is said, and the count, which would
  // not be whole, is not.
  #drawCards({ roomy, gap, used, lists, points, fields, fixed, pieces, table = false, mayEdit = false }, words) {
    // Moved to its new place, the sheet would go back to its start.
    const held = this.#own?.card.element.querySelector(".nk-rows-scroll");
    const [left, top] = [held?.scrollLeft, held?.scrollTop];
    const more = (count) => (count > ROWS_MOST ? [this.#h("p", "nk-card-foot", words.more(count - ROWS_MOST))] : []);
    const rows = (all, card) => [this.#h("div", "nk-list", ...all.slice(0, ROWS_MOST).map((each) => this.#linkRow(each, card))), ...more(all.length)];
    const missing = { failed: used.length ? words.unreadRest : words.unreadUse, slow: used.length ? words.readsRest : words.readsUse }[gap];
    const h = (...all) => this.#h(...all);
    const card = this.#own?.card;
    const opened = this.#openedOf();
    const lead = [
      card?.element,
      used.length || missing ? this.#card(words.used, gap ? 0 : used.length, ...(used.length ? rows(used, "used") : []), missing ? this.#h("p", "nk-card-foot", missing) : null) : null,
      ...lists.map((each) => this.#card(each.label, each.count, each.count
        ? this.#h("ul", "nk-elements", ...each.rows.map(({ name, value }) => this.#h("li", "", this.#h("span", "nk-element-name", name), value ? this.#h("span", "nk-element-value", value) : null)))
        : this.#h("p", "nk-card-foot", each.none), ...more(each.count))),
      ...pieces.map(([id, read]) => {
        const piece = PIECES.find((each) => each.id === id);
        const edit = mayEdit && piece.form ? (from) => this.#editPiece(piece, from) : null;
        return this.#card(read.title, 0, ...piece.draw(read, { h, icon: (name) => icon(this.ownerDocument, name), more, opened, edit }));
      }),
    ].filter(Boolean);
    // A value longer than half a card takes the whole line.
    const about = this.#h("dl", "nk-about", ...fields.map(({ label, text, href, state }) => this.#h("div", text.length > 28 ? "nk-about-wide" : "", this.#h("dt", "", label), this.#h("dd", "", state ? stateChip(this.ownerDocument, state, text) : href ? this.#link(href, text) : text))));
    const aside = [points.length ? this.#card(words.points, points.length, ...rows(points, "points")) : null, this.#card(words.fields, 0, about, fixed ? this.#h("p", "nk-card-foot", fixed) : null)];
    const side = this.#h("div", "nk-subjects-side", ...(roomy ? aside.reverse() : aside));
    const subjects = this.#h("div", "nk-subjects", lead.length ? this.#h("div", "nk-subjects-lead", ...lead) : null, side);
    subjects.toggleAttribute("data-alone", !lead.length);
    // Over a table the head is away, and why it is not Ready is said before the cards.
    this.#parts.body.replaceChildren(...(table ? [this.#parts.notice] : []), subjects);
    held?.scrollTo({ left, top, behavior: "instant" });
  }

  // What is open of the item on the screen: another one starts with nothing open.
  #openedOf() {
    const of = this.#keyOf(this.#chosen());
    if (this.#opened.of !== of) {
      this.#opened = { of, what: new Set() };
    }
    return this.#opened.what;
  }

  #card(title, count, ...inside) {
    return this.#h("div", "nk-card", this.#h("h3", "nk-card-title", this.#h("span", "", title), count ? this.#h("span", "nk-card-count", String(count)) : null), ...inside);
  }

  // A row that names another object. One of this Reef opens here; another's address is the portal's to follow, so with no
  // address of its own (the NDS's page) such a row opens nothing. A redraw finds the row that had the focus by its card and
  // its address (keepFocus).
  // lines, for more than one; state, whose chip takes the arrow's place.
  #linkRow({ icon: glyph, title, line, lines = [line], hash, state = null, fresh = "" }, card) {
    const here = hash && placeOf(hash, this.reef);
    const opens = here || (hash && this.trail);
    const row = this.#h(opens ? "a" : "div", "nk-row", this.#h("span", "nk-row-icon", icon(this.ownerDocument, glyph)), this.#h("div", "nk-row-text", this.#h("div", "nk-row-title", title, fresh ? this.#h("span", "nk-fresh", fresh) : null), ...lines.map((each) => this.#h("div", "nk-row-line", each))),
      state ? this.#h("span", "nk-row-end", stateChip(this.ownerDocument, state.key, state.word)) : opens ? this.#h("span", "nk-row-end", icon(this.ownerDocument, "chevron-right")) : null);
    row.toggleAttribute("data-fresh", Boolean(fresh));
    if (opens) {
      row.href = hash;
      row.dataset.id = `${card} ${hash}`;
    }
    if (here) {
      this.#leadsTo(row, here);
    }
    return row;
  }

  #leadsTo(link, here) {
    link.addEventListener("click", (event) => {
      if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
        event.preventDefault();
        this.#open(here.tab, here.name, here.view);
      }
    });
  }

  // A name that opens what it names: a link, or the name alone where its address leads nowhere (the NDS's page).
  #opens(hash, name) {
    const here = placeOf(hash, this.reef);
    if (!here && !this.trail) {
      return this.#h("span", "", name);
    }
    const link = this.#h("a", "nk-itab-link", name);
    link.href = hash;
    link.dataset.id = `opens ${hash}`;
    if (here) {
      this.#leadsTo(link, here);
    }
    return link;
  }

  #link(href, text) {
    const link = this.#h("a", "", text);
    Object.assign(link, { href, target: "_blank", rel: "noopener noreferrer" });
    link.dataset.id = `fields ${href}`;
    return link;
  }
}

export const ELEMENT = "nereus-reef-screen";
if (globalThis.customElements && !customElements.get(ELEMENT)) {
  customElements.define(ELEMENT, ReefElement);
}

// The page of an installed Reef with no screen: one sentence and its command, the same for every Reef.
class BareElement extends (globalThis.HTMLElement ?? class {}) {
  connectedCallback() {
    this.#draw();
  }

  revise(reef) {
    if (JSON.stringify(reef) !== JSON.stringify(this.reef)) {
      this.reef = reef;
      this.#draw();
    }
  }

  set lang(value) {
    this.setAttribute("lang", value);
    this.#draw();
  }

  get lang() {
    return this.getAttribute("lang") || "en";
  }

  #draw() {
    if (!this.isConnected) {
      return;
    }
    const [doc, words] = [this.ownerDocument, wordsOf(this.lang)];
    const [box, glyph, title] = [["div", "nk-empty"], ["span", "nk-empty-icon"], ["h2", "nk-empty-title"]].map(([tag, className]) => Object.assign(doc.createElement(tag), { className }));
    glyph.append(icon(doc, this.reef.icon));
    title.textContent = words.bare;
    box.append(glyph, title, commandButton(doc, `nereus ${this.reef.name} --help`, { words: { ...words.command, runs: words.help } }));
    this.replaceChildren(box);
    this.dispatchEvent(new CustomEvent("nereus-heading", { detail: { title: said(this.reef.title, this.lang), back: false, tabs: [], actions: [] } }));
  }
}

export const BARE = "nereus-reef-bare";
if (globalThis.customElements && !customElements.get(BARE)) {
  customElements.define(BARE, BareElement);
}
