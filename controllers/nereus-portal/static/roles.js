// The Roles screen (#3418, ADR 0027): what each role allows, who has it and where, in
// the menu's Work area for who may list the roles.
//
// A Split of one pane (#4687): the roles made here and the platform's own, each with its rules and its Bindings counted, in the NDS's
// data table on a desktop (data-table.js) and in rows on a phone; and a role opened at the whole width in tabs joined to their
// panel (#4868, item-tabs.js): Rules, each in words beside the exact rule (role-rules.js), Bindings, one row each, and Details.
// Its writes are role-form.js's and binding-form.js's; a button shows to who can-i says may press it.
//
// The API answers what the person may read (GET /v1/authorization/roles, one check per role), so a list may be a part of what
// there is: the screen says "nobody has it" only to who may list every Binding. Every text through textContent.

import { dataTable } from "./data-table.js";
import { dotted, rowsFilter, writeLine } from "./table-filter.js";
import { commandsDialog, landed } from "./form-dialog.js";
import { blockOf, itemTabs, pairsOf, panelHead } from "./item-tabs.js";
import { released, swipeList, swipeRow } from "./listrow.js";
import { CHECK_FOR, asked, sayHeld } from "./onboard.js";
import { nextRow } from "./project-delete.js";
import { PROJECTS, READ_FOR, TEAMS, canIRequest, organizationsOf, readRequest } from "./organizations.js";
import { keepFocus, lost } from "./refresh.js";
import { BINDINGS, NAME, ROLES, bindingsOf, cap, everything, exact, placeWords, placesOf, question, reachOf, rightNode, rightsOf, rolesOf, ruleRow, ruleWords, whoOf } from "./role-rules.js";
import { stateChip } from "./state.js";
import { stepperIn } from "./stepper.js";
import { bindSheet, createCommand as bindCommand, removeBinding, textOf as bindWords, within } from "./binding-form.js";
import { deleteRole, deleteRoles, roleSheet, textOf as formWords, yamlOf } from "./role-form.js";
import { shellWord, textOf as teamWords } from "./teams.js";

const ORGANIZATIONS = "/v1/tenancy/organizations";
const USERS = "/v1/core/users";
// The seconds between two reads of the list while it shows.
const EVERY = 30;
// The Bindings of an opened role drawn before "Show all".
const MOST = 20;
// The width of the pane from which its tabs have a desktop's measures, as kit.css draws them.
const ROOMY = 760;
// The tabs of an opened role, by their id in its address; the first has none.
const [RULES, HOLDERS, DETAILS] = ["rules", "bindings", "details"];

const TEXTS = {
  en: {
    roles: "Roles", list: "The roles", item: "The chosen role", widen: "Hide the list", narrow: "Show the list", allRoles: "All Roles",
    noMatch: "No role matches the filter.",
    groupOwn: "Created here", groupPlatform: "From the platform", noOwn: "No role of your own yet.", platformHidden: "You may not see the platform's roles.",
    reach: { all: "gives everything", allButConnect: "gives everything but connect" }, ruleCount: (n) => `${n} ${n === 1 ? "rule" : "rules"}`, bindingCount: (n) => `${n} ${n === 1 ? "Binding" : "Bindings"}`, nobodyShort: "nobody has it", waitShort: (n) => `${n} ${n === 1 ? "waits" : "wait"}`, waitCount: (n) => `${n} ${n === 1 ? "waits" : "wait"} for approval`,
    colName: "Name", colFrom: "From", colGives: "Gives", colBindings: "Bindings", colPlace: "Can be given", fromOwn: "Created here", fromPlatform: "The platform", everything: "Everything", everythingButConnect: "Everything but connect",
    builtIn: "Built in", waits: "Waits for approval", notFound: "Not found",
    comesWith: "It comes with Nereus", neverChange: "They never change", mayChange: "May be edited", created: "Created",
    whyNoDelete: "Why it has no Delete", builtInWhy: "A built-in role is part of every Nereus: what is given with it would stop working.", noDelete: "No Delete: it is built in",
    things: (n) => `${n} ${n === 1 ? "role" : "roles"}`, notDeleted: "Not deleted", removeMany: (n) => `Delete ${n} ${n === 1 ? "role" : "roles"}`,
    able: (n, all) => (n ? `${n} of ${all} can be deleted` : all === 1 ? "you cannot delete it here" : "you cannot delete any of them here"),
    tabRules: "Rules", tabBindings: "Bindings", tabDetails: "Details", anywhere: "Anywhere",
    acts: "More actions", yaml: "Show YAML", code: { showYaml: "Show YAML", asCode: "{name} as code", view: "What to show", yaml: "The YAML" }, yamlHint: "The role, as the CLI takes it.", commands: "Commands",
    see: { title: "See it", line: "Its rules, one line each.", comment: "The role and what it allows" }, give: { title: "Give it to a team", line: "What New binding does, from a terminal.", comment: "A Binding gives the role to a team" }, who: { title: "List who has it", line: "What the Bindings tab shows.", comment: "Every Binding of the role" },
    colAllows: "In words", colRule: "Rule", colWho: "Who", colWhere: "Where", oneByOne: "remove access from one at a time", mayNotRemove: "you cannot remove it here",
    allows: "What it allows", noRule: "It allows nothing.", holders: "Who has it", nobody: "Nobody has it yet.", nobodySeen: "Nobody you can see has it.", showAll: "Show all",
    bindingsUnread: "Who has it could not be read.", newRole: "New role", fresh: "new", oneMore: "1 more Binding", openIt: "Open", mayNot: { what: "You cannot create a role here", why: "You may not create roles in this place.", next: "Ask an administrator." }, notKnown: { what: "New role did not open", why: "Whether you may create a role here could not be checked." }, tryAgain: "Try again", more: "More", edit: "Edit", remove: "Delete",
    lockedHint: "To give less than this, make a role of your own.",
    readOnly: "You may see the roles, not change them: ask an administrator.",
    noneTitle: (org) => (org ? `You may not see the roles of ${org}` : "You may not see the roles"), noneLine: "Ask an administrator for the right to see them.",
    unreadTitle: "The roles could not be read", unreadLine: "The platform did not answer.", again: "Try again", endedLine: "Your session ended.", signinAgain: "Sign in again",
  },
  "pt-BR": {
    roles: "Papéis", list: "Os papéis", item: "O papel escolhido", widen: "Esconder a lista", narrow: "Mostrar a lista", allRoles: "Todos os Papéis",
    noMatch: "Nenhum papel passa pelo filtro.",
    groupOwn: "Criados aqui", groupPlatform: "Da plataforma", noOwn: "Nenhum papel seu ainda.", platformHidden: "Você não pode ver os papéis da plataforma.",
    reach: { all: "dá tudo", allButConnect: "dá tudo, menos conectar" }, ruleCount: (n) => `${n} ${n === 1 ? "regra" : "regras"}`, bindingCount: (n) => `${n} ${n === 1 ? "Binding" : "Bindings"}`, nobodyShort: "ninguém tem", waitShort: (n) => `${n} ${n === 1 ? "espera" : "esperam"}`, waitCount: (n) => `${n} ${n === 1 ? "espera" : "esperam"} aprovação`,
    colName: "Nome", colFrom: "Origem", colGives: "Dá", colBindings: "Bindings", colPlace: "Pode ser dado", fromOwn: "Criado aqui", fromPlatform: "A plataforma", everything: "Tudo", everythingButConnect: "Tudo, menos conectar",
    builtIn: "Da plataforma", waits: "Espera aprovação", notFound: "Não encontrado",
    comesWith: "Vem com o Nereus", neverChange: "Nunca mudam", mayChange: "Podem ser editadas", created: "Criado",
    whyNoDelete: "Por que não tem Apagar", builtInWhy: "Um papel da plataforma faz parte de todo Nereus: o que é dado com ele deixaria de funcionar.", noDelete: "Sem Apagar: é da plataforma",
    things: (n) => `${n} ${n === 1 ? "papel" : "papéis"}`, notDeleted: "Não apagado", removeMany: (n) => `Apagar ${n} ${n === 1 ? "papel" : "papéis"}`,
    able: (n, all) => (n ? `${n} de ${all} ${n === 1 ? "pode" : "podem"} ser ${n === 1 ? "apagado" : "apagados"}` : all === 1 ? "você não pode apagá-lo aqui" : "você não pode apagar nenhum deles aqui"),
    tabRules: "Regras", tabBindings: "Bindings", tabDetails: "Detalhes", anywhere: "Em qualquer lugar",
    acts: "Mais ações", yaml: "Mostrar o YAML", code: { showYaml: "Mostrar o YAML", asCode: "{name} como código", view: "O que mostrar", yaml: "O YAML" }, yamlHint: "O papel, como a CLI o recebe.", commands: "Comandos",
    see: { title: "Ver o papel", line: "Suas regras, uma por linha.", comment: "O papel e o que ele permite" }, give: { title: "Dar a um time", line: "O que Novo Binding faz, de um terminal.", comment: "Um Binding dá o papel a um time" }, who: { title: "Listar quem tem", line: "O que a aba Bindings mostra.", comment: "Todos os Bindings do papel" },
    colAllows: "Em palavras", colRule: "Regra", colWho: "Quem", colWhere: "Onde", oneByOne: "tire o acesso de um por vez", mayNotRemove: "você não pode tirá-lo aqui",
    allows: "O que permite", noRule: "Não permite nada.", holders: "Quem tem", nobody: "Ninguém tem ainda.", nobodySeen: "Ninguém que você possa ver o tem.", showAll: "Mostrar todos",
    bindingsUnread: "Não foi possível ler quem o tem.", newRole: "Novo papel", fresh: "novo", oneMore: "1 Binding a mais", openIt: "Abrir", mayNot: { what: "Você não pode criar um papel aqui", why: "Você não pode criar papéis neste lugar.", next: "Peça a um administrador." }, notKnown: { what: "Novo papel não abriu", why: "Não foi possível verificar se você pode criar um papel aqui." }, tryAgain: "Tentar de novo", more: "Mais", edit: "Editar", remove: "Apagar",
    lockedHint: "Para dar menos do que isto, crie um papel seu.",
    readOnly: "Você pode ver os papéis, não mudar: peça a um administrador.",
    noneTitle: (org) => (org ? `Você não pode ver os papéis de ${org}` : "Você não pode ver os papéis"), noneLine: "Peça a um administrador o direito de vê-los.",
    unreadTitle: "Não foi possível ler os papéis", unreadLine: "A plataforma não respondeu.", again: "Tentar de novo", endedLine: "Sua sessão terminou.", signinAgain: "Entrar de novo",
  },
};

export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

export function routeOf(hash) {
  const [path, query = ""] = (typeof hash === "string" ? hash : "").split("?");
  const found = /^#\/roles(?:\/([^/]*))?\/?$/.exec(path);
  const role = found && found[1] && NAME.test(found[1]) ? found[1] : null;
  // What the query says that the screen does not know is left out, as in a Reef's address (reef-screen.js's placeOf).
  const tab = /^[a-z]+$/.exec(new URLSearchParams(query).get("tab") || "");
  return found && { role, ...(query === "new" && !found[1] ? { making: true } : {}), ...(role && tab ? { tab: tab[0] } : {}) };
}
// tab: one of an opened role's; its first is in no address.
export const hashOf = (role, tab = "") => (role ? `#/roles/${role}${tab && tab !== RULES ? `?tab=${tab}` : ""}` : "#/roles");
export const getCommand = (role) => `nereus authorization role get ${shellWord(role)}`;
export const holdersCommand = (role) => `nereus authorization binding list --role ${shellWord(role)}`;

// Whether the person may list the roles, at the installation or at one of their Organizations: true, false, or null when nobody
// answered.
export async function mayList(fetcher, token, me) {
  if (me && me.administrator === true) {
    return true;
  }
  let silent = false;
  for (const owner of [null, ...organizationsOf(me).map(({ id }) => ({ kind: "Organization", id }))]) {
    const found = await asked(fetcher, canIRequest(question("list", "roles", owner), token), CHECK_FOR);
    if (found.ok && found.body && found.body.allowed === true) {
      return true;
    }
    silent = silent || !found.ok;
  }
  return silent ? null : false;
}

// What a role gives, as a filter reads it: what each rule says and the rule itself.
const ruleTexts = (role, lang) => role.rules.flatMap((rule) => [ruleWords(rule, lang), exact(rule)]);

// The roles in two groups, those made here and the platform's.
export function groupsOf(roles) {
  return [roles.filter((role) => !role.platform), roles.filter((role) => role.platform)];
}

export function rolesScreen(deps) {
  const { doc, section, split, kit } = deps;
  const view = doc.defaultView;
  const t = () => textOf(deps.lang());
  const cli = () => teamWords(deps.lang()).cli;
  const h = (tag, className = "", text = null) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== null) {
      node.textContent = text;
    }
    return node;
  };
  const button = (className, text, data = {}) => {
    const node = h("button", className, text);
    node.type = "button";
    Object.assign(node.dataset, data);
    return node;
  };
  const state = {
    role: null, tab: "", roles: null, bindings: null, teams: null, users: null, places: placesOf([], []), refused: false, loaded: false, gen: 0, all: null, kinds: null, asking: false, writing: false, fresh: null, given: null, making: false,
    live: { updated: null, reading: false, failed: false },
  };
  let pick = null;

  // ---- The frame, drawn once.
  const frameNode = h("div", "nk-split");
  frameNode.id = "roles-split";
  frameNode.dataset.pane = "list";
  const list = h("section", "nk-pane-list");
  list.id = "roles-list";
  const head = h("div", "nk-pane-head");
  const rows = h("div", "nk-pane-rows");
  rows.id = "roles-rows";
  // The table's filter, over the rows of a phone (#4887).
  const over = rowsFilter(doc, { id: "roles-filter", lang: deps.lang, rows, filter: () => table.filter, redraw: () => draw() });
  const filter = over.input;
  head.append(over.node);
  list.append(head, rows);
  const one = h("section", "nk-pane-item");
  one.id = "roles-one";
  const tabs = itemTabs(doc, { ids: "roles-item", picked: (id) => tabTo(id) });
  const body = h("div", "nk-item-body");
  body.id = "roles-main";
  body.append(...tabs.nodes);
  one.append(body);
  frameNode.append(list, one);
  // The roles on a desktop: what each column says, and what it sorts by.
  const table = dataTable(doc, {
    kind: "role", lang: deps.lang, onChange: () => keepTable(), idOf: (role) => role.name, hrefOf: (role) => hashOf(role.name),
    act: (id, from, ticked) => (id === "delete" ? removeTicked(ticked, from) : id === "role" ? newRole(from) : newBinding(null, from)),
    things: (n) => t().things(n), select: { acts: (ticked) => tickedActs(ticked), madeOf: (role) => role.made },
    columns: [
      { id: "name", label: () => t().colName, value: (role) => role.name, marks: (role) => [...(state.fresh === role.name ? [freshChip()] : []), ...(role.held ? [heldChip(t())] : []), ...(table.why(role) ? [missedChip(table.why(role))] : [])] },
      { id: "from", label: () => t().colFrom, value: (role) => (role.platform ? t().fromPlatform : t().fromOwn) },
      { id: "gives", label: () => t().colGives, value: (role) => (reachOf(role.rules) ? Infinity : role.rules.length), text: (role) => ({ all: t().everything, allButConnect: t().everythingButConnect })[reachOf(role.rules)] || t().ruleCount(role.rules.length), find: (role) => ruleTexts(role, deps.lang()).join("\n") },
      { id: "bindings", label: () => t().colBindings, value: (role) => (state.bindings ? givenBy(role) : null), text: (role) => holdersWords(role, t()) },
      { id: "place", wide: true, label: () => t().colPlace, value: (role) => (role.owner ? cap(placed(role.owner).below) : t().anywhere) },
    ],
  });
  // The opened role's own lists on a desktop (#4689), one pair per role: each starts at its own sort, with nothing ticked.
  let own = { role: null };
  const ownOf = (role) => {
    if (own.role !== role.name) {
      own = {
        role: role.name,
        rules: dataTable(doc, {
          kind: "rule", own: true, lang: deps.lang, idOf: exact, things: (n) => t().ruleCount(n),
          columns: [
            { id: "allows", label: () => t().colAllows, value: (rule) => ruleWords(rule, deps.lang()), marks: (rule) => (everything(rule) ? [warned()] : []) },
            { id: "rule", code: true, label: () => t().colRule, value: exact },
          ],
        }),
        holders: dataTable(doc, {
          kind: "binding", own: true, lang: deps.lang, idOf: (binding) => binding.name,
          act: (id, from, [binding]) => unbind(binding, from),
          things: (n) => t().bindingCount(n), select: { acts: (ticked) => holderActs(ticked), madeOf: (binding) => binding.made },
          columns: [
            { id: "who", label: () => t().colWho, value: (binding) => whoOf(binding, teamName, deps.lang()).said, marks: (binding) => [...(state.given === binding.name ? [freshChip(t().fresh)] : []), ...chipsOf(binding, t())] },
            { id: "where", label: () => t().colWhere, value: (binding) => placed(binding.owner).line },
          ],
        }),
      };
    }
    return own;
  };
  // In the Split's place when nothing may be read, or nothing was.
  const whole = h("div", "role-whole");
  whole.id = "roles-whole";
  whole.hidden = true;
  section.replaceChildren(frameNode, whole);
  const frame = split.splitFrame(frameNode, {
    list: "table",
    words: () => ({ widen: t().widen, narrow: t().narrow }),
    onClose: () => closeItem(),
    onLayout: () => draw(),
  });

  // What takes the focus when the row that had it is gone.
  const headOf = () => (frame.table() ? table.rest() : filter);

  split.measure(one, [ROOMY]);

  // The table as it is stays in the browser's entry (#4689, NDS NV7), for a reload; within the page it is the table's own.
  const keepTable = () => {
    if (!section.hidden && routeOf(view.location.hash)) {
      deps.trail.keepView("roles", table.state());
    }
  };
  let brought = false;
  const bringTable = () => {
    const kept = brought ? null : deps.trail.view("roles");
    brought = true;
    if (kept) {
      table.restore(kept);
    }
  };

  const go = (hash) => {
    if (view.location.hash === hash) {
      draw();
    } else {
      view.location.hash = hash;
    }
  };
  // A tab of the opened role takes the address's place: a link to it opens it, and Back leaves the role, not the tab.
  const tabTo = (id) => {
    state.tab = id;
    if (pick && !section.hidden) {
      view.history.replaceState(view.history.state, "", hashOf(pick.name, id));
      // The + is the open tab's.
      changed();
    }
  };
  // A role is a screen of its own (#4687): leaving it is the way back to its list, never one more step ahead of it.
  const closeItem = () => deps.trail.up(hashOf(null));
  const ask = (sent, wait = READ_FOR) => asked(deps.fetcher, sent, wait);
  const administers = () => (deps.me() || {}).administrator === true;
  const roleOf = (name) => (state.roles || []).find((each) => each.name === name) || null;
  const heldBy = (role) => (state.bindings || []).filter((each) => each.role === role.name);
  // The Bindings that give it now, which every count says; those that wait for approval give nothing yet, and are said apart.
  const givenBy = (role) => heldBy(role).filter((each) => !each.held).length;
  const placed = (owner) => placeWords(state.places, owner, deps.lang());
  const redraw = () => keepFocus(frameNode, draw);
  const changed = () => {
    if (!section.hidden) {
      deps.changed();
    }
  };
  // What can-i answers, kept for a load; who administers the platform is not asked about.
  const rights = rightsOf({
    ask: (sent) => ask(sent, CHECK_FOR), token: deps.token, gen: () => state.gen, me: deps.me, pathOf: (owner) => state.places.pathOf(owner), known: () => !section.hidden && redraw(),
    asking: (now) => {
      // Every answer in: what a no leaves out, or says, is drawn too.
      const settled = state.asking && !now;
      state.asking = now;
      if (settled && !section.hidden) {
        view.queueMicrotask(redraw);
      }
    },
  });
  const may = (verb, kinds, owner = null) => administers() || rights.may(verb, kinds, owner);
  // Whether a Gate would hold what is created at this very place until it is approved (ADR 0031): false too when nobody answered.
  const holds = async (kinds, owner) => {
    if (administers()) {
      return false;
    }
    const found = await ask(canIRequest(question("create", kinds, owner), deps.token()), CHECK_FOR);
    return Boolean(found.ok && found.body && found.body.allowed !== true && found.body.ask);
  };
  // Where something new may be made, of the installation, the bar's Organization and its Project; the widest first.
  const placesHere = () => {
    const [organization, project] = [deps.organization(), deps.active()];
    return [null, ...(organization ? [{ kind: "Organization", id: organization }] : []), ...(project ? [{ kind: "Project", id: project }] : [])];
  };
  const startsFor = (kinds) => placesHere().filter((node) => may("create", kinds, node));

  // A team by its name, with where it is when another has the same; by its id when it was not listed.
  const teamName = (id) => {
    const teams = state.teams || [];
    const found = teams.find((each) => each.id === id);
    return !found ? id : teams.some((each) => each !== found && each.name === found.name) ? `${state.places.line(found.owner)} › ${found.name}` : found.name;
  };
  // Only who sees every team and every User can say that one is gone.
  const gone = (binding) => administers() && ((binding.team && state.teams && !state.teams.some((each) => each.id === binding.team)) || (binding.user && state.users && !state.users.includes(binding.user)));

  // Only the address opens a role: the list is a place of its own (#4687).
  const choose = () => roleOf(state.role);

  // ---- Writing: the forms (role-form.js), then everything read again.
  const anchor = (from) => (from && from.isConnected && from.getClientRects().length ? from : [deps.anchor && deps.anchor()].find((each) => each && each.getClientRects().length) || section);
  const ui = { doc, kit, deps, h, button, ask, may, holds, state, placed, heldBy, teamName, anchor, words: t, load: () => load() };
  // One form at a time; closed, the focus is on what opened it, or on the one drawn in its place.
  const writing = async (from, run) => {
    if (state.writing) {
      return;
    }
    state.writing = true;
    try {
      await run();
    } catch (error) {
      console.error(error);
    } finally {
      state.writing = false;
    }
    const now = doc.activeElement;
    if (!section.hidden && (!now || now === doc.body)) {
      const act = from && (from.dataset.role ? `[data-role="${CSS.escape(from.dataset.role)}"]` : from.dataset.act ? `[data-act="${CSS.escape(from.dataset.act)}"]` : "");
      const next = [from, act && one.querySelector(act), pick && rows.querySelector(`[data-kind="role"][data-id="${CSS.escape(pick.name)}"]`), headOf()].find((each) => each && each.isConnected && each.getClientRects().length);
      if (next) {
        next.focus({ preventScroll: true });
      }
    }
    // Nothing of it is shown now: something of the screen that is.
    if (doc.activeElement === doc.body) {
      const near = !section.hidden && [...one.querySelectorAll("button:not(:disabled)")].find((each) => each.getClientRects().length);
      if (near) {
        near.focus({ preventScroll: true });
      } else {
        kit.focusShown(section);
      }
    }
  };
  const opened = (name, tab) => go(hashOf(name, tab));
  const newRole = (from) => writing(from, async () => {
    // Where the person is, when they may there; a wider place is theirs to pick.
    const start = startsFor("roles").at(-1) || null;
    state.fresh = state.given = null;
    const made = await roleSheet(ui, from, { start });
    if (made) {
      await told(made);
    }
  });
  // The row of a role in the list, brought into what is shown.
  const listedRow = (name) => {
    if (frame.table()) {
      table.reveal(name);
    } else if (!table.filter.keeps(roleOf(name))) {
      table.clearFilter();
      draw();
    }
    return rows.querySelector(`[data-kind="role"][data-id="${CSS.escape(name)}"]`);
  };
  // The same of a Binding of the opened role: the control its row has, null to who may not remove it.
  const holderOf = (role, name) => {
    const at = CSS.escape(name);
    if (frame.table()) {
      ownOf(role).holders.reveal(name);
    } else if (!one.querySelector(`[data-binding="${at}"]`)) {
      state.all = role.name;
      draw();
    }
    return one.querySelector(`#roles-holders [data-act="tick"][data-id="${at}"], [data-binding="${at}"] .role-more`);
  };
  // What was made is told where it is (#4870): its row marked and with the focus, and a notice that leads to it (form-dialog.js's landed).
  const told = async (made) => {
    const left = view.location.hash;
    state.fresh = made.name;
    if (pick && !section.hidden) {
      closeItem();
    }
    await landed(anchor(null), {
      said: made.held ? "" : formWords(deps.lang()).ends.create(made.name).saved.join(""), action: t().openIt, open: () => opened(made.name), read: load(),
      stays: () => !section.hidden && !pick && [left, hashOf(null)].includes(view.location.hash) && Boolean(roleOf(made.name)),
      row: () => listedRow(made.name),
    });
    if (made.held) {
      sayHeld(kit, anchor(null), { hold: made.held, name: made.name, waits: formWords(deps.lang()).waits(made.name), lang: deps.lang() });
    }
  };
  // The address of New role (#/roles?new), once what the person may do is known; it opens it once, never again on a reload.
  const making = () => {
    if (!state.making || !state.loaded || section.hidden) {
      return;
    }
    const may = startsFor("roles").length > 0;
    if (!may && state.asking) {
      return;
    }
    state.making = false;
    if (may) {
      newRole(null);
    } else if (placesHere().some((node) => rights.unsure("create", "roles", node))) {
      // Asked again, its answer draws the screen, which comes back here.
      kit.refused(anchor(null), { ...t().notKnown, next: { label: t().tryAgain, run: () => {
        state.making = true;
        rights.refresh();
      } } });
    } else {
      kit.refused(anchor(null), t().mayNot);
    }
  };
  const editRole = (role, from) => writing(from, async () => {
    let reading = null;
    const saved = await roleSheet(ui, from, { role, landed: () => {
      reading = load();
    } });
    if (saved) {
      await (reading || load());
      if (saved.held) {
        sayHeld(kit, anchor(from), { hold: saved.held, name: role.name, waits: formWords(deps.lang()).waits(role.name), lang: deps.lang() });
      }
    }
  });
  const shownNames = () => (frame.table() ? table.ids() : groupsOf((state.roles || []).filter(table.filter.keeps)).flat().map((each) => each.name));
  // Whether the person may delete a role from the list, asked of can-i as it is ticked: null until the first answer, which then holds while
  // it is asked again. The platform's own are never deleted here; what the API refuses is told once it did.
  const answers = new Map();
  const answered = (key, yes) => {
    if (yes || !state.asking) {
      answers.set(key, yes);
    }
    return answers.get(key) ?? null;
  };
  const mayDelete = (role) => (role.platform ? false : answered(`role ${role.name}`, may("delete", "roles", role.owner)));
  // What the strip over who has the role offers: the access of one, taken away as from its row on a phone.
  const holderActs = (ticked) => {
    if (ticked.length > 1) {
      return { note: t().oneByOne };
    }
    const yes = answered(`binding ${ticked[0].name}`, may("delete", "bindings", rightNode(ticked[0])));
    return yes ? { actions: [{ id: "unbind", label: bindWords(deps.lang()).removeAccess, icon: "delete", danger: true }] } : yes === false ? { note: t().mayNotRemove } : {};
  };
  // What the table's strip offers for the ticked roles, and how many of them it is for.
  const tickedActs = (ticked) => {
    const found = ticked.map(mayDelete);
    if (found.includes(null)) {
      return {};
    }
    const able = found.filter(Boolean).length;
    return {
      note: ticked.length > 1 || !able ? t().able(able, ticked.length) : "",
      actions: able ? [{ id: "delete", label: ticked.length === 1 ? t().remove : t().removeMany(able), icon: "delete", danger: true }] : [],
    };
  };
  // One is asked about as in its own screen; several in one question, one call each (#4688).
  const removeTicked = (ticked, from) => {
    const roles = ticked.filter((role) => mayDelete(role) === true);
    return roles.length === 1 ? removeRole(roles[0], from) : roles.length ? removeRoles(roles, ticked.length - roles.length, from) : null;
  };
  const removeRoles = (roles, left, from) => writing(from, async () => {
    const names = shownNames();
    const ends = await deleteRoles(ui, from, roles, { left, ended: (role, end) => {
      // Out of the list as it goes, under the dialog; one that stayed keeps its tick, and why.
      table.ended(role.name, end);
      if (end.done) {
        state.roles = (state.roles || []).filter((each) => each.name !== role.name);
      }
      if (!section.hidden) {
        draw();
      }
    } });
    if (!ends) {
      return;
    }
    if (!section.hidden) {
      const next = nextRow(names, roles[0].name, shownNames());
      (table.toTick() || (next && rows.querySelector(`[data-kind="role"][data-id="${CSS.escape(next)}"]`)) || headOf()).focus({ preventScroll: true });
    }
    await load();
  });
  const removeRole = (role, from) => writing(from, async () => {
    const before = { names: shownNames(), at: view.location.hash, chosen: Boolean(pick) && pick.name === role.name };
    let reread = null;
    // Out of the list at once, its item closed, under the green; then everything read again.
    let taken = false;
    const landed = () => {
      if (taken) {
        return;
      }
      taken = true;
      table.ended(role.name, { done: true });
      state.roles = (state.roles || []).filter((each) => each.name !== role.name);
      if (!section.hidden) {
        if (before.chosen && view.location.hash === before.at) {
          state.role = null;
          view.history.replaceState(view.history.state, "", hashOf(null));
        }
        draw();
      }
    };
    const answer = await deleteRole(ui, from, role, { landed, unsure: () => {
      reread = load();
    } });
    await reread;
    if (!answer) {
      return;
    }
    if (!answer.again) {
      landed();
    }
    if (!section.hidden && !answer.again) {
      const next = nextRow(before.names, role.name, shownNames());
      ((next && rows.querySelector(`[data-kind="role"][data-id="${next}"]`)) || headOf()).focus({ preventScroll: true });
    }
    // Gone before anything was pressed: no green said it.
    if (!answer.said) {
      const ends = formWords(deps.lang()).ends.remove(role.name);
      kit.snack(anchor(null), (answer.deleted ? ends.saved : ends.already).join(""));
    }
    await load();
  });
  const newBinding = (role, from) => writing(from, async () => {
    state.fresh = state.given = null;
    const given = await bindSheet(ui, from, role && mayBind(role) ? role : null, startsFor("bindings"), mayBind);
    if (given) {
      await toldGiven(given);
    }
  });
  // What was given is told where the person is (#4871): the role's row in the list, or, in an opened role, the Binding's own. One that
  // waits for an approval gives nothing yet: no row is marked, and the notice says that it waits.
  const toldGiven = async (given) => {
    const left = view.location.hash;
    const words = bindWords(deps.lang());
    if (given.held) {
      await load();
      sayHeld(kit, anchor(null), { hold: given.held, name: given.role, waits: words.waits(given.role, given.who), lang: deps.lang(), undo: "access" });
      return;
    }
    const inside = !section.hidden && pick ? pick.name : null;
    state.fresh = inside ? null : given.role;
    state.given = given.name;
    await landed(anchor(null), {
      said: words.ends.give(given.role, given.who).saved.join(""), ...(inside === given.role ? {} : { action: t().openIt }), open: () => opened(given.role, HOLDERS), read: load(),
      stays: () => !section.hidden && view.location.hash === left && Boolean(roleOf(given.role)),
      row: () => (!inside ? listedRow(given.role) : inside === given.role ? holderOf(roleOf(given.role), given.name) : null),
    });
  };
  const unbind = (binding, from) => writing(from, async () => {
    let reread = null;
    // The control of a Binding's row: its ⋮ on a phone, its checkbox in the table.
    const controls = () => [...one.querySelectorAll('.role-more, #roles-holders [data-act="tick"]')];
    const index = controls().findIndex((each) => each === from || each.dataset.id === binding.name);
    // Out of the card at once, under the green; then everything read again.
    let taken = false;
    const landed = () => {
      if (!taken) {
        taken = true;
        if (own.holders) {
          own.holders.ended(binding.name, { done: true });
        }
        state.bindings = (state.bindings || []).filter((each) => each.name !== binding.name);
        draw();
      }
    };
    const answer = await removeBinding(ui, from, binding, { landed, unsure: () => {
      reread = load();
    } });
    await reread;
    if (answer) {
      if (!answer.again) {
        landed();
      }
      // The focus on the next row's button.
      const rest = controls();
      const next = rest[Math.min(Math.max(index, 0), rest.length - 1)];
      if (next) {
        next.focus({ preventScroll: true });
      }
      if (!answer.said) {
        kit.snack(anchor(null), answer.line);
      }
      await load();
    }
  });
  // Where this role may be given: at one of the bar's places it reaches, or at its own.
  const mayBind = (role) => startsFor("bindings").some((node) => within(role, node, state.places.pathOf)) || (role.owner !== null && may("create", "bindings", role.owner));
  // What may be done to a role here. One that waits for approval takes no change until then; the platform's administrator never changes, and the other roles it made are never deleted here.
  const actionsOf = (role, words) => [
    ...(!role.locked && !role.held && may("apply", "roles", role.owner) ? [{ id: "edit", label: words.edit, icon: "edit" }] : []),
    ...(mayBind(role) ? [{ id: "bind", label: bindWords(deps.lang()).newBinding, icon: "person-add" }] : []),
    ...(!role.platform && may("delete", "roles", role.owner) ? [{ id: "delete", label: words.remove, icon: "delete", danger: true }] : []),
  ];
  const run = (id, role, from) => {
    if (id === "edit") {
      editRole(role, from);
    } else if (id === "delete") {
      removeRole(role, from);
    } else if (id === "bind") {
      newBinding(role, from);
    } else if (id === "new") {
      newRole(from);
    } else if (id === "more") {
      moreOf(role, from);
    } else if (id === "yaml") {
      const words = t();
      kit.commandModal(from, getCommand(role.name), { ...cli(), ...words.code }, { yaml: { name: role.name, file: `${role.name}.yaml`, text: yamlOf("Role", role.name, role.spec), hint: words.yamlHint }, view: "yaml" });
    }
  };
  // What else may be done to the opened role: a built-in one says why Delete is not there.
  const moreOf = async (role, from) => {
    const words = t();
    const removes = actionsOf(role, words).filter((each) => each.id === "delete");
    const picked = await kit.menu(from, [[{ id: "yaml", label: words.yaml, icon: "code" }], role.platform ? [{ id: "kept", label: words.noDelete, icon: "lock", note: true }] : removes]);
    if (picked && pick && pick.name === role.name) {
      run(picked, pick, from.isConnected ? from : one.querySelector('[data-role="more"]'));
    }
  };
  // The role's commands, for the top bar's Commands. Who gets it is the person's to write, and so is where, but for a role with a place of its own: with
  // none written it would be given on the whole instance.
  const commandsOf = (role, words) => [
    { ...words.see, command: getCommand(role.name) },
    { ...words.give, command: `${bindCommand("<name>", { role: role.name, owner: role.owner })}${role.owner ? "" : " --project <project>"}` },
    { ...words.who, command: holdersCommand(role.name) },
  ];

  // ---- Reading. A list that fails keeps the one on screen (#3510, NDS RL3 and RL5).
  async function load({ skeleton = false, person = false } = {}) {
    const gen = ++state.gen;
    if (skeleton) {
      split.loading(frameNode, true);
      draw();
    }
    state.live = { ...state.live, reading: true };
    changed();
    await deps.fresh();
    const urls = { roles: ROLES, bindings: BINDINGS, teams: TEAMS, organizations: ORGANIZATIONS, projects: PROJECTS, ...(administers() ? { users: USERS } : {}) };
    const found = Object.fromEntries(await Promise.all(Object.entries(urls).map(async ([key, url]) => [key, await ask(readRequest(url, deps.token()))])));
    // An empty list is what the API answers a person with no right too: the platform always has a role of its own.
    let refused = found.roles.status === 403;
    let unsure = false;
    if (found.roles.ok && !(found.roles.body.items || []).length) {
      const allowed = await mayList(deps.fetcher, deps.token(), deps.me());
      refused = allowed === false;
      unsure = allowed === null;
    }
    await released(doc);
    if (gen !== state.gen) {
      return;
    }
    const itemsOf = (key, before, read) => {
      const answer = found[key];
      return answer && answer.ok && Array.isArray(answer.body.items) ? read(answer.body.items) : answer && lost(answer) && before ? before : null;
    };
    const missed = Object.values(found).filter(lost);
    const failed = missed.some((answer) => answer.status === 401) ? "ended" : missed.length > 0 || unsure;
    const raw = { organizations: itemsOf("organizations", state.organizations, (items) => items), projects: itemsOf("projects", state.projects, (items) => items) };
    Object.assign(state, raw, {
      places: placesOf(raw.organizations, raw.projects), refused, loaded: true,
      roles: refused ? null : unsure ? state.roles : itemsOf("roles", state.roles, rolesOf),
      bindings: refused ? null : itemsOf("bindings", state.bindings, bindingsOf),
      teams: itemsOf("teams", state.teams, (items) => items.map(({ metadata, spec }) => ({ id: metadata.name, name: String((spec && spec.name) || metadata.name), owner: spec && spec.owner ? { kind: cap(String(spec.owner.kind || "")), id: String(spec.owner.id || spec.owner.name || "") } : null }))),
      users: itemsOf("users", state.users, (items) => items.map((each) => each.metadata.name)),
      live: { ...state.live, reading: false, failed, updated: failed ? state.live.updated : Date.now() },
    });
    rights.refresh();
    if (person) {
      table.sorted();
    }
    split.loading(frameNode, false);
    redraw();
  }

  // ---- Drawing.
  const roleIcon = (role) => deps.icon(role.locked ? "lock" : role.platform ? "verified-user" : "key");
  // On a role just made, or just given to somebody, and on the Binding that gives it.
  const freshChip = (said = state.given ? t().oneMore : t().fresh) => h("span", "nk-fresh", said);
  const heldChip = (words) => stateChip(doc, "waiting", words.waits);
  // On a ticked role whose delete failed: why is in the strip, and in the chip's tooltip.
  const missedChip = (why) => {
    const chip = stateChip(doc, "failed", t().notDeleted);
    chip.title = why;
    return chip;
  };

  function rowOf(role, words) {
    const row = button("nk-pane-row", null, { kind: "role", id: role.name });
    if (pick && pick.name === role.name) {
      row.setAttribute("aria-current", "true");
    }
    const tile = h("span", "nk-pane-row-tile");
    tile.setAttribute("aria-hidden", "true");
    tile.append(roleIcon(role));
    const name = h("span", "nk-pane-row-name", role.name);
    row.toggleAttribute("data-fresh", state.fresh === role.name);
    name.append(...(state.fresh === role.name ? [freshChip()] : []), ...(role.held ? [heldChip(words)] : []));
    const count = state.bindings ? givenBy(role) : null;
    const waiting = heldBy(role).length - (count || 0);
    const held = [...(count ? [words.bindingCount(count)] : count === 0 && !waiting && may("list", "bindings") ? [words.nobodyShort] : []), ...(waiting ? [words.waitShort(waiting)] : [])];
    const meta = dotted([["gives", words.reach[reachOf(role.rules)] || words.ruleCount(role.rules.length)], ...held.map((each) => ["bindings", each])]);
    row.append(tile, name, writeLine(h("span", "nk-pane-row-meta"), meta));
    return swipeRow(doc, row, actionsOf(role, words), (id, from, back) => run(id, role, back || from));
  }

  // How many have it, for a cell: the Bindings that give it now, then those that wait; nobody only to who may list them all.
  const holdersWords = (role, words) => {
    if (!state.bindings) {
      return "";
    }
    const given = givenBy(role);
    const waiting = heldBy(role).length - given;
    return [...(given ? [String(given)] : !waiting && may("list", "bindings") ? [cap(words.nobodyShort)] : []), ...(waiting ? [words.waitShort(waiting)] : [])].join(" · ");
  };

  // What may be made here, one list for both: the shell's + on a phone, the buttons over the table on a desktop, its main one filled.
  const makes = () => (state.loaded && state.roles ? [
    ...(startsFor("bindings").length ? [{ id: "binding", label: bindWords(deps.lang()).newBinding, icon: "person-add" }] : []), ...(startsFor("roles").length ? [{ id: "role", label: t().newRole, icon: "add", main: true }] : []),
  ] : []);

  function drawTable(words) {
    const roles = state.roles || [];
    const lacks = [...(roles.some((each) => !each.platform) ? [] : [words.noOwn]), ...(roles.some((each) => each.platform) ? [] : [words.platformHidden])].join(" ");
    table.draw({
      items: roles, fresh: state.fresh, current: pick && pick.name, loading: !state.loaded, label: words.roles,
      actions: makes(), note: roles.length ? lacks : "", empty: lacks,
    });
    if (table.node.parentNode !== rows) {
      rows.replaceChildren(table.node);
    }
  }

  function drawList(words) {
    list.setAttribute("aria-label", words.list);
    if (frame.table()) {
      drawTable(words);
      return;
    }
    if (!state.loaded) {
      over.draw();
      // The skeleton's rows: placeholder words, every box at its size.
      rows.replaceChildren(...["role-one", "role-two", "role-three"].map((name) => {
        const row = button("nk-pane-row", null, { kind: "placeholder" });
        row.append(h("span", "nk-pane-row-tile"), h("span", "nk-pane-row-name", name), h("span", "nk-pane-row-meta", words.ruleCount(2)));
        row.setAttribute("aria-hidden", "true");
        row.inert = true;
        return row;
      }));
      return;
    }
    const roles = state.roles || [];
    const [own, platform] = groupsOf(roles.filter(table.filter.keeps));
    const group = (title, found, none) => (found.length || none ? [h("h3", "nk-group-title", title), ...(found.length ? found.map((role) => rowOf(role, words)) : [h("p", "nk-pane-none", none)])] : []);
    rows.replaceChildren(...(table.filter.words().length && !own.length && !platform.length ? [h("p", "nk-pane-none", words.noMatch)] : [
      ...group(words.groupOwn, own, roles.some((each) => !each.platform) ? "" : words.noOwn), ...group(words.groupPlatform, platform, roles.some((each) => each.platform) ? "" : words.platformHidden),
    ]));
    over.draw(own.length + platform.length, roles.length);
    swipeList(rows).hint("roles");
  }

  // A panel's own list, by the id its tests and its focus find it by.
  const partOf = (id, ...children) => {
    const node = h("div");
    node.id = `roles-${id}`;
    node.append(...children);
    return node;
  };

  function rulesPart(role, words) {
    let rules;
    if (frame.table()) {
      const { rules: listed } = ownOf(role);
      listed.draw({ items: role.rules, label: words.allows });
      rules = listed.node;
    } else {
      rules = h("ul", "role-rules");
      rules.append(...role.rules.map((rule) => ruleRow(doc, deps.icon, rule, deps.lang())));
    }
    const hint = [];
    if (role.locked && startsFor("roles").length) {
      hint.push(h("p", "role-foot", words.lockedHint));
      hint[0].append(button("nk-button", words.newRole, { variant: "text", role: "new" }));
    }
    return partOf("allows", role.rules.length ? rules : h("p", "role-none", words.noRule), ...hint);
  }

  // What a Binding's name wears: that it waits, and that who has it is gone.
  const chipsOf = (binding, words) => [...(binding.held ? [heldChip(words)] : []), ...(gone(binding) ? [stateChip(doc, "attention", words.notFound)] : [])];
  // A rule that gives everything: the words say it, the mark makes it seen.
  const warned = () => {
    const mark = h("span", "role-rule-warned");
    mark.setAttribute("aria-hidden", "true");
    mark.append(deps.icon("attention"));
    return mark;
  };

  // One row per Binding: who, and where.
  function holderRow(binding, words) {
    const who = whoOf(binding, teamName, deps.lang());
    const item = h("li");
    const row = h("div", "nk-row");
    row.dataset.binding = binding.name;
    row.toggleAttribute("data-fresh", state.given === binding.name);
    const mark = h("span", "nk-row-icon");
    mark.setAttribute("aria-hidden", "true");
    mark.append(deps.icon(who.kind === "user" ? "me" : who.kind === "machine" ? "key" : "groups"));
    const text = h("div", "nk-row-text");
    text.append(h("div", "nk-row-title", who.said), h("div", "nk-row-line", placed(binding.owner).line));
    const end = h("div", "nk-row-end");
    end.append(...(state.given === binding.name ? [freshChip(words.fresh)] : []), ...chipsOf(binding, words));
    if (may("delete", "bindings", rightNode(binding))) {
      const said = bindWords(deps.lang());
      const more = button("nk-icon-action role-more", null, { more: binding.name });
      more.setAttribute("aria-label", `${words.more}: ${who.said}`);
      more.setAttribute("aria-haspopup", "menu");
      more.title = words.more;
      more.append(deps.icon("more"));
      more.addEventListener("click", async () => {
        if (await kit.menu(more, [[{ id: "unbind", label: said.removeAccess, icon: "delete", danger: true }]])) {
          unbind(binding, more);
        }
      });
      end.append(more);
    }
    row.append(mark, text, end);
    item.append(row);
    return item;
  }

  function holdersPart(role, words) {
    if (!state.bindings) {
      return partOf("holders", h("p", "role-none", words.bindingsUnread));
    }
    const held = heldBy(role);
    if (!held.length) {
      return partOf("holders", h("p", "role-none", may("list", "bindings") ? words.nobody : words.nobodySeen));
    }
    if (frame.table()) {
      const { holders: listed } = ownOf(role);
      listed.draw({ items: held, fresh: state.given, label: words.holders });
      return partOf("holders", listed.node);
    }
    const shown = state.all === role.name ? held : held.slice(0, MOST);
    const holders = h("ul", "nk-list role-holders");
    holders.append(...shown.map((binding) => holderRow(binding, words)));
    return partOf("holders", holders, ...(shown.length < held.length ? [button("nk-button", words.showAll, { variant: "text", role: "all" })] : []));
  }

  // What the role is, and of a built-in one why nothing deletes it.
  function detailsOf(role, words) {
    const made = new Date(role.created);
    return [
      pairsOf(doc, [
        role.platform ? { label: words.colFrom, value: words.builtIn, line: words.comesWith } : { label: words.colFrom, value: words.fromOwn, line: role.owner ? placed(role.owner).title : "" },
        { label: words.colPlace, value: role.owner ? cap(placed(role.owner).below) : words.anywhere },
        ...(role.platform ? [{ label: words.tabRules, value: role.locked ? words.neverChange : words.mayChange }] : []),
        ...(Number.isNaN(made.getTime()) ? [] : [{ label: words.created, value: made.toLocaleDateString(deps.lang(), { day: "numeric", month: "short", year: "numeric" }) }]),
      ]),
      ...(role.platform ? [blockOf(doc, words.whyNoDelete, null, h("p", "", words.builtInWhy))] : []),
    ];
  }

  // New binding, in the panel of the Bindings; where there is no room it is the shell's + (declared).
  const gives = (role) => ({ id: "binding", label: bindWords(deps.lang()).newBinding, icon: "person-add", run: (from) => newBinding(role, from) });

  // The header's name, marks and buttons, drawn again only when one changed: a button may have a menu or a form open, which gives it the focus back.
  let headed = "";
  function drawHead(role, words) {
    const edit = actionsOf(role, words).find((each) => each.id === "edit");
    const now = JSON.stringify([role.name, role.held, role.platform, Boolean(edit), deps.lang()]);
    if (now === headed) {
      return;
    }
    headed = now;
    const named = (node, label, ...inside) => {
      node.title = label;
      node.setAttribute("aria-label", label);
      node.append(...inside);
      return node;
    };
    const more = named(button("nk-icon-action", null, { role: "more" }), words.acts, deps.icon("more"));
    more.setAttribute("aria-haspopup", "menu");
    tabs.head({
      name: role.name, state: role.held ? { key: "waiting", word: words.waits } : null,
      marks: role.platform ? [h("span", "nk-itab-mark", words.builtIn)] : [],
      acts: [...(edit ? [named(button("nk-button nk-itab-edit", null, { role: "edit" }), edit.label, deps.icon("edit"), h("span", "", edit.label))] : []), more],
    });
    one.querySelector(".nk-itab-mark")?.prepend(deps.icon("lock"));
  }

  function drawItem(words) {
    one.setAttribute("aria-label", words.item);
    one.toggleAttribute("data-tabs", Boolean(pick));
    body.hidden = !pick;
    if (!pick) {
      return;
    }
    const role = pick;
    drawHead(role, words);
    const given = state.bindings ? givenBy(role) : null;
    const waiting = heldBy(role).length - (given || 0);
    const all = [{ id: RULES, label: words.tabRules, count: role.rules.length }, { id: HOLDERS, label: words.tabBindings, count: given }, { id: DETAILS, label: words.tabDetails, count: null }];
    tabs.draw({ tabs: all, tab: state.tab, item: JSON.stringify([role.name, role.made]) });
    if (state.tab && !all.some((each) => each.id === state.tab)) {
      tabTo(RULES);
    }
    // Said only once can-i answered everything: a no on its way is no answer.
    const readOnly = !actionsOf(role, words).length && !role.locked && !(role.held && may("apply", "roles", role.owner)) && !startsFor("roles").length && !state.asking;
    const note = h("p", "nk-notice role-note", words.readOnly);
    note.dataset.tone = "neutral";
    const give = panelHead(doc, [words.holders, ...(waiting ? [words.waitCount(waiting)] : [])].join(" · "), frame.table() && mayBind(role) ? gives(role) : null);
    give.querySelector("button")?.setAttribute("data-variant", "filled");
    const at = doc.activeElement;
    tabs.panel(RULES).replaceChildren(...(readOnly ? [note] : []), panelHead(doc, words.allows, null), rulesPart(role, words));
    tabs.panel(HOLDERS).replaceChildren(give, holdersPart(role, words));
    tabs.panel(DETAILS).replaceChildren(...detailsOf(role, words));
    // The tables are the same ones, taken out and put back: what had the focus in one has it again.
    if (at !== doc.activeElement && body.contains(at)) {
      at.focus({ preventScroll: true });
    }
  }

  // The Organization of the bar's context, by its name.
  const orgName = () => {
    const all = organizationsOf(deps.me());
    return (all.find((each) => each.id === deps.organization()) || all[0] || { name: "" }).name;
  };

  function drawWhole(words) {
    const box = h("div", "nk-empty");
    const mark = h("span", "nk-empty-icon");
    mark.setAttribute("aria-hidden", "true");
    mark.append(deps.icon(state.refused ? "lock" : "attention"));
    const ended = state.live.failed === "ended";
    box.append(mark, h("h2", "nk-empty-title", state.refused ? words.noneTitle(orgName()) : words.unreadTitle), h("p", "nk-empty-text", state.refused ? words.noneLine : ended ? words.endedLine : words.unreadLine));
    if (!state.refused) {
      const next = button("nk-button", ended ? words.signinAgain : words.again, { role: "again" });
      next.addEventListener("click", () => (ended ? deps.again() : load({ skeleton: true })));
      box.append(next);
    }
    whole.replaceChildren(box);
  }

  function draw() {
    const words = t();
    const shut = state.loaded && !state.roles && !frameNode.hasAttribute("data-loading");
    frameNode.hidden = shut;
    whole.hidden = !shut;
    if (shut) {
      pick = null;
      drawWhole(words);
    } else {
      const left = pick;
      pick = choose();
      const held = one.contains(doc.activeElement);
      const listed = rows.contains(doc.activeElement);
      // On what the shell draws of the item, which goes with it.
      const shell = deps.bars().some((each) => each.contains(doc.activeElement));
      frame.set({ chosen: Boolean(pick) });
      drawList(words);
      drawItem(words);
      // The item before or after.
      if (left && pick && left.name !== pick.name) {
        split.settle(one);
      }
      // The shell draws the role's name, its way back and its buttons, and takes them away.
      changed();
      view.queueMicrotask(making);
      // Opened from the table, which is gone with the name that had the focus: on the way back to it.
      if (!left && pick && frame.table() && listed) {
        deps.arrow().focus({ preventScroll: true });
      }
      // Back on the list: the focus on the name that was opened, in sight, when what held it is gone, never from a control the person
      // moved to; on the table's header when the role itself is gone.
      if (left && !pick && (held || shell || doc.activeElement === doc.body)) {
        const name = rows.querySelector(`[data-kind="role"][data-id="${CSS.escape(left.name)}"]`);
        (name || (frame.table() ? table.rest() : null))?.focus({ preventScroll: true });
        if (name) {
          name.scrollIntoView({ block: "nearest" });
        }
      }
      return;
    }
    changed();
  }

  // ---- Events.
  rows.addEventListener("click", (event) => {
    const row = event.target.closest('[data-kind="role"]');
    if (!row) {
      return;
    }
    split.settle(one);
    // A name in the table is a link: the browser follows it, in another tab when asked to.
    if (row.localName !== "a") {
      go(hashOf(row.dataset.id));
    }
  });
  one.addEventListener("click", (event) => {
    const target = event.target.closest('[data-role="all"]');
    if (target && pick) {
      const next = one.querySelectorAll(".role-holders [data-binding]").length;
      state.all = pick.name;
      draw();
      // The button is gone: the first row it brought takes the focus.
      const row = one.querySelectorAll(".role-holders [data-binding]")[next];
      row.tabIndex = -1;
      row.focus({ preventScroll: true });
      return;
    }
    const act = event.target.closest("[data-role]");
    if (act && !act.disabled && pick) {
      run(act.dataset.role, pick, act);
    }
  });
  // Read again every 30 seconds while it shows, unless Settings turned it off.
  const due = () => !section.hidden && doc.visibilityState === "visible" && deps.polls() && state.loaded && !state.live.reading && !state.writing;
  view.setInterval(() => due() && load(), EVERY * 1000);
  doc.addEventListener("visibilitychange", () => {
    if (due() && Date.now() - (state.live.updated || 0) > EVERY * 1000) {
      load();
    }
  });

  return {
    liveFrame: frameNode,
    refresh: () => (state.live.reading ? Promise.resolve() : load({ person: true })),
    open(route) {
      state.role = route.role;
      state.tab = route.tab || "";
      if (route.role) {
        state.fresh = state.given = null;
      }
      if (route.making) {
        state.making = true;
        view.history.replaceState(view.history.state, "", hashOf(null));
      }
      bringTable();
      if (!state.loaded && !state.live.reading) {
        load({ skeleton: true });
        return;
      }
      draw();
    },
    redraw: () => !section.hidden && draw(),
    declared() {
      return {
        title: pick ? pick.name : "", line: "", back: pick ? t().allRoles : "", arrow: Boolean(pick), tabs: [], tab: "",
        // An opened role has its name and its buttons in its own header; the bar has the list's name, refresh and Commands.
        item: pick ? { kind: t().roles, commands: true } : null,
        // The shell leaves its + out over a table (#4690), which draws the same actions.
        list: frame.table() ? "table" : "rows",
        room: !pick,
        // In an opened role the + is the Bindings', where the panel has no button for it.
        actions: !pick ? makes() : tabs.at() === HOLDERS && !frame.table() && mayBind(pick) ? [gives(pick)] : [],
        live: { ...state.live, on: deps.polls(), every: EVERY },
        stepper: pick && frame.table() ? stepperIn(table.ids(), pick.name, hashOf) : null,
      };
    },
    act(id, from = null) {
      if (from && pick && id === "commands") {
        commandsDialog(from, commandsOf(pick, t()), { name: pick.name, words: { ...cli(), commands: t().commands } });
      } else if (id === "role") {
        newRole(null);
      } else if (id === "binding") {
        newBinding(pick, null);
      }
    },
    back() {
      deps.trail.up(hashOf(null));
    },
  };
}
