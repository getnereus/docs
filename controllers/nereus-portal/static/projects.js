// The Projects screen (#3326, step 5a of journey #3289; spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker.html,
// projItem and the opened Project's tabs), reached from the menu's Projects, shown when GET /v1/me lists an Organization. A
// Split of the portal's own (kit.css .nk-split, split.js) under the tabs it declares to the shell:
// - Projects: the tree the top bar's context reaches (GET /v1/tenancy/projects): the active Project and everything under
//   it, or the whole Organization with none; a filter that keeps each match's ancestors dimmed, Collapse all and Sort
//   (organizations.js treeRows). A Project's item: its counts (Environments, Teams, Sub-projects), Open (filled, first),
//   Make active when it is not the active one, New environment for it and its command; no link cards, one line.
// - Open on a Project makes its Environments (those that name it, ADR 0041: spec.serves, else a Project owner), its own
//   Teams and its Sub-projects (its children, each with Open) the screen's tabs, each with its count; the title is the
//   Project's name with the shell's back arrow and "Project of <organization> · in <path>". A sub-project opens over it,
//   and back returns to the tab, the item and the filter it came from. Open never makes the Project active (owner,
//   2026-12-16): Make active stays its own action, and the top bar's context does not change.
// - An Environment on that tab, and on an Organization's, is a summary (#3586): its state, when it expires, what it serves
//   and Open in Environments, where the whole of it is; the expired ones are behind the Expired chip, out of every count.
// - On a desktop (#4695, nds/patterns/list-and-item) the tree is a table (data-table.js), the parents quiet before a name, and
//   a Project has a screen of its own: its Overview (its Environments, its Fields card) at the item's route, then a table per
//   tab at the opened Project's routes, with the shell's buttons, tag and stepper. Several are ticked and deleted at once.
// Routes: #/projects[/projects/<project>] and #/projects/open/<project>[/<tab>[/<item>]].
//
// The screen writes only New Project and New sub-project (#3434, POST /v1/tenancy/projects, from project-form.js's sheet) and
// a Project's Edit (#3723, node-edit.js) and Delete (#3722, project-delete.js), on its item and its row, for who may:
// New environment hands over to the Environments' own dialog (deps.newEnvironment), Make active to the bar's context
// (deps.activate), and a team's Open to the Teams screen (#3293). The list's width and the tree's order are the
// Organizations' (organizations.js), kept on the device through deps.kept.
//
// The pure part runs in node (test_projects.mjs); projectsScreen draws the section. Every text through textContent.

import { ACT_FOR, CHECK_FOR, asked, messageOf } from "./onboard.js";
import {
  PROJECTS, READ_FOR, SORTS, TEAMS, canIRequest, commandOf as orgCommandOf, commandPathOf, countsOf, folds, lettersOf, mayCreateProject, organizationsOf, pathOf, projectQuestion,
  childOf, parentOf, projectRequest, readRequest, refId, servedBy, sortOf, teamsOf, treeOf, treeRows,
} from "./organizations.js";
import { dataTable } from "./data-table.js";
import { stepperIn } from "./stepper.js";
import { projectDeleter, textOf as deleteTextOf } from "./project-delete.js";
import { nodeEditor, textOf as editTextOf } from "./node-edit.js";
import { nameSheet, textOf as formTextOf } from "./project-form.js";
import { createQuestion, hashOf as teamHash, leadOf, membersOf, nodePathOf, pickOf, shellWord, teamRequest } from "./teams.js";
import { envStateOf, isLive, stateChip } from "./state.js";
import { ago, envHash, remaining, servesView } from "./environments.js";
import { itemHeader } from "./item-header.js";
import { factsFold, focusFold, released, swipeList, swipeRow, treeNodes } from "./listrow.js";
import { keepFocus, lost } from "./refresh.js";

export const ENVIRONMENTS = "/v1/environment/environments";
export const TABS = ["projects"];
export const OPEN_TABS = ["environments", "teams", "sub-projects"];
// An id in a route: a Project's or a team's id (prj-..., team-...), or a NAME of one made before ids.
const ID = /^[a-z0-9][a-z0-9-]{0,62}$/;
// An Environment's name in a route.
const ITEM_MOST = 253;

const TEXTS = {
  en: {
    projects: "Projects",
    list: "The list",
    item: "The chosen item",
    widen: "Hide the list",
    narrow: "Show the list",
    close: "Close",
    // The list a chosen item's close returns to, by tab, as its link says on one pane (#3514).
    returns: { projects: "All Projects", environments: "All Environments", teams: "All Teams", "sub-projects": "All Sub-projects" },
    back: "Back",
    tabProjects: "Projects",
    tabs: { environments: "Environments", teams: "Teams", "sub-projects": "Sub-projects" },
    filter: { projects: "Filter Projects", environments: "Filter environments", teams: "Filter teams", "sub-projects": "Filter sub-projects" },
    collapseAll: "Collapse all",
    expandAll: "Expand all",
    expandOne: (name) => `Expand ${name}`,
    collapseOne: (name) => `Collapse ${name}`,
    noMatch: (typed) => `Nothing matches “${typed}”`,
    none: {
      projects: () => "No Project yet.",
      environments: (name) => `No Environment names ${name}.`,
      teams: (name) => `${name} has no team of its own.`,
      "sub-projects": (name) => `${name} has no sub-project.`,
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
    overview: "Overview",
    table: { state: "State", serves: "Serves", expires: "Expires", fields: "Fields", path: "Path", repository: "Repository", command: "Command", notDeleted: "Not deleted", remove: "Delete" },
    removeMany: (n) => `Delete ${n} ${n === 1 ? "Project" : "Projects"}`,
    able: (n, all) => (n ? `${n} of ${all} can be deleted` : all === 1 ? "you may not delete it" : "you may not delete any of them"),
    isActive: "Active Project",
    notActive: "Not the active Project",
    notActiveTitle: "You are looking at it; new items and commands still go to the active Project",
    failing: (n) => `${n} ${n === 1 ? "Environment" : "Environments"} failed`,
    nested: (n, all) => `${n} (${all} with the ones under them)`,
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
    nothingTitle: (scope) => scope,
    nothingLine: {
      projects: "Choose a Project to see its counts, open it or make it the active one.",
      environments: "Choose an Environment to see what it is and the Projects it serves.",
      teams: "Choose a team to see its lead and members, or open it on the Teams screen.",
      "sub-projects": "Choose a sub-project to see its counts or open it.",
    },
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
    close: "Fechar",
    returns: { projects: "Todos os Projetos", environments: "Todos os Environments", teams: "Todos os Times", "sub-projects": "Todos os Subprojetos" },
    back: "Voltar",
    tabProjects: "Projetos",
    tabs: { environments: "Environments", teams: "Times", "sub-projects": "Subprojetos" },
    filter: { projects: "Filtrar Projetos", environments: "Filtrar environments", teams: "Filtrar times", "sub-projects": "Filtrar subprojetos" },
    collapseAll: "Recolher tudo",
    expandAll: "Expandir tudo",
    expandOne: (name) => `Expandir ${name}`,
    collapseOne: (name) => `Recolher ${name}`,
    noMatch: (typed) => `Nada corresponde a “${typed}”`,
    none: {
      projects: () => "Nenhum Projeto ainda.",
      environments: (name) => `Nenhum Environment nomeia ${name}.`,
      teams: (name) => `${name} não tem time próprio.`,
      "sub-projects": (name) => `${name} não tem subprojeto.`,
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
    overview: "Visão geral",
    table: { state: "Estado", serves: "Serve", expires: "Expira", fields: "Campos", path: "Caminho", repository: "Repositório", command: "Comando", notDeleted: "Não apagado", remove: "Apagar" },
    removeMany: (n) => `Apagar ${n} ${n === 1 ? "Projeto" : "Projetos"}`,
    able: (n, all) => (n ? `${n} de ${all} ${n === 1 ? "pode ser apagado" : "podem ser apagados"}` : all === 1 ? "você não pode apagá-lo" : "você não pode apagar nenhum deles"),
    isActive: "Projeto ativo",
    notActive: "Não é o Projeto ativo",
    notActiveTitle: "Você está olhando para ele; o que for criado e os comandos continuam indo para o Projeto ativo",
    failing: (n) => `${n} ${n === 1 ? "Environment falhou" : "Environments falharam"}`,
    nested: (n, all) => `${n} (${all} com os que estão abaixo)`,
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
    nothingTitle: (scope) => scope,
    nothingLine: {
      projects: "Escolha um Projeto para ver os números dele, abri-lo ou torná-lo o ativo.",
      environments: "Escolha um Environment para ver o que ele é e os Projetos que serve.",
      teams: "Escolha um time para ver o líder e os membros, ou abri-lo na tela Times.",
      "sub-projects": "Escolha um subprojeto para ver os números dele ou abri-lo.",
    },
    projectGone: (id) => `Nenhum Projeto ${id} aqui: foi apagado, ou a Organization não o tem`,
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// ---- Routes: #/projects (the Projects tab), #/projects/projects/<project> (one chosen) and
// #/projects/open/<project>[/<tab>[/<item>]] (an opened Project, on Environments unless another tab is given). A route is
// { tab, item, project }: item the chosen row's id on its tab (a Project's or a team's id, an Environment's name),
// project the opened one.

const decoded = (parts) => parts.map((part) => {
  try {
    return decodeURIComponent(part);
  } catch {
    return null;
  }
});
const goodItem = (value) => typeof value === "string" && value.length > 0 && value.length <= ITEM_MOST;

export function routeOf(hash) {
  const parts = String(hash || "").replace(/^#\/?/, "").split("/");
  if (parts[0] !== "projects") {
    return null;
  }
  const ids = decoded(parts.slice(1));
  if (ids.includes(null)) {
    return null;
  }
  const at = (tab, item = null, project = null) => ({ tab, item, project });
  if (ids.length === 0 || (ids.length === 1 && ids[0] === "")) {
    return at("projects");
  }
  if (ids[0] === "open") {
    const [, project, tab = "environments", item] = ids;
    if (!project || !ID.test(project) || !OPEN_TABS.includes(tab) || ids.length > 4 || (ids.length === 4 && !goodItem(item))) {
      return null;
    }
    return at(tab, item || null, project);
  }
  const [tab, item] = ids;
  if (!TABS.includes(tab) || ids.length > 2 || (ids.length === 2 && !ID.test(item))) {
    return null;
  }
  return at(tab, item || null);
}

export function hashOf({ tab = null, item = null, project = null } = {}) {
  const tail = item ? `/${encodeURIComponent(item)}` : "";
  if (project) {
    const shown = OPEN_TABS.includes(tab) ? tab : "environments";
    return `#/projects/open/${encodeURIComponent(project)}${shown !== "environments" || item ? `/${shown}${tail}` : ""}`;
  }
  return item ? `#/projects/projects${tail}` : "#/projects";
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

// The tab an opened Project shows: its Environments only on an instance that serves them, else its teams (#3326).
export function tabShown(tab, envsServed) {
  return tab === "environments" && !envsServed ? "teams" : tab;
}

// An opened Project's tabs, each with its count; no Environments tab on an instance that serves none (count null).
export function openTabs(counts, words) {
  return OPEN_TABS.filter((id) => id !== "environments" || counts.environments !== null).map((id) => ({ id, label: words.tabs[id], count: counts[id] }));
}

// The CLI's command of each view: the nearest existing command where the CLI lacks a flag (#3289): `nereus project
// list` has no --parent. path is what names the Project (commandPathOf, #3693); each value goes through shellWord.
export function commandOf(action, { path = "", name = "" } = {}) {
  const commands = {
    project: `nereus project get ${shellWord(path)}`,
    delete: `nereus project delete ${shellWord(path)}`,
    "sub-projects": "nereus project list",
    environment: `nereus environment get ${shellWord(name)}`,
    team: `nereus teams get ${shellWord(name)}`,
  };
  return Object.hasOwn(commands, action) ? commands[action] : "";
}

// The FAB: New environment on an opened Project's Environments tab, when the instance serves them; New team on its Teams
// tab, for who may create a team on it (team, #3417). A Project chosen on the Projects or the Sub-projects list (chosen,
// #3509, owner's decision 3) gets New environment and, on the tree, New sub-project (subProject) created inside it, before
// the list's own: New Project (newProject), in the Organization, and on an opened Project's Sub-projects tab its New
// sub-project first (#3434). Each only for who may create a Project there.
export function fabOf({ tab, project, environments, team = false, chosen = false, subProject = false, newProject = false }, words) {
  if (project && tab === "teams") {
    return team ? [{ id: "team", label: words.newTeam, icon: "add" }] : [];
  }
  const onList = tab === "projects" || tab === "sub-projects";
  return [
    ...(environments && ((project && tab === "environments") || (onList && chosen)) ? [{ id: "environment", label: words.newEnvironment, icon: "add" }] : []),
    ...(onList && subProject && (project || chosen) ? [{ id: "sub-project", label: words.newSubProject, icon: "add" }] : []),
    ...(onList && newProject ? [{ id: "project", label: words.newProject, icon: "add" }] : []),
  ];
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
    const metaNode = h("span", "nk-pane-row-meta", meta);
    metaNode.title = meta;
    row.append(rowTile, nameNode, metaNode);
    return row;
  };
  // An Environment's row (a Project's tab, an Organization's): its phase is the NDS state chip at the row's end (#3515),
  // never a word of its line.
  // Its state as the Environments screen says it (state.js's envStateOf), in the screen's words.
  const envChip = (env) => stateChip(doc, env.state, textOf(deps.lang()).states[env.state] || env.phase);
  // Its line says what it serves and when it expires (#3586); first is the opened Project, on its own tab.
  const envRow = (id, env, current, first = null) => {
    const words = textOf(deps.lang());
    const row = rowButton(id, "environment", deps.icon("cloud"), env.name, `${servesLine(env, at().tree, words, first)} · ${expiryLine(env, words)}`, current);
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
  const projectMeta = (words, numbers) => [
    ...(numbers.subs ? [words.subCount(numbers.subs)] : []),
    ...(numbers.envs === null ? [] : [words.envCount(numbers.envs)]),
    words.teamCount(numbers.teams),
  ].join(" · ");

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

// Draws the section and answers { open(route), redraw(), rescope(), declared(), tab(id), act(id), openFrom(id, from),
// back() }. deps: doc, section, split (split.js), kit (actions.js: menu, terminal, snack), icon(name), lang(), fetcher, token(), me() (GET
// /v1/me's answer now), current() (the bar's current Organization: its id or null), project() (the active Project's id or
// null), activate(id) (makes a Project the active one), anchor() (the shell's FAB), changed() (the shell draws its path
// and FAB again), focusBack() (the focus to the shell's back arrow), kept ({ get(key), set(key, value or null) }),
// newEnvironment(project, anchor) (the Environments' New environment, the Project chosen; a promise of whether one was made),
// openTeam(id, from) and openEnvironment(name, from) (those screens' Open, the back arrow returning to the hash from) and
// trail (back.js's stack).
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
    route: { tab: "projects", item: null, project: null }, org: null, project: null, data: fresh(), loaded: false, gen: 0,
    // opening: a team's or an Environment's button pressed here ({ hash, role, id }), which takes the focus when Back
    // returns to that hash (#3513); focusItem: that button, to focus on the next draw; focusOpen:
    // the Project whose Open takes the focus after back; loading: the Organization a read in flight is for.
    closed: new Set(), focusOpen: null, focusBack: false, opening: null, focusItem: null, notice: null, loading: null,
    // live: what the shell's refresh line says (#3510, refresh.js); held: the item chosen when a read ended, { view, id }.
    live: { on: false, updated: null, reading: false, failed: false }, held: null,
    ui: { query: new Map(), folded: new Set(), sort: sortOf(kept.get(KEPT.sort)) },
  };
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
  const find = h("label", "nk-find");
  find.setAttribute("role", "search");
  const findIcon = h("span", "nk-find-icon");
  findIcon.setAttribute("aria-hidden", "true");
  findIcon.append(deps.icon("search"));
  const filter = h("input");
  filter.id = "projects-filter";
  filter.type = "search";
  filter.autocomplete = "off";
  filter.spellcheck = false;
  find.append(findIcon, filter);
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
  head.append(listNotice, find, chips);
  const rows = h("div", "nk-pane-rows");
  rows.id = "projects-rows";
  list.append(head, rows);

  const one = h("section", "nk-pane-item");
  one.id = "projects-one";
  const nothing = h("div", "nk-nothing");
  nothing.id = "projects-nothing";
  const nothingIcon = h("span", "nk-nothing-icon");
  nothingIcon.setAttribute("aria-hidden", "true");
  nothingIcon.append(deps.icon("account-tree"));
  const nothingTitle = h("h2");
  const nothingLine = h("p");
  nothing.append(nothingIcon, nothingTitle, nothingLine);
  // Whether the item held the focus last: a browser lets go of a control that a wider window hides before anyone is told.
  let inItem = false;
  doc.addEventListener("focusin", (event) => {
    inItem = one.contains(event.target);
  });
  // The NDS's item header (#3514).
  const header = itemHeader(doc, {
    icon: deps.icon, tags: "projects-tags", own: "projects-actions", inWords: false,
    ids: { head: "projects-head", name: "projects-name", line: "projects-item-line", facts: "projects-facts", back: "projects-back", close: "projects-close" },
  });
  const { head: itemHead, tile, name: itemName, tags: itemTags, line, facts } = header;
  // On one pane the facts fold, each screen remembering its own (#3776).
  const fold = factsFold(doc, facts);
  const body = h("div", "nk-item-body");
  const main = h("div", "nk-item-main");
  main.id = "projects-main";
  body.append(main);
  one.append(nothing, itemHead, header.bar, body);
  frameNode.append(list, one);
  section.replaceChildren(frameNode);

  // One pane at every width, its list a table on a desktop (#4695): a name opens the Project's own screen, whose tabs are tables too.
  const frame = split.splitFrame(frameNode, {
    list: "table",
    words: () => ({ widen: t().widen, narrow: t().narrow }),
    onClose: () => closeItem(),
    onLayout: () => redraw(),
  });

  const go = (hash) => {
    if (doc.defaultView.location.hash === hash) {
      draw();
    } else {
      doc.defaultView.location.hash = hash;
    }
  };
  const viewKey = () => `${state.route.project || ""}/${state.route.tab}`;
  const closeItem = () => {
    state.closed.add(viewKey());
    go(hashOf({ tab: state.route.tab, project: state.route.project }));
  };
  // Live or Expired tapped: that list, with its first item where the list chooses one.
  const statuses = envStatus(doc, chips, () => {
    state.closed.delete(viewKey());
    if (state.route.item) {
      go(hashOf({ tab: state.route.tab, project: state.route.project }));
    } else {
      draw();
    }
  });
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
  // On a desktop a Project's own screen (#4695): its Overview, #/projects/projects/<project>, and its tabs, the opened Project's. subject() is the
  // Project the screen is about there, and the opened one on a phone, whose chosen Project is an item of its list.
  const overview = () => (frame.table() && !state.route.project && state.route.item ? byId(state.route.item) : null);
  const subject = () => opened() || overview();
  // The Project chosen on the Projects or the Sub-projects list (#3509): what the FAB's New environment goes into.
  const chosenProject = () => (pick && pick.project && ["projects", "sub-projects"].includes(state.route.project ? state.route.tab : "projects") ? pick.project : null);
  // Where New sub-project goes (#3434): the opened Project, else the one chosen on the tree.
  const subProjectParent = () => (state.route.project ? opened() : chosenProject());
  const counts = () => countsOf(tree(), state.data.envs, state.data.teams);
  const scopedCounts = () => countsOf(scoped(), state.data.envs, state.data.teams);
  const query = () => state.ui.query.get(viewKey()) || "";
  const teamsHere = () => (subject() && state.data.teams ? teamsOfProject(state.data.teams, subject().id) : []);
  const envsHere = () => (subject() && state.data.envs ? envRowsOf(state.data.envs, subject().id) : []);
  const kidsHere = () => (subject() ? childrenOf(tree(), subject().id) : []);
  // A team's members: while they are read again, the ones read before (#3510).
  const readOf = (team) => state.data.reads.get(team.id) || state.data.hadReads.get(team.id);
  const membersOfTeam = (team) => {
    const read = readOf(team);
    return read && read.ok ? read.members : [];
  };
  const matches = (typed, ...texts) => !typed || texts.some((each) => String(each || "").toLowerCase().includes(typed));

  // The rows of the tab shown, filtered, each { id, ... }: the tree's rows on the Projects tab (a Project the filter hides
  // still opens by its URL).
  function rowsNow() {
    const typed = query().trim().toLowerCase();
    const tab = state.route.tab;
    if (!state.route.project) {
      const shown = treeRows(scoped(), { query: typed, folded: state.ui.folded, sort: state.ui.sort, counts: scopedCounts() });
      return [...shown.map((row) => ({ id: row.id, project: byId(row.id), row })), ...scoped().filter((node) => !shown.some((row) => row.id === node.id)).map((node) => ({ id: node.id, project: node, hidden: true }))];
    }
    if (tab === "environments") {
      return statuses.rows(viewKey(), envsHere(), state.route.item, (env) => envMatches(env, typed, tree(), textOf(deps.lang())));
    }
    if (tab === "teams") {
      return teamsHere().filter((team) => matches(typed, team.name, leadOf(membersOfTeam(team)))).map((team) => ({ id: team.id, team }));
    }
    const numbers = counts();
    const kids = kidsHere().filter((kid) => matches(typed, kid.name));
    const sorter = (a, b) => {
      const sign = state.ui.sort.dir === "desc" ? -1 : 1;
      if (state.ui.sort.key === "name") {
        return sign * byName(a, b);
      }
      const value = (node) => ((numbers.get(node.id) || {})[state.ui.sort.key] ?? -1);
      return sign * (value(a) - value(b)) || byName(a, b);
    };
    return kids.sort(sorter).map((kid) => ({ id: kid.id, project: kid }));
  }

  const choose = () => {
    if (!state.data.tree) {
      return null;
    }
    if (frame.table()) {
      // Only the Overview is an item there: a tab's rows open on screens of their own, and one the address names is brought into its page.
      const project = overview();
      return project ? { id: project.id, project } : null;
    }
    const found = rowsNow();
    const first = !state.closed.has(viewKey()) && frame.first();
    // An Environment the list chose that ended meanwhile stays open, out of the list (#3586).
    const stays = first && found.find((each) => each.hidden && each.env);
    const ids = found.filter((each) => !each.hidden || each.id === state.route.item || each === stays).map((each) => each.id);
    // The first item the list chose by itself stays chosen when a read puts another one first (#3510).
    const held = stays ? stays.id : first && state.held && state.held.view === viewKey() && ids.includes(state.held.id) ? state.held.id : null;
    const id = pickOf(ids, state.route.item || held, first);
    return id ? found.find((each) => each.id === id) : null;
  };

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
    state.held = pick ? { view: viewKey(), id: pick.id } : null;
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

  // A Project opened that the tree does not hold (deleted, or a link from elsewhere): the Projects tab, said in a snack.
  // One opened on an Environments tab the instance does not serve: its teams (#3326).
  function settled() {
    const lostItem = frame.table() && !state.route.project && state.route.item && !overview();
    if (!(state.route.project || lostItem) || !state.loaded) {
      return false;
    }
    if (opened()) {
      const tab = tabShown(state.route.tab, state.data.envsServed);
      if (tab === state.route.tab) {
        return false;
      }
      state.route = { tab, item: null, project: state.route.project };
      // A screen left while it read (#3471): hidden, it keeps the address of the screen shown.
      if (!section.hidden) {
        doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf(state.route));
      }
      draw();
      return true;
    }
    if (frame.table() && deleter.asking()) {
      // Its delete is on the screen, and says itself what became of it.
      return false;
    }
    const gone = state.route.project || state.route.item;
    state.route = { tab: "projects", item: null, project: null };
    state.focusOpen = null;
    // Hidden, it says nothing over the screen shown either, and gives up the focus it had pending (#3471).
    if (section.hidden) {
      state.focusBack = false;
      draw();
      return true;
    }
    doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf({}));
    draw();
    kit.snack(anchor(null), t().projectGone(gone));
    return true;
  }

  // ---- Drawing: the rows and items an opened Organization draws alike (itemsOf, #3327).
  const items = itemsOf(deps, { tile, itemName, itemTags, line, act: header.act, facts, main }, () => ({
    tree: tree(), org: state.org, orgName: orgName(), counts: counts(), active: state.project, envsServed: state.data.envsServed, activate: Boolean(deps.activate),
    newEnvironment: Boolean(deps.newEnvironment), members: membersOfTeam, read: readOf, mayEdit: (id) => editor.may(id), mayDelete: (id) => deleter.may(id),
  }));
  const { rowButton, envRow, letters, activeTag, fact, projectMeta, projectSwipes, projectItem, environmentItem, teamItem } = items;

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
  const scrolls = new Map();
  const count = (id, label, key) => ({ id, label: () => t().fields[label], value: (node) => (numbers.get(node.id) || {})[key] ?? null });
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
      count("subs", "subs", "subs"), ...(served ? [count("envs", "envs", "envs")] : []), count("teams", "teams", "teams"),
    ],
    environments: () => [
      { id: "name", label: () => t().fields.name, value: (env) => env.name, hint: (env) => t().openEnvTitle(env.name) },
      { id: "state", label: () => t().table.state, value: envState, choose: (env) => (t().states[env.state] ? env.state : env.phase), chip: (env) => stateChip(doc, env.state, envState(env)) },
      { id: "serves", wide: true, label: () => t().table.serves, value: (env) => servesLine(env, tree(), t(), subject() && subject().id), find: (env) => env.serves.map((id) => pathOf(tree(), id).join("/")).join("\n") },
      // Sorted by when; one with no end comes last.
      { id: "expires", label: () => t().table.expires, value: (env) => Date.parse(env.expiresAt) || Infinity, text: (env) => expiryLine(env, t()) },
    ],
    teams: () => [
      { id: "name", label: () => t().fields.name, value: (team) => team.name, hint: (team) => t().openTeamTitle(team.name) },
      { id: "lead", label: () => t().lead, value: (team) => leadOf(membersOfTeam(team)) || "", text: (team) => leadOf(membersOfTeam(team)) || t().noLead },
      { id: "members", label: () => t().members, value: (team) => membersOfTeam(team).length },
    ],
  };
  const KINDS = { projects: "project", "sub-projects": "project", environments: "environment", teams: "team" };
  // How many of a kind there are, in the strip's words; nothing of a list that was not read, whose zero would be a guess.
  const countIn = {
    project: (n) => t().projectCount(n), environment: (n) => (state.data.envs ? t().envCount(n) : ""), team: (n) => (state.data.refusals.teams ? "" : t().teamCount(n)),
  };
  // Where a name leads: a Project's Overview, or the screen of the Environment or the team.
  const leadsTo = { project: (id) => hashOf({ item: id }), environment: (id) => envHash(id), team: (id) => teamHash({ team: id }) };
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
        kind, fit: true, lang: deps.lang, idOf: (each) => (kind === "environment" ? each.name : each.id), hrefOf: (each) => leadsTo[kind](kind === "environment" ? each.name : each.id),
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
  const forgetTables = () => [tables, glances, scrolls].forEach((each) => each.clear());
  // The table on the screen, and the tree's, whose order previous and next follow.
  const treeTable = () => tableOf(null, "projects");
  const tableNow = () => (opened() ? tableOf(opened().id, state.route.tab) : treeTable());
  // What is made over a table: the shell's + of a phone, with nothing chosen; in an opened Project only what goes into it.
  const makes = () => {
    const offered = fabOf({ tab: state.route.project ? state.route.tab : "projects", project: state.route.project, environments: state.data.envsServed && Boolean(deps.newEnvironment), team: mayCreateTeam(state.route.project), ...projectRights() }, t());
    return offered.filter((each) => !(opened() && each.id === "project")).map((each) => ({ ...each, main: true }));
  };

  function drawTree(words) {
    treeTable().draw({
      items: scoped(), every: tree(), current: subject() && subject().id, label: words.projects, actions: opened() || overview() ? [] : makes(), empty: words.none.projects(),
    });
  }

  function drawTables(words) {
    numbers = counts();
    paths = pathsOf(tree());
    const { tab, item } = state.route;
    let table;
    if (!state.data.tree) {
      table = treeTable();
      table.draw({ items: [], loading: true, label: words.projects });
    } else {
      drawTree(words);
      table = tableNow();
    }
    if (state.data.tree && opened()) {
      const of = { environments: () => statuses.rows(viewKey(), envsHere(), item, () => true).filter((each) => !each.hidden).map((each) => each.env), teams: teamsHere, "sub-projects": kidsHere }[tab];
      table.draw({
        items: of(), ...(tab === "sub-projects" ? { every: tree() } : {}), current: item, label: words.tabs[tab], actions: makes(),
        empty: (tab === "environments" && statuses.none(viewKey(), envsHere(), item, words)) || words.none[tab](opened().name),
      });
    }
    if (table.node.parentNode !== rows) {
      rows.replaceChildren(table.node);
    }
  }

  function drawList(words) {
    const tab = state.route.tab;
    const message = state.notice || state.data.refusals.projects || state.data.refusals.teams || (state.route.project && tab === "environments" ? state.data.envsRefusal : null);
    listNotice.textContent = message || "";
    listNotice.hidden = !message;
    filter.placeholder = words.filter[tab];
    filter.setAttribute("aria-label", words.filter[tab]);
    filter.value = query();
    // Collapse all belongs to the tree, Sort to the tree and the sub-projects, Live and Expired to the Environments.
    const isTree = !state.route.project;
    const isEnvs = !isTree && tab === "environments";
    chips.hidden = frame.table() ? !isEnvs : !isTree && !isEnvs && tab !== "sub-projects";
    foldAll.hidden = !isTree;
    sortChip.hidden = isEnvs;
    chips.setAttribute("aria-label", isEnvs ? words.status : words.sortBy);
    statuses.draw(isEnvs ? viewKey() : null, envsHere(), state.route.item, words);
    foldAll.textContent = state.ui.folded.size ? words.expandAll : words.collapseAll;
    const field = words.fields[state.ui.sort.key];
    sortChip.replaceChildren(h("span", "", words.sortChip(field)), deps.icon(state.ui.sort.dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sortChip.setAttribute("aria-label", words.sortLabel(field, words.dirs[state.ui.sort.dir]));
    sortChip.title = sortChip.getAttribute("aria-label");
    if (frame.table()) {
      drawTables(words);
      return;
    }
    if (!state.data.tree) {
      // The skeleton's rows: placeholder words, every box at its size.
      rows.replaceChildren(...["payments", "checkout", "platform"].map((name) => {
        const row = rowButton(name, "placeholder", letters(name), name, words.teamCount(1), false);
        row.setAttribute("aria-hidden", "true");
        row.inert = true;
        if (!isTree) {
          return row;
        }
        // The last tree's shape, so the rows do not jump once it loads (#3536, #4011).
        goes(row);
        return treeNodes(doc, [{ id: name, row }], { column: kept.get(KEPT.folds) === "1" })[0];
      }));
      return;
    }
    const chosen = pick ? pick.id : null;
    const typed = query().trim();
    const found = rowsNow().filter((each) => !each.hidden);
    const nodes = [];
    if (isTree) {
      const inScope = scopedCounts();
      const swipes = projectSwipes(projectAct);
      const column = folds(scoped());
      kept.set(KEPT.folds, column ? "1" : null);
      nodes.push(...treeNodes(doc, found.map((each) => {
        const row = rowButton(each.id, "project", letters(each.row.name), each.row.name, projectMeta(words, inScope.get(each.id)), each.id === chosen, each.id === state.project ? activeTag(words) : null);
        if (!each.row.match) {
          row.setAttribute("data-dim", "");
        }
        goes(row);
        return {
          id: each.id, depth: each.row.depth, row: swipes(row, each.id),
          fold: each.row.kids ? { open: each.row.open, label: each.row.open ? words.collapseOne(each.row.name) : words.expandOne(each.row.name), disabled: Boolean(typed) } : null,
        };
      }), { column }));
    } else if (state.route.tab === "environments") {
      for (const each of found) {
        nodes.push(envRow(each.id, each.env, each.id === chosen, opened().id));
      }
    } else if (state.route.tab === "teams") {
      for (const each of found) {
        const members = membersOfTeam(each.team);
        const lead = leadOf(members);
        const meta = [lead ? words.leadOf(lead) : words.noLead, words.memberCount(members.length)].join(" · ");
        nodes.push(rowButton(each.id, "team", deps.icon("groups"), each.team.name, meta, each.id === chosen));
      }
    } else {
      const all = counts();
      const swipes = projectSwipes(projectAct);
      for (const each of found) {
        const row = rowButton(each.id, "project", letters(each.project.name), each.project.name, projectMeta(words, all.get(each.id)), each.id === chosen, each.id === state.project ? activeTag(words) : null);
        nodes.push(swipes(row, each.id));
      }
    }
    if (!found.length) {
      const name = opened() ? opened().name : "";
      nodes.push(h("p", "nk-pane-none", typed ? words.noMatch(typed) : (isEnvs && statuses.none(viewKey(), envsHere(), state.route.item, words)) || words.none[tab](name)));
    }
    rows.replaceChildren(...nodes);
    swipeList(rows).hint(viewKey());
  }

  function drawItem(words) {
    list.setAttribute("aria-label", words.list);
    one.setAttribute("aria-label", words.item);
    header.say({ close: words.close, back: words.returns[state.route.project ? state.route.tab : "projects"] });
    nothing.hidden = Boolean(pick);
    // On a desktop the shell names the Project and has its buttons (#4691): what it is, is a card.
    const own = frame.table();
    itemHead.hidden = !pick || own;
    body.hidden = !pick;
    main.className = own ? "nk-subjects" : "nk-item-main";
    main.toggleAttribute("data-alone", own && !state.data.envsServed);
    body.classList.toggle("nk-subjects-body", own);
    if (own) {
      nothing.hidden = true;
      header.act({});
      if (pick) {
        drawOverview(pick.project, words);
      } else {
        main.replaceChildren();
      }
      return;
    }
    if (!pick) {
      nothingTitle.textContent = words.nothingTitle(opened() ? opened().name : orgName());
      nothingLine.textContent = words.nothingLine[state.route.project ? state.route.tab : "projects"];
      return;
    }
    if (pick.env) {
      environmentItem(pick.env, words);
    } else if (pick.team) {
      teamItem(pick.team, words);
    } else {
      projectItem(pick.project, words);
    }
  }

  // ---- A Project's Overview on a desktop (#4695, #4018): its Environments, and beside them the Fields card, which says what the header said.
  const cardOf = (id, title, ...children) => {
    const node = h("section", "nk-card");
    node.id = `projects-${id}`;
    node.append(h("h3", "nk-card-title", title), ...children);
    return node;
  };
  const glances = new Map();
  const glanceOf = (id) => {
    if (!glances.has(id)) {
      const columns = columnsOf.environments();
      glances.set(id, dataTable(doc, { kind: "environment", own: true, lang: deps.lang, things: countIn.environment, idOf: (env) => env.name, hrefOf: (env) => envHash(env.name), columns: [columns[0], columns[1], columns[3]] }));
    }
    return glances.get(id);
  };
  // How many Environments of the opened Project failed: the Overview's State and its tab's mark (#4757) say this one count.
  const failedHere = () => envsHere().filter((env) => isLive(env.state) && env.state === "failed").length;
  function drawOverview(project, words) {
    const live = envsHere().filter((env) => isLive(env.state));
    const failing = failedHere();
    const below = (counts().get(project.id) || { subs: 0 }).subs;
    const kids = kidsHere().length;
    const at = doc.activeElement;
    const cards = [];
    const refusal = state.data.refusals.projects || state.data.refusals.teams;
    if (refusal) {
      const notice = h("p", "nk-notice", refusal);
      notice.dataset.tone = "error";
      notice.setAttribute("role", "alert");
      cards.push(notice);
    }
    if (state.data.envsServed) {
      let shown = h("p", "muted projects-rule", state.data.envsRefusal || words.none.environments(project.name));
      if (live.length) {
        const table = glanceOf(project.id);
        table.draw({ items: live, label: words.environments });
        shown = table.node;
      }
      cards.push(cardOf("glance", words.environments, shown));
    }
    const about = h("dl", "nk-about");
    // A Project has no state of its own (the API gives it none): what fails in it is an Environment.
    if (failing) {
      const said = fact(words.table.state, "");
      said.lastChild.append(stateChip(doc, "failed", words.failing(failing)));
      about.append(said);
    }
    const path = fact(words.table.path, [orgName(), ...pathOf(tree(), project.id)].join(" / "));
    path.className = "nk-about-wide";
    const { repository } = ((state.data.items || []).find((item) => idOf(item) === project.id) || {}).spec || {};
    const code = repository ? [fact(words.table.repository, String(repository))] : [];
    code.forEach((each) => {
      each.className = "nk-about-wide";
    });
    about.append(
      path, ...code, ...(state.data.envsServed ? [fact(words.environments, state.data.envs ? String(live.length) : "—")] : []), fact(words.teams, String(teamsHere().length)),
      fact(words.subProjects, below > kids ? words.nested(kids, below) : String(kids)),
    );
    const side = h("div", "nk-subjects-side");
    side.append(cardOf("fields", words.table.fields, about));
    const lead = h("div", "nk-subjects-lead");
    lead.append(...cards);
    main.replaceChildren(...(!cards.length ? [side] : one.dataset.width ? [lead, side] : [side, lead]));
    // The table is the same one, taken out and put back: what had the focus in it has it again.
    if (at !== doc.activeElement && main.contains(at)) {
      at.focus({ preventScroll: true });
    }
  }
  split.measure(one, [760], () => pick && frame.table() && redraw());

  // The way in and out of a Project's screen on a desktop: into it the focus is on the way back; back on a list, on the name last opened, in
  // sight, with the list scrolled as it was.
  let left = null;
  let viewed = null;
  function follow({ listed, held }) {
    const now = subject() ? subject().id : null;
    const place = overview() ? null : viewKey();
    const back = place !== null && place !== viewed;
    if (back && scrolls.has(place)) {
      tableNow().node.querySelector(".nk-data-table-scroll").scrollTop = scrolls.get(place);
    }
    const wanted = state.focusItem && state.loaded ? state.focusItem.id : back && left && left !== now && held() ? left : null;
    if (wanted) {
      state.focusItem = null;
      const name = (overview() ? main : rows).querySelector(`a[data-id="${CSS.escape(wanted)}"]`);
      if (name || !now) {
        (name || tableNow().rest()).focus({ preventScroll: true });
      }
      if (name) {
        name.scrollIntoView({ block: "nearest" });
      }
    } else if (now && now !== left && listed) {
      deps.arrow().focus({ preventScroll: true });
    }
    if (state.loaded) {
      [left, viewed] = [now, place];
    }
  }

  // A phone's item that held the focus is not drawn on the table: its row's name takes it, or the way back.
  let asTable = frame.table();
  // The item a phone's draw had on the screen, { id, place }: back on its list, the focus is on its name (#4808), unless the person moved
  // it to a control that is still there.
  let shown = null;
  function returned(held) {
    const was = shown;
    shown = pick ? { id: pick.id, place: viewKey() } : null;
    const name = was && !pick && was.place === viewKey() && held() && rows.querySelector(`[data-kind][data-id="${CSS.escape(was.id)}"]`);
    if (name) {
      name.focus({ preventScroll: true });
      name.scrollIntoView({ block: "nearest" });
    }
  }
  function grown(inside) {
    if (inside && (doc.activeElement === doc.body || !seen(doc.activeElement))) {
      const name = state.route.item && rows.querySelector(`a[data-id="${CSS.escape(state.route.item)}"]`);
      (name || deps.arrow()).focus({ preventScroll: true });
    }
  }

  function draw() {
    const words = t();
    const active = doc.activeElement;
    const listed = !section.hidden && rows.contains(active);
    const held = () => !section.hidden && (doc.activeElement === doc.body || one.contains(active) || deps.bars().some((each) => each.contains(active)));
    const inside = !asTable && (one.contains(active) || (inItem && active === doc.body));
    pick = choose();
    statuses.opened(viewKey(), pick && pick.env ? pick.id : null);
    frameNode.dataset.tab = state.route.project ? state.route.tab : "projects";
    frame.set({ chosen: Boolean(pick) });
    drawList(words);
    drawItem(words);
    fold.set(!frame.two());
    asTable = frame.table();
    if (deps.changed) {
      deps.changed();
    }
    // Focus after Open goes to the shell's back arrow, once the shell shows it; after back, to the item's Open. A
    // screen left before it drew what it read gives the arrow up: hidden, it never takes the focus from the screen
    // shown, whose own arrow the shell's is by now (#3471).
    if (state.focusBack && opened() && deps.focusBack) {
      state.focusBack = false;
      if (!section.hidden) {
        deps.focusBack();
      }
    }
    if (frame.table()) {
      if (!section.hidden) {
        follow({ listed, held });
        grown(inside);
      }
      shown = null;
      state.focusOpen = null;
      deleter.refocus();
      return;
    }
    if (state.focusOpen && state.loaded) {
      const target = one.querySelector(`[data-role="open"][data-project="${CSS.escape(state.focusOpen)}"]`);
      state.focusOpen = null;
      if (target) {
        target.focus({ preventScroll: true });
      }
    }
    if (state.focusItem && state.loaded) {
      const { role, id } = state.focusItem;
      const target = one.querySelector(`[data-role="${role}"][data-${role === "open-team" ? "team" : "env"}="${CSS.escape(id)}"]`);
      state.focusItem = null;
      if (target) {
        target.focus({ preventScroll: true });
      }
    }
    returned(held);
    deleter.refocus();
  }

  // ---- A Project's Edit (#3723) and Delete (#3722).
  const projectScreen = {
    send: ask, canI: (question) => ask(canIRequest(question, token()), CHECK_FOR), gen: () => state.gen, org: () => state.org, active: () => state.project,
    node: byId, tree: tree, orgName, rowsNode: rows, one, anchor, draw, load,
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
    rows: () => (frame.table() ? tableShown().ids().filter((id) => byId(id)) : rowsNow().filter((each) => !each.hidden).map((each) => each.id)),
    chosen: () => (frame.table() ? (subject() || { id: null }).id : pick && pick.project ? pick.id : null),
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
    leave: (id) => {
      if (frame.table()) {
        // To the list it was opened from, a parent's Sub-projects too.
        const home = hashOf({});
        state.route = routeOf(deps.trail.to(home)) || routeOf(home);
        deps.trail.back(home);
        return;
      }
      state.closed.add(viewKey());
      if (state.route.item === id) {
        state.route = { ...state.route, item: null };
        deps.trail.up(hashOf(state.route));
      }
    },
    open: (id, tab) => {
      state.notice = null;
      if (subject() && frame.table() && subject().id === id) {
        go(hashOf({ project: id, tab }));
        return;
      }
      state.focusBack = true;
      deps.trail.open(hashOf({ project: id, tab }), here());
    },
    // The shell's button of a role, drawn again since it was pressed; under More, that one.
    button: (role) => deps.bars().flatMap((each) => [...each.querySelectorAll(`[data-act="${role}"], .nk-item-more`)]).find(seen),
    closed: () => settled(),
    reloadMe: () => deps.reloadMe && deps.reloadMe().catch(() => {}),
  };
  const commandPath = (id) => commandPathOf(tree(), id, { id: state.org, name: orgName() });
  // The table of Projects on the screen: the tree's, or an opened Project's own.
  const tableShown = () => (opened() && state.route.tab === "sub-projects" ? tableNow() : treeTable());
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
  // Where back returns: this tab, its item and its filter (kept per view in state.ui.query).
  const here = () => hashOf({ tab: state.route.tab, project: state.route.project, item: state.route.item || (pick ? pick.id : null) });
  const openProject = (id) => {
    state.notice = null;
    state.focusBack = true;
    deps.trail.open(hashOf({ project: id }), here());
  };
  // A name of a table that opens another screen, or a Project under this one: its way back is here (NDS NV3), the row's name in the address. One
  // that asks for another tab or window is the browser's, and so is a Project of the tree, whose list is the entry before it.
  const openName = (event) => {
    const link = event.target.closest("a[data-kind]");
    if (!link || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    const { kind, id } = link.dataset;
    const from = opened() ? hashOf({ tab: state.route.tab, project: state.route.project, item: id }) : hashOf({ item: state.route.item });
    if (kind === "project" && !opened()) {
      return;
    }
    event.preventDefault();
    if (kind === "project") {
      deps.trail.open(hashOf({ item: id }), from);
      return;
    }
    state.opening = { hash: from, id };
    (kind === "team" ? deps.openTeam : deps.openEnvironment)(id, from);
  };
  one.addEventListener("click", openName);
  rows.addEventListener("scroll", (event) => {
    if (frame.table() && !section.hidden && !overview() && state.data.tree && tableNow().node.contains(event.target)) {
      scrolls.set(viewKey(), event.target.scrollTop);
    }
  }, true);
  rows.addEventListener("click", (event) => {
    if (frame.table()) {
      openName(event);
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
    // A click on the chosen row leaves nothing chosen, as on every Split.
    if (pick && pick.id === row.dataset.id && frame.two()) {
      closeItem();
      return;
    }
    state.closed.delete(viewKey());
    split.settle(one);
    go(hashOf({ tab: state.route.tab, project: state.route.project, item: row.dataset.id }));
  });
  filter.addEventListener("input", () => {
    state.ui.query.set(viewKey(), filter.value);
    draw();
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
  const maySubProject = () => Boolean(subProjectParent()) && may(projectQuestion(subProjectParent().id, "project"));
  // Both, asked only on the lists of Projects, where the FAB offers them.
  const projectRights = () => (!state.route.project || state.route.tab === "sub-projects" ? { subProject: maySubProject(), newProject: mayProject() } : {});
  // New Project, or New sub-project in a Project of the tree (parent, null for the Organization): the write runs in the
  // sheet, which keeps a refusal. Once made, the lists read again and the new one is chosen: on the opened Project's
  // Sub-projects tab, else on the tree, unfolded and unfiltered to show it. One the list shown does not reach
  // (an active Project scopes the tree; New Project from an opened Project) is only said, and so is one made after the
  // person moved to another address.
  const newProject = async (parent, pressed = null) => {
    const words = formTextOf(deps.lang());
    const org = state.org;
    const project = state.route.project;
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
      if (state.org === org && doc.defaultView.location.hash === from && (parent || !project)) {
        const to = project ? { tab: "sub-projects", project, item: id } : { item: id };
        if (byId(id) && (to.project || scoped().some((node) => node.id === id))) {
          for (let node = byId(id); node; node = byId(node.parent)) {
            state.ui.folded.delete(node.id);
          }
          state.ui.query.delete(`${to.project || ""}/${to.tab || "projects"}`);
          tableOf(to.project || null, to.tab || "projects").clearFilters();
          go(hashOf(to));
        }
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
  // A Project's own actions, from its item and from its row.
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
  one.addEventListener("click", (event) => {
    const target = event.target.closest("[data-role]");
    if (!target || !one.contains(target)) {
      return;
    }
    const role = target.dataset.role;
    if (role === "open") {
      openProject(target.dataset.project);
    } else if (role === "activate" || role === "new-env" || role === "edit" || role === "delete") {
      projectAct(role, target.dataset.project, target);
    } else if (role === "open-team") {
      state.opening = { hash: here(), role, id: target.dataset.team };
      deps.openTeam(target.dataset.team, here());
    } else if (role === "env-screen") {
      state.opening = { hash: here(), role, id: target.dataset.env };
      deps.openEnvironment(target.dataset.env, here());
    }
  });

  // An opened Project's buttons on a desktop, the shell's, the same on every tab; what is made in it is over its tables.
  const commandsOf = (id) => {
    const offers = projectOffers(id, { active: state.project, activate: Boolean(deps.activate), mayEdit: (each) => editor.may(each), mayDelete: (each) => deleter.may(each) });
    return [
      ...(offers.activate ? [{ id: "activate", label: t().makeActive, icon: "star" }] : []), ...(offers.edit ? [{ id: "edit", label: editTextOf(deps.lang()).edit, icon: "edit" }] : []),
      ...(offers.remove ? [{ id: "delete", label: t().table.remove, icon: "delete", danger: true }] : []), { id: "command", label: t().table.command, icon: "terminal" },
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
      if (org === state.org && project !== state.project) {
        scrolls.clear();
      }
      if (route.item) {
        state.closed.delete(viewKey());
      }
      // The same Organization still being read: the read in flight draws the route once it answers.
      if (org === state.org && !state.data.tree && state.loading === org) {
        state.project = project;
        return;
      }
      if (org !== state.org || !state.data.tree) {
        state.org = org;
        state.project = project;
        state.notice = null;
        state.ui.query.clear();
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
    // What the screen declares to the shell: its tabs (an opened Project's, with their counts), the opened Project or the
    // item as the title with the back arrow, and the FAB's actions.
    declared() {
      const words = t();
      const project = subject();
      const own = frame.table();
      const failed = own && project ? failedHere() : 0;
      const mark = failed ? { mark: { tone: "failed", label: words.failing(failed) } } : {};
      const tabs = project
        ? [...(own ? [{ id: "overview", label: words.overview, ...mark }] : []), ...openTabs({ environments: state.data.envsServed ? envsHere().filter((env) => isLive(env.state)).length : null, teams: teamsHere().length, "sub-projects": kidsHere().length }, words)]
        : [{ id: "projects", label: words.tabProjects }];
      const name = pick ? (pick.env ? pick.env.name : pick.team ? pick.team.name : pick.project.name) : "";
      if (own) {
        const active = Boolean(project) && project.id === state.project;
        const from = deps.trail.from();
        return {
          // The path is the bar's, as the table says it: where the Project is, before its name.
          title: project ? project.name : "", line: project ? pathOf(tree(), project.id).slice(0, -1).join(" / ") : "", back: !project ? "" : from ? words.back : words.allProjects,
          arrow: Boolean(project), tabs, tab: overview() ? "overview" : state.route.tab, list: "table", actions: [],
          tag: project ? { text: active ? words.isActive : words.notActive, title: active ? "" : words.notActiveTitle, quiet: !active } : null,
          commands: project ? commandsOf(project.id) : [], live: state.live,
          // Beside the name only where the tree's table is what it was opened from. The same tab of the next one.
          stepper: project && !from ? stepperIn(treeTable().ids(), project.id, (id) => (state.route.project ? hashOf({ project: id, tab: state.route.tab }) : hashOf({ item: id })), (id) => (byId(id) || { name: id }).name) : null,
        };
      }
      return {
        list: "rows",
        title: project ? project.name : name,
        line: project ? words.projectOf(orgName(), pathOf(tree(), project.id).slice(0, -1).join(" › ")) : "",
        back: project ? words.back : "",
        arrow: Boolean(project) || (Boolean(pick) && !frame.two()),
        tabs,
        tab: state.route.tab,
        actions: fabOf({ tab: state.route.project ? state.route.tab : "projects", project: state.route.project, environments: state.data.envsServed && Boolean(deps.newEnvironment), team: mayCreateTeam(state.route.project), chosen: Boolean(chosenProject()), ...projectRights() }, words),
        live: state.live,
      };
    },
    tab(id) {
      if (frame.table() && subject()) {
        state.notice = null;
        go(id === "overview" ? hashOf({ item: subject().id }) : hashOf({ tab: id, project: subject().id }));
        return;
      }
      if ((state.route.project ? OPEN_TABS : TABS).includes(id)) {
        state.notice = null;
        go(hashOf({ tab: id, project: state.route.project }));
      }
    },
    act(id, from = null) {
      if (["activate", "edit", "delete", "command"].includes(id)) {
        // One of the opened Project's buttons, in the shell's row.
        const project = subject();
        if (project && id === "command") {
          kit.commandModal(from, commandOf("project", { path: commandPath(project.id) }), t().cli);
        } else if (project) {
          projectAct(id, project.id, from);
        }
        return;
      }
      // Into the Project chosen on a list (#3509), else the opened one.
      const into = chosenProject() || opened();
      if (id === "environment" && into) {
        newEnvironment(into.id, from);
      } else if (id === "team" && opened() && mayCreateTeam(opened().id)) {
        newTeam(opened().id, from);
      } else if (id === "sub-project" && maySubProject()) {
        newProject(subProjectParent(), from);
      } else if (id === "project" && mayProject()) {
        newProject(null, from);
      }
    },
    // Open from another screen (an opened Organization's Projects tab, #3327): the back arrow returns to the hash from.
    openFrom(id, from, tab = null) {
      state.notice = null;
      state.focusBack = true;
      deps.trail.open(hashOf({ project: id, tab }), from);
    },
    // The shell's back arrow: an item on one pane gives its list back; an opened Project returns to where it was opened,
    // else (a link) to the Projects tab with it chosen.
    back() {
      if (frame.table()) {
        deps.trail.back(hashOf({}));
        return;
      }
      if (pick && !frame.two()) {
        state.closed.add(viewKey());
        deps.trail.up(hashOf({ tab: state.route.tab, project: state.route.project }));
        return;
      }
      if (state.route.project) {
        const project = state.route.project;
        const parent = hashOf({ item: project });
        // Back on this screen, the Project's Open takes the focus; another screen (an Organization's) focuses its own.
        if (deps.trail.to(parent).startsWith("#/projects")) {
          state.focusOpen = project;
        }
        deps.trail.back(parent);
      }
    },
  };
  return view;
}
