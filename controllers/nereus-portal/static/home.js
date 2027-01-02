// The portal's Home (#4851, the approved mockup docs/specs/portal-pattern/home.html): what needs the person, and the screen the
// portal opens on. Attention sums what asks something of them, with a way to each: Approvals (the requests they may decide), Your
// requests (their own, answered in the last 7 days) and Not ready (the Nereids, and the Environments that failed). Three more ask
// nothing (#4854): Notices (their own notifications of the last 7 days), Audit (home-audit.js, for who may read the trail) and
// Shortcuts (home-shortcuts.js). A card opens an item on its own screen and decides nothing.
//
// Beside these, the widgets the installed Reefs declare (#4853, home-widgets.js), which the person adds from a gallery (home-gallery.js):
// none comes to a Home by itself. They are read on their own, so none of these cards waits for one, and one that asks is in
// Attention's sum. One the person placed while the list of widgets was not read says so and keeps its place.
//
// The cards live in groups the person arranges (#4852, card-groups.js): with no arrangement of their own, one group, "Needs you",
// a whole row. Theirs is kept in this browser per person and Organization (nereus.home.<person>.<organization>, ADR 0051, an
// Organization's default home); which cards are folded is kept as any screen's (card.js, nereus.cards.home). A group whose cards ask
// something and that has no Attention says in its title how many, or that nothing needs the person.
//
// Everything is a GET with the person's own rights: approvals?decidable=true, approvals?mine=true, /v1/status, the Environments, the
// person's notifications (?to=user/<name>: with no to, an administrator is answered everybody's), the trail, and the Rooms and the
// Users only when a shortcut is a Room and a change was somebody's. Who may not read the trail finds no trace of the Audit card: it
// is left out of Arrange and of Add widget too, and is not drawn before the trail answered.
// A source is read, none or lost. None (a refusal, or a Reef not installed) draws nothing and nothing says so. Lost (no answer, or
// the server's failure) is said by its card and by Attention, which then claims nothing about it; what was read before stays, dated
// (NDS RL1). A card with nothing in it is not drawn.
//
// The pure part runs in node (test_home.mjs); homeScreen draws the section. Every text through textContent.

import { closeMenu } from "./actions.js";
import { groupBoard, isFull, keepGroups, put, readGroups, sizeIn, whereIs } from "./card-groups.js";
import { cardsKey, foldToggle, foldWords, keepLayout, readLayout } from "./card.js";
import { phaseLevel } from "./environments.js";
import { nameless, peopleOf, trailReader, whoOf } from "./home-audit.js";
import { chooseWidgets } from "./home-gallery.js";
import { FORMS, choosePlaces, formOf, formPicture, keepForm, keepPlaces, placeNames, readForm, readPlaces, stepPlace, tileNode, tilesOf, wordsOf } from "./home-shortcuts.js";
import { capital, faceOf, namedOf, opensAt, widgetNode, widgetReader, withAsks, wordsOf as widgetWords } from "./home-widgets.js";
import { PRESSING, released } from "./listrow.js";
import { CHECK_FOR, asked } from "./onboard.js";
import { outsideLink, siteOf } from "./outside-link.js";
import { said as inWords } from "./reef-read.js";
import { keepFocus, whenOf } from "./refresh.js";
import { envStateOf, isLive, stateChip } from "./state.js";
import { age, hasNereid, level, nereids, routeHash } from "./status.js";

export const PATHS = {
  approvals: "/v1/authorization/approvals?decidable=true",
  requests: "/v1/authorization/approvals?mine=true",
  nereids: "/v1/status",
  environments: "/v1/environment/environments",
};
export const noticesPath = (user) => `/v1/notifications/notifications?to=user/${encodeURIComponent(user)}`;
const ROOMS = "/v1/rooms/rooms";
const USERS = "/v1/core/users";
// The cards in their order, each with what it reads, and the ones that ask something of the person: Attention and the groups' titles sum these.
export const CARDS = { approvals: ["approvals"], requests: ["requests"], notready: ["nereids", "environments"], shortcuts: [], notices: ["notices"], audit: ["audit"] };
const ASKS = ["approvals", "requests", "notready"];
// Each card by the name a Home gives it (ADR 0050, a Reef declares its widgets as data): what it draws here, and the sizes it offers.
const ATTENTION = "portal/attention";
const SHORTCUTS = "portal/shortcuts";
const AUDIT = "audit/recent";
export const WIDGETS = {
  [ATTENTION]: { id: "attention", sizes: ["S", "M", "L"] },
  "authorization/approvals": { id: "approvals", sizes: ["M", "L"] },
  "authorization/requests": { id: "requests", sizes: ["M", "L"] },
  "core/not-ready": { id: "notready", sizes: ["M", "L"] },
  [SHORTCUTS]: { id: "shortcuts", sizes: ["M", "L"] },
  "notifications/notices": { id: "notices", sizes: ["M", "L"] },
  [AUDIT]: { id: "audit", sizes: ["M", "L"] },
};
const isOurs = (card) => Object.hasOwn(WIDGETS, card);
const sizesOf = (card) => (isOurs(card) ? WIDGETS[card].sizes : []);
// What a card is called in the page and in Attention: a widget of a Reef's by its whole name.
const idOf = (card) => (isOurs(card) ? WIDGETS[card].id : card);
const pageId = (id) => `home-${id.replace("/", "_")}`;
const APPROVALS = "#/authorization/approvals";
const STATUS = "#/status";
// Where the last line of a card leads; no screen lists the person's notices.
const LISTS = { approvals: APPROVALS, requests: APPROVALS, notready: STATUS, audit: "#/audit/trails" };
// The most rows a card draws: its count says them all, and its last line opens the whole list.
export const MOST = 5;
// The trail's read costs its Nereid more than the others': no more often than this by itself.
const TRAIL_EVERY = 5 * 60_000;
const ANSWERED_DAYS = 7;
const NOTICED_DAYS = 7;
// The seconds between two reads while the screen shows.
const EVERY = 30;

const TEXTS = {
  en: {
    home: "Home",
    arrange: "Arrange",
    arrangeCards: "Arrange cards",
    back: "Back to Home",
    empty: "Your Home has no card. Arrange adds one.",
    away: "No card of your Home is available to you now.",
    groupAt: (at) => `Group ${at}`,
    groupSum: (n) => (n === 1 ? "1 needs you" : `${n} need you`),
    starts: { top: "Needs you across the top", side: "Needs you as a column" },
    board: "Your board",
    reefs: { attention: "Portal", approvals: "Authorization", requests: "Authorization", notready: "Core", shortcuts: "Portal", notices: "Notifications", audit: "Audit" },
    group: "Needs you",
    attention: "Attention",
    reading: "Reading what needs you",
    need: (n) => (n === 1 ? "needs your attention" : "need your attention"),
    nothing: "Nothing needs you",
    unread: (names) => `${names} not read`,
    widgets: "Widgets",
    unchecked: "Not everything was checked.",
    inRead: "In what was read:",
    nothingRead: "Nothing needs you in what was read.",
    sources: { approvals: "Approvals", requests: "Your requests", nereids: "Nereids", environments: "Environments", notices: "Notices", audit: "Audit" },
    names: { approvals: "Approvals", requests: "Your requests", notready: "Not ready", shortcuts: "Shortcuts", notices: "Notices", audit: "Audit" },
    subs: {
      approvals: (n) => (n === 1 ? "waits for you" : "wait for you"), requests: () => "answered in the last 7 days", notready: () => "Nereids and Environments",
      shortcuts: (n) => (n === 1 ? "1 place" : `${n} places`), notices: () => "in the last 7 days", audit: (n) => (n === 1 ? "latest change" : "latest changes"),
    },
    parts: { approvals: (n) => `${n} ${n === 1 ? "approval" : "approvals"}`, requests: (n) => `${n} ${n === 1 ? "request" : "requests"}`, notready: (n) => `${n} not ready` },
    all: { approvals: "All approvals", requests: "Approvals", notready: "Status", audit: "Open Audit" },
    changes: { created: (what) => `Created: ${what}`, changed: (what) => `Changed: ${what}`, deleted: (what) => `Deleted: ${what}`, approved: (what) => `Approved: ${what}` },
    passed: "An entry of the trail could not be read.",
    readFrom: (time) => `Only the trail's entries since ${time} were read.`,
    readEnd: "Only the trail's last entries were read.",
    verbs: { create: "New", delete: "Delete", update: "Change", patch: "Change" },
    answers: { approved: (what) => `Approved: ${what}`, rejected: (what) => `Rejected: ${what}` },
    waiting: (span) => `waiting ${span}`,
    ago: (span) => `${span} ago`,
    since: (time) => `since ${time}`,
    review: "Review",
    open: "Open",
    lost: "Not read",
    why: (names) => `${names}: the Nereus API did not answer.`,
    lastRead: (time) => `Last read ${time}.`,
    retry: "Try again",
    more: (n) => `and ${n} more`,
    cut: (checked) => `Only the oldest ${checked} waiting requests were checked.`,
    states: { failed: "Failed" },
  },
  "pt-BR": {
    home: "Início",
    arrange: "Organizar",
    arrangeCards: "Organizar cartões",
    back: "Voltar ao Início",
    empty: "Seu Início não tem cartões. Organizar adiciona um.",
    away: "Nenhum cartão do seu Início está disponível para você agora.",
    groupAt: (at) => `Grupo ${at}`,
    groupSum: (n) => (n === 1 ? "1 precisa de você" : `${n} precisam de você`),
    starts: { top: "Precisa de você no topo", side: "Precisa de você em uma coluna" },
    board: "Seu quadro",
    reefs: { attention: "Portal", approvals: "Autorização", requests: "Autorização", notready: "Core", shortcuts: "Portal", notices: "Notificações", audit: "Auditoria" },
    group: "Precisa de você",
    attention: "Atenção",
    reading: "Lendo o que precisa de você",
    need: (n) => (n === 1 ? "precisa da sua atenção" : "precisam da sua atenção"),
    nothing: "Nada precisa de você",
    unread: (names) => `Sem leitura: ${names}`,
    widgets: "Widgets",
    unchecked: "Nem tudo foi verificado.",
    inRead: "No que foi lido:",
    nothingRead: "Nada precisa de você no que foi lido.",
    sources: { approvals: "Aprovações", requests: "Seus pedidos", nereids: "Nereids", environments: "Ambientes", notices: "Avisos", audit: "Auditoria" },
    names: { approvals: "Aprovações", requests: "Seus pedidos", notready: "Não prontos", shortcuts: "Atalhos", notices: "Avisos", audit: "Auditoria" },
    subs: {
      approvals: (n) => (n === 1 ? "espera por você" : "esperam por você"), requests: () => "respondidos nos últimos 7 dias", notready: () => "Nereids e Ambientes",
      shortcuts: (n) => (n === 1 ? "1 lugar" : `${n} lugares`), notices: () => "nos últimos 7 dias", audit: (n) => (n === 1 ? "mudança mais recente" : "mudanças mais recentes"),
    },
    parts: { approvals: (n) => `${n} ${n === 1 ? "aprovação" : "aprovações"}`, requests: (n) => `${n} ${n === 1 ? "pedido" : "pedidos"}`, notready: (n) => `${n} ${n === 1 ? "não pronto" : "não prontos"}` },
    all: { approvals: "Todas as aprovações", requests: "Aprovações", notready: "Status", audit: "Abrir Auditoria" },
    changes: { created: (what) => `Criação: ${what}`, changed: (what) => `Alteração: ${what}`, deleted: (what) => `Exclusão: ${what}`, approved: (what) => `Aprovação: ${what}` },
    passed: "Um registro do trail não pôde ser lido.",
    readFrom: (time) => `Só os registros do trail desde ${time} foram lidos.`,
    readEnd: "Só os últimos registros do trail foram lidos.",
    verbs: { create: "Criar", delete: "Excluir", update: "Alterar", patch: "Alterar" },
    answers: { approved: (what) => `Aprovado: ${what}`, rejected: (what) => `Rejeitado: ${what}` },
    waiting: (span) => `esperando há ${span}`,
    ago: (span) => `há ${span}`,
    since: (time) => `desde ${time}`,
    review: "Revisar",
    open: "Abrir",
    lost: "Sem leitura",
    why: (names) => `${names}: a API do Nereus não respondeu.`,
    lastRead: (time) => `Última leitura ${time}.`,
    retry: "Tentar de novo",
    more: (n) => `e mais ${n}`,
    cut: (checked) => `Só os ${checked} pedidos em espera mais antigos foram verificados.`,
    states: { failed: "Falhou" },
  },
};
export const textOf = (lang) => TEXTS[lang] || TEXTS.en;

// The Home's address; one that names no screen, as the portal's own with nothing after it, is the Home's too.
export const HASH = "#/home";
export function isHome(hash) {
  const asked = typeof hash === "string" ? hash : "";
  return !/^#\/[^/]/.test(asked) || /^#\/home\/?$/.test(asked);
}

// ---- What an answer (onboard.js's asked) says of a source, over what it held before.
const missing = (found) => found.status === 403 || found.status === 404 || found.code === "ReefMissing";
export function sourceOf(found, before = null, now = Date.now()) {
  if (found.ok && found.body && Array.isArray(found.body.items)) {
    const { cut } = found.body;
    return { state: "read", at: now, items: found.body.items.filter((each) => each && typeof each === "object"), cut: cut && Number.isFinite(cut.checked) && Number.isFinite(cut.pending) ? cut : null };
  }
  if (!found.ok && missing(found)) {
    return { state: "none", at: null, items: [], cut: null };
  }
  return { state: "lost", at: (before && before.at) || null, items: (before && before.items) || [], cut: null };
}

// What the trail's reader answered, as a source: cut says since when it read, when that may have left a change out.
export function auditOf(found, before = null, now = Date.now()) {
  return found.ok ? { state: "read", at: now, items: found.items, cut: found.since === null ? null : { since: found.since }, passed: Boolean(found.unread) } : sourceOf(found, before, now);
}

// Where a notice's address may lead: an address of this portal to its screen ({ href }), without the part that asks for an action, as
// the Home decides nothing; another site's only as outside-link.js allows, which shows the host ({ outside }); anything else nowhere.
export function leadsTo(url, origin) {
  let found = null;
  try {
    found = new URL(typeof url === "string" ? url : "");
  } catch {
    return {};
  }
  if (found.origin !== origin) {
    return siteOf(url) ? { outside: url } : {};
  }
  return found.pathname === "/" && /^#\/[^/]/.test(found.hash) ? { href: found.hash.split("?")[0] } : {};
}

// ---- The rows: { key, title, chip: { state, word } or null, line, href or outside, neither for one that opens nothing }.
const nameOf = (item) => String((item.metadata && item.metadata.name) || "");
const madeAt = (item) => String((item.metadata && item.metadata.creationTimestamp) || "");
const specOf = (item) => item.spec || {};
const joined = (parts) => parts.filter(Boolean).join(" · ");
const hashOf = (name) => `${APPROVALS}/${encodeURIComponent(name)}`;

// "environments" is Environment, "deliveries" Delivery, as the Approvals screen names a kind.
function kindName(plural) {
  const word = String(plural || "").replace(/ies$/, "y").replace(/s$/, "");
  return word ? word[0].toUpperCase() + word.slice(1) : "";
}

function placeOf(item) {
  const { organization, project } = item.place || {};
  return project ? `Project ${project}` : organization ? `Organization ${organization}` : "";
}

function askedFor(item, t) {
  const { target, verb } = specOf(item);
  const does = Object.hasOwn(t.verbs, verb || "create") ? t.verbs[verb || "create"] : String(verb);
  return [does, kindName(target && target.kind), target && target.name].filter(Boolean).join(" ");
}

function approvalRows(items, t, now) {
  return [...items].sort((a, b) => (Date.parse(madeAt(a)) || 0) - (Date.parse(madeAt(b)) || 0)).map((item) => {
    const span = age(madeAt(item), now);
    return { key: nameOf(item), title: askedFor(item, t), chip: null, href: hashOf(nameOf(item)), line: joined([specOf(item).requestedBy, placeOf(item), span !== "-" && t.waiting(span)]) };
  });
}

// The person's own requests somebody answered in the last days, the newest answer first. One that expired had no answer.
function requestRows(items, t, now) {
  const answers = items.map((item) => {
    const decisions = Array.isArray(specOf(item).decisions) ? specOf(item).decisions : [];
    return { item, last: decisions[decisions.length - 1] || {} };
  }).filter(({ last }) => Object.hasOwn(t.answers, String(last.decision)) && now - Date.parse(last.at) <= ANSWERED_DAYS * 86400000);
  return answers.sort((a, b) => Date.parse(b.last.at) - Date.parse(a.last.at)).map(({ item, last }) => ({
    key: nameOf(item), title: t.answers[last.decision](askedFor(item, t)), chip: null, href: hashOf(nameOf(item)), line: joined([placeOf(item), last.by, t.ago(age(last.at, now))]),
  }));
}

// A Nereid says no time: GET /v1/status gives when it was created, never since when it is not ready.
function nereidRows(items) {
  return nereids(items).filter((row) => hasNereid(row) && level(row.status) !== "ready").map((row) => ({
    key: `nereid/${row.nereid}`, title: `Nereid ${row.nereid}`, chip: { state: level(row.status), word: row.status || "Unknown" }, href: routeHash({ reef: row.reef, nereid: row.nereid }),
    line: joined([`Reef ${row.reefs.join(", ")}`, row.reason]),
  }));
}

// The Environments whose own phase is a problem: one on its way, deleting or expired needs nobody.
function environmentRows(items, t, { now, when, projectName }) {
  return items.filter((item) => {
    const state = envStateOf(item, now);
    return isLive(state) && state !== "deleting" && phaseLevel((item.status || {}).phase) === "attention";
  }).map((item) => {
    const { phase, conditions } = item.status;
    const ready = (Array.isArray(conditions) ? conditions : []).find((each) => each && each.type === "Ready") || {};
    const at = Date.parse(ready.lastTransitionTime);
    const state = String(phase).toLowerCase();
    const owner = specOf(item).owner || {};
    // An owner's id is no name: it is left out while its Project is not known.
    const project = String(owner.kind).toLowerCase() === "project" ? owner.name || projectName(owner.id) : "";
    return {
      key: `environment/${nameOf(item)}`, title: `Environment ${nameOf(item)}`, chip: { state: state === "failed" ? state : "attention", word: t.states[state] || phase }, href: `#/environments/${encodeURIComponent(nameOf(item))}`,
      line: joined([project && `Project ${project}`, Number.isFinite(at) && t.since(when(at))]),
    };
  });
}

// The person's own notices of the last days, the newest first. A test push they sent to a device of theirs is no news.
function noticeRows(items, t, { now, user, origin }) {
  const textOr = (value) => (typeof value === "string" ? value.trim() : "");
  return items.filter((item) => specOf(item).to === `user/${user}` && specOf(item).kind !== "test" && now - Date.parse(madeAt(item)) <= NOTICED_DAYS * 86400000)
    .sort((a, b) => Date.parse(madeAt(b)) - Date.parse(madeAt(a)))
    .map((item) => {
      const [title, text] = [textOr(specOf(item).title), textOr(specOf(item).text)];
      return { key: nameOf(item), title: title || text, chip: null, line: joined([title && text, t.ago(age(madeAt(item), now))]), ...leadsTo(specOf(item).url, origin) };
    });
}

function changeRows(items, t, { now, people }) {
  return items.map((change) => {
    const span = age(change.at, now);
    return { key: change.key, title: t.changes[change.verb](`${kindName(change.kind)} ${change.name}`), chip: null, line: joined([whoOf(change.actor, people), span !== "-" && t.ago(span)]) };
  });
}

// What the Home draws: { attention: { total, parts: [{ id, count }], lost, read, cut }, cards: [{ id, count, rows, more, lost, at, cut }] }.
// lost names the sources not read; the rows a lost source held stay in its card and out of every count. Attention reads only the
// cards that ask; a source nobody asked for is none. The Shortcuts are the screen's to add: they are no source's.
const NOT_ASKED = { state: "none", at: null, items: [], cut: null };
// A trail that failed where that is not the person's to know of: none to the screen, and asked again in its time.
const UNTOLD = { ...NOT_ASKED, again: true };
export function viewOf(sources, { lang = "en", now = Date.now(), when = () => "", projectName = () => "", user = "", origin = "", people = new Map() } = {}) {
  const t = textOf(lang);
  const rowsOf = {
    approvals: (items) => approvalRows(items, t, now),
    requests: (items) => requestRows(items, t, now),
    nereids: nereidRows,
    environments: (items) => environmentRows(items, t, { now, when, projectName }),
    notices: (items) => noticeRows(items, t, { now, user, origin }),
    audit: (items) => changeRows(items, t, { now, people }),
  };
  const cards = Object.entries(CARDS).filter(([, reads]) => reads.length).map(([id, reads]) => {
    const drawn = reads.map((source) => ({ source, ...(sources[source] || NOT_ASKED) })).map((each) => ({ ...each, rows: rowsOf[each.source](each.items) }));
    const rows = drawn.flatMap((each) => each.rows);
    const lost = drawn.filter((each) => each.state === "lost");
    const dated = lost.map((each) => each.at).filter(Boolean);
    return {
      id, count: drawn.filter((each) => each.state === "read").reduce((sum, each) => sum + each.rows.length, 0),
      rows: rows.slice(0, MOST), more: Math.max(0, rows.length - MOST), lost: lost.map((each) => each.source), at: dated.length ? Math.min(...dated) : null, cut: drawn[0].cut,
      passed: Boolean(drawn[0].passed), read: drawn[0].at,
    };
  });
  const asking = cards.filter((card) => ASKS.includes(card.id));
  const parts = asking.filter((card) => card.count).map(({ id, count }) => ({ id, count }));
  return {
    attention: { total: parts.reduce((sum, part) => sum + part.count, 0), parts, lost: asking.flatMap((card) => card.lost), read: ASKS.some((id) => CARDS[id].some((source) => sources[source].state === "read")), cut: asking.some((card) => Boolean(card.cut)) },
    cards: cards.filter((card) => card.count || card.lost.length || card.cut || card.passed),
  };
}

// ---- The arrangements the Home ships: what needs the person across the top, or in a column beside their board. The Shortcuts are in
// one once the person has some (places), and a board with no card is in none but the column's, where it has its place.
export function shippedOf(which, lang, offered = () => true, places = false) {
  const t = textOf(lang);
  const sized = (card) => ({ card, size: card === ATTENTION || card === SHORTCUTS ? "L" : "M" });
  const all = Object.keys(WIDGETS).filter((card) => (card === SHORTCUTS ? places : offered(card)));
  const needs = all.filter((card) => card === ATTENTION || ASKS.includes(WIDGETS[card].id));
  const rest = all.filter((card) => !needs.includes(card));
  if (which === "side") {
    return { groups: [{ key: "g1", name: t.group, width: "one-third", cards: [...needs, ...rest.filter((card) => card !== SHORTCUTS)].map(sized) }, { key: "g2", name: t.board, width: "two-thirds", cards: rest.filter((card) => card === SHORTCUTS).map(sized) }] };
  }
  return { groups: [{ key: "g1", name: t.group, width: "whole", cards: needs.map(sized) }, ...(rest.length ? [{ key: "g2", name: t.board, width: "whole", cards: rest.map(sized) }] : [])] };
}

// Whether the person may have a card now: one whose every source is refused, or not installed, is not theirs. Nothing says that the
// Audit card is before the trail answered; a source asked and not answered yet may still be theirs.
// declared(card): whether a widget of a Reef's is theirs (home-widgets.js).
export function offeredBy(sources, declared = () => false) {
  return (card) => card === ATTENTION || card === SHORTCUTS || (!isOurs(card) ? declared(card) : (sources || card !== AUDIT) && CARDS[WIDGETS[card].id].some((source) => (sources && (sources[source] || (source === "audit" && NOT_ASKED)) || { state: "asked" }).state !== "none"));
}
// An arrangement as the person may see it: with no trail to read, not even the name of a card they once placed.
export function seenIn(layout, offered) {
  return offered(AUDIT) || !whereIs(layout, AUDIT) ? layout : { ...layout, groups: layout.groups.map((group) => ({ ...group, cards: group.cards.filter(({ card }) => card !== AUDIT) })) };
}

// What a group says in its title, null when it has nothing to say: Attention says it for the group it is in. { lost: how many
// of its cards were not read } or { count }, or { calm: true }, and never calm over a list the API cut or one on its way.
// asking(card): whether a widget of a Reef's asks.
export function askedOf(group, found, offered, asking = () => false) {
  const all = group.cards.map(({ card }) => card).filter(offered);
  const mine = all.filter((card) => ASKS.includes(idOf(card)) || asking(card));
  if (!mine.length || all.includes(ATTENTION)) {
    return null;
  }
  const drawn = found.cards.filter(({ id }) => mine.some((card) => idOf(card) === id));
  const lost = drawn.filter((card) => card.lost.length).length;
  const count = drawn.reduce((sum, card) => sum + card.count, 0);
  return lost ? { lost } : count ? { count } : drawn.some((card) => card.cut || card.pending) ? null : { calm: true };
}

// ---- The screen.
// deps: { doc, section, split, icon(name), lang(), get(path) (the session's), clock() (Settings' { hour12 }), projectName(id), polls(), changed(), trail },
// and for Arrange { arrange (true: the gear beside the refresh), whose() (the person and the Organization the arrangement is of), layer(gone)
// (one step of the history, back.js), retitle() (the bar's title is drawn again) }; with no arrange the cards stay as they are.
// For the cards of #4854: user() (the User's name, "" for a login with none), admin() (whether the API says an administrator: to
// anybody else a trail that did not answer is no news), screens() ({ known, items: [{ id, name, icon }], has(id) }, the portal's own)
// and projects() ([{ id, name, line }] of the Organization, null while they are not read).
export function homeScreen(deps) {
  const { doc, section, split } = deps;
  const view = doc.defaultView;
  const t = () => textOf(deps.lang());
  const h = (tag, className = "", ...inside) => {
    const node = doc.createElement(tag);
    node.className = className;
    node.append(...inside);
    return node;
  };
  const glyph = (name, tone) => {
    const node = h("span", "home-glyph", deps.icon(name));
    node.dataset.tone = tone;
    node.setAttribute("aria-hidden", "true");
    return node;
  };
  const button = (words, act, data = {}) => {
    const node = h("button", "nk-button", words);
    node.type = "button";
    Object.assign(node.dataset, { act }, data);
    return node;
  };
  const link = (words, href, variant, named = "") => {
    const node = h("a", "nk-button", words);
    node.href = href;
    node.dataset.variant = variant;
    if (named) {
      node.setAttribute("aria-label", `${words}: ${named}`);
    }
    deps.trail.link(node, () => HASH);
    return node;
  };

  const ids = Object.keys(CARDS);
  // based settles once what asks something of the person was read, or the read ended.
  let based = () => {};
  const state = { sources: null, reading: null, based: null, live: { updated: null, reading: false, failed: false } };
  const user = () => (deps.user && deps.user()) || "";
  const trail = trailReader({ get: deps.get, wait: CHECK_FOR });
  // The Users' names, for who made a change: read when somebody has none yet, and never again for the same ones.
  let people = new Map();
  let wantedNames = "";
  // The Reefs' widgets, read on their own. What reads a field is loaded only for who is offered one.
  const widgets = widgetReader({ get: deps.get, wait: CHECK_FOR, builtIn: isOurs, changed: () => widgetsCame(), values: async () => (await import("./reef-screen.js")).valueOf });
  const widgetOf = (card) => widgets.list().items.get(card) || null;
  const isOffered = (card) => Boolean(widgetOf(card)) && (widgets.reading(widgetOf(card)) || {}).state !== "none";
  const offeredNow = () => offeredBy(state.sources, isOffered);
  // The names of the widgets folded, which no list says yet.
  const foldedWidgets = () => {
    try {
      return JSON.parse(globalThis.localStorage.getItem(cardsKey("home"))).collapsed.filter((id) => typeof id === "string" && namedOf(id));
    } catch {
      return [];  // none kept
    }
  };
  let folds = readLayout("home", [...ids, ...foldedWidgets()]);
  // The person's own arrangement, null when they have none, and whose it is: another Organization has another.
  let own = null;
  let whose = null;
  // The places of their Shortcuts card, as home-shortcuts.js keeps them.
  let places = [];
  const placesKey = () => whose.replace(/^nereus\.home\./, "nereus.shortcuts.");
  // How they show (#4905), null while the person chose none: the width of the Home says it then.
  let form = null;
  const formKey = () => whose.replace(/^nereus\.home\./, "nereus.shortcuts-form.");
  const formNow = () => formOf(form, (frameNode.dataset.width || "").split(" ").includes("600"));
  // With nobody known, "": nothing is read or kept, and the arrangement holds for the visit.
  const arrangement = () => {
    const who = deps.whose ? deps.whose() : "";
    const key = who ? `nereus.home.${who}` : "";
    // While the person arranges, it stays whose it was when they began: another tab may have chosen another Organization.
    if (key !== whose && !(whose !== null && board.arranging())) {
      whose = key;
      own = key ? readGroups(key, sizesOf) : null;
      places = key ? readPlaces(placesKey()) : [];
      form = key ? readForm(formKey()) : null;
    }
    const offered = offeredNow();
    if (!own) {
      return shippedOf("top", deps.lang(), offered, places.length > 0);
    }
    // A card they could not have when they arranged theirs comes when they can, at the end of the first group.
    const come = state.sources ? (own.later || []).filter((card) => offered(card) && !whereIs(own, card)) : [];
    const layout = seenIn(come.length ? { groups: own.groups.map((group, at) => (at ? group : { ...group, cards: [...group.cards, ...come.map((card) => ({ card, size: "M" }))] })) } : own, offered);
    // A Reef may offer fewer sizes of a widget than when it was placed.
    return { ...layout, groups: layout.groups.map((group) => ({ ...group, cards: group.cards.map((each) => (widgetOf(each.card) ? { ...each, size: sizeIn(widgetOf(each.card).sizes, each.size) } : each)) })) };
  };
  // The widgets to read: the ones placed, the ones that ask while Attention sums them, and every one while the gallery shows them.
  let browsing = false;
  const wanted = () => {
    const layout = arrangement();
    const sums = whereIs(layout, ATTENTION);
    return [...widgets.list().items.values()].filter((each) => browsing || whereIs(layout, each.card) || (sums && each.asks));
  };
  const hearWidgets = (asks) => widgets.tick({ asks, wanted });
  const faceNow = (widget) => faceOf(widget, widgets.reading(widget), { lang: deps.lang(), clock: deps.clock(), valueOf: widgets.valueOf() });
  let coming = false;
  async function widgetsCame() {
    if (coming) {
      return;
    }
    coming = true;
    await released(doc);
    coming = false;
    if (state.sources) {
      redraw();
    }
  }
  // A Reef by the name its own cards have here, else its own.
  const reefName = (reef) => {
    const card = Object.keys(WIDGETS).find((each) => each.startsWith(`${reef}/`));
    return card ? t().reefs[WIDGETS[card].id] : capital(reef);
  };
  const wayOf = (widget) => {
    const screens = deps.screens ? deps.screens() : { known: false };
    const href = screens.known && opensAt(widget, screens.has);
    if (!href) {
      return null;
    }
    const way = link(widgetWords(deps.lang()).open(reefName(widget.reef)), href, "text");
    way.dataset.kind = widget.card;
    return way;
  };
  // Read again where another tab may have changed it.
  const again = () => {
    if (whose) {
      whose = null;
    }
  };

  // The frame, drawn once: the item's pane alone, whose body is the page.
  const frameNode = h("div", "nk-split");
  frameNode.id = "home-split";
  const pane = h("section", "nk-pane-item");
  pane.id = "home-page";
  const body = h("div", "nk-item-body home-body");
  // What Attention says stays one node, so a screen reader hears it when it changes, and only then.
  const attention = h("section", "nk-card home-attention");
  const said = h("p", "home-said");
  said.setAttribute("role", "status");
  const parts = h("div", "home-parts");
  attention.append(said, parts);
  const groups = h("div", "home-groups");
  const arranger = h("div", "home-arrange");
  arranger.hidden = true;
  // Arrange's gear (#4852), with no word, as the owner chose. It acts on the whole Home: it goes beside the refresh, in the top
  // bar on a desktop and in the line over the Home on a phone (#4911), never beside one group's title.
  const gear = deps.arrange ? h("button", "nk-icon-action home-gear") : null;
  if (gear) {
    gear.type = "button";
    gear.id = "home-arrange";
    gear.hidden = true;
    body.append(gear);
  }
  body.append(groups, arranger);
  pane.append(body);
  frameNode.append(pane);
  section.replaceChildren(frameNode);
  const names = placeNames(section);
  // With no form chosen, a window that widens or a tablet that turns changes the one that shows.
  new doc.defaultView.MutationObserver(() => {
    frameNode.querySelectorAll(".home-tiles").forEach((list) => {
      list.dataset.form = formNow();
    });
  }).observe(frameNode, { attributes: true, attributeFilter: ["data-width"] });
  split.splitFrame(frameNode, { list: "table", words: () => ({ widen: "", narrow: "" }), onClose: () => {} }).set({ chosen: true });

  const when = (time) => whenOf(time, { lang: deps.lang(), clock: deps.clock() });

  let heard = "";
  function drawAttention({ total, parts: found, lost, unread, read, cut, pending }) {
    const words = t();
    // A widget not read takes the headline only where there is no count for it to hide.
    const silent = lost.length > 0 || (!total && unread.length > 0);
    const text = silent ? words.unread([...lost.map((source) => words.sources[source]), ...unread].join(", ")) : total ? words.need(total) : pending ? words.reading : cut ? words.nothingRead : words.nothing;
    if (heard !== `${total} ${text}`) {
      heard = `${total} ${text}`;
      const lead = silent ? glyph("attention", "error") : total ? h("b", "home-count", String(total)) : pending ? "" : cut ? glyph("attention", "quiet") : glyph("ready", "ok");
      said.replaceChildren(lead, " ", h("span", "", text));
    }
    const lead = !silent || !read ? "" : total ? words.inRead : words.nothingRead;
    const layout = arrangement();
    parts.replaceChildren(...(lead ? [h("span", "home-lead", lead)] : []), ...found.map(({ id, count, name }) => {
      const part = name ? `${name}: ${count}` : words.parts[id](count);
      // A part whose card the person took off leads to its screen.
      if (!whereIs(layout, name ? id : Object.keys(WIDGETS).find((card) => WIDGETS[card].id === id))) {
        const href = name ? wayOf(widgetOf(id))?.hash : LISTS[id];
        if (!href) {
          return h("span", "home-quiet", part);
        }
        const away = link(part, href, "text");
        away.classList.add("home-part");
        return away;
      }
      const node = button(part, "jump", { kind: id, variant: "text" });
      node.classList.add("home-part");
      return node;
    }), ...(!silent && unread.length ? [h("span", "home-quiet", words.unread(unread.join(", ")))] : []));
    parts.hidden = !parts.childNodes.length;
    // At its smallest Attention is its sum alone, and still says what was not read.
    parts.toggleAttribute("data-lead", Boolean(lead) || unread.length > 0);
  }

  function rowNode(row, act) {
    const name = h("span", "home-row-name", h("b", "", row.title));
    if (row.chip) {
      name.append(" ", stateChip(doc, row.chip.state, row.chip.word));
    }
    const text = h("div", "home-row-text", name, h("span", "home-row-line", row.line));
    const node = h("li", "home-row", text, ...(row.href ? [link(act, row.href, "outlined", row.title)] : []));
    if (row.outside) {
      text.append(outsideLink(doc, row.outside, `${act}:`));
    }
    node.dataset.key = row.key;
    return node;
  }

  // ---- The Shortcuts: what each list says now. A screen's icon is the menu's own.
  const glyphOf = (icon) => (typeof icon === "function" ? icon() : deps.icon(icon));
  function lists() {
    const { environments, rooms } = state.sources;
    const screens = deps.screens ? deps.screens() : { known: false, items: [] };
    const projects = deps.projects ? deps.projects() : null;
    // What a source held before it was lost is not said of now.
    const listed = (source, itemOf) => (source && source.state === "read" ? { state: "read", items: source.items.filter(nameOf).map(itemOf) } : { state: source ? source.state : "lost" });
    return {
      screen: screens.known ? { state: "read", items: screens.items, has: screens.has } : { state: "lost" },
      project: projects ? { state: "read", items: projects } : { state: "lost" },
      environment: listed(environments, (item) => {
        const is = envStateOf(item);
        const owner = specOf(item).owner || {};
        const project = String(owner.kind).toLowerCase() === "project" ? owner.name || deps.projectName(owner.id) : "";
        return { id: nameOf(item), name: nameOf(item), line: project ? `Project ${project}` : "", chip: { state: is, word: t().states[is] || is.charAt(0).toUpperCase() + is.slice(1) } };
      }),
      room: listed(rooms, (item) => ({ id: nameOf(item), name: nameOf(item), line: placeOf(item) })),
    };
  }
  const tiles = () => tilesOf(places, lists(), deps.lang());
  const ofRooms = () => places.some(({ place }) => place.startsWith("room/"));

  function cardNode(card) {
    const words = t();
    const tiles = card.tiles || null;
    const folded = folds.collapsed.includes(card.id);
    const lost = card.lost.length > 0;
    const inside = h("div", "nk-card-body");
    inside.id = `home-${card.id}-body`;
    inside.hidden = folded;
    // Nothing is said of what was not read: neither that it waits nor that it does not.
    // So is a list the API cut with none of the person's in what it checked.
    const unsure = !lost && (card.cut || card.passed) && !card.count;
    const silent = (lost || unsure) && !card.rows.length;
    const under = h("span", "nk-card-summary", silent ? "" : folded && !lost && card.rows.length && !tiles ? card.rows[0].title : words.subs[card.id](card.count));
    under.hidden = silent || Boolean(tiles && !folded);
    const named = foldWords(doc, h("span", "nk-card-name", words.names[card.id]), under);
    const lead = lost ? glyph("attention", "error") : unsure ? glyph("attention", "quiet") : h("span", "home-count", String(card.count));
    const toggle = foldToggle(doc, { open: !folded, controls: inside.id, parts: [...(tiles ? [] : [lead]), named, ...(lost ? [stateChip(doc, "error", words.lost)] : [])] });
    Object.assign(toggle.dataset, { act: "fold", kind: card.id });
    const node = h("section", "nk-card home-card", h("div", "nk-card-head", h("h3", "nk-card-title", toggle)), inside);
    node.id = `home-${card.id}`;
    node.tabIndex = -1;
    node.toggleAttribute("data-collapsed", folded);
    if (lost) {
      const names = card.lost.map((source) => words.sources[source]).join(", ");
      inside.append(h("div", "home-lost", h("p", "", words.why(names)), ...(card.at ? [h("p", "home-quiet", words.lastRead(when(card.at)))] : []), button(words.retry, "retry", { kind: card.id })));
    }
    if (tiles) {
      const list = h("ul", "home-tiles", ...tiles.map((tile) => tileNode(doc, tile, { icon: glyphOf, link: (anchor) => deps.trail.link(anchor, () => HASH) })));
      list.dataset.form = formNow();
      inside.append(list);
      return node;
    }
    if (card.rows.length) {
      inside.append(h("ul", "home-rows", ...card.rows.map((row) => rowNode(row, card.id === "approvals" ? words.review : words.open))));
    }
    if (card.cut) {
      const { since, checked } = card.cut;
      inside.append(h("p", "home-quiet home-cut", since === undefined ? words.cut(checked) : since ? words.readFrom(when(since)) : words.readEnd));
    }
    if (card.passed) {
      inside.append(h("p", "home-quiet home-cut", words.passed));
    }
    // The trail is read less often than the rest, whose time the line over the Home says.
    if (card.id === "audit" && !lost && state.live.updated - card.read > 2 * EVERY * 1000) {
      inside.append(h("p", "home-quiet home-cut", words.lastRead(when(card.read))));
    }
    if ((card.rows.length || card.cut || card.passed) && (LISTS[card.id] || card.more)) {
      const foot = h("div", "home-foot");
      if (LISTS[card.id]) {
        const all = link(words.all[card.id], LISTS[card.id], "text");
        // Its card's own, so a redraw gives the focus back to it and never to another card's.
        all.dataset.kind = card.id;
        foot.append(all);
      }
      if (card.more) {
        foot.append(h("span", "home-quiet", words.more(card.more)));
      }
      inside.append(foot);
    }
    return node;
  }

  // Before the first answer: the frame on the kit's skeleton, out of a screen reader's way.
  function drawLoading() {
    split.loading(frameNode, true);
    body.inert = true;
    heard = "";
    said.replaceChildren(h("span", "nk-skeleton", t().reading));
    parts.replaceChildren();
    parts.hidden = true;
    const blank = (id) => h("p", "nk-skeleton home-blank", t().names[id]);
    drawGroups(arrangement(), (card) => {
      const { id } = WIDGETS[card] || {};
      // The cards that ask nothing come with their answer: a skeleton would say that there is something.
      return ASKS.includes(id) && h("section", "nk-card home-card", h("h3", "nk-card-title", t().names[id]), blank(id), blank(id));
    }, () => null);
  }

  // The groups in the person's order, each with its cards, cardOf(card) each (null: not drawn). A group with nothing to draw and
  // nothing to say is left out. Attention stays where it is on the page while its group does, so its words are heard once.
  let shells = new Map();
  function drawGroups({ groups: all }, cardOf, saysOf) {
    const kept = new Map();
    const shown = all.flatMap((group, at) => {
      const found = group.cards.flatMap(({ card, size }) => {
        const node = card === ATTENTION ? attention : cardOf(card, size);
        if (node) {
          node.dataset.span = size;
        }
        return node ? [node] : [];
      });
      const says = saysOf(group);
      if (!found.length && !says) {
        return [];
      }
      const shell = shells.get(group.key) || { title: h("h2", "home-group-title"), list: h("div", "home-cards") };
      shell.node ??= h("section", "home-group", shell.title, shell.list);
      kept.set(group.key, shell);
      shell.node.dataset.span = group.width;
      shell.node.setAttribute("aria-label", group.name || t().groupAt(at + 1));
      shell.title.replaceChildren(...[group.name, says].filter(Boolean).flatMap((each) => [each, " "]).slice(0, -1));
      shell.title.hidden = !shell.title.childNodes.length;
      arrange(shell.list, found, attention);
      return [shell.node];
    });
    shells = kept;
    // With an answer on its way nobody knows yet that there is nothing, whoever asks and whatever they placed.
    const waits = !state.sources || !state.sources.audit || !state.sources.notices || widgets.list().state === "reading";
    arrange(groups, shown.length ? shown : [h("p", "home-quiet home-empty", waits ? t().reading : all.some(({ cards }) => cards.length) ? t().away : t().empty)], shown.find((node) => node.contains(attention)));
  }
  // The children of a node, one of them (still) never taken out while it stays.
  function arrange(node, wanted, still) {
    [...node.children].filter((each) => each !== still || !wanted.includes(each)).forEach((each) => each.remove());
    const at = still && still.parentElement === node ? wanted.indexOf(still) : -1;
    if (at < 0) {
      node.append(...wanted);
    } else {
      still.before(...wanted.slice(0, at));
      still.after(...wanted.slice(at + 1));
    }
  }
  function saidOf(asks) {
    if (!asks) {
      return null;
    }
    const words = t();
    if (asks.lost) {
      return stateChip(doc, "error", words.lost);
    }
    return h("span", "home-group-state", ...(asks.count ? [words.groupSum(asks.count)] : [glyph("ready", "ok"), words.nothing]));
  }

  function draw() {
    if (gear) {
      gear.hidden = !state.sources || board.arranging();
      // Drawn once per language: a read that ends under a press would take its click.
      if (gear.title !== t().arrangeCards) {
        gear.replaceChildren(deps.icon("settings"));
        gear.setAttribute("aria-label", t().arrangeCards);
        gear.title = t().arrangeCards;
      }
    }
    groups.hidden = board.arranging();
    if (board.arranging()) {
      // Nothing to offer to a person whose reads were taken away: Arrange is ending.
      if (state.sources) {
        drawGallery();
      }
      return;
    }
    pane.setAttribute("aria-label", t().home);
    attention.setAttribute("aria-label", t().attention);
    if (!state.sources) {
      drawLoading();
      return;
    }
    const found = viewOf(state.sources, { lang: deps.lang(), when, projectName: deps.projectName, user: user(), origin: view.location.origin, people });
    const listed = widgets.list().state;
    const faces = new Map(wanted().map((widget) => [widget.card, faceNow(widget)]));
    drawAttention(summed(found.attention, [...faces.values()]));
    const offered = offeredNow();
    const nodes = new Map(found.cards.map((card) => [card.id, card]));
    const layout = arrangement();
    if (places.length) {
      nodes.set("shortcuts", { id: "shortcuts", count: places.length, rows: [], more: 0, lost: [], at: null, cut: null, tiles: tiles() });
    }
    // A card placed whose Reef the list does not name now: whether it asks is not known, so its group is never calm.
    const unlisted = listed === "lost" ? layout.groups.flatMap(({ cards }) => cards.map(({ card }) => card)).filter((card) => !isOurs(card) && !widgetOf(card) && namedOf(card)) : [];
    const asking = { cards: [...found.cards, ...unlisted.map((card) => ({ id: card, count: 0, lost: [], cut: null, pending: true })), ...[...faces.values()].filter((face) => face.asks).map((face) => ({ id: face.card, count: face.count, lost: face.state === "lost" ? [face.card] : [], cut: null, pending: face.state === "reading" }))] };
    drawGroups(layout, (card, size) => {
      if (isOurs(card)) {
        return nodes.has(idOf(card)) ? cardNode(nodes.get(idOf(card))) : null;
      }
      const face = faces.get(card) || (listed === "lost" && namedOf(card) ? { ...namedOf(card), card, state: "unlisted" } : { state: "none" });
      return face.state === "none" ? null : widgetNode(doc, face, {
        from: reefName(face.reef), id: pageId(card), size, folded: folds.collapsed.includes(card), lang: deps.lang(), when, glyph: () => glyph("attention", "error"), way: widgetOf(card) && wayOf(widgetOf(card)),
      });
    }, (group) => saidOf(askedOf(group, asking, (card) => offered(card) || unlisted.includes(card), (card) => unlisted.includes(card) || Boolean(widgetOf(card) && widgetOf(card).asks))));
    body.inert = false;
    split.loading(frameNode, false);
    // Another arrangement came, as another Organization's: its widgets are read now, not in the next round.
    const unread = () => wanted().filter((widget) => !widgets.reading(widget));
    if (unread().length) {
      widgets.tick({ wanted: unread });
    }
  }
  const redraw = () => {
    keepFocus(frameNode, draw);
    names.redrawn();
  };
  // Attention with what the Reefs' widgets ask. With the list not read, nobody knows which ones ask, and it says so.
  function summed(attention, faces) {
    const listed = widgets.list().state;
    const sum = withAsks(attention, faces, ({ reef, name }) => `${reefName(reef)} · ${name}`);
    // The names of two at most: a Reef with many widgets never fills the line.
    const unread = sum.unread.length > 2 ? [`${sum.unread.length} widgets`] : sum.unread;
    return { ...sum, unread: [...unread, ...(listed === "lost" ? [t().widgets] : [])], pending: sum.pending || listed === "reading" };
  }

  // ---- Arrange: the groups' board in the page's place, one step of the history, so a phone's back ends it as Done does.
  let leave = () => {};
  // The gallery over it, drawn again when something came; nothing while it is closed.
  let drawGallery = () => {};
  const shownAs = (more) => ({ state: "shown", draw: "stat", figure: "", unit: "", line: "", chip: null, share: null, parts: [], rows: [], ...more });
  // A card of the portal's own as the gallery shows it.
  function faceOfOurs(card, found) {
    const words = t();
    const { id } = WIDGETS[card];
    if (card === ATTENTION) {
      const { total, lost, unread, pending, cut } = found.attention;
      if (lost.length || (!total && unread.length)) {
        return { state: "lost" };
      }
      if (total) {
        return shownAs({ figure: String(total), unit: words.need(total) });
      }
      return pending ? { state: "reading" } : { state: "empty", empty: cut ? words.nothingRead : words.nothing };
    }
    if (card === SHORTCUTS) {
      return shownAs({ figure: String(places.length), unit: words.subs[id](places.length), line: places.slice(0, 3).map(({ name }) => name).join(", ") });
    }
    if (CARDS[id].some((source) => !state.sources[source])) {
      return { state: "reading" };
    }
    const { count, rows, lost, cut, passed } = found.cards.find((each) => each.id === id) || { count: 0, rows: [], lost: [] };
    // A zero is said only of what was checked whole, as on the card itself.
    return lost.length ? { state: "lost" } : !count && (cut || passed) ? { state: "empty", empty: words.unchecked } : shownAs({ figure: String(count), unit: words.subs[id](count), line: rows.length ? rows[0].title : "" });
  }
  function offers() {
    const lang = deps.lang();
    const offered = offeredNow();
    const found = viewOf(state.sources, { lang, when, projectName: deps.projectName, user: user(), origin: view.location.origin, people });
    found.attention = summed(found.attention, wanted().map(faceNow));
    const { items, about } = widgets.list();
    const ours = Object.keys(WIDGETS).filter(offered).map((card) => ({ card, name: card === ATTENTION ? t().attention : t().names[WIDGETS[card].id], about: about.has(card) ? inWords(about.get(card), lang) : "", sizes: sizesOf(card), face: faceOfOurs(card, found) }));
    const theirs = [...items.values()].filter(({ card }) => offered(card)).map((widget) => {
      const face = faceNow(widget);
      // What asks, with nothing waiting, is offered all the same.
      return { card: widget.card, name: face.name, about: inWords(widget.about, lang), sizes: widget.sizes, face: face.state === "none" ? { ...face, state: "empty" } : face };
    });
    const reefs = new Map();
    for (const each of [...ours, ...theirs]) {
      const [reef] = each.card.split("/");
      reefs.set(reef, [...(reefs.get(reef) || []), each]);
    }
    const screens = deps.screens ? deps.screens().items : [];
    return [...reefs].map(([reef, cards]) => {
      const screen = screens.find(({ id }) => id === reef || id.startsWith(`${reef}/`));
      return { reef, name: reefName(reef), icon: () => glyphOf((screen && screen.icon) || (reef === "portal" ? "home" : "hexagon")), cards };
    }).sort((one, other) => one.name.localeCompare(other.name, lang));
  }
  // A card's row in Arrange: null for one not available to the person; one nobody could ask about keeps its place and its name.
  function aboutNow(card) {
    const widget = widgetOf(card);
    if (isOurs(card)) {
      return offeredNow()(card) ? { name: card === ATTENTION ? t().attention : t().names[WIDGETS[card].id], line: t().reefs[WIDGETS[card].id], sizes: sizesOf(card) } : null;
    }
    const named = widget || widgets.list().state === "read" ? null : namedOf(card);
    return named ? { name: named.name, line: `${reefName(named.reef)} · ${t().lost}`, sizes: [] } : isOffered(card) ? { name: inWords(widget.title, deps.lang()), line: reefName(widget.reef), sizes: widget.sizes } : null;
  }
  const board = groupBoard(arranger, {
    lang: deps.lang,
    cards: () => [...Object.keys(WIDGETS), ...widgets.list().items.keys()].filter(offeredNow()),
    about: aboutNow,
    gallery: async (anchor, { placed, add, remove }) => {
      browsing = true;
      hearWidgets(false);
      await chooseWidgets(anchor, {
        lang: deps.lang(), offers, list: () => widgets.list().state, retry: () => hearWidgets(true), watch: (run) => { drawGallery = run; }, layer: deps.layer, board: { placed, add, remove },
      });
      browsing = false;
    },
    shipped: () => shippedOf("top", deps.lang(), offeredNow(), places.length > 0),
    starts: () => ["top", "side"].map((id) => ({ id, label: t().starts[id], layout: shippedOf(id, deps.lang(), offeredNow(), places.length > 0) })),
    now: () => held,
    change: (next) => {
      held = settled(next);
      if (next.places !== places) {
        places = next.places;
        if (whose) {
          keepPlaces(placesKey(), places);
        }
      }
      if (next.form !== form) {
        form = next.form;
        if (whose) {
          keepForm(formKey(), form);
        }
      }
      const { later } = held;
      own = held.own ? { groups: withHidden(held).groups, later } : null;
      if (whose) {
        keepGroups(whose, own, undefined, later);
      }
    },
    done: () => leave(),
    inner: {
      card: SHORTCUTS,
      words: () => wordsOf(deps.lang()),
      rows: () => tiles().map(({ place, name, line, why, icon }) => ({ id: place, name, line: why ? `${line} · ${why}` : line, icon: () => glyphOf(icon), dim: Boolean(why) })),
      step: (place, by) => placed(stepPlace(places, place, by)),
      forms: () => {
        const words = wordsOf(deps.lang());
        return { title: words.showAs, now: formNow(), chosen: form, all: FORMS.map((id) => ({ id, label: words.forms[id], picture: (on) => formPicture(on, id) })), said: (id) => words.shownAs(words.forms[id]) };
      },
      form: (id) => ({ ...held, form: id }),
      remove: (place) => placed(places.filter((each) => each.place !== place)),
      add: async (anchor) => {
        // The Rooms are read for the choice alone when no shortcut is one.
        const more = state.sources.rooms ? null : asked(deps.get, { url: ROOMS }, CHECK_FOR).then((found) => {
          if (state.sources) {
            state.sources.rooms = sourceOf(found);
          }
        });
        const from = places;
        const next = await choosePlaces(anchor, from, { lang: deps.lang(), icon: deps.icon, more, lists: () => (state.sources ? { ...lists(), ...(state.sources.rooms ? {} : { room: { state: "reading" } }) } : {}) });
        return next && state.sources && places === from ? placed(next) : null;
      },
    },
  });
  // What is arranged with other places, or null when they are the same. The card comes with the first ones: in the arrangement the
  // Home ships, or at the end of the person's own.
  function placed(next) {
    if (JSON.stringify(next) === JSON.stringify(places)) {
      return null;
    }
    const { layout, own: theirs } = held;
    if (!theirs) {
      return { ...held, places: next, layout: shippedOf("top", deps.lang(), offeredNow(), next.length > 0) };
    }
    // A full Home takes no card more: the places are kept, and the gallery gives their card once there is room.
    if (next.length <= places.length || whereIs(layout, SHORTCUTS) || isFull(held)) {
      return { ...held, places: next };
    }
    const last = layout.groups.length - 1;
    return { ...held, places: next, layout: put(layout, { card: SHORTCUTS, size: "L" }, last, layout.groups[last].cards.length) };
  }
  // Where the Audit card is in the person's own arrangement while nothing may name it, its trail not read yet or refused: what they
  // change keeps it there.
  function withHidden({ layout, hidden }) {
    if (!hidden || !layout.groups.length) {
      return layout;
    }
    const found = layout.groups.findIndex(({ key }) => key === hidden.key);
    const to = found < 0 ? layout.groups.length - 1 : found;
    const { cards } = layout.groups[to];
    return { ...layout, groups: layout.groups.map((group, at) => (at === to ? { ...group, cards: [...cards.slice(0, hidden.at), hidden.item, ...cards.slice(hidden.at)] } : group)) };
  }
  // What is arranged, with later, the cards that wait for the person to have them, and hidden (withHidden), both as Undo brings them
  // back. A card placed waits no more, so one the person then takes off stays off. The Home's own arrangement has every card it
  // could: one it lacks waits, but for the Shortcuts, which come with their first place.
  function settled(next) {
    const waits = next.own ? next.later : Object.keys(WIDGETS).filter((card) => card !== SHORTCUTS);
    return { ...next, later: waits.filter((card) => !whereIs(next.layout, card)), hidden: next.own && !whereIs(next.layout, AUDIT) ? next.hidden : null };
  }
  // What is arranged, held still while the mode is on: a read that ends meanwhile changes nothing under the hand.
  let held = null;
  function arrangeCards() {
    if (!state.sources || board.arranging()) {
      return;
    }
    again();
    const layout = arrangement();
    const kept = own && !offeredNow()(AUDIT) ? whereIs(own, AUDIT) : null;
    held = settled({ layout, own: Boolean(own), places, form, later: (own && own.later) || [], hidden: kept && { key: own.groups[kept.group].key, at: kept.at, item: kept.entry } });
    frameNode.toggleAttribute("data-arranging", true);
    board.start();
    leave = deps.layer(() => ended());
    draw();
    pane.scrollTop = 0;
    deps.retitle();
    deps.changed();
  }
  // here: the Home still shows, so the focus goes back to Arrange.
  function ended(here = true) {
    if (!board.arranging()) {
      return;
    }
    closeMenu();
    // The choice of the places and the gallery go with the mode: the kit's modal answers nothing once its box is gone.
    doc.querySelectorAll("dialog.home-places, dialog.home-gallery").forEach((each) => each.remove());
    const focused = arranger.contains(doc.activeElement) || doc.activeElement === doc.body;
    board.stop();
    frameNode.removeAttribute("data-arranging");
    draw();
    deps.retitle();
    // Arrange's gear is back in its place (the top bar's or the line's) before it takes the focus.
    deps.changed();
    if (here && focused && !section.hidden && gear) {
      gear.focus();
    }
  }
  if (gear) {
    gear.addEventListener("click", arrangeCards);
  }

  // Whether a trail that did not answer is the person's to know of: it was read before, or the API says an administrator; and never
  // where no Nereid keeps one, as the status says.
  function trailIsTheirs({ nereids: found }, before) {
    const kept = found.state !== "read" || nereids(found.items).some((row) => row.reefs.includes("audit"));
    return kept && Boolean((before && before.state !== "none") || (deps.admin && deps.admin()));
  }
  // Whether there are names to draw now.
  async function namePeople({ items }) {
    const ids = items.map(({ actor }) => `${actor.issuer} ${actor.id}`).sort().join();
    if (ids === wantedNames || !nameless(items, people)) {
      return false;
    }
    const found = await asked(deps.get, { url: USERS }, CHECK_FOR);
    if (!state.sources || state.sources.audit.items !== items || !(found.ok || found.status === 403)) {
      return false;
    }
    wantedNames = ids;
    people = peopleOf(found.ok ? found.body.items : []);
    return true;
  }

  // The trail, on its own: the Home draws without it, and its card comes with its answer. It is read at once on opening the Home and
  // when the person asks (asks), else no more often than TRAIL_EVERY, and not at all after a refusal.
  let heardAt = 0;
  // An administrator who is one no more: what was read as one goes at once, a read on its way with it, and the trail is asked anew.
  let administers = false;
  let lostRights = 0;
  function rights() {
    const before = administers;
    administers = Boolean(deps.admin && deps.admin());
    if (!before || administers) {
      return;
    }
    lostRights += 1;
    trail.forget();
    people = new Map();
    wantedNames = "";
    heardAt = 0;
    widgets.forget();
    hearWidgets(true);
    if (state.sources) {
      state.sources = { ...state.sources, audit: UNTOLD };
      redraw();
    }
  }
  let hearing = null;
  const trailDue = () => {
    const { state: is, again: asksAgain } = (state.sources && state.sources.audit) || NOT_ASKED;
    return (is !== "none" || asksAgain) && Date.now() - heardAt >= TRAIL_EVERY;
  };
  function hear(asks) {
    if (asks || trailDue()) {
      hearing ??= listen().finally(() => { hearing = null; });
    }
  }
  async function listen() {
    rights();
    const mine = lostRights;
    heardAt = Date.now();
    const found = await trail.read();
    // Whether its failure is theirs to know of is the status' to say.
    await state.based;
    await released(doc);
    rights();
    if (!state.sources || mine !== lostRights) {
      trail.forget();
      return;
    }
    const before = state.sources.audit;
    const read = auditOf(found, before, Date.now());
    const audit = read.state === "lost" && !trailIsTheirs(state.sources, before) ? UNTOLD : read;
    if (audit.state === "none") {
      trail.forget();
    }
    state.sources = { ...state.sources, audit };
    redraw();
    if (await namePeople(audit)) {
      await released(doc);
      redraw();
    }
  }

  // What asks something of the person at once, one read at a time; the notices and the Rooms of a shortcut come when they answer.
  async function read() {
    state.live = { ...state.live, reading: true };
    deps.changed();
    if (!state.sources) {
      draw();
    }
    // Whose arrangement it is says which places there are, so whether a Room is one.
    arrangement();
    const ask = (urls) => Promise.all(Object.entries(urls).map(async ([name, url]) => [name, await asked(deps.get, { url }, CHECK_FOR)]));
    const beside = ask({ ...(user() ? { notices: noticesPath(user()) } : {}), ...(ofRooms() ? { rooms: ROOMS } : {}) });
    const answers = await ask(PATHS);
    // A disabled person (#3333) is refused every read: the full screen says so, never a Home with nothing in it.
    const disabled = answers.map(([, found]) => found).find((found) => found.code === "UserDisabled");
    if (disabled) {
      // Nothing of what was read stays, in memory or in the hidden page.
      state.sources = null;
      trail.forget();
      people = new Map();
      wantedNames = "";
      widgets.forget();
      leave();
      state.live = { updated: null, reading: false, failed: false };
      draw();
      deps.disabled(disabled);
      return;
    }
    const now = Date.now();
    const keep = (all) => {
      const before = state.sources || {};
      state.sources = { ...before, ...Object.fromEntries(all.map(([name, found]) => [name, sourceOf(found, before[name], now)])) };
    };
    // Never under a finger that holds a control.
    await released(doc);
    keep(answers);
    // With no User there is nobody's notice to ask for.
    if (!user()) {
      state.sources.notices = NOT_ASKED;
    }
    redraw();
    based();
    const more = await beside;
    await released(doc);
    if (more.length) {
      keep(more);
    }
    const all = [...answers, ...more];
    const lost = all.some(([name]) => state.sources[name].state === "lost");
    state.live = { updated: lost ? state.live.updated : now, reading: false, failed: all.some(([, found]) => found.status === 401) ? "ended" : lost };
    redraw();
  }
  // asks: the person opened the Home or asked for the read.
  function load(asks = false) {
    if (!state.reading) {
      state.based = new Promise((done) => { based = done; });
      state.reading = read().finally(() => {
        state.reading = null;
        based();
        deps.changed();
      });
    }
    hear(asks);
    hearWidgets(asks);
    return state.reading;
  }

  // A control held is marked as a pressed row is, so a read that ends meanwhile draws after the click (released()).
  const root = doc.documentElement;
  let holding = false;
  body.addEventListener("pointerdown", (event) => {
    if (event.button === 0 && event.target.closest("a, button")) {
      holding = true;
      root.setAttribute(PRESSING, "");
    }
  });
  for (const ends of ["pointerup", "pointercancel"]) {
    view.addEventListener(ends, () => {
      if (holding) {
        holding = false;
        root.removeAttribute(PRESSING);
      }
    }, true);
  }

  groups.addEventListener("click", (event) => {
    const control = event.target.closest("button[data-act]");
    if (!control) {
      return;
    }
    const { act, kind } = control.dataset;
    if (act === "fold") {
      folds = { ...folds, collapsed: folds.collapsed.includes(kind) ? folds.collapsed.filter((id) => id !== kind) : [...folds.collapsed, kind] };
      keepLayout("home", folds);
      redraw();
    } else if (act === "jump") {
      const card = doc.getElementById(pageId(kind));
      card.scrollIntoView({ block: "nearest" });
      card.focus({ preventScroll: true });
    } else if (act === "retry") {
      control.setAttribute("aria-busy", "true");
      load(true);
    }
  });

  const due = () => !section.hidden && doc.visibilityState === "visible" && deps.polls() && state.sources && !state.reading;
  view.setInterval(() => due() && load(), EVERY * 1000);
  doc.addEventListener("visibilitychange", () => {
    if (due() && Date.now() - (state.live.updated || 0) > EVERY * 1000) {
      load();
    }
  });

  return {
    liveFrame: frameNode,
    refresh: () => load(true),
    // The person was read again: what they may do may have changed.
    rights,
    // Opened, and opened again: read anew, over what it held.
    // Another screen takes its place, with an address or with none (a Reef from the menu): the mode ends with it.
    left: () => ended(false),
    open: () => {
      leave();
      again();
      load(true);
    },
    redraw: () => {
      if (!section.hidden) {
        redraw();
        board.redraw();
      }
    },
    declared: () => ({ ...(board.arranging() ? { title: t().arrange, line: t().home, back: t().back, arrow: true } : { title: "", line: "", back: "", arrow: false }), tabs: [], tab: "", actions: [], live: { ...state.live, on: deps.polls(), every: EVERY }, bar: !board.arranging(), tool: gear }),
    back: () => leave(),
  };
}
