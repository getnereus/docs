// The Teams screen (#3293, step 5 of journey #3289; spec 0017; the mockup docs/specs/0017-user-onboarding/project-picker.html,
// teamsTab, membersTab, invitesTab, accessTab and addDialog), reached from the menu's Teams, shown when GET /v1/me lists an
// Organization. It lists the teams the top bar's context reaches: with an active Project, the teams whose owner is that
// Project; with none, every team of the current Organization (its own and its Projects', at any depth). A Split of the
// portal's own (kit.css .nk-split, split.js) under the tabs it declares to the shell:
// - Teams: the teams by Name, Lead or Members, grouped by Project or Lead ("No lead" its own group); a team whose members
//   are administrators of the Organization carries the chip "admin of <organization>" and sits first in every order and
//   in its group. A team's item: its Lead (a link to the person in Members), Members and Project, Open and its command.
// - Members: one row per person across the teams, each person's teams with Make lead / Remove as lead and Remove from
//   team (Leave on one's own); in a team's list the lead first, then the others by name.
// - Invitations: the pending and expired invitations of the teams, each by the e-mail as the API answers it (#3401),
//   Resend and Revoke; one lasts 30 days at most. One a Gate holds says it waits for an approval, links to its Approval
//   when the person may read it, and has no Resend (#4405); one whose request ended without a yes, or whose link stopped,
//   says so and why, with no Resend nor copy (#4418).
// - Access: the teams' bindings (GET /v1/authorization/bindings): the role, the node where it holds and the position.
// Open on a team makes its Members, Invitations and Access the screen's tabs, each with its count; the title is the
// team's name with the shell's back arrow and "Team of <node>"; back returns to the tab, the item and the filter it came
// from. Routes: #/teams[/<tab>[/<item>]] and #/teams/open/<team>[/<tab>[/<item>]]; the Organizations' old team routes
// land here (legacyOf).
//
// One Add (the FAB on Members and on an opened team): a dialog that searches the Users (GET /v1/core/users, which only an
// administrator of the instance may read today, #3381: on a refusal it asks for an exact handle instead) and adds one
// with an optional position (PUT /v1/teams/members/<team>.<user>, as `nereus teams member create` sends it), or, when
// nobody is found, invites one by e-mail (POST /v1/authentication/invitations with invitationExpires, at most 30 days,
// as `nereus invitation create` sends it). Make lead and Remove as lead apply the Member with position tech-lead or none
// (PUT, as `nereus teams member apply`); Remove (DELETE /v1/teams/members/{name}), Leave (DELETE
// /v1/teams/teams/{id}/membership), Resend (PUT .../invitations/{name} with {"spec": {}}) and Revoke (DELETE
// .../invitations/{name}). The screen is never the guard: it offers what the API would allow, mirroring the team-lead
// check (ADR 0040, teams_routes.lead_refusal) with the members the API answers, else can-i at the team's owner through a
// binding of the role administrator, and hides it on any other answer, an error or a timeout (fail closed). A refusal
// shows the API's own message; every write is followed by a read of the lists again. A new link's token shows once, in
// the link's fragment only.
//
// The pure part runs in node (test_teams.mjs); teamsScreen draws the section. Every text through textContent.

import { INVITE_CHIPS, expiryChips, inviteExpiry, inviteExpiryOf } from "./expiry.js";
import { ACT_FOR, CAN_I, CHECK_FOR, INVITATIONS, asked, copy, lastAdministratorOf, linkOf, messageOf, nextOf, sayHeld, shareOrCopy, sure, whyOf, whyUnsure } from "./onboard.js";
import { SORT_DEFAULT as LIST_SORT, groupMenu, nextSort, sortMenu, sortOf } from "./listview.js";
import { factsFold, released, swipeList, swipeRow } from "./listrow.js";
import { removeBinding, textOf as bindWords } from "./binding-form.js";
import { bindingsOf as rolesBindings, placeWords, placesOf, question as rightQuestion, rightNode } from "./role-rules.js";
import { keepFocus, lost } from "./refresh.js";
import { stateChip } from "./state.js";
import { itemHeader } from "./item-header.js";
import { textOf as deleteTextOf, deleteDialog, nextRow, reasonOf } from "./project-delete.js";
import { deletion } from "./actions.js";
import { hashOf as orgHashOf, ADMINISTRATORS, PROJECTS, READ_FOR, TEAMS, canIRequest, lettersOf, organizationsOf, pathOf, readRequest, refId, request, teamHashOf, treeOf } from "./organizations.js";

export { CAN_I, INVITATIONS, TEAMS };
export const MEMBERS = "/v1/teams/members";
export const BINDINGS = "/v1/authorization/bindings";
// The instance's Users: only an administrator of the instance reads them today (#3381); the Add dialog asks for a
// handle on any other answer.
export const USERS = "/v1/core/users";
export const TECH_LEAD = "tech-lead";
export const ADMINISTRATOR = "administrator";
// The annotation a Member waiting for an Approval carries (api/holds.py): it counts for nothing until decided.
export const HELD = "authorization.getnereus.dev/approval";
const APPROVALS = "/v1/authorization/approvals";
const ID = /^[a-z0-9][a-z0-9-]{0,62}$/;
const ITEM_MOST = 253;

const TEXTS = {
  en: {
    teams: "Teams",
    list: "The teams, their members, invitations and access",
    item: "The chosen item",
    widen: "Hide the list",
    narrow: "Show the list",
    close: "Close",
    // The list a chosen item's close returns to, by tab, as its link says on one pane (#3514).
    returns: { teams: "All Teams", members: "All Members", invitations: "All Invitations", access: "All Access" },
    back: "Back",
    tabTeams: "Teams",
    tabMembers: "Members",
    tabInvitations: "Invitations",
    tabAccess: "Access",
    filters: { teams: "Filter teams", members: "Filter members", invitations: "Filter invitations", access: "Filter access" },
    noMatch: (typed) => `Nothing matches “${typed}”`,
    none: { teams: (scope) => `No team in ${scope}`, members: (scope) => `No member in the teams of ${scope}`, invitations: (scope) => `No pending invitation in the teams of ${scope}`, access: (scope) => `No binding in the teams of ${scope}` },
    noneOpen: { members: (team) => `No member in ${team}`, invitations: (team) => `No pending invitation to ${team}`, access: (team) => `No binding for ${team}` },
    nothing: { teams: "Choose a team to see its lead, its members and its Project.", members: "Choose a person to see their teams and what the teams give them.", invitations: "Choose an invitation to resend or revoke it.", access: "Choose a binding to see what its role allows." },
    memberCount: (n) => `${n} ${n === 1 ? "member" : "members"}`,
    teamCount: (n) => `${n} ${n === 1 ? "team" : "teams"}`,
    leadOf: (user) => `Lead ${user}`,
    noLead: "No lead",
    teamOf: (path) => `Team of ${path}`,
    adminChip: (org) => `admin of ${org}`,
    adminChipTitle: (org) => `Its members are administrators of ${org}`,
    adminLine: (org) => `Members of this team are administrators of ${org}.`,
    adminAccess: "Admin access",
    open: "Open",
    openTitle: (team) => `Open ${team}: its Members, its Invitations and its Access`,
    lead: "Lead",
    members: "Members",
    project: "Project",
    organization: "Organization",
    sortChip: (field) => `Sort: ${field}`,
    sortLabel: (field, dir) => `Sort: ${field}, ${dir}`,
    viewChips: "Group by and sort",
    sortFields: { name: "Name", lead: "Lead", members: "Members" },
    dirs: { asc: "ascending", desc: "descending" },
    dirNames: { asc: "Ascending", desc: "Descending" },
    groupChip: (field) => (field ? `Group: ${field}` : "Group by"),
    groupFields: { none: "None", project: "Project", lead: "Lead" },
    you: "you",
    member: "member",
    leadPosition: "lead · tech-lead",
    personTeams: "Teams",
    leads: "Leads",
    noneWord: "None",
    givesTitle: (user) => `What the teams give ${user}`,
    givesRule: "A person has no role of their own: each comes from a binding of one of their teams.",
    through: (team, position) => `through ${team}${position ? `, as ${position}` : ""}`,
    more: (name) => `Actions of ${name}`,
    makeLead: "Make lead",
    unlead: "Remove as lead",
    removeFromTeam: "Remove from team",
    leave: "Leave team",
    verbs: { remove: "remove", leave: "leave", revoke: "revoke" },
    removeWhat: (user, team) => `${user} leaves the team ${team} and loses what it gives.`,
    leaveWhat: (team) => `You leave the team ${team} and lose what it gives.`,
    revokeWhat: "Its link stops at once. Nobody is taken out of a team.",
    leadWhat: (user, team) => `${user} may add, change and remove the members of ${team}, and its invitations.`,
    unleadWhat: (user, team) => `${user} stays in ${team} and no longer manages its members and invitations.`,
    leadTitle: (user, team) => `Make ${user} Lead of ${team}?`,
    unleadTitle: (user, team) => `Remove ${user} as lead of ${team}?`,
    // What each write ends in (#4470, the outcome's titles, each in its parts: before the name, the name, after it): done, not
    // done, and with no answer from the API, which may have done it.
    ends: {
      add: (user, team) => ({ saved: ["", user, ` added to ${team}`], failed: ["", user, ` was not added to ${team}`], unknown: ["", user, ` may not have been added to ${team}`] }),
      invite: (email, team) => ({ saved: ["Invitation to ", team, " made"], failed: ["The invitation to ", team, " was not made"], unknown: ["The invitation to ", team, " may not have been made"] }),
      remove: (user, team) => ({ saved: ["", user, ` removed from ${team}`], failed: ["", user, ` was not removed from ${team}`], unknown: ["", user, ` may not have been removed from ${team}`] }),
      leave: (team) => ({ saved: ["You left ", team, ""], failed: ["You did not leave ", team, ""], unknown: ["You may not have left ", team, ""] }),
      lead: (user, team) => ({ saved: ["", user, ` is now Lead of ${team}`], failed: ["", user, ` was not made Lead of ${team}`], unknown: ["", user, ` may not have been made Lead of ${team}`] }),
      unlead: (user, team) => ({ saved: ["", user, ` is no longer Lead of ${team}`], failed: ["", user, ` was not removed as Lead of ${team}`], unknown: ["", user, ` may not have been removed as Lead of ${team}`] }),
      revoke: (name) => ({ saved: ["The invitation of ", name, " was revoked"], failed: ["The invitation of ", name, " was not revoked"], unknown: ["The invitation of ", name, " may not have been revoked"] }),
    },
    // Why nobody knows, and what comes next after a red: of a question, and of a form.
    silent: "The API did not answer in time.",
    lost: "The connection dropped before the API answered.",
    next: {
      check: "Check the list before you try again.",
      again: "Try again in a moment.",
      change: "Check the list: it may have changed.",
      signin: "Sign in again, then come back to it.",
    },
    nextForm: {
      check: "Check the team before you send it again.",
      again: "What you typed is still in the form. Try again in a moment.",
      change: "What you typed is still in the form: change it there and send it again.",
      ask: (lead) => `What you typed is still in the form. ${lead}`,
      signin: "What you typed is still in the form: copy it, then sign in again.",
    },
    // What the lists read again say of a form's write with no answer, in the form.
    notThere: { add: (user, team) => `${user} is not in ${team} yet.`, invite: (email) => `No invitation of ${email} is there yet.` },
    // Done with what a write before this one sent, the answer lost: what the form says now was not.
    earlier: {
      add: (user, team, position) => `${user} is in ${team} already, with what was sent before (${position ? `position: ${position}` : "no position"}). To change it, remove ${user} from the team and add again.`,
      invite: (email, team, position) => `The invitation of ${email} exists already, with what was sent before (${position ? `position: ${position}` : "no position"}). To change it, revoke it and invite again.`,
    },
    unread: "The team could not be read, so it is not known whether it was done.",
    waits: (name) => `${name} waits for an approval: nothing changes before it is given.`,
    maybeResent: (name) => `A new link may not have been made for ${name}`,
    // What did not happen with no form to say it in (#3516, NDS M2), and the same with no answer; why is onboard.js's whyOf.
    notResent: (name) => `No new link was made for ${name}`,
    askLead: (team) => `Ask a tech-lead of ${team}, or an administrator.`,
    tryAgain: "Try again",
    signinAgain: "Sign in again",
    refreshList: "Refresh the list",
    alreadyIn: (team) => `Already in ${team}`,
    teamGone: (team) => `No team ${team} here: it was deleted, or the context does not reach it`,
    resent: "New link made: the old one no longer works",
    // One a Gate holds (#4405): the word the Users screen gives a User that waits.
    waiting: "Waiting for approval",
    invitedHeld: (team) => `Invitation to ${team} made: it waits for an approval`,
    heldNote: "Its link lets no one in, and no new one is made, until its request is approved.",
    heldExpiredNote: "It expired while it waited: its link lets no one in, and once its request is approved it also needs a new link.",
    // Its request ended without a yes, or its link stopped (#4418): the CLI's words.
    rejected: "Request rejected",
    requestExpired: "Request expired",
    endedNote: {
      rejected: "Its request was rejected, so the link lets no one in: revoke the invitation and create a new one.",
      expired: "Its request expired, so the link lets no one in: revoke the invitation and create a new one.",
    },
    stopped: "Stopped",
    stops: { creatorDisabled: "creator disabled", creatorGone: "creator gone", renewerDisabled: "renewer disabled", renewerGone: "renewer gone" },
    stopDisabled: (user) => `${user} is disabled, so the link lets no one in until the User is enabled. An administrator enables it in Users; or revoke the invitation and create a new one.`,
    stopGone: {
      creatorGone: "The User who created it no longer exists, so the link lets no one in: revoke the invitation and create a new one.",
      renewerGone: "The User who renewed it no longer exists, so the link lets no one in: revoke the invitation and create a new one.",
    },
    openRequest: "Open the request",
    notAskable: (team) => `Nobody can approve the invitation to ${team}`,
    notAskableWhy: "It waits for an approval, and its request was not written.",
    notAskableNext: "Revoke it and invite again.",
    expired: "Expired",
    expires: (date) => `expires ${date}`,
    teamWord: "Team",
    invitationWord: "Invitation",
    expiresWord: "Expires",
    position: "Position",
    resend: "Resend",
    details: "Details",
    copyInvite: "Copy link",
    copyNewInvite: "Copy a new link",
    shareInvite: "Share link",
    shareNewInvite: "Share a new link",
    copyNewWhat: "The previous link stops working at once; the new one is copied.",
    copyFailed: "The link was not copied",
    copyFailedWhy: "The browser refused it.",
    copyNewNote: "The link is shown once, so this screen no longer holds it. Copy a new link makes one and the previous link stops working.",
    shareNewWhat: "The previous link stops working at once; the new one is shown to share.",
    shareNewNote: "The link is shown once, so this screen no longer holds it. Share a new link makes one and the previous link stops working.",
    createdByWord: "Created by",
    createdAtWord: "Created",
    revoke: "Revoke",
    inviteMost: "An invitation lasts 30 days at most.",
    inviteNote: "An invitation lasts 30 days at most; Resend gives it 7 days again.",
    links: "New link",
    linksLead: "The link is shown once: share or copy it now.",
    noAccess: (team) => `Joining ${team} gives no access yet: it shows no Project and no team until a binding gives the team a role.`,
    copyLink: "Copy",
    copied: "Copied",
    share: "Share",
    dismiss: "Dismiss",
    qr: "QR code of the invitation link",
    role: "Role",
    node: "Node",
    allows: "Allows",
    everyMember: "Every member",
    onlyPosition: (position) => `${position} only`,
    at: (path) => `at ${path}`,
    teamNamed: (team) => `team ${team}`,
    gives: (role, team) => `gives ${role} to team ${team}`,
    bindNote: "Each row is a Binding: it gives one role to a team, at a node and everything under it.",
    roles: {
      administrator: "Everything on the node and under it, its access included",
      developer: "Reads and changes the Project's resources: Environments, Releases, Workloads",
      viewer: "Reads the Project's resources, changes nothing",
      "team-lead": "What a developer may, and the team's members and invitations",
    },
    add: "Add",
    addMember: "Add member",
    newTeam: "New team",
    edit: "Edit",
    // What a team's Delete says otherwise than a Project's (#3697, project-delete.js).
    deletion: {
      lang: "en",
      empty: "It has no members and gives no access.",
      stops: (n) => `${n} pending ${n === 1 ? "invitation stops" : "invitations stop"} working.`,
      holds: "It still has these: remove them first.",
      holdsSome: "It still has members or access.",
      member: "Member",
      access: "Access",
      keptTitle: (name) => `${name} cannot be deleted`,
      kept: "An Organization keeps its administrators.",
      left: (name, n) => `Team ${name} deleted, but ${n} ${n === 1 ? "invitation is" : "invitations are"} still there: ask an administrator.`,
      ends: (name) => ({ saved: ["Team ", name, " deleted"], failed: ["Team ", name, " was not deleted"], unknown: ["Team ", name, " may not have been deleted"] }),
      before: (name) => ["Team ", name, " was already deleted"],
      done: (name) => `Team ${name} deleted`,
      already: (name) => `Team ${name} was already deleted`,
    },
    addTitle: (team) => `Add to ${team}`,
    inviteTitle: (team) => `Invite to ${team}`,
    aTeam: "a team",
    teamField: "Team",
    noTeamToAdd: "No team here you may add to.",
    user: "User",
    userHint: "Handle or e-mail, such as ana@example.com",
    searchHelp: "Search the Users of this instance by handle or e-mail",
    pickHelp: "Pick a User in the list",
    reading: "Reading the Users…",
    noUser: (typed) => `No User matches “${typed}”. Invite them by e-mail.`,
    found: "Users found",
    change: "Change",
    handle: "Handle",
    handleHint: "Handle of a User, such as ana",
    handleInvalid: "A handle takes lowercase letters, digits and '-'.",
    noSearch: "Only an administrator of the instance may search the Users: give the handle of a User you know, or invite by e-mail.",
    positionHint: "Lowercase, such as tech-lead or backend; tech-lead makes them the team's Lead",
    optional: "Optional",
    inviteByEmail: "Invite by e-mail",
    invite: "Invite",
    email: "E-mail",
    emailHint: (team) => `Only a sign-in of this e-mail accepts it; it joins ${team}`,
    emailInvalid: "Write an e-mail, such as name@example.com",
    expiresIn: "Link expires in",
    custom: "Custom",
    customLabel: "Custom span",
    customHint: "Numbers with m, h or d, such as 12h or 2d12h",
    shape: "Write a span such as 12h or 2d.",
    // The CLI command modal (#3295, actions.js's commandModal).
    cli: { show: "Show CLI command", title: "CLI command", runs: "The portal runs the same as this command.", shows: "The portal shows the same as this command.", command: "The command", copy: "Copy", copied: "Copied", selected: "Selected", close: "Close" },
    cancel: "Cancel",
    unreachable: "The API could not be reached: check the connection and try again.",
    late: "The API did not answer in time: try again.",
  },
  "pt-BR": {
    teams: "Times",
    list: "Os times, os membros, os convites e o acesso",
    item: "O item escolhido",
    widen: "Esconder a lista",
    narrow: "Mostrar a lista",
    close: "Fechar",
    returns: { teams: "Todos os Times", members: "Todos os Membros", invitations: "Todos os Convites", access: "Todo o Acesso" },
    back: "Voltar",
    tabTeams: "Times",
    tabMembers: "Membros",
    tabInvitations: "Convites",
    tabAccess: "Acesso",
    filters: { teams: "Filtrar times", members: "Filtrar membros", invitations: "Filtrar convites", access: "Filtrar acesso" },
    noMatch: (typed) => `Nada corresponde a “${typed}”`,
    none: { teams: (scope) => `Nenhum time em ${scope}`, members: (scope) => `Nenhum membro nos times de ${scope}`, invitations: (scope) => `Nenhum convite pendente nos times de ${scope}`, access: (scope) => `Nenhum binding nos times de ${scope}` },
    noneOpen: { members: (team) => `Nenhum membro em ${team}`, invitations: (team) => `Nenhum convite pendente para ${team}`, access: (team) => `Nenhum binding para ${team}` },
    nothing: { teams: "Escolha um time para ver o lead, os membros e o Projeto dele.", members: "Escolha uma pessoa para ver os times dela e o que eles dão.", invitations: "Escolha um convite para reenviar ou revogar.", access: "Escolha um binding para ver o que o papel permite." },
    memberCount: (n) => `${n} ${n === 1 ? "membro" : "membros"}`,
    teamCount: (n) => `${n} ${n === 1 ? "time" : "times"}`,
    leadOf: (user) => `Lead ${user}`,
    noLead: "Sem lead",
    teamOf: (path) => `Time de ${path}`,
    adminChip: (org) => `admin de ${org}`,
    adminChipTitle: (org) => `Os membros dele são administradores de ${org}`,
    adminLine: (org) => `Os membros deste time são administradores de ${org}.`,
    adminAccess: "Acesso de administrador",
    open: "Abrir",
    openTitle: (team) => `Abrir ${team}: os Membros, os Convites e o Acesso`,
    lead: "Lead",
    members: "Membros",
    project: "Projeto",
    organization: "Organização",
    sortChip: (field) => `Ordem: ${field}`,
    sortLabel: (field, dir) => `Ordem: ${field}, ${dir}`,
    viewChips: "Agrupar e ordenar",
    sortFields: { name: "Nome", lead: "Lead", members: "Membros" },
    dirs: { asc: "crescente", desc: "decrescente" },
    dirNames: { asc: "Crescente", desc: "Decrescente" },
    groupChip: (field) => (field ? `Agrupar: ${field}` : "Agrupar por"),
    groupFields: { none: "Nenhum", project: "Projeto", lead: "Lead" },
    you: "você",
    member: "membro",
    leadPosition: "lead · tech-lead",
    personTeams: "Times",
    leads: "Lidera",
    noneWord: "Nenhum",
    givesTitle: (user) => `O que os times dão a ${user}`,
    givesRule: "Uma pessoa não tem papel próprio: cada um vem de um binding de um dos times dela.",
    through: (team, position) => `por ${team}${position ? `, como ${position}` : ""}`,
    more: (name) => `Ações de ${name}`,
    makeLead: "Tornar lead",
    unlead: "Tirar de lead",
    removeFromTeam: "Remover do time",
    leave: "Sair do time",
    verbs: { remove: "remover", leave: "sair de", revoke: "revogar" },
    removeWhat: (user, team) => `${user} sai do time ${team} e perde o que ele dá.`,
    leaveWhat: (team) => `Você sai do time ${team} e perde o que ele dá.`,
    revokeWhat: "O link para na hora. Ninguém sai de um time.",
    leadWhat: (user, team) => `${user} pode adicionar, mudar e remover os membros de ${team}, e os convites dele.`,
    unleadWhat: (user, team) => `${user} continua em ${team} e deixa de cuidar dos membros e dos convites dele.`,
    leadTitle: (user, team) => `Tornar ${user} Lead de ${team}?`,
    unleadTitle: (user, team) => `Tirar ${user} de lead de ${team}?`,
    ends: {
      add: (user, team) => ({ saved: ["", user, ` adicionado a ${team}`], failed: ["", user, ` não foi adicionado a ${team}`], unknown: ["", user, ` talvez não tenha sido adicionado a ${team}`] }),
      invite: (email, team) => ({ saved: ["Convite para ", team, " criado"], failed: ["O convite para ", team, " não foi criado"], unknown: ["O convite para ", team, " talvez não tenha sido criado"] }),
      remove: (user, team) => ({ saved: ["", user, ` removido de ${team}`], failed: ["", user, ` não foi removido de ${team}`], unknown: ["", user, ` talvez não tenha sido removido de ${team}`] }),
      leave: (team) => ({ saved: ["Você saiu de ", team, ""], failed: ["Você não saiu de ", team, ""], unknown: ["Você talvez não tenha saído de ", team, ""] }),
      lead: (user, team) => ({ saved: ["", user, ` agora é Lead de ${team}`], failed: ["", user, ` não virou Lead de ${team}`], unknown: ["", user, ` talvez não tenha virado Lead de ${team}`] }),
      unlead: (user, team) => ({ saved: ["", user, ` não é mais Lead de ${team}`], failed: ["", user, ` não deixou de ser Lead de ${team}`], unknown: ["", user, ` talvez não tenha deixado de ser Lead de ${team}`] }),
      revoke: (name) => ({ saved: ["O convite de ", name, " foi revogado"], failed: ["O convite de ", name, " não foi revogado"], unknown: ["O convite de ", name, " talvez não tenha sido revogado"] }),
    },
    silent: "A API não respondeu a tempo.",
    lost: "A conexão caiu antes de a API responder.",
    next: {
      check: "Confira a lista antes de tentar de novo.",
      again: "Tente de novo daqui a pouco.",
      change: "Confira a lista: ela pode ter mudado.",
      signin: "Entre de novo e volte aqui.",
    },
    nextForm: {
      check: "Confira o time antes de enviar de novo.",
      again: "O que você digitou continua no formulário. Tente de novo daqui a pouco.",
      change: "O que você digitou continua no formulário: mude lá e envie de novo.",
      ask: (lead) => `O que você digitou continua no formulário. ${lead}`,
      signin: "O que você digitou continua no formulário: copie e entre de novo.",
    },
    notThere: { add: (user, team) => `${user} ainda não está em ${team}.`, invite: (email) => `Nenhum convite de ${email} está lá ainda.` },
    earlier: {
      add: (user, team, position) => `${user} já está em ${team}, com o que foi enviado antes (${position ? `posição: ${position}` : "sem posição"}). Para mudar, remova ${user} do time e adicione de novo.`,
      invite: (email, team, position) => `O convite de ${email} já existe, com o que foi enviado antes (${position ? `posição: ${position}` : "sem posição"}). Para mudar, revogue o convite e convide de novo.`,
    },
    unread: "Não foi possível ler o time, então não se sabe se foi feito.",
    waits: (name) => `${name} espera uma aprovação: nada muda antes dela.`,
    maybeResent: (name) => `Um link novo pode não ter sido criado para ${name}`,
    notResent: (name) => `Nenhum link novo foi criado para ${name}`,
    askLead: (team) => `Peça a um tech-lead de ${team}, ou a um administrador.`,
    tryAgain: "Tentar de novo",
    signinAgain: "Entrar de novo",
    refreshList: "Atualizar a lista",
    alreadyIn: (team) => `Já está em ${team}`,
    teamGone: (team) => `Nenhum time ${team} aqui: foi removido, ou o contexto não o alcança`,
    resent: "Link novo criado: o antigo não funciona mais",
    waiting: "Esperando aprovação",
    invitedHeld: (team) => `Convite para ${team} criado: ele espera uma aprovação`,
    heldNote: "O link dele não deixa ninguém entrar, e nenhum novo é criado, até o pedido ser aprovado.",
    heldExpiredNote: "Ele expirou enquanto esperava: o link dele não deixa ninguém entrar e, depois de o pedido ser aprovado, ele também precisa de um link novo.",
    rejected: "Pedido rejeitado",
    requestExpired: "Pedido expirado",
    endedNote: {
      rejected: "O pedido dele foi rejeitado, então o link não deixa ninguém entrar: revogue o convite e crie outro.",
      expired: "O pedido dele expirou, então o link não deixa ninguém entrar: revogue o convite e crie outro.",
    },
    stopped: "Parado",
    stops: { creatorDisabled: "criador desativado", creatorGone: "criador removido", renewerDisabled: "quem renovou foi desativado", renewerGone: "quem renovou foi removido" },
    stopDisabled: (user) => `${user} está desativado, então o link não deixa ninguém entrar até o User ser ativado. Um administrador o ativa em Usuários; ou revogue o convite e crie outro.`,
    stopGone: {
      creatorGone: "O User que o criou não existe mais, então o link não deixa ninguém entrar: revogue o convite e crie outro.",
      renewerGone: "O User que o renovou não existe mais, então o link não deixa ninguém entrar: revogue o convite e crie outro.",
    },
    openRequest: "Abrir o pedido",
    notAskable: (team) => `Ninguém pode aprovar o convite para ${team}`,
    notAskableWhy: "Ele espera uma aprovação, e o pedido não foi gravado.",
    notAskableNext: "Revogue-o e convide de novo.",
    expired: "Expirado",
    expires: (date) => `expira em ${date}`,
    teamWord: "Time",
    invitationWord: "Convite",
    expiresWord: "Expira",
    position: "Posição",
    resend: "Reenviar",
    details: "Detalhes",
    copyInvite: "Copiar link",
    copyNewInvite: "Copiar um link novo",
    shareInvite: "Compartilhar link",
    shareNewInvite: "Compartilhar um link novo",
    copyNewWhat: "O link anterior para de funcionar na hora; o novo é copiado.",
    copyFailed: "O link não foi copiado",
    copyFailedWhy: "O navegador recusou.",
    copyNewNote: "O link aparece uma vez só, então esta tela não o guarda mais. Copiar um link novo cria um e o link anterior para de funcionar.",
    shareNewWhat: "O link anterior para de funcionar na hora; o novo aparece para compartilhar.",
    shareNewNote: "O link aparece uma vez só, então esta tela não o guarda mais. Compartilhar um link novo cria um e o link anterior para de funcionar.",
    createdByWord: "Criado por",
    createdAtWord: "Criado em",
    revoke: "Revogar",
    inviteMost: "Um convite dura no máximo 30 dias.",
    inviteNote: "Um convite dura no máximo 30 dias; Reenviar dá 7 dias de novo.",
    links: "Link novo",
    linksLead: "O link aparece uma vez só: compartilhe ou copie agora.",
    noAccess: (team) => `Entrar em ${team} ainda não dá nenhum acesso: não mostra nenhum Projeto nem time até um binding dar um papel ao time.`,
    copyLink: "Copiar",
    copied: "Copiado",
    share: "Compartilhar",
    dismiss: "Dispensar",
    qr: "QR code do link de convite",
    role: "Papel",
    node: "Nó",
    allows: "Permite",
    everyMember: "Todo membro",
    onlyPosition: (position) => `só ${position}`,
    at: (path) => `em ${path}`,
    teamNamed: (team) => `time ${team}`,
    gives: (role, team) => `dá ${role} ao time ${team}`,
    bindNote: "Cada linha é um Binding: dá um papel a um time, em um nó e em tudo abaixo dele.",
    roles: {
      administrator: "Tudo no nó e abaixo dele, o acesso incluído",
      developer: "Lê e muda os recursos do Projeto: Environments, Releases, Workloads",
      viewer: "Lê os recursos do Projeto, não muda nada",
      "team-lead": "O que um developer pode, e os membros e os convites do time",
    },
    add: "Adicionar",
    addMember: "Adicionar membro",
    newTeam: "Novo time",
    edit: "Editar",
    deletion: {
      lang: "pt-BR",
      empty: "Ele não tem membros e não dá acesso.",
      stops: (n) => `${n} ${n === 1 ? "convite pendente deixa" : "convites pendentes deixam"} de valer.`,
      holds: "Ele ainda tem estes: remova antes.",
      holdsSome: "Ele ainda tem membros ou acesso.",
      member: "Membro",
      access: "Acesso",
      keptTitle: (name) => `${name} não pode ser apagado`,
      kept: "Uma Organization mantém seus administradores.",
      left: (name, n) => `Time ${name} apagado, mas ${n} ${n === 1 ? "convite continua" : "convites continuam"} lá: fale com um administrador.`,
      ends: (name) => ({ saved: ["Time ", name, " apagado"], failed: ["Time ", name, " não foi apagado"], unknown: ["Time ", name, " talvez não tenha sido apagado"] }),
      before: (name) => ["Time ", name, " já tinha sido apagado"],
      done: (name) => `Time ${name} apagado`,
      already: (name) => `Time ${name} já tinha sido apagado`,
    },
    addTitle: (team) => `Adicionar a ${team}`,
    inviteTitle: (team) => `Convidar para ${team}`,
    aTeam: "um time",
    teamField: "Time",
    noTeamToAdd: "Nenhum time aqui a que você possa adicionar.",
    user: "Usuário",
    userHint: "Handle ou e-mail, como ana@example.com",
    searchHelp: "Busque os Users desta instância por handle ou e-mail",
    pickHelp: "Escolha um User da lista",
    reading: "Lendo os Users…",
    noUser: (typed) => `Nenhum User corresponde a “${typed}”. Convide por e-mail.`,
    found: "Users encontrados",
    change: "Trocar",
    handle: "Handle",
    handleHint: "Handle de um User, como ana",
    handleInvalid: "Um handle leva letras minúsculas, dígitos e '-'.",
    noSearch: "Só um administrador da instância pode buscar os Users: informe o handle de um User que você conhece, ou convide por e-mail.",
    positionHint: "Minúsculas, como tech-lead ou backend; tech-lead faz dele o Lead do time",
    optional: "Opcional",
    inviteByEmail: "Convidar por e-mail",
    invite: "Convidar",
    email: "E-mail",
    emailHint: (team) => `Só um login com este e-mail aceita; ele entra em ${team}`,
    emailInvalid: "Escreva um e-mail, como nome@example.com",
    expiresIn: "O link expira em",
    custom: "Outro",
    customLabel: "Outro prazo",
    customHint: "Números com m, h ou d, como 12h ou 2d12h",
    shape: "Escreva um prazo como 12h ou 2d.",
    cli: { show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal faz o mesmo que este comando.", shows: "O portal mostra o mesmo que este comando.", command: "O comando", copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar" },
    cancel: "Cancelar",
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
  },
};

export function textOf(lang) {
  return TEXTS[lang] || TEXTS.en;
}

// The word of a team's owner in its details (#3403): Organization for an Organization's team, else Project.
export function ownerWordOf(owner, words) {
  return owner && sameKind(owner, "Organization") ? words.organization : words.project;
}

// A team's owner row in its details: the owner's word and the name next to it (the Organization's, or the Project's
// path from the Organization).
export function ownerFactOf(team, tree, orgName, words) {
  return [ownerWordOf(team.owner, words), nodePathOf(team.owner, tree, orgName)];
}

// A tab's empty text (#3402): an opened team's tabs name the team, the screen's the teams of the scope.
export function noneOf(tab, { team = null, scope = "" }, words) {
  return team && Object.hasOwn(words.noneOpen, tab) ? words.noneOpen[tab](team) : words.none[tab](team || scope);
}

// ---- Routes: #/teams[/<tab>[/<item>]] and #/teams/open/<team>[/<tab>[/<item>]]. A route is { tab, item, team }: item
// the chosen row's id on its tab (a team's id, a User's handle, an invitation's or a binding's name), team the opened one.

export const TABS = ["teams", "members", "invitations", "access"];
export const OPEN_TABS = ["members", "invitations", "access"];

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
  if (parts[0] !== "teams") {
    return null;
  }
  const ids = decoded(parts.slice(1));
  if (ids.includes(null)) {
    return null;
  }
  const at = (tab, item = null, team = null) => ({ tab, item, team });
  if (ids.length === 0 || (ids.length === 1 && ids[0] === "")) {
    return at("teams");
  }
  if (ids[0] === "open") {
    const [, team, tab = "members", item] = ids;
    if (!team || !ID.test(team) || !OPEN_TABS.includes(tab) || ids.length > 4 || (ids.length === 4 && !goodItem(item))) {
      return null;
    }
    return at(tab, item || null, team);
  }
  const [tab, item] = ids;
  if (!TABS.includes(tab) || ids.length > 2 || (ids.length === 2 && !goodItem(item))) {
    return null;
  }
  return at(tab, item || null);
}

// An opened team's tab is Members unless another is given; the screen's is Teams.
export function hashOf({ tab = null, item = null, team = null } = {}) {
  const tail = item ? `/${encodeURIComponent(item)}` : "";
  if (team) {
    const shown = OPEN_TABS.includes(tab) ? tab : "members";
    return `${teamHashOf(team)}${shown !== "members" || item ? `/${shown}${tail}` : ""}`;
  }
  const shown = TABS.includes(tab) ? tab : "teams";
  return shown === "teams" && !item ? "#/teams" : `#/teams/${shown}${tail}`;
}

// The Organizations' old team routes (#3259) and the accept screen's "Open the team" link (#3372): the Teams tab, a team
// of the Organization and a Project's team land on the Teams screen, the team opened. Their Organization is kept so the
// bar's context names it. Anything else stays where it is (null).
// A trailing slash, and a team's tab after it (members, invitations or access), land the same way.
export function legacyOf(hash) {
  const parts = String(hash || "").replace(/^#\/?/, "").replace(/\/+$/, "").split("/");
  if (parts[0] !== "organizations") {
    return null;
  }
  const ids = decoded(parts.slice(1));
  if (ids.includes(null) || !ids.every((id) => ID.test(id))) {
    return null;
  }
  const [org, kind] = ids;
  // The Organizations screen's own routes (#3327): the list, one chosen, an opened Organization.
  if (org === "open" || org === "organizations") {
    return null;
  }
  // The team and what follows it: <team>, or <team>/<tab>.
  const teamAt = kind === "teams" ? 2 : kind === "projects" ? 3 : -1;
  if (kind === "teams" && ids.length === 2) {
    return { org, hash: "#/teams" };
  }
  if (teamAt < 0 || ids.length <= teamAt || ids.length > teamAt + 2) {
    return null;
  }
  const tab = ids[teamAt + 1];
  if (tab !== undefined && !OPEN_TABS.includes(tab)) {
    return null;
  }
  return { org, hash: hashOf({ team: ids[teamAt], tab: tab || null }) };
}

// ---- What the API answers, as the screen reads it.

const idOf = (item) => String((item && item.metadata && item.metadata.name) || "");
const nameOf = (item) => String((item && item.spec && item.spec.name) || idOf(item));
const sameKind = (ref, kind) => Boolean(ref) && typeof ref.kind === "string" && ref.kind.toLowerCase() === kind.toLowerCase();
const byText = (a, b) => a.localeCompare(b, "en");

// The teams the context reaches (#3293): with an active Project, those whose owner is it; with none, the Organization's
// own and those of its Projects at any depth (tree: organizations.js treeOf). No sub-projects of the active one here.
export function scopeOf(items, { org, tree = [], project = null } = {}) {
  if (!org) {
    return [];
  }
  const inTree = new Set(tree.map((each) => each.id));
  const wanted = (owner) => (project
    ? sameKind(owner, "Project") && refId(owner) === project
    : (sameKind(owner, "Organization") && refId(owner) === org) || (sameKind(owner, "Project") && inTree.has(refId(owner))));
  return (Array.isArray(items) ? items : [])
    .filter((item) => item && item.spec && idOf(item) && wanted(item.spec.owner))
    .map((item) => ({ id: idOf(item), name: nameOf(item), owner: { kind: sameKind(item.spec.owner, "Project") ? "Project" : "Organization", id: refId(item.spec.owner) } }));
}

// Where a team is, by name: the Organization's name, or its Project's path (payments › payments-api).
export function nodePathOf(owner, tree, orgName) {
  if (!owner || sameKind(owner, "Organization")) {
    return orgName;
  }
  const path = pathOf(tree || [], owner.id);
  return path.length ? path.join(" › ") : owner.id;
}

// A team's bindings: those naming it by its id, as the server matches them (api/teams_routes.py); one naming a team by
// its name gives that team nothing there, so it shows nothing here. A User's never.
export function bindingsOf(items, team) {
  return (Array.isArray(items) ? items : [])
    .filter((item) => item && item.spec && idOf(item) && typeof item.spec.team === "string" && item.spec.team === team.id)
    .map((item) => ({ name: idOf(item), role: String(item.spec.role || ""), owner: item.spec.owner ? { kind: sameKind(item.spec.owner, "Project") ? "Project" : "Organization", id: refId(item.spec.owner) } : null, position: String(item.spec.position || ""), team: team.id }))
    .sort((a, b) => byText(a.name, b.name));
}

// A team whose members are administrators of the Organization: the Organization's administrators team (as
// organizations.js has always found it), or one a binding gives the role administrator on the Organization, to every member.
export function adminTeam(team, bindings, org) {
  if (sameKind(team.owner, "Organization") && team.owner.id === org && team.name === ADMINISTRATORS) {
    return true;
  }
  return bindingsOf(bindings, team).some((each) => each.role === ADMINISTRATOR && !each.position && each.owner && sameKind(each.owner, "Organization") && each.owner.id === org);
}

const passed = (when, now) => {
  const time = Date.parse(when || "");
  return Number.isFinite(time) && time <= now;
};

// An invitation's state, computed as `nereus invitation list` computes it: accepted when status.acceptedAt is set,
// rejected or requestExpired when its request ended without a yes (status.requestEnded, #4418), expired when
// spec.expiresAt has passed, waiting while a Gate holds it (#4405), stopped when nobody stands behind its link any more
// (status.linkStopped), else pending.
export function invitationState(item, now = Date.now()) {
  const status = (item && item.status) || {};
  if (status.acceptedAt) {
    return "accepted";
  }
  if (status.requestEnded === "rejected" || status.requestEnded === "expired") {
    return status.requestEnded === "rejected" ? "rejected" : "requestExpired";
  }
  if (passed(item && item.spec && item.spec.expiresAt, now)) {
    return "expired";
  }
  return approvalOf(item) ? "waiting" : stopOf(item) ? "stopped" : "pending";
}

// Why the link of a pending invitation stopped, as the API answers it; "" for none and for a word this screen does not know.
const STOPS = ["creatorDisabled", "creatorGone", "renewerDisabled", "renewerGone"];
function stopOf(item) {
  const why = item && item.status && item.status.linkStopped;
  return STOPS.includes(why) ? why : "";
}

// How its request ended without a yes, "" while it waits or with none; and whether its link lets no one in again but by a
// change elsewhere: such an invitation offers no new link and no copy of the one it has (#4418).
const endOf = ({ state }) => (state === "rejected" ? "rejected" : state === "requestExpired" ? "expired" : "");
const isDead = (invitation) => Boolean(endOf(invitation) || invitation.stopped);

// The name of the Approval an object a Gate holds waits for; "" with no hold.
function approvalOf(item) {
  return String(((item && item.metadata && item.metadata.annotations) || {})[HELD] || "");
}

// The chip of an invitation's state, in its row and its head; none for a pending one (#3515).
function inviteChips(doc, { state }, words) {
  if (state === "stopped") {
    return [stateChip(doc, "attention", words.stopped)];
  }
  if (state === "requestExpired") {
    return [stateChip(doc, "expired", words.requestExpired)];
  }
  return ["rejected", "expired", "waiting"].includes(state) ? [stateChip(doc, state, words[state])] : [];
}

// When an invitation expires, for its row and its head (#3515, the approved mockup, owner 2026-12-20): one past it
// keeps only the date, since its chip says "Expired" or how its request ended; the others say "expires <date>".
function inviteWhen(invitation, words) {
  if (!invitation.expiresAt) {
    return "";
  }
  const date = dayOf(invitation.expiresAt);
  return invitation.past ? date : words.expires(date);
}

// An invitation's row (#3401): titled by the e-mail it was sent to, by its id when it names no e-mail; its line is the
// mockup's inviteLine (project-picker-v2.html, #3515): <id> · team <name> · expires <date>, the id first also then; why its
// link stopped comes right after the id, so a narrow pane never cuts it (#4418).
export function invitationRowOf(invitation, teamName, when, words) {
  const why = invitation.state === "stopped" ? words.stops[invitation.stopped] : "";
  const line = [invitation.name, why, words.teamNamed(teamName), when].filter(Boolean).join(" · ");
  return { title: invitation.email || invitation.name, line };
}

// A Binding's row (#3415, the mockup's bindName and bindLine in project-picker-v2.html): titled by the Binding's name,
// then the role it gives, to whom and where; the chosen Binding's header says the same two lines.
export function bindingRowOf(binding, teamName, where, words) {
  const line = `${words.gives(binding.role, teamName)}${binding.position ? `, ${words.onlyPosition(binding.position)},` : ""} ${words.at(where)}`;
  return { title: binding.name, line };
}

// The invitations of a team (an id) or of teams (a list of ids) not accepted: pending and expired (an expired one keeps
// its Resend) or stopped, by name. Its e-mail as the API answers it, whole (#3401): the API lists an invitation only to
// who may list the team's.
export function invitationsOf(items, teams, now = Date.now()) {
  const wanted = new Set(Array.isArray(teams) ? teams : [teams]);
  return (Array.isArray(items) ? items : [])
    .filter((item) => item && item.spec && wanted.has(item.spec.team) && idOf(item))
    .map((item) => ({ name: idOf(item), team: item.spec.team, email: String(item.spec.email || ""), state: invitationState(item, now), approval: approvalOf(item), stopped: stopOf(item), past: passed(item.spec.expiresAt, now), expiresAt: String(item.spec.expiresAt || ""), position: String(item.spec.position || ""), createdBy: String(item.spec.createdBy || ""), renewedBy: String(item.spec.renewedBy || ""), createdAt: String((item.metadata && item.metadata.creationTimestamp) || "") }))
    .filter((item) => item.state !== "accepted")
    .sort((a, b) => byText(a.name, b.name));
}

// A team's members as GET /v1/teams/teams/{id} answers them: the Member's metadata.name (what Remove sends), its User,
// its position, whether its access ended, whether it is the lead (tech-lead, not ended, not held for an undecided
// Approval: leads()'s rule) and its spec (what Make lead applies again). The lead first, then the others by User name.
// No display name: the Member carries none.
export function membersOf(answer, now = Date.now()) {
  const found = answer && Array.isArray(answer.members) ? answer.members : [];
  return found
    .filter((item) => item && item.spec && typeof item.spec.user === "string" && idOf(item))
    .map((item) => {
      const expired = passed(item.spec.expiresAt, now);
      const position = String(item.spec.position || "");
      const held = Boolean(((item.metadata && item.metadata.annotations) || {})[HELD]);
      return { name: idOf(item), user: item.spec.user, position, expired, held, lead: position === TECH_LEAD && !expired && !held, spec: { ...item.spec } };
    })
    .sort((a, b) => b.lead - a.lead || byText(a.user, b.user));
}

export function leadOf(members) {
  const found = (members || []).find((each) => each.lead);
  return found ? found.user : "";
}

// The team-lead check's first half, from the members the API answered: the person holds a Member of the team whose
// position is tech-lead and whose access has not ended.
export function leads(answer, user, now = Date.now()) {
  if (!user) {
    return false;
  }
  return (answer && Array.isArray(answer.members) ? answer.members : []).some((item) => {
    const spec = (item && item.spec) || {};
    // A Member held for an undecided Approval gives nothing (the server's lead_refusal). expiresAt absent, or in the
    // future; one that does not read as a time gives nothing (fail closed).
    const annotations = (item && item.metadata && item.metadata.annotations) || {};
    return !annotations[HELD] && spec.user === user && spec.position === TECH_LEAD && (!spec.expiresAt || Date.parse(spec.expiresAt) > now);
  });
}

// can-i's answer gives the administrator check's second half: allowed, through a binding of the built-in role
// administrator. Any other answer, a refusal, an error or a timeout: false.
export function administers(found) {
  return Boolean(found && found.ok && found.body && found.body.allowed === true && Array.isArray(found.body.bindings)
    && found.body.bindings.some((binding) => binding && binding.role === ADMINISTRATOR));
}

// can-i about creating a team's members at its owner: whether the person holds a role there (the administrator check).
export const manageQuestion = (owner) => ({ verb: "create", reef: "teams", kinds: "members", owner: { kind: String(owner.kind).toLowerCase(), id: owner.id } });
// can-i about the teams themselves at a node (#3417): create (New team) or update (Edit team).
export const createQuestion = (verb, owner) => ({ verb, reef: "teams", kinds: "teams", owner: { kind: String(owner.kind).toLowerCase(), id: owner.id } });

// ---- The Teams tab: the order and the groups.

export const TEAM_SORTS = ["name", "lead", "members"];
export const TEAM_GROUPS = ["none", "project", "lead"];
export const SORT_DEFAULT = LIST_SORT;

export function teamSortOf(kept) {
  return sortOf(kept, TEAM_SORTS);
}

// The Teams tab's groups of rows: facts(team) gives { admin, lead, members, project }. Admin teams first in every order
// and first inside their group; a team with no lead after the others when ordered by Lead; a tie by name. Grouped by
// Project (its path) or Lead (noLead its own group, last), groups by name; ungrouped, one group with a null label.
export function teamRows(teams, { query = "", sort = SORT_DEFAULT, group = "none", facts, noLead = "No lead" } = {}) {
  const typed = String(query || "").trim().toLowerCase();
  const shown = teams.filter((team) => !typed || team.name.toLowerCase().includes(typed) || (facts(team).lead || "").includes(typed));
  const sign = sort.dir === "desc" ? -1 : 1;
  const byName = (a, b) => byText(a.name, b.name) || byText(a.id, b.id);
  const order = (a, b) => {
    const [x, y] = [facts(a), facts(b)];
    if (x.admin !== y.admin) {
      return x.admin ? -1 : 1;
    }
    if (sort.key === "lead") {
      if (Boolean(x.lead) !== Boolean(y.lead)) {
        return x.lead ? -1 : 1;
      }
      return sign * (byText(x.lead, y.lead) || byName(a, b));
    }
    if (sort.key === "members") {
      return sign * (x.members - y.members) || byName(a, b);
    }
    return sign * byName(a, b);
  };
  const sorted = [...shown].sort(order);
  if (group !== "project" && group !== "lead") {
    return sorted.length ? [{ label: null, teams: sorted }] : [];
  }
  const groups = new Map();
  for (const team of sorted) {
    const label = group === "project" ? facts(team).project : facts(team).lead || noLead;
    groups.set(label, [...(groups.get(label) || []), team]);
  }
  return [...groups.entries()]
    .sort(([a], [b]) => (group === "lead" && (a === noLead) !== (b === noLead) ? (a === noLead ? 1 : -1) : byText(a, b)))
    .map(([label, list]) => ({ label, teams: list }));
}

// The people across the teams (reads: team id to { ok, members }): one row per User, their teams by name.
export function peopleOf(teams, reads) {
  const people = new Map();
  for (const team of teams) {
    const read = reads.get(team.id);
    for (const member of read && read.ok ? read.members : []) {
      people.set(member.user, [...(people.get(member.user) || []), { team, member }]);
    }
  }
  return [...people.entries()]
    .map(([user, entries]) => ({ user, teams: entries.sort((a, b) => byText(a.team.name, b.team.name)) }))
    .sort((a, b) => byText(a.user, b.user));
}

// ---- The Add dialog's rules.

// The link's expiry (`nereus invitation create --invitation-expires`): its chips, its check and its component are
// expiry.js's, shared with New environment's (#3413, #3476); here its default.
export { INVITE_CHIPS, inviteExpiryOf };
export const INVITE_DEFAULT = "7d";
export const handleOk = (text) => ID.test(String(text || ""));
export const emailOk = (text) => /^[^@\s<>"'&]+@[^@\s<>"'&]+\.[a-z]{2,}$/i.test(String(text || "").trim());

// The Users as GET /v1/core/users answers them: the handle and the e-mail, by handle.
export function usersOf(answer) {
  return (answer && Array.isArray(answer.items) ? answer.items : [])
    .filter((item) => idOf(item))
    .map((item) => ({ handle: idOf(item), email: String((item.spec && item.spec.email) || "") }))
    .sort((a, b) => byText(a.handle, b.handle));
}

// Whether a User is the text typed: its handle or its e-mail exactly.
const isTyped = (user, typed) => user.handle === typed || user.email.toLowerCase() === typed;

// The Users a search finds by handle or e-mail, five at most, the one typed exactly first, looked for over the whole
// list (never cut), each marked taken when already in the team (the dialog shows it disabled, "Already in <team>", so a
// member is never sent an invitation instead).
export function foundUsers(users, query, taken = []) {
  const typed = String(query || "").trim().toLowerCase();
  if (!typed) {
    return [];
  }
  const inTeam = new Set(taken);
  const matches = users.filter((user) => user.handle.includes(typed) || user.email.toLowerCase().includes(typed));
  return [...matches.filter((user) => isTyped(user, typed)), ...matches.filter((user) => !isTyped(user, typed))]
    .slice(0, 5)
    .map((user) => ({ ...user, taken: inTeam.has(user.handle) }));
}

// The User free to add whose handle or e-mail is exactly the text typed, over the whole list; "" when none.
export function exactUser(users, query, taken = []) {
  const typed = String(query || "").trim().toLowerCase();
  const found = typed && Array.isArray(users) ? users.find((user) => isTyped(user, typed)) : null;
  return found && !taken.includes(found.handle) ? found.handle : "";
}

// Whether a search offers "Invite by e-mail": only for no one found, never when a User free to add matches, nor when the
// typed handle or e-mail is a member's already.
export function offersInvite(users, query, taken = []) {
  const typed = String(query || "").trim().toLowerCase();
  return Boolean(users && typed && !users.some((user) => isTyped(user, typed)) && !foundUsers(users, query, taken).some((each) => !each.taken));
}

// The User the Add dialog sends: the one picked, else the exact one searched, else the handle typed (no search).
export function addUserOf({ users = null, search = true, query = "", taken = [], pick = "", handle = "" }) {
  return pick || (search ? exactUser(users, query, taken) : String(handle || "").trim());
}

// What the Add dialog's main button does: add, invite-mode, invite, or "" (disabled). team says one is chosen,
// inviteReady that the invitation's fields are valid.
export function addActOf({ inviting = false, team = false, users = null, search = true, query = "", taken = [], pick = "", handle = "", inviteReady = false }) {
  if (inviting) {
    return team && inviteReady ? "invite" : "";
  }
  if (pick || (search && exactUser(users, query, taken))) {
    return team ? "add" : "";
  }
  if (!search) {
    return team && handleOk(String(handle || "").trim()) ? "add" : "";
  }
  return offersInvite(users, query, taken) ? "invite-mode" : "";
}

// The Add dialog's command (#3400): the command of the button it offers, with what was typed. The invitation once it
// turns to Invite or offers it (the e-mail searched, when it is one); else the member, with the User picked, the handle
// typed (no search) or the one free User whose handle or e-mail is the text searched (addUserOf, what Add sends).
export function addCommandOf({ team, inviting = false, users = null, search = true, query = "", taken = [], pick = "", handle = "", fields = {}, position = "" }) {
  if (inviting || (search && !pick && offersInvite(users, query, taken))) {
    const typed = String(query || "").trim();
    return commandOf("invite", { team, fields: inviting ? fields : { ...fields, email: emailOk(typed) ? typed : "" } });
  }
  return commandOf("member", { user: addUserOf({ users, search, query, taken, pick, handle }), team, position });
}

// ---- The requests, as the CLI sends them.

const at = (base, name) => `${base}/${encodeURIComponent(name)}`;

export const teamRequest = (team, accessToken) => readRequest(at(TEAMS, team), accessToken);
// `nereus teams member create <user> --team <team> [--position p]`: the Member <team>.<user>, made only if it is new.
export function memberRequest(team, user, position, accessToken) {
  const given = String(position || "").trim();
  return request("PUT", at(MEMBERS, `${team}.${user}`), { spec: { team, user, kind: "person", ...(given ? { position: given } : {}) }, mustNotExist: true }, accessToken);
}
// Make lead / Remove as lead: the Member applied again with position tech-lead or none, the rest of its spec kept.
export function leadRequest(member, lead, accessToken) {
  const { position, ...rest } = member.spec;
  return request("PUT", at(MEMBERS, member.name), { spec: { ...rest, ...(lead ? { position: TECH_LEAD } : {}) }, mustNotExist: false }, accessToken);
}
// `nereus invitation create --team <id> [--email] [--position] [--invitation-expires]`: only what is given. The e-mail
// goes whole here, and the API answers it whole to who may list the team's invitations (#3401).
export function inviteRequest(team, fields, accessToken) {
  const spec = { team };
  for (const key of ["email", "position", "invitationExpires"]) {
    const value = fields && typeof fields[key] === "string" ? fields[key].trim() : "";
    if (value) {
      spec[key] = value;
    }
  }
  return request("POST", INVITATIONS, { spec }, accessToken);
}
// The Approval a held invitation waits for (#4405): its answer says whether the person may read it.
export const approvalRequest = (name, accessToken) => readRequest(at(APPROVALS, name), accessToken);
// The same invitation asked as a dry run (#3385), with only what decides its access: nothing is made, and the answer says
// whether the team gives a role to who joins in that position.
export function accessRequest(team, position, accessToken) {
  const sent = inviteRequest(team, { position }, accessToken);
  return { ...sent, url: `${sent.url}?dryRun=true` };
}
// The command under an invitation's warning that its team gives no access; null when the answer warns of nothing.
export function noAccessOf(answer) {
  if (!answer || answer.access !== false) {
    return null;
  }
  const [, command = ""] = String((Array.isArray(answer.warnings) && answer.warnings[0]) || "").split("\n");
  return { command: command.trim() };
}
// A new link for an invitation nobody accepted (`nereus invitation apply <name>`): the old link stops at once.
export const resendRequest = (name, accessToken) => request("PUT", at(INVITATIONS, name), { spec: {} }, accessToken);
export const revokeRequest = (name, accessToken) => request("DELETE", at(INVITATIONS, name), undefined, accessToken);
// The Member by its metadata.name as the API answered it (<team-id>.<member>), never built.
export const removeRequest = (member, accessToken) => request("DELETE", at(MEMBERS, member), undefined, accessToken);
export const leaveRequest = (team, accessToken) => request("DELETE", `${at(TEAMS, team)}/membership`, undefined, accessToken);

// A value as a POSIX shell reads it back: as it is when only safe characters, else in single quotes, an inner single
// quote written '\'' (#3400: what a person types goes into a command they may copy and run).
export function shellWord(value) {
  const text = String(value);
  return /^[A-Za-z0-9@._:/=-]+$/.test(text) ? text : `'${text.replaceAll("'", "'\\''")}'`;
}

// The CLI's command for each path and item, under "Show CLI command", in a confirmation and on an item. Every value is
// a shellWord; a placeholder (<user>) is not a value.
export function commandOf(action, { team = "", user = "", position = "", invitation = "", fields = {}, name = "" } = {}) {
  const given = (value) => typeof value === "string" && value.trim() ? shellWord(value.trim()) : "";
  const q = (value) => (value === "<team>" ? value : shellWord(value));
  if (action === "member") {
    return `nereus teams member create ${given(user) || "<user>"} --team ${q(team)}${given(position) ? ` --position ${given(position)}` : ""}`;
  }
  if (action === "invite") {
    const pos = given(fields.position) ? ` --position ${given(fields.position)}` : "";
    return `nereus invitation create --team ${q(team)} --email ${given(fields.email) || "<e-mail>"}${pos} --invitation-expires ${given(fields.invitationExpires) || "<span>"}`;
  }
  return {
    remove: `nereus teams member delete ${q(user)} --team ${q(team)}`,
    leave: `nereus teams leave ${q(team)}`,
    resend: `nereus invitation apply ${q(invitation)}`,
    revoke: `nereus invitation delete ${q(invitation)}`,
    invitation: `nereus invitation get ${q(invitation)}`,
    team: `nereus teams get ${q(team)}`,
    delete: `nereus teams delete ${q(team)}`,
    unbind: `nereus authorization binding delete ${q(name)}`,
    binding: `nereus authorization binding get ${q(name)}`,
  }[action] || "";
}

// ---- Delete team (#3697), on the API's DELETE /v1/teams/teams/{id} (teams_service.delete_team), in project-delete.js's dialog.
export const teamDeleteRequest = (team, accessToken, dryRun) => deletion(`${at(TEAMS, team)}${dryRun ? "?dryRun=true" : ""}`, accessToken);

// What the dialog says and does: a Project's words, with the team's own.
export const deleteWordsOf = (words) => ({ ...deleteTextOf(words.deletion.lang), ...words.deletion });

// What the dialog shows for an answer (project-delete.js's checkedOf, for a team): the invitations that stop, or each thing
// that holds the team, from the API's own list, with the commands that take them out and then delete it. accessOf(name): the
// role and the place of a Binding the person reads, else null. tab: the opened team's, where the first of them is.
export function deletionOf(found, team, accessOf, words) {
  const said = deleteWordsOf(words);
  if (found.ok) {
    if (found.body.result !== "dryRun") {
      return { state: "failed", lines: [said.unread], rows: [], tab: null, again: true };
    }
    const stopped = Array.isArray(found.body.invitations) ? found.body.invitations.length : 0;
    return { state: "ready", lines: [stopped ? said.stops(stopped) : said.empty, said.final], rows: [], tab: null };
  }
  if (found.code === "NotFound") {
    return { state: "gone", lines: [], rows: [], tab: null };
  }
  if (found.code === "Refused" && found.keeps) {
    return { state: "held", heading: said.keptTitle(team.name), lines: [said.kept], rows: [], tab: null };
  }
  if (found.code === "Refused") {
    const holds = (found.holds || []).filter((each) => each && (each.plural === "members" || each.plural === "bindings")).map((each) => ({ member: each.plural === "members", name: String(each.name) }));
    const rows = holds.map(({ member, name }) => {
      const access = member ? null : accessOf(name);
      return { name, line: member ? said.member : access ? said.where(access.role, access.where) : said.access };
    });
    const commands = [...holds.map(({ member, name }) => (member ? commandOf("remove", { user: name, team: team.id }) : commandOf("unbind", { name }))), commandOf("delete", { team: team.id })];
    return { state: "held", lines: [rows.length ? said.holds : said.holdsSome], rows, tab: rows.length ? (holds[0].member ? "members" : "access") : null, command: commands.join("\n") };
  }
  return { state: "failed", lines: [reasonOf(found, team.name, said)], rows: [], tab: null, again: found.status !== 401 && found.status !== 403 };
}

// What is said once the team is gone, from the delete's own answer, with how many invitations the API could not delete with it.
export function deletedLine(body, name, words) {
  const left = body && Array.isArray(body.invitationsLeft) ? body.invitationsLeft.length : 0;
  return left ? deleteWordsOf(words).left(name, left) : deleteWordsOf(words).done(name);
}

// What a person's row in a team offers: Make lead or Remove as lead and Remove for who manages the team; Leave on one's
// own Member, asked nothing.
export function memberActions({ manage, member, user }) {
  const mine = member.user === user;
  return [...(manage ? [member.lead ? "unlead" : "lead"] : []), ...(mine ? ["leave"] : manage ? ["remove"] : [])];
}

// The FAB follows the tab (#3398), for who may add to one of the teams shown: Add on Members (the screen's and an opened
// team's); none on Access until New binding exists; an opened team's Invitations keeps Add until its Invite FAB (#3416).
// New team on the Teams tab (#3417), for who may create a team at the scope (create). A team chosen there (chosen, #3509,
// owner's decision 3) puts Add member into it first, for who manages it (manage), then the list's New team.
export function fabOf({ tab, team, manage, create = false, chosen = false }, texts) {
  if (!team && tab === "teams") {
    const inside = chosen && manage ? [{ id: "add", label: texts.addMember, icon: "add" }] : [];
    return [...inside, ...(create ? [{ id: "team", label: texts.newTeam, icon: "add" }] : [])];
  }
  const adds = tab === "members" || (team && tab === "invitations");
  return manage && adds ? [{ id: "add", label: team ? texts.add : texts.addMember, icon: "add" }] : [];
}

// The item shown on a tab: the route's when listed, else side by side the first; none on a phone.
export function pickOf(ids, wanted, first) {
  if (wanted) {
    return ids.includes(wanted) ? wanted : null;
  }
  return first && ids.length ? ids[0] : null;
}

// A date as the person's own calendar day (YYYY-MM-DD), as expiry.js shows a time in the browser's zone; "" when it
// does not read as a time.
export function dayOf(when) {
  const time = Date.parse(when || "");
  if (!Number.isFinite(time)) {
    return "";
  }
  const at = new Date(time);
  const two = (n) => String(n).padStart(2, "0");
  return `${at.getFullYear()}-${two(at.getMonth() + 1)}-${two(at.getDate())}`;
}
const day = dayOf;

// What a role gives, in words: only the texts' own keys (a role named constructor has none).
export const roleWords = (words, role) => (Object.hasOwn(words.roles, role) && typeof words.roles[role] === "string" ? words.roles[role] : "");

// The view's settings this screen keeps on the device, through deps.kept: the Teams tab's order and group.
export const KEPT = { sort: "nereus.teams.sort", group: "nereus.teams.group" };

// Draws the section and answers { open(route), redraw(), rescope(), declared(), tab(id), act(id), back() }. deps: doc,
// section, split (split.js), kit (actions.js: menu, confirm, modal, field, terminal, snack), icon(name), lang(), fetcher,
// token(), me() (GET /v1/me's answer now), current() (the bar's Organization's id), project() (the active Project's id or
// null), base (the portal's address, for the links), nav (share, clipboard), qr(link), wide() (a desktop's window),
// anchor() (the shell's FAB), changed() (the shell draws its path and FAB again), focusBack() (the shell's back arrow),
// reloadMe() (GET /v1/me again, after Leave), again() (signs in again), now(), kept ({ get(key), set(key, value or null) }), trail (back.js's stack).
export function teamsScreen(deps) {
  const { doc, section, split, kit } = deps;
  const now = () => (deps.now ? deps.now() : Date.now());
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
  const iconButton = (id, icon) => {
    const button = h("button", "nk-icon-action");
    button.type = "button";
    if (id) {
      button.id = id;
    }
    button.append(deps.icon(icon));
    return button;
  };
  const t = () => textOf(deps.lang());
  // canTeam: whether New team is offered at the scope (#3417); rights: whether a team may be edited or deleted, by the verb and its owner.
  const fresh = () => ({ tree: null, projects: 0, teams: null, invitations: [], invitationsRefusal: null, bindings: [], bindingsRefusal: null, refusals: {}, reads: new Map(), manage: new Map(), administers: new Map(), canTeam: false, scope: null, rights: new Map(), hadRights: new Map(), missed: [] });
  const keptGroup = kept.get(KEPT.group);
  const state = {
    route: { tab: "teams", item: null, team: null }, org: null, project: null, data: fresh(), loaded: false, gen: 0, busy: new Set(), notice: null,
    // live: what the shell's refresh line says (#3510, refresh.js); held: the item chosen when a read ended, { view, id }.
    live: { on: false, updated: null, reading: false, failed: false }, held: null,
    // approvals: by an Approval's name, whether the person may read it (null while asked), for the link to it (#4405).
    approvals: new Map(),
    links: new Map(), reveal: null, hold: null, copied: false, closed: new Set(), focusOpen: null, focusBack: false, reading: null,
    ui: { query: new Map(), sort: teamSortOf(kept.get(KEPT.sort)), group: TEAM_GROUPS.includes(keptGroup) ? keptGroup : "none" },
  };
  let pick = null;

  // ---- The frame, drawn once.
  const frameNode = h("div", "nk-split");
  frameNode.id = "teams-split";
  frameNode.dataset.pane = "list";
  const list = h("section", "nk-pane-list");
  list.id = "teams-list";
  const head = h("div", "nk-pane-head");
  const listNotice = h("p", "nk-notice");
  listNotice.id = "teams-list-notice";
  listNotice.dataset.tone = "error";
  listNotice.setAttribute("role", "alert");
  const find = h("label", "nk-find");
  find.setAttribute("role", "search");
  const findIcon = h("span", "nk-find-icon");
  findIcon.setAttribute("aria-hidden", "true");
  findIcon.append(deps.icon("search"));
  const filter = h("input");
  filter.id = "teams-filter";
  filter.type = "search";
  filter.autocomplete = "off";
  filter.spellcheck = false;
  find.append(findIcon, filter);
  const chips = h("div", "nk-chips");
  chips.id = "teams-chips";
  chips.setAttribute("role", "group");
  const sortChip = h("button", "nk-chip teams-sort");
  sortChip.type = "button";
  sortChip.id = "teams-sort";
  sortChip.setAttribute("aria-haspopup", "menu");
  const groupChip = h("button", "nk-chip");
  groupChip.type = "button";
  groupChip.id = "teams-group";
  groupChip.setAttribute("aria-haspopup", "menu");
  chips.append(groupChip, sortChip);
  const note = h("p", "nk-notice teams-note");
  note.id = "teams-note";
  note.dataset.tone = "neutral";
  head.append(listNotice, find, chips, note);
  const rows = h("div", "nk-pane-rows");
  rows.id = "teams-rows";
  list.append(head, rows);

  const one = h("section", "nk-pane-item");
  one.id = "teams-one";
  const nothing = h("div", "nk-nothing");
  nothing.id = "teams-nothing";
  const nothingIcon = h("span", "nk-nothing-icon");
  nothingIcon.setAttribute("aria-hidden", "true");
  const nothingTitle = h("h2");
  const nothingLine = h("p");
  nothing.append(nothingIcon, nothingTitle, nothingLine);
  // The NDS's item header (#3514).
  const header = itemHeader(doc, {
    icon: deps.icon, tags: "teams-tags", own: "teams-actions",
    ids: { head: "teams-head", name: "teams-name", line: "teams-item-line", facts: "teams-facts", back: "teams-back", close: "teams-close" },
  });
  const { head: itemHead, tile, name: itemName, tags: itemTags, line, facts } = header;
  // The NDS's list row (#3406): the facts fold on one pane, the rows swipe to their actions.
  const fold = factsFold(doc, facts);
  const body = h("div", "nk-item-body");
  const main = h("div", "nk-item-main");
  main.id = "teams-main";
  body.append(main);
  one.append(nothing, itemHead, header.bar, body);
  frameNode.append(list, one);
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
  const viewKey = () => `${state.route.team || ""}/${state.route.tab}`;
  const closeItem = () => {
    state.closed.add(viewKey());
    go(hashOf({ tab: state.route.tab, team: state.route.team }));
  };

  // ---- What the screen shows, from the lists read.
  const token = () => deps.token();
  const ask = (sent, wait = READ_FOR) => asked(deps.fetcher, sent, wait);
  const orgName = () => (organizationsOf(deps.me()).find((each) => each.id === state.org) || { name: state.org || "" }).name;
  const tree = () => state.data.tree || [];
  const allTeams = () => scopeOf(state.data.teams, { org: state.org, tree: tree(), project: null });
  const scoped = () => scopeOf(state.data.teams, { org: state.org, tree: tree(), project: state.project });
  const opened = () => (state.route.team ? allTeams().find((each) => each.id === state.route.team) || null : null);
  // The team chosen beside the Teams tab's list (#3509): what the FAB's Add member adds to.
  const chosenTeam = () => (!state.route.team && state.route.tab === "teams" && pick && pick.team ? pick.team : null);
  const shownTeams = () => (state.route.team ? (opened() ? [opened()] : []) : scoped());
  const pathOfTeam = (team) => nodePathOf(team.owner, tree(), orgName());
  // Whether the person reads any Project or team, of any Organization (#3385): true, false, or null while a read of the two
  // failed or was refused, when nobody can tell.
  const readsAny = () => (!state.data.teams || state.data.refusals.projects || state.data.refusals.teams ? null : state.data.projects > 0 || state.data.teams.length > 0);
  // The team joined that gives no access, where its Organization is empty for its new member; null anywhere else.
  const joinedHere = () => {
    const joined = readsAny() === false && deps.joined ? deps.joined() : null;
    return joined && joined.org === state.org ? joined : null;
  };
  const scopeWords = () => (state.project ? nodePathOf({ kind: "Project", id: state.project }, tree(), orgName()) : orgName());
  const membersRead = (team) => state.data.reads.get(team.id);
  const membersOfTeam = (team) => {
    const read = membersRead(team);
    return read && read.ok ? read.members : [];
  };
  const factsOf = (team) => ({ admin: adminTeam(team, state.data.bindings, state.org), lead: leadOf(membersOfTeam(team)), members: membersOfTeam(team).length, project: pathOfTeam(team) });
  const people = () => {
    const found = peopleOf(shownTeams(), state.data.reads);
    // In a team's own list, its lead first, then the others by name.
    if (state.route.team) {
      found.sort((a, b) => b.teams[0].member.lead - a.teams[0].member.lead || byText(a.user, b.user));
    }
    return found;
  };
  const invitations = () => invitationsOf(state.data.invitations, shownTeams().map((each) => each.id), now());
  const bindings = () => shownTeams().flatMap((team) => bindingsOf(state.data.bindings, team));
  const teamById = (id) => allTeams().find((each) => each.id === id) || null;
  const query = () => state.ui.query.get(viewKey()) || "";
  const manages = (team) => state.data.manage.get(team.id) === true;
  const addable = () => shownTeams().filter(manages);

  // The rows of the tab shown, filtered, each { id, ... }.
  function rowsNow() {
    const typed = query().trim().toLowerCase();
    const tab = state.route.tab;
    if (tab === "teams") {
      return teamRows(shownTeams(), { query: typed, sort: state.ui.sort, group: state.ui.group, facts: factsOf, noLead: t().noLead }).flatMap((group) => group.teams.map((team) => ({ id: team.id, team })));
    }
    if (tab === "members") {
      return people().filter((each) => !typed || each.user.includes(typed) || each.teams.some((entry) => entry.team.name.toLowerCase().includes(typed))).map((each) => ({ id: each.user, person: each }));
    }
    if (tab === "invitations") {
      return invitations().filter((each) => {
        const team = teamById(each.team);
        return !typed || each.name.includes(typed) || each.email.toLowerCase().includes(typed) || (team && team.name.toLowerCase().includes(typed));
      }).map((each) => ({ id: each.name, invitation: each }));
    }
    return bindings().filter((each) => {
      const team = teamById(each.team);
      return !typed || each.name.toLowerCase().includes(typed) || each.role.includes(typed) || (team && team.name.toLowerCase().includes(typed)) || nodePathOf(each.owner, tree(), orgName()).toLowerCase().includes(typed);
    }).map((each) => ({ id: each.name, binding: each }));
  }

  const choose = () => {
    if (!state.data.teams) {
      return null;
    }
    const found = rowsNow();
    const ids = found.map((each) => each.id);
    const first = !state.closed.has(viewKey()) && frame.first();
    // The first item the list chose by itself stays chosen when a read puts another one first (#3510).
    const held = first && state.held && state.held.view === viewKey() && ids.includes(state.held.id) ? state.held.id : null;
    const id = pickOf(ids, state.route.item || held, first);
    return id ? found.find((each) => each.id === id) : null;
  };

  // ---- Reading.
  // A team's members and whether the person may manage it: the tech-lead from the members, else can-i at its owner
  // (asked once per owner and read), through a binding of the role administrator. Anything else: no.
  // old: the lists on screen, whose members and right stay when the read fails (#3510).
  async function readTeam(team, data, gen, old = null) {
    const user = String((deps.me() || {}).user || "");
    const found = await ask(teamRequest(team.id, token()));
    if (gen !== state.gen) {
      return;
    }
    const before = old && old.reads.get(team.id);
    if (before && before.ok && lost(found)) {
      data.missed.push(found);
      data.reads.set(team.id, before);
      data.manage.set(team.id, old.manage.get(team.id) === true);
      return;
    }
    if (lost(found)) {
      data.missed.push(found);
    }
    data.reads.set(team.id, found.ok ? { ok: true, members: membersOf(found.body, now()) } : { ok: false, message: messageOf(found, t()) });
    if (found.ok && leads(found.body, user, now())) {
      data.manage.set(team.id, true);
      return;
    }
    const key = `${team.owner.kind}/${team.owner.id}`;
    if (!data.administers.has(key)) {
      data.administers.set(key, ask(canIRequest(manageQuestion(team.owner), token()), CHECK_FOR).then(administers));
    }
    data.manage.set(team.id, await data.administers.get(key));
  }

  // New team (#3417): can-i create teams/teams at the scope, the active Project else the Organization, apart from the
  // reads so a slow answer never holds the screen; the FAB shows only on allowed: true (fail closed).
  function askCreate(data, gen, org, old) {
    const scope = state.project ? { kind: "project", id: state.project } : org ? { kind: "organization", id: org } : null;
    if (!scope || !deps.teamForm) {
      return;
    }
    // data-can-team says can-i answered (yes or no; "" while asked), for who waits on it, a test before an absence.
    section.dataset.canTeam = "";
    // Asked again at the same scope, the answer before stands until the new one comes, so the FAB does not blink (#3510).
    data.scope = `${scope.kind}/${scope.id}`;
    data.canTeam = old.scope === data.scope && old.canTeam;
    ask(canIRequest(createQuestion("create", scope), token()), CHECK_FOR).then((found) => {
      if (gen === state.gen) {
        data.canTeam = Boolean(found && found.ok && found.body && found.body.allowed === true);
        section.dataset.canTeam = data.canTeam ? "yes" : "no";
        changed();
      }
    });
  }
  // Edit team (#3417) and Delete team (#3697): can-i update or delete teams/teams at the team's owner, asked once per verb,
  // owner and read; drawn again once known.
  const rightKey = (verb, team) => `${verb} ${team.owner.kind}/${team.owner.id}`;
  function mayTeam(verb, team) {
    const key = rightKey(verb, team);
    const data = state.data;
    if (!data.rights.has(key)) {
      data.rights.set(key, null);
      ask(canIRequest(createQuestion(verb, team.owner), token()), CHECK_FOR).then((found) => {
        data.rights.set(key, Boolean(found && found.ok && found.body && found.body.allowed === true));
        if (state.data === data && !section.hidden) {
          redraw();
        }
      });
    }
    // While it is asked again, the answer before stands: an open row keeps its actions through a refresh (#3510).
    return (data.rights.get(key) ?? data.hadRights.get(key)) === true;
  }
  // A Binding's own right (#3418): delete authorization/bindings at the node it holds, as the Roles screen asks it. One on the whole
  // installation is asked there.
  const rawBinding = (binding) => rolesBindings(state.data.bindings).find((each) => each.name === binding.name) || null;
  function mayUnbind(binding) {
    const raw = rawBinding(binding);
    const data = state.data;
    if (!raw) {
      return false;
    }
    const owner = rightNode(raw);
    const key = `unbind ${owner ? `${owner.kind}/${owner.id}` : ""}`;
    if (!data.rights.has(key)) {
      data.rights.set(key, null);
      ask(canIRequest(rightQuestion("delete", "bindings", owner), token()), CHECK_FOR).then((found) => {
        data.rights.set(key, Boolean(found && found.ok && found.body && found.body.allowed === true));
        if (state.data === data && !section.hidden) {
          redraw();
        }
      });
    }
    return (data.rights.get(key) ?? data.hadRights.get(key)) === true;
  }
  const mayEdit = (team) => Boolean(deps.teamForm) && mayTeam("update", team);
  const mayDelete = (team) => mayTeam("delete", team);
  // Whether can-i answered about the team, for a test's absence: yes or no, "" while asked.
  const knownRight = (verb, team) => ({ true: "yes", false: "no" })[state.data.rights.get(rightKey(verb, team))] || "";
  const changed = () => {
    if (deps.changed && !section.hidden) {
      deps.changed();
    }
  };

  // Draws what a read brought, the focus staying on the control it was on (#3510).
  const redraw = () => keepFocus(frameNode, draw);

  // Reads everything the screen shows; the skeleton only on its first read. A read that a newer one overtook is dropped.
  // Until every answer is in, the lists on screen stay as they are, rows and actions; what a failed read would have
  // brought stays from the read before, and the refresh line says it failed (#3510, NDS RL3 and RL5).
  async function load({ skeleton = false } = {}) {
    const gen = ++state.gen;
    const org = state.org;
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
      await readLists(gen, org);
    } catch (error) {
      // What it read cannot be drawn: the lists as they were and their time, said as a failure, never Updating for good.
      if (gen === state.gen) {
        Object.assign(state, was, { live: { ...was.live, reading: false, failed: true } });
        changed();
      }
      throw error;
    }
  }

  async function readLists(gen, org) {
    if (deps.fresh) {
      await deps.fresh();
    }
    const [projectsFound, teamsFound, invitationsFound, bindingsFound] = await Promise.all([
      ask(readRequest(PROJECTS, token())),
      ask(readRequest(TEAMS, token())),
      ask(readRequest(INVITATIONS, token())),
      ask(readRequest(BINDINGS, token())),
    ]);
    if (gen !== state.gen) {
      return;
    }
    const old = state.data;
    const data = { ...fresh(), missed: [projectsFound, teamsFound, invitationsFound, bindingsFound].filter(lost), hadRights: new Map([...old.hadRights, ...[...old.rights].filter(([, may]) => may !== null)]) };
    const words = t();
    const stays = (found) => Boolean(old.teams) && lost(found);
    data.tree = projectsFound.ok ? treeOf(projectsFound.body.items, org) : stays(projectsFound) ? old.tree : [];
    data.projects = projectsFound.ok ? (projectsFound.body.items || []).length : stays(projectsFound) ? old.projects : 0;
    data.teams = teamsFound.ok && Array.isArray(teamsFound.body.items) ? teamsFound.body.items : stays(teamsFound) ? old.teams : [];
    // Why a list is empty stays with it: a lost read after a refusal, or after another lost one, is no "none".
    const refusalOf = (found, before) => (found.ok ? null : stays(found) ? before : messageOf(found, words));
    data.refusals = { projects: refusalOf(projectsFound, old.refusals.projects), teams: refusalOf(teamsFound, old.refusals.teams) };
    // A refused or failed read is no empty list: its tab says so in the API's words.
    data.invitations = invitationsFound.ok && Array.isArray(invitationsFound.body.items) ? invitationsFound.body.items : stays(invitationsFound) ? old.invitations : [];
    data.invitationsRefusal = invitationsFound.ok ? null : stays(invitationsFound) ? old.invitationsRefusal : messageOf(invitationsFound, words);
    data.bindings = bindingsFound.ok && Array.isArray(bindingsFound.body.items) ? bindingsFound.body.items : stays(bindingsFound) ? old.bindings : [];
    data.bindingsRefusal = bindingsFound.ok ? null : stays(bindingsFound) ? old.bindingsRefusal : messageOf(bindingsFound, words);
    state.data = data;
    askCreate(data, gen, org, old);
    // Every team the screen may show: those the context reaches, and the one opened.
    const wanted = [...scoped(), ...(opened() && !scoped().some((each) => each.id === opened().id) ? [opened()] : [])];
    if (old.teams) {
      state.data = old;
    }
    await Promise.all(wanted.map((team) => readTeam(team, data, gen, old)));
    await released(doc);
    if (gen !== state.gen) {
      if (state.data === data) {
        state.data = old;
      }
      return;
    }
    state.held = pick ? { view: viewKey(), id: pick.id } : null;
    state.data = data;
    // An Approval that could not be read is asked again; one that could keeps its link meanwhile.
    state.approvals = new Map([...state.approvals].filter(([, may]) => may));
    state.loaded = true;
    const failed = data.missed.some((found) => found.status === 401) ? "ended" : data.missed.length > 0;
    state.live = { ...state.live, reading: false, failed, updated: failed ? state.live.updated : now() };
    split.loading(frameNode, false);
    // A team opened while the lists were read: read it now.
    if (!settled() && !readOpened()) {
      redraw();
    }
    // Something is readable by now (#3385): what the acceptance kept is told, and a team missing later is a team gone.
    if (readsAny() && !section.hidden && deps.dropJoined) {
      deps.dropJoined();
    }
  }

  // A team opened that the lists do not hold (deleted, or a link from elsewhere): the Teams tab, said in a snack, the
  // URL replaced so back does not return to it. True when it moved.
  function settled() {
    if (!state.route.team || !state.loaded || !state.data.teams || opened()) {
      return false;
    }
    const gone = state.route.team;
    state.route = { tab: "teams", item: null, team: null };
    state.focusOpen = null;
    const joined = deps.joined ? deps.joined() : null;
    // A screen left while it read (#3471): hidden, it keeps the address of the screen shown, says nothing over it and
    // gives up the focus it had pending.
    if (section.hidden) {
      state.focusBack = false;
      draw();
      return true;
    }
    doc.defaultView.history.replaceState(doc.defaultView.history.state, "", hashOf({}));
    draw();
    // A team joined that gives no access is there, only not for this person (#3385): the empty list says it, else the
    // snack; nothing when a read failed, which the list says.
    if (!joined || joined.team !== gone) {
      kit.snack(anchor(null), t().teamGone(gone));
    } else if (readsAny() !== null && !joinedHere()) {
      kit.snack(anchor(null), joined.line);
    }
    return true;
  }

  // A team opened outside the teams read (another Project's, by a chip, a bookmark or an old route): its members and
  // who may manage it are read before it shows, never an empty team with no actions.
  function readOpened() {
    const team = opened();
    if (!team || !state.loaded || state.data.reads.has(team.id) || state.reading === team.id) {
      return false;
    }
    const data = state.data;
    const gen = state.gen;
    state.reading = team.id;
    split.loading(frameNode, true);
    readTeam(team, data, gen).finally(() => {
      if (state.reading === team.id) {
        state.reading = null;
      }
      if (gen === state.gen && state.data === data) {
        split.loading(frameNode, false);
        draw();
      }
    });
    return true;
  }

  // ---- Writing with no form nor question, a new link of an invitation: one call at a time, its refusal on the item, then the
  // lists again. A write with no answer (a deadline, a dropped call) reads them too: the API may have applied it.
  // about: the row the write is on ({ id, team, what: what did not happen when it is refused, maybe: the same with no
  // answer }). Its refusal goes to its item when that is the one chosen, else (from another row, or a phone's list) to the
  // kit's refused, which names it, never to somebody else's item (#3430). from: the control pressed; again(): the same
  // write, for its Try again.
  async function write(key, sent, about, { from, again, done }) {
    if (state.busy.has(key)) {
      return null;
    }
    state.busy.add(key);
    state.notice = null;
    draw();
    try {
      const found = await ask(sent, ACT_FOR);
      if (!found.ok) {
        const silent = !sure(found);
        if (silent) {
          await load();
        }
        tellRefused(found, about, from, again, silent);
        return null;
      }
      if (done) {
        done(found.body);
      }
      await load();
      return found.body;
    } finally {
      state.busy.delete(key);
      draw();
    }
  }

  function tellRefused(found, about, from, again, silent = false) {
    if (pick && pick.id === about.id) {
      state.notice = silent ? `${about.maybe}. ${whyUnsure(found, deps.lang(), messageOf(found, t()))}` : lastAdministratorOf(found, deps.lang()) || messageOf(found, t());
    } else {
      kit.refused(anchor(from), { what: silent ? about.maybe : about.what, why: silent ? whyUnsure(found, deps.lang(), whyOf(found, deps.lang())) : whyOf(found, deps.lang()), next: nextStep(found, about.team, again) });
    }
  }

  // Whether the lists on screen are what the API holds now: false while they are read, and after a read that failed.
  const listsRead = () => !state.live.reading && !state.live.failed;

  // The red of a write that was not done (outcome.js's answer): why, in the API's words, and what comes next, in the words of
  // next, a question's or a form's.
  const failureOf = (found, team, next) => {
    const words = t();
    if (!sure(found)) {
      return { known: false, why: whyUnsure(found, deps.lang(), found.late ? words.silent : words.lost), next: next.check };
    }
    const lead = words.askLead(team);
    const step = nextOf(found);
    return { signin: step === "signin", why: whyOf(found, deps.lang()), next: step === "ask" ? (next.ask ? next.ask(lead) : lead) : next[step] };
  };

  // The same of a try after an answer that never came, with the lists unread: it may have been done by the one before.
  const unsure = (found, team, next, check) => ({
    ...failureOf(found, team, next), known: false, check, ...(found.status === 401 ? {} : { why: t().unread, next: next.check }),
  });

  // The adds and the invitations whose answer never came, by team and person: { before, expires }, the
  // invitations listed before the first try and the expiration sent, which no list says as it was typed. Kept past the dialog,
  // so that none is sent again before the lists say whether it was made.
  const unanswered = new Map();

  // A write the kit's confirmation asks for, which stays while it runs and ends in the outcome that fills it (#4470, NDS AF5).
  // spec: the confirmation's; key: the write's in state.busy; sent: its request; ends: the outcome's titles; about: { id, team,
  // name }, the row it is on, its team's name and what waits for an approval; applied(): whether the lists, read again, show it
  // done, which turns an answer that never came, or "not found", into a green, or "held" when it waits for an approval. After an
  // answer that never came, nothing says that it was not done while the lists cannot be read. The lists are read again under the green, and the
  // focus lost to what they drew again goes to place()'s control or to the row next to it. Resolves true once done.
  async function asking(from, spec, { key, sent, ends, about, applied, place = null }) {
    if (state.busy.has(key)) {
      return false;
    }
    const ids = rowsNow().map((each) => each.id);
    let lost = false;
    let reading = null;
    let waits = null;
    const reads = async () => {
      await load();
      const done = listsRead() && applied();
      if (done === "held") {
        waits = { ok: true };
        return { held: true };
      }
      return done;
    };
    try {
      const ended = await kit.confirm(anchor(from), { cancel: t().cancel, ...spec, feedback: ends, send: async () => {
        state.busy.add(key);
        state.notice = null;
        const found = await ask(sent, ACT_FOR);
        if (found.code === "Held" || (found.ok && found.body && found.body.held)) {
          waits = found;
          return { held: true };
        }
        if (found.ok) {
          reading = load();
          return true;
        }
        // Read before it is told (#3516): the write may have been done, or its item be gone already.
        const again = lost;
        const done = (again || !sure(found) || found.status === 404) && await reads();
        if (done) {
          return done;
        }
        lost = again || !sure(found);
        if (again && !listsRead()) {
          return unsure(found, about.team, t().next, reads);
        }
        return { ...failureOf(found, about.team, t().next), check: lost ? reads : nextOf(found) === "change" ? () => load().then(() => null) : null };
      } });
      if (ended === "held") {
        if (waits.ok) {
          sayHeld(kit, anchor(from), { hold: waits.body && waits.body.held, name: about.name, waits: t().waits(about.name), lang: deps.lang(), undo: "member" });
        } else {
          kit.snack(anchor(from), messageOf(waits, t()));
        }
        await load();
      }
      await reading;
      return ended === true;
    } finally {
      if (state.busy.delete(key)) {
        draw();
      }
      focusLeft(about.id, ids, from, place);
    }
  }

  // The next step after a refusal (#3516, NDS M2; onboard.js's nextOf).
  const nextStep = (found, team, again) => {
    const words = t();
    const next = nextOf(found);
    if (next === "ask") {
      return words.askLead(team);
    }
    return next === "signin" && deps.again ? { label: words.signinAgain, run: () => deps.again() }
      : next === "change" ? { label: words.refreshList, run: () => load() } : { label: words.tryAgain, run: again };
  };

  const teamNamed = (id) => (allTeams().find((each) => each.id === id) || { name: id }).name;

  const anchor = (fallback) => (fallback && fallback.isConnected ? fallback : (deps.anchor && deps.anchor()) || section);

  // A write button busy until its call ends (#3397): key names the request, so the button drawn again stays busy. write
  // shows a refusal on the item itself; a call that throws counts as no answer (null), so the button simply comes back.
  const busyRun = (button, key, run) => kit.busy(button, run, { key }).catch(() => null);

  // A new link of an invitation: kept in this screen's memory only, shown once on its invitation.
  const keepLink = (answer) => {
    const link = linkOf(deps.base, answer && answer.token);
    const name = String((answer && answer.object && answer.object.metadata && answer.object.metadata.name) || "");
    if (!link || !name) {
      return "";
    }
    state.links.set(name, { link, qr: null, qrAsked: false, noAccess: noAccessOf(answer) });
    // The card is brought into view once drawn (#3383), whoever made the link.
    state.reveal = name;
    return name;
  };

  const invitationRow = (invitation, what, maybe) => ({ id: invitation.name, team: teamNamed(invitation.team), what: what(invitation.email || invitation.name), maybe: maybe(invitation.email || invitation.name) });
  // again: what a refusal's Try again runs, this write alone or the whole of what asked for it.
  async function resend(invitation, from, again = () => resend(invitation, from)) {
    let made = "";
    await write(`invitation:${invitation.name}`, resendRequest(invitation.name, token()), invitationRow(invitation, t().notResent, t().maybeResent), {
      from, again, done: (answer) => {
        made = keepLink(answer);
      },
    });
    if (made) {
      kit.snack(anchor(from), t().resent);
    }
    return made;
  }

  // Copy link (#3383): the link this screen holds, shared on a phone as the card does; with none (the token is answered
  // once and stored nowhere, spec 0007), a new one after a confirm, which stops the previous link.
  async function copyInvitation(invitation, from) {
    const words = t();
    const held = state.links.get(invitation.name);
    if (held) {
      await copyShown(held.link, invitation.name);
      return;
    }
    const key = `invitation-copylink:${invitation.name}`;
    if (state.busy.has(`invitation:${invitation.name}`) || kit.isBusy(key) || !await kit.confirm(anchor(from), { verb: inviteLink(words, false), name: invitation.name, what: shareable() ? words.shareNewWhat : words.copyNewWhat, icon: "refresh", tone: "primary", command: commandOf("resend", { invitation: invitation.name }) })) {
      return;
    }
    // Where the person is at the OK: the card is brought only there, never pulling them back from elsewhere.
    const at = JSON.stringify(state.route);
    const send = async () => {
      // Busy from the confirmation's OK (#3537): a second tap while the dialog leaves or the link is made sends nothing.
      const name = await busyRun(from, key, async () => {
        // The confirmation takes the focus with it when it leaves: the card is asked to take it after it is gone.
        const roots = [anchor(from).getRootNode(), doc];
        for (let waited = 0; roots.some((root) => root.querySelector && root.querySelector(".nk-dialog")) && waited < 20; waited += 1) {
          await new Promise((done) => setTimeout(done, 50));
        }
        return resend(invitation, from, send);
      });
      const made = name && state.links.get(name);
      if (!made) {
        return;
      }
      // On a phone the share after these awaits has no gesture left and the browser refuses it (#3537): the new link's
      // card is shown instead, in view and focused, and its own Share is a fresh gesture.
      if (shareable()) {
        if (!section.hidden && JSON.stringify(state.route) === at) {
          showCard(invitation.name);
        }
        return;
      }
      await copyShown(made.link, invitation.name);
    };
    await send();
  }

  // The link card of the invitation name in view and focused (#3383): from the list's row the chosen invitation is
  // another (or none), so this one is opened first.
  function showCard(name) {
    state.reveal = name;
    if (!pick || !pick.invitation || pick.invitation.name !== name) {
      go(hashOf({ team: state.route.team, tab: "invitations", item: name }));
    } else {
      draw();
    }
  }

  // On a phone with the Web Share API the link is shared, not copied: the labels say so (#3525).
  const shareable = () => !deps.wide() && Boolean(deps.nav) && typeof deps.nav.share === "function";
  const inviteLink = (words, held) => (shareable() ? (held ? words.shareInvite : words.shareNewInvite) : (held ? words.copyInvite : words.copyNewInvite));

  async function copyShown(link, name) {
    const words = t();
    const result = shareable() ? await shareOrCopy(deps.nav, link, words.links) : await copy(deps.nav, link);
    if (result === "copied") {
      state.copied = true;
      draw();
      setTimeout(() => {
        state.copied = false;
        draw();
      }, 2000);
    } else if (result === "failed") {
      // The browser refused after the awaits (no gesture left): the card's own button is a fresh gesture.
      showCard(name);
      kit.refused(anchor(null), { what: words.copyFailed, why: words.copyFailedWhy, next: { label: words.tryAgain, run: () => copyShown(link, name) } });
    }
  }

  const invitationListed = (name) => state.data.invitations.some((each) => each.metadata && each.metadata.name === name);
  function revoke(invitation, from) {
    const words = t();
    const name = invitation.email || invitation.name;
    return asking(from, { verb: words.verbs.revoke, name: invitation.name, what: words.revokeWhat, command: commandOf("revoke", { invitation: invitation.name }) }, {
      key: `invitation:${invitation.name}`, sent: revokeRequest(invitation.name, token()), ends: words.ends.revoke(name),
      about: { id: invitation.name, team: teamNamed(invitation.team), name },
      applied: () => !state.data.invitationsRefusal && !invitationListed(invitation.name),
    });
  }

  // A member's own menu on the item, drawn again by a read.
  const memberMenu = (member) => () => one.querySelector(`[data-member="${CSS.escape(member.name)}"] .teams-more`);

  function remove(team, member, from) {
    const words = t();
    return asking(from, { verb: words.verbs.remove, name: member.user, what: words.removeWhat(member.user, team.name), command: commandOf("remove", { user: member.user, team: team.id }) }, {
      key: `member:${member.name}`, sent: removeRequest(member.name, token()), ends: words.ends.remove(member.user, team.name),
      about: { id: member.user, team: team.name, name: member.user },
      applied: () => Boolean((membersRead(team) || {}).ok) && !membersOfTeam(team).some((each) => each.name === member.name),
      place: memberMenu(member),
    });
  }

  async function leave(team, from) {
    const words = t();
    const me = String((deps.me() || {}).user || "");
    const left = await asking(from, { verb: words.verbs.leave, name: team.name, what: words.leaveWhat(team.name), command: commandOf("leave", { team: team.id }) }, {
      key: `leave:${team.id}`, sent: leaveRequest(team.id, token()), ends: words.ends.leave(team.name), about: { id: me, team: team.name, name: team.name },
      // Out of it, the person may read neither the team nor its members any more.
      applied: () => !membersOfTeam(team).some((each) => each.user === me),
    });
    if (left && deps.reloadMe) {
      try {
        await deps.reloadMe();
      } catch {
        // The screen keeps what it read.
      }
    }
  }

  // Make lead and Remove as lead: asked first (#4470), since what a write ends in fills the dialog it was asked in.
  function lead(member, makeLead, from) {
    const words = t();
    const team = teamNamed(member.spec.team);
    return asking(from, {
      verb: makeLead ? words.makeLead : words.unlead, name: member.user, icon: "star", tone: "primary",
      title: (makeLead ? words.leadTitle : words.unleadTitle)(member.user, team), what: (makeLead ? words.leadWhat : words.unleadWhat)(member.user, team),
    }, {
      key: `member:${member.name}`, sent: leadRequest(member, makeLead, token()), ends: (makeLead ? words.ends.lead : words.ends.unlead)(member.user, team),
      about: { id: member.user, team, name: member.user },
      applied: () => {
        const now = membersOfTeam({ id: member.spec.team }).find((each) => each.name === member.name);
        return Boolean(now) && (makeLead && now.held && now.position === TECH_LEAD ? "held" : now.lead === makeLead);
      },
      place: memberMenu(member),
    });
  }

  // ---- The Add dialog (#3293): search a User and add them, or invite one by e-mail; the team fixed (an opened team) or
  // chosen among the teams shown the person may add to. It ends in the outcome that fills it (#4470, NDS AF5).
  function add(from, { team = null, user = "" } = {}) {
    const words = t();
    const choices = team ? [team] : addable();
    const f = { team: team || (choices.length === 1 ? choices[0] : null), pick: user, handle: "", query: "", inviting: false, users: null, search: true, busy: false, said: "", noAccess: null };
    const fixedUser = Boolean(user);
    return kit.modal(anchor(from), (box, done) => {
      box.className = "nk-sheet teams-add";
      box.setAttribute("role", "dialog");
      const headNode = h("header", "nk-sheet-head");
      const heading = h("h2", "nk-sheet-title");
      heading.id = `teams-add-${Date.now().toString(36)}`;
      box.setAttribute("aria-labelledby", heading.id);
      const shut = iconButton(null, "close");
      shut.dataset.act = "close";
      shut.setAttribute("aria-label", words.close);
      headNode.append(heading, shut);
      const content = h("div", "nk-sheet-body teams-form");
      // What the lists read again say of a write whose answer never came, and that an approval holds one.
      const refusal = h("p", "nk-notice");
      refusal.dataset.tone = "warning";
      refusal.setAttribute("role", "alert");
      // The team, when it is not fixed.
      const teamBox = h("div", "teams-field");
      const teamLabel = h("span", "nk-field-label", `${words.teamField} *`);
      const teamChips = h("div", "nk-chips");
      teamChips.setAttribute("role", "group");
      teamChips.setAttribute("aria-label", words.teamField);
      teamBox.append(teamLabel, teamChips);
      // Search.
      const searchField = kit.field(doc, { name: "user", label: words.user, required: true, placeholder: words.userHint, help: words.searchHelp });
      const search = searchField.querySelector("input");
      search.type = "search";
      search.autocomplete = "off";
      search.spellcheck = false;
      search.setAttribute("autocapitalize", "none");
      const searchHelp = searchField.querySelector(".nk-field-help") || h("span");
      const results = h("div", "teams-found");
      results.setAttribute("role", "list");
      results.setAttribute("aria-label", words.found);
      const miss = h("p", "muted teams-miss");
      // A handle, when the Users cannot be searched.
      const noSearch = h("p", "nk-notice", words.noSearch);
      noSearch.dataset.tone = "neutral";
      const handleField = kit.field(doc, { name: "handle", label: words.handle, required: true, placeholder: "ana", help: words.handleHint });
      const handle = handleField.querySelector("input");
      handle.autocomplete = "off";
      handle.spellcheck = false;
      handle.setAttribute("autocapitalize", "none");
      const handleHelp = handleField.querySelector(".nk-field-help") || h("span");
      const inviteLink = h("button", "nk-button", words.inviteByEmail);
      inviteLink.type = "button";
      inviteLink.dataset.variant = "text";
      inviteLink.dataset.act = "invite-mode";
      // The User picked.
      const picked = h("div", "nk-row teams-picked");
      const pickedIcon = h("span", "nk-row-icon");
      pickedIcon.append(deps.icon("me"));
      const pickedText = h("span", "nk-row-text");
      const pickedName = h("span", "nk-row-title");
      const pickedLine = h("span", "nk-row-line");
      pickedText.append(pickedName, pickedLine);
      const change = h("button", "nk-button", words.change);
      change.type = "button";
      change.dataset.variant = "text";
      const pickedEnd = h("span", "nk-row-end");
      pickedEnd.append(change);
      picked.append(pickedIcon, pickedText, pickedEnd);
      // The invitation.
      const emailField = kit.field(doc, { name: "email", label: words.email, required: true, placeholder: "name@example.com" });
      const email = emailField.querySelector("input");
      email.type = "email";
      email.autocomplete = "off";
      const emailHelp = emailField.querySelector(".nk-field-help") || h("span");
      const expiryBox = h("div", "teams-field");
      // The chips, Custom and its field are expiry.js's one component, with the invitation's list, words and reader (#3476).
      const expiryPicker = expiryChips(doc, {
        value: INVITE_DEFAULT,
        field: kit.field,
        chips: INVITE_CHIPS,
        read: inviteExpiry({ most: words.inviteMost, shape: words.shape }),
        words: { label: words.expiresIn, custom: words.custom, fieldLabel: words.customLabel, placeholder: "12h", hint: words.customHint },
      });
      expiryBox.append(h("span", "nk-field-label", words.expiresIn), expiryPicker.element);
      // The position, for both paths.
      const positionField = kit.field(doc, { name: "position", label: words.position, optional: words.optional, placeholder: TECH_LEAD, help: words.positionHint });
      const position = positionField.querySelector("input");
      position.autocomplete = "off";
      position.spellcheck = false;
      position.setAttribute("autocapitalize", "none");
      // The command of the current path, behind the terminal glyph (#3295): the modal opens over this form.
      const cliToggle = kit.commandButton(doc, () => command(), { words: words.cli });
      const cliBox = h("div", "teams-cli");
      cliBox.append(cliToggle);
      const accessBox = h("div", "teams-access");
      accessBox.setAttribute("aria-live", "polite");
      content.append(refusal, accessBox, teamBox, searchField, results, miss, noSearch, handleField, inviteLink, picked, emailField, positionField, expiryBox, cliBox);
      const foot = h("footer", "nk-sheet-actions");
      const backButton = h("button", "nk-button", words.back);
      backButton.type = "button";
      backButton.dataset.variant = "text";
      backButton.dataset.act = "back";
      const cancel = h("button", "nk-button", words.cancel);
      cancel.type = "button";
      cancel.dataset.variant = "text";
      cancel.dataset.act = "cancel";
      const ok = h("button", "nk-button");
      ok.type = "button";
      ok.dataset.variant = "filled";
      ok.dataset.act = "ok";
      foot.append(backButton, cancel, ok);
      box.append(headNode, content, foot);

      const teamId = () => (f.team ? f.team.id : "<team>");
      const taken = () => (f.team ? membersOfTeam(f.team).map((each) => each.user) : []);
      const found = () => (f.users ? foundUsers(f.users, f.query, taken()) : []);
      const user = () => addUserOf({ users: f.users, search: f.search, query: f.query, taken: taken(), pick: f.pick, handle: handle.value });
      const expiry = () => expiryPicker.read();
      const fields = () => ({ email: email.value, position: position.value, invitationExpires: expiry().cli || "" });
      const command = () => addCommandOf({ team: teamId(), inviting: f.inviting, users: f.users, search: f.search, query: f.query, taken: taken(), pick: f.pick, handle: handle.value, fields: fields(), position: position.value });
      // What the main button does now: add, invite-mode, invite, or nothing (disabled).
      const mainAct = () => addActOf({ inviting: f.inviting, team: Boolean(f.team), users: f.users, search: f.search, query: f.query, taken: taken(), pick: f.pick, handle: handle.value, inviteReady: emailOk(email.value) && !expiry().error });
      const sync = () => {
        const into = f.team ? f.team.name : words.aTeam;
        heading.textContent = f.inviting ? words.inviteTitle(into) : words.addTitle(into);
        refusal.textContent = f.said;
        refusal.hidden = !f.said;
        const warned = f.inviting && f.team && f.noAccess ? `${f.team.name}\n${f.noAccess.command}` : "";
        if (accessBox.dataset.said !== warned) {
          accessBox.dataset.said = warned;
          accessBox.replaceChildren(...(warned ? [noAccessNotice(f.team.name, f.noAccess, words)] : []));
        }
        accessBox.hidden = !warned;
        teamBox.hidden = Boolean(team) || choices.length < 2;
        teamChips.replaceChildren(...(choices.length ? choices.map((each) => {
          const chip = h("button", "nk-chip", each.name);
          chip.type = "button";
          chip.dataset.team = each.id;
          chip.setAttribute("aria-pressed", String(Boolean(f.team) && f.team.id === each.id));
          return chip;
        }) : [h("p", "muted", words.noTeamToAdd)]));
        const searching = !f.inviting && !f.pick && f.search;
        searchField.hidden = !searching;
        search.disabled = !f.users;
        searchHelp.textContent = !f.users ? words.reading : f.query.trim() ? (found().some((each) => !each.taken) ? words.pickHelp : "") : words.searchHelp;
        const list = searching ? found() : [];
        results.hidden = !list.length;
        results.replaceChildren(...list.map((each) => {
          const row = h("button", "nk-row teams-user");
          row.type = "button";
          row.setAttribute("role", "listitem");
          row.dataset.user = each.handle;
          // One in the team already: shown, disabled, never picked.
          row.disabled = each.taken || f.busy;
          if (each.taken) {
            row.dataset.taken = "";
          }
          const rowIcon = h("span", "nk-row-icon");
          rowIcon.append(deps.icon("me"));
          const text = h("span", "nk-row-text");
          text.append(h("span", "nk-row-title", each.handle), h("span", "nk-row-line", each.taken ? words.alreadyIn(f.team ? f.team.name : "") : each.email));
          const end = h("span", "nk-row-end");
          if (!each.taken) {
            end.append(deps.icon("add"));
          }
          row.append(rowIcon, text, end);
          return row;
        }));
        miss.hidden = !(searching && f.users && f.query.trim() && !list.length);
        miss.textContent = words.noUser(f.query.trim());
        const handled = !f.inviting && !f.pick && !f.search;
        noSearch.hidden = !handled;
        handleField.hidden = !handled;
        const badHandle = handled && handle.value.trim() && !handleOk(handle.value.trim());
        handleHelp.textContent = badHandle ? words.handleInvalid : words.handleHint;
        handleField.toggleAttribute("data-invalid", Boolean(badHandle));
        inviteLink.hidden = !handled;
        picked.hidden = f.inviting || !f.pick;
        pickedName.textContent = f.pick;
        const pickedUser = (f.users || []).find((each) => each.handle === f.pick);
        pickedLine.textContent = pickedUser ? pickedUser.email : "";
        change.hidden = fixedUser;
        emailField.hidden = !f.inviting;
        const badEmail = f.inviting && email.value.trim() && !emailOk(email.value);
        emailHelp.textContent = badEmail ? words.emailInvalid : words.emailHint(into);
        emailField.toggleAttribute("data-invalid", Boolean(badEmail));
        positionField.hidden = !(f.inviting || f.pick || !f.search);
        expiryBox.hidden = !f.inviting;
        backButton.hidden = !f.inviting;
        // While a call is in flight nothing changes what was sent: the fields, Change, Back, Cancel and the close wait.
        for (const node of [search, handle, email, position, change, backButton, cancel, shut, inviteLink, cliToggle, ...teamChips.querySelectorAll("button"), ...expiryPicker.element.querySelectorAll("button, input")]) {
          node.disabled = f.busy || (node === search && !f.users);
        }
        const act = mainAct();
        ok.textContent = f.inviting ? words.invite : act === "invite-mode" ? words.inviteByEmail : words.add;
        ok.disabled = !act || f.busy;
        ok.title = !act && !f.inviting && f.search && !f.pick ? words.pickHelp : "";
      };

      // Whether joining this team in this position gives any access, asked of the API while inviting (#3385): a warning
      // only, so an answer that is late, refused or about what is no longer chosen says nothing.
      let accessAsked = 0;
      const forgetAccess = () => {
        accessAsked += 1;
        f.noAccess = null;
      };
      const readAccess = async () => {
        forgetAccess();
        if (!f.inviting || !f.team) {
          return;
        }
        const asked = accessAsked;
        const answer = await ask(accessRequest(f.team.id, position.value, token()));
        if (asked === accessAsked && box.isConnected) {
          f.noAccess = answer.ok ? noAccessOf(answer.body) : null;
          sync();
        }
      };

      // Sends the add or the invitation, whose outcome fills the dialog: green onto the lists read again, red with what was typed
      // kept. After an answer that never came the lists say whether it was done, before the form is back and before an
      // invitation is sent again, which would make a second one.
      const send = async (act) => {
        const target = f.team;
        const inviting = act === "invite";
        // The User sent, named in the outcome: read before the call.
        const who = inviting ? email.value.trim() : user();
        const sent = inviting ? inviteRequest(target.id, fields(), token()) : memberRequest(target.id, who, position.value, token());
        const key = `${act} ${target.id} ${who.toLowerCase()}`;
        const lost = () => unanswered.has(key);
        const { before } = unanswered.get(key) || { before: new Set(state.data.invitations.map(idOf)) };
        const typed = { position: position.value.trim(), expires: inviting ? fields().invitationExpires : "" };
        const made = () => (inviting
          ? state.data.invitations.find((each) => !before.has(idOf(each)) && each.spec.team === target.id && String(each.spec.email || "").toLowerCase() === who.toLowerCase())
          : membersOfTeam(target).find((each) => each.user === who));
        const known = () => listsRead() && (inviting ? !state.data.invitationsRefusal : Boolean((membersRead(target) || {}).ok));
        let name = "";
        let hold = null;
        let reading = null;
        // The invitation opens under the green, on its own tab.
        const onto = async () => {
          await load();
          if (inviting) {
            go(hashOf({ team: state.route.team, tab: "invitations", item: name || null }));
          }
        };
        const landed = () => {
          const found = known() && made();
          if (!found) {
            return false;
          }
          const waits = inviting ? approvalOf(found) : found.held;
          // Made by the write before, with other values than the form's now: no green, and nothing is sent.
          const has = String((inviting ? found.spec : found).position || "").trim();
          if (has !== typed.position || (lost() && unanswered.get(key).expires !== typed.expires)) {
            return () => {
              f.said = [waits ? words.waits(who) : "", words.earlier[inviting ? "invite" : "add"](who, target.name, has)].filter(Boolean).join(" ");
              sync();
            };
          }
          if (inviting) {
            name = idOf(found);
            go(hashOf({ team: state.route.team, tab: "invitations", item: name }));
          }
          unanswered.delete(key);
          if (waits) {
            hold = {};
            return { held: true };
          }
          return true;
        };
        const check = async () => {
          await load();
          return landed() || (() => {
            f.said = known() ? (inviting ? words.notThere.invite(who) : words.notThere.add(who, target.name)) : words.unread;
            sync();
          });
        };
        const write = async () => {
          f.busy = true;
          f.said = "";
          sync();
          try {
            if (lost() && inviting) {
              await load();
              const done = landed();
              if (done) {
                return done;
              }
              if (!known()) {
                return { known: false, why: words.unread, next: words.nextForm.check, check };
              }
            }
            const answer = await ask(sent, ACT_FOR);
            if (answer.ok) {
              unanswered.delete(key);
              hold = answer.body.held;
              // Held with no Approval written, nobody can approve it: its link never works, so it is not shown (#4405).
              name = !inviting ? "" : hold && hold.written === false ? idOf(answer.body.object || {}) : keepLink(answer.body);
              reading = onto();
              return hold ? { held: true } : true;
            }
            if (answer.code === "Held") {
              return () => {
                f.said = messageOf(answer, t());
                sync();
              };
            }
            if (lost() && !inviting) {
              await load();
              const done = landed();
              if (done) {
                return done;
              }
              if (!known()) {
                return unsure(answer, target.name, words.nextForm, check);
              }
            }
            if (!sure(answer)) {
              unanswered.set(key, { before, expires: typed.expires });
            }
            return { ...failureOf(answer, target.name, words.nextForm), check: lost() ? check : null };
          } finally {
            f.busy = false;
            sync();
          }
        };
        const end = await kit.settle(box, done, ok, { send: write, feedback: (inviting ? words.ends.invite : words.ends.add)(who, target.name) });
        if (end === "held") {
          if (hold.written === false && inviting) {
            kit.refused(anchor(from), { what: words.notAskable(target.name), why: words.notAskableWhy, next: words.notAskableNext });
          } else {
            sayHeld(kit, anchor(from), { hold, name: who, waits: inviting ? words.invitedHeld(target.name) : words.waits(who), lang: deps.lang(), undo: inviting ? "invitation" : "member" });
          }
        }
        await reading;
        // The link's card takes the focus once nothing is over it.
        if (state.links.has(name) && (end === "landed" || end === "held")) {
          showCard(name);
        }
      };

      shut.addEventListener("click", () => done(false));
      cancel.addEventListener("click", () => done(false));
      backButton.addEventListener("click", () => {
        f.inviting = false;
        sync();
      });
      ok.addEventListener("click", () => {
        const act = mainAct();
        if (act === "invite-mode") {
          f.inviting = true;
          if (emailOk(f.query)) {
            email.value = f.query.trim();
          }
          readAccess();
          sync();
          email.focus();
        } else if (act) {
          send(act);
        }
      });
      inviteLink.addEventListener("click", () => {
        f.inviting = true;
        readAccess();
        sync();
        email.focus();
      });
      change.addEventListener("click", () => {
        f.pick = "";
        sync();
        search.focus();
      });
      teamChips.addEventListener("click", (event) => {
        const chip = event.target.closest("[data-team]");
        if (chip) {
          f.team = choices.find((each) => each.id === chip.dataset.team) || null;
          readAccess();
          sync();
        }
      });
      results.addEventListener("click", (event) => {
        const row = event.target.closest("[data-user]");
        if (row) {
          f.pick = row.dataset.user;
          sync();
          position.focus();
        }
      });
      // The component sends an input event on every change: the command and the button read it again.
      expiryPicker.element.addEventListener("input", sync);
      search.addEventListener("input", () => {
        f.query = search.value;
        sync();
      });
      // Before the field's own sync below: a position being typed takes the old warning away, and one typed asks again.
      position.addEventListener("input", forgetAccess);
      position.addEventListener("change", readAccess);
      for (const input of [handle, email, position]) {
        input.addEventListener("input", sync);
      }
      // The Users, read once per dialog: a refusal (only an administrator of the instance reads them today, #3381) or a
      // failure asks for a handle instead.
      if (!fixedUser) {
        ask(readRequest(USERS, token())).then((answer) => {
          if (answer.ok) {
            f.users = usersOf(answer.body);
          } else {
            f.search = false;
          }
          sync();
          if (box.open && (doc.activeElement === box || doc.activeElement === doc.body || doc.activeElement === search)) {
            (f.search ? search : handle).focus();
          }
        });
      }
      sync();
      return fixedUser ? position : search;
    });
  }

  // ---- Drawing.
  const rowButton = (id, kind, iconNode, name, meta, current, extra = null) => {
    const row = h("button", "nk-pane-row");
    row.type = "button";
    row.dataset.kind = kind;
    row.dataset.id = id;
    if (current) {
      row.setAttribute("aria-current", "true");
    }
    const rowTile = h("span", "nk-pane-row-tile");
    rowTile.append(iconNode);
    const nameNode = h("span", "nk-pane-row-name", name);
    if (extra) {
      nameNode.append(extra);
    }
    const metaNode = h("span", "nk-pane-row-meta", meta);
    metaNode.title = meta;
    row.append(rowTile, nameNode, metaNode);
    return row;
  };
  const glyph = (name) => deps.icon(name);
  const adminChip = (words) => {
    const chip = h("span", "teams-admin");
    chip.title = words.adminChipTitle(orgName());
    chip.append(deps.icon("shield"), h("span", "", words.adminChip(orgName())));
    return chip;
  };

  function drawList(words) {
    const tab = state.route.tab;
    const message = state.data.refusals.projects || state.data.refusals.teams || (tab === "invitations" && state.data.invitationsRefusal) || (tab === "access" && state.data.bindingsRefusal) || null;
    listNotice.textContent = message || "";
    listNotice.hidden = !message;
    filter.placeholder = words.filters[tab];
    filter.setAttribute("aria-label", words.filters[tab]);
    if (doc.activeElement !== filter) {
      filter.value = query();
    }
    chips.hidden = tab !== "teams";
    chips.setAttribute("aria-label", words.viewChips);
    const field = words.sortFields[state.ui.sort.key];
    sortChip.replaceChildren(h("span", "", words.sortChip(field)), deps.icon(state.ui.sort.dir === "asc" ? "arrow-upward" : "arrow-downward"));
    sortChip.setAttribute("aria-label", words.sortLabel(field, words.dirs[state.ui.sort.dir]));
    sortChip.title = sortChip.getAttribute("aria-label");
    groupChip.textContent = words.groupChip(state.ui.group === "none" ? "" : words.groupFields[state.ui.group]);
    groupChip.setAttribute("aria-pressed", String(state.ui.group !== "none"));
    note.textContent = tab === "access" ? words.bindNote : words.inviteMost;
    note.hidden = tab !== "invitations" && tab !== "access";
    if (!state.data.teams) {
      // The skeleton's rows: placeholder words, every box at its size.
      rows.replaceChildren(...["payments", "checkout", "platform"].map((name) => {
        const row = rowButton(name, "placeholder", glyph("groups"), name, words.memberCount(3), false);
        row.setAttribute("aria-hidden", "true");
        row.inert = true;
        return row;
      }));
      return;
    }
    const chosen = pick ? pick.id : null;
    const typed = query().trim();
    const nodes = [];
    if (tab === "teams") {
      const groups = teamRows(shownTeams(), { query: typed, sort: state.ui.sort, group: state.ui.group, facts: factsOf, noLead: words.noLead });
      for (const group of groups) {
        if (group.label !== null) {
          nodes.push(h("h3", "nk-group-title", `${group.label} · ${group.teams.length}`));
        }
        for (const team of group.teams) {
          const known = factsOf(team);
          const meta = [known.lead ? words.leadOf(known.lead) : words.noLead, words.memberCount(known.members), words.teamOf(known.project)].join(" · ");
          const row = rowButton(team.id, "team", glyph("groups"), team.name, meta, team.id === chosen, known.admin ? adminChip(words) : null);
          // Edit and Delete, as the team's item offers them (#3430, #3697).
          const acts = [
            ...(mayEdit(team) ? [{ id: "edit", label: words.edit, icon: "edit" }] : []),
            ...(mayDelete(team) ? [{ id: "delete", label: deleteWordsOf(words).remove, icon: "delete", danger: true }] : []),
          ];
          nodes.push(swipeRow(doc, row, acts, (id, from, back) => (id === "delete" ? deleteTeam : editTeam)(team, back)));
        }
      }
    } else {
      const user = String((deps.me() || {}).user || "");
      for (const row of rowsNow()) {
        if (row.person) {
          const teamWords = row.person.teams.map((entry) => `${entry.team.name}${entry.member.lead ? ` (${words.lead.toLowerCase()})` : ""}`).join(", ");
          const tileNode = h("span", "", lettersOf(row.person.user));
          const made = rowButton(row.id, "person", tileNode, row.person.user, [...(row.person.user === user ? [words.you] : []), teamWords].join(" · "), row.id === chosen);
          // In an opened team the row acts on the person's place in it (#3430); over several teams it names no one team.
          const entry = state.route.team ? row.person.teams[0] : null;
          const box = swipeRow(doc, made, entry ? memberEntries(entry, words).flat() : [], (id, from, back) => memberAct(id, entry, back));
          for (const button of entry ? box.querySelectorAll(".nk-swipe-act") : []) {
            memberBusy(entry, button);
          }
          nodes.push(box);
        } else if (row.invitation) {
          const each = row.invitation;
          const team = teamById(each.team);
          const shown = invitationRowOf(each, team ? team.name : each.team, inviteWhen(each, words), words);
          const made = rowButton(row.id, "invitation", glyph("history"), shown.title, shown.line, row.id === chosen);
          made.dataset.state = each.state;
          made.querySelector(".nk-pane-row-meta").before(...inviteChips(doc, each, words));
          // A held one takes no new link (#4405): only the one this screen still holds may be copied, unless it is dead (#4418).
          const dead = isDead(each);
          const acts = team && manages(team) ? [
            { id: "details", label: words.details, icon: "list" },
            ...(!dead && (!each.approval || state.links.has(each.name)) ? [{ id: "copylink", label: inviteLink(words, state.links.has(each.name)), icon: shareable() ? "share" : "copy" }] : []),
            ...(dead || each.approval ? [] : [{ id: "resend", label: words.resend, icon: "refresh" }]),
            { id: "revoke", label: words.revoke, icon: "delete", danger: true },
          ] : [];
          nodes.push(swipeRow(doc, made, acts, (id, from) => {
            if (id === "details") {
              go(hashOf({ team: state.route.team, tab: "invitations", item: each.name }));
            } else if (id === "copylink") {
              copyInvitation(each, from);
            } else if (id !== "resend" || !kit.isBusy(`invitation-copylink:${each.name}`)) {
              (id === "resend" ? resend : revoke)(each, from);
            }
          }));
        } else {
          const each = row.binding;
          const team = teamById(each.team);
          const acts = mayUnbind(each) ? [{ id: "delete", label: bindWords(deps.lang()).removeAccess, icon: "delete", danger: true }] : [];
          const shown = bindingRowOf(each, team ? team.name : each.team, nodePathOf(each.owner, tree(), orgName()), words);
          nodes.push(swipeRow(doc, rowButton(row.id, "binding", glyph("shield"), shown.title, shown.line, row.id === chosen), acts, (id, from, back) => unbind(each, back)));
        }
      }
    }
    if (!nodes.length) {
      const joined = tab === "teams" ? joinedHere() : null;
      nodes.push(h("p", "nk-pane-none", typed ? words.noMatch(typed) : joined ? joined.line : noneOf(tab, { team: state.route.team && opened() ? opened().name : null, scope: scopeWords() }, words)));
    }
    rows.replaceChildren(...nodes);
    swipeList(rows).hint(viewKey());
  }

  const fact = (label, value) => {
    const box = h("div");
    const dd = h("dd");
    if (typeof value === "string") {
      dd.textContent = value;
    } else {
      dd.append(value);
    }
    box.append(h("dt", "", label), dd);
    return box;
  };
  // A real link to the Organization's Admin access tab (#3414): its back arrow returns here (#3513), as the browser's does.
  const adminLink = (words) => {
    const link = h("a", "teams-link", words.adminAccess);
    link.href = orgHashOf({ org: state.org, tab: "admins" });
    deps.trail.link(link, here);
    return link;
  };
  const linkButton = (text, data) => {
    const button = h("button", "teams-link", text);
    button.type = "button";
    Object.assign(button.dataset, data);
    return button;
  };
  const menuButton = (label, entries, run) => {
    const button = h("button", "nk-icon-action teams-more");
    button.type = "button";
    button.setAttribute("aria-label", label);
    button.title = label;
    button.setAttribute("aria-haspopup", "menu");
    button.append(deps.icon("more"));
    button.addEventListener("click", async () => {
      const picked = await kit.menu(button, entries);
      if (picked) {
        run(picked, button);
      }
    });
    return button;
  };
  // What a person's place in a team offers ({ team, member }), in the item's menu and on their row (#3430): Make lead or
  // Remove as lead, then Remove or Leave, in the menu's groups; memberAct runs one, memberBusy draws a button busy with it.
  const memberEntries = ({ team, member }, words) => {
    const allowed = memberActions({ manage: manages(team), member, user: String((deps.me() || {}).user || "") });
    return [
      allowed.filter((id) => id === "lead" || id === "unlead").map((id) => ({ id, label: id === "lead" ? words.makeLead : words.unlead, icon: "star" })),
      allowed.filter((id) => id === "remove" || id === "leave").map((id) => ({ id, label: id === "leave" ? words.leave : words.removeFromTeam, icon: id === "leave" ? "logout" : "delete", danger: true })),
    ];
  };
  const memberAct = (id, { team, member }, from) => {
    if (id === "lead" || id === "unlead") {
      lead(member, id === "lead", from);
    } else if (id === "leave") {
      leave(team, from);
    } else {
      remove(team, member, from);
    }
  };
  const memberBusy = ({ team, member }, button) => {
    button.disabled = state.busy.has(`member:${member.name}`) || state.busy.has(`leave:${team.id}`);
    kit.isBusy(`member:${member.name}`, button);
    kit.isBusy(`leave:${team.id}`, button);
  };
  const card = (titleText, ...children) => {
    const node = h("section", "nk-card");
    node.append(h("h3", "nk-card-title", titleText), ...children);
    return node;
  };
  const listRow = (iconNode, titleNode, lineText, end) => {
    const item = h("li");
    const row = h("div", "nk-row");
    const rowIcon = h("span", "nk-row-icon");
    rowIcon.append(iconNode);
    const text = h("div", "nk-row-text");
    const titleBox = h("div", "nk-row-title");
    titleBox.append(titleNode);
    text.append(titleBox, h("div", "nk-row-line", lineText));
    const rowEnd = h("div", "nk-row-end");
    rowEnd.append(...end);
    row.append(rowIcon, text, rowEnd);
    item.append(row);
    return { item, row };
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
  // The invitation's team gives no access yet (#3385): why, and the command that gives it a role.
  const noAccessNotice = (team, { command }, words) => {
    const node = noticeOf("", "warning");
    node.dataset.role = "no-access";
    const text = h("span", "teams-no-access", words.noAccess(team));
    if (command) {
      text.append(h("code", "teams-link-text", command));
    }
    node.append(text);
    return node;
  };
  const noticeOf = (text, tone = "error") => {
    const node = h("p", "nk-notice teams-notice", text);
    node.dataset.tone = tone;
    if (tone === "error") {
      node.setAttribute("role", "alert");
    } else if (tone === "warning") {
      node.setAttribute("role", "note");
      node.prepend(glyph("attention"));
    }
    return node;
  };

  function teamItem(team, words) {
    const known = factsOf(team);
    tile.replaceChildren(glyph("groups"));
    itemName.textContent = team.name;
    itemTags.replaceChildren(...(known.admin ? [adminChip(words)] : []));
    line.textContent = words.teamOf(known.project);
    const open = filled(words.open, "open", "arrow-forward");
    open.dataset.team = team.id;
    open.title = words.openTitle(team.name);
    facts.replaceChildren(
      fact(words.lead, known.lead ? linkButton(known.lead, { person: known.lead }) : words.noLead),
      fact(words.members, String(known.members)),
      fact(...ownerFactOf(team, tree(), orgName(), words)),
    );
    const parts = [];
    const read = membersRead(team);
    if (read && !read.ok) {
      parts.push(noticeOf(read.message));
    }
    if (known.admin) {
      const admin = h("p", "teams-admin-line");
      admin.append(deps.icon("shield"), h("span", "", `${words.adminLine(orgName())} `), adminLink(words));
      parts.push(admin);
    }
    const acts = mayEdit(team) ? [outlined(words.edit, "edit", "edit")] : [];
    if (mayDelete(team)) {
      const remove = outlined(deleteWordsOf(words).remove, "delete", "delete");
      remove.dataset.tone = "error";
      acts.push(remove);
    }
    one.dataset.canEdit = knownRight("update", team);
    one.dataset.canDelete = knownRight("delete", team);
    header.act({ item: team.id, primary: [open], secondary: acts, command: kit.commandButton(doc, commandOf("team", { team: team.id }), { compact: true, words: words.cli }) });
    main.replaceChildren(...parts);
  }

  function personItem(person, words) {
    const user = String((deps.me() || {}).user || "");
    tile.replaceChildren(lettersOf(person.user));
    itemName.textContent = person.user;
    itemTags.replaceChildren();
    line.textContent = person.user === user ? words.you : words.teamCount(person.teams.length);
    const can = !state.route.team && addable().length > 0;
    header.act({ secondary: can ? [outlined(words.add, "add-person", "person-add")] : [] });
    const leading = person.teams.filter((entry) => entry.member.lead).map((entry) => entry.team.name);
    facts.replaceChildren(fact(words.personTeams, String(person.teams.length)), fact(words.leads, leading.length ? leading.join(", ") : words.noneWord));
    const listed = h("ul", "nk-list");
    for (const entry of person.teams) {
      const { team, member } = entry;
      const entries = memberEntries(entry, words);
      const end = [];
      if (member.expired) {
        end.push(stateChip(doc, "expired", words.expired));
      }
      if (entries.flat().length) {
        const button = menuButton(words.more(`${member.user} · ${team.name}`), entries, (id, from) => memberAct(id, entry, from));
        memberBusy(entry, button);
        end.push(button);
      }
      const name = state.route.team ? h("span", "", team.name) : linkButton(team.name, { team: team.id });
      const role = member.lead ? words.leadPosition : member.position || words.member;
      const { item, row } = listRow(glyph("groups"), name, `${role} · ${words.teamOf(pathOfTeam(team))}`, end);
      row.dataset.member = member.name;
      listed.append(item);
    }
    const grants = person.teams.flatMap(({ team, member }) => bindingsOf(state.data.bindings, team)
      .filter((each) => !each.position || each.position === member.position)
      .map((each) => ({ ...each, through: team.name })));
    const gives = h("ul", "nk-list");
    for (const each of grants) {
      const { item } = listRow(glyph("shield"), h("span", "", each.role), `${nodePathOf(each.owner, tree(), orgName())} · ${words.through(each.through, each.position)}`, []);
      gives.append(item);
    }
    main.replaceChildren(
      card(`${words.personTeams} · ${person.teams.length}`, listed),
      card(`${words.givesTitle(person.user)} · ${grants.length}`, gives, h("p", "muted teams-rule", words.givesRule)),
    );
  }

  const drawLink = (invitation, words) => {
    const made = state.links.get(invitation.name);
    if (!made) {
      return null;
    }
    const node = h("section", "nk-card teams-links");
    node.tabIndex = -1;
    node.dataset.role = "link-card";
    node.dataset.invitation = invitation.name;
    node.append(h("h3", "nk-card-title", words.links), noticeOf(words.linksLead, "warning"));
    if (made.noAccess) {
      node.append(noAccessNotice((teamById(invitation.team) || { name: invitation.team }).name, made.noAccess, words));
    }
    const isWide = deps.wide();
    const row = h("div", "teams-link-row");
    const button = outlined(state.copied ? words.copied : shareable() ? words.share : words.copyLink, shareable() ? "share" : "copy");
    button.addEventListener("click", async () => {
      await copyShown(made.link, invitation.name);
    });
    const dismiss = outlined(words.dismiss, "dismiss");
    dismiss.addEventListener("click", () => {
      state.links.delete(invitation.name);
      state.reveal = null;
      draw();
    });
    row.append(h("code", "teams-link-text", made.link), button, dismiss);
    if (isWide && !made.qr && !made.qrAsked && deps.qr) {
      made.qrAsked = true;
      Promise.resolve().then(() => deps.qr(made.link)).then((image) => {
        made.qr = image || null;
      }, () => {
        made.qr = null;
      }).then(() => made.qr && draw());
    }
    if (isWide && made.qr) {
      const image = h("img", "teams-qr");
      image.src = made.qr;
      image.alt = words.qr;
      image.width = 160;
      image.height = 160;
      row.append(image);
    }
    node.append(row);
    return node;
  };

  // Why nobody stands behind a pending invitation's link any more, and what comes next (#4418).
  const stoppedNotice = (invitation, words) => {
    const user = invitation.stopped.startsWith("renewer") ? invitation.renewedBy : invitation.createdBy;
    const node = noticeOf(words.stopGone[invitation.stopped] || words.stopDisabled(user), "warning");
    node.dataset.role = "stopped";
    return node;
  };

  // Why a held invitation's link lets no one in (#4405), and how its request ended (#4418), with a link to its Approval
  // once the API says the person may read it: asked when the invitation is chosen, and no link on any other answer.
  const heldNotice = (invitation, words) => {
    const name = invitation.approval;
    if (!state.approvals.has(name)) {
      state.approvals.set(name, null);
      ask(approvalRequest(name, token())).then((found) => {
        state.approvals.set(name, found.ok);
        if (found.ok && !section.hidden) {
          redraw();
        }
      });
    }
    const node = noticeOf("", "warning");
    node.dataset.role = "held";
    const ended = endOf(invitation);
    const text = h("span", "", ended ? words.endedNote[ended] : invitation.state === "expired" ? words.heldExpiredNote : words.heldNote);
    if (state.approvals.get(name)) {
      const link = h("a", "teams-link", words.openRequest);
      link.href = `#/authorization/approvals/${encodeURIComponent(name)}`;
      deps.trail.link(link, here);
      text.append(" ", link);
    }
    node.append(text);
    return node;
  };

  function invitationItem(invitation, words) {
    const team = teamById(invitation.team) || { id: invitation.team, name: invitation.team };
    tile.replaceChildren(glyph("history"));
    itemName.textContent = invitation.email || invitation.name;
    // A pending invitation has no chip (the approved mockup, #3515): its line says when it expires.
    itemTags.replaceChildren(...inviteChips(doc, invitation, words));
    // Its line as the mockup's chosen invitation: the row's (#3515).
    line.textContent = invitationRowOf(invitation, team.name, inviteWhen(invitation, words), words).line;
    const can = manages(team);
    const busy = state.busy.has(`invitation:${invitation.name}`);
    const held = state.links.has(invitation.name);
    const waits = Boolean(invitation.approval);
    const dead = isDead(invitation);
    const buttons = can ? [
      ...(waits || dead ? [] : [outlined(words.resend, "resend", "send")]),
      ...(!dead && (!waits || held) ? [outlined(inviteLink(words, held), "copylink", "link")] : []),
      outlined(words.revoke, "revoke", "block"),
    ] : [];
    for (const button of buttons) {
      // Revoking cannot be undone: the bar draws it in the error colour (#3800).
      button.toggleAttribute("data-danger", button.dataset.role === "revoke");
      button.disabled = busy;
      kit.isBusy(`invitation-${button.dataset.role}:${invitation.name}`, button);
    }
    header.act({ item: invitation.name, secondary: buttons, command: kit.commandButton(doc, commandOf("invitation", { invitation: invitation.name }), { compact: true, words: words.cli }) });
    facts.replaceChildren(
      ...(invitation.email ? [fact(words.email, invitation.email), fact(words.invitationWord, invitation.name)] : []),
      fact(words.teamWord, state.route.team ? team.name : linkButton(team.name, { team: team.id })),
      fact(words.expiresWord, invitation.expiresAt ? day(invitation.expiresAt) : "—"),
      fact(words.position, invitation.position || words.member),
      fact(words.createdByWord, invitation.createdBy || "—"),
      fact(words.createdAtWord, invitation.createdAt ? day(invitation.createdAt) : "—"),
    );
    const linkCard = dead ? null : drawLink(invitation, words);
    const newLink = can && !linkCard && !waits && !dead;
    main.replaceChildren(
      ...(waits ? [heldNotice(invitation, words)] : []),
      // A request that ended is what matters: enabling the User would not help.
      ...(invitation.stopped && !endOf(invitation) ? [stoppedNotice(invitation, words)] : []),
      ...(linkCard ? [linkCard] : []),
      ...(newLink ? [noticeOf(shareable() ? words.shareNewNote : words.copyNewNote, "warning")] : []),
      noticeOf(waits || dead ? words.inviteMost : words.inviteNote, "neutral"),
    );
  }

  function bindingItem(binding, words) {
    const team = teamById(binding.team) || { id: binding.team, name: binding.team };
    const where = nodePathOf(binding.owner, tree(), orgName());
    tile.replaceChildren(glyph("shield"));
    const shown = bindingRowOf(binding, team.name, where, words);
    itemName.textContent = shown.title;
    itemTags.replaceChildren();
    line.textContent = shown.line;
    const remove = h("button", "nk-button", bindWords(deps.lang()).removeAccess);
    remove.type = "button";
    Object.assign(remove.dataset, { role: "unbind", icon: "delete", danger: "" });
    header.act({ item: binding.name, secondary: mayUnbind(binding) ? [remove] : [], command: kit.commandButton(doc, commandOf("binding", { name: binding.name }), { compact: true, words: words.cli }) });
    facts.replaceChildren(
      fact(words.role, binding.role),
      fact(words.teamWord, state.route.team ? team.name : linkButton(team.name, { team: team.id })),
      fact(words.node, where),
      fact(words.position, binding.position ? words.onlyPosition(binding.position) : words.everyMember),
    );
    const allows = roleWords(words, binding.role);
    main.replaceChildren(...(allows ? [card(words.allows, h("p", "", allows))] : []));
  }

  const NOTHING_ICON = { teams: "groups", members: "me", invitations: "history", access: "shield" };

  function drawItem(words) {
    list.setAttribute("aria-label", words.list);
    one.setAttribute("aria-label", words.item);
    const tab = state.route.tab;
    header.say({ close: words.close, back: words.returns[tab] });
    nothing.hidden = Boolean(pick);
    itemHead.hidden = !pick;
    body.hidden = !pick;
    if (!pick) {
      nothingIcon.replaceChildren(glyph(NOTHING_ICON[tab]));
      nothingTitle.textContent = state.route.team && opened() ? opened().name : scopeWords();
      nothingLine.textContent = words.nothing[tab];
      return;
    }
    const notice = state.notice ? [noticeOf(state.notice)] : [];
    if (pick.team) {
      teamItem(pick.team, words);
    } else if (pick.person) {
      personItem(pick.person, words);
    } else if (pick.invitation) {
      invitationItem(pick.invitation, words);
    } else {
      bindingItem(pick.binding, words);
    }
    main.prepend(...notice);
  }

  // After Invite, Resend, a new link made on a phone (#3537) and a copy the browser refused, the link's card is in view
  // and focused (#3383): looked up live once drawn, and asked for once, so a later draw (Copy on the card) never moves the
  // focus again.
  function reveal() {
    if (!state.reveal && !state.hold) {
      return;
    }
    requestAnimationFrame(() => {
      const card = main.querySelector('[data-role="link-card"]');
      if (!card) {
        state.hold = null;
        return;
      }
      if (state.hold && card.dataset.invitation !== state.hold) {
        state.hold = null;
      }
      if (card.dataset.invitation === state.reveal) {
        state.reveal = null;
        state.hold = null;
        // Scroll only when the card is not whole in its pane: a card already in view stays where it is (#3526).
        const pane = card.closest(".nk-pane-item") || card.ownerDocument.documentElement;
        const at = card.getBoundingClientRect();
        const room = pane.getBoundingClientRect();
        if (at.top < room.top || at.bottom > room.bottom) {
          card.scrollIntoView({ block: "center" });
        }
        card.focus({ preventScroll: true });
      } else if (card.dataset.invitation === state.hold) {
        state.hold = null;
        card.focus({ preventScroll: true });
      }
    });
  }

  function draw() {
    const words = t();
    // A card that holds the focus keeps it through the redraw that replaces it.
    const held = main.querySelector('[data-role="link-card"]');
    if (held && held.getRootNode().activeElement === held) {
      state.hold = held.dataset.invitation;
    }
    pick = choose();
    // data-manage-chosen says whether the chosen team's Add member is known (yes or no; "" while asked), for a test (#3509).
    const chosen = chosenTeam();
    section.dataset.manageChosen = chosen && state.data.manage.has(chosen.id) ? (manages(chosen) ? "yes" : "no") : "";
    frameNode.dataset.tab = state.route.tab;
    frame.set({ chosen: Boolean(pick) });
    drawList(words);
    drawItem(words);
    fold.set(!frame.two());
    reveal();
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
    // One try once the lists are read: a team not in the list (filtered out, or gone) leaves nothing pending for later.
    if (state.focusOpen && state.loaded && !state.route.team) {
      const target = one.querySelector(`[data-role="open"][data-team="${CSS.escape(state.focusOpen)}"]`);
      state.focusOpen = null;
      if (target) {
        target.focus({ preventScroll: true });
      }
    }
  }

  // ---- Events.
  rows.addEventListener("click", (event) => {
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
    state.notice = null;
    split.settle(one);
    go(hashOf({ tab: state.route.tab, team: state.route.team, item: row.dataset.id }));
  });
  filter.addEventListener("input", () => {
    state.ui.query.set(viewKey(), filter.value);
    draw();
  });
  sortChip.addEventListener("click", async () => {
    const words = t();
    const was = state.ui.sort;
    const picked = await kit.menu(sortChip, sortMenu(TEAM_SORTS, was, { fields: words.sortFields, dirNames: words.dirNames }));
    if (!picked) {
      return;
    }
    state.ui.sort = nextSort(was, picked);
    kept.set(KEPT.sort, `${state.ui.sort.key}:${state.ui.sort.dir}`);
    draw();
  });
  groupChip.addEventListener("click", async () => {
    const words = t();
    const picked = await kit.menu(groupChip, groupMenu(TEAM_GROUPS, state.ui.group, words.groupFields));
    if (picked) {
      state.ui.group = picked;
      kept.set(KEPT.group, picked === "none" ? null : picked);
      draw();
    }
  });
  // New team (#3417, deps.teamForm: team-form.js with the bar's context): once made, the lists read again under the green
  // (#4470) and the new team is chosen on the Teams tab; told says what is still missing.
  async function newTeam(from) {
    if (state.busy.has("team")) {
      return;
    }
    state.busy.add("team");
    let reading = null;
    const onto = async (made) => {
      await load();
      if (made && made.team.id && allTeams().some((each) => each.id === made.team.id)) {
        state.closed.delete(viewKey());
        go(hashOf({ tab: "teams", item: made.team.id }));
      }
    };
    try {
      const made = await deps.teamForm.newTeam(anchor(from), { done: (team) => {
        reading = onto(team);
        return reading;
      } });
      await reading;
      if (made) {
        deps.teamForm.told(anchor(from), made);
      }
    } finally {
      state.busy.delete("team");
    }
  }
  // Edit team (owner, 2026-12-19): read-only Name and Owner, Access as the Access tab shows it, Save its description. The
  // lists are read again under the green (#4461), so it goes onto the saved team; its Edit, drawn again, takes the focus. A
  // team whose save had no answer (doubted) is read again before it is edited.
  const doubted = new Set();
  async function editTeam(team, from) {
    if (state.busy.has("team")) {
      return;
    }
    const words = t();
    const item = (state.data.teams || []).find((each) => idOf(each) === team.id);
    const access = bindingsOf(state.data.bindings, team).map((binding) => [binding.role, nodePathOf(binding.owner, tree(), orgName()), ...(binding.position ? [words.onlyPosition(binding.position)] : [])].join(" · "));
    const ids = rowsNow().map((each) => each.id);
    state.busy.add("team");
    const ended = await deps.teamForm.editTeam(anchor(from), {
      team: { ...team, description: String((item && item.spec && item.spec.description) || "") },
      path: pathOfTeam(team),
      access,
      link: hashOf({ team: team.id, tab: "access" }),
      doubt: doubted.has(team.id),
      done: () => (section.hidden ? null : load()),
    }).finally(() => state.busy.delete("team"));
    doubted.delete(team.id);
    if (ended.doubt) {
      doubted.add(team.id);
    }
    focusLeft(team.id, ids, from);
    // The browser's back, pressed while it saved, may have left Teams: the page's heading, never the body.
    if (doc.activeElement === doc.body) {
      const title = [...doc.querySelectorAll("h1")].find((each) => each.getClientRects().length);
      if (title) {
        title.tabIndex = -1;
        title.focus({ preventScroll: true });
      }
    }
  }
  // Delete team (#3697), on its row and on the chosen team: the dialog asks the API what stops with it, or what holds it,
  // and takes its name. Then the team leaves the list, its item closes, the next row takes the focus, and all is read again.
  async function deleteTeam(team, from) {
    if (state.removing) {
      return;
    }
    state.removing = true;
    const words = t();
    const said = deleteWordsOf(words);
    const view = doc.defaultView;
    const before = { ids: rowsNow().map((each) => each.id), at: view.location.hash, chosen: Boolean(pick) && pick.id === team.id, org: state.org };
    const accessOf = (name) => {
      const binding = bindingsOf(state.data.bindings, team).find((each) => each.name === name);
      return binding ? { role: binding.role, where: nodePathOf(binding.owner, tree(), orgName()) } : null;
    };
    let gone = null;
    // A 403 says the right held here is old.
    const sent = (dryRun, wait) => ask(teamDeleteRequest(team.id, token(), dryRun), wait).then((found) => {
      gone = found.ok && !dryRun ? found.body : gone;
      if (found.status === 403) {
        state.data.rights.delete(rightKey("delete", team));
        redraw();
      }
      return found;
    });
    const command = commandOf("delete", { team: team.id });
    let answer = null;
    let reread = null;
    let taken = false;
    // Off the list as soon as the API answered, under the green (#4470).
    const landed = () => {
      if (taken || state.org !== before.org) {
        return;
      }
      taken = true;
      state.data.teams = (state.data.teams || []).filter((each) => idOf(each) !== team.id);
      if (!section.hidden) {
        if (before.chosen && view.location.hash === before.at) {
          state.route = { tab: "teams", item: null, team: null };
          state.notice = null;
          view.history.replaceState(view.history.state, "", hashOf({}));
        }
        draw();
      }
    };
    try {
      answer = await deleteDialog(anchor(from), { doc, kit, lang: deps.lang(), icon: deps.icon }, {
        id: team.id, name: team.name, shown: team.name, command, heldCommand: `${command} --dry-run`, cli: words.cli, words: said,
        feedback: (already) => ({ ...said.ends(team.name), ...(already ? { saved: said.before(team.name) } : {}) }), landed,
        read: (found) => deletionOf(found, team, accessOf, words), check: () => sent(true, CHECK_FOR), send: () => sent(false, ACT_FOR),
        unsure: () => {
          reread = load();
        },
      });
      await reread;
    } finally {
      state.removing = false;
    }
    if (answer && answer.tab) {
      state.notice = null;
      state.focusBack = true;
      deps.trail.open(hashOf({ team: team.id, tab: answer.tab }), here());
      return;
    }
    if (!answer) {
      focusLeft(team.id, before.ids, from);
      return;
    }
    landed();
    if (state.org === before.org) {
      focusLeft(team.id, before.ids);
    }
    // The green said it (said). What is left to say: the invitations still there, or a team gone before anything was pressed.
    const left = gone && Array.isArray(gone.invitationsLeft) && gone.invitationsLeft.length > 0;
    if (left || !answer.said) {
      kit.snack(anchor(null), answer.deleted ? deletedLine(gone, team.name, words) : said.already(team.name));
    }
    if (state.org === before.org) {
      await load();
    }
    if (deps.reloadMe) {
      // The person's teams and the bar's context follow; what it draws again never takes the focus from the list.
      await deps.reloadMe().catch(() => {});
      focusLeft(team.id, before.ids);
    }
  }
  // The focus lost to what was drawn again under a dialog: the control drawn in its place, else the team's row, else the
  // next one, else the filter. Focus somewhere else stays there. place(): the control drawn again when it has no role.
  function focusLeft(id, ids, from = null, place = null) {
    const now = doc.activeElement;
    if (section.hidden || (from && from.isConnected && from.getClientRects().length) || (now && now !== doc.body && now.isConnected)) {
      return;
    }
    const rowOf = (each) => each && rows.querySelector(`.nk-pane-row[data-id="${CSS.escape(each)}"]`);
    const role = from && from.dataset.role;
    const places = [place && place(), role && one.querySelector(`[data-role="${CSS.escape(role)}"]`), rowOf(id), rowOf(nextRow(ids, id, rowsNow().map((each) => each.id))), ...one.querySelectorAll(".nk-item-bar button"), filter];
    const next = places.find((node) => node && node.getClientRects().length);
    if (next) {
      next.focus({ preventScroll: true });
    }
  }
  // Remove access (#3418): the Roles screen's own dialog, with the place said as the Binding holds it.
  async function unbind(binding, from) {
    const raw = rawBinding(binding);
    if (state.removing || !raw) {
      return;
    }
    state.removing = true;
    const view = doc.defaultView;
    const org = state.org;
    const before = { ids: rowsNow().map((each) => each.id), at: view.location.hash, chosen: Boolean(pick) && pick.id === binding.name, route: state.route };
    // The bar's Organization is the only one whose nodes were read here: tree has its Projects by their parents.
    const nodes = tree().map((each) => ({ metadata: { name: each.id }, spec: { name: each.name, parent: tree().some((other) => other.id === each.parent) ? { kind: "Project", id: each.parent } : { kind: "Organization", id: org } } }));
    const places = placesOf([{ metadata: { name: org }, spec: { name: orgName() } }], nodes);
    let reread = null;
    let answer = null;
    let taken = false;
    // Off the list as soon as the API answered, under the green (#4535).
    const landed = () => {
      if (taken || state.org !== org) {
        return;
      }
      taken = true;
      state.data.bindings = (state.data.bindings || []).filter((each) => idOf(each) !== binding.name);
      if (!section.hidden) {
        if (before.chosen && view.location.hash === before.at) {
          state.route = { ...before.route, item: null };
          view.history.replaceState(view.history.state, "", hashOf(state.route));
        }
        draw();
      }
    };
    try {
      answer = await removeBinding({
        doc, kit, deps: { lang: deps.lang, icon: deps.icon, token }, ask, anchor, placed: (owner) => placeWords(places, owner, deps.lang()), teamName: (id) => (teamById(id) || { name: id }).name,
      }, from, raw, { landed, unsure: () => {
        reread = load();
      } });
      await reread;
    } finally {
      state.removing = false;
    }
    if (answer && state.org === org) {
      if (!answer.again) {
        landed();
      }
      // Gone before anything was pressed: no green said it.
      if (!answer.said) {
        kit.snack(anchor(null), answer.line);
      }
    }
    focusLeft(binding.name, before.ids, answer ? null : from);
    if (answer && state.org === org) {
      await load();
    }
  }
  // Where back returns: this tab, its item and its filter (kept per view in state.ui.query).
  function here() {
    return hashOf({ tab: state.route.tab, team: state.route.team, item: state.route.item || (pick ? pick.id : null) });
  }
  const openTeam = (id) => {
    state.notice = null;
    state.focusBack = true;
    deps.trail.open(hashOf({ team: id }), here());
  };
  one.addEventListener("click", (event) => {
    const target = event.target.closest("[data-role], [data-person], [data-team]");
    if (!target || !one.contains(target)) {
      return;
    }
    const role = target.dataset.role;
    if (role === "open") {
      openTeam(target.dataset.team);
    } else if (role === "edit" && pick && pick.team) {
      editTeam(pick.team, target);
    } else if (role === "delete" && pick && pick.team) {
      deleteTeam(pick.team, target);
    } else if (role === "unbind" && pick && pick.binding) {
      unbind(pick.binding, target);
    } else if (role === "resend" && pick && pick.invitation && !kit.isBusy(`invitation-copylink:${pick.invitation.name}`)) {
      const invitation = pick.invitation;
      busyRun(target, `invitation-resend:${invitation.name}`, () => resend(invitation, target));
    } else if (role === "copylink" && pick && pick.invitation) {
      const invitation = pick.invitation;
      copyInvitation(invitation, target);
    } else if (role === "revoke" && pick && pick.invitation) {
      revoke(pick.invitation, target);
    } else if (role === "add-person" && pick && pick.person) {
      add(target, { user: pick.person.user });
    } else if (target.dataset.person) {
      go(hashOf({ tab: "members", item: target.dataset.person }));
    } else if (target.dataset.team && !role) {
      go(hashOf({ tab: "teams", item: target.dataset.team }));
    }
  });

  const view = {
    // The refresh line's frame and its read (#3510), for the shell: the control, Retry and the pull call the one function.
    liveFrame: frameNode,
    refresh: () => (state.org && !state.live.reading ? load() : Promise.resolve()),
    // The route asked for: the first time, or another Organization, reads everything with the skeleton.
    open(route) {
      const org = deps.current ? deps.current() : null;
      const project = deps.project ? deps.project() : null;
      state.route = route;
      if (route.item) {
        state.closed.delete(viewKey());
      }
      if (org !== state.org || !state.data.teams) {
        state.org = org;
        state.project = project;
        state.notice = null;
        state.links.clear();
        state.ui.query.clear();
        if (org) {
          load({ skeleton: true });
        }
        return;
      }
      state.project = project;
      if (!settled() && !readOpened()) {
        draw();
      }
    },
    redraw: () => !section.hidden && state.org && draw(),
    // The context moved: another Organization reads everything again, another active Project reads the teams it reaches.
    rescope() {
      const org = deps.current ? deps.current() : null;
      const project = deps.project ? deps.project() : null;
      if (org === state.org && project === state.project) {
        return;
      }
      const other = org !== state.org;
      state.org = org;
      state.project = project;
      if (section.hidden && !other) {
        state.data.teams = null;
        return;
      }
      if (org) {
        load({ skeleton: other || !state.data.teams });
      }
    },
    // What the screen declares to the shell: its tabs (an opened team's, with their counts), the opened team or the item
    // as the title with the back arrow, and the FAB's Add.
    declared() {
      const words = t();
      const team = opened();
      const label = { teams: words.tabTeams, members: words.tabMembers, invitations: words.tabInvitations, access: words.tabAccess };
      const counts = { members: () => membersOfTeam(team).length, invitations: () => invitations().length, access: () => bindings().length };
      const tabs = team
        ? OPEN_TABS.map((id) => ({ id, label: label[id], count: state.loaded ? counts[id]() : 0 }))
        : TABS.map((id) => ({ id, label: label[id] }));
      const name = pick ? (pick.team ? pick.team.name : pick.person ? pick.person.user : pick.invitation ? pick.invitation.name : pick.binding.name) : "";
      return {
        title: team ? team.name : name,
        line: team ? words.teamOf(pathOfTeam(team)) : "",
        back: team ? words.back : "",
        arrow: Boolean(team) || (Boolean(pick) && !frame.two()),
        tabs,
        tab: state.route.tab,
        actions: fabOf({ tab: state.route.tab, team: state.route.team, manage: team ? manages(team) : chosenTeam() ? manages(chosenTeam()) : addable().length > 0, create: state.loaded && state.data.canTeam, chosen: Boolean(chosenTeam()) }, words),
        live: state.live,
      };
    },
    tab(id) {
      if ((state.route.team ? OPEN_TABS : TABS).includes(id)) {
        state.notice = null;
        go(hashOf({ tab: id, team: state.route.team }));
      }
    },
    act(id) {
      if (id === "team") {
        if (!state.route.team && state.route.tab === "teams" && state.data.canTeam) {
          newTeam(null);
        }
        return;
      }
      if (id !== "add") {
        return;
      }
      // Into the opened team, else the team chosen on the Teams tab (#3509), else a team to pick.
      const team = opened() || chosenTeam();
      if (team ? manages(team) : addable().length) {
        add(null, { team });
      }
    },
    // Open from another screen (an opened Organization's Teams tab, #3327): the back arrow returns to the hash from.
    openFrom(id, from) {
      state.notice = null;
      state.focusBack = true;
      deps.trail.open(hashOf({ team: id }), from);
    },
    // The shell's back arrow: an item on one pane gives its list back; an opened team returns to where it was opened.
    back() {
      if (pick && !frame.two()) {
        state.closed.add(viewKey());
        deps.trail.up(hashOf({ tab: state.route.tab, team: state.route.team }));
        return;
      }
      if (state.route.team) {
        const team = state.route.team;
        const parent = hashOf({ tab: "teams", item: team });
        // Back on this screen, the team's Open takes the focus; another screen (an Organization's) focuses its own.
        if (deps.trail.to(parent).startsWith("#/teams")) {
          state.focusOpen = team;
        }
        deps.trail.back(parent);
      }
    },
  };
  return view;
}
