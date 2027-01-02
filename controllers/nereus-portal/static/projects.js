// The Projects screen (#3326, step 5a of journey #3289; spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker.html,
// projItem and the opened Project's tabs), reached from the menu's Projects, shown when GET /v1/me lists an Organization. A
// Split of the portal's own (kit.css .nk-split, split.js) under the tabs it declares to the shell:
// - Projects: the tree the top bar's context reaches (GET /v1/tenancy/projects): the active Project and everything under
//   it, or the whole Organization with none. On a desktop (#4695, nds/patterns/list-and-item) it is a table (data-table.js), the
//   parents quiet before a name, and several are ticked and deleted at once; on a phone it is rows, with a filter that keeps each
//   match's ancestors dimmed, Collapse all and Sort (organizations.js treeRows).
// - A Project opens at the whole width in tabs joined to their panel (#4869, nds/patterns/item-tabs, item-tabs.js, the mockup
//   docs/specs/portal-pattern/item-screen.html): Overview, its Environments (those that name it, ADR 0041: spec.serves, else a
//   Project owner), its own Teams, its Subprojects (its children) and Details, each list with its count. Edit and the more menu stand
//   beside its name; what is made in it is made in its tab's panel, or by the shell's + where the panel has no room. Opening never
//   makes the Project active (owner, 2026-12-16): Make active stays its own action, in the more menu.
// - A name in a panel opens the Environment or the team on its own screen, or the sub-project over this one; back returns to the tab.
//   The expired Environments are behind the Expired chip, out of every count (#3586).
// Routes: #/projects and #/projects/projects/<project>[?tab=<tab>]; the addresses before the tabs, #/projects/open/<project>[/<tab>[/<item>]],
// open the same Project on the same tab.
//
// The screen writes only New Project and New sub-project (#3434, POST /v1/tenancy/projects, from project-form.js's sheet) and
// a Project's Edit (#3723, node-edit.js) and Delete (#3722, project-delete.js), in its header and on its row, for who may:
// New environment hands over to the Environments' own dialog (deps.newEnvironment), Make active to the bar's context
// (deps.activate), and a team's Open to the Teams screen (#3293). The list's width and the tree's order are the
// Organizations' (organizations.js), kept on the device through deps.kept.
//
// The pure part runs in node (test_projects.mjs); projectsScreen draws the section. Every text through textContent.

import { ACT_FOR, CHECK_FOR, asked, messageOf } from "./onboard.js";
import {
  PROJECTS, READ_FOR, SORTS, TEAMS, canIRequest, commandOf as orgCommandOf, commandPathOf, countsOf, folds, lettersOf, mayCreateProject, organizationsOf, pathOf, projectQuestion,
  childOf, parentOf, projectRequest, readRequest, servedBy, sortOf, teamsOf, treeOf, treeRows,
} from "./organizations.js";
import { dataTable } from "./data-table.js";
import { dotted, rowsFilter, writeLine } from "./table-filter.js";
import { stepperIn } from "./stepper.js";
import { projectDeleter, textOf as deleteTextOf } from "./project-delete.js";
import { nodeEditor, textOf as editTextOf } from "./node-edit.js";
import { nameSheet, textOf as formTextOf } from "./project-form.js";
import { createQuestion, hashOf as teamHash, leadOf, membersOf, nodePathOf, shellWord, teamRequest } from "./teams.js";
import { envStateOf, isLive, stateChip } from "./state.js";
import { ago, envHash, remaining, servesView } from "./environments.js";
import { commandsDialog } from "./form-dialog.js";
import { hubOf, itemTabs, noticeOf, pairsOf, panelHead, tableOf as linesOf } from "./item-tabs.js";
import { focusFold, released, swipeList, swipeRow, treeNodes } from "./listrow.js";
import { keepFocus, lost } from "./refresh.js";
import { yamlOf } from "./role-form.js";

export const ENVIRONMENTS = "/v1/environment/environments";
// The tabs of an opened Project, by their id in its address; the first has none.
const [OVERVIEW, ENVS, TEAMS_TAB, SUBS, DETAILS] = ["overview", "environments", "teams", "subprojects", "details"];
export const OPEN_TABS = [OVERVIEW, ENVS, TEAMS_TAB, SUBS, DETAILS];
// What the addresses before #4869 called one of them.
const FORMER = { "sub-projects": SUBS };
// An id in a route: a Project's or a team's id (prj-..., team-...), or a NAME of one made before ids.
const ID = /^[a-z0-9][a-z0-9-]{0,62}$/;
// The width of the pane from which its tabs have a desktop's measures, as kit.css draws them.
const ROOMY = 760;
// How many names a line of Overview says before "+n".
const NAMES_MOST = 3;

const TEXTS = {
  en: {
    projects: "Projects",
    list: "The list",
    item: "The chosen item",
    widen: "Hide the list",
    narrow: "Show the list",
    back: "Back",
    tabProjects: "Projects",
    // An opened Project (#4869): its tabs, and the line over what each of them lists.
    tabs: { overview: "Overview", environments: "Environments", teams: "Teams", subprojects: "Subprojects", details: "Details" },
    tabLines: { environments: "Where its work runs", teams: "Who works in it", subprojects: "Projects inside this one" },
    acts: "More actions",
    seeEnvironments: "See Environments",
    allReady: "All ready",
    failedOnes: (n, names) => `${n} failed: ${names}`,
    lateOnes: (n, names) => `${n} not ready: ${names}`,
    what: "What it is",
    inside: (parent, active) => `Inside ${parent}, ${active ? "active" : "not active"}`,
    parent: "Inside",
    levels: (n) => `${n} ${n === 1 ? "level" : "levels"} down`,
    yes: "Yes",
    no: "No",
    newGoHere: "New items go here",
    newGoTo: (name) => `New items go to ${name}`,
    created: "Created",
    yamlHint: "The Project, as the CLI takes it.",
    commands: {
      title: "Commands",
      see: { title: "See it", line: "The portal shows the same as this command.", comment: "The Project, as YAML" },
      environments: { title: "List its Environments", line: "What the Environments tab shows.", comment: "The Environments that serve the Project" },
      teams: { title: "List its Teams", line: "What the Teams tab shows.", comment: "The Teams of the Project" },
    },
    collapseAll: "Collapse all",
    expandAll: "Expand all",
    expandOne: (name) => `Expand ${name}`,
    collapseOne: (name) => `Collapse ${name}`,
    noMatch: (typed) => `Nothing matches “${typed}”`,
    none: {
      projects: () => "No Project yet.",
      environments: (name) => `No Environment names ${name}.`,
      teams: (name) => `${name} has no team of its own.`,
      subprojects: (name) => `${name} has no sub-project.`,
    },
    sortBy: "Sort by",
    sortChip: (field) => `Sort: ${field}`,
    sortLabel: (field, dir) => `Sort: ${field}, ${dir}`,
    fields: { name: "Name", subs: "Sub-projects", envs: "Environments", teams: "Teams" },
    dirs: { asc: "ascending", desc: "descending" },
    dirNames: { asc: "Ascending", desc: "Descending" },
    subCount: (n) => `${n} ${n === 1 ? "sub-project" : "sub-projects"}`,
    envCount: (n) => `${n} ${n === 1 ? "Environment" : "Environments"}`,
    teamCount: (n) => `${n} ${n === 1 ? "team" : "teams"}`,
    memberCount: (n) => `${n} ${n === 1 ? "member" : "members"}`,
    projectCount: (n) => `${n} ${n === 1 ? "Project" : "Projects"}`,
    projectOf: (organization, parent) => `Project of ${organization}${parent ? ` · in ${parent}` : ""}`,
    active: "active",
    // On a desktop (#4695): the table, and a Project's own screen.
    allProjects: "All Projects",
    table: { state: "State", serves: "Serves", expires: "Expires", fields: "Fields", path: "Path", repository: "Repository", command: "Command", notDeleted: "Not deleted", remove: "Delete" },
    removeMany: (n) => `Delete ${n} ${n === 1 ? "Project" : "Projects"}`,
    able: (n, all) => (n ? `${n} of ${all} can be deleted` : all === 1 ? "you may not delete it" : "you may not delete any of them"),
    isActive: "Active",
    failing: (n) => `${n} ${n === 1 ? "Environment" : "Environments"} failed`,
    nested: (n) => `${n} with the ones under them`,
    openEnvTitle: (name) => `${name}: Open in Environments`,
    open: "Open",
    openTitle: (name) => `Open ${name}: its Environments, Teams and Sub-projects`,
    openLine: (name) => `Open ${name} to see its Environments, its Teams and its Sub-projects, each in a tab.`,
    cli: { show: "Show CLI command", title: "CLI command", runs: "The portal runs the same as this command.", shows: "The portal shows the same as this command.", command: "The command", showYaml: "Show YAML", asCode: "{name} as code", view: "What to show", yamlView: "YAML", cliView: "CLI", file: "The file: what Save applies, as the CLI takes it.", yaml: "The YAML", copy: "Copy", copied: "Copied", selected: "Selected", close: "Close" },
    makeActive: "Make active",
    makeActiveTitle: (name) => `Make ${name} the active Project`,
    newEnvironment: "New environment",
    newTeam: "New team",
    newProject: "New Project",
    newSubProject: "New sub-project",
    newEnvironmentFor: (name) => `New environment for ${name}`,
    environments: "Environments",
    teams: "Teams",
    subProjects: "Sub-projects",
    lead: "Lead",
    noLead: "No lead",
    reading: "Reading…",
    membersUnread: "Members not read",
    leadOf: (user) => `Lead ${user}`,
    members: "Members",
    project: "Project",
    teamOf: (path) => `Team of ${path}`,
    openTeamTitle: (name) => `Open ${name} on the Teams screen`,
    noProject: "no Project",
    // An Environment on this tab (#3586): when it ends, or ended, in its row and, with a capital, in its summary's line.
    expiresIn: (left) => `expires in ${left}`,
    expiresUnknown: "expires —",
    neverExpires: "never expires",
    ended: "ended",
    endedAgo: (since) => `ended ${since} ago`,
    endedNow: "ended just now",
    spans: { d: ["day", "days"], h: ["hour", "hours"], m: ["minute", "minutes"] },
    servesTitle: (what) => `Serves · ${what}`,
    servedTitle: (what) => `Served · ${what}`,
    rootProject: "root Project",
    showAll: (n) => `Show all ${n}`,
    showFewer: "Show fewer",
    servesRule: "Only the Projects it names: a sub-project is served only when it is named too.",
    servesNothing: "It names no Project, so no Workload may deploy here once the reach check is on.",
    envRest: "Its health and its workloads are on the Environments screen.",
    envRan: "What it ran is on the Environments screen.",
    status: "Status",
    statuses: { live: "Live", expired: "Expired" },
    noneLive: "No live Environment here: the expired ones are behind Expired.",
    noneExpired: "No expired Environment here.",
    envOnScreen: "Open in Environments",
    // An Environment's state on its chip (#3515), by state.js's envStateOf; another phase is shown as the API writes it.
    states: { ready: "Ready", expired: "Expired", deleting: "Deleting", pending: "Pending", provisioning: "Provisioning", progressing: "Progressing", failed: "Failed" },
    projectGone: (id) => `No Project ${id} here: it was deleted, or the Organization does not hold it`,
    unreachable: "The API could not be reached: check the connection and try again.",
    late: "The API did not answer in time: try again.",
  },
  "pt-BR": {
    projects: "Projetos",
    list: "A lista",
    item: "O item escolhido",
    widen: "Esconder a lista",
    narrow: "Mostrar a lista",
    back: "Voltar",
    tabProjects: "Projetos",
    tabs: { overview: "Visão geral", environments: "Environments", teams: "Times", subprojects: "Subprojetos", details: "Detalhes" },
    tabLines: { environments: "Onde o trabalho dele roda", teams: "Quem trabalha nele", subprojects: "Os Projetos dentro deste" },
    acts: "Mais ações",
    seeEnvironments: "Ver os Environments",
    allReady: "Todos prontos",
    failedOnes: (n, names) => `${n} ${n === 1 ? "falhou" : "falharam"}: ${names}`,
    lateOnes: (n, names) => `${n} ${n === 1 ? "ainda não está pronto" : "ainda não estão prontos"}: ${names}`,
    what: "O que é",
    inside: (parent, active) => `Dentro de ${parent}, ${active ? "ativo" : "não ativo"}`,
    parent: "Dentro de",
    levels: (n) => `${n} ${n === 1 ? "nível" : "níveis"} abaixo`,
    yes: "Sim",
    no: "Não",
    newGoHere: "O que for criado vai para ele",
    newGoTo: (name) => `O que for criado vai para ${name}`,
    created: "Criado",
    yamlHint: "O Projeto, como a CLI o recebe.",
    commands: {
      title: "Comandos",
      see: { title: "Ver o Projeto", line: "O portal mostra o mesmo que este comando.", comment: "O Projeto, em YAML" },
      environments: { title: "Listar os Environments", line: "O que a aba Environments mostra.", comment: "Os Environments que servem o Projeto" },
      teams: { title: "Listar os times", line: "O que a aba Times mostra.", comment: "Os times do Projeto" },
    },
    collapseAll: "Recolher tudo",
    expandAll: "Expandir tudo",
    expandOne: (name) => `Expandir ${name}`,
    collapseOne: (name) => `Recolher ${name}`,
    noMatch: (typed) => `Nada corresponde a “${typed}”`,
    none: {
      projects: () => "Nenhum Projeto ainda.",
      environments: (name) => `Nenhum Environment nomeia ${name}.`,
      teams: (name) => `${name} não tem time próprio.`,
      subprojects: (name) => `${name} não tem subprojeto.`,
    },
    sortBy: "Ordenar por",
    sortChip: (field) => `Ordem: ${field}`,
    sortLabel: (field, dir) => `Ordem: ${field}, ${dir}`,
    fields: { name: "Nome", subs: "Subprojetos", envs: "Environments", teams: "Times" },
    dirs: { asc: "crescente", desc: "decrescente" },
    dirNames: { asc: "Crescente", desc: "Decrescente" },
    subCount: (n) => `${n} ${n === 1 ? "subprojeto" : "subprojetos"}`,
    envCount: (n) => `${n} ${n === 1 ? "Environment" : "Environments"}`,
    teamCount: (n) => `${n} ${n === 1 ? "time" : "times"}`,
    memberCount: (n) => `${n} ${n === 1 ? "membro" : "membros"}`,
    projectCount: (n) => `${n} ${n === 1 ? "Projeto" : "Projetos"}`,
    projectOf: (organization, parent) => `Projeto de ${organization}${parent ? ` · em ${parent}` : ""}`,
    active: "ativo",
    allProjects: "Todos os Projetos",
    table: { state: "Estado", serves: "Serve", expires: "Expira", fields: "Campos", path: "Caminho", repository: "Repositório", command: "Comando", notDeleted: "Não apagado", remove: "Apagar" },
    removeMany: (n) => `Apagar ${n} ${n === 1 ? "Projeto" : "Projetos"}`,
    able: (n, all) => (n ? `${n} de ${all} ${n === 1 ? "pode ser apagado" : "podem ser apagados"}` : all === 1 ? "você não pode apagá-lo" : "você não pode apagar nenhum deles"),
    isActive: "Ativo",
    failing: (n) => `${n} ${n === 1 ? "Environment falhou" : "Environments falharam"}`,
    nested: (n) => `${n} com os que estão abaixo`,
    openEnvTitle: (name) => `${name}: Abrir em Environments`,
    open: "Abrir",
    openTitle: (name) => `Abrir ${name}: os Environments, os Times e os Subprojetos dele`,
    openLine: (name) => `Abra ${name} para ver os Environments, os Times e os Subprojetos dele, cada um numa aba.`,
    cli: { show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal faz o mesmo que este comando.", shows: "O portal mostra o mesmo que este comando.", command: "O comando", showYaml: "Mostrar o YAML", asCode: "{name} como código", view: "O que mostrar", yamlView: "YAML", cliView: "CLI", file: "O arquivo: o que Salvar aplica, como a CLI o recebe.", yaml: "O YAML", copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar" },
    makeActive: "Tornar ativo",
    makeActiveTitle: (name) => `Tornar ${name} o Projeto ativo`,
    newEnvironment: "Novo environment",
    newTeam: "Novo time",
    newProject: "Novo Projeto",
    newSubProject: "Novo subprojeto",
    newEnvironmentFor: (name) => `Novo environment para ${name}`,
    environments: "Environments",
    teams: "Times",
    subProjects: "Subprojetos",
    lead: "Líder",
    noLead: "Sem líder",
    reading: "Lendo…",
    membersUnread: "Membros: não foi possível ler",
    leadOf: (user) => `Líder ${user}`,
    members: "Membros",
    project: "Projeto",
    teamOf: (path) => `Time de ${path}`,
    openTeamTitle: (name) => `Abrir ${name} na tela Times`,
    noProject: "nenhum Projeto",
    expiresIn: (left) => `expira em ${left}`,
    expiresUnknown: "expira —",
    neverExpires: "nunca expira",
    ended: "terminou",
    endedAgo: (since) => `terminou há ${since}`,
    endedNow: "terminou agora",
    spans: { d: ["dia", "dias"], h: ["hora", "horas"], m: ["minuto", "minutos"] },
    servesTitle: (what) => `Serve · ${what}`,
    servedTitle: (what) => `Serviu · ${what}`,
    rootProject: "Projeto raiz",
    showAll: (n) => `Mostrar todos os ${n}`,
    showFewer: "Mostrar menos",
    servesRule: "Só os Projetos que ele nomeia: um subprojeto só é servido quando também é nomeado.",
    servesNothing: "Ele não nomeia nenhum Projeto: nenhum Workload poderá ser implantado aqui quando a checagem de alcance estiver ligada.",
    envRest: "A saúde e os workloads dele estão na tela Environments.",
    envRan: "O que ele rodou está na tela Environments.",
    status: "Estado",
    statuses: { live: "Ativos", expired: "Expirados" },
    noneLive: "Nenhum Environment ativo aqui: os expirados estão em Expirados.",
    noneExpired: "Nenhum Environment expirado aqui.",
    envOnScreen: "Abrir em Environments",
    states: { ready: "Pronto", expired: "Expirado", deleting: "Apagando", pending: "Pendente", provisioning: "Provisionando", progressing: "Em andamento", failed: "Falhou" },
    projectGone: (id) => `Nenhum Projeto ${id} aqui: foi apagado, ou a Organization não o tem`,
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// ---- Routes: #/projects (the list) and #/projects/projects/<project>[?tab=<tab>] (an opened Project, on its Overview unless a tab is
// given). A route is { project, tab }: the opened Project's id, or null, and the tab asked for, "" for the first. What the query says that
// the screen does not know opens the first tab, which the address is then put right for.

const decoded = (parts) => parts.map((part) => {
  try {
    return decodeURIComponent(part);
  } catch {
    return null;
  }
});
const tabIn = (tab) => (Object.hasOwn(FORMER, tab) ? FORMER[tab] : tab);

export function routeOf(hash) {
  const [path, query = ""] = String(hash || "").split("?");
  const parts = path.replace(/^#\/?/, "").split("/");
  if (parts[0] !== "projects") {
    return null;
  }
  const ids = decoded(parts.slice(1));
  if (ids.includes(null)) {
    return null;
  }
  if (ids.length === 0 || (ids.length === 1 && ids[0] === "")) {
    return { project: null, tab: "" };
  }
  const [place, project, tab = ""] = ids;
  if (place === "open") {
    const known = tab === "" || (tab !== OVERVIEW && tab !== DETAILS && OPEN_TABS.includes(tabIn(tab)));
    return project && ID.test(project) && known && ids.length <= 4 && !(ids.length > 2 && ids.at(-1) === "") ? { project, tab: tabIn(tab) } : null;
  }
  if (place !== "projects" || ids.length > 2 || (ids.length === 2 && !ID.test(project))) {
    return null;
  }
  const asked = /^[a-z-]+$/.exec(new URLSearchParams(query).get("tab") || "");
  return { project: project || null, tab: project && asked ? tabIn(asked[0]) : "" };
}

export function hashOf({ project = null, tab = "" } = {}) {
  const shown = tabIn(tab || "");
  return project ? `#/projects/projects/${encodeURIComponent(project)}${OPEN_TABS.includes(shown) && shown !== OVERVIEW ? `?tab=${shown}` : ""}` : "#/projects";
}

// ---- What the screen shows, from the lists the API answers.

const idOf = (item) => String((item && item.metadata && item.metadata.name) || "");
const byName = (a, b) => a.name.localeCompare(b.name, "en") || a.id.localeCompare(b.id);
const sameKind = (ref, kind) => Boolean(ref) && typeof ref.kind === "string" && ref.kind.toLowerCase() === kind;

// The tree the top bar's context reaches: the active Project and every Project under it, the active one at the top
// (parent null); with none, or one the tree no longer lists, the whole Organization (organizations.js treeOf).
export function scopeOf(tree, active) {
  if (!active || !tree.some((node) => node.id === active)) {
    return tree;
  }
  const kept = new Set([active]);
  for (let grew = true; grew;) {
    grew = false;
    for (const node of tree) {
      if (!kept.has(node.id) && kept.has(node.parent)) {
        kept.add(node.id);
        grew = true;
      }
    }
  }
  return tree.filter((node) => kept.has(node.id)).map((node) => (node.id === active ? { ...node, parent: null } : node));
}

// Every Project's path of NAMEs, by its id, its own name last.
export function pathsOf(tree) {
  const byId = new Map(tree.map((node) => [node.id, node]));
  const paths = new Map();
  const walk = (node) => {
    if (!paths.has(node.id)) {
      const parent = byId.get(node.parent);
      paths.set(node.id, [...(parent ? walk(parent) : []), node.name]);
    }
    return paths.get(node.id);
  };
  tree.forEach(walk);
  return paths;
}

// The tree in one line of the table (#4695): what stands quiet before a Project's name, its parents, the two nearest at most (three levels with the
// name), "…" in the place of the ones over them.
const LEVELS_MOST = 3;
export function leadOfPath(path) {
  const parents = path.slice(0, -1);
  const near = parents.slice(-(LEVELS_MOST - 1));
  return near.length ? `${[...(near.length < parents.length ? ["…"] : []), ...near].join(" / ")} / ` : "";
}

// What the name's column sorts by: a tab comes before anything a NAME holds, so a Project is always followed by the ones under it.
export const treeOrder = (path) => path.join("\t");

// A Project's children, by name.
export function childrenOf(tree, id) {
  return tree.filter((node) => node.parent === id).sort(byName);
}

// A Project's own teams (whose owner is it), by name.
export function teamsOfProject(items, project) {
  return teamsOf(items, "Project", project).sort(byName);
}

// The Environments that name a Project (ADR 0041: spec.serves, else a Project owner; no inheritance), never a rejected
// one, by name: { name, phase, state (state.js's envStateOf), nereid, serves (the Projects' ids), expiresAt }.
export function envRowsOf(items, project) {
  return (Array.isArray(items) ? items : [])
    .filter((item) => idOf(item) && ((item.status || {}).phase !== "Rejected") && servedBy(item).includes(project))
    .map(envRowOf)
    .sort((a, b) => a.name.localeCompare(b.name, "en"));
}

// One Environment's row (envRowsOf's), also an opened Organization's (#3327, organizations.js).
export function envRowOf(item) {
  const status = item.status || {};
  return {
    name: idOf(item), phase: String(status.phase || "Pending"), state: envStateOf(item), nereid: String(status.nereid || ""),
    serves: servedBy(item), expiresAt: typeof status.expiresAt === "string" ? status.expiresAt : "",
  };
}

// What an Environment serves, in its row (#3586): a Project's NAME and how many more; first, the Project whose tab lists it,
// else the first one the person's tree holds. With none it holds, how many: never an id.
export function servesLine(env, tree, words, first = null) {
  const known = [first, ...env.serves].find((id) => id && env.serves.includes(id) && pathOf(tree, id).length);
  if (!known) {
    return env.serves.length ? words.projectCount(env.serves.length) : words.noProject;
  }
  return `project/${pathOf(tree, known).pop()}${env.serves.length > 1 ? ` +${env.serves.length - 1}` : ""}`;
}

// Whether the filter's text (lowercase) finds an Environment, by what its row says (#3586): its name, the NAME of every
// Project it serves and its chip's word.
export function envMatches(env, typed, tree, words) {
  const said = [env.name, ...env.serves.map((id) => pathOf(tree, id).pop() || ""), words.states[env.state] || env.phase];
  return said.some((each) => each.toLowerCase().includes(typed));
}

// When an Environment expires, or how long ago it ended (#3586), by environments.js's remaining and ago. No time
// is never; one that does not parse is unknown.
export function expiryLine(env, words, now = Date.now()) {
  if (env.state !== "expired") {
    const left = remaining(env.expiresAt, now);
    return left !== null ? words.expiresIn(left) : env.expiresAt ? words.expiresUnknown : words.neverExpires;
  }
  const [, n, unit] = /^(\d+)([dhm])$/.exec(ago(env.expiresAt, now) || "") || [];
  if (n === undefined) {
    return words.ended;
  }
  return n === "0" ? words.endedNow : words.endedAgo(`${n} ${words.spans[unit][n === "1" ? 0 : 1]}`);
}

// The Live and Expired chips over the Environments of a Project's or an Organization's tab (#3586): made once at the end of
// chips, which the tree's own share. The status shown is kept per view. An Environment the address names sets it once, when
// it is opened, so a link to an expired one, and Back to it, find it in the list; one that ends while it is open stays
// open, and the chip stays the person's. view null hides them; pick() follows a tap.
export function envStatus(doc, chips, pick) {
  const kept = new Map();
  let at = null;
  // set: the view and the item whose opening set the chip; open: the Environment drawn, { view, id }.
  let set = null;
  let open = null;
  const buttons = ["live", "expired"].map((status) => {
    const button = doc.createElement("button");
    button.type = "button";
    button.className = "nk-chip";
    button.dataset.status = status;
    const count = doc.createElement("span");
    count.className = "nk-chip-count";
    button.append(doc.createElement("span"), count);
    button.addEventListener("click", () => {
      kept.set(at, status);
      open = null;
      pick();
    });
    return button;
  });
  chips.append(...buttons);
  const of = (envs, status) => envs.filter((env) => isLive(env.state) === (status === "live"));
  const shown = (view, envs, item) => {
    const named = item ? envs.find((env) => env.name === item) : null;
    const key = `${view}/${item}`;
    if (!item) {
      set = null;
    } else if (named && set !== key) {
      set = key;
      kept.set(view, isLive(named.state) ? "live" : "expired");
    }
    const status = kept.get(view) || "live";
    return { status, envs: of(envs, status) };
  };
  return {
    // The rows of the status shown that match(env) finds, { id, env }, and last, hidden, the Environment that is open when
    // it is no longer one of them.
    rows(view, envs, item, match) {
      const { envs: listed } = shown(view, envs, item);
      const id = item || (open && open.view === view ? open.id : null);
      const left = envs.find((env) => env.name === id && !listed.includes(env));
      return [...listed.map((env) => ({ id: env.name, env })), ...(left ? [{ id, env: left, hidden: true }] : [])].filter((each) => match(each.env));
    },
    // The Environment drawn beside the list or alone, or null: what rows() keeps.
    opened(view, id) {
      open = id ? { view, id } : null;
    },
    // What an empty list says, or "" when there is no Environment at all.
    // Puts a status's list on the screen at the next draw.
    show: (view, status) => kept.set(view, status),
    none: (view, envs, item, words) => (shown(view, envs, item).status === "expired" ? words.noneExpired : envs.length ? words.noneLive : ""),
    draw(view, envs, item, words) {
      at = view;
      const { status } = view === null ? {} : shown(view, envs, item);
      for (const button of buttons) {
        const each = button.dataset.status;
        button.hidden = view === null;
        button.setAttribute("aria-pressed", String(each === status));
        button.firstChild.textContent = words.statuses[each];
        button.lastChild.textContent = String(of(envs, each).length);
      }
    },
  };
}

// An opened Project's tabs: Overview, each list with its count (null when it was not read, which says none) and Details; no Environments
// tab on an instance that serves none. failed: how many of its Environments failed, which their tab says.
export function openTabs({ counts, envsServed, failed = 0 }, words) {
  return OPEN_TABS.filter((id) => id !== ENVS || envsServed).map((id) => ({
    id, label: words.tabs[id], count: Object.hasOwn(counts, id) ? counts[id] : null, alert: id === ENVS && failed ? words.failing(failed) : "",
  }));
}

// What an opened Project says of itself beside its name, from its live Environments, since the API gives a Project no state of its own: that one
// failed, or that every one is ready; null for any other, and with none.
export function stateOfProject(live) {
  return live.some((env) => env.state === "failed") ? "failed" : live.length && live.every((env) => env.state === "ready") ? "ready" : null;
}

// A few names in a line, then how many more.
export const namesLine = (names) => [names.slice(0, NAMES_MOST).join(", "), ...(names.length > NAMES_MOST ? [`+${names.length - NAMES_MOST}`] : [])].join(" ");

// The CLI's command of each view: the nearest existing command where the CLI lacks a flag (#3289): `nereus project
// list` has no --parent. path is what names the Project (commandPathOf, #3693); each value goes through shellWord.
export function commandOf(action, { path = "", name = "" } = {}) {
  const commands = {
    project: `nereus project get ${shellWord(path)}`,
    delete: `nereus project delete ${shellWord(path)}`,
    "sub-projects": "nereus project list",
    environment: `nereus environment get ${shellWord(name)}`,
    environments: `nereus environment list --project ${shellWord(path)}`,
    team: `nereus teams get ${shellWord(name)}`,
    teams: `nereus teams list --project ${shellWord(path)}`,
  };
  return Object.hasOwn(commands, action) ? commands[action] : "";
}

// What is made in the tab of an opened Project, by the button of its panel or the shell's + on a phone: New environment on an instance that
// serves them; New team (#3417) and New sub-project (#3434) for who may create one there. Null on a tab that makes nothing.
export function givenIn(tab, { environments = false, team = false, subProject = false }, words) {
  const made = {
    [ENVS]: environments && { id: "environment", label: words.newEnvironment, icon: "add" },
    [TEAMS_TAB]: team && { id: "team", label: words.newTeam, icon: "add" },
    [SUBS]: subProject && { id: "sub-project", label: words.newSubProject, icon: "add" },
  };
  return (Object.hasOwn(made, tab) && made[tab]) || null;
}

// The view's settings kept on the device, shared with the Organizations' Projects tab (#3259): the tree's order, and
// whether the last tree had the chevrons' column, for the placeholder of the next (#4011).
export const KEPT = { sort: "nereus.organizations.sort", folds: "nereus.organizations.folds" };

// What a Project offers besides Open, on its item and on its row's swipe alike (#3430): Make active when it is not the
// active one, New environment where the instance serves Environments, Edit (mayEdit(id), #3723) and Delete (mayDelete(id),
// #3722) for who may.
export function projectOffers(id, { active, activate, newEnvironment, envsServed, mayEdit, mayDelete }) {
  return { edit: Boolean(mayEdit && mayEdit(id)), activate: Boolean(activate) && id !== active, newEnvironment: Boolean(newEnvironment && envsServed), remove: Boolean(mayDelete && mayDelete(id)) };
}

// The rows and items an opened Project and an opened Organization (#3327, organizations.js) draw alike: a row of a list,
// a Project's, an Environment's and a team's item. nodes: the item's tile, itemName, itemTags, line, act (the item header's, #3514), facts and
// main. at() answers what they read now: tree, org (its id), orgName, counts (countsOf's), active (the active Project's id), envsServed,
// activate and newEnvironment (whether each is offered), mayEdit(id), mayDelete(id), members(team) and read(team) (a team's members, its read).
export function itemsOf(deps, nodes, at) {
  const { doc, kit } = deps;
  const { tile, itemName, itemTags, line, act, facts, main } = nodes;
  const h = (tag, className, text) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined && text !== null) {
      node.textContent = text;
    }
    return node;
  };
  const iconButton = (id, icon) => {
    const button = h("button", "nk-icon-action");
    button.type = "button";
    if (id) {
      button.id = id;
    }
    button.append(deps.icon(icon));
    return button;
  };
  // meta, its line: a text, or the pieces of one (table-filter.js).
  const rowButton = (id, kind, tileNode, name, meta, current, extra = null) => {
    const row = h("button", "nk-pane-row");
    row.type = "button";
    row.dataset.kind = kind;
    row.dataset.id = id;
    if (current) {
      row.setAttribute("aria-current", "true");
    }
    const rowTile = h("span", "nk-pane-row-tile");
    rowTile.append(tileNode);
    const nameNode = h("span", "nk-pane-row-name", name);
    if (extra) {
      nameNode.append(extra);
    }
    const metaNode = writeLine(h("span", "nk-pane-row-meta"), typeof meta === "string" ? [[null, meta]] : meta);
    metaNode.title = metaNode.textContent;
    row.append(rowTile, nameNode, metaNode);
    return row;
  };
  // An Environment's row (a Project's tab, an Organization's): its phase is the NDS state chip at the row's end (#3515),
  // never a word of its line.
  // Its state as the Environments screen says it (state.js's envStateOf), in the screen's words.
  const envChip = (env) => stateChip(doc, env.state, textOf(deps.lang()).states[env.state] || env.phase);
  // Its line says what it serves and when it expires (#3586).
  const envRow = (id, env, current) => {
    const words = textOf(deps.lang());
    const row = rowButton(id, "environment", deps.icon("cloud"), env.name, dotted([["serves", servesLine(env, at().tree, words)], ["expires", expiryLine(env, words)]]), current);
    row.querySelector(".nk-pane-row-meta").before(envChip(env));
    return row;
  };
  const letters = (name) => h("span", "", lettersOf(name));
  const activeTag = (words) => h("span", "projects-active", words.active);
  const fact = (label, value) => {
    const box = h("div");
    box.append(h("dt", "", label), h("dd", "", value));
    return box;
  };
  const filled = (text, role, glyph) => {
    const button = h("button", "nk-button", text);
    button.type = "button";
    button.dataset.variant = "filled";
    button.dataset.role = role;
    if (glyph) {
      button.dataset.icon = glyph;
    }
    return button;
  };
  const outlined = (text, role, glyph) => {
    const button = h("button", "nk-button", text);
    button.type = "button";
    button.dataset.role = role;
    if (glyph) {
      button.dataset.icon = glyph;
    }
    return button;
  };

  // A Project's line in a list: its sub-projects (when it has any), its Environments (once read) and its teams.
  const projectMeta = (words, numbers) => dotted([
    ...(numbers.subs ? [["subs", words.subCount(numbers.subs)]] : []),
    ...(numbers.envs === null ? [] : [["envs", words.envCount(numbers.envs)]]),
    ["teams", words.teamCount(numbers.teams)],
  ]);

  // The Projects' rows swiped (#3430, the NDS's list row): Edit, New environment, Make active and Delete, as the item offers
  // them. Called once per draw, since at() counts the whole tree, it answers what wraps each row; act(role, project, from)
  // runs the item's roles "edit", "new-env", "activate" and "delete".
  const projectSwipes = (act) => {
    const words = textOf(deps.lang());
    const now = at();
    return (row, id) => {
      const offers = projectOffers(id, now);
      return swipeRow(doc, row, [
        ...(offers.edit ? [{ id: "edit", label: editTextOf(deps.lang()).edit, icon: "edit" }] : []),
        ...(offers.newEnvironment ? [{ id: "new-env", label: words.newEnvironment, icon: "add" }] : []),
        ...(offers.activate ? [{ id: "activate", label: words.makeActive, icon: "star" }] : []),
        ...(offers.remove ? [{ id: "delete", label: deleteTextOf(deps.lang()).remove, icon: "delete", danger: true }] : []),
      ], (picked, from, back) => act(picked, id, back));
    };
  };

  function projectItem(project, words) {
    const now = at();
    const { tree, org, orgName, counts, active } = now;
    const numbers = counts.get(project.id);
    const isActive = project.id === active;
    const offers = projectOffers(project.id, now);
    tile.replaceChildren(lettersOf(project.name));
    itemName.textContent = project.name;
    itemTags.replaceChildren(...(isActive ? [activeTag(words)] : []));
    line.textContent = words.projectOf(orgName, pathOf(tree, project.id).slice(0, -1).join(" › "));
    // Open first, filled; Make active only when it is not the active one; New environment for it.
    const open = filled(words.open, "open", "arrow-forward");
    open.dataset.project = project.id;
    open.title = words.openTitle(project.name);
    const parts = [];
    if (offers.activate) {
      const activate = outlined(words.makeActive, "activate", "star");
      activate.dataset.project = project.id;
      activate.title = words.makeActiveTitle(project.name);
      parts.push(activate);
    }
    if (offers.newEnvironment) {
      const made = outlined(words.newEnvironment, "new-env", "add");
      made.dataset.project = project.id;
      made.setAttribute("aria-label", words.newEnvironmentFor(project.name));
      made.title = words.newEnvironmentFor(project.name);
      parts.push(made);
    }
    // The last of the item's own before Delete: a short bar sends its actions to More from the left (#3723).
    if (offers.edit) {
      const texts = editTextOf(deps.lang());
      const edit = outlined(texts.edit, "edit", "edit");
      edit.dataset.project = project.id;
      edit.setAttribute("aria-label", texts.editOf(project.name));
      edit.title = texts.editOf(project.name);
      parts.push(edit);
    }
    if (offers.remove) {
      const texts = deleteTextOf(deps.lang());
      const remove = outlined(texts.remove, "delete", "delete");
      remove.dataset.project = project.id;
      remove.dataset.tone = "error";
      remove.setAttribute("aria-label", texts.removeOf(project.name));
      remove.title = texts.removeOf(project.name);
      parts.push(remove);
    }
    act({ item: project.id, primary: [open], secondary: parts, command: kit.commandButton(doc, commandOf("project", { path: commandPathOf(tree, project.id, { id: org, name: orgName }) }), { compact: true, words: words.cli }) });
    facts.replaceChildren(
      ...(now.envsServed ? [fact(words.environments, numbers.envs === null ? "—" : String(numbers.envs))] : []),
      fact(words.teams, String(numbers.teams)),
      fact(words.subProjects, String(numbers.subs)),
    );
    main.replaceChildren(h("p", "muted projects-rule", words.openLine(project.name)));
  }

  // The Environments whose Serves card shows every Project, not the first ones (servesView's fold).
  const servesOpen = new Set();

  // The Projects an Environment serves, read-only: the change is the Environments screen's.
  function servesCard(env, words) {
    const { tree, active } = at();
    const past = !isLive(env.state);
    const items = tree.map((node) => ({ metadata: { name: node.id }, spec: { name: node.name, ...(node.parent ? { parent: { kind: "Project", id: node.parent } } : {}) } }));
    const view = servesView(env.serves, items, { open: servesOpen.has(env.name) });
    const card = h("section", "nk-card projects-serves");
    const what = view.count ? words.projectCount(view.count) : words.noProject;
    card.append(h("h3", "nk-card-title", past ? words.servedTitle(what) : words.servesTitle(what)));
    const listed = h("ul", "nk-list");
    for (const each of view.groups.flatMap((group) => group.rows)) {
      const item = h("li");
      const row = h("div", "nk-row");
      const text = h("span", "nk-row-text");
      text.append(h("span", "nk-row-title", each.name));
      const where = each.parents.length ? each.parents.join(" › ") : each.root ? words.rootProject : "";
      if (where) {
        text.append(h("span", "nk-row-line", where));
      }
      row.append(h("span", "nk-row-icon projects-letters", lettersOf(each.name)), text, ...(each.id === active ? [activeTag(words)] : []));
      item.append(row);
      listed.append(item);
    }
    if (view.count) {
      card.append(listed);
    }
    if (view.fold) {
      const more = h("button", "nk-fold", view.fold.open ? words.showFewer : words.showAll(view.fold.count));
      more.type = "button";
      more.dataset.role = "serves-all";
      more.setAttribute("aria-expanded", String(view.fold.open));
      more.addEventListener("click", () => {
        if (!servesOpen.delete(env.name)) {
          servesOpen.add(env.name);
        }
        const drawn = servesCard(env, textOf(deps.lang()));
        card.replaceWith(drawn);
        drawn.querySelector('[data-role="serves-all"]').focus({ preventScroll: true });
      });
      card.append(more);
    }
    if (!past) {
      card.append(h("p", "muted projects-rule projects-serves-rule", view.count ? words.servesRule : words.servesNothing));
    }
    return card;
  }

  // A summary (#3586, the mockup's envSummary): the state once, as the chip; when it expires, with its Nereid; what it
  // serves. The whole of it is the Environments screen's: the way there is the header's action.
  function environmentItem(env, words) {
    tile.replaceChildren(deps.icon("cloud"));
    itemName.textContent = env.name;
    itemTags.replaceChildren(envChip(env));
    const when = expiryLine(env, words);
    line.textContent = [when.charAt(0).toUpperCase() + when.slice(1), env.nereid].filter(Boolean).join(" · ");
    const shown = filled(words.envOnScreen, "env-screen", "arrow-forward");
    shown.dataset.env = env.name;
    act({ item: env.name, primary: [shown], command: kit.commandButton(doc, commandOf("environment", { name: env.name }), { compact: true, words: words.cli }) });
    facts.replaceChildren();
    main.replaceChildren(servesCard(env, words), h("p", "muted projects-rule projects-env-rest", isLive(env.state) ? words.envRest : words.envRan));
  }

  function teamItem(team, words) {
    const { tree, orgName, members: membersOfTeam, read: readOf } = at();
    const members = membersOfTeam(team);
    const read = readOf(team);
    const lead = leadOf(members);
    tile.replaceChildren(deps.icon("groups"));
    itemName.textContent = team.name;
    itemTags.replaceChildren();
    // A team of the Organization itself (an opened Organization's, #3327) is the Organization's.
    const where = nodePathOf(team.owner, tree, orgName);
    line.textContent = words.teamOf(where);
    const open = filled(words.open, "open-team", "arrow-forward");
    open.dataset.team = team.id;
    open.title = words.openTeamTitle(team.name);
    act({ item: team.id, primary: [open], command: kit.commandButton(doc, commandOf("team", { name: team.id }), { compact: true, words: words.cli }) });
    facts.replaceChildren(fact(words.lead, lead || words.noLead), fact(words.members, String(members.length)), fact(words.project, where));
    const parts = [];
    if (read && !read.ok) {
      const notice = h("p", "nk-notice", read.message);
      notice.dataset.tone = "error";
      notice.setAttribute("role", "alert");
      parts.push(notice);
    }
    main.replaceChildren(...parts);
  }

  return { rowButton, envRow, letters, activeTag, fact, filled, outlined, projectMeta, projectSwipes, projectItem, environmentItem, teamItem };
}

// Draws the section and answers { open(route), redraw(), rescope(), declared(), act(id), openFrom(id, from, tab),
// back() }. deps: doc, section, split (split.js), kit (actions.js: menu, terminal, snack), icon(name), lang(), fetcher, token(), me() (GET
// /v1/me's answer now), current() (the bar's current Organization: its id or null), project() (the active Project's id or
// null), activate(id) (makes a Project the active one), anchor() (the shell's FAB), arrow() and bars() (the shell's back arrow, and what it
// draws of the opened Project), changed() (the shell draws its path and FAB again), focusBack() (the focus to the shell's back
// arrow), kept ({ get(key), set(key, value or null) }), newEnvironment(project, anchor) (the Environments' New environment, the Project
// chosen; a promise of whether one was made), openTeam(id, from) and openEnvironment(name, from) (those screens' Open, the back arrow
// returning to the hash from) and trail (back.js's stack).
export function projectsScreen(deps) {
  const { doc, section, split, kit } = deps;
  const kept = deps.kept || { get: () => null, set: () => {} };
  const h = (tag, className, text) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined && text !== null) {
      node.textContent = text;
    }
    return node;
  };
  const t = () => textOf(deps.lang());
  // can-i by question (#3417, #3434): { value, pending, gen }.
  const rights = new Map();
  const fresh = () => ({ items: [], tree: null, teams: null, envs: null, envsServed: false, envsRefusal: null, refusals: {}, reads: new Map(), hadReads: new Map(), missed: [] });
  const state = {
    route: { project: null, tab: "" }, org: null, project: null, data: fresh(), loaded: false, gen: 0,
    // opening: what a name opened from here ({ hash, id }), which takes the focus when Back returns to that hash (#3513); focusItem: that
    // name, to focus on the next draw; fresh: the sub-project just made in the opened one; loading: the Organization a read in flight is for.
    focusBack: false, opening: null, focusItem: null, fresh: null, loading: null,
    // live: what the shell's refresh line says (#3510, refresh.js).
    live: { on: false, updated: null, reading: false, failed: false },
    ui: { folded: new Set(), sort: sortOf(kept.get(KEPT.sort)) },
  };
  // The opened Project, as the tree has it.
  let pick = null;

  // ---- The frame, drawn once.
  const frameNode = h("div", "nk-split");
  frameNode.id = "projects-split";
  frameNode.dataset.pane = "list";
  const list = h("section", "nk-pane-list");
  list.id = "projects-list";
  const head = h("div", "nk-pane-head");
  const listNotice = h("p", "nk-notice");
  listNotice.id = "projects-list-notice";
  listNotice.dataset.tone = "error";
  listNotice.setAttribute("role", "alert");
  const chips = h("div", "nk-chips");
  chips.id = "projects-chips";
  chips.setAttribute("role", "group");
  const foldAll = h("button", "nk-chip");
  foldAll.type = "button";
  foldAll.id = "projects-fold-all";
  const sortChip = h("button", "nk-chip projects-sort");
  sortChip.type = "button";
  sortChip.id = "projects-sort";
  sortChip.setAttribute("aria-haspopup", "menu");
  chips.append(foldAll, sortChip);
  const rows = h("div", "nk-pane-rows");
  rows.id = "projects-rows";
  // The table's filter, over the rows of a phone (#4887).
  const over = rowsFilter(doc, { id: "projects-filter", lang: deps.lang, rows, filter: () => treeTable().filter, redraw: () => draw() });
  const filter = over.input;
  head.append(listNotice, over.node, chips);
  list.append(head, rows);

  const one = h("section", "nk-pane-item");
  one.id = "projects-one";
  const tabs = itemTabs(doc, { ids: "projects-item", picked: (id) => tabTo(id) });
  const body = h("div", "nk-item-body");
  body.id = "projects-main";
  body.append(...tabs.nodes);
  one.append(body);
  frameNode.append(list, one);
  section.replaceChildren(frameNode);

  // One pane at every width, its list a table on a desktop (#4695): a name opens the Project at the whole width.
  const frame = split.splitFrame(frameNode, {
    list: "table",
    words: () => ({ widen: t().widen, narrow: t().narrow }),
    onClose: () => deps.trail.back(hashOf()),
    onLayout: () => redraw(),
  });
  split.measure(one, [ROOMY]);

  const go = (hash) => {
    if (doc.defaultView.location.hash === hash) {
      draw();
    } else {
      doc.defaultView.location.hash = hash;
    }
  };
  // A tab of the opened Project takes the address's place: a link to it opens it, and Back leaves the Project, not the tab.
  const tabTo = (id) => {
    state.route = { ...state.route, tab: id };
    if (pick && !section.hidden) {
      doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf(state.route));
      // The + is the open tab's.
      changed();
    }
  };
  // Live or Expired, over the Environments of the opened Project.
  const envChips = h("div", "nk-chips");
  envChips.id = "projects-env-chips";
  envChips.setAttribute("role", "group");
  const statuses = envStatus(doc, envChips, () => draw());
  const seen = (node) => Boolean(node && node.isConnected && node.getClientRects().length);
  // The shell's + is away over a table: the screen itself then.
  const anchor = (fallback) => (fallback && fallback.isConnected ? fallback : [deps.anchor && deps.anchor()].find((each) => each && (!frame.table() || seen(each))) || section);

  // ---- What the screen shows, from the lists read.
  const token = () => deps.token();
  const ask = (sent, wait = READ_FOR) => asked(deps.fetcher, sent, wait);
  const orgName = () => (organizationsOf(deps.me()).find((each) => each.id === state.org) || { name: state.org || "" }).name;
  const tree = () => state.data.tree || [];
  const scoped = () => scopeOf(tree(), state.project);
  const byId = (id) => tree().find((node) => node.id === id) || null;
  const opened = () => (state.route.project ? byId(state.route.project) : null);
  const counts = () => countsOf(tree(), state.data.envs, state.data.teams);
  const scopedCounts = () => countsOf(scoped(), state.data.envs, state.data.teams);
  const teamsHere = () => (pick && state.data.teams ? teamsOfProject(state.data.teams, pick.id) : []);
  const envsHere = () => (pick && state.data.envs ? envRowsOf(state.data.envs, pick.id) : []);
  const kidsHere = () => (pick ? childrenOf(tree(), pick.id) : []);
  // A team's members: while they are read again, the ones read before (#3510).
  const readOf = (team) => state.data.reads.get(team.id) || state.data.hadReads.get(team.id);
  const membersOfTeam = (team) => {
    const read = readOf(team);
    return read && read.ok ? read.members : [];
  };
  // What a list says of a team's lead and members: that they are being read, and nothing of ones that could not be (#4869).
  const leadSaid = (team) => {
    const read = readOf(team);
    return !read ? t().reading : read.ok ? leadOf(read.members) || t().noLead : "";
  };
  const membersKnown = (team) => {
    const read = readOf(team);
    return read && read.ok ? read.members.length : null;
  };
  // The tree's rows as the filter leaves them, each { id, row }.
  function rowsNow() {
    const { keeps, text } = treeTable().filter;
    return treeRows(scoped(), { query: text(), keeps, folded: state.ui.folded, sort: state.ui.sort, counts: scopedCounts() }).map((row) => ({ id: row.id, row }));
  }

  // ---- Reading.
  // An opened Project's teams' members (their lead and count), each read once per load.
  async function readTeams(data, gen) {
    const project = opened();
    if (!project || !data.teams) {
      return;
    }
    const wanted = teamsOfProject(data.teams, project.id).filter((team) => !data.reads.has(team.id));
    for (const team of wanted) {
      data.reads.set(team.id, null);
    }
    await Promise.all(wanted.map(async (team) => {
      const found = await ask(teamRequest(team.id, token()));
      if (gen === state.gen) {
        const before = data.hadReads.get(team.id);
        if (lost(found)) {
          data.missed.push(found);
        }
        data.reads.set(team.id, before && before.ok && lost(found) ? before : found.ok ? { ok: true, members: membersOf(found.body) } : { ok: false, message: messageOf(found, t()) });
      }
    }));
    if (gen === state.gen && wanted.length) {
      await released(doc);
      if (gen === state.gen) {
        redraw();
      }
    }
  }

  // The shell draws its refresh line again, while this screen is the one shown.
  const changed = () => {
    if (deps.changed && !section.hidden) {
      deps.changed();
    }
  };

  // Draws what a read brought, the focus staying on the control it was on (#3510).
  const redraw = () => keepFocus(frameNode, draw);

  // Reads everything the screen shows; the skeleton only on its first read. A read that a newer one overtook is dropped.
  // What a failed read would have brought stays from the read before, and the refresh line says it failed (#3510, NDS RL3
  // and RL5).
  async function load({ skeleton = false } = {}) {
    const gen = ++state.gen;
    const org = state.org;
    state.loading = org;
    if (skeleton) {
      state.data = fresh();
      state.loaded = false;
      state.live = { ...state.live, updated: null, failed: false };
      split.loading(frameNode, true);
      draw();
    }
    const was = { data: state.data, loaded: state.loaded, live: state.live };
    state.live = { ...state.live, reading: true };
    changed();
    try {
      await readLists(gen, org, was);
    } catch (error) {
      // What it read cannot be drawn: the lists as they were and their time, said as a failure, never Updating for good.
      if (gen === state.gen) {
        Object.assign(state, was);
        stopped(was);
      }
      throw error;
    }
  }

  function stopped(was) {
    state.loading = null;
    state.live = { ...was.live, reading: false, failed: true };
    changed();
  }

  async function readLists(gen, org, was) {
    if (deps.fresh) {
      await deps.fresh();
    }
    const [projectsFound, teamsFound, envsFound] = await Promise.all([
      ask(readRequest(PROJECTS, token())),
      ask(readRequest(TEAMS, token())),
      ask(readRequest(ENVIRONMENTS, token())),
    ]);
    await released(doc);
    if (gen !== state.gen) {
      return;
    }
    state.loading = null;
    const old = state.data;
    const data = { ...fresh(), missed: [projectsFound, teamsFound, envsFound].filter(lost), hadReads: new Map([...old.hadReads, ...[...old.reads].filter(([, read]) => read)]) };
    const words = t();
    const stays = (found) => Boolean(old.tree) && lost(found);
    data.tree = projectsFound.ok ? treeOf(projectsFound.body.items, org) : stays(projectsFound) ? old.tree : [];
    // As the API lists them: Edit's sheet starts from one (#3723).
    data.items = projectsFound.ok ? projectsFound.body.items : stays(projectsFound) ? old.items : [];
    data.teams = teamsFound.ok && Array.isArray(teamsFound.body.items) ? teamsFound.body.items : stays(teamsFound) ? old.teams : [];
    // Why a list is empty stays with it: a lost read after a refusal, or after another lost one, is no "none".
    const refusalOf = (found, before) => (found.ok ? null : stays(found) ? before : messageOf(found, words));
    data.refusals = { projects: refusalOf(projectsFound, old.refusals.projects), teams: refusalOf(teamsFound, old.refusals.teams) };
    // The Environments: an instance that serves no environment Reef (404, ReefMissing) shows none; any other failure says
    // so on the Environments tab, never as none.
    const missing = envsFound.status === 404 || Boolean(envsFound.body && envsFound.body.error && envsFound.body.error.code === "ReefMissing");
    data.envs = envsFound.ok && Array.isArray(envsFound.body.items) ? envsFound.body.items : null;
    data.envsServed = Boolean(data.envs) || !missing;
    data.envsRefusal = data.envs || missing ? null : messageOf(envsFound, words);
    if (!missing && stays(envsFound)) {
      data.envs = old.envs;
      data.envsServed = old.envsServed;
      data.envsRefusal = old.envsRefusal;
    }
    state.data = data;
    state.loaded = true;
    if (!settled()) {
      redraw();
    }
    split.loading(frameNode, false);
    // The line says it is done once the opened Project's teams are read too.
    readTeams(data, gen).then(() => {
      if (gen === state.gen) {
        const failed = data.missed.some((found) => found.status === 401) ? "ended" : data.missed.length > 0;
        state.live = { ...state.live, reading: false, failed, updated: failed ? state.live.updated : Date.now() };
        changed();
      }
    }).catch((error) => {
      if (gen === state.gen) {
        stopped(was);
      }
      throw error;
    });
  }

  // A Project opened that the tree does not hold (deleted, or a link from elsewhere): the list, said in a snack.
  function settled() {
    // While its delete is on the screen, that says itself what became of it.
    if (!state.route.project || !state.loaded || opened() || deleter.asking()) {
      return false;
    }
    const gone = state.route.project;
    state.route = routeOf(hashOf());
    // Hidden, it says nothing over the screen shown, and gives up the focus it had pending (#3471).
    if (section.hidden) {
      state.focusBack = false;
      draw();
      return true;
    }
    doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf());
    draw();
    kit.snack(anchor(null), t().projectGone(gone));
    return true;
  }

  // ---- Drawing: the rows an opened Organization draws alike (itemsOf, #3327).
  const rightsNow = () => ({
    active: state.project, activate: Boolean(deps.activate), newEnvironment: Boolean(deps.newEnvironment), envsServed: state.data.envsServed, mayEdit: (id) => editor.may(id), mayDelete: (id) => deleter.may(id),
  });
  const offersOf = (id) => projectOffers(id, rightsNow());
  const { rowButton, letters, activeTag, projectMeta, projectSwipes } = itemsOf(deps, {}, rightsNow);

  // A › at the end of a tree's row, as every row that opens (#3536): the chevron before it only folds.
  function goes(row) {
    const go = h("span", "projects-row-go");
    go.setAttribute("aria-hidden", "true");
    go.append(deps.icon("chevron-right"));
    row.dataset.go = "";
    row.append(go);
  }

  // ---- The tables (#4695), one per list and Project, so each comes back as it was left: its sort, its page, its ticks.
  const tables = new Map();
  let numbers = new Map();
  let paths = new Map();
  const count = (id, label, key) => ({ id, label: () => t().fields[label], value: (node) => (numbers.get(node.id) || {})[key] ?? null });
  // Of a Project under the opened one: its state, as its own screen says it, and its teams, null when they were not read.
  const stateIn = (kid) => stateOfProject(envRowsOf(state.data.envs || [], kid.id).filter((env) => isLive(env.state)));
  const teamsIn = (kid) => (state.data.refusals.teams ? null : (numbers.get(kid.id) || {}).teams ?? null);
  const uidOf = (id) => String((((state.data.items || []).find((item) => idOf(item) === id) || {}).metadata || {}).uid || "");
  const missedChip = (why) => {
    const chip = stateChip(doc, "failed", t().table.notDeleted);
    chip.title = why;
    return chip;
  };
  const envState = (env) => t().states[env.state] || env.phase;
  const tickedActs = (ticked) => {
    const found = ticked.map((node) => deleter.offers(node.id));
    if (found.includes(null)) {
      return {};
    }
    const able = found.filter(Boolean).length;
    return {
      note: able < ticked.length ? t().able(able, ticked.length) : "",
      actions: able ? [{ id: "delete", label: ticked.length === 1 ? t().table.remove : t().removeMany(able), icon: "delete", danger: true }] : [],
    };
  };
  // One is asked about as on its own screen; several in one question.
  const removeTicked = (ticked, from) => {
    const able = ticked.filter((node) => deleter.offers(node.id) === true);
    return able.length === 1 ? deleter.remove(able[0].id, from) : able.length ? deleter.removeSeveral(able.map((node) => node.id), ticked.length - able.length, from) : null;
  };
  const columnsOf = {
    // The tree in one line, or, on a Project's Sub-projects tab, the ones right under it.
    projects: (table, whole, served) => [
      {
        id: "name", label: () => t().fields.name, value: (node) => (whole ? treeOrder(paths.get(node.id)) : node.name), text: (node) => node.name, ...(whole ? { lead: (node) => leadOfPath(paths.get(node.id)), find: (node) => paths.get(node.id).join("/") } : {}),
        marks: (node) => [...(node.id === state.project ? [activeTag(t())] : []), ...(table().why(node) ? [missedChip(table().why(node))] : [])],
      },
      ...(whole || !served ? [] : [{ id: "state", label: () => t().table.state, value: (kid) => t().states[stateIn(kid)] || "", chip: (kid) => stateChip(doc, stateIn(kid), t().states[stateIn(kid)]) }]),
      count("subs", "subs", "subs"), ...(served ? [count("envs", "envs", "envs")] : []),
      whole ? count("teams", "teams", "teams") : { id: "teams", label: () => t().fields.teams, value: teamsIn },
    ],
    environments: () => [
      { id: "name", label: () => t().fields.name, value: (env) => env.name, hint: (env) => t().openEnvTitle(env.name) },
      { id: "state", label: () => t().table.state, value: envState, chip: (env) => stateChip(doc, env.state, envState(env)) },
      { id: "serves", wide: true, label: () => t().table.serves, value: (env) => servesLine(env, tree(), t(), pick && pick.id), find: (env) => env.serves.map((id) => pathOf(tree(), id).join("/")).join("\n") },
      // Sorted by when; one with no end comes last.
      { id: "expires", label: () => t().table.expires, value: (env) => Date.parse(env.expiresAt) || Infinity, text: (env) => expiryLine(env, t()) },
    ],
    teams: () => [
      { id: "name", label: () => t().fields.name, value: (team) => team.name, hint: (team) => t().openTeamTitle(team.name) },
      { id: "lead", label: () => t().lead, value: (team) => leadOf(membersOfTeam(team)) || "", text: leadSaid },
      { id: "members", label: () => t().members, value: membersKnown },
    ],
  };
  const KINDS = { projects: "project", [SUBS]: "project", [ENVS]: "environment", [TEAMS_TAB]: "team" };
  // How many of a kind there are, in the strip's words; nothing of a list that was not read, whose zero would be a guess.
  const countIn = {
    project: (n) => t().projectCount(n), environment: (n) => (state.data.envs ? t().envCount(n) : ""), team: (n) => (state.data.refusals.teams ? "" : t().teamCount(n)),
  };
  // Where a name leads: a Project's Overview, or the screen of the Environment or the team.
  const leadsTo = { project: (id) => hashOf({ project: id }), environment: (id) => envHash(id), team: (id) => teamHash({ team: id }) };
  function tableOf(project, tab) {
    // An instance that serves no Environments has no column of them.
    const place = `${project || ""}/${tab}`;
    const served = state.data.envsServed || !state.loaded;
    const key = `${place}${served ? "" : " bare"}`;
    if (!tables.has(key)) {
      const kind = KINDS[tab];
      const found = {};
      const name = `projects ${place}`;
      found.table = dataTable(doc, {
        kind, fit: true, own: Boolean(project), lang: deps.lang, idOf: (each) => (kind === "environment" ? each.name : each.id), hrefOf: (each) => leadsTo[kind](kind === "environment" ? each.name : each.id),
        columns: kind === "project" ? columnsOf.projects(() => found.table, tab === "projects", served) : columnsOf[tab](),
        act: (id, from, ticked) => (id === "delete" ? removeTicked(ticked, from) : view.act(id, from)),
        things: countIn[kind],
        ...(kind === "project" ? { select: { acts: tickedActs, madeOf: (node) => uidOf(node.id), offers: (node) => deleter.offers(node.id) } } : {}),
        // As it is, it stays in the browser's entry, for a reload (NDS NV7); within the page it is the table's own.
        onChange: () => {
          if (!section.hidden && state.loaded && deps.trail && routeOf(doc.defaultView.location.hash)) {
            deps.trail.keepView(name, found.table.state());
          }
        },
      });
      const other = tables.get(`${place}${served ? " bare" : ""}`);
      const kept = other ? other.state() : deps.trail && deps.trail.view(name);
      if (kept) {
        found.table.restore(kept);
      }
      tables.set(key, found.table);
    }
    return tables.get(key);
  }
  const forgetTables = () => tables.clear();
  // The tree's table, whose order previous and next follow.
  const treeTable = () => tableOf(null, "projects");
  // What is made over the tree: the shell's + of a phone.
  const makes = () => (mayProject() ? [{ id: "project", label: t().newProject, icon: "add", main: true }] : []);

  function drawTable(words) {
    const table = treeTable();
    table.draw(state.data.tree
      ? { items: scoped(), every: tree(), current: pick && pick.id, label: words.projects, actions: makes(), empty: words.none.projects() }
      : { items: [], loading: true, label: words.projects });
    if (table.node.parentNode !== rows) {
      rows.replaceChildren(table.node);
    }
  }

  function drawList(words) {
    list.setAttribute("aria-label", words.list);
    const message = state.data.refusals.projects || state.data.refusals.teams;
    listNotice.textContent = message || "";
    listNotice.hidden = !message;
    chips.hidden = frame.table();
    chips.setAttribute("aria-label", words.sortBy);
    foldAll.textContent = state.ui.folded.size ? words.expandAll : words.collapseAll;
    const field = words.fields[state.ui.sort.key];
    sortChip.replaceChildren(h("span", "", words.sortChip(field)), deps.icon(state.ui.sort.dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sortChip.setAttribute("aria-label", words.sortLabel(field, words.dirs[state.ui.sort.dir]));
    sortChip.title = sortChip.getAttribute("aria-label");
    if (frame.table()) {
      drawTable(words);
      return;
    }
    if (!state.data.tree) {
      over.draw();
      // The skeleton's rows: placeholder words, every box at its size.
      rows.replaceChildren(...["payments", "checkout", "platform"].map((name) => {
        const row = rowButton(name, "placeholder", letters(name), name, words.teamCount(1), false);
        row.setAttribute("aria-hidden", "true");
        row.inert = true;
        // The last tree's shape, so the rows do not jump once it loads (#3536, #4011).
        goes(row);
        return treeNodes(doc, [{ id: name, row }], { column: kept.get(KEPT.folds) === "1" })[0];
      }));
      return;
    }
    const typed = treeTable().filter.text().trim();
    const found = rowsNow();
    const inScope = scopedCounts();
    const swipes = projectSwipes(projectAct);
    const column = folds(scoped());
    kept.set(KEPT.folds, column ? "1" : null);
    const nodes = treeNodes(doc, found.map((each) => {
      const row = rowButton(each.id, "project", letters(each.row.name), each.row.name, projectMeta(words, inScope.get(each.id)), Boolean(pick) && each.id === pick.id, each.id === state.project ? activeTag(words) : null);
      if (!each.row.match) {
        row.setAttribute("data-dim", "");
      }
      goes(row);
      return {
        id: each.id, depth: each.row.depth, row: swipes(row, each.id),
        fold: each.row.kids ? { open: each.row.open, label: each.row.open ? words.collapseOne(each.row.name) : words.expandOne(each.row.name), disabled: Boolean(typed) } : null,
      };
    }), { column });
    rows.replaceChildren(...(found.length ? nodes : [h("p", "nk-pane-none", typed ? words.noMatch(typed) : words.none.projects())]));
    over.draw(found.filter((each) => each.row.match).length, scoped().length);
    swipeList(rows).hint("projects");
  }

  // ---- The opened Project (#4869): its header, and the panel of each tab.
  const named = (node, label, ...inside) => {
    node.title = label;
    node.setAttribute("aria-label", label);
    node.append(...inside);
    return node;
  };
  const pressed = (className, data) => {
    const node = h("button", className);
    node.type = "button";
    Object.assign(node.dataset, data);
    return node;
  };
  // The header is drawn again only when it says something else: a button may have a menu or a form open, which gives it the focus back.
  let headed = "";
  function drawHead(project, live, words) {
    const key = stateOfProject(live);
    const { edit } = offersOf(project.id);
    const now = JSON.stringify([project.id, project.name, key, edit, deps.lang()]);
    if (now === headed) {
      return;
    }
    headed = now;
    const texts = editTextOf(deps.lang());
    const more = named(pressed("nk-icon-action", { role: "more", project: project.id }), words.acts, deps.icon("more"));
    more.setAttribute("aria-haspopup", "menu");
    tabs.head({
      name: project.name, state: key && { key, word: words.states[key] },
      acts: [...(edit ? [named(pressed("nk-button nk-itab-edit", { role: "edit", project: project.id }), texts.edit, deps.icon("edit"), h("span", "", texts.edit))] : []), more],
    });
  }

  // What is made in a tab: { id, label, icon, run(from) }, or null.
  const givesOf = (tab) => {
    const { id } = pick;
    const found = givenIn(tab, { environments: state.data.envsServed && Boolean(deps.newEnvironment), team: mayCreateTeam(id), subProject: maySubProject(id) }, t());
    const run = { environment: (from) => newEnvironment(id, from), team: (from) => newTeam(id, from), "sub-project": (from) => newProject(byId(id), from) };
    return found && { ...found, run: run[found.id] };
  };
  // Why a list could not be read, null for one that was, and whether one is there: read now, or kept from the read before.
  const refusalIn = (tab) => (tab === ENVS && state.data.envsRefusal) || (tab === TEAMS_TAB && state.data.refusals.teams) || null;
  const wasRead = (tab) => (tab === ENVS ? Boolean(state.data.envs) : !refusalIn(tab));
  // A name of a list on a phone: the link its table would have, with where it leads (NDS NV3).
  const nameLink = (kind, id, name, hint = "") => {
    const link = h("a", "nk-itab-link", name);
    link.href = leadsTo[kind](id);
    link.title = hint;
    Object.assign(link.dataset, { kind, id });
    return link;
  };
  // Each list's columns and rows where there is no room for its table.
  const headsOf = {
    [ENVS]: () => [t().fields.name, t().table.state, t().table.serves, t().table.expires],
    [TEAMS_TAB]: () => [t().fields.name, t().lead, t().members],
    [SUBS]: () => [t().fields.name, ...(state.data.envsServed ? [t().table.state, t().fields.envs] : []), t().fields.teams],
  };
  const lineOf = {
    [ENVS]: (env) => [nameLink("environment", env.name, env.name, t().openEnvTitle(env.name)), stateChip(doc, env.state, envState(env)), servesLine(env, tree(), t(), pick.id), expiryLine(env, t())],
    [TEAMS_TAB]: (team) => {
      const members = membersKnown(team);
      const lead = leadOf(membersOfTeam(team));
      return [nameLink("team", team.id, team.name, t().openTeamTitle(team.name)), lead ? t().leadOf(lead) : leadSaid(team) || t().membersUnread, members === null ? null : t().memberCount(members)];
    },
    [SUBS]: (kid) => {
      const { envs } = numbers.get(kid.id);
      const [key, teams] = [stateIn(kid), teamsIn(kid)];
      const ofEnvs = [key ? stateChip(doc, key, t().states[key]) : null, envs === null ? null : t().envCount(envs)];
      return [nameLink("project", kid.id, kid.name), ...(state.data.envsServed ? ofEnvs : []), teams === null ? null : t().teamCount(teams)];
    },
  };
  function listNode(tab, items, none) {
    if (frame.table()) {
      const table = tableOf(pick.id, tab);
      table.draw({ items, ...(tab === SUBS ? { every: tree(), fresh: state.fresh } : {}), label: t().tabs[tab], empty: none });
      return table.node;
    }
    if (!items.length) {
      return h("p", "nk-itab-quiet", none);
    }
    const lines = linesOf(doc, t().tabs[tab], headsOf[tab](), items.map(lineOf[tab]));
    const made = tab === SUBS && state.fresh && lines.querySelector(`[data-id="${CSS.escape(state.fresh)}"]`);
    if (made) {
      made.closest("tr").setAttribute("data-fresh", "");
    }
    return lines;
  }
  // Why the members of some teams could not be read, once for the teams of each reason.
  const membersRefused = () => {
    const names = new Map();
    for (const team of teamsHere()) {
      const read = readOf(team);
      if (read && !read.ok) {
        names.set(read.message, [...(names.get(read.message) || []), team.name]);
      }
    }
    return [...names].map(([text, of]) => noticeOf(doc, { tone: "error", title: `${t().membersUnread}: ${namesLine(of)}. `, text }));
  };
  // The top of a list's panel stays the same node while it says the same: its New has the focus again once the sheet it opened closes.
  const tops = new Map();
  const topOf = (tab) => {
    const act = frame.table() ? givesOf(tab) : null;
    const key = JSON.stringify([pick.id, t().tabLines[tab], act && [act.id, act.label]]);
    if (!tops.has(tab) || tops.get(tab).key !== key) {
      const node = panelHead(doc, t().tabLines[tab], act);
      node.querySelector("button")?.setAttribute("data-variant", "filled");
      tops.set(tab, { key, node });
    }
    return tops.get(tab).node;
  };
  // A list's panel: what is made in it, why it could not be read, and the list.
  function listPart(tab, items, none, ...before) {
    const refusal = refusalIn(tab);
    return [topOf(tab), ...(refusal ? [noticeOf(doc, { tone: "error", text: refusal })] : []), ...(wasRead(tab) ? [...before, listNode(tab, items, none)] : [])];
  }

  // What Overview says of the Environments, in a line: how many failed, or are not ready, and which.
  function envsSaid(project, envs, live, words) {
    const late = live.filter((env) => env.state !== "ready");
    const failed = late.filter((env) => env.state === "failed");
    const namesIn = (found) => namesLine(found.map((env) => env.name));
    if (!wasRead(ENVS)) {
      return refusalIn(ENVS);
    }
    if (!live.length) {
      return envs.length ? words.noneLive : words.none[ENVS](project.name);
    }
    return failed.length ? words.failedOnes(failed.length, namesIn(failed)) : late.length ? words.lateOnes(late.length, namesIn(late)) : words.allReady;
  }
  const objectOf = (id) => (state.data.items || []).find((item) => idOf(item) === id) || {};
  const parentNameIn = (project) => (byId(project.parent) || { name: orgName() }).name;
  function overviewPart(project, all, envs, live, words) {
    const failed = live.filter((env) => env.state === "failed");
    const kids = kidsHere();
    const below = numbers.get(project.id).subs;
    const lines = {
      [ENVS]: envsSaid(project, envs, live, words),
      [TEAMS_TAB]: refusalIn(TEAMS_TAB) || namesLine(teamsHere().map((team) => team.name)) || words.none[TEAMS_TAB](project.name),
      [SUBS]: [namesLine(kids.map((kid) => kid.name)) || words.none[SUBS](project.name), ...(below > kids.length ? [words.nested(below)] : [])].join(" · "),
      [DETAILS]: words.inside(parentNameIn(project), project.id === state.project),
    };
    const about = h("div", "nk-itab-about");
    about.append(h("h2", "", words.what), h("p", "nk-itab-lead", words.projectOf(orgName(), pathOf(tree(), project.id).slice(0, -1).join(" › "))));
    const box = h("div", "nk-itab-overview");
    box.append(hubOf(doc, all.slice(1).map((each) => ({ ...each, line: lines[each.id] })), (id) => tabs.go(id, { focus: true })), about);
    const see = () => {
      // The failed ones are live: behind Expired they would not be there.
      statuses.show(project.id, "live");
      tabs.go(ENVS, { focus: true });
      redraw();
    };
    return [...(failed.length ? [noticeOf(doc, { tone: "error", title: `${words.failing(failed.length)}.`, text: namesLine(failed.map((env) => env.name)), more: { label: words.seeEnvironments, run: see } })] : []), box];
  }
  function detailsPart(project, words) {
    const { metadata = {}, spec = {} } = objectOf(project.id);
    const path = pathOf(tree(), project.id);
    const made = new Date(metadata.creationTimestamp || "");
    const active = state.project && byId(state.project);
    const isActive = project.id === state.project;
    return [pairsOf(doc, [
      { label: words.parent, value: parentNameIn(project), line: words.levels(path.length) },
      { label: words.isActive, value: isActive ? words.yes : words.no, line: isActive ? words.newGoHere : active ? words.newGoTo(active.name) : "" },
      { label: words.table.path, value: [orgName(), ...path].join(" › ") },
      ...(spec.repository ? [{ label: words.table.repository, value: String(spec.repository) }] : []),
      ...(Number.isNaN(made.getTime()) ? [] : [{ label: words.created, value: made.toLocaleDateString(deps.lang(), { day: "numeric", month: "short", year: "numeric" }) }]),
    ])];
  }

  // A panel's nodes: one that was there stays in its place, since a table taken out loses its scroll and the focus in it.
  const fill = (panel, nodes) => {
    [...panel.children].filter((each) => !nodes.includes(each)).forEach((each) => each.remove());
    nodes.forEach((each, at) => panel.children[at] !== each && panel.insertBefore(each, panel.children[at] || null));
  };
  function drawItem(words) {
    one.setAttribute("aria-label", words.item);
    one.toggleAttribute("data-tabs", Boolean(pick));
    body.hidden = !pick;
    if (!pick) {
      return;
    }
    const project = pick;
    const envs = envsHere();
    const live = envs.filter((env) => isLive(env.state));
    drawHead(project, live, words);
    const all = openTabs({
      counts: { [ENVS]: wasRead(ENVS) ? live.length : null, [TEAMS_TAB]: wasRead(TEAMS_TAB) ? teamsHere().length : null, [SUBS]: kidsHere().length },
      envsServed: state.data.envsServed, failed: live.filter((env) => env.state === "failed").length,
    }, words);
    tabs.draw({ tabs: all, tab: state.route.tab, item: JSON.stringify([project.id, uidOf(project.id)]) });
    if (state.route.tab && !all.some((each) => each.id === state.route.tab)) {
      tabTo(OVERVIEW);
    }
    statuses.draw(project.id, envs, null, words);
    envChips.setAttribute("aria-label", words.status);
    const parts = {
      [OVERVIEW]: () => overviewPart(project, all, envs, live, words),
      [ENVS]: () => listPart(ENVS, statuses.rows(project.id, envs, null, () => true).map((each) => each.env), statuses.none(project.id, envs, null, words) || words.none[ENVS](project.name), envChips),
      [TEAMS_TAB]: () => listPart(TEAMS_TAB, teamsHere(), words.none[TEAMS_TAB](project.name), ...membersRefused()),
      [SUBS]: () => listPart(SUBS, kidsHere(), words.none[SUBS](project.name)),
      [DETAILS]: () => detailsPart(project, words),
    };
    for (const { id } of all) {
      fill(tabs.panel(id), parts[id]());
    }
  }

  // The name of an item in the list on the screen, the tree's or the open tab's, brought into its table's page.
  function nameOf(id) {
    const table = pick && KINDS[tabs.at()] && frame.table() ? tableOf(pick.id, tabs.at()) : null;
    if (table && table.ids().includes(id)) {
      table.reveal(id);
    }
    return (pick ? tabs.panel(tabs.at()) : rows).querySelector(`[data-kind][data-id="${CSS.escape(id)}"]`);
  }
  // The way in and out of a Project: into it the focus is on the way back; back on the list, or on the Project it was opened from, on the
  // name last opened, in sight, unless the person moved it to a control that is still there, with the table scrolled as it was.
  let left = null;
  let scrolled = 0;
  function follow({ listed, held }) {
    const now = pick ? pick.id : null;
    const other = now !== left;
    if (!now && other && frame.table()) {
      treeTable().node.querySelector(".nk-data-table-scroll").scrollTop = scrolled;
    }
    // Previous and Next keep the focus, for the next press, though one leads back to the Project this one was opened from.
    const stepped = Boolean(doc.activeElement && doc.activeElement.closest("#app-step"));
    const wanted = stepped ? null : state.focusItem ? state.focusItem.id : other && left && held() ? left : null;
    state.focusItem = null;
    if (wanted) {
      const name = nameOf(wanted);
      if (name || (!now && frame.table())) {
        (name || treeTable().rest()).focus({ preventScroll: true });
      }
      if (name) {
        name.scrollIntoView({ block: "nearest" });
      }
    } else if (now && other && listed) {
      deps.arrow().focus({ preventScroll: true });
    }
    left = now;
  }

  // An address of before the tabs (#projects/open/...), or one that says more than this, is put right in the same entry of the browser.
  function putRight() {
    const { hash } = doc.defaultView.location;
    const now = routeOf(hash);
    if (pick && !section.hidden && now && now.project === pick.id && hash !== hashOf(state.route)) {
      doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf(state.route));
    }
  }

  function draw() {
    const words = t();
    const active = doc.activeElement;
    const listed = !section.hidden && rows.contains(active);
    const held = () => !section.hidden && (doc.activeElement === doc.body || one.contains(active) || deps.bars().some((each) => each.contains(active)));
    numbers = counts();
    paths = pathsOf(tree());
    pick = opened();
    frame.set({ chosen: Boolean(pick) });
    drawList(words);
    // A name of the open tab drawn again, in a phone's line or in the table's row once the window has room for it, has the focus it had.
    const had = pick && pick.id === left && active && one.contains(active) && active.dataset.kind ? active.dataset.id : "";
    drawItem(words);
    if (had && !active.isConnected) {
      nameOf(had)?.focus({ preventScroll: true });
    }
    putRight();
    // The Project before or after.
    if (left && pick && left !== pick.id) {
      split.settle(one);
    }
    if (deps.changed) {
      deps.changed();
    }
    // A Project opened from another screen has the focus on the shell's back arrow, once the shell shows it. A screen left before it
    // drew what it read gives the arrow up: hidden, it never takes the focus from the screen shown, whose own arrow the shell's is by
    // now (#3471).
    if (state.focusBack && pick && deps.focusBack) {
      state.focusBack = false;
      if (!section.hidden) {
        deps.focusBack();
      }
    }
    if (state.loaded && !section.hidden) {
      follow({ listed, held });
    }
    deleter.refocus();
  }

  // ---- A Project's Edit (#3723) and Delete (#3722).
  const projectScreen = {
    send: ask, canI: (question) => ask(canIRequest(question, token()), CHECK_FOR), gen: () => state.gen, org: () => state.org, active: () => state.project,
    node: byId, tree: tree, orgName, one, anchor, draw, load,
    get rowsNode() {
      return pick ? one : rows;
    },
    // What takes the focus when a row that had it is gone.
    get filter() {
      return frame.table() ? tableShown().rest() : filter;
    },
    path: (id) => {
      const path = [];
      for (let node = byId(id); node; node = byId(node.parent)) {
        path.unshift(node.id);
      }
      return path;
    },
    command: (id) => commandOf("delete", { path: commandPath(id) }),
    cli: () => t().cli,
    rows: () => (frame.table() ? tableShown().ids().filter((id) => byId(id)) : rowsNow().map((each) => each.id)),
    chosen: () => (pick ? pick.id : null),
    redraw: () => released(doc).then(redraw),
    // A no is drawn too, so the table says who may tick only once it is known.
    answered: () => {
      if (frame.table() && !section.hidden && state.data.tree) {
        released(doc).then(redraw);
      }
    },
    drop: (id) => {
      for (const table of tables.values()) {
        table.ended(id, { done: true });
      }
      state.data.tree = tree().filter((node) => node.id !== id);
    },
    ended: (id, end) => tableShown().ended(id, end),
    toTick: () => tableShown().toTick(),
    // To the list it was opened from, a parent's Subprojects too.
    leave: () => {
      state.route = routeOf(deps.trail.to(hashOf())) || routeOf(hashOf());
      deps.trail.back(hashOf());
    },
    open: (id, tab) => {
      if (pick && pick.id === id) {
        tabs.go(tab, { focus: true });
        return;
      }
      state.focusBack = true;
      deps.trail.open(hashOf({ project: id, tab }), here());
    },
    // The button of a role, drawn again since it was pressed: Delete is in the more menu.
    button: (role) => one.querySelector(`.nk-itab-acts [data-role="${role === "delete" ? "more" : role}"]`),
    closed: () => settled(),
    reloadMe: () => deps.reloadMe && deps.reloadMe().catch(() => {}),
  };
  const commandPath = (id) => commandPathOf(tree(), id, { id: state.org, name: orgName() });
  // The table of Projects on the screen: the tree's, or an opened Project's own.
  const tableShown = () => (pick && tabs.at() === SUBS ? tableOf(pick.id, SUBS) : treeTable());
  const deleter = projectDeleter(deps, projectScreen);
  // A read already on its way holds what was true before a write: a new one takes its place.
  const readAnew = () => {
    if (state.live.reading) {
      load();
    }
  };
  const editor = nodeEditor(deps, {
    ...projectScreen,
    command: commandPath,
    item: (id) => state.data.items.find((item) => idOf(item) === id),
    parent: (id) => parentOf(tree(), id, { id: state.org, name: orgName() }),
    read: (id, wait) => ask(readRequest(`${PROJECTS}/${encodeURIComponent(id)}`, token()), wait),
    changed: (id, item) => {
      state.data.items = state.data.items.map((each) => (idOf(each) === id ? item : each));
      state.data.tree = treeOf(state.data.items, state.org);
      if (!section.hidden) {
        redraw();
      }
      readAnew();
    },
  });

  // ---- Events.
  // Where back returns: the opened Project on this tab, or the list.
  const here = () => hashOf(state.route);
  // A name of a panel: the screen it opens comes back to this tab (NDS NV3). One that asks for another tab or window is the browser's.
  one.addEventListener("click", (event) => {
    const link = event.target.closest("a[data-kind]");
    if (!link || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    const { kind, id } = link.dataset;
    event.preventDefault();
    state.opening = { hash: here(), id };
    if (kind === "project") {
      deps.trail.open(hashOf({ project: id }), here());
      return;
    }
    (kind === "team" ? deps.openTeam : deps.openEnvironment)(id, here());
  });
  rows.addEventListener("scroll", (event) => {
    if (frame.table() && !section.hidden && !pick && state.data.tree && treeTable().node.contains(event.target)) {
      scrolled = event.target.scrollTop;
    }
  }, true);
  rows.addEventListener("click", (event) => {
    if (frame.table()) {
      // A name in the table is a link: the browser follows it, in another tab when asked to.
      split.settle(one);
      return;
    }
    const chevron = event.target.closest("button.nk-tree-fold");
    if (chevron) {
      const id = chevron.closest("[data-node]").dataset.node;
      if (state.ui.folded.has(id)) {
        state.ui.folded.delete(id);
      } else {
        state.ui.folded.add(id);
      }
      draw();
      focusFold(rows, id);
      return;
    }
    const row = event.target.closest("[data-kind]");
    if (!row || row.dataset.kind === "placeholder") {
      return;
    }
    split.settle(one);
    go(hashOf({ project: row.dataset.id }));
  });
  foldAll.addEventListener("click", () => {
    if (state.ui.folded.size) {
      state.ui.folded.clear();
    } else {
      state.ui.folded = new Set(scoped().filter((node) => scoped().some((each) => each.parent === node.id)).map((node) => node.id));
    }
    draw();
  });
  sortChip.addEventListener("click", async () => {
    const words = t();
    const now = state.ui.sort;
    const picked = await kit.menu(sortChip, [
      SORTS.map((key) => ({ id: key, label: words.fields[key], checked: now.key === key })),
      ["asc", "desc"].map((dir) => ({ id: dir, label: words.dirNames[dir], checked: now.dir === dir })),
    ]);
    if (!picked) {
      return;
    }
    // The field chosen again reverses the order; another field starts ascending.
    state.ui.sort = picked === "asc" || picked === "desc" ? { key: now.key, dir: picked } : { key: picked, dir: picked === now.key && now.dir === "asc" ? "desc" : "asc" };
    kept.set(KEPT.sort, `${state.ui.sort.key}:${state.ui.sort.dir}`);
    draw();
  });
  // Whether can-i says yes to a question, asked once per load. The first time it is no until the answer comes; asked again
  // after a load, the earlier answer, a yes too, holds until the new one comes, so the dial never blinks (the API still
  // decides the write). An error or a late answer is a no until the next load. The shell draws the FAB again once it
  // answers. data-rights on the section: "asked" while one is pending, else "known".
  const may = (question) => {
    const key = JSON.stringify(question);
    const held = rights.get(key);
    if (held && held.gen === state.gen) {
      return held.value;
    }
    const mine = { value: Boolean(held && held.value), pending: true, gen: state.gen };
    const say = () => {
      section.dataset.rights = [...rights.values()].some((each) => each.pending) ? "asked" : "known";
    };
    rights.set(key, mine);
    say();
    ask(canIRequest(question, token()), CHECK_FOR).then((found) => {
      if (rights.get(key) !== mine) {
        return;
      }
      mine.value = mayCreateProject(found);
      mine.pending = false;
      say();
      if (frame.table() && !section.hidden && state.data.tree) {
        // What it allows is made by a button over the table.
        released(doc).then(redraw);
      } else if (deps.changed && !section.hidden) {
        deps.changed();
      }
    });
    return mine.value;
  };
  // New team on an opened Project's Teams tab (#3417): can-i create teams/teams at that Project.
  const mayCreateTeam = (project) => Boolean(project && deps.teamForm) && may(createQuestion("create", { kind: "Project", id: project }));
  // New Project in the Organization and New sub-project in a Project (#3434): can-i create tenancy/projects at each.
  const mayProject = () => Boolean(state.org) && may(projectQuestion(state.org));
  const maySubProject = (project) => may(projectQuestion(project, "project"));
  // New Project, or New sub-project in the opened one (parent, null for the Organization): the write runs in the sheet, which keeps a
  // refusal. Once made, the lists read again: a new Project opens; a new sub-project is marked in the Subprojects tab it was made from. One
  // the list does not reach (an active Project scopes the tree) is only said, and so is one made after the person moved to another address.
  const newProject = async (parent, pressed = null) => {
    const words = formTextOf(deps.lang());
    const org = state.org;
    const from = doc.defaultView.location.hash;
    const under = parent ? parent.name : orgName();
    const above = parent ? { kind: "Project", id: parent.id } : { kind: "Organization", id: org };
    // Read again and chosen under the green, so it closes onto the new one.
    let shown = null;
    const landed = async (name, id) => {
      if (state.org !== org) {
        return;
      }
      await load();
      if (state.org !== org || doc.defaultView.location.hash !== from || !byId(id)) {
        return;
      }
      if (parent) {
        state.fresh = id;
        if (frame.table()) {
          tableOf(parent.id, SUBS).reveal(id);
        }
        redraw();
      } else if (scoped().some((node) => node.id === id)) {
        treeTable().clearFilter();
        go(hashOf({ project: id }));
      }
    };
    const done = await nameSheet(anchor(pressed), { doc, kit, lang: deps.lang() }, {
      title: parent ? words.subProjectIn(under) : words.projectIn(under), label: words.projectName, help: words.nameHint, cli: t().cli,
      command: (typed) => orgCommandOf("project", { name: typed, org, project: parent ? parent.id : "" }),
      kind: parent ? "subProject" : "project", place: `${above.kind}/${above.id}`,
      send: (typed) => ask(projectRequest(typed, above.id, token(), above.kind), ACT_FOR),
      read: () => ask(readRequest(PROJECTS, token()), CHECK_FOR), inside: (item) => childOf(item, above), items: () => state.data.items,
      made: (name, id) => {
        shown = landed(name, id);
      },
      // It may be there: the list reads again behind the sheet.
      unsure: () => state.org === org && load(),
    });
    if (!done) {
      return;
    }
    await shown;
    if (deps.reloadMe) {
      // The person joins the new Project's team, and the bar's context lists the Project.
      deps.reloadMe().catch(() => {});
    }
  };
  // Once made, the lists read again under the green (#4470) so its Teams tab lists it; told says what is missing.
  const newTeam = async (project, from) => {
    const path = pathOf(tree(), project).join("/");
    const made = await deps.teamForm.newTeam(anchor(from), { owner: { kind: "Project", id: project }, path, done: () => load() });
    if (made) {
      deps.teamForm.told(anchor(from), made);
    }
  };
  const newEnvironment = (project, from) => {
    if (deps.newEnvironment && project) {
      // Once one is created the lists are read again, so the Project names it when the screen comes back.
      Promise.resolve(deps.newEnvironment(project, from)).then((made) => made && state.org && load(), () => {});
    }
  };
  // A Project's own actions, from its header and from its row.
  const projectAct = (role, project, from) => {
    if (role === "activate" && deps.activate) {
      deps.activate(project);
    } else if (role === "new-env") {
      newEnvironment(project, from);
    } else if (role === "edit") {
      editor.edit(project, from);
    } else if (role === "delete") {
      deleter.remove(project, from);
    }
  };
  // What else may be done to the opened Project.
  const moreOf = async (project, from) => {
    const words = t();
    const offers = offersOf(project.id);
    const picked = await kit.menu(from, [
      offers.activate ? [{ id: "activate", label: words.makeActive, icon: "star" }] : [],
      [{ id: "yaml", label: words.cli.showYaml, icon: "code" }],
      offers.remove ? [{ id: "delete", label: words.table.remove, icon: "delete", danger: true }] : [],
    ]);
    if (!picked || !pick || pick.id !== project.id) {
      return;
    }
    const button = from.isConnected ? from : projectScreen.button("more");
    if (picked === "yaml") {
      kit.commandModal(button, commandOf("project", { path: commandPath(project.id) }), words.cli, {
        yaml: { name: project.name, file: `${project.name}.yaml`, text: yamlOf("Project", project.id, objectOf(project.id).spec || {}), hint: words.yamlHint }, view: "yaml",
      });
    } else {
      projectAct(picked, project.id, button);
    }
  };
  one.addEventListener("click", (event) => {
    const button = event.target.closest(".nk-itab-acts [data-role]");
    if (!button || !pick) {
      return;
    }
    if (button.dataset.role === "more") {
      moreOf(pick, button);
    } else {
      projectAct(button.dataset.role, pick.id, button);
    }
  });
  // The opened Project's commands, for the top bar's Commands.
  const commandsOf = (id, words) => {
    const path = commandPath(id);
    return [
      { ...words.commands.see, command: `${commandOf("project", { path })} --output yaml` },
      ...(state.data.envsServed ? [{ ...words.commands.environments, command: commandOf("environments", { path }) }] : []),
      { ...words.commands.teams, command: commandOf("teams", { path }) },
    ];
  };

  const view = {
    // The refresh line's frame and its read (#3510), for the shell: the control, Retry and the pull call the one function.
    liveFrame: frameNode,
    refresh: () => (state.org && !state.live.reading ? load() : Promise.resolve()),
    // The route asked for: the first time, or another Organization, reads everything with the skeleton.
    open(route) {
      const org = deps.current ? deps.current() : null;
      const project = deps.project ? deps.project() : null;
      // Back from a team or an Environment opened here (#3513): its button takes the focus again.
      if (state.opening) {
        state.focusItem = state.opening.hash === hashOf(route) ? state.opening : null;
        state.opening = null;
      }
      state.route = route;
      state.fresh = null;
      if (org === state.org && project !== state.project) {
        scrolled = 0;
      }
      // The same Organization still being read: the read in flight draws the route once it answers.
      if (org === state.org && !state.data.tree && state.loading === org) {
        state.project = project;
        return;
      }
      if (org !== state.org || !state.data.tree) {
        state.org = org;
        state.project = project;
        state.ui.folded.clear();
        forgetTables();
        if (org) {
          load({ skeleton: true });
        }
        return;
      }
      state.project = project;
      if (!settled()) {
        draw();
        readTeams(state.data, state.gen);
      }
    },
    redraw: () => !section.hidden && state.org && draw(),
    // The context moved: another Organization reads everything again; another active Project scopes the tree again.
    rescope() {
      const org = deps.current ? deps.current() : null;
      const project = deps.project ? deps.project() : null;
      if (org === state.org && project === state.project) {
        return;
      }
      const other = org !== state.org;
      state.org = org;
      state.project = project;
      if (other) {
        // A read in flight is for the Organization before: dropped, so it never writes its tree here (#3326).
        state.gen += 1;
        state.loading = null;
        state.loaded = false;
        state.data = fresh();
        forgetTables();
        state.live = { on: false, updated: null, reading: false, failed: false };
        if (org && !section.hidden) {
          load({ skeleton: true });
        }
        return;
      }
      if (!section.hidden && state.data.tree) {
        draw();
      }
    },
    // What the screen declares to the shell: the list's one tab and its actions; an opened Project has its name, its buttons and its tabs
    // in its own pane, and the bar has the way back, previous and next, refresh and Commands.
    declared() {
      const words = t();
      const table = frame.table();
      const list = table ? "table" : "rows";
      if (!pick) {
        return { title: "", line: "", back: "", arrow: false, tabs: [{ id: "projects", label: words.tabProjects }], tab: "projects", list, room: true, actions: table ? [] : makes(), live: state.live };
      }
      const from = deps.trail.from();
      // The + is the open tab's, where its panel has no button for it.
      const gives = table ? null : givesOf(tabs.at());
      return {
        title: pick.name, line: "", back: from ? words.back : words.allProjects, arrow: true, tabs: [], tab: "", list, actions: gives ? [gives] : [], live: state.live,
        item: { kind: from ? words.back : words.projects, commands: true },
        // Only where the tree's table is what it was opened from. The same tab of the next one.
        stepper: table && !from ? stepperIn(treeTable().ids(), pick.id, (id) => hashOf({ project: id, tab: state.route.tab }), (id) => (byId(id) || { name: id }).name) : null,
      };
    },
    act(id, from = null) {
      if (!pick) {
        if (id === "project" && mayProject()) {
          newProject(null, from);
        }
        return;
      }
      if (id === "commands" && from) {
        commandsDialog(from, commandsOf(pick.id, t()), { name: pick.name, words: { ...t().cli, commands: t().commands.title } });
        return;
      }
      const gives = givesOf(tabs.at());
      if (gives && gives.id === id) {
        gives.run(from);
      }
    },
    // Open from another screen (an opened Organization's Projects tab, #3327): the back arrow returns to the hash from.
    openFrom(id, from, tab = "") {
      state.focusBack = true;
      deps.trail.open(hashOf({ project: id, tab }), from);
    },
    // The shell's back arrow: where the Project was opened from, else the list.
    back() {
      deps.trail.back(hashOf());
    },
  };
  return view;
}
