// The Users screen (#3419, spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html, usersTab, userItem,
// userDialog and the dialog userDelete): the people of the platform, in the menu's Platform group, whatever Organization or
// Project the bar holds. Only who administers the platform is offered it (GET /v1/me's administrator, #3933); anyone else
// has their own User alone, as their profile (#/profile): on #/users, or on a User's address, a refused list (403) leads
// there, with no name read or said.
//
// A Split: the Users by name, teams or creation, grouped by Organization, role or sign-in, with a chip for the
// administrators, those in no team and those who never signed in; and a User's profile, teams and access. The access is
// what the bindings give the User's teams, or the User itself, now: a place that ended or a binding that waits for its
// approval gives nothing (api/administrators.py's rule).
//
// Its writes are the API's own routes: New user (PUT /v1/core/users/{name}, then a Member per team), Edit profile (PATCH, the
// e-mail), Edit teams (PUT and DELETE /v1/teams/members/{name}), Disable and Enable (PATCH) and Delete (DELETE, its dry run
// first). The screen is never the guard: the API refuses, and a refusal is one short sentence of this module, never the
// API's own message, which names commands, and an e-mail, for the CLI.
//
// An e-mail is personal data (#1679): it is drawn on this screen alone, for who the API gives it to, and travels in a
// request's body. No address, title, command, stored setting or message holds one.
//
// The pure part runs in node (test_users.mjs); usersScreen draws the section. Every text through textContent.

import { amendment, deletion, replacement } from "./actions.js";
import { itemHeader } from "./item-header.js";
import { factsFold, released, swipeList, swipeRow } from "./listrow.js";
import { SORT_DEFAULT, compare, grouped, groupMenu, groupOf, nextSort, sortMenu, sortOf } from "./listview.js";
import { metOf, sayNow, textOf as meanwhileOf } from "./meanwhile.js";
import { ACT_FOR, CHECK_FOR, asked, heldUnknown, lastAdministratorOf, nextOf, sayHeld, sure, whyOf, whyUnsure } from "./onboard.js";
import { PROJECTS, READ_FOR, TEAMS, lettersOf, readRequest, refId } from "./organizations.js";
import { deleteDialog, nextRow, textOf as deleteTextOf } from "./project-delete.js";
import { keepFocus, lost } from "./refresh.js";
import { stateChip } from "./state.js";
import { lockField } from "./team-form.js";
import { ADMINISTRATOR, BINDINGS, HELD, MEMBERS, TECH_LEAD, commandOf as teamCommand, dayOf, emailOk, memberRequest, pickOf, removeRequest, shellWord, textOf as teamWords } from "./teams.js";

export const USERS = "/v1/core/users";
const ORGANIZATIONS = "/v1/tenancy/organizations";
const HANDLE = /^[a-z][a-z0-9-]{0,62}$/;

export const SORTS = ["name", "teams", "created"];
export const GROUPS = ["none", "organization", "role", "state"];
export const FACETS = ["admins", "noteam", "never"];
// The seconds between two reads of the list while it shows.
const EVERY = 30;
const STATES = ["active", "never", "waiting", "disabled"];
// The roles the platform makes, the widest first; a role of the instance's own comes after them.
const RANK = [ADMINISTRATOR, "team-lead", "developer", "viewer"];
export const KEPT = { sort: "nereus.users.sort", group: "nereus.users.group" };

const TEXTS = {
  en: {
    lang: "en",
    users: "Users",
    list: "The Users of the platform",
    item: "The chosen User",
    widen: "Hide the list",
    narrow: "Show the list",
    close: "Close",
    returns: "All Users",
    back: "Back",
    cancel: "Cancel",
    filter: "Filter users, e-mails, teams or organizations",
    filters: "Filters, group and order",
    noMatch: "No User matches these filters.",
    none: "No User yet.",
    nothingTitle: "Users",
    nothing: "Choose a User to see their profile, teams and access.",
    organizationChip: "Organization",
    allOrganizations: "All Organizations",
    noOrganization: "No Organization",
    facets: { admins: "Administrators", noteam: "No team", never: "Never signed in" },
    groupChip: (field) => (field ? `Group: ${field}` : "Group by"),
    groupFields: { none: "None", organization: "Organization", role: "Highest role", state: "Sign-in" },
    sortChip: (field) => `Sort: ${field}`,
    sortLabel: (field, dir) => `Sort: ${field}, ${dir}`,
    sortFields: { name: "Name", teams: "Teams", created: "Created" },
    dirs: { asc: "ascending", desc: "descending" },
    dirNames: { asc: "Ascending", desc: "Descending" },
    states: { active: "Active", never: "Never signed in", waiting: "Waiting for approval", disabled: "Disabled" },
    you: "you",
    platformAdmin: "platform admin",
    noAccess: "No access",
    teamCount: (n) => `${n} ${n === 1 ? "team" : "teams"}`,
    organizations: "Organizations",
    teams: "Teams",
    created: "Created",
    signIn: "Sign-in",
    noneWord: "None",
    line: "User of the platform",
    profile: "Profile",
    email: "E-mail",
    handle: "Handle",
    name: "Name",
    platformRole: "Platform role",
    platformYes: "Platform administrator",
    platformYesLine: "Creates, edits and deletes Users",
    platformNo: "None",
    unknown: "Could not be read",
    disabledLine: "Cannot sign in; teams and access are kept",
    edit: "Edit",
    editProfileOf: (user) => `Edit the profile of ${user}`,
    editTeamsOf: (user) => `Edit the teams of ${user}`,
    teamOf: (path) => `team of ${path}`,
    lead: "lead",
    expired: "Expired",
    inNoTeam: "In no team",
    addTo: (user) => `Teams give access: add ${user} to one.`,
    addToTeam: "Add to a team",
    access: "Access",
    noAccessLine: "It comes only from teams.",
    at: (path) => (path === null ? "at the whole platform" : `at ${path}`),
    via: (team) => (team ? `via ${team}` : "given directly"),
    as: (position) => `as ${position}`,
    rule: "Access comes from the teams: to change it, change their teams.",
    teamsUnread: "The teams could not be read.",
    accessUnread: "The access could not be read.",
    listUnread: "The Users could not be read.",
    disable: "Disable",
    enable: "Enable",
    remove: "Delete",
    disabled: (user) => `${user} disabled: cannot sign in`,
    enabled: (user) => `${user} enabled`,
    notDisabled: (user) => `${user} was not disabled`,
    notEnabled: (user) => `${user} was not enabled`,
    deleted: (user) => `${user} deleted`,
    alreadyDeleted: (user) => `${user} was already deleted`,
    newUser: "New user",
    steps: ["User", "Teams", "Review"],
    stepsLabel: "Steps",
    now: "Now",
    notYet: "Not yet",
    step: (at, most) => `Step ${at} of ${most} · `,
    then: (steps) => `Then ${steps}`,
    next: "Next",
    create: "Create",
    save: "Save",
    leadLine: "A person of the platform. They sign in with this e-mail.",
    handleHint: "It names the User in teams and commands, and never changes.",
    handleShape: "Lowercase letters, digits and hyphens, starting with a letter.",
    handleTaken: (user) => `${user} is taken: a handle names one User.`,
    handleLocked: "It names the User: it does not change.",
    emailHint: "Where invitations and notices go.",
    emailShape: "Write an e-mail, such as name@example.com.",
    teamsLine: (user) => `Access comes only from teams: ${user} may join one later.`,
    reviewLine: "Check it, then create.",
    noAccessYet: (user) => `${user} starts with no access: it comes only from teams.`,
    memberOf: "Member of",
    addTeam: "Add to a team",
    searchTeams: "Search teams by name or Project",
    teamsToAdd: "Teams to add",
    removeFrom: (team) => `Remove from ${team}`,
    addToOne: (team) => `Add to ${team}`,
    addWord: "Add",
    removeWord: "Remove",
    undo: "Undo",
    undoOf: (team) => `Undo: keep ${team}`,
    fresh: "new",
    removed: "removed",
    losesOnSave: (path) => `team of ${path} · loses its access on Save`,
    ownAdmin: "It makes you a platform administrator: another one can remove you.",
    noTeamYet: "No access until they join one.",
    noTeamMatch: "No team matches.",
    everyTeam: "Already in every team.",
    editProfile: (user) => `Edit the profile of ${user}`,
    editTeams: (user) => `Edit the teams of ${user}`,
    teamFailed: (team, why) => `${team}: ${why}`,
    // The outcome's titles (#4472, outcome.js), each in its parts, and its red's next step.
    ends: {
      save: (user) => ({ saved: ["", user, " saved"], failed: ["", user, " was not saved"], unknown: ["", user, " may not have been saved"], partly: ["", user, " was saved in part"] }),
      create: (user) => ({ saved: ["", user, " created"], failed: ["", user, " was not created"], unknown: ["", user, " may not have been created"] }),
      join: (user, teams) => ({ saved: ["", user, " created"], failed: ["", user, ` was created, but did not join ${teams}`], unknown: ["", user, ` was created, but may not have joined ${teams}`] }),
      remove: (user) => ({ saved: ["", user, " deleted"], failed: ["", user, " was not deleted"], unknown: ["", user, " may not have been deleted"], already: ["", user, " was already deleted"] }),
    },
    after: {
      check: "Check the list before you try again.", change: "What you typed is still in the form.", again: "What you typed is still in the form.",
      signin: "What you typed is still in the form: copy it, then sign in again.",
    },
    unread: "It could not be read, so it is not known whether it was done.",
    notSaved: "It is not saved yet.",
    notMade: (user) => `${user} does not exist yet.`,
    waits: (user) => `${user} waits for an approval: nothing changes before it is given.`,
    joinWaits: (user, teams) => `${user} joins ${teams} once it is approved.`,
    leaveWaits: (user, teams) => `${user} leaves ${teams} once it is approved.`,
    notJoined: (user, teams) => `${user} was created. Not joined: ${teams}.`,
    maybeDisabled: (user) => `${user} may not have been disabled`,
    maybeEnabled: (user) => `${user} may not have been enabled`,
    tryAgain: "Try again",
    signinAgain: "Sign in again",
    refreshList: "Refresh the list",
    askAdmin: "Ask another administrator of the platform.",
    reasons: {
      emailTaken: "This e-mail is already in use here.",
      nameTaken: "A team or a binding still names this handle: choose another.",
      ownDisable: "You cannot disable your own User: another administrator can.",
      gone: "It no longer exists: refresh the list.",
      changed: "It changed meanwhile: try again.",
      invalid: "The API refused the handle or the e-mail.",
      forbidden: "You may not do this.",
      ended: "Your session ended: sign in again.",
      busy: "Too many requests: wait a moment and try again.",
      refused: "The API refused it.",
      failed: "The API failed: try again.",
      late: "The API did not answer in time: try again.",
      unreachable: "The API could not be reached: try again.",
    },
    lastAdmin: (user) => `${user} is the last administrator of its Organization: add another first.`,
    deletion: {
      title: (user) => `Delete ${user}?`,
      heldTitle: (user) => `${user} cannot be deleted yet`,
      failedTitle: (user) => `${user} was not deleted`,
      checking: "Checking what goes with it…",
      list: "What keeps the User",
      goesList: "What goes with it",
      typeName: (user) => `Type ${user} to confirm`,
      again: "Try again",
      goes: (user) => `${user} can no longer sign in.`,
      leaves: (user, n) => `${user} can no longer sign in and leaves ${n} ${n === 1 ? "team" : "teams"}.`,
      final: "This cannot be undone.",
      team: "Team",
      loses: "Loses its lead",
      invitation: "Invitation that stops",
      binding: "Binding",
      bindings: "These bindings name the User: delete them first.",
      held: (user) => `${user} has a machine or a binding, or is the last administrator of an Organization.`,
    },
  },
  "pt-BR": {
    lang: "pt-BR",
    users: "Usuários",
    list: "Os usuários da plataforma",
    item: "O usuário escolhido",
    widen: "Esconder a lista",
    narrow: "Mostrar a lista",
    close: "Fechar",
    returns: "Todos os usuários",
    back: "Voltar",
    cancel: "Cancelar",
    filter: "Filtrar usuários, e-mails, times ou Organizations",
    filters: "Filtros, grupo e ordem",
    noMatch: "Nenhum usuário com estes filtros.",
    none: "Nenhum usuário ainda.",
    nothingTitle: "Usuários",
    nothing: "Escolha um usuário para ver o perfil, os times e o acesso.",
    organizationChip: "Organization",
    allOrganizations: "Todas as Organizations",
    noOrganization: "Sem Organization",
    facets: { admins: "Administradores", noteam: "Sem time", never: "Nunca entrou" },
    groupChip: (field) => (field ? `Grupo: ${field}` : "Agrupar por"),
    groupFields: { none: "Nada", organization: "Organization", role: "Maior papel", state: "Login" },
    sortChip: (field) => `Ordem: ${field}`,
    sortLabel: (field, dir) => `Ordem: ${field}, ${dir}`,
    sortFields: { name: "Nome", teams: "Times", created: "Criado" },
    dirs: { asc: "crescente", desc: "decrescente" },
    dirNames: { asc: "Crescente", desc: "Decrescente" },
    states: { active: "Ativo", never: "Nunca entrou", waiting: "Esperando aprovação", disabled: "Desativado" },
    you: "você",
    platformAdmin: "admin da plataforma",
    noAccess: "Sem acesso",
    teamCount: (n) => `${n} ${n === 1 ? "time" : "times"}`,
    organizations: "Organizations",
    teams: "Times",
    created: "Criado",
    signIn: "Login",
    noneWord: "Nenhuma",
    line: "usuário da plataforma",
    profile: "Perfil",
    email: "E-mail",
    handle: "Handle",
    name: "Nome",
    platformRole: "Papel na plataforma",
    platformYes: "Administra a plataforma",
    platformYesLine: "Cria, edita e apaga usuários",
    platformNo: "Nenhum",
    unknown: "Não foi possível ler",
    disabledLine: "Não consegue entrar; os times e o acesso ficam",
    edit: "Editar",
    editProfileOf: (user) => `Editar o perfil de ${user}`,
    editTeamsOf: (user) => `Editar os times de ${user}`,
    teamOf: (path) => `time de ${path}`,
    lead: "líder",
    expired: "Expirado",
    inNoTeam: "Em nenhum time",
    addTo: (user) => `Os times dão acesso: coloque ${user} em um.`,
    addToTeam: "Colocar em um time",
    access: "Acesso",
    noAccessLine: "Ele vem só dos times.",
    at: (path) => (path === null ? "na plataforma inteira" : `em ${path}`),
    via: (team) => (team ? `por ${team}` : "dado diretamente"),
    as: (position) => `como ${position}`,
    rule: "O acesso vem dos times: para mudar o acesso, mude os times.",
    teamsUnread: "Não foi possível ler os times.",
    accessUnread: "Não foi possível ler o acesso.",
    listUnread: "Não foi possível ler os usuários.",
    disable: "Desativar",
    enable: "Ativar",
    remove: "Apagar",
    disabled: (user) => `${user} desativado: não consegue entrar`,
    enabled: (user) => `${user} ativado`,
    notDisabled: (user) => `${user} não foi desativado`,
    notEnabled: (user) => `${user} não foi ativado`,
    deleted: (user) => `${user} apagado`,
    alreadyDeleted: (user) => `${user} já tinha sido apagado`,
    newUser: "Novo usuário",
    steps: ["Usuário", "Times", "Revisão"],
    stepsLabel: "Passos",
    now: "Agora",
    notYet: "Ainda não",
    step: (at, most) => `Passo ${at} de ${most} · `,
    then: (steps) => `Depois ${steps}`,
    next: "Próximo",
    create: "Criar",
    save: "Salvar",
    leadLine: "Uma pessoa da plataforma. Ela entra com este e-mail.",
    handleHint: "Ele nomeia o usuário nos times e comandos, e nunca muda.",
    handleShape: "Letras minúsculas, números e hífens, começando por uma letra.",
    handleTaken: (user) => `${user} já existe: um handle nomeia um só usuário.`,
    handleLocked: "Ele nomeia o usuário: não muda.",
    emailHint: "Para onde vão os convites e avisos.",
    emailShape: "Escreva um e-mail, como name@example.com.",
    teamsLine: (user) => `O acesso vem só dos times: ${user} pode entrar em um depois.`,
    reviewLine: "Confira e crie.",
    noAccessYet: (user) => `${user} começa sem acesso: ele vem só dos times.`,
    memberOf: "Membro de",
    addTeam: "Colocar em um time",
    searchTeams: "Buscar times pelo nome ou Project",
    teamsToAdd: "Times para entrar",
    removeFrom: (team) => `Tirar de ${team}`,
    addToOne: (team) => `Colocar em ${team}`,
    addWord: "Colocar",
    removeWord: "Tirar",
    undo: "Desfazer",
    undoOf: (team) => `Desfazer: manter ${team}`,
    fresh: "novo",
    removed: "retirado",
    losesOnSave: (path) => `time de ${path} · perde o acesso ao salvar`,
    ownAdmin: "Ele faz de você administrador da plataforma: outra pessoa que administra pode tirar você.",
    noTeamYet: "Sem acesso até entrar em um.",
    noTeamMatch: "Nenhum time encontrado.",
    everyTeam: "Já está em todos os times.",
    editProfile: (user) => `Editar o perfil de ${user}`,
    editTeams: (user) => `Editar os times de ${user}`,
    teamFailed: (team, why) => `${team}: ${why}`,
    ends: {
      save: (user) => ({ saved: ["", user, " salvo"], failed: ["", user, " não foi salvo"], unknown: ["", user, " pode não ter sido salvo"], partly: ["", user, " foi salvo em parte"] }),
      create: (user) => ({ saved: ["", user, " criado"], failed: ["", user, " não foi criado"], unknown: ["", user, " pode não ter sido criado"] }),
      join: (user, teams) => ({ saved: ["", user, " criado"], failed: ["", user, ` foi criado, mas não entrou em ${teams}`], unknown: ["", user, ` foi criado, mas pode não ter entrado em ${teams}`] }),
      remove: (user) => ({ saved: ["", user, " apagado"], failed: ["", user, " não foi apagado"], unknown: ["", user, " pode não ter sido apagado"], already: ["", user, " já tinha sido apagado"] }),
    },
    after: {
      check: "Confira a lista antes de tentar de novo.", change: "O que você digitou continua no formulário.", again: "O que você digitou continua no formulário.",
      signin: "O que você digitou continua no formulário: copie e entre de novo.",
    },
    unread: "Não foi possível ler, então não se sabe se foi feito.",
    notSaved: "Ainda não foi salvo.",
    notMade: (user) => `${user} ainda não existe.`,
    waits: (user) => `${user} espera uma aprovação: nada muda antes dela.`,
    joinWaits: (user, teams) => `${user} entra em ${teams} depois da aprovação.`,
    leaveWaits: (user, teams) => `${user} sai de ${teams} depois da aprovação.`,
    notJoined: (user, teams) => `${user} foi criado. Não entrou em: ${teams}.`,
    maybeDisabled: (user) => `${user} pode não ter sido desativado`,
    maybeEnabled: (user) => `${user} pode não ter sido ativado`,
    tryAgain: "Tentar de novo",
    signinAgain: "Entrar de novo",
    refreshList: "Atualizar a lista",
    askAdmin: "Peça a outra pessoa que administra a plataforma.",
    reasons: {
      emailTaken: "Este e-mail já está em uso aqui.",
      nameTaken: "Um time ou um binding ainda usa este handle: escolha outro.",
      ownDisable: "Você não pode desativar o próprio usuário: outra pessoa que administra pode.",
      gone: "Ele não existe mais: atualize a lista.",
      changed: "Ele mudou nesse meio-tempo: tente de novo.",
      invalid: "A API recusou o handle ou o e-mail.",
      forbidden: "Você não pode fazer isto.",
      ended: "Sua sessão terminou: entre de novo.",
      busy: "Muitos pedidos: espere um pouco e tente de novo.",
      refused: "A API recusou.",
      failed: "A API falhou: tente de novo.",
      late: "A API não respondeu a tempo: tente de novo.",
      unreachable: "Não foi possível falar com a API: tente de novo.",
    },
    lastAdmin: (user) => `Só ${user} administra a Organization: coloque outra pessoa antes.`,
    deletion: {
      title: (user) => `Apagar ${user}?`,
      heldTitle: (user) => `${user} ainda não pode ser apagado`,
      failedTitle: (user) => `${user} não foi apagado`,
      checking: "Vendo o que vai junto…",
      list: "O que segura o usuário",
      goesList: "O que vai junto",
      typeName: (user) => `Digite ${user} para confirmar`,
      again: "Tentar de novo",
      goes: (user) => `${user} não consegue mais entrar.`,
      leaves: (user, n) => `${user} não consegue mais entrar e sai de ${n} ${n === 1 ? "time" : "times"}.`,
      final: "Não dá para desfazer.",
      team: "Time",
      loses: "Fica sem líder",
      invitation: "Convite que para",
      binding: "Binding",
      bindings: "Estes bindings nomeiam o usuário: apague-os antes.",
      held: (user) => `${user} tem uma máquina ou um binding, ou é quem ainda administra uma Organization.`,
    },
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// ---- The routes: #/users and #/users/<handle>. Anything else after it names no User, and is the list.
export function routeOf(hash) {
  const found = /^#\/users(?:\/([^/]*))?\/?$/.exec(typeof hash === "string" ? hash : "");
  return found ? { user: found[1] && HANDLE.test(found[1]) ? found[1] : null } : null;
}

export const hashOf = (user) => (user ? `#/users/${user}` : "#/users");

// Whether the menu offers the Users, and the screen its actions: GET /v1/me's administrator (#3933). It only informs: every
// route decides for itself.
export const isAdministrator = (me) => Boolean(me) && me.administrator === true;

// Whether the answer of the list of Users is the one of who may not read it: a 403, or, since the API leaves out what a person
// may not read, a list with no User of their own, or with theirs alone. "ask" when GET /v1/me said they administer the
// platform: its only User, or a right lost since, which reading it again tells. The break-glass sign-in has no User.
export function deniedBy(found, me) {
  if (found.status === 403) {
    return "yes";
  }
  const own = String((me && me.user) || "");
  if (!found.ok || !Array.isArray(found.body.items) || !own) {
    return "no";
  }
  const names = found.body.items.map(idOf);
  if (!names.includes(own)) {
    return "yes";
  }
  return names.some((name) => name !== own) ? "no" : isAdministrator(me) ? "ask" : "yes";
}

// ---- The requests.
const at = (user) => `${USERS}/${encodeURIComponent(user)}`;
export const createRequest = (user, email, accessToken) => replacement(at(user), { spec: { email: email.trim() }, mustNotExist: true }, accessToken);
export const updateRequest = (user, spec, accessToken) => amendment(at(user), { spec }, accessToken);
export const deleteRequest = (user, accessToken, dryRun) => deletion(`${at(user)}${dryRun ? "?dryRun=true" : ""}`, accessToken);

// The CLI's commands that do the same. An e-mail is never one of their values (#1679): the placeholder stands for it.
export function commandOf(action, { user = "", add = [], drop = [] } = {}) {
  const named = user ? shellWord(user) : "<handle>";
  const teams = [...add.map((team) => teamCommand("member", { user: named, team })), ...drop.map((team) => teamCommand("remove", { user: named, team }))];
  return {
    get: `nereus user get ${named}`,
    create: [`nereus user create ${named} --email <e-mail>`, ...(user ? teams : [])].join("\n"),
    email: `nereus user update ${named} --email <e-mail>`,
    teams: teams.join("\n") || `nereus user get ${named}`,
    delete: `nereus user delete ${named}`,
  }[action];
}

// ---- What the lists say of each User.
const idOf = (item) => String((item && item.metadata && item.metadata.name) || "");
const nameOf = (item) => String((item && item.spec && item.spec.name) || idOf(item));
const specOf = (item) => (item && item.spec) || {};
const byText = (a, b) => a.localeCompare(b, "en");
const isHeld = (item) => Boolean(((item.metadata && item.metadata.annotations) || {})[HELD]);
// Which one of its name an object is: another made under it since is not it.
const madeOf = (item) => String((item && item.metadata && (item.metadata.uid || item.metadata.creationTimestamp)) || "");
const sameMail = (a, b) => String(a || "").trim().toLowerCase() === String(b || "").trim().toLowerCase();
const kindOf = (ref) => String((ref && ref.kind) || "").toLowerCase();

// The names from the Organization to a node; a node the lists do not hold is its id.
function pathsOf(organizations, projects) {
  const nodes = new Map([
    ...(organizations || []).map((item) => [`organization/${idOf(item)}`, { name: nameOf(item), up: null }]),
    ...(projects || []).map((item) => [`project/${idOf(item)}`, { name: nameOf(item), up: specOf(item).parent }]),
  ]);
  const known = new Map();
  return (owner) => {
    const from = owner ? `${kindOf(owner)}/${refId(owner)}` : "";
    if (!known.has(from)) {
      known.set(from, walk(owner));
    }
    return known.get(from);
  };
  function walk(owner) {
    const names = [];
    const seen = new Set();
    let ref = owner;
    let root = null;
    while (ref) {
      const key = `${kindOf(ref)}/${refId(ref)}`;
      const node = nodes.get(key);
      if (seen.has(key)) {
        break;
      }
      seen.add(key);
      names.unshift(node ? node.name : refId(ref));
      root = node && kindOf(ref) === "organization" ? node.name : null;
      ref = node ? node.up : null;
    }
    return { path: names.join(" › "), root };
  }
}

// The items by what key says of each; one with no key is left out.
function indexed(items, key) {
  const index = new Map();
  for (const item of items) {
    const at = key(item);
    if (at && !index.has(at)) {
      index.set(at, []);
    }
    if (at) {
      index.get(at).push(item);
    }
  }
  return (at) => index.get(at) || [];
}

// Each User as the screen shows it, by its handle. A list that could not be read (null) leaves what comes from it null: unknown,
// never empty. access: the bindings that reach the User now, path null for the whole platform; direct: those that name it.
export function usersOf({ users, teams, members, bindings, organizations, projects }, now = Date.now()) {
  const pathOf = pathsOf(organizations, projects);
  const teamById = new Map((teams || []).map((item) => [idOf(item), item]));
  const read = Boolean(teams && members);
  const given = (bindings || []).filter((each) => !isHeld(each));
  const membersOf = indexed(members || [], (each) => specOf(each).user);
  const givenToTeam = indexed(given, (each) => specOf(each).team);
  const givenToUser = indexed(given, (each) => specOf(each).user);
  return (Array.isArray(users) ? users : []).filter(idOf).map((item) => {
    const id = idOf(item);
    const spec = specOf(item);
    const places = !read ? null : membersOf(id).map((each) => {
      const place = specOf(each);
      const owner = specOf(teamById.get(place.team)).owner;
      const ends = Date.parse(place.expiresAt || "");
      const expired = Number.isFinite(ends) && ends <= now;
      const position = String(place.position || "");
      return { id: place.team, name: nameOf(teamById.get(place.team)) || String(place.team), ...pathOf(owner), member: idOf(each), made: madeOf(each), position, expired, gives: !expired && !isHeld(each), lead: position === TECH_LEAD && !expired && !isHeld(each) };
    }).sort((a, b) => byText(a.name, b.name));
    const shown = (each) => {
      const { role, owner } = specOf(each);
      return { role: String(role || ""), ...(owner ? pathOf(owner) : { path: null, root: null }), binding: idOf(each) };
    };
    const access = !places || !bindings ? null : [
      ...givenToUser(id).map((each) => ({ ...shown(each), team: "", teamId: "", position: "" })),
      ...places.filter((place) => place.gives).flatMap((place) => givenToTeam(place.id)
        .filter((each) => specOf(each).user !== id && (!specOf(each).position || specOf(each).position === place.position))
        .map((each) => ({ ...shown(each), team: place.name, teamId: place.id, position: String(specOf(each).position || "") }))),
    ].sort((a, b) => rankOf(a.role) - rankOf(b.role) || byText(a.role, b.role) || byText(a.path || "", b.path || ""));
    return {
      id,
      made: madeOf(item),
      email: typeof spec.email === "string" ? spec.email : "",
      name: typeof spec.displayName === "string" ? spec.displayName : "",
      created: Date.parse((item.metadata || {}).creationTimestamp || "") || null,
      off: spec.disabled === true,
      waits: isHeld(item),
      signedIn: Array.isArray(spec.identities) && spec.identities.length > 0,
      teams: places,
      access,
      organizations: [...new Set([...(places || []), ...(access || [])].map((each) => each.root).filter(Boolean))].sort(byText),
      // Whether every list a User's Organizations come from was read: with one missing, none found is unknown.
      placed: Boolean(access && organizations && projects),
      administrator: access ? access.some((each) => each.role === ADMINISTRATOR && each.path === null) : null,
      direct: givenToUser(id).map(idOf),
    };
  });
}

const rankOf = (role) => (RANK.includes(role) ? RANK.indexOf(role) : RANK.length);
const topRole = (user) => (user.access && user.access.length ? user.access[0].role : null);

export const stateOf = (user) => (user.off ? "disabled" : user.waits ? "waiting" : user.signedIn ? "active" : "never");

const FACET = {
  admins: (user) => user.administrator === true || topRole(user) === ADMINISTRATOR,
  noteam: (user) => Boolean(user.teams) && !user.teams.length,
  never: (user) => !user.signedIn,
};
// How many Users a chip keeps; null when the list it comes from was not read.
export const facetCount = (users, facet) => (users.some((user) => (facet === "admins" && !user.access) || (facet === "noteam" && !user.teams)) ? null : users.filter(FACET[facet]).length);

// The rows: the Users that match what was typed and the chips, in order, in their groups: [{ label, users }], one with a
// null label when they are not grouped. org: an Organization's name, "" for those in none, null for every one. A User of two
// Organizations is in both groups.
export function usersRows(users, { query = "", facet = null, org = null, sort = SORT_DEFAULT, group = "none", words }) {
  const typed = query.trim().toLowerCase();
  const matches = (user) => !typed || [user.id, user.email, user.name, ...(user.teams || []).map((each) => each.name), ...user.organizations].some((each) => each.toLowerCase().includes(typed));
  const value = { name: (user) => user.id, teams: (user) => (user.teams ? user.teams.length : null), created: (user) => user.created }[sort.key];
  const shown = users.filter((user) => matches(user) && (!facet || FACET[facet](user)) && (org === null || (org ? user.organizations.includes(org) : user.placed && !user.organizations.length)))
    .sort(compare(value, sort.dir, (user) => user.id));
  if (group === "none") {
    return shown.length ? [{ label: null, users: shown }] : [];
  }
  const labels = {
    organization: (user) => (user.organizations.length ? user.organizations : [user.placed ? words.noOrganization : words.unknown]),
    role: (user) => [topRole(user) || (user.access ? words.noAccess : words.unknown)],
    state: (user) => [words.states[stateOf(user)]],
  }[group];
  const rows = shown.flatMap((user) => labels(user).map((label) => ({ label, user })));
  const order = { state: STATES.map((state) => words.states[state]), role: RANK }[group] || null;
  return grouped(rows, (row) => row.label, { order, last: [words.noOrganization, words.noAccess, words.unknown] }).map((each) => ({ label: each.label, users: each.rows.map((row) => row.user) }));
}

// ---- The forms' checks, and what a write was refused for.
export const handleProblem = (handle, taken, words) => (!HANDLE.test(handle) ? words.handleShape : taken.includes(handle) ? words.handleTaken(handle) : "");
export const emailProblem = (email, words) => (emailOk(email) ? "" : words.emailShape);
export const changesOf = (was, now) => ({ add: now.filter((id) => !was.includes(id)), drop: was.filter((id) => !now.includes(id)) });

// Why the API did not do it, in one short sentence. act: create, email, disable, enable, join, leave or delete.
export function reasonOf(found, act, user, words) {
  const { reasons } = words;
  const last = lastAdministratorOf(found, words.lang);
  if (last) {
    return last;
  }
  if (found.code === "Refused" && act === "disable") {
    return reasons.ownDisable;
  }
  if (found.code === "Refused" && act === "leave") {
    return words.lastAdmin(user);
  }
  const byCode = { EmailTaken: reasons.emailTaken, NameTaken: reasons.nameTaken, Conflict: reasons.changed, NotFound: reasons.gone, ...(act === "create" ? { AlreadyExists: words.handleTaken(user) } : {}) };
  if (Object.hasOwn(byCode, found.code || "")) {
    return byCode[found.code];
  }
  const byStatus = { 400: act === "create" || act === "email" ? reasons.invalid : reasons.refused, 401: reasons.ended, 403: reasons.forbidden, 429: reasons.busy };
  if (Object.hasOwn(byStatus, found.status)) {
    return byStatus[found.status];
  }
  if (!found.status) {
    return found.late ? reasons.late : reasons.unreachable;
  }
  return found.status < 500 ? reasons.refused : reasons.failed;
}

// The red of a write that did not go through (outcome.js's answer): why, and what comes next; known: false when no answer of
// the API's says whether it did.
export function failureOf(found, act, user, words) {
  if (!sure(found)) {
    return { known: false, why: whyUnsure(found, words.lang, whyOf(found, words.lang)), next: words.after.check };
  }
  const step = nextOf(found);
  return { signin: step === "signin", why: reasonOf(found, act, user, words), next: step === "ask" || found.code === "Refused" ? words.askAdmin : words.after[step] };
}

// The same when what a lost write left could not be read (found: the read's answer): nothing is sent again before it is.
export function unreadOf(found, words, check) {
  const ended = found.status === 401;
  return { known: false, signin: ended, why: ended ? words.reasons.ended : words.unread, next: ended ? words.after.signin : words.after.check, check };
}

// What the delete's dialog shows for an answer (project-delete.js's checkedOf, for a User): what goes, from the API's dry run,
// or what keeps the User. The API says what holds one only in its message's text, so the bindings that name it come from
// the list, and else the sentence names the three it can be.
export function deletionOf(found, user, words) {
  const said = words.deletion;
  if (found.ok) {
    if (found.body.result !== "dryRun") {
      return { state: "failed", lines: [words.reasons.failed], rows: [], tab: null, again: true };
    }
    const members = Array.isArray(found.body.members) ? found.body.members : [];
    const invitations = Array.isArray(found.body.invitations) ? found.body.invitations : [];
    const placed = (name) => (user.teams || []).find((each) => each.member === name) || { name: String(name).split(".")[0], lead: false };
    return {
      state: "ready", tab: null, lines: [members.length ? said.leaves(user.id, members.length) : said.goes(user.id), said.final],
      rows: [...members.map(placed).map((team) => ({ name: team.name, line: team.lead ? said.loses : said.team })), ...invitations.map((name) => ({ name: String(name), line: said.invitation }))],
    };
  }
  if (found.code === "NotFound") {
    return { state: "gone", lines: [], rows: [], tab: null };
  }
  const last = lastAdministratorOf(found, words.lang);
  if (last) {
    return { state: "held", tab: null, lines: [last], rows: [] };
  }
  if (found.code === "Refused") {
    return { state: "held", tab: null, lines: [user.direct.length ? said.bindings : said.held(user.id)], rows: user.direct.map((name) => ({ name, line: said.binding })) };
  }
  return { state: "failed", lines: [reasonOf(found, "delete", user.id, words)], rows: [], tab: null, again: found.status !== 401 && found.status !== 403 };
}

// ---- The screen. deps: doc, section, split, kit (actions.js), icon(name), lang(), fetcher, token(), fresh(), me() (GET
// /v1/me's answer), kept (get and set, this device's settings), anchor() (the FAB), trail (back.js), changed() (the shell draws
// what is declared), again() (signs in again), readMe() (GET /v1/me again), polls() (Settings' live updates) and denied() (the API
// refused the list: the person's own profile).
export function usersScreen(deps) {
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
    user: null, users: null, lists: {}, loaded: false, gen: 0, closed: false, held: null, removing: false,
    live: { updated: null, reading: false, failed: false },
    query: "", facet: null, org: null, sort: sortOf(deps.kept.get(KEPT.sort), SORTS), group: groupOf(deps.kept.get(KEPT.group), GROUPS),
  };
  let pick = null;

  // ---- The frame, drawn once.
  const frameNode = h("div", "nk-split");
  frameNode.id = "users-split";
  frameNode.dataset.pane = "list";
  const list = h("section", "nk-pane-list");
  list.id = "users-list";
  const head = h("div", "nk-pane-head");
  const notice = h("p", "nk-notice");
  notice.id = "users-list-notice";
  notice.dataset.tone = "error";
  notice.setAttribute("role", "alert");
  const find = h("label", "nk-find");
  find.setAttribute("role", "search");
  const findIcon = h("span", "nk-find-icon");
  findIcon.setAttribute("aria-hidden", "true");
  findIcon.append(deps.icon("search"));
  const filter = h("input");
  filter.id = "users-filter";
  filter.type = "search";
  filter.autocomplete = "off";
  filter.spellcheck = false;
  find.append(findIcon, filter);
  const chips = h("div", "nk-chips");
  chips.id = "users-chips";
  chips.setAttribute("role", "group");
  const chip = (id, menu) => {
    const node = button("nk-chip", "");
    node.id = `users-${id}`;
    if (menu) {
      node.setAttribute("aria-haspopup", "menu");
    }
    return node;
  };
  const orgChip = chip("organization", true);
  const facetChips = new Map(FACETS.map((id) => [id, chip(id, false)]));
  const groupChip = chip("group", true);
  const sortChip = chip("sort", true);
  sortChip.classList.add("teams-sort");
  // Neither the Organization's menu nor a chip here has a default beside it: each says that it filters (list-head.js).
  for (const node of [orgChip, ...facetChips.values()]) {
    node.dataset.filters = "";
  }
  chips.append(orgChip, ...facetChips.values(), groupChip, sortChip);
  head.append(notice, find, chips);
  const rows = h("div", "nk-pane-rows");
  rows.id = "users-rows";
  list.append(head, rows);
  const one = h("section", "nk-pane-item");
  one.id = "users-one";
  const nothing = h("div", "nk-nothing");
  nothing.id = "users-nothing";
  const nothingIcon = h("span", "nk-nothing-icon");
  nothingIcon.setAttribute("aria-hidden", "true");
  nothingIcon.append(deps.icon("me"));
  const nothingTitle = h("h2");
  const nothingLine = h("p");
  nothing.append(nothingIcon, nothingTitle, nothingLine);
  const header = itemHeader(doc, {
    icon: deps.icon, tags: "teams-tags",
    ids: { head: "users-head", name: "users-name", line: "users-line", facts: "users-facts", back: "users-back", close: "users-close" },
  });
  const fold = factsFold(doc, header.facts);
  const body = h("div", "nk-item-body");
  const main = h("div", "nk-item-main");
  main.id = "users-main";
  body.append(main);
  one.append(nothing, header.head, header.bar, body);
  frameNode.append(list, one);
  section.replaceChildren(frameNode);
  const frame = split.splitFrame(frameNode, {
    words: () => ({ widen: t().widen, narrow: t().narrow }),
    onClose: () => closeItem(),
    onLayout: () => draw(),
  });

  const go = (hash) => {
    if (view.location.hash === hash) {
      draw();
    } else {
      view.location.hash = hash;
    }
  };
  const closeItem = () => {
    state.closed = true;
    go(hashOf(null));
  };
  const anchor = (from) => (from && from.isConnected && from.getClientRects().length ? from : (deps.anchor && deps.anchor()) || section);
  const ask = (sent, wait = READ_FOR) => asked(deps.fetcher, sent, wait);
  const mine = () => String((deps.me() || {}).user || "");
  const may = () => isAdministrator(deps.me());
  const userOf = (id) => (state.users || []).find((each) => each.id === id) || null;
  const groupsNow = () => usersRows(state.users || [], { query: state.query, facet: state.facet, org: state.org, sort: state.sort, group: state.group, words: t() });
  const shownIds = () => [...new Set(groupsNow().flatMap((group) => group.users.map((each) => each.id)))];
  // Every team there is, for the forms; null when they could not be read, and no form changes a team then.
  const teamsNow = () => {
    const { teams, members, organizations, projects } = state.lists;
    if (!teams || !members) {
      return null;
    }
    const pathOf = pathsOf(organizations, projects);
    return teams.filter(idOf).map((item) => ({ id: idOf(item), name: nameOf(item), path: pathOf(specOf(item).owner).path })).sort((a, b) => byText(a.name, b.name) || byText(a.path, b.path));
  };

  const choose = () => {
    const ids = shownIds();
    const first = !state.closed && frame.first();
    // The first User the list chose by itself stays chosen when a read puts another one first (#3510).
    const held = first && ids.includes(state.held) ? state.held : null;
    // One named by the address shows whatever the filters hide; one that does not exist leaves nothing chosen.
    return userOf(state.user || pickOf(ids, held, first));
  };

  // ---- Reading: the Users, then what they are in. A list that fails keeps the one on screen (#3510, NDS RL3 and RL5).
  const redraw = () => keepFocus(frameNode, draw);
  const changed = () => {
    if (!section.hidden) {
      deps.changed();
    }
  };

  async function load({ skeleton = false } = {}) {
    const gen = ++state.gen;
    if (skeleton) {
      split.loading(frameNode, true);
      draw();
    }
    state.live = { ...state.live, reading: true };
    changed();
    await deps.fresh();
    const read = (url) => ask(readRequest(url, deps.token()));
    const found = await read(USERS);
    if (gen !== state.gen) {
      return;
    }
    let denied = deniedBy(found, deps.me());
    if (denied === "ask") {
      await deps.readMe().catch((error) => console.error(error));
      if (gen !== state.gen) {
        return;
      }
      denied = may() ? "no" : "yes";
    }
    if (denied === "yes") {
      // No right to list them, or no more: nothing read stays, and the person has their own profile.
      Object.assign(state, { users: null, lists: {}, loaded: false, live: { ...state.live, reading: false, failed: false, updated: null } });
      split.loading(frameNode, false);
      draw();
      if (may()) {
        // The profile says who administers the platform: it is read again before the person is led there.
        await deps.readMe().catch((error) => console.error(error));
        if (gen !== state.gen) {
          return;
        }
      }
      deps.denied();
      return;
    }
    const urls = { teams: TEAMS, members: MEMBERS, bindings: BINDINGS, organizations: ORGANIZATIONS, projects: PROJECTS };
    const others = await Promise.all(Object.entries(urls).map(async ([key, url]) => [key, await read(url)]));
    await released(doc);
    if (gen !== state.gen) {
      return;
    }
    state.held = pick ? pick.id : null;
    const itemsOf = (answer, before) => (answer.ok && Array.isArray(answer.body.items) ? answer.body.items : lost(answer) && before ? before : null);
    const lists = { users: itemsOf(found, state.lists.users), ...Object.fromEntries(others.map(([key, answer]) => [key, itemsOf(answer, state.lists[key])])) };
    const missed = [found, ...others.map(([, answer]) => answer)].filter(lost);
    const failed = missed.some((answer) => answer.status === 401) ? "ended" : missed.length > 0;
    Object.assign(state, { lists, users: lists.users ? usersOf(lists) : null, loaded: true, live: { ...state.live, reading: false, failed, updated: failed ? state.live.updated : Date.now() } });
    split.loading(frameNode, false);
    redraw();
  }

  // ---- Writing.
  const nextStep = (found, again) => {
    const words = t();
    const next = nextOf(found);
    if (next === "ask" || found.code === "Refused") {
      return words.askAdmin;
    }
    return next === "signin" && deps.again ? { label: words.signinAgain, run: () => deps.again() }
      : next === "change" ? { label: words.refreshList, run: () => load() } : { label: words.tryAgain, run: again };
  };

  // The User as the API holds it now: { object }, null when there is none; { found }, the answer that did not say it.
  const readUser = async (id) => {
    const found = await ask(readRequest(at(id), deps.token()), CHECK_FOR);
    return found.ok && found.body.object ? { object: found.body.object } : found.code === "NotFound" ? { object: null } : { found: found.ok ? {} : found };
  };
  const heldBy = (found) => found.code === "Held" || Boolean(found.ok && found.body && found.body.held);

  // Disable or enable, at once, a switch that keeps its snack (NDS AF5); the API refuses one's own (#3333). With no answer the
  // list read again decides, and Try again reads it before it sends anything.
  const stateKey = (id) => `user-state:${id}`;
  function toggle(user, from, lost = false) {
    const off = !user.off;
    return kit.busy(from, async () => {
      const words = t();
      const landed = () => {
        const now = userOf(user.id);
        return !state.live.failed && Boolean(now) && now.made === user.made && now.off === off;
      };
      const done = () => kit.snack(anchor(from), (off ? words.disabled : words.enabled)(user.id));
      const said = (found, maybe) => kit.refused(anchor(from), {
        what: (maybe ? (off ? words.maybeDisabled : words.maybeEnabled) : (off ? words.notDisabled : words.notEnabled))(user.id),
        why: maybe && found.unread ? words.unread : sure(found) ? reasonOf(found, off ? "disable" : "enable", user.id, words) : whyUnsure(found, words.lang, whyOf(found, words.lang)),
        next: nextStep(found, () => toggle(user, from, maybe)),
      }).catch((error) => console.error(error));
      if (lost) {
        await load();
        if (landed()) {
          done();
          return;
        }
        const now = userOf(user.id);
        if (state.live.failed) {
          said({ unread: true, ...(state.live.failed === "ended" ? { status: 401 } : {}) }, true);
          return;
        }
        if (!now || now.made !== user.made) {
          said({ status: 404, code: "NotFound" }, false);
          return;
        }
      }
      const found = await ask(updateRequest(user.id, { disabled: off }, deps.token()), ACT_FOR);
      if (heldBy(found)) {
        kit.snack(anchor(from), words.waits(user.id));
        return;
      }
      if (found.ok || !sure(found)) {
        await load();
      }
      if (found.ok || (!sure(found) && landed())) {
        done();
        return;
      }
      said(found, !sure(found));
    }, { key: stateKey(user.id) }).catch((error) => console.error(error));
  }

  // A User's teams, one Member at a time, the ones joined first so nobody is without access meanwhile. One refused stops no
  // other. Answers { failed: [{ team, act, name, why, red, lost }], held: [{ team, act, name }] }: those not done, each with the
  // red it is, and those an approval holds. members: the Member to delete, by its team.
  async function writeTeams(user, { add, drop }, members) {
    const words = t();
    const failed = [];
    const held = [];
    const names = new Map((teamsNow() || []).map((team) => [team.id, team.name]));
    for (const [act, team] of [...add.map((id) => ["join", id]), ...drop.map((id) => ["leave", id])]) {
      const sent = act === "join" ? memberRequest(team, user, "", deps.token()) : removeRequest(members.get(team), deps.token());
      const found = await ask(sent, ACT_FOR);
      // What was asked for is there already: another administrator's doing, or a try before whose answer was lost.
      const already = act === "join" ? found.code === "AlreadyExists" : found.code === "NotFound";
      if (heldBy(found)) {
        held.push({ team, act, name: names.get(team) || team, hold: found.ok && found.body.held });
      } else if (!found.ok && !already) {
        const red = failureOf(found, act, user, words);
        failed.push({ team, act, name: names.get(team) || team, why: red.why, red, lost: red.known === false });
      }
    }
    return { failed, held };
  }
  // What waits for an approval, kept across the tries, team -> { act, name }: a change done since is no longer waited for.
  const keepWaiting = (waiting, sent, { failed, held }) => {
    for (const team of [...sent.add, ...sent.drop].filter((id) => !failed.some((each) => each.team === id))) {
      waiting.delete(team);
    }
    for (const { team, act, name, hold } of held) {
      waiting.set(team, { act, name, hold });
    }
  };
  // The changes with no answer, team -> join or leave: one is forgotten when it is seen as landed, or done by a later try. One
  // not seen yet may still land.
  const keepUnsure = (unsure, sent, { failed }) => {
    for (const team of [...sent.add, ...sent.drop].filter((id) => !failed.some((each) => each.team === id))) {
      unsure.delete(team);
    }
    for (const { team, act } of failed.filter((each) => each.lost)) {
      unsure.set(team, act);
    }
  };
  const forgetLanded = (unsure, now) => {
    for (const [team] of [...unsure].filter(([id, act]) => now.has(id) === (act === "join"))) {
      unsure.delete(team);
    }
  };
  const waitingSaid = (user, waiting, words) => {
    const named = (act) => [...waiting.values()].filter((each) => each.act === act).map((each) => each.name).join(", ");
    const [joins, leaves] = [named("join"), named("leave")];
    return [joins && words.joinWaits(user, joins), leaves && words.leaveWaits(user, leaves)].filter(Boolean).join(" ");
  };
  // Says the teams that wait for an approval, then those of which nobody knows whether theirs was asked for. said: other words for the first.
  const tellWaiting = async (at, user, waiting, words, said = "") => {
    const entries = [...waiting];
    const doubts = entries.filter(([, each]) => heldUnknown(each.hold));
    const sureOnes = new Map(entries.filter(([, each]) => !heldUnknown(each.hold)));
    if (sureOnes.size) {
      await kit.snack(at, (!doubts.length && said) || waitingSaid(user, sureOnes, words));
    }
    if (doubts.length) {
      await sayHeld(kit, at, { hold: doubts[0][1].hold, name: `${user} (${doubts.map(([, each]) => each.name).join(", ")})`, waits: "", lang: words.lang, undo: "member" });
    }
  };
  // One red for all the teams that were not done.
  const failedTeams = (failed, words) => {
    const { red } = failed.find((each) => each.red.signin) || failed.find((each) => each.lost) || failed[0];
    return { ...red, ...(failed.some((each) => each.lost) ? { known: false } : {}), why: red.signin ? red.why : failed.map((each) => words.teamFailed(each.name, each.why)).join(" ") };
  };
  // The teams a User is in as the API holds them now: { now: team -> { member, made, held } }, or { found }.
  const readTeams = async (user) => {
    const found = await ask(readRequest(MEMBERS, deps.token()), CHECK_FOR);
    if (!found.ok || !Array.isArray(found.body.items)) {
      return { found: found.ok ? {} : found };
    }
    return { now: new Map(found.body.items.filter((item) => specOf(item).user === user).map((item) => [specOf(item).team, { member: idOf(item), made: madeOf(item), held: isHeld(item) }])) };
  };

  async function remove(user, from) {
    if (state.removing) {
      return;
    }
    state.removing = true;
    const words = t();
    const { reasons } = words;
    const said = {
      ...deleteTextOf(deps.lang()), ...words.deletion, remove: words.remove, cancel: words.cancel, close: words.close, waits: words.waits(user.id),
      ended: reasons.ended, forbidden: () => reasons.forbidden, busy: reasons.busy, conflict: reasons.changed, refused: reasons.refused, failed: reasons.failed, look: words.after.check, ask: words.askAdmin,
    };
    const before = { ids: shownIds(), at: view.location.hash, chosen: Boolean(pick) && pick.id === user.id };
    let answer = null;
    let reread = null;
    // Out of the list at once, its item closed, under the green; then everything read again.
    let taken = false;
    const landed = () => {
      if (taken) {
        return;
      }
      taken = true;
      state.users = (state.users || []).filter((each) => each.id !== user.id);
      if (!section.hidden) {
        if (before.chosen && view.location.hash === before.at) {
          state.user = null;
          state.closed = !frame.two();
          view.history.replaceState(view.history.state, "", hashOf(null));
        }
        draw();
      }
    };
    try {
      const sent = (dryRun, wait) => ask(deleteRequest(user.id, deps.token(), dryRun), wait);
      // A delete whose answer never came: what the API holds is read before anything else is sent, and a User made again
      // under the handle is not the one asked about.
      let lost = false;
      let unread = false;
      const settled = async () => {
        const read = await readUser(user.id);
        return read.found || (!read.object || madeOf(read.object) !== user.made ? { ok: false, status: 404, code: "NotFound" } : null);
      };
      const send = async () => {
        const now = lost ? await settled() : null;
        unread = Boolean(now) && now.code !== "NotFound";
        if (now) {
          // One that could not be read is no refusal of the delete: nothing was sent.
          return now.code === "NotFound" || now.status === 401 ? now : { ok: false, message: null, late: Boolean(now.late) };
        }
        const found = await sent(false, ACT_FOR);
        lost = lost || !sure(found);
        return found.ok && found.body.held ? { ok: false, status: 409, code: "Held", message: null } : found;
      };
      answer = await deleteDialog(anchor(from), { doc, kit, lang: deps.lang(), icon: deps.icon }, {
        id: user.id, name: user.id, shown: user.id, command: commandOf("delete", { user: user.id }), heldCommand: `${commandOf("delete", { user: user.id })} --dry-run`, cli: cli(),
        words: said, read: (found) => deletionOf(found, user, words), send, landed,
        feedback: (already) => {
          const ends = words.ends.remove(user.id);
          return { ...ends, ...(already ? { saved: ends.already } : {}), ...(unread ? { failed: ends.unknown } : {}) };
        },
        check: async () => (lost && await settled()) || sent(true, CHECK_FOR),
        unsure: () => {
          reread = load();
        },
      });
    } finally {
      state.removing = false;
    }
    await reread;
    if (!answer) {
      refocus(from, user.id);
      return;
    }
    landed();
    if (!section.hidden) {
      const next = nextRow(before.ids, user.id, shownIds());
      const row = next && rows.querySelector(`[data-kind="user"][data-id="${next}"]`);
      (row || filter).focus({ preventScroll: true });
    }
    // Gone before anything was pressed: no green said it.
    if (!answer.said) {
      kit.snack(anchor(null), (answer.deleted ? words.deleted : words.alreadyDeleted)(user.id));
    }
    await load();
  }

  // ---- The forms.
  const refusalLine = () => {
    const node = h("p", "nk-notice");
    node.dataset.tone = "error";
    node.setAttribute("role", "alert");
    node.hidden = true;
    return { node, say: (text, tone = "warning") => {
      node.dataset.tone = tone;
      node.textContent = text;
      node.hidden = !text;
    } };
  };
  // A form closed: the focus is back on what opened it, or on the one drawn in its place when the lists were read behind.
  const refocus = (from, id) => {
    if ((from && from.isConnected) || (doc.activeElement && doc.activeElement !== doc.body)) {
      return;
    }
    const role = from && from.dataset.role;
    const drawn = [role && one.querySelector(`[data-role="${CSS.escape(role)}"]`), rows.querySelector(`[data-kind="user"][data-id="${CSS.escape(id)}"]`), filter];
    const next = drawn.find((node) => node && node.getClientRects().length);
    if (next) {
      next.focus({ preventScroll: true });
    } else {
      // Another screen was opened under the box: something of that one.
      kit.focusShown(section);
    }
  };
  const plain = (input) => {
    input.autocomplete = "off";
    input.spellcheck = false;
    input.setAttribute("autocapitalize", "none");
  };
  const emailField = (value) => {
    const words = t();
    const box = kit.field(doc, { name: "email", label: words.email, value, required: true, help: words.emailHint, placeholder: "name@example.com" });
    const input = box.querySelector("input");
    input.type = "email";
    plain(input);
    // Said once the person leaves the field, never while they type its first letters.
    input.addEventListener("change", () => kit.mark(box, emailProblem(input.value, words)));
    return { box, input };
  };

  // The teams of a form: those the User is in, each with its remove, and a search of the others. One taken out stays in the
  // list, struck through, with Undo, until Save. was and wanted: the teams' ids, wanted changed in place. held: the teams that
  // stay, with no remove. command: the form's button, before the list of every other team, which can be long.
  function teamsPicker(all, was, wanted, onChange, { held = new Set(), command = null } = {}) {
    const words = t();
    const box = h("div", "users-teams");
    const title = h("p", "nk-field-label");
    const current = h("ul", "nk-list users-teams-now");
    const search = kit.field(doc, { name: "team", label: words.addTeam, placeholder: words.searchTeams });
    const input = search.querySelector("input");
    input.type = "search";
    plain(input);
    const others = h("ul", "nk-list users-teams-found");
    others.setAttribute("aria-label", words.teamsToAdd);
    current.setAttribute("aria-label", words.memberOf);
    const row = (team, line, name, end) => {
      const item = h("li");
      const inner = h("div", "nk-row");
      const mark = h("span", "nk-row-icon");
      mark.append(deps.icon("groups"));
      const text = h("div", "nk-row-text");
      const titled = h("div", "nk-row-title");
      titled.append(...name);
      text.append(titled, h("div", "nk-row-line", line));
      const last = h("div", "nk-row-end");
      last.append(...(end ? [end] : []));
      inner.dataset.team = team.id;
      inner.append(mark, text, last);
      item.append(inner);
      return item;
    };
    const act = (id, kind, label, word) => {
      const node = button("nk-button", word, { variant: "text", team: id, pick: kind });
      node.setAttribute("aria-label", label);
      return node;
    };
    const drawTeams = () => {
      const typed = input.value.trim().toLowerCase();
      const inIt = all.filter((team) => wanted.has(team.id) || was.includes(team.id));
      const rest = all.filter((team) => !wanted.has(team.id) && !was.includes(team.id));
      const found = rest.filter((team) => !typed || team.name.toLowerCase().includes(typed) || team.path.toLowerCase().includes(typed));
      title.textContent = `${words.memberOf} · ${words.teamCount(wanted.size)}`;
      current.replaceChildren(...(inIt.length ? inIt.map((team) => {
        if (!wanted.has(team.id)) {
          return row(team, words.losesOnSave(team.path), [h("s", "", team.name), stateChip(doc, "attention", words.removed)], act(team.id, "keep", words.undoOf(team.name), words.undo));
        }
        if (held.has(team.id)) {
          return row(team, words.ownAdmin, [h("span", "", team.name)], null);
        }
        return row(team, words.teamOf(team.path), [h("span", "", team.name), ...(was.includes(team.id) ? [] : [stateChip(doc, "info", words.fresh)])], act(team.id, "drop", words.removeFrom(team.name), words.removeWord));
      }) : [h("li", "users-teams-none", `${words.inNoTeam}. ${words.noTeamYet}`)]));
      others.replaceChildren(...(found.length ? found.map((team) => row(team, words.teamOf(team.path), [h("span", "", team.name)], act(team.id, "add", words.addToOne(team.name), words.addWord)))
        : [h("li", "users-teams-none", rest.length ? words.noTeamMatch : words.everyTeam)]));
    };
    box.addEventListener("click", (event) => {
      const target = event.target.closest("[data-pick]");
      if (!target || target.disabled) {
        return;
      }
      const { team, pick: kind } = target.dataset;
      if (kind === "drop") {
        wanted.delete(team);
      } else {
        wanted.add(team);
        // What was searched is found: the list goes back to every other team.
        input.value = kind === "add" ? "" : input.value;
      }
      drawTeams();
      // The button pressed is gone: the one the team has now, else the search.
      (box.querySelector(`[data-pick][data-team="${CSS.escape(team)}"]`) || input).focus();
      onChange();
    });
    input.addEventListener("input", drawTeams);
    box.append(title, current, ...(command ? [command] : []), search, others);
    drawTeams();
    return box;
  }

  // The sheets' verb sleeps until there is something to save.
  const verbOf = (node) => node.closest(".nk-sheet") && node.closest(".nk-sheet").querySelector('[data-act="ok"]');

  async function editProfile(user, from) {
    const words = t();
    const form = h("div", "teams-form");
    const refusal = refusalLine();
    const handle = kit.field(doc, { name: "handle", label: words.handle, value: user.id, readonly: true, help: words.handleLocked });
    lockField(doc, deps, handle);
    const email = emailField(user.email);
    form.append(refusal.node, handle, email.box);
    const meanwhile = meanwhileOf(words.lang);
    // Whether the answer of a Save never came: what the API holds is read before anything is said to be saved. sent: the
    // e-mails of those, this form's own when they are there; blind: whether nothing was read since. first: the e-mail the
    // form is held against, the one at the opening or the last read (#4545).
    let lost = false;
    let blind = false;
    let sent = [];
    let first = user.email;
    let reading = null;
    const sync = () => {
      const typed = email.input.value.trim();
      const ok = verbOf(form);
      if (ok) {
        // After a save with no answer the opening e-mail may be a change too.
        ok.disabled = (!lost && typed === first) || Boolean(emailProblem(typed, words));
      }
    };
    email.input.addEventListener("input", sync);
    const took = () => {
      reading = load();
      return true;
    };
    // What the API holds now, read before every write: true when it is all that is typed, null when it may be written, what to
    // answer when it could not be read, or the form back when somebody else changed it too.
    const settled = async () => {
      const { object, found } = await readUser(user.id);
      if (found) {
        const red = unreadOf(found, words, lost ? check : null);
        return lost ? red : { ...red, known: true, why: red.signin ? red.why : found.status === 403 ? failureOf(found, "email", user.id, words).why : meanwhile.unchecked, next: red.signin ? red.next : words.after.again };
      }
      if (!object || madeOf(object) !== user.made) {
        return { why: words.reasons.gone, next: "" };
      }
      const typed = email.input.value.trim();
      const now = String(specOf(object).email || "");
      const how = metOf({ first, typed, now, sent }, sameMail);
      const missing = blind && sameMail(now, first);
      sent = sameMail(now, first) ? sent : [];
      first = now;
      blind = false;
      sync();
      if (lost ? sameMail(now, typed) : now === typed) {
        return took();
      }
      if (how) {
        reading = load();
        return () => {
          refusal.say(meanwhile.changed, "error");
          sayNow(doc, email.box, meanwhile.nowIs(now || meanwhile.none));
          email.input.focus();
        };
      }
      // The first read since the lost write does not have it: never done, or undone by somebody else since.
      return missing ? () => refusal.say(words.notSaved) : null;
    };
    const check = async () => {
      const now = await settled();
      return now === true || typeof now === "function" ? now : () => refusal.say(now ? now.why : words.notSaved);
    };
    const send = async () => {
      const now = await settled();
      if (now) {
        return now;
      }
      const typed = email.input.value.trim();
      const found = await ask(updateRequest(user.id, { email: typed }, deps.token()), ACT_FOR);
      if (heldBy(found)) {
        return found.ok ? { held: true } : () => refusal.say(words.waits(user.id));
      }
      if (found.ok) {
        return took();
      }
      if (!sure(found)) {
        lost = true;
        sent.push(typed);
        // Read at once: a landing nobody saw could be undone by somebody else before Try again.
        const left = await settled();
        if (left === true || typeof left === "function") {
          return left;
        }
        blind = Boolean(left) && left.known === false;
      }
      if (!sure(found) || found.code === "NotFound") {
        reading = load();
      }
      return { ...failureOf(found, "email", user.id, words), check: lost ? check : null };
    };
    const save = async () => {
      refusal.say("");
      sayNow(doc, email.box, "");
      email.input.readOnly = true;
      try {
        return await send();
      } finally {
        email.input.readOnly = false;
      }
    };
    const shown = kit.sheet(anchor(from), {
      title: words.editProfile(user.id), body: form, verb: words.save, command: commandOf("email", { user: user.id }), words: cli(), save, feedback: words.ends.save(user.id),
    });
    sync();
    const done = await shown;
    refocus(from, user.id);
    if (done === "held") {
      kit.snack(anchor(from), words.waits(user.id));
    }
    await reading;
  }

  // One's own teams wait for the access to be read: without it nobody can tell which one gives the platform role.
  const mayChangeTeams = (user) => may() && Boolean(user.teams) && Boolean(state.lists.teams) && (user.id !== mine() || Boolean(user.access));

  async function editTeams(user, from) {
    const all = teamsNow();
    if (!all || !user.teams || !mayChangeTeams(user)) {
      return;
    }
    const words = t();
    let members = new Map(user.teams.map((team) => [team.id, team.member]));
    const made = new Map(user.teams.map((team) => [team.id, team.made]));
    // A team of the User's that the list of teams does not hold is no choice here: it stays as it is.
    let was = user.teams.map((team) => team.id).filter((id) => all.some((team) => team.id === id));
    const wanted = new Set(was);
    // One's own place in a team that makes one a platform administrator is another administrator's to take: the API would let
    // the last one go.
    const held = new Set(user.id === mine() ? user.access.filter((each) => each.role === ADMINISTRATOR && each.path === null).map((each) => each.teamId) : []);
    const form = h("div", "teams-form");
    const refusal = refusalLine();
    let touched = false;
    // lost: whether the answer of a change never came: the teams are read before anything is sent again. unsure: those
    // changes, until they are seen as landed. partly: whether some of what was asked is done. waiting: what an
    // approval holds.
    let lost = false;
    let partly = false;
    // blind: the changes with no answer that nothing was read of since: one that is not there now may have been undone by
    // somebody else, so it is said before it is sent again (#4545).
    let blind = false;
    const unsure = new Map();
    const waiting = new Map();
    const changes = () => changesOf(was, [...wanted]);
    const sync = () => {
      const ok = verbOf(form);
      if (ok) {
        // After a change with no answer, the opening teams may be a change too.
        ok.disabled = !lost && !changes().add.length && !changes().drop.length;
      }
    };
    const command = kit.commandButton(doc, () => commandOf("teams", { user: user.id, ...changes() }), { words: cli() });
    const redrawPicker = () => {
      form.replaceChildren(refusal.node, teamsPicker(all, was, wanted, sync, { held, command }));
    };
    redrawPicker();
    let reading = null;
    const took = () => {
      reading = load();
      return true;
    };
    // Nothing is left to send: green for what is done, and what only waits is said to wait.
    const ended = () => (waiting.size && !partly ? { held: true } : took());
    // What lost changes left, read again: what was and what is wanted follow it, a team somebody else changed meanwhile stays as
    // they left it, and one given back since is not taken out again. A team sent with no answer is this sheet's own change, so
    // what the person chose for it since stands. Resolves true when nothing is left to do, null when
    // something is, or what to answer.
    const settled = async () => {
      const { now, found } = await readTeams(user.id);
      if (found) {
        return unreadOf(found, words, check);
      }
      const holds = (id) => now.has(id) && now.get(id).held;
      const waits = (id, act) => waiting.has(id) && waiting.get(id).act === act;
      const listed = (id) => all.some((team) => team.id === id);
      for (const [id, act] of unsure) {
        partly = partly || (act === "join" ? now.has(id) && !holds(id) : !now.has(id));
      }
      for (const id of [...now.keys()].filter((each) => listed(each) && wanted.has(each))) {
        if (holds(id) && !was.includes(id)) {
          waiting.set(id, { act: "join", name: all.find((team) => team.id === id).name });
        } else if (!holds(id) && waits(id, "join")) {
          waiting.delete(id);
          partly = true;
        }
      }
      // What waits for an approval stays as it was asked, whether the list shows it yet or not.
      const here = [...new Set([...now.keys(), ...[...waiting.keys()].filter((id) => waits(id, "join"))])].filter((id) => listed(id) && !waits(id, "leave"));
      const givenBack = (id) => made.has(id) && now.has(id) && now.get(id).made !== made.get(id);
      for (const id of here.filter((each) => !wanted.has(each) && unsure.get(each) !== "join" && (!was.includes(each) || givenBack(each)))) {
        wanted.add(id);
      }
      for (const id of was.filter((each) => wanted.has(each) && !here.includes(each) && unsure.get(each) !== "leave")) {
        wanted.delete(id);
      }
      was = here;
      members = new Map(here.map((id) => [id, now.has(id) ? now.get(id).member : `${id}.${user.id}`]));
      for (const [id, each] of now) {
        made.set(id, each.made);
      }
      forgetLanded(unsure, now);
      redrawPicker();
      const left = changes();
      const missing = blind ? [...unsure].filter(([id, act]) => (act === "join" ? left.add : left.drop).includes(id)) : [];
      blind = false;
      if (missing.length) {
        return () => refusal.say(missing.map(([id]) => words.teamFailed(all.find((team) => team.id === id).name, words.notSaved)).join(" "));
      }
      return left.add.length || left.drop.length ? null : ended();
    };
    const check = async () => {
      const now = await settled();
      return now === true || typeof now === "function" || (now && now.held) ? now : () => refusal.say(now ? now.why : words.notSaved);
    };
    const send = async () => {
      const now = lost ? await settled() : null;
      if (now) {
        return now;
      }
      const sent = changes();
      const answer = await writeTeams(user.id, sent, members);
      const { failed, held: holds } = answer;
      keepWaiting(waiting, sent, answer);
      partly = partly || failed.length + holds.length < sent.add.length + sent.drop.length;
      if (!failed.length) {
        return ended();
      }
      // What was done is done: the next Save sends only what is left.
      const left = failed.map((each) => each.team);
      for (const id of sent.add.filter((each) => !left.includes(each))) {
        members.set(id, `${id}.${user.id}`);
        // Made just now: the one read at the opening, if any, is not this one.
        made.delete(id);
      }
      was = [...sent.add.filter((id) => !left.includes(id)), ...was.filter((id) => !sent.drop.includes(id) || left.includes(id))];
      keepUnsure(unsure, sent, answer);
      lost = lost || unsure.size > 0;
      redrawPicker();
      let still = failed;
      if (failed.some((each) => each.lost)) {
        // Read at once: a landing nobody saw could be undone by somebody else before Try again.
        const now = await settled();
        if (now === true || (now && now.held)) {
          return now;
        }
        blind = Boolean(now);
        const { add, drop } = changes();
        still = failed.filter(({ team, act }) => (act === "join" ? add : drop).includes(team));
      }
      return { ...failedTeams(still.length ? still : failed, words), check: lost ? check : null };
    };
    const save = async () => {
      refusal.say("");
      form.inert = true;
      touched = true;
      try {
        return await send();
      } finally {
        form.inert = false;
      }
    };
    const shown = kit.sheet(anchor(from), {
      title: words.editTeams(user.id), body: form, verb: words.save, save,
      feedback: () => {
        const ends = words.ends.save(user.id);
        return partly ? { ...ends, failed: ends.partly } : ends;
      },
    });
    sync();
    const done = await shown;
    refocus(from, user.id);
    if (waiting.size) {
      tellWaiting(anchor(from), user.id, waiting, words, done === "held" ? words.waits(user.id) : "").catch((error) => console.error(error));
    }
    if (touched) {
      await (reading || load());
    }
  }

  // New user: the wizard of New environment (env-create.js's look), a step per subject and a review, whose Create ends in the
  // outcome that fills it (#4472). landed(user) is called as soon as it is made with its teams, under the green. Resolves
  // null when nothing was made, or { user, held: it waits for an approval, waiting: the teams that do }.
  function newUserDialog(from, landed) {
    const words = t();
    const all = teamsNow() || [];
    const taken = (state.users || []).map((each) => each.id);
    const wanted = new Set();
    // made: the User, once the API holds it: what is left then is its teams, those asked for, those joined and those whose
    // answer never came.
    // lost: the handles whose create had no answer, read before they are sent again.
    // hold: the answer's held field, of a User that waits for an approval.
    const st = { hold: true, step: 0, furthest: 0, sending: false, lost: new Set(), made: "", joined: [], unjoined: [], asked: new Set(), unsure: new Map(), waiting: new Map() };
    const answerOf = (end) => (end === "held" ? { user: handleNow(), held: st.hold, waiting: new Map() } : st.made ? { user: st.made, held: false, waiting: st.waiting } : null);
    let handleNow = () => "";
    return kit.modal(anchor(from), (box, close) => {
      box.className = "env-wiz";
      box.setAttribute("role", "dialog");
      box.setAttribute("aria-label", words.newUser);
      const top = h("div", "env-wiz-top");
      const bar = h("header", "env-wiz-head");
      const shut = button("nk-icon-action", null, { act: "close" });
      shut.setAttribute("aria-label", words.close);
      shut.append(deps.icon("close"));
      bar.append(shut, h("h2", "env-wiz-title", words.newUser));
      const track = h("nav", "env-track");
      track.setAttribute("aria-label", words.stepsLabel);
      const compact = h("div", "env-track-c");
      top.append(bar, track, compact);
      const pane = h("div", "env-wiz-pane");
      pane.setAttribute("role", "group");
      pane.tabIndex = -1;
      const foot = h("footer", "env-wiz-foot");
      const failure = h("p", "env-wiz-error");
      failure.setAttribute("role", "alert");
      const back = button("nk-button", words.back, { act: "back", variant: "outlined" });
      const next = button("nk-button", words.next, { act: "next", variant: "filled" });
      foot.append(failure, back, h("span", "env-wiz-gap"), next);
      box.append(top, pane, foot);

      const handleBox = kit.field(doc, { name: "handle", label: words.handle, required: true, help: words.handleHint, placeholder: "ana" });
      const handle = handleBox.querySelector("input");
      plain(handle);
      const email = emailField("");
      const name = () => handle.value.trim();
      handleNow = name;
      const ready = () => !handleProblem(name(), taken, words) && !emailProblem(email.input.value, words);
      const said = (step) => [name(), words.teamCount(wanted.size), ""][step];

      const drawTrack = () => {
        const last = st.step === words.steps.length - 1;
        track.replaceChildren(...words.steps.map((title, step) => {
          const marker = button("", null, { step: String(step), st: step < st.step ? "done" : step === st.step ? "cur" : "next" });
          if (step === st.step) {
            marker.setAttribute("aria-current", "step");
          }
          marker.disabled = st.sending || (step > st.step && !(ready() && step <= st.furthest));
          marker.append(h("i", "env-track-bar"), h("b", "env-track-t", title), h("small", "env-track-v", step === st.step ? words.now : step < st.step ? said(step) : words.notYet));
          return marker;
        }));
        const segments = h("span", "env-track-segs");
        segments.setAttribute("aria-hidden", "true");
        segments.append(...words.steps.map((_, step) => {
          const segment = h("i");
          segment.toggleAttribute("data-done", step <= st.step);
          return segment;
        }));
        const where = h("b", "env-track-where", words.step(st.step + 1, words.steps.length));
        where.append(h("span", "", words.steps[st.step]));
        compact.replaceChildren(segments, where, h("small", "", st.step ? words.steps.slice(0, st.step).map((_, step) => said(step)).join(" · ") : words.then(words.steps.slice(1).join(", "))));
        pane.setAttribute("aria-label", words.steps[st.step]);
        back.hidden = st.step === 0;
        back.disabled = shut.disabled = st.sending;
        next.textContent = !last ? words.next : st.made ? words.save : words.create;
        next.disabled = st.sending || !ready();
      };
      handle.addEventListener("input", () => {
        kit.mark(handleBox, name() ? handleProblem(name(), taken, words) : "");
        failure.textContent = "";
        drawTrack();
      });
      email.input.addEventListener("input", () => {
        failure.textContent = "";
        drawTrack();
      });

      const card = (step, title, lines) => {
        const part = h("section", "env-rv-card");
        const headed = h("header");
        const edit = button("nk-button", words.edit, { step: String(step), variant: "text" });
        edit.setAttribute("aria-label", `${words.edit}: ${title}`);
        headed.append(h("h4", "", title), edit);
        part.append(headed, ...lines.map(([key, value]) => {
          const line = h("div", "env-rv-row");
          const said = h("b");
          said.append(h("bdi", "", value));
          line.append(h("span", "", key), said);
          return line;
        }));
        return part;
      };
      const steps = [
        () => {
          const form = h("div", "env-wiz-form");
          form.append(handleBox, email.box);
          return [h("p", "env-wiz-lead", words.leadLine), form];
        },
        () => [h("p", "env-wiz-lead", words.teamsLine(name())), teamsNow() ? teamsPicker(all, st.joined, wanted, drawTrack) : h("p", "users-teams-none", words.teamsUnread)],
        () => {
          const cards = h("div", "env-rv-cards");
          const names = all.filter((team) => wanted.has(team.id)).map((team) => team.name).join(", ");
          cards.append(card(0, words.steps[0], [[words.handle, name()], [words.email, email.input.value.trim()]]), card(1, words.steps[1], [[words.teamCount(wanted.size), names || words.inNoTeam]]));
          const note = h("p", "nk-notice");
          note.dataset.tone = "neutral";
          note.append(deps.icon("attention"), h("span", "", words.noAccessYet(name())));
          const show = h("div", "env-rv-cli");
          show.append(kit.commandButton(doc, () => commandOf("create", { user: name(), add: [...wanted] }), { words: cli() }));
          return [h("p", "env-wiz-lead", words.reviewLine), cards, ...(wanted.size ? [] : [note]), show];
        },
      ];
      const goTo = (step) => {
        st.step = step;
        st.furthest = Math.max(st.furthest, step);
        failure.textContent = "";
        pane.replaceChildren(h("h3", "env-wiz-h", words.steps[step]), ...steps[step]());
        pane.scrollTop = 0;
        drawTrack();
        // Review: the pane, never Create, so a held Enter that brought it there does not create.
        (step === 0 ? handle : step === 1 ? pane.querySelector('input[name="team"]') || pane : pane).focus();
      };

      const teamNames = (ids) => ids.map((id) => (all.find((team) => team.id === id) || { name: id }).name).join(", ");
      const failing = (text) => () => {
        failure.textContent = text;
      };
      const takenNow = (user) => () => {
        goTo(0);
        kit.mark(handleBox, words.handleTaken(user));
      };
      // The User is there: its handle and its e-mail are written, and only its teams are left to change.
      const made = (user) => {
        st.made = user;
        handle.readOnly = email.input.readOnly = true;
      };
      // What a create with no answer left: { held }, true once it is made with what is typed, null when it is not there, or what to
      // answer: one with another e-mail is not the one typed now.
      const settled = async (user) => {
        const { object, found } = await readUser(user);
        if (found) {
          return unreadOf(found, words, check);
        }
        if (!object) {
          return null;
        }
        if (!sameMail(specOf(object).email, email.input.value)) {
          load();
          return takenNow(user);
        }
        if (isHeld(object)) {
          return { held: true };
        }
        made(user);
        return true;
      };
      const notJoined = () => () => {
        goTo(1);
        failure.textContent = words.notJoined(st.made, teamNames(changesOf(st.joined, [...wanted]).add));
      };
      const done = () => {
        landed(st.made);
        return true;
      };
      const teamsLeft = () => {
        const { add, drop } = changesOf(st.joined, [...wanted]);
        return add.length + drop.length > 0;
      };
      // The teams it is in, read again after a change with no answer; what to answer when they cannot be.
      const joinedNow = async () => {
        const { now, found } = await readTeams(st.made);
        if (found) {
          return unreadOf(found, words, check);
        }
        // A team somebody else gave it meanwhile is not this wizard's to take back.
        st.joined = [...now.keys()].filter((id) => all.some((team) => team.id === id) && (st.asked.has(id) || wanted.has(id)));
        for (const [id] of [...now].filter(([, each]) => each.held)) {
          st.waiting.set(id, { act: "join", name: teamNames([id]) });
        }
        forgetLanded(st.unsure, now);
        return null;
      };
      // Before the form is back: what is there now.
      const check = async () => {
        if (!st.made) {
          const now = await settled(name());
          if (now !== true) {
            return !now ? failing(words.notMade(name())) : now.why ? failing(now.why) : now;
          }
        }
        const unread = st.unsure.size ? await joinedNow() : null;
        if (unread) {
          return failing(unread.why);
        }
        return teamsLeft() ? notJoined() : done();
      };
      const create = async () => {
        const user = name();
        if (!st.made) {
          const now = st.lost.has(user) ? await settled(user) : null;
          if (now && now !== true) {
            return now;
          }
          if (!now) {
            const found = await ask(createRequest(user, email.input.value, deps.token()), ACT_FOR);
            if (heldBy(found)) {
              st.hold = (found.ok && found.body.held) || true;
              return found.ok ? { held: true } : failing(words.waits(user));
            }
            if (found.ok) {
              made(user);
            } else if (!sure(found) || (st.lost.has(user) && found.code === "AlreadyExists")) {
              // Its answer was lost: it may be there already.
              st.lost.add(user);
              const there = await settled(user);
              if (there && there !== true && !("known" in there)) {
                return there;
              }
              if (there !== true) {
                return { ...failureOf(sure(found) ? {} : found, "create", user, words), check };
              }
            } else if (found.code === "AlreadyExists") {
              return takenNow(user);
            } else {
              return { ...failureOf(found, "create", user, words), check: st.lost.has(user) ? check : null };
            }
          }
        }
        const unread = st.unsure.size ? await joinedNow() : null;
        if (unread) {
          st.unjoined = changesOf(st.joined, [...wanted]).add;
          return unread;
        }
        const sent = changesOf(st.joined, [...wanted]);
        sent.add.forEach((id) => st.asked.add(id));
        const answer = await writeTeams(user, sent, new Map(sent.drop.map((id) => [id, `${id}.${user}`])));
        const { failed } = answer;
        keepWaiting(st.waiting, sent, answer);
        const left = failed.map((each) => each.team);
        st.unjoined = sent.add.filter((id) => left.includes(id));
        st.joined = [...sent.add.filter((id) => !left.includes(id)), ...st.joined.filter((id) => !sent.drop.includes(id) || left.includes(id))];
        keepUnsure(st.unsure, sent, answer);
        return failed.length ? { ...failedTeams(failed, words), check } : done();
      };
      const send = async () => {
        st.sending = true;
        failure.textContent = "";
        drawTrack();
        try {
          return await create();
        } finally {
          st.sending = false;
          drawTrack();
        }
      };
      box.addEventListener("click", (event) => {
        if (st.sending) {
          return;
        }
        const step = event.target.closest("[data-step]");
        if (step && !step.disabled) {
          goTo(Number(step.dataset.step));
        } else if (event.target.closest('[data-act="close"]')) {
          close(answerOf(false));
        } else if (event.target.closest('[data-act="back"]')) {
          goTo(st.step - 1);
        } else if (event.target.closest('[data-act="next"]') && !next.disabled) {
          if (st.step < words.steps.length - 1) {
            goTo(st.step + 1);
            return;
          }
          // A double click on Next lands its second click here: it creates nothing.
          if (event.detail > 1) {
            return;
          }
          // Nothing leaves the dialog while it runs: what it sends is what was reviewed.
          kit.settle(box, (end) => close(answerOf(end)), next, {
            send, waits: [shut, back],
            feedback: () => ({ ...(!st.made ? {} : st.unjoined.length ? words.ends.join(st.made, teamNames(st.unjoined)) : words.ends.save(st.made)), ...(st.made ? { saved: words.ends.create(st.made).saved } : words.ends.create(name())) }),
          }).catch((error) => console.error(error));
        }
      });
      box.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.repeat && st.step === 0 && event.target.closest("input") && !next.disabled) {
          event.preventDefault();
          goTo(1);
        }
      });
      goTo(0);
      return handle;
    }).then((end) => end || answerOf(false));
  }

  async function newUser(from) {
    const before = view.location.hash;
    let reading = null;
    // The one made shows, whatever the filters hid; whoever left the screen meanwhile stays where they are.
    const landed = (user) => {
      if (view.location.hash === before && !section.hidden) {
        Object.assign(state, { query: "", facet: null, org: null, closed: false });
        filter.value = "";
        reading = load().then(() => {
          if (view.location.hash === before && !section.hidden) {
            go(hashOf(user));
            draw();
          }
        });
      } else {
        reading = load();
      }
    };
    const answer = await newUserDialog(from, landed);
    kit.focusShown(section);
    // Left with an Escape after it was made with a team missing, or nothing made.
    if (!answer) {
      return;
    }
    if (!reading && !answer.held) {
      landed(answer.user);
    }
    await (reading || load());
    const words = t();
    if (answer.held) {
      sayHeld(kit, anchor(null), { hold: answer.held, name: answer.user, waits: words.waits(answer.user), lang: words.lang });
    } else if (answer.waiting.size) {
      tellWaiting(anchor(null), answer.user, answer.waiting, words).catch((error) => console.error(error));
    }
  }

  // ---- Drawing.
  const adminChip = (words) => {
    const node = h("span", "teams-admin");
    node.append(deps.icon("shield"), h("span", "", words.platformAdmin));
    return node;
  };
  const tagsOf = (user, words) => [
    ...(user.off ? [stateChip(doc, "disabled", words.states.disabled)] : user.waits ? [stateChip(doc, "waiting", words.states.waiting)] : []),
    ...(user.administrator ? [adminChip(words)] : []),
  ];
  const run = (id, user, from, back) => {
    if (id === "profile") {
      editProfile(user, back || from);
    } else if (id === "teams") {
      editTeams(user, back || from);
    } else if (id === "state") {
      toggle(user, from);
    } else if (id === "delete") {
      remove(user, back || from);
    }
  };
  // What may be done to a User here. One's own is never deleted from the screen: the API does not refuse it yet.
  const actionsOf = (user, words) => (!may() ? [] : [
    { id: "profile", label: words.edit, icon: "edit" },
    { id: "state", label: user.off ? words.enable : words.disable, icon: user.off ? "check" : "block" },
    ...(user.id === mine() ? [] : [{ id: "delete", label: words.remove, icon: "delete", danger: true }]),
  ]);

  function rowOf(user, words) {
    const row = button("nk-pane-row", null, { kind: "user", id: user.id });
    if (pick && pick.id === user.id) {
      row.setAttribute("aria-current", "true");
    }
    const tile = h("span", "nk-pane-row-tile", lettersOf(user.id));
    tile.setAttribute("aria-hidden", "true");
    const name = h("span", "nk-pane-row-name", user.id);
    name.append(...tagsOf(user, words));
    const meta = [
      ...(user.id === mine() ? [words.you] : []), ...(user.access ? [topRole(user) || words.noAccess] : []), ...(user.teams ? [words.teamCount(user.teams.length)] : []),
      ...(user.organizations.length ? [user.organizations.join(", ")] : user.placed ? [words.noOrganization] : []), ...(user.signedIn ? [] : [words.states.never]),
    ].join(" · ");
    const line = h("span", "nk-pane-row-meta", meta);
    line.title = meta;
    row.append(tile, name, line);
    const box = swipeRow(doc, row, actionsOf(user, words), (id, from, back) => run(id, user, from, back));
    for (const act of box.querySelectorAll('.nk-swipe-act[data-id="state"]')) {
      kit.isBusy(stateKey(user.id), act);
    }
    return box;
  }

  function drawList(words) {
    list.setAttribute("aria-label", words.list);
    const unread = state.loaded && !state.users;
    notice.textContent = unread ? words.listUnread : "";
    notice.hidden = !unread;
    filter.placeholder = words.filter;
    filter.setAttribute("aria-label", words.filter);
    chips.setAttribute("aria-label", words.filters);
    const users = state.users || [];
    orgChip.textContent = state.org === null ? words.organizationChip : state.org || words.noOrganization;
    orgChip.setAttribute("aria-pressed", String(state.org !== null));
    for (const [id, node] of facetChips) {
      const count = facetCount(users, id);
      // One child, so the chip's gap never parts the word from its count.
      const word = h("span", "", words.facets[id]);
      word.append(...(count === null ? [] : [h("span", "count", ` · ${count}`)]));
      node.replaceChildren(word);
      node.setAttribute("aria-pressed", String(state.facet === id));
    }
    groupChip.textContent = words.groupChip(state.group === "none" ? "" : words.groupFields[state.group]);
    groupChip.setAttribute("aria-pressed", String(state.group !== "none"));
    const field = words.sortFields[state.sort.key];
    sortChip.replaceChildren(h("span", "", words.sortChip(field)), deps.icon(state.sort.dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sortChip.setAttribute("aria-label", words.sortLabel(field, words.dirs[state.sort.dir]));
    if (!state.loaded) {
      // The skeleton's rows: placeholder words, every box at its size.
      rows.replaceChildren(...["user-one", "user-two", "user-three"].map((name) => {
        const row = button("nk-pane-row", null, { kind: "placeholder" });
        row.append(h("span", "nk-pane-row-tile"), h("span", "nk-pane-row-name", name), h("span", "nk-pane-row-meta", words.teamCount(2)));
        row.setAttribute("aria-hidden", "true");
        row.inert = true;
        return row;
      }));
      return;
    }
    const nodes = groupsNow().flatMap((group) => [...(group.label === null ? [] : [h("h3", "nk-group-title", `${group.label} · ${group.users.length}`)]), ...group.users.map((user) => rowOf(user, words))]);
    rows.replaceChildren(...(nodes.length || unread ? nodes : [h("p", "nk-pane-none", users.length ? words.noMatch : words.none)]));
    swipeList(rows).hint("users");
  }

  const fact = (label, value) => {
    const box = h("div");
    box.append(h("dt", "", label), h("dd", "", value));
    return box;
  };
  const card = (id, title, edit, ...children) => {
    const node = h("section", "nk-card");
    node.id = `users-${id}`;
    const headed = h("div", "nk-card-head");
    headed.append(h("h3", "nk-card-title", title), ...(edit ? [edit] : []));
    node.append(headed, ...children);
    return node;
  };
  const editButton = (role, words, label) => {
    const node = button("nk-button users-edit", null, { variant: "text", role });
    node.append(deps.icon("edit"), h("span", "", words.edit));
    node.setAttribute("aria-label", label);
    return node;
  };
  const listOf = (items) => {
    const node = h("ul", "nk-list");
    node.append(...items.map(({ icon, title, line, end = [], data = {} }) => {
      const item = h("li");
      const row = h("div", "nk-row");
      Object.assign(row.dataset, data);
      const mark = h("span", "nk-row-icon");
      mark.append(deps.icon(icon));
      const text = h("div", "nk-row-text");
      text.append(h("div", "nk-row-title", title), h("div", "nk-row-line", line));
      const last = h("div", "nk-row-end");
      last.append(...end);
      row.append(mark, text, last);
      item.append(row);
      return item;
    }));
    return node;
  };
  const quiet = (text) => h("p", "muted teams-rule", text);

  function profileCard(user, words) {
    const pairs = h("dl", "nk-pairs users-profile");
    const pair = (label, value, line = "") => {
      const said = h("dd", "", value);
      if (line) {
        said.append(h("small", "", line));
      }
      return [h("dt", "", label), said];
    };
    pairs.append(...[
      ...(user.email ? [pair(words.email, user.email)] : []), pair(words.handle, user.id), ...(user.name ? [pair(words.name, user.name)] : []),
      user.administrator === null ? pair(words.platformRole, words.unknown) : user.administrator ? pair(words.platformRole, words.platformYes, words.platformYesLine) : pair(words.platformRole, words.platformNo),
      pair(words.signIn, words.states[stateOf(user)], user.off ? words.disabledLine : ""),
    ].flat());
    return card("profile", words.profile, may() ? editButton("profile", words, words.editProfileOf(user.id)) : null, pairs);
  }

  function teamsCard(user, words) {
    const can = mayChangeTeams(user);
    const edit = can ? editButton("teams", words, words.editTeamsOf(user.id)) : null;
    if (!user.teams) {
      return card("teams", words.teams, null, quiet(words.teamsUnread));
    }
    if (!user.teams.length) {
      const add = can ? [button("nk-button", words.addToTeam, { role: "teams" })] : [];
      return card("teams", `${words.teams} · 0`, null, quiet(`${words.inNoTeam}. ${words.addTo(user.id)}`), ...add);
    }
    return card("teams", `${words.teams} · ${user.teams.length}`, edit, listOf(user.teams.map((team) => ({
      icon: "groups", title: team.name, line: [...(team.lead ? [words.lead] : []), words.teamOf(team.path)].join(" · "), end: team.expired ? [stateChip(doc, "expired", words.expired)] : [], data: { team: team.id },
    }))));
  }

  function accessCard(user, words) {
    if (!user.access) {
      return card("access", words.access, null, quiet(words.accessUnread));
    }
    return card("access", `${words.access} · ${user.access.length}`, null, ...(user.access.length ? [listOf(user.access.map((each) => ({
      icon: "shield", title: each.role, line: [words.at(each.path), words.via(each.team), ...(each.position ? [words.as(each.position)] : [])].join(" · "),
    }))), quiet(words.rule)] : [quiet(`${words.noAccess}. ${words.noAccessLine}`)]));
  }

  function drawItem(words) {
    one.setAttribute("aria-label", words.item);
    header.say({ close: words.close, back: words.returns });
    nothing.hidden = Boolean(pick);
    header.head.hidden = !pick;
    body.hidden = !pick;
    if (!pick) {
      nothingTitle.textContent = words.nothingTitle;
      nothingLine.textContent = words.nothing;
      for (const node of [main, header.tile, header.name, header.tags, header.line, header.facts]) {
        node.replaceChildren();
      }
      return;
    }
    const user = pick;
    header.tile.replaceChildren(lettersOf(user.id));
    header.name.textContent = user.id;
    header.tags.replaceChildren(...tagsOf(user, words));
    // The e-mail apart from the words beside it, which a character of it that turns the direction would turn too.
    header.line.replaceChildren(h("bdi", "", user.email), ` · ${words.line}${user.id === mine() ? ` · ${words.you}` : ""}`);
    header.facts.replaceChildren(
      fact(words.organizations, user.organizations.join(", ") || (user.placed ? words.noneWord : words.unknown)), fact(words.teams, user.teams ? String(user.teams.length) : words.unknown),
      fact(words.signIn, words.states[stateOf(user)]), fact(words.created, user.created ? dayOf(new Date(user.created).toISOString()) : "—"),
    );
    const acts = actionsOf(user, words).filter((each) => each.id !== "profile").map((each) => {
      const node = button("nk-button", each.label, { role: each.id, icon: each.icon });
      node.toggleAttribute("data-danger", Boolean(each.danger));
      if (each.id === "state") {
        kit.isBusy(stateKey(user.id), node);
      }
      return node;
    });
    header.act({ item: user.id, secondary: acts, command: kit.commandButton(doc, commandOf("get", { user: user.id }), { compact: true, words: cli() }) });
    main.replaceChildren(profileCard(user, words), teamsCard(user, words), accessCard(user, words));
  }

  function draw() {
    const words = t();
    pick = choose();
    frame.set({ chosen: Boolean(pick) });
    drawList(words);
    drawItem(words);
    fold.set(!frame.two());
    changed();
  }

  // ---- Events.
  rows.addEventListener("click", (event) => {
    const row = event.target.closest('[data-kind="user"]');
    if (!row) {
      return;
    }
    // A click on the chosen row leaves nothing chosen, as on every Split.
    if (pick && pick.id === row.dataset.id && frame.two()) {
      closeItem();
      return;
    }
    state.closed = false;
    split.settle(one);
    go(hashOf(row.dataset.id));
  });
  one.addEventListener("click", (event) => {
    const target = event.target.closest("[data-role]");
    if (target && !target.disabled && pick) {
      run(target.dataset.role, pick, target);
    }
  });
  filter.addEventListener("input", () => {
    state.query = filter.value;
    draw();
  });
  for (const [id, node] of facetChips) {
    node.addEventListener("click", () => {
      state.facet = state.facet === id ? null : id;
      draw();
    });
  }
  orgChip.addEventListener("click", async () => {
    const words = t();
    const names = [...new Set((state.users || []).flatMap((user) => user.organizations))].sort(byText);
    const picked = await kit.menu(orgChip, [[
      { id: "all", label: words.allOrganizations, checked: state.org === null }, ...names.map((name) => ({ id: `is:${name}`, label: name, checked: state.org === name })), { id: "none", label: words.noOrganization, checked: state.org === "" },
    ]]);
    if (picked) {
      state.org = picked === "all" ? null : picked === "none" ? "" : picked.slice(3);
      draw();
    }
  });
  groupChip.addEventListener("click", async () => {
    const picked = await kit.menu(groupChip, groupMenu(GROUPS, state.group, t().groupFields));
    if (picked) {
      state.group = picked;
      deps.kept.set(KEPT.group, picked === "none" ? null : picked);
      draw();
    }
  });
  sortChip.addEventListener("click", async () => {
    const words = t();
    const picked = await kit.menu(sortChip, sortMenu(SORTS, state.sort, { fields: words.sortFields, dirNames: words.dirNames }));
    if (picked) {
      state.sort = nextSort(state.sort, picked);
      deps.kept.set(KEPT.sort, `${state.sort.key}:${state.sort.dir}`);
      draw();
    }
  });

  // Read again every 30 seconds while it shows, as the Environments and the Status, unless Settings turned it off.
  const due = () => !section.hidden && doc.visibilityState === "visible" && deps.polls() && state.loaded && !state.live.reading && !state.removing;
  view.setInterval(() => due() && load(), EVERY * 1000);
  doc.addEventListener("visibilitychange", () => {
    if (due() && Date.now() - (state.live.updated || 0) > EVERY * 1000) {
      load();
    }
  });

  return {
    liveFrame: frameNode,
    refresh: () => (state.live.reading ? Promise.resolve() : load()),
    open(route) {
      state.user = route.user;
      if (route.user) {
        state.closed = false;
      }
      if (!state.loaded && !state.live.reading) {
        load({ skeleton: true });
        return;
      }
      draw();
    },
    redraw: () => !section.hidden && draw(),
    declared() {
      const words = t();
      return {
        title: pick ? pick.id : "", line: "", back: "", arrow: Boolean(pick) && !frame.two(), tabs: [], tab: "",
        actions: state.loaded && state.users && may() ? [{ id: "user", label: words.newUser, icon: "add" }] : [],
        live: { ...state.live, on: deps.polls(), every: EVERY },
      };
    },
    act(id) {
      if (id === "user" && may()) {
        newUser(null).catch((error) => console.error(error));
      }
    },
    back() {
      state.closed = true;
      deps.trail.up(hashOf(null));
    },
  };
}
