// The Organizations screen (#2892, #3259, #3327; spec 0017 "The PWA, phone and desktop"; the mockup
// docs/specs/0017-user-onboarding/project-picker.html, orgsTab and orgItem), reached from the menu's Organizations, which
// lists the person's Organizations from GET /v1/me. A Split of the portal's own (kit.css .nk-split, split.js) under the
// tabs it declares to the shell:
// - Organizations: one row per Organization, the person's role in it (administrator through its administrators team, else
//   member) and its counts. Its item: the counts (Projects, Teams, Environments), Open (filled, first), its command and
//   one line; no link cards.
// - Open on an Organization makes its Projects (the whole tree, GET /v1/tenancy/projects, with a filter that keeps each
//   match's ancestors dimmed, folding nodes, Collapse all and Sort), its Teams (its own and its Projects'), its
//   Environments (owned by it or one of its Projects, or serving one) and Admin access (who holds administrator on it,
//   read-only, from GET /v1/authorization/holders, #3294: a row per person with a round avatar, a note linking the teams
//   that give it, and a person's detail listing each source) the screen's tabs, each with its count but Admin access; the title is its name with the shell's back arrow and
//   "Organization". The rows and items are the Projects screen's (projects.js itemsOf). A Project's Open opens it on the
//   Projects screen (#3326) and a team's on the Teams screen (#3293), each back arrow returning to this tab and item.
// On this screen the top bar's context is the Organization alone (context.js onlyOrganization). An opened Organization is
// the bar's current one (#2893). The list's width (its edge), the order and the detail folded away are kept on the device
// through deps.kept.
//
// New organization (the list's FAB) calls the route of `nereus org create` (POST /v1/tenancy/organizations), New Project
// (an opened Organization's Projects tab) that of `nereus proj create` (POST /v1/tenancy/projects), each with the body the
// CLI sends. The screen is never the guard: it offers each only on can-i's allowed (create tenancy/organizations at the
// instance, ADR 0040; create tenancy/projects at the Organization) and hides it on any other answer, an error or a timeout
// (fail closed). A refusal shows the API's own message and changes nothing on screen; every write is followed by a read
// of the lists again. An Organization's Edit (node-edit.js) and Delete (project-delete.js), #3750, are on its item and its
// row, for who may.
//
// The pure part runs in node (test_organizations.mjs); organizationsScreen draws the section. Every text through
// textContent.

import { ACT_FOR, CHECK_FOR, CAN_I, ORGANIZATIONS, asked, messageOf } from "./onboard.js";
import { commandOf as itemCommandOf, envMatches, envRowOf, envStatus, itemsOf, textOf as itemTextOf } from "./projects.js";
import { projectDeleter, textOf as deleteTextOf } from "./project-delete.js";
import { nodeEditor, textOf as editTextOf } from "./node-edit.js";
import { nameSheet, textOf as formTextOf } from "./project-form.js";
import { leadOf, membersOf, nodePathOf, pickOf, scopeOf, shellWord, teamRequest } from "./teams.js";
import { SORT_DEFAULT as LIST_SORT, nextSort, sortMenu, sortOf as keptSort } from "./listview.js";
import { itemHeader } from "./item-header.js";
import { factsFold, focusFold, released, swipeList, swipeRow, treeNodes } from "./listrow.js";
import { keepFocus, lost } from "./refresh.js";
import { envStateOf, isLive } from "./state.js";

export { ACT_FOR, CHECK_FOR, CAN_I, ORGANIZATIONS };
export const ME = "/v1/me";
export const PROJECTS = "/v1/tenancy/projects";
export const TEAMS = "/v1/teams/teams";
// How long a read waits for the API before the screen says to try again.
export const READ_FOR = 20_000;
export const ADMINISTRATORS = "administrators";
// An id or NAME in a route: a node's id (org-..., prj-..., team-...) or a NAME of one made before ids.
const ID = /^[a-z0-9][a-z0-9-]{0,62}$/;
// An Environment's name in a route.
const ITEM_MOST = 253;

const TEXTS = {
  en: {
    organizations: "Organizations",
    organization: "Organization",
    list: "The list",
    item: "The chosen item",
    widen: "Hide the list",
    narrow: "Show the list",
    close: "Close",
    // The list a chosen item's close returns to, by tab, as its link says on one pane (#3514).
    returns: { organizations: "All Organizations", projects: "All Projects", teams: "All Teams", environments: "All Environments", admins: "All Administrators" },
    back: "Back",
    tabOrganizations: "Organizations",
    tabs: { projects: "Projects", teams: "Teams", environments: "Environments", admins: "Admin access" },
    facts: { projects: "Projects", teams: "Teams", environments: "Environments" },
    orgCount: (n) => `${n} ${n === 1 ? "Organization" : "Organizations"}`,
    projectCount: (n) => `${n} ${n === 1 ? "Project" : "Projects"}`,
    teamCount: (n) => `${n} ${n === 1 ? "team" : "teams"}`,
    envCount: (n) => `${n} ${n === 1 ? "Environment" : "Environments"}`,
    memberCount: (n) => `${n} ${n === 1 ? "member" : "members"}`,
    current: "current",
    roles: { administrator: "administrator", member: "member" },
    youAre: (role) => `you are ${role}`,
    orgLine: (role) => `Organization · you are ${role}`,
    open: "Open",
    openTitle: (name) => `Open ${name}: its Projects, Teams, Environments and Admin access`,
    openLine: (name) => `Open ${name} to see its Projects, its Teams, its Environments and its Admin access, each in a tab.`,
    cli: { show: "Show CLI command", title: "CLI command", runs: "The portal runs the same as this command.", shows: "The portal shows the same as this command.", command: "The command", showYaml: "Show YAML", asCode: "{name} as code", view: "What to show", yamlView: "YAML", cliView: "CLI", file: "The file: what Save applies, as the CLI takes it.", yaml: "The YAML", copy: "Copy", copied: "Copied", selected: "Selected", close: "Close" },
    filter: { organizations: "Filter organizations", projects: "Filter Projects", teams: "Filter teams", environments: "Filter environments", admins: "Filter administrators" },
    none: {
      organizations: () => "No Organization yet.",
      projects: () => "No Project yet.",
      teams: (name) => `${name} has no team yet.`,
      environments: (name) => `No Environment in ${name} yet.`,
      admins: (name) => `No one holds administrator on ${name} through a binding.`,
    },
    nothingLine: {
      organizations: "Choose an Organization to see its counts or open it.",
      projects: "Choose a Project to see its counts, open it or make it the active one.",
      teams: "Choose a team to see its lead and members, or open it on the Teams screen.",
      environments: "Choose an Environment to see what it is and the Projects it serves.",
      admins: "Choose a person to see where their administrator comes from.",
    },
    orgGone: (id) => `No Organization ${id} here: it was deleted, or you are not in it`,
    newProject: "New Project",
    created: "Project created",
    newOrganization: "New organization",
    organizationName: "Organization name",
    orgNameHint: "Lowercase letters, digits and '-', starting with a letter. You become its administrator.",
    orgCreated: "Organization created",
    unreachable: "The API could not be reached: check the connection and try again.",
    late: "The API did not answer in time: try again.",
    collapseAll: "Collapse all",
    expandAll: "Expand all",
    expandOne: (name) => `Expand ${name}`,
    collapseOne: (name) => `Collapse ${name}`,
    noMatch: (typed) => `Nothing matches “${typed}”`,
    noProjectMatch: (typed) => `No Project matches “${typed}”`,
    subCount: (n) => `${n} ${n === 1 ? "sub-project" : "sub-projects"}`,
    sortBy: "Sort by",
    order: "Order",
    sortChip: (field) => `Sort: ${field}`,
    sortLabel: (field, dir) => `Sort: ${field}, ${dir}`,
    fields: { name: "Name", subs: "Sub-projects", envs: "Environments", teams: "Teams" },
    dirs: { asc: "ascending", desc: "descending" },
    dirNames: { asc: "Ascending", desc: "Descending" },
    lead: (user) => `Lead ${user}`,
    noLead: "No lead",
    hide: "Hide details",
    show: "Show details",
    showNew: "Show details (a new selection)",
    edge: "Width of the list",
    adminsReading: "Reading who holds administrator…",
    adminsForbidden: "Only who may list the Organization's bindings and members sees its Admin access.",
    adminsNone: (organization) => `No one holds administrator on ${organization} through a binding.`,
    adminsPeople: (n) => `${n} ${n === 1 ? "person" : "people"}`,
    adminsTeams: (n) => `through ${n} ${n === 1 ? "team" : "teams"}`,
    adminsFooter: "Also allowed everything: the members of the identity provider's emergency group (nereus-admins), and a custom role that gives every rule, not listed here.",
    adminsYou: "you",
    adminsNote: (organization) => `To add an administrator, add them to a team that has administrator on ${organization}:`,
    adminsNoTeam: (organization) => `No team has administrator on ${organization}: bind the role administrator to a team there first.`,
    adminsOf: (organization) => `Administrator of ${organization}`,
    adminsWhere: (n) => `Where it comes from · ${n}`,
    adminsThrough: "Through",
    adminsSources: (n) => `${n} ${n === 1 ? "source" : "sources"}`,
    adminsRule: (user) => `Administrator holds while ${user} is a member of one of these teams, or a binding names them: removing every one ends it.`,
    viaTeams: (names) => `via team ${names.join(", ")}`,
    viaDirectly: "directly",
    viaEverywhere: "the whole installation",
    sourceDirect: "Directly",
    sourceInstallation: "The whole installation",
    sourceEverywhere: "Administrator everywhere in this installation",
    sourcePosition: (position) => `position ${position}`,
    sourceBinding: (binding) => `binding ${binding}`,
    sourceAbove: "on a node above",
  },
  "pt-BR": {
    organizations: "Organizações",
    organization: "Organização",
    list: "A lista",
    item: "O item escolhido",
    widen: "Esconder a lista",
    narrow: "Mostrar a lista",
    close: "Fechar",
    returns: { organizations: "Todas as Organizações", projects: "Todos os Projetos", teams: "Todos os Times", environments: "Todos os Environments", admins: "Todos os Administradores" },
    back: "Voltar",
    tabOrganizations: "Organizações",
    tabs: { projects: "Projetos", teams: "Times", environments: "Environments", admins: "Acesso de administrador" },
    facts: { projects: "Projetos", teams: "Times", environments: "Environments" },
    orgCount: (n) => `${n} ${n === 1 ? "Organização" : "Organizações"}`,
    projectCount: (n) => `${n} ${n === 1 ? "Projeto" : "Projetos"}`,
    teamCount: (n) => `${n} ${n === 1 ? "time" : "times"}`,
    envCount: (n) => `${n} ${n === 1 ? "Environment" : "Environments"}`,
    memberCount: (n) => `${n} ${n === 1 ? "membro" : "membros"}`,
    current: "atual",
    roles: { administrator: "administrador", member: "membro" },
    youAre: (role) => `você é ${role}`,
    orgLine: (role) => `Organização · você é ${role}`,
    open: "Abrir",
    openTitle: (name) => `Abrir ${name}: os Projetos, os Times, os Environments e o Acesso de administrador dela`,
    openLine: (name) => `Abra ${name} para ver os Projetos, os Times, os Environments e o Acesso de administrador dela, cada um numa aba.`,
    cli: { show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal faz o mesmo que este comando.", shows: "O portal mostra o mesmo que este comando.", command: "O comando", showYaml: "Mostrar o YAML", asCode: "{name} como código", view: "O que mostrar", yamlView: "YAML", cliView: "CLI", file: "O arquivo: o que Salvar aplica, como a CLI o recebe.", yaml: "O YAML", copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar" },
    filter: { organizations: "Filtrar organizações", projects: "Filtrar Projetos", teams: "Filtrar times", environments: "Filtrar environments", admins: "Filtrar administradores" },
    none: {
      organizations: () => "Nenhuma Organização ainda.",
      projects: () => "Nenhum Projeto ainda.",
      teams: (name) => `${name} ainda não tem time.`,
      environments: (name) => `Nenhum Environment em ${name} ainda.`,
      admins: (name) => `Ninguém é administrador de ${name} por um binding.`,
    },
    nothingLine: {
      organizations: "Escolha uma Organização para ver os números dela ou abri-la.",
      projects: "Escolha um Projeto para ver os números dele, abri-lo ou torná-lo o ativo.",
      teams: "Escolha um time para ver o líder e os membros, ou abri-lo na tela Times.",
      environments: "Escolha um Environment para ver o que ele é e os Projetos que serve.",
      admins: "Escolha uma pessoa para ver de onde vem o administrador dela.",
    },
    orgGone: (id) => `Nenhuma Organização ${id} aqui: foi apagada, ou você não está nela`,
    newProject: "Novo Projeto",
    created: "Projeto criado",
    newOrganization: "Nova organização",
    organizationName: "Nome da Organização",
    orgNameHint: "Letras minúsculas, dígitos e '-', começando por uma letra. Você se torna administrador dela.",
    orgCreated: "Organização criada",
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
    collapseAll: "Recolher tudo",
    expandAll: "Expandir tudo",
    expandOne: (name) => `Expandir ${name}`,
    collapseOne: (name) => `Recolher ${name}`,
    noMatch: (typed) => `Nada corresponde a “${typed}”`,
    noProjectMatch: (typed) => `Nenhum Projeto corresponde a “${typed}”`,
    subCount: (n) => `${n} ${n === 1 ? "subprojeto" : "subprojetos"}`,
    sortBy: "Ordenar por",
    order: "Ordem",
    sortChip: (field) => `Ordem: ${field}`,
    sortLabel: (field, dir) => `Ordem: ${field}, ${dir}`,
    fields: { name: "Nome", subs: "Subprojetos", envs: "Environments", teams: "Times" },
    dirs: { asc: "crescente", desc: "decrescente" },
    dirNames: { asc: "Crescente", desc: "Decrescente" },
    lead: (user) => `Líder ${user}`,
    noLead: "Sem líder",
    hide: "Ocultar detalhes",
    show: "Mostrar detalhes",
    showNew: "Mostrar detalhes (uma escolha nova)",
    edge: "Largura da lista",
    adminsReading: "Lendo quem é administrador…",
    adminsForbidden: "Só quem pode listar os bindings e os membros da Organização vê o seu Acesso de administrador.",
    adminsNone: (organization) => `Ninguém é administrador de ${organization} por um binding.`,
    adminsPeople: (n) => `${n} ${n === 1 ? "pessoa" : "pessoas"}`,
    adminsTeams: (n) => `por ${n} ${n === 1 ? "time" : "times"}`,
    adminsFooter: "Também podem tudo: os membros do grupo de emergência do provedor de identidade (nereus-admins), e um papel próprio que dá todas as regras, fora desta lista.",
    adminsYou: "você",
    adminsNote: (organization) => `Para tornar alguém administrador, adicione a pessoa a um time que é administrador de ${organization}:`,
    adminsNoTeam: (organization) => `Nenhum time é administrador de ${organization}: dê primeiro o papel administrator a um time lá.`,
    adminsOf: (organization) => `Administrador de ${organization}`,
    adminsWhere: (n) => `De onde vem · ${n}`,
    adminsThrough: "Por",
    adminsSources: (n) => `${n} ${n === 1 ? "origem" : "origens"}`,
    adminsRule: (user) => `${user} é administrador enquanto for membro de um destes times, ou um binding o nomear: tirar todos encerra o acesso.`,
    viaTeams: (names) => `pelo time ${names.join(", ")}`,
    viaDirectly: "diretamente",
    viaEverywhere: "a instalação inteira",
    sourceDirect: "Diretamente",
    sourceInstallation: "A instalação inteira",
    sourceEverywhere: "Administrador em toda esta instalação",
    sourcePosition: (position) => `posição ${position}`,
    sourceBinding: (binding) => `binding ${binding}`,
    sourceAbove: "num nó acima",
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// ---- Routes (#3327): #/organizations (the list), #/organizations/organizations/<org> (one chosen) and
// #/organizations/open/<org>[/<tab>[/<item>]] (an opened Organization, on Projects unless another tab is given; Admin
// access's path is admin-access). A route is { org, tab, item }: org the opened one, item the chosen row's id on its tab
// (an Organization's, a Project's or a team's id, an Environment's name). The routes of #3259 (#/organizations/<org>,
// .../projects[/<project>], .../admin-access) open the Organization on the same tab and item; its old team routes belong
// to the Teams screen (teams.js legacyOf, #3293).

export const TABS = ["organizations"];
export const OPEN_TABS = ["projects", "teams", "environments", "admins"];
const TAB_PATH = { projects: "projects", teams: "teams", environments: "environments", admins: "admin-access" };
const PATH_TAB = { projects: "projects", teams: "teams", environments: "environments", "admin-access": "admins" };

const decoded = (parts) => parts.map((part) => {
  try {
    return decodeURIComponent(part);
  } catch {
    return null;
  }
});
const goodItem = (tab, value) => typeof value === "string" && (tab === "environments" ? value.length > 0 && value.length <= ITEM_MOST : ID.test(value));

export function routeOf(hash) {
  const parts = String(hash || "").replace(/^#\/?/, "").split("/");
  if (parts[0] !== "organizations") {
    return null;
  }
  const ids = decoded(parts.slice(1));
  if (ids.includes(null)) {
    return null;
  }
  const at = (org, tab, item = null) => ({ org, tab, item });
  if (ids.length === 0 || (ids.length === 1 && ids[0] === "")) {
    return at(null, "organizations");
  }
  // An Organization's tab and item: <tab>[/<item>]; Admin access's item a person's User name (#3294).
  const tabbed = (org, rest) => {
    const [path, item] = rest;
    if (rest.length === 0) {
      return at(org, "projects");
    }
    if (!Object.hasOwn(PATH_TAB, path) || rest.length > 2) {
      return null;
    }
    const tab = PATH_TAB[path];
    if (rest.length === 2 && !goodItem(tab, item)) {
      return null;
    }
    return at(org, tab, item || null);
  };
  if (ids[0] === "organizations") {
    return ids.length === 2 && ID.test(ids[1]) ? at(null, "organizations", ids[1]) : ids.length === 1 ? at(null, "organizations") : null;
  }
  if (ids[0] === "open") {
    return ids.length >= 2 && ID.test(ids[1]) ? tabbed(ids[1], ids.slice(2)) : null;
  }
  // The routes of #3259: Projects and Admin access only.
  if (!ID.test(ids[0]) || (ids.length > 1 && ids[1] !== "projects" && ids[1] !== "admin-access")) {
    return null;
  }
  return tabbed(ids[0], ids.slice(1));
}

export function hashOf({ org = null, tab = null, item = null } = {}) {
  const tail = item ? `/${encodeURIComponent(item)}` : "";
  if (org) {
    const shown = OPEN_TABS.includes(tab) ? tab : "projects";
    return `#/organizations/open/${encodeURIComponent(org)}${shown !== "projects" || item ? `/${TAB_PATH[shown]}${tail}` : ""}`;
  }
  return item ? `#/organizations/organizations${tail}` : "#/organizations";
}

// An opened Organization GET /v1/me does not list (deleted, left, a link from elsewhere, a name of Object.prototype): the
// list, said in a snack. Nothing listed yet is never gone.
export function goneOf(route, all) {
  return Boolean(route.org) && all.length > 0 && !all.some((each) => each.id === route.org);
}

// A team on the Teams screen, opened (#3293): where a team's Open leads. teams.js builds its routes on it.
export function teamHashOf(team) {
  return `#/teams/open/${encodeURIComponent(team)}`;
}

// ---- What the API answers, as the screen reads it.

// Whether GET /v1/me listed Organizations for the person: the destination shows only then.
export function organizationsOf(me) {
  const found = me && Array.isArray(me.organizations) ? me.organizations : [];
  return found.filter((each) => each && typeof each.id === "string" && each.id).map((each) => ({ id: each.id, name: String(each.name || each.id) }));
}

// The metadata.name a reference names: {kind, id}, or {kind, name} of one stored before ids (ADR 0039).
export function refId(ref) {
  if (!ref || typeof ref !== "object") {
    return "";
  }
  const value = "id" in ref ? ref.id : ref.name;
  return typeof value === "string" ? value : "";
}

const idOf = (item) => String((item && item.metadata && item.metadata.name) || "");
const nameOf = (item) => String((item && item.spec && item.spec.name) || idOf(item));
const byName = (a, b) => a.name.localeCompare(b.name) || a.id.localeCompare(b.id);
const sameKind = (ref, kind) => Boolean(ref) && typeof ref.kind === "string" && ref.kind.toLowerCase() === kind.toLowerCase();

// The Projects of an Organization: the tree's nodes whose parent is it, as `nereus proj list` places them.
export function projectsOf(items, org) {
  return (Array.isArray(items) ? items : [])
    .filter((item) => item && item.spec && sameKind(item.spec.parent, "Organization") && refId(item.spec.parent) === org && idOf(item))
    .map((item) => ({ id: idOf(item), name: nameOf(item) }))
    .sort(byName);
}

// The teams whose owner is a node (kind Organization or Project, its id): administrators first, then by NAME. A team is
// referred to by its id (metadata.name), as /v1/me answers it (id ?? name).
export function teamsOf(items, kind, id) {
  return (Array.isArray(items) ? items : [])
    .filter((item) => item && item.spec && sameKind(item.spec.owner, kind) && refId(item.spec.owner) === id && idOf(item))
    .map((item) => ({ id: idOf(item), name: nameOf(item), owner: { kind, id } }))
    .sort((a, b) => (b.name === ADMINISTRATORS) - (a.name === ADMINISTRATORS) || byName(a, b));
}

// ---- The Projects tab (#3259): the tree, the Environments that serve a Project, the counts and the order, all computed
// here from the lists the API answers (no route returns Projects with their counts).

// Every Project under an Organization, at any depth, as the tenancy tree places them: { id, name, parent } with parent
// the parent Project's id, or null for one whose parent is the Organization. A node whose parent is not reached is left out.
export function treeOf(items, org) {
  const all = (Array.isArray(items) ? items : []).filter((item) => item && item.spec && item.spec.parent && idOf(item));
  const nodes = [];
  const seen = new Set();
  const walk = (kind, id, parent) => {
    for (const item of all) {
      const node = idOf(item);
      if (!seen.has(node) && sameKind(item.spec.parent, kind) && refId(item.spec.parent) === id) {
        seen.add(node);
        nodes.push({ id: node, name: nameOf(item), parent });
        walk("Project", node, node);
      }
    }
  };
  walk("Organization", org, null);
  return nodes;
}

// Whether a Project of the tree has one under it: the tree keeps its chevrons' column (#4011), whatever a filter shows.
export const folds = (tree) => tree.some((node) => node.parent);

// The Projects an Environment serves exactly (ADR 0041): those spec.serves names when it is a list (an empty one serves
// none, as the CLI reads it), else its owner when that is a Project. One owned by an Organization or a parent Project
// serves no Project under it: no inheritance.
export function servedBy(environment) {
  const spec = (environment && environment.spec) || {};
  if (Array.isArray(spec.serves)) {
    return [...new Set(spec.serves.filter((each) => sameKind(each, "Project")).map(refId).filter(Boolean))];
  }
  return sameKind(spec.owner, "Project") && refId(spec.owner) ? [refId(spec.owner)] : [];
}

// The Environments that serve a Project exactly, by name: { name, phase, others } with others the ids of the other
// Projects it serves.
export function environmentsOf(items, project) {
  return (Array.isArray(items) ? items : [])
    .filter((item) => idOf(item) && servedBy(item).includes(project))
    .map((item) => ({ name: idOf(item), phase: String((item.status && item.status.phase) || ""), others: servedBy(item).filter((each) => each !== project) }))
    .sort((a, b) => a.name.localeCompare(b.name));
}

// Each Project's counts: subs (every Project under it), envs (the live Environments that serve it exactly, null while
// they are unread) and teams (its own).
export function countsOf(tree, environments, teams) {
  const kids = new Map();
  for (const node of tree) {
    kids.set(node.parent, [...(kids.get(node.parent) || []), node.id]);
  }
  const below = (id) => (kids.get(id) || []).reduce((sum, each) => sum + 1 + below(each), 0);
  const envs = new Map();
  for (const item of Array.isArray(environments) ? environments : []) {
    // The live ones only (#3586); a Rejected one is in no list, so in no count (#3327).
    if (!isLive(envStateOf(item))) {
      continue;
    }
    for (const each of servedBy(item)) {
      envs.set(each, (envs.get(each) || 0) + 1);
    }
  }
  return new Map(tree.map((node) => [node.id, {
    subs: below(node.id),
    envs: Array.isArray(environments) ? envs.get(node.id) || 0 : null,
    teams: teamsOf(teams, "Project", node.id).length,
  }]));
}

// The list's order (#3259): Name, Sub-projects, Environments or Teams, ascending or descending; a tie by Name, ascending.
export const SORTS = ["name", "subs", "envs", "teams"];
export const SORT_DEFAULT = LIST_SORT;

export function sortOf(kept) {
  return keptSort(kept, SORTS);
}

export function sorter({ key, dir }, counts) {
  const sign = dir === "desc" ? -1 : 1;
  const byText = (a, b) => a.name.localeCompare(b.name, "en") || a.id.localeCompare(b.id);
  if (key === "name") {
    return (a, b) => sign * byText(a, b);
  }
  const value = (node) => ((counts.get(node.id) || {})[key] ?? -1);
  return (a, b) => sign * (value(a) - value(b)) || byText(a, b);
}

// The rows the tree shows, in order: each Project's children under it, sorted among themselves, so the hierarchy stays.
// A folded Project hides its children. A filter shows the Projects whose name holds it with their ancestors, unfolded,
// the ancestors that do not match marked dim. Each row: { id, name, depth, kids, open, match }.
export function treeRows(tree, { query = "", folded = new Set(), sort = SORT_DEFAULT, counts = new Map() } = {}) {
  const typed = String(query || "").trim().toLowerCase();
  const byId = new Map(tree.map((node) => [node.id, node]));
  let shown = null;
  if (typed) {
    shown = new Set();
    for (const node of tree) {
      if (node.name.toLowerCase().includes(typed)) {
        for (let at = node; at && !shown.has(at.id); at = byId.get(at.parent)) {
          shown.add(at.id);
        }
      }
    }
  }
  const order = sorter(sort, counts);
  const rows = [];
  const walk = (parent, depth) => {
    const kids = tree.filter((node) => node.parent === parent && (!shown || shown.has(node.id))).sort(order);
    for (const node of kids) {
      const hasKids = tree.some((each) => each.parent === node.id);
      const open = Boolean(typed) || !folded.has(node.id);
      rows.push({ id: node.id, name: node.name, depth, kids: hasKids, open, match: !typed || node.name.toLowerCase().includes(typed) });
      if (hasKids && open) {
        walk(node.id, depth + 1);
      }
    }
  };
  walk(null, 0);
  return rows;
}

// A Project's path from the Organization, by NAME: payments › payments-api.
export function pathOf(tree, id) {
  const byId = new Map(tree.map((node) => [node.id, node]));
  const names = [];
  for (let at = byId.get(id); at; at = byId.get(at.parent)) {
    names.unshift(at.name);
  }
  return names;
}

// What a CLI command names a Project by (#3693): its path of NAMEs from the Organization down (acme/payments/payments-api),
// which the CLI resolves, only when the Organization's NAME and every NAME down to it are known; else its id alone, which
// the CLI resolves too. A NAME equal to its id is the fallback of one not read. tree: [{id, name, parent}]; org: {id,
// name} or null. pathOf's path stops short of the Organization, for what the screen says.
export function commandPathOf(tree, id, org) {
  const byId = new Map((tree || []).map((node) => [node.id, node]));
  const known = (node) => Boolean(node && node.name && node.name !== node.id);
  const names = [];
  for (let at = id; at; at = byId.get(at).parent) {
    if (!known(byId.get(at)) || names.length === byId.size) {
      return id;
    }
    names.unshift(byId.get(at).name);
  }
  return known(org) && names.length ? [org.name, ...names].join("/") : id;
}

// What a Project is under, as its Edit says it (#3723, node-edit.js): its kind, its id, its own name, its path on the screen
// (which stops short of the Organization) and in a command.
export function parentOf(tree, id, org) {
  const { parent } = tree.find((node) => node.id === id) || {};
  if (!parent) {
    return { kind: "Organization", id: org.id, name: org.name, shown: org.name, path: org.name };
  }
  const names = pathOf(tree, parent);
  return { kind: "Project", id: parent, name: names[names.length - 1], shown: names.join(" › "), path: commandPathOf(tree, parent, org) };
}

// The list's width beside the detail (#3259): 340 px by default, from 280 px to half the Split.
export const LIST_WIDTH = { base: 340, min: 280, step: 16 };

export function listWidthOf(wanted, frame) {
  const most = Math.max(LIST_WIDTH.min, Math.floor(frame / 2));
  const value = typeof wanted === "number" && !Number.isNaN(wanted) ? wanted : LIST_WIDTH.base;
  return Math.round(Math.min(most, Math.max(LIST_WIDTH.min, value)));
}

// A Project's tile: the first two letters of its NAME.
export function lettersOf(name) {
  return String(name || "").replace(/[^a-z]/gi, "").slice(0, 2).toUpperCase() || "P";
}

// A request as onboard.js's asked sends it: the method, the URL, the JSON body when there is one and the person's token.
export function request(method, url, body, accessToken) {
  const headers = { ...(body !== undefined ? { "Content-Type": "application/json" } : {}), ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}) };
  return { url, init: { method, headers, cache: "no-store", ...(body !== undefined ? { body: JSON.stringify(body) } : {}) } };
}

export const readRequest = (url, accessToken) => request("GET", url, undefined, accessToken);
// Whether the person may create a Project under a parent: the Organization, or a Project (kind "project", #3434).
export const projectQuestion = (id, kind = "organization") => ({ verb: "create", reef: "tenancy", kinds: "projects", owner: { kind, id } });
export const canIRequest = (question, accessToken) => request("POST", CAN_I, question, accessToken);
// The body `nereus proj create <name> --parent organization/<id>` sends (kind "Project": a sub-project, --parent
// project/<id>, #3434): the Project's team is made with it.
export const projectRequest = (name, id, accessToken, kind = "Organization") => request("POST", PROJECTS, { name, spec: { parent: { kind, id } } }, accessToken);
// The CLI's commands: New Project's (with project, a sub-project's: the parent by its id, since a path of NAMEs starts at
// the Organization) and New organization's, behind Show CLI command, and an Organization's. A typed name is one word.
export function commandOf(action, { name = "", org = "", project = "" } = {}) {
  const typed = name ? shellWord(name) : "<name>";
  const commands = {
    project: () => `nereus proj create ${typed} --parent ${project ? `project/${project}` : `organization/${org}`}`,
    organization: () => `nereus org create ${typed}`,
    get: () => `nereus organization get ${shellWord(name)}`,
    delete: () => `nereus organization delete ${shellWord(name)}`,
    admins: () => `nereus authorization binding list --role administrator --organization ${shellWord(name)} --by-user`,
  };
  return Object.hasOwn(commands, action) ? commands[action]() : "";
}

// New Project shows only on can-i's allowed: true.
export function mayCreateProject(found) {
  return Boolean(found && found.ok && found.body && found.body.allowed === true);
}

// New organization: can-i create tenancy/organizations at the instance (no owner), as the CLI and the home with no
// Organization ask it (ADR 0040: a binding at the instance gives the right, never a setting). Shown only on allowed: true.
export const organizationQuestion = { verb: "create", reef: "tenancy", kinds: "organizations" };
export const mayCreate = mayCreateProject;
// The body `nereus org create <name>` sends: the API makes its administrators team, the creator in it.
export const organizationRequest = (name, accessToken) => request("POST", ORGANIZATIONS, { name, spec: {} }, accessToken);

// The FAB's actions: New organization on the list, New Project on an opened Organization's Projects tab, each when
// can-i allows it. An Organization chosen on the list (chosen, #3509, owner's decision 3) puts New Project into it
// first, when can-i allows it there (project), then the list's New organization.
export function fabActions({ tab, org = null, project = false, organization = false, chosen = false }, texts) {
  if (!org) {
    const inside = chosen && project ? [{ id: "project", label: texts.newProject, icon: "add" }] : [];
    return [...inside, ...(organization ? [{ id: "organization", label: texts.newOrganization, icon: "add" }] : [])];
  }
  return project && tab === "projects" ? [{ id: "project", label: texts.newProject, icon: "add" }] : [];
}

// ---- Admin access (#3294): who holds administrator on the opened Organization, read-only.

// The route of `nereus authorization binding list --role administrator --organization <org> --by-user`.
export const HOLDERS = "/v1/authorization/holders";
export const holdersRequest = (org, accessToken) =>
  readRequest(`${HOLDERS}?role=administrator&owner=${encodeURIComponent(`organization/${org}`)}`, accessToken);

// A team's link: in the opened Organization's Teams tab when it is one of its own (own: the ids of its teams), else on
// the Teams screen.
const teamLink = (team, { org, own }) => (own.has(team.id) ? hashOf({ org, tab: "teams", item: team.id }) : teamHashOf(team.id));
const teamOf = (source) => (source && source.team && typeof source.team.id === "string" && ID.test(source.team.id) ? source.team : null);

// One source of a person's administrator, as their detail lists it: a team (linked), a direct binding, or the whole
// installation (never its binding or team).
function sourceOf(source, where, words) {
  if (source.at === "installation") {
    return { title: words.sourceInstallation, text: words.sourceEverywhere, href: null };
  }
  const team = teamOf(source);
  const text = [
    ...(team && typeof source.position === "string" ? [words.sourcePosition(source.position)] : []),
    words.sourceBinding(String(source.binding || "")),
    ...(source.at === "above" ? [words.sourceAbove] : []),
  ].join(", ");
  return team ? { title: String(team.name || team.id), text, href: teamLink(team, where) } : { title: words.sourceDirect, text, href: null };
}

// What a person's row says gives them administrator: via the teams, directly, the whole installation.
function viaLine(sources, words) {
  const teams = [...new Set(sources.map(teamOf).filter(Boolean).map((team) => String(team.name || team.id)))];
  return [
    ...(teams.length ? [words.viaTeams(teams)] : []),
    ...(sources.some((each) => each.at !== "installation" && !teamOf(each)) ? [words.viaDirectly] : []),
    ...(sources.some((each) => each.at === "installation") ? [words.viaEverywhere] : []),
  ].join(" · ");
}

// What the Admin access tab shows from the read (asked's answer; null while unread): the people, each once with their
// row's line and their detail's sources, the count line, the note that links the teams giving administrator here, and
// the footer; a 403 says who sees it, never an empty list that reads as nobody.
export function adminsOf(found, where, words) {
  const none = { people: null, refusal: null, summary: "", footer: "", empty: "", note: null };
  if (!found) {
    return none;
  }
  if (!found.ok) {
    return { ...none, refusal: found.status === 403 ? words.adminsForbidden : messageOf(found, words) };
  }
  const body = found.body || {};
  const owner = body.owner && typeof body.owner.name === "string" ? body.owner.name : where.org;
  const people = (Array.isArray(body.items) ? body.items : [])
    .filter((item) => item && typeof item.user === "string" && ID.test(item.user))
    .map((item) => {
      const sources = (Array.isArray(item.sources) ? item.sources : []).filter((each) => each && typeof each === "object");
      const meta = viaLine(sources, words);
      return { id: item.user, user: item.user, you: item.you === true, meta, line: [words.adminsOf(owner), meta].filter(Boolean).join(" · "), via: sources.map((each) => sourceOf(each, where, words)) };
    });
  const teams = (Array.isArray(body.teams) ? body.teams : []).filter((team) => team && typeof team.id === "string" && ID.test(team.id));
  return {
    people,
    refusal: null,
    summary: [words.adminsPeople(people.length), ...(teams.length ? [words.adminsTeams(teams.length)] : [])].join(" · "),
    footer: words.adminsFooter,
    empty: people.length ? "" : words.adminsNone(owner),
    note: teams.length
      ? { text: words.adminsNote(owner), links: teams.map((team) => ({ text: String(team.name || team.id), href: teamLink(team, where) })) }
      : { text: words.adminsNoTeam(owner), links: [] },
  };
}

// ---- The list and an opened Organization (#3327).

// The person's role in an Organization: administrator when one of their teams (GET /v1/me) is its administrators team,
// else member. No route answers a role per Organization; the Admin access tab (#3294) says who holds what.
export function roleOf(me, org) {
  const found = me && Array.isArray(me.organizations) ? me.organizations.find((each) => each && each.id === org) : null;
  const teams = found && Array.isArray(found.teams) ? found.teams : [];
  return teams.some((team) => team && team.name === ADMINISTRATORS && sameKind(team.owner, "Organization") && refId(team.owner) === org) ? "administrator" : "member";
}

// An Organization's Environments: those owned by it or by one of its Projects, or serving one of them (ADR 0041).
export function orgEnvironmentsOf(items, tree, org) {
  const inTree = new Set(tree.map((node) => node.id));
  const owned = (owner) => (sameKind(owner, "Organization") && refId(owner) === org) || (sameKind(owner, "Project") && inTree.has(refId(owner)));
  // A Rejected one is in no list, so in no count (#3327).
  return (Array.isArray(items) ? items : []).filter((item) => idOf(item) && (item.status || {}).phase !== "Rejected" && (owned((item.spec || {}).owner) || servedBy(item).some((id) => inTree.has(id))));
}

// An Organization's counts, from the lists read: its Projects at any depth, its teams (its own and its Projects'), its
// live Environments (null while unread or on an instance that serves none).
export function factsOf({ items, teams, envs }, org) {
  const tree = treeOf(items, org);
  return {
    projects: tree.length,
    teams: scopeOf(teams, { org, tree }).length,
    environments: Array.isArray(envs) ? orgEnvironmentsOf(envs, tree, org).filter((item) => isLive(envStateOf(item))).length : null,
  };
}

// An opened Organization's tabs, each with its count but Admin access (#3294 reads it); no Environments tab on an
// instance that serves none.
// The tab an opened Organization shows: its Environments only on an instance that serves them, else its Projects (#3327).
export function tabShown(tab, envsServed) {
  return tab === "environments" && !envsServed ? "projects" : tab;
}

export function openTabs(facts, words) {
  return OPEN_TABS.filter((id) => id !== "environments" || facts.environments !== null)
    .map((id) => (id === "admins" ? { id, label: words.tabs[id] } : { id, label: words.tabs[id], count: facts[id] }));
}

// The view's settings this screen keeps on the device (#3259), through deps.kept: the list's width beside the detail,
// the detail folded away, and the tree's order. Never a token, a name or anything the API answered.
export const KEPT = { width: "nereus.organizations.list-width", details: "nereus.organizations.details", sort: "nereus.organizations.sort", folds: "nereus.organizations.folds" };
export const ENVIRONMENTS = "/v1/environment/environments";

// Draws the section and answers { open(route), redraw(), declared(), tab(id), act(id), back() }. deps: doc, section,
// split (split.js), kit (actions.js: menu, sheet, field, checked, snack, terminal), icon(name), lang(), fetcher, token(),
// me() (GET /v1/me's answer now), readMe() (reads it again, throwing what fails), fresh() (renews a token about to expire), reloadMe(), current() (the bar's current Organization: its id or null), project() (the
// active Project's id or null), activate(id) (makes a Project the active one), anchor() (the shell's FAB), changed() (the
// shell draws its path and FAB again), focusBack() (the focus to the shell's back arrow), now(), kept ({ get(key),
// set(key, value or null) }: the view's settings on this device; none keeps nothing), newEnvironment(project, anchor) (the
// Environments' New environment, the Project chosen), openProject(id, from), openTeam(id, from) and
// openEnvironment(name, from) (those screens' Open, the back arrow returning to the hash from) and trail (back.js's stack).
export function organizationsScreen(deps) {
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
  const iconButton = (className, id, icon) => {
    const button = h("button", `nk-icon-action${className ? ` ${className}` : ""}`);
    button.type = "button";
    if (id) {
      button.id = id;
    }
    button.append(deps.icon(icon));
    return button;
  };
  const t = () => textOf(deps.lang());
  // admins: GET /v1/authorization/holders's answer (asked's), read once per load on the Admin access tab (#3294).
  const fresh = () => ({ items: null, teams: null, envs: null, envsServed: false, envsRefusal: null, refusals: {}, canProject: false, canOrg: false, reads: new Map(), hadReads: new Map(), admins: null, adminsAsked: false, org: null, at: null, missed: [], projectIn: new Map(), projectAsked: new Set() });
  const keptWidth = Number.parseInt(kept.get(KEPT.width) || "", 10);
  const state = {
    route: { org: null, tab: "organizations", item: null }, org: null, data: fresh(), loaded: false, gen: 0, busy: new Set(), listNotice: null,
    // closed: the views whose item was closed; focusOpen: the Organization whose Open takes the focus after back; focusBack: the shell's back arrow takes it after Open; opening:
    // a Project's or a team's Open pressed here ({ hash, role, id }), whose button takes the focus when its back arrow
    // returns to that hash (#3327); focusItem: that button, to focus on the next draw.
    closed: new Set(), focusOpen: null, focusBack: false, opening: null, focusItem: null,
    // What GET /v1/me does not say yet (#3750): the Organizations deleted here, whose ids never come back, and the names just
    // changed, held until it is read again.
    gone: new Set(), names: new Map(),
    // The view: the filter of each view, the folded Projects, the order, the list's width (null: the default), the detail
    // folded away and the dot of a row chosen meanwhile.
    ui: { query: new Map(), folded: new Set(), sort: sortOf(kept.get(KEPT.sort)), width: Number.isFinite(keptWidth) ? keptWidth : null, off: kept.get(KEPT.details) === "off", dot: false },
  };
  // What the shell's refresh line says (#3511, refresh.js); held: the item chosen when a read ended, { view, id }.
  // parts: the reads of this load still in flight, the lists' and the tab's own.
  Object.assign(state, { live: { on: false, updated: null, reading: false, failed: false }, held: null, parts: 0 });
  let pick = null;

  // ---- The frame, drawn once.
  const frameNode = h("div", "nk-split");
  frameNode.id = "org-split";
  frameNode.dataset.pane = "list";
  frameNode.dataset.tab = "organizations";
  const list = h("section", "nk-pane-list");
  list.id = "org-list";
  const head = h("div", "nk-pane-head");
  const summary = h("div", "nk-pane-summary");
  summary.id = "org-summary";
  const dot = h("span", "nk-dot");
  dot.setAttribute("aria-hidden", "true");
  dot.dataset.tone = "ok";
  const summaryTitle = h("b");
  summaryTitle.id = "org-title";
  const summaryLine = h("span", "nk-pane-summary-line");
  summaryLine.id = "org-line";
  // The detail folded away comes back from here, the top corner of the list that took its place.
  const show = iconButton("org-pane-button", "org-show", "side-navigation");
  show.setAttribute("aria-controls", "org-one");
  show.setAttribute("aria-expanded", "false");
  show.hidden = true;
  summary.append(dot, summaryTitle, summaryLine, show);
  const listNotice = h("p", "nk-notice");
  listNotice.id = "org-list-notice";
  listNotice.dataset.tone = "error";
  listNotice.setAttribute("role", "alert");
  const find = h("label", "nk-find");
  find.setAttribute("role", "search");
  const findIcon = h("span", "nk-find-icon");
  findIcon.setAttribute("aria-hidden", "true");
  findIcon.append(deps.icon("search"));
  const filter = h("input");
  filter.id = "org-filter";
  filter.type = "search";
  filter.autocomplete = "off";
  filter.spellcheck = false;
  find.append(findIcon, filter);
  const chips = h("div", "nk-chips");
  chips.id = "org-chips";
  chips.setAttribute("role", "group");
  const foldAll = h("button", "nk-chip");
  foldAll.type = "button";
  foldAll.id = "org-fold-all";
  const sortChip = h("button", "nk-chip org-sort");
  sortChip.type = "button";
  sortChip.id = "org-sort";
  sortChip.setAttribute("aria-haspopup", "menu");
  chips.append(foldAll, sortChip);
  head.append(summary, listNotice, find, chips);
  const rows = h("div", "nk-pane-rows");
  rows.id = "org-rows";
  list.append(head, rows);

  // The edge between the list and the detail resizes the list: a drag, the arrows, Home and End; a double-click resets it.
  const edge = h("div", "org-edge");
  edge.id = "org-edge";
  edge.setAttribute("role", "separator");
  edge.setAttribute("aria-orientation", "vertical");
  edge.setAttribute("aria-controls", "org-list");
  edge.setAttribute("aria-valuemin", String(LIST_WIDTH.min));
  edge.tabIndex = 0;

  const one = h("section", "nk-pane-item");
  one.id = "org-one";
  const nothing = h("div", "nk-nothing");
  nothing.id = "org-nothing";
  const nothingIcon = h("span", "nk-nothing-icon");
  nothingIcon.setAttribute("aria-hidden", "true");
  nothingIcon.append(deps.icon("apartment"));
  const nothingTitle = h("h2");
  const nothingLine = h("p");
  nothing.append(nothingIcon, nothingTitle, nothingLine);
  // The NDS's item header (#3514): the screen's pane button (folds the detail away) goes into the bar, before Close.
  const header = itemHeader(doc, {
    icon: deps.icon, tags: "projects-tags", own: "projects-actions",
    ids: { head: "org-head", name: "org-name", line: "org-item-line", facts: "org-facts", back: "org-back", close: "org-close" },
  });
  const { head: itemHead, tile, name: itemName, tags: itemTags, line, facts } = header;
  // On one pane the facts fold, each screen remembering its own (#3776).
  const fold = factsFold(doc, facts);
  const hide = iconButton("org-pane-button", "org-hide", "side-navigation");
  hide.setAttribute("aria-controls", "org-one");
  hide.setAttribute("aria-expanded", "true");
  const hideWord = h("span", "nk-bar-word");
  hide.append(hideWord);
  header.pane(hide);
  const body = h("div", "nk-item-body");
  body.id = "org-body";
  const main = h("div", "nk-item-main");
  main.id = "org-main";
  body.append(main);
  one.append(nothing, itemHead, header.bar, body);
  frameNode.append(list, edge, one);
  section.replaceChildren(frameNode);

  const frame = split.splitFrame(frameNode, {
    words: () => ({ widen: t().widen, narrow: t().narrow }),
    onClose: () => closeItem(),
    onLayout: () => draw(),
  });

  const go = (hash) => {
    if (doc.defaultView.location.hash === hash) {
      draw();
    } else {
      doc.defaultView.location.hash = hash;
    }
  };
  const viewKey = () => `${state.route.org || ""}/${state.route.tab}`;
  const closeItem = () => {
    state.closed.add(viewKey());
    go(hashOf({ org: state.route.org, tab: state.route.tab }));
  };
  // Live or Expired tapped: that list, with its first item where the list chooses one.
  const statuses = envStatus(doc, chips, () => {
    state.closed.delete(viewKey());
    if (state.route.item) {
      go(hashOf({ tab: state.route.tab, org: state.route.org }));
    } else {
      draw();
    }
  });
  const anchor = (fallback) => (fallback && fallback.isConnected ? fallback : (deps.anchor && deps.anchor()) || section);

  // ---- What the screen shows, from the lists read.
  const token = () => deps.token();
  const ask = (sent, wait = READ_FOR) => asked(deps.fetcher, sent, wait);
  // The Organization chosen on the list (#3509), and whether New Project may go into it: can-i asked again on each load,
  // the last answer kept meanwhile (a reload never drops the dial to New organization alone), fail closed until the
  // first answer. data-project-in says it answered for the chosen one (yes or no; "" while first asked), for a test.
  const chosenOrg = () => (!state.route.org && pick && pick.org ? pick.org : null);
  const mayProjectIn = (org) => Boolean(org) && state.data.projectIn.get(org.id) === true;
  const markProjectIn = (org) => {
    const known = org ? state.data.projectIn.get(org.id) : undefined;
    section.dataset.projectIn = known === true ? "yes" : known === false ? "no" : "";
  };
  const askProjectIn = (org) => {
    const data = state.data;
    markProjectIn(org);
    if (!org || !state.loaded || data.projectAsked.has(org.id)) {
      return;
    }
    data.projectAsked.add(org.id);
    ask(canIRequest(projectQuestion(org.id), token()), CHECK_FOR).then((found) => {
      if (state.data === data) {
        data.projectIn.set(org.id, mayCreateProject(found));
        markProjectIn(chosenOrg());
        // Only the shell's FAB follows: the screen draws nothing again, so the focus stays where it is.
        if (deps.changed) {
          deps.changed();
        }
      }
    }, () => {});
  };
  const all = () => organizationsOf(deps.me()).filter((each) => !state.gone.has(each.id)).map((each) => ({ ...each, name: state.names.get(each.id) || each.name }));
  const organization = () => all().find((each) => each.id === state.org) || null;
  const orgName = () => (organization() || { name: state.org || "" }).name;
  const current = () => (deps.current ? deps.current() : null);
  // The active Project shows only in the bar's current Organization.
  const active = () => (state.org && state.org === current() && deps.project ? deps.project() : null);
  const projects = () => (state.data.items && state.org ? treeOf(state.data.items, state.org) : []);
  const byId = (id) => projects().find((node) => node.id === id) || null;
  const counts = () => countsOf(projects(), state.data.envs, state.data.teams);
  const query = () => state.ui.query.get(viewKey()) || "";
  const factsFor = (org) => factsOf({ items: state.data.items, teams: state.data.teams, envs: state.data.envs }, org);
  const teamsHere = () => (state.org && state.data.teams ? scopeOf(state.data.teams, { org: state.org, tree: projects() }).sort((a, b) => a.name.localeCompare(b.name, "en") || a.id.localeCompare(b.id)) : []);
  const envsHere = () => (state.org && state.data.envs
    ? orgEnvironmentsOf(state.data.envs, projects(), state.org).map(envRowOf).sort((a, b) => a.name.localeCompare(b.name, "en"))
    : []);
  // A team's members: while they are read again, the ones read before (#3511).
  const readOf = (team) => state.data.reads.get(team.id) || state.data.hadReads.get(team.id);
  const membersOfTeam = (team) => {
    const read = readOf(team);
    return read && read.ok ? read.members : [];
  };
  // Admin access as the tab shows it (#3294): the people read, the Organization's own teams linked into its Teams tab.
  const adminsShown = () => adminsOf(state.data.admins, { org: state.org, own: new Set(teamsHere().map((team) => team.id)) }, t());
  const matches = (typed, ...texts) => !typed || texts.some((each) => String(each || "").toLowerCase().includes(typed));

  // The rows of the view shown, filtered, each { id, ... }: on the Projects tab a Project the filter hides still opens by
  // its URL.
  function rowsNow() {
    const typed = query().trim().toLowerCase();
    const tab = state.route.tab;
    if (!state.route.org) {
      return all().filter((org) => matches(typed, org.name)).map((org) => ({ id: org.id, org }));
    }
    if (tab === "projects") {
      const shown = treeRows(projects(), { query: typed, folded: state.ui.folded, sort: state.ui.sort, counts: counts() });
      return [...shown.map((row) => ({ id: row.id, project: byId(row.id), row })), ...projects().filter((node) => !shown.some((row) => row.id === node.id)).map((node) => ({ id: node.id, project: node, hidden: true }))];
    }
    if (tab === "teams") {
      return teamsHere().filter((team) => matches(typed, team.name, leadOf(membersOfTeam(team)), nodePathOf(team.owner, projects(), orgName()))).map((team) => ({ id: team.id, team }));
    }
    if (tab === "environments") {
      return statuses.rows(viewKey(), envsHere(), state.route.item, (env) => envMatches(env, typed, projects(), itemTextOf(deps.lang())));
    }
    if (tab === "admins") {
      return (adminsShown().people || []).filter((person) => matches(typed, person.user, person.meta)).map((person) => ({ id: person.id, person }));
    }
    return [];
  }

  const choose = () => {
    if (!state.data.items) {
      return null;
    }
    const found = rowsNow();
    const first = !state.closed.has(viewKey()) && frame.first();
    // An Environment the list chose that ended meanwhile stays open, out of the list (#3586).
    const stays = first && found.find((each) => each.hidden && each.env);
    const ids = found.filter((each) => !each.hidden || each.id === state.route.item || each === stays).map((each) => each.id);
    // The first item the list chose by itself stays chosen when a read puts another one first (#3511).
    const held = stays ? stays.id : first && state.held && state.held.view === viewKey() && ids.includes(state.held.id) ? state.held.id : null;
    const id = pickOf(ids, state.route.item || held, first);
    return id ? found.find((each) => each.id === id) : null;
  };

  // ---- Reading.
  // The shell draws its refresh line again, while this screen is the one shown.
  const changed = () => {
    if (deps.changed && !section.hidden) {
      deps.changed();
    }
  };

  // Draws what a read brought, the focus staying on the control it was on (#3511).
  const redraw = () => keepFocus(frameNode, draw);

  // The line says Updating until every part is in; its time is the lists', so a tab opened later never moves it.
  const settle = (gen) => {
    if (gen !== state.gen) {
      return;
    }
    state.parts -= 1;
    if (state.parts <= 0) {
      const { missed, at } = state.data;
      const failed = missed.some((found) => found.status === 401) ? "ended" : missed.length > 0;
      state.live = { ...state.live, reading: false, failed, updated: failed ? state.live.updated : at };
      changed();
    }
  };

  // The teams' members (their lead and count) on an opened Organization's Teams tab, each read once per load.
  const teamsWanted = (data) => (state.org && state.route.tab === "teams" && data.teams ? scopeOf(data.teams, { org: state.org, tree: projects() }).filter((team) => !data.reads.has(team.id)) : []);
  async function readTeams(data, gen) {
    const wanted = teamsWanted(data);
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
    await drawn(gen);
  }

  // Who holds administrator on the opened Organization, on its Admin access tab, read once per load (#3294).
  const adminsWanted = (data) => Boolean(state.org) && state.route.tab === "admins" && !data.adminsAsked;
  async function readAdmins(data, gen) {
    data.adminsAsked = true;
    const found = await ask(holdersRequest(state.org, token()));
    if (gen === state.gen) {
      if (lost(found)) {
        data.missed.push(found);
      }
      data.admins = data.admins && lost(found) ? data.admins : found;
    }
    await drawn(gen);
  }

  async function drawn(gen) {
    await released(doc);
    if (gen === state.gen) {
      redraw();
    }
  }

  // What the tab shown reads for itself, nothing when it was read since the last load.
  function readTab(data, gen) {
    const parts = [teamsWanted(data).length > 0 && readTeams, adminsWanted(data) && readAdmins].filter(Boolean);
    if (!parts.length) {
      return;
    }
    state.parts += parts.length;
    state.live = { ...state.live, reading: true };
    changed();
    for (const part of parts) {
      part(data, gen).then(() => settle(gen), (error) => {
        state.data.missed.push({});
        settle(gen);
        throw error;
      });
    }
  }

  // Reads everything the screen shows; the skeleton only on its first read. A read that a newer one overtook is dropped.
  // What a failed read would have brought stays from the read before, and the refresh line says it failed (#3511, NDS RL3
  // and RL5).
  async function load({ skeleton = false } = {}) {
    const gen = ++state.gen;
    if (skeleton) {
      state.data = fresh();
      state.loaded = false;
      split.loading(frameNode, true);
      draw();
    }
    const was = { data: state.data, loaded: state.loaded, live: state.live };
    state.live = { ...state.live, reading: true };
    state.parts = 1;
    changed();
    try {
      await readLists(gen, state.org);
    } catch (error) {
      // What it read cannot be drawn: the lists as they were and their time, said as a failure, never Updating for good.
      if (gen === state.gen) {
        state.gen += 1;
        // Its parts never settle now: a tab opened next counts its own alone.
        Object.assign(state, was, { parts: 0, live: { ...was.live, reading: false, failed: true } });
        changed();
      }
      throw error;
    }
  }

  // The Organizations are GET /v1/me's: read again too, or the line would date a list nothing read.
  const readMe = () => asked(async () => {
    try {
      await deps.readMe();
      return { ok: true, status: 200, json: async () => ({}) };
    } catch (error) {
      return { ok: false, status: error.status || 500, json: async () => ({}) };
    }
  }, {}, READ_FOR);

  async function readLists(gen, org) {
    if (deps.fresh) {
      await deps.fresh();
    }
    const [projectsFound, teamsFound, envsFound, canOrg, canProject, meFound] = await Promise.all([
      ask(readRequest(PROJECTS, token())),
      ask(readRequest(TEAMS, token())),
      ask(readRequest(ENVIRONMENTS, token())),
      ask(canIRequest(organizationQuestion, token()), CHECK_FOR),
      org ? ask(canIRequest(projectQuestion(org), token()), CHECK_FOR) : Promise.resolve(null),
      deps.readMe ? readMe() : Promise.resolve({ ok: true }),
    ]);
    await released(doc);
    if (gen !== state.gen) {
      return;
    }
    const old = state.data;
    const data = {
      ...fresh(), org, missed: [projectsFound, teamsFound, envsFound, meFound].filter(lost),
      hadReads: new Map([...old.hadReads, ...[...old.reads].filter(([, read]) => read)]), admins: old.org === org ? old.admins : null,
      // The answers for the Organizations chosen on the list, kept while asked again (#3509).
      projectIn: new Map(old.projectIn),
    };
    const words = t();
    const stays = (found) => Boolean(old.items) && lost(found);
    data.items = projectsFound.ok && Array.isArray(projectsFound.body.items) ? projectsFound.body.items : stays(projectsFound) ? old.items : [];
    data.teams = teamsFound.ok && Array.isArray(teamsFound.body.items) ? teamsFound.body.items : stays(teamsFound) ? old.teams : [];
    // Why a list is empty stays with it: a lost read after a refusal, or after another lost one, is no "none".
    const refusalOf = (found, before) => (found.ok ? null : stays(found) ? before : messageOf(found, words));
    data.refusals = { projects: refusalOf(projectsFound, old.refusals.projects), teams: refusalOf(teamsFound, old.refusals.teams) };
    data.canOrg = mayCreate(canOrg);
    data.canProject = mayCreateProject(canProject);
    // The Environments: an instance that serves no environment Reef (404, ReefMissing) shows none; any other failure
    // says so on the Environments tab, never as none.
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
    if (meFound.ok) {
      state.names.clear();
    }
    data.at = Date.now();
    redraw();
    split.loading(frameNode, false);
    readTab(data, gen);
    settle(gen);
    // An opened Organization the person is no longer in gives way to the list; the screen left meanwhile moves nobody, and
    // open() asks the same on the way back.
    if (!section.hidden && goneOf({ org: state.org }, all())) {
      go(hashOf({}));
    }
  }

  // ---- Writing: New Project and New organization, one call at a time, a refusal in the list's notice, then the lists
  // again. The action stays busy until the lists are read again. A write with no answer (a deadline, a dropped call) reads
  // them too: the API may have applied it.
  async function write(key, sent) {
    if (state.busy.has(key)) {
      return null;
    }
    state.busy.add(key);
    state.listNotice = null;
    draw();
    try {
      const found = await ask(sent, ACT_FOR);
      if (!found.ok) {
        // No status: the call did not answer in time or never came back, and the server may have applied it.
        if (found.status === undefined) {
          await load();
        }
        state.listNotice = messageOf(found, t());
        return null;
      }
      await load();
      return found.body;
    } finally {
      state.busy.delete(key);
      draw();
    }
  }

  // GET /v1/me again after what can change the person's Organizations: the bar's context (#3292) and the menu follow it;
  // an opened Organization the person is no longer in gives way to the list, unless they left the screen meanwhile.
  async function reloadMe() {
    if (!deps.reloadMe) {
      return;
    }
    try {
      await deps.reloadMe();
    } catch {
      return;
    }
    if (!section.hidden && goneOf({ org: state.org }, all())) {
      go(hashOf({}));
    } else {
      redraw();
    }
  }

  // The name sheet (project-form.js) of New Project and New organization: the name typed, or null when cancelled.
  const named = (from, spec) => nameSheet(anchor(from), { doc, kit, lang: deps.lang() }, { cli: t().cli, ...spec });

  async function newProject(from, into = null) {
    const words = formTextOf(deps.lang());
    if (state.busy.has("project")) {
      return;
    }
    // The Organization the sheet was opened for (the opened one, or the one chosen on the list, #3509): a hash change
    // while it is open never moves the Project.
    const org = into ? into.id : state.org;
    const orgShown = into ? into.name : orgName();
    const name = await named(from, { title: words.projectIn(orgShown), label: words.projectName, help: words.nameHint, command: (typed) => commandOf("project", { name: typed, org }) });
    if (!name) {
      return;
    }
    const answer = await write("project", projectRequest(name, org, token()));
    if (answer) {
      kit.snack(anchor(from), t().created);
      await reloadMe();
      // The id the API answered; else the Organization's own Project of that name, never a sub-project's namesake.
      const id = typeof answer.id === "string" ? answer.id : "";
      const made = state.org === org && projects().find((each) => (id ? each.id === id : each.parent === null && each.name === name));
      // From the list (#3509) the Organization is not open, so its Projects are not read here: the API's id opens it.
      const opens = made ? made.id : into && id ? id : "";
      if (opens) {
        state.closed.delete(viewKey());
        go(hashOf({ org, tab: "projects", item: opens }));
      }
    }
  }

  async function newOrganization(from) {
    const words = t();
    if (state.busy.has("organization")) {
      return;
    }
    const name = await named(from, { title: words.newOrganization, label: words.organizationName, help: words.orgNameHint, command: (typed) => commandOf("organization", { name: typed }) });
    if (!name) {
      return;
    }
    const answer = await write("organization", organizationRequest(name, token()));
    if (answer) {
      kit.snack(anchor(from), t().orgCreated);
      await reloadMe();
      // The new Organization chosen on the list, once GET /v1/me lists it.
      const id = typeof answer.id === "string" ? answer.id : "";
      const made = all().find((each) => (id ? each.id === id : each.name === name));
      if (made && !state.route.org) {
        state.closed.delete(viewKey());
        go(hashOf({ item: made.id }));
      }
    }
  }

  // ---- Drawing: the rows and items of an opened Organization are the Projects screen's (projects.js itemsOf).
  const items = itemsOf(deps, { tile, itemName, itemTags, line, act: header.act, facts, main }, () => ({
    tree: projects(), org: state.org, orgName: orgName(), counts: counts(), active: active(), envsServed: state.data.envsServed, activate: Boolean(deps.activate),
    newEnvironment: Boolean(deps.newEnvironment), members: membersOfTeam, read: readOf, mayEdit: (id) => editor.may(id), mayDelete: (id) => deleter.may(id),
  }));
  const { rowButton, envRow, letters, activeTag, fact, filled, projectMeta, projectSwipes } = items;
  const currentTag = (words) => h("span", "projects-active", words.current);
  const roleWords = (org, words) => words.roles[roleOf(deps.me(), org)];

  function drawTree(found, words) {
    const numbers = counts();
    const swipes = projectSwipes(projectAct);
    const chosen = pick ? pick.id : null;
    const typed = query().trim();
    const column = folds(projects());
    kept.set(KEPT.folds, column ? "1" : null);
    return treeNodes(doc, found.map((each) => {
      const row = rowButton(each.id, "project", letters(each.row.name), each.row.name, projectMeta(words, numbers.get(each.id)), each.id === chosen, each.id === active() ? activeTag(itemTextOf(deps.lang())) : null);
      if (!each.row.match) {
        row.setAttribute("data-dim", "");
      }
      return {
        id: each.id, depth: each.row.depth, row: swipes(row, each.id),
        fold: each.row.kids ? { open: each.row.open, label: each.row.open ? words.collapseOne(each.row.name) : words.expandOne(each.row.name), disabled: Boolean(typed) } : null,
      };
    }), { column });
  }

  function drawList(words) {
    const tab = state.route.tab;
    const opened = Boolean(state.route.org);
    summaryTitle.textContent = opened ? orgName() : words.organizations;
    const shownFacts = opened && state.data.items ? factsFor(state.org) : null;
    const admins = opened && tab === "admins" ? adminsShown() : null;
    summaryLine.textContent = !state.data.items ? "—" : admins ? admins.summary || "—" : opened ? `${words.projectCount(shownFacts.projects)} · ${words.teamCount(shownFacts.teams)}` : words.orgCount(all().length);
    const message = state.listNotice || state.data.refusals.projects || state.data.refusals.teams || (opened && tab === "environments" ? state.data.envsRefusal : null);
    listNotice.textContent = message || "";
    listNotice.hidden = !message;
    find.hidden = false;
    filter.placeholder = words.filter[tab] || "";
    filter.setAttribute("aria-label", words.filter[tab] || "");
    filter.value = query();
    // Collapse all and Sort belong to the tree, Live and Expired to the Environments.
    const isEnvs = opened && tab === "environments";
    chips.hidden = !opened || (tab !== "projects" && !isEnvs);
    foldAll.hidden = isEnvs;
    sortChip.hidden = isEnvs;
    chips.setAttribute("aria-label", isEnvs ? itemTextOf(deps.lang()).status : words.sortBy);
    statuses.draw(isEnvs ? viewKey() : null, envsHere(), state.route.item, itemTextOf(deps.lang()));
    foldAll.textContent = state.ui.folded.size ? words.expandAll : words.collapseAll;
    const field = words.fields[state.ui.sort.key];
    sortChip.replaceChildren(h("span", "", words.sortChip(field)), deps.icon(state.ui.sort.dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sortChip.setAttribute("aria-label", words.sortLabel(field, words.dirs[state.ui.sort.dir]));
    sortChip.title = sortChip.getAttribute("aria-label");
    if (!state.data.items) {
      // The skeleton's rows: placeholder words, every box at its size.
      rows.replaceChildren(...["payments", "checkout", "platform"].map((name) => {
        const row = rowButton(name, "placeholder", letters(name), name, words.teamCount(1), false);
        row.setAttribute("aria-hidden", "true");
        row.inert = true;
        return opened && tab === "projects" ? treeNodes(doc, [{ id: name, row }], { column: kept.get(KEPT.folds) === "1" })[0] : row;
      }));
      return;
    }
    if (admins) {
      drawAdmins(admins, words);
      return;
    }
    const chosen = pick ? pick.id : null;
    const typed = query().trim();
    const found = rowsNow().filter((each) => !each.hidden);
    let nodes = [];
    if (!opened) {
      nodes = found.map((each) => {
        const numbers = factsFor(each.id);
        const meta = [words.youAre(roleWords(each.id, words)), words.projectCount(numbers.projects), words.teamCount(numbers.teams), ...(numbers.environments === null ? [] : [words.envCount(numbers.environments)])].join(" · ");
        const row = rowButton(each.id, "organization", deps.icon("apartment"), each.org.name, meta, each.id === chosen, each.id === current() ? currentTag(words) : null);
        // Its row swipes to what its item offers (#3430): Edit and Delete for who may (#3750), Open for everyone.
        return swipeRow(doc, row, [
          ...(orgEditor.may(each.id) ? [{ id: "edit", label: editTextOf(deps.lang()).edit, icon: "edit" }] : []),
          { id: "open-org", label: words.open, icon: "chevron-right" },
          ...(orgDeleter.may(each.id) ? [{ id: "delete", label: deleteTextOf(deps.lang()).remove, icon: "delete", danger: true }] : []),
        ], (picked, from, back) => orgAct(picked, each.id, back));
      });
    } else if (tab === "projects") {
      nodes = drawTree(found, words);
    } else if (tab === "teams") {
      nodes = found.map((each) => {
        const members = membersOfTeam(each.team);
        const lead = leadOf(members);
        const meta = [nodePathOf(each.team.owner, projects(), orgName()), lead ? words.lead(lead) : words.noLead, words.memberCount(members.length)].join(" · ");
        return rowButton(each.id, "team", deps.icon("groups"), each.team.name, meta, each.id === chosen);
      });
    } else {
      nodes = found.map((each) => envRow(each.id, each.env, each.id === chosen));
    }
    if (!found.length) {
      const none = opened && tab === "projects" ? words.noProjectMatch : words.noMatch;
      nodes.push(h("p", "nk-pane-none", typed ? none(typed) : (isEnvs && statuses.none(viewKey(), envsHere(), state.route.item, itemTextOf(deps.lang()))) || words.none[opened ? tab : "organizations"](orgName())));
    }
    rows.replaceChildren(...nodes);
    swipeList(rows).hint(viewKey());
  }

  // The list's width and the detail folded away, side by side only.
  function drawPanes(words) {
    const two = frame.two();
    const off = two && state.ui.off;
    frameNode.toggleAttribute("data-details-off", off);
    one.inert = off;
    show.hidden = !off;
    show.toggleAttribute("data-dot", off && state.ui.dot);
    const label = off && state.ui.dot ? words.showNew : words.show;
    show.setAttribute("aria-label", words.show);
    show.title = label;
    hideWord.textContent = words.hide;
    hide.title = words.hide;
    hide.hidden = !two;
    const width = listWidthOf(state.ui.width ?? LIST_WIDTH.base, frameNode.clientWidth);
    frameNode.style.setProperty("--org-list", `${width}px`);
    edge.hidden = !two || off || frameNode.hasAttribute("data-wide");
    edge.setAttribute("aria-label", words.edge);
    edge.title = words.edge;
    edge.setAttribute("aria-valuemax", String(listWidthOf(Infinity, frameNode.clientWidth)));
    edge.setAttribute("aria-valuenow", String(width));
  }

  // An Organization's item: its counts, Open (filled, first), Edit and Delete for who may, its command and one line; no link
  // cards.
  function organizationItem(org, words) {
    const numbers = factsFor(org.id);
    tile.replaceChildren(deps.icon("apartment"));
    itemName.textContent = org.name;
    itemTags.replaceChildren(...(org.id === current() ? [currentTag(words)] : []));
    line.textContent = words.orgLine(roleWords(org.id, words));
    const open = filled(words.open, "open-org");
    open.dataset.id = org.id;
    open.dataset.icon = "arrow-forward";
    open.title = words.openTitle(org.name);
    const own = (role, text, title) => {
      const button = items.outlined(text, role, role);
      button.dataset.id = org.id;
      button.setAttribute("aria-label", title);
      button.title = title;
      return button;
    };
    const parts = [];
    if (orgEditor.may(org.id)) {
      const texts = editTextOf(deps.lang());
      parts.push(own("edit", texts.edit, texts.editOf(org.name)));
    }
    if (orgDeleter.may(org.id)) {
      const texts = deleteTextOf(deps.lang());
      const remove = own("delete", texts.remove, texts.removeOf(org.name));
      remove.dataset.tone = "error";
      parts.push(remove);
    }
    header.act({ item: org.id, primary: [open], secondary: parts, command: kit.commandButton(doc, commandOf("get", { name: org.name }), { compact: true, words: words.cli }) });
    facts.replaceChildren(
      fact(words.facts.projects, String(numbers.projects)),
      fact(words.facts.teams, String(numbers.teams)),
      ...(state.data.envsServed ? [fact(words.facts.environments, numbers.environments === null ? "—" : String(numbers.environments))] : []),
    );
    main.replaceChildren(h("p", "muted projects-rule", words.openLine(org.name)));
  }

  const linkTo = (text, href) => {
    const link = h("a", "nk-table-link", text);
    link.href = href;
    // A team of another Organization's or a Project's opens on the Teams screen: back returns here (#3513).
    deps.trail.link(link, () => here());
    return link;
  };
  const youChip = (words) => h("span", "projects-active", words.adminsYou);

  // Admin access's list (#3294): one row per person (a round avatar, the User, "you", via what), the note that links the
  // teams giving administrator here and the footer; while read, refused or empty, one line, never an empty list.
  function drawAdmins(admins, words) {
    const typed = query().trim();
    const chosen = pick ? pick.id : null;
    if (!admins.people || !admins.people.length) {
      rows.replaceChildren(h("p", "nk-pane-none", admins.refusal || admins.empty || words.adminsReading));
      return;
    }
    const found = rowsNow();
    const nodes = found.map((each) => {
      const row = rowButton(each.id, "admin", h("span", "", lettersOf(each.person.user)), each.person.user, each.person.meta, each.id === chosen, each.person.you ? youChip(words) : null);
      return row;
    });
    if (!found.length) {
      nodes.push(h("p", "nk-pane-none", words.noMatch(typed)));
    }
    const note = h("p", "org-admins-note");
    note.append(doc.createTextNode(`${admins.note.text}${admins.note.links.length ? " " : ""}`));
    admins.note.links.forEach((each, index) => {
      if (index) {
        note.append(doc.createTextNode(", "));
      }
      note.append(linkTo(each.text, each.href));
    });
    nodes.push(note, h("p", "org-admins-note", admins.footer));
    rows.replaceChildren(...nodes);
  }

  // A person's detail on Admin access (#3294): what gives them administrator, each source a row, a team's a link to it.
  function adminItem(person, words) {
    tile.replaceChildren(h("span", "", lettersOf(person.user)));
    itemName.textContent = person.user;
    itemTags.replaceChildren(...(person.you ? [youChip(words)] : []));
    line.textContent = person.line;
    header.act({ command: kit.commandButton(doc, commandOf("admins", { name: orgName() }), { compact: true, words: words.cli }) });
    facts.replaceChildren(fact(words.adminsThrough, words.adminsSources(person.via.length)));
    const card = h("section", "nk-card");
    const sources = h("ul", "nk-list");
    sources.setAttribute("aria-label", words.adminsWhere(person.via.length));
    sources.append(...person.via.map((each) => {
      const item = h("li");
      const row = each.href ? linkTo("", each.href) : h("div");
      row.className = "nk-row";
      const icon = h("span", "nk-row-icon");
      icon.setAttribute("aria-hidden", "true");
      icon.append(deps.icon(each.href ? "groups" : "shield"));
      const text = h("span", "nk-row-text");
      text.append(h("span", "nk-row-title", each.title), h("span", "nk-row-line", each.text));
      row.append(icon, text);
      item.append(row);
      return item;
    }));
    card.append(h("h3", "nk-card-title", words.adminsWhere(person.via.length)), sources, h("p", "nk-item-line", words.adminsRule(person.user)));
    main.replaceChildren(card);
  }

  function drawItem(words) {
    const tab = state.route.tab;
    nothing.hidden = Boolean(pick);
    itemHead.hidden = !pick;
    body.hidden = !pick;
    list.setAttribute("aria-label", words.list);
    one.setAttribute("aria-label", words.item);
    header.say({ close: words.close, back: words.returns[state.route.org ? tab : "organizations"] });
    if (!pick) {
      nothingTitle.textContent = state.route.org ? orgName() : words.organizations;
      nothingLine.textContent = words.nothingLine[state.route.org ? tab : "organizations"];
      return;
    }
    const itemWords = itemTextOf(deps.lang());
    if (pick.org) {
      organizationItem(pick.org, words);
    } else if (pick.env) {
      items.environmentItem(pick.env, itemWords);
    } else if (pick.team) {
      items.teamItem(pick.team, itemWords);
    } else if (pick.person) {
      adminItem(pick.person, words);
    } else {
      items.projectItem(pick.project, itemWords);
    }
  }

  function draw() {
    const words = t();
    // An opened Organization on an Environments tab the instance does not serve: its Projects (#3327).
    if (state.loaded && state.route.org && tabShown(state.route.tab, state.data.envsServed) !== state.route.tab) {
      state.route = { org: state.route.org, tab: tabShown(state.route.tab, state.data.envsServed), item: null };
      doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf(state.route));
    }
    pick = choose();
    statuses.opened(viewKey(), pick && pick.env ? pick.id : null);
    askProjectIn(chosenOrg());
    frameNode.dataset.tab = state.route.tab;
    frame.set({ chosen: Boolean(pick) });
    drawPanes(words);
    drawList(words);
    drawItem(words);
    fold.set(!frame.two());
    if (deps.changed) {
      deps.changed();
    }
    // Focus after Open goes to the shell's back arrow, once the shell shows it; after back, to the item's Open.
    if (state.focusBack && state.route.org && deps.focusBack) {
      state.focusBack = false;
      deps.focusBack();
    }
    if (state.focusOpen && state.loaded && !state.route.org) {
      const target = one.querySelector(`[data-role="open-org"][data-id="${CSS.escape(state.focusOpen)}"]`);
      state.focusOpen = null;
      if (target) {
        target.focus({ preventScroll: true });
      }
    }
    if (state.focusItem && state.loaded) {
      const { role, id } = state.focusItem;
      const target = one.querySelector(`[data-role="${role}"][data-${{ open: "project", "open-team": "team", "env-screen": "env" }[role]}="${CSS.escape(id)}"]`);
      state.focusItem = null;
      if (target) {
        target.focus({ preventScroll: true });
      }
    }
    deleter.refocus();
    orgDeleter.refocus();
  }

  // ---- A Project's Edit (#3723) and Delete (#3722) on the Projects tab, the Projects screen's own.
  const projectScreen = {
    send: ask, canI: (question) => ask(canIRequest(question, token()), CHECK_FOR), gen: () => state.gen, org: () => state.org, active,
    node: byId, tree: projects, orgName, rowsNode: rows, one, filter, anchor, draw, load,
    path: (id) => {
      const tree = new Map(projects().map((node) => [node.id, node]));
      const path = [];
      for (let node = tree.get(id); node; node = tree.get(node.parent)) {
        path.unshift(node.id);
      }
      return path;
    },
    command: (id) => itemCommandOf("delete", { path: commandPath(id) }),
    cli: () => t().cli,
    rows: () => rowsNow().filter((each) => !each.hidden).map((each) => each.id),
    chosen: () => (pick && pick.project ? pick.id : null),
    redraw: () => released(doc).then(redraw),
    drop: (id) => {
      state.data.items = state.data.items.filter((item) => ((item || {}).metadata || {}).name !== id);
    },
    leave: (id) => {
      state.closed.add(viewKey());
      if (state.route.item === id) {
        state.route = { ...state.route, item: null };
        deps.trail.up(hashOf(state.route));
      }
    },
    open: (id, tab) => {
      state.opening = { hash: here(), role: "open", id };
      deps.openProject(id, here(), tab);
    },
    reloadMe,
  };
  const commandPath = (id) => commandPathOf(projects(), id, { id: state.org, name: orgName() });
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
    parent: (id) => parentOf(projects(), id, { id: state.org, name: orgName() }),
    read: (id, wait) => ask(readRequest(`${PROJECTS}/${encodeURIComponent(id)}`, token()), wait),
    changed: (id, item) => {
      state.data.items = state.data.items.map((each) => (idOf(each) === id ? item : each));
      if (!section.hidden) {
        redraw();
      }
      readAnew();
    },
  });

  // ---- An Organization's own, on the list (#3750).
  const orgScreen = {
    ...projectScreen,
    kind: "organization",
    // The list is the instance's, never one Organization's, and none of it is under another or the active one.
    org: () => "", active: () => null, path: () => [], tree: all, orgName: () => "",
    node: (id) => all().find((each) => each.id === id) || null,
    command: (id) => commandOf("delete", { name: orgScreen.node(id).name }),
    rows: () => (state.route.org ? [] : projectScreen.rows()),
    chosen: () => (pick && pick.org ? pick.id : null),
    drop: (id) => {
      state.gone.add(id);
    },
    open: (id, tab) => openOrganization(id, tab),
  };
  const orgDeleter = projectDeleter(deps, orgScreen);
  const orgEditor = nodeEditor(deps, {
    ...orgScreen,
    command: (id, name) => shellWord(name),
    // GET /v1/me says no more of it than this.
    item: (id) => orgScreen.node(id) && { metadata: { name: id }, spec: { name: orgScreen.node(id).name } },
    parent: () => null,
    read: (id, wait) => ask(readRequest(`${ORGANIZATIONS}/${encodeURIComponent(id)}`, token()), wait),
    changed: (id, item) => {
      state.names.set(id, item.spec.name);
      if (!section.hidden) {
        redraw();
      }
      readAnew();
    },
  });

  // ---- Events.
  // Where back returns from an item's Open: this view, its item and its filter (kept per view in state.ui.query).
  const here = () => hashOf({ org: state.route.org, tab: state.route.tab, item: state.route.item || (pick ? pick.id : null) });
  const keepWidth = (width) => {
    state.ui.width = width;
    kept.set(KEPT.width, width === null ? null : String(width));
    drawPanes(t());
  };
  rows.addEventListener("click", (event) => {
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
    // Chosen while the detail is folded away: it stays away, and its button says something new waits.
    if (state.ui.off && frame.two()) {
      state.ui.dot = true;
    }
    split.settle(one);
    go(hashOf({ org: state.route.org, tab: state.route.tab, item: row.dataset.id }));
  });
  filter.addEventListener("input", () => {
    state.ui.query.set(viewKey(), filter.value);
    draw();
  });
  foldAll.addEventListener("click", () => {
    if (state.ui.folded.size) {
      state.ui.folded.clear();
    } else {
      state.ui.folded = new Set(projects().filter((node) => projects().some((each) => each.parent === node.id)).map((node) => node.id));
    }
    draw();
  });
  sortChip.addEventListener("click", async () => {
    const words = t();
    const now = state.ui.sort;
    const picked = await kit.menu(sortChip, sortMenu(SORTS, now, words));
    if (!picked) {
      return;
    }
    // The field chosen again reverses the order; another field starts ascending.
    state.ui.sort = nextSort(now, picked);
    kept.set(KEPT.sort, `${state.ui.sort.key}:${state.ui.sort.dir}`);
    draw();
  });
  hide.addEventListener("click", () => {
    state.ui.off = true;
    state.ui.dot = false;
    kept.set(KEPT.details, "off");
    draw();
    show.focus({ preventScroll: true });
  });
  show.addEventListener("click", () => {
    state.ui.off = false;
    state.ui.dot = false;
    kept.set(KEPT.details, null);
    draw();
    hide.focus({ preventScroll: true });
  });
  // The edge: a drag follows the pointer and is kept when let go; the keys move it by a step, Home and End to its ends.
  let drag = null;
  edge.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    edge.focus({ preventScroll: true });
    edge.setPointerCapture(event.pointerId);
    drag = { x: event.clientX, width: listWidthOf(state.ui.width ?? LIST_WIDTH.base, frameNode.clientWidth) };
    frameNode.setAttribute("data-dragging", "");
  });
  edge.addEventListener("pointermove", (event) => {
    if (drag) {
      state.ui.width = listWidthOf(drag.width + event.clientX - drag.x, frameNode.clientWidth);
      drawPanes(t());
    }
  });
  const drop = () => {
    if (drag) {
      drag = null;
      frameNode.removeAttribute("data-dragging");
      keepWidth(state.ui.width);
    }
  };
  edge.addEventListener("pointerup", drop);
  edge.addEventListener("pointercancel", drop);
  edge.addEventListener("dblclick", () => keepWidth(null));
  edge.addEventListener("keydown", (event) => {
    const width = listWidthOf(state.ui.width ?? LIST_WIDTH.base, frameNode.clientWidth);
    const to = { ArrowLeft: width - LIST_WIDTH.step, ArrowRight: width + LIST_WIDTH.step, Home: LIST_WIDTH.min, End: Infinity }[event.key];
    if (to !== undefined) {
      event.preventDefault();
      keepWidth(listWidthOf(to, frameNode.clientWidth));
    }
  });
  // A window resized keeps the list within half the Split.
  new ResizeObserver(() => drawPanes(t())).observe(frameNode);
  const newEnvironment = (project, from) => {
    if (deps.newEnvironment && project) {
      // Once one is created the lists are read again, so the Project counts it when the screen comes back.
      Promise.resolve(deps.newEnvironment(project, from)).then((made) => made && load(), () => {});
    }
  };
  // Open: an Organization opens over the list; a Project and a team open on their own screens, back returning here.
  const openOrganization = (id, tab = null) => {
    state.listNotice = null;
    state.focusBack = true;
    deps.trail.open(hashOf({ org: id, tab }), here());
  };
  // An Organization's own actions, from its item and from its row.
  const orgAct = (role, id, from) => {
    if (role === "open-org") {
      openOrganization(id);
    } else if (role === "edit") {
      orgEditor.edit(id, from);
    } else if (role === "delete") {
      orgDeleter.remove(id, from);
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
    if (role === "open-org" || (target.dataset.id && (role === "edit" || role === "delete"))) {
      orgAct(role, target.dataset.id, target);
    } else if (role === "open") {
      state.opening = { hash: here(), role, id: target.dataset.project };
      deps.openProject(target.dataset.project, here());
    } else if (role === "open-team") {
      state.opening = { hash: here(), role, id: target.dataset.team };
      deps.openTeam(target.dataset.team, here());
    } else if (role === "activate" || role === "new-env" || role === "edit" || role === "delete") {
      projectAct(role, target.dataset.project, target);
    } else if (role === "env-screen") {
      state.opening = { hash: here(), role, id: target.dataset.env };
      deps.openEnvironment(target.dataset.env, here());
    }
  });

  const view = {
    // The refresh line's frame and its read (#3511), for the shell: the control, Retry and the pull call the one function.
    liveFrame: frameNode,
    refresh: () => (state.live.reading ? Promise.resolve() : load()),
    // The route asked for: the first time reads everything with the skeleton; another Organization reads again (its New
    // Project's can-i); an opened Organization the person is not in lands on the list, said in a snack.
    open(asked) {
      let route = asked;
      if (goneOf(route, all())) {
        const gone = route.org;
        route = { org: null, tab: "organizations", item: null };
        doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf(route));
        kit.snack(anchor(null), t().orgGone(gone));
      } else if (doc.defaultView.location.hash !== hashOf(route)) {
        // An old route of #3259 takes the address of the view it opens.
        doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf(route));
      }
      // Back from a Project, a team or an Environment opened here: its button takes the focus again.
      if (state.opening) {
        state.focusItem = state.opening.hash === hashOf(route) ? state.opening : null;
        state.opening = null;
      }
      state.route = route;
      if (route.item) {
        state.closed.delete(viewKey());
      }
      const other = route.org !== state.org;
      state.org = route.org;
      if (other) {
        state.listNotice = null;
        state.ui.folded.clear();
      }
      if (state.gen === 0) {
        load({ skeleton: true });
        return;
      }
      if (other && route.org) {
        // The lists stay on screen while New Project's can-i is asked again for this Organization.
        state.data.canProject = false;
        load();
      }
      draw();
      readTab(state.data, state.gen);
    },
    redraw: () => !section.hidden && state.data.items && draw(),
    // What the screen declares to the shell: its tabs (an opened Organization's, with their counts), the opened
    // Organization or the item as the title with the back arrow, and the FAB's New organization or New Project.
    declared() {
      const words = t();
      const org = state.route.org ? organization() : null;
      const tabs = org
        ? openTabs(state.data.items ? factsFor(org.id) : { projects: 0, teams: 0, environments: state.data.envsServed ? 0 : null }, words)
        : [{ id: "organizations", label: words.tabOrganizations }];
      const name = pick ? (pick.org ? pick.org.name : pick.env ? pick.env.name : pick.team ? pick.team.name : pick.person ? pick.person.user : pick.project.name) : "";
      return {
        title: org ? org.name : name,
        line: org ? words.organization : "",
        back: org ? words.back : "",
        arrow: Boolean(org) || (Boolean(pick) && !frame.two()),
        tabs,
        tab: state.route.tab,
        actions: fabActions({ tab: state.route.tab, org: state.route.org, project: state.route.org ? state.data.canProject : mayProjectIn(chosenOrg()), organization: state.data.canOrg, chosen: Boolean(chosenOrg()) }, words),
        live: state.live,
      };
    },
    tab(id) {
      if ((state.route.org ? OPEN_TABS : TABS).includes(id)) {
        state.listNotice = null;
        go(hashOf({ org: state.route.org, tab: id }));
      }
    },
    act(id) {
      if (id === "project" && state.data.canProject && state.route.org) {
        newProject(null);
      } else if (id === "project" && !state.route.org && chosenOrg() && mayProjectIn(chosenOrg())) {
        // Into the Organization chosen on the list (#3509).
        newProject(null, chosenOrg());
      } else if (id === "organization" && state.data.canOrg && !state.route.org) {
        newOrganization(null);
      }
    },
    // The shell's back arrow: an item on one pane gives its list back; an opened Organization returns to where it was
    // opened, else (a link) to the list with it chosen.
    back() {
      if (pick && !frame.two()) {
        state.closed.add(viewKey());
        deps.trail.up(hashOf({ org: state.route.org, tab: state.route.tab }));
        return;
      }
      if (state.route.org) {
        const org = state.route.org;
        state.focusOpen = org;
        deps.trail.back(hashOf({ item: org }));
      }
    },
  };
  return view;
}
