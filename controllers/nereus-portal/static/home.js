// The portal's Home (#4851, the approved mockup docs/specs/portal-pattern/home.html): what needs the person, and the screen the
// portal opens on. Four cards: Attention, which sums the others with a way to each, Approvals (the requests they may decide),
// Your requests (their own, answered in the last 7 days) and Not ready (the Nereids, and the Environments that failed). A card
// opens an item on its own screen and decides nothing.
//
// The cards live in groups the person arranges (#4852, card-groups.js): with no arrangement of their own, one group, "Needs you",
// a whole row. Theirs is kept in this browser per person and Organization (nereus.home.<person>.<organization>, ADR 0051, an
// Organization's default home); which cards are folded is kept as any screen's (card.js, nereus.cards.home). A group whose cards ask
// something and that has no Attention says in its title how many, or that nothing needs the person.
//
// Everything is a GET with the person's own rights: approvals?decidable=true, approvals?mine=true, /v1/status and the Environments.
// A source is read, none or lost. None (a refusal, or a Reef not installed) draws nothing and nothing says so. Lost (no answer, or
// the server's failure) is said by its card and by Attention, which then claims nothing about it; what was read before stays, dated
// (NDS RL1). A card with nothing in it is not drawn.
//
// The pure part runs in node (test_home.mjs); homeScreen draws the section. Every text through textContent.

import { closeMenu } from "./actions.js";
import { groupBoard, keepGroups, readGroups, whereIs } from "./card-groups.js";
import { foldToggle, foldWords, keepLayout, readLayout } from "./card.js";
import { phaseLevel } from "./environments.js";
import { PRESSING, released } from "./listrow.js";
import { CHECK_FOR, asked } from "./onboard.js";
import { keepFocus, whenOf } from "./refresh.js";
import { envStateOf, isLive, stateChip } from "./state.js";
import { age, hasNereid, level, nereids, routeHash } from "./status.js";

export const PATHS = {
  approvals: "/v1/authorization/approvals?decidable=true",
  requests: "/v1/authorization/approvals?mine=true",
  nereids: "/v1/status",
  environments: "/v1/environment/environments",
};
// The cards in their order, each with what it reads.
export const CARDS = { approvals: ["approvals"], requests: ["requests"], notready: ["nereids", "environments"] };
// Each card by the name a Home gives it (ADR 0050, a Reef declares its widgets as data): what it draws here, and the sizes it offers.
const ATTENTION = "portal/attention";
export const WIDGETS = {
  [ATTENTION]: { id: "attention", sizes: ["S", "M", "L"] },
  "authorization/approvals": { id: "approvals", sizes: ["M", "L"] },
  "authorization/requests": { id: "requests", sizes: ["M", "L"] },
  "core/not-ready": { id: "notready", sizes: ["M", "L"] },
};
const sizesOf = (card) => (Object.hasOwn(WIDGETS, card) ? WIDGETS[card].sizes : []);
const APPROVALS = "#/authorization/approvals";
const STATUS = "#/status";
// The most rows a card draws: its count says them all, and its last line opens the whole list.
export const MOST = 5;
const ANSWERED_DAYS = 7;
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
    reefs: { attention: "Portal", approvals: "Authorization", requests: "Authorization", notready: "Core" },
    group: "Needs you",
    attention: "Attention",
    reading: "Reading what needs you",
    need: (n) => (n === 1 ? "needs your attention" : "need your attention"),
    nothing: "Nothing needs you",
    unread: (names) => `${names} not read`,
    inRead: "In what was read:",
    nothingRead: "Nothing needs you in what was read.",
    sources: { approvals: "Approvals", requests: "Your requests", nereids: "Nereids", environments: "Environments" },
    names: { approvals: "Approvals", requests: "Your requests", notready: "Not ready" },
    subs: { approvals: (n) => (n === 1 ? "waits for you" : "wait for you"), requests: () => "answered in the last 7 days", notready: () => "Nereids and Environments" },
    parts: { approvals: (n) => `${n} ${n === 1 ? "approval" : "approvals"}`, requests: (n) => `${n} ${n === 1 ? "request" : "requests"}`, notready: (n) => `${n} not ready` },
    all: { approvals: "All approvals", requests: "Approvals", notready: "Status" },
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
    reefs: { attention: "Portal", approvals: "Autorização", requests: "Autorização", notready: "Core" },
    group: "Precisa de você",
    attention: "Atenção",
    reading: "Lendo o que precisa de você",
    need: (n) => (n === 1 ? "precisa da sua atenção" : "precisam da sua atenção"),
    nothing: "Nada precisa de você",
    unread: (names) => `Sem leitura: ${names}`,
    inRead: "No que foi lido:",
    nothingRead: "Nada precisa de você no que foi lido.",
    sources: { approvals: "Aprovações", requests: "Seus pedidos", nereids: "Nereids", environments: "Ambientes" },
    names: { approvals: "Aprovações", requests: "Seus pedidos", notready: "Não prontos" },
    subs: { approvals: (n) => (n === 1 ? "espera por você" : "esperam por você"), requests: () => "respondidos nos últimos 7 dias", notready: () => "Nereids e Ambientes" },
    parts: { approvals: (n) => `${n} ${n === 1 ? "aprovação" : "aprovações"}`, requests: (n) => `${n} ${n === 1 ? "pedido" : "pedidos"}`, notready: (n) => `${n} ${n === 1 ? "não pronto" : "não prontos"}` },
    all: { approvals: "Todas as aprovações", requests: "Aprovações", notready: "Status" },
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

// ---- The rows: { key, title, chip: { state, word } or null, line, href }.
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

// What the Home draws: { attention: { total, parts: [{ id, count }], lost, read, cut }, cards: [{ id, count, rows, more, lost, at, cut }] }.
// lost names the sources not read; the rows a lost source held stay in its card and out of every count.
export function viewOf(sources, { lang = "en", now = Date.now(), when = () => "", projectName = () => "" } = {}) {
  const t = textOf(lang);
  const rowsOf = {
    approvals: (items) => approvalRows(items, t, now),
    requests: (items) => requestRows(items, t, now),
    nereids: nereidRows,
    environments: (items) => environmentRows(items, t, { now, when, projectName }),
  };
  const cards = Object.entries(CARDS).map(([id, reads]) => {
    const drawn = reads.map((source) => ({ source, ...sources[source], rows: rowsOf[source](sources[source].items) }));
    const rows = drawn.flatMap((each) => each.rows);
    const lost = drawn.filter((each) => each.state === "lost");
    const dated = lost.map((each) => each.at).filter(Boolean);
    return {
      id, count: drawn.filter((each) => each.state === "read").reduce((sum, each) => sum + each.rows.length, 0),
      rows: rows.slice(0, MOST), more: Math.max(0, rows.length - MOST), lost: lost.map((each) => each.source), at: dated.length ? Math.min(...dated) : null, cut: drawn[0].cut,
    };
  });
  const parts = cards.filter((card) => card.count).map(({ id, count }) => ({ id, count }));
  return {
    attention: { total: parts.reduce((sum, part) => sum + part.count, 0), parts, lost: cards.flatMap((card) => card.lost), read: Object.values(sources).some((each) => each.state === "read"), cut: cards.some((card) => Boolean(card.cut)) },
    cards: cards.filter((card) => card.count || card.lost.length || card.cut),
  };
}

// ---- The arrangements the Home ships: what needs the person across the top, or in a column beside their board.
export function shippedOf(which, lang, offered = () => true) {
  const t = textOf(lang);
  const cards = Object.keys(WIDGETS).filter(offered).map((card) => ({ card, size: card === ATTENTION ? "L" : "M" }));
  return { groups: which === "side" ? [{ key: "g1", name: t.group, width: "one-third", cards }, { key: "g2", name: t.board, width: "two-thirds", cards: [] }] : [{ key: "g1", name: t.group, width: "whole", cards }] };
}

// Whether the person may have a card now: one whose every source is refused, or not installed, is not theirs.
export function offeredBy(sources) {
  return (card) => card === ATTENTION || (Object.hasOwn(WIDGETS, card) && CARDS[WIDGETS[card].id].some((source) => !sources || sources[source].state !== "none"));
}

// What a group says in its title, null when it has nothing to say: Attention says it for the group it is in. { lost: how many
// of its cards were not read } or { count }, or { calm: true }, and never calm over a list the API cut.
export function askedOf(group, found, offered) {
  const mine = group.cards.map(({ card }) => card).filter(offered);
  if (!mine.length || mine.includes(ATTENTION)) {
    return null;
  }
  const drawn = found.cards.filter(({ id }) => mine.some((card) => WIDGETS[card].id === id));
  const lost = drawn.filter((card) => card.lost.length).length;
  const count = drawn.reduce((sum, card) => sum + card.count, 0);
  return lost ? { lost } : count ? { count } : drawn.some((card) => card.cut) ? null : { calm: true };
}

// ---- The screen.
// deps: { doc, section, split, icon(name), lang(), get(path) (the session's), clock() (Settings' { hour12 }), projectName(id), polls(), changed(), trail },
// and for Arrange { arrange (true: the gear over the groups), whose() (the person and the Organization the arrangement is of), layer(gone)
// (one step of the history, back.js), retitle() (the bar's title is drawn again) }; with no arrange the cards stay as they are.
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
  const state = { sources: null, reading: null, live: { updated: null, reading: false, failed: false } };
  let folds = readLayout("home", ids);
  // The person's own arrangement, null when they have none, and whose it is: another Organization has another.
  let own = null;
  let whose = null;
  // With nobody known, "": nothing is read or kept, and the arrangement holds for the visit.
  const arrangement = () => {
    const who = deps.whose ? deps.whose() : "";
    const key = who ? `nereus.home.${who}` : "";
    if (key !== whose) {
      whose = key;
      own = key ? readGroups(key, sizesOf) : null;
    }
    const offered = offeredBy(state.sources);
    if (!own) {
      return shippedOf("top", deps.lang(), offered);
    }
    // A card they could not have when they arranged theirs comes when they can, at the end of the first group.
    const come = state.sources ? (own.later || []).filter((card) => offered(card) && !whereIs(own, card)) : [];
    return come.length ? { groups: own.groups.map((group, at) => (at ? group : { ...group, cards: [...group.cards, ...come.map((card) => ({ card, size: "M" }))] })) } : own;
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
  // Arrange's gear (#4852), at the right of the first group's title: out of the bar and with no word, as the owner chose.
  const stage = h("div", "home-stage");
  const gear = deps.arrange ? h("button", "nk-icon-action home-gear") : null;
  if (gear) {
    gear.type = "button";
    gear.id = "home-arrange";
    gear.hidden = true;
    stage.append(gear);
  }
  stage.append(groups);
  body.append(stage, arranger);
  pane.append(body);
  frameNode.append(pane);
  section.replaceChildren(frameNode);
  split.splitFrame(frameNode, { list: "table", words: () => ({ widen: "", narrow: "" }), onClose: () => {} }).set({ chosen: true });

  const when = (time) => whenOf(time, { lang: deps.lang(), clock: deps.clock() });

  let heard = "";
  function drawAttention({ total, parts: found, lost, read, cut }) {
    const words = t();
    const text = lost.length ? words.unread(lost.map((source) => words.sources[source]).join(", ")) : total ? words.need(total) : cut ? words.nothingRead : words.nothing;
    if (heard !== `${total} ${text}`) {
      heard = `${total} ${text}`;
      const lead = lost.length ? glyph("attention", "error") : total ? h("b", "home-count", String(total)) : cut ? glyph("attention", "quiet") : glyph("ready", "ok");
      said.replaceChildren(lead, " ", h("span", "", text));
    }
    const lead = !lost.length || !read ? "" : total ? words.inRead : words.nothingRead;
    const places = arrangement();
    parts.replaceChildren(...(lead ? [h("span", "home-lead", lead)] : []), ...found.map(({ id, count }) => {
      // A part whose card the person took off leads to its screen.
      if (!whereIs(places, Object.keys(WIDGETS).find((card) => WIDGETS[card].id === id))) {
        const away = link(words.parts[id](count), id === "notready" ? STATUS : APPROVALS, "text");
        away.classList.add("home-part");
        return away;
      }
      const node = button(words.parts[id](count), "jump", { kind: id, variant: "text" });
      node.classList.add("home-part");
      return node;
    }));
    parts.hidden = !parts.childNodes.length;
    // At its smallest Attention is its sum alone, and still says what was not read.
    parts.toggleAttribute("data-lead", Boolean(lead));
  }

  function rowNode(row, act) {
    const name = h("span", "home-row-name", h("b", "", row.title));
    if (row.chip) {
      name.append(" ", stateChip(doc, row.chip.state, row.chip.word));
    }
    const node = h("li", "home-row", h("div", "home-row-text", name, h("span", "home-row-line", row.line)), link(act, row.href, "outlined", row.title));
    node.dataset.key = row.key;
    return node;
  }

  function cardNode(card) {
    const words = t();
    const folded = folds.collapsed.includes(card.id);
    const lost = card.lost.length > 0;
    const inside = h("div", "nk-card-body");
    inside.id = `home-${card.id}-body`;
    inside.hidden = folded;
    // Nothing is said of what was not read: neither that it waits nor that it does not.
    // So is a list the API cut with none of the person's in what it checked.
    const unsure = !lost && card.cut && !card.count;
    const silent = (lost || unsure) && !card.rows.length;
    const under = h("span", "nk-card-summary", silent ? "" : folded && !lost && card.rows.length ? card.rows[0].title : words.subs[card.id](card.count));
    under.hidden = silent;
    const named = foldWords(doc, h("span", "nk-card-name", words.names[card.id]), under);
    const lead = lost ? glyph("attention", "error") : unsure ? glyph("attention", "quiet") : h("span", "home-count", String(card.count));
    const toggle = foldToggle(doc, { open: !folded, controls: inside.id, parts: [lead, named, ...(lost ? [stateChip(doc, "error", words.lost)] : [])] });
    Object.assign(toggle.dataset, { act: "fold", kind: card.id });
    const node = h("section", "nk-card home-card", h("div", "nk-card-head", h("h3", "nk-card-title", toggle)), inside);
    node.id = `home-${card.id}`;
    node.tabIndex = -1;
    node.toggleAttribute("data-collapsed", folded);
    if (lost) {
      const names = card.lost.map((source) => words.sources[source]).join(", ");
      inside.append(h("div", "home-lost", h("p", "", words.why(names)), ...(card.at ? [h("p", "home-quiet", words.lastRead(when(card.at)))] : []), button(words.retry, "retry", { kind: card.id })));
    }
    if (card.rows.length) {
      inside.append(h("ul", "home-rows", ...card.rows.map((row) => rowNode(row, card.id === "approvals" ? words.review : words.open))));
    }
    if (card.cut) {
      inside.append(h("p", "home-quiet home-cut", words.cut(card.cut.checked)));
    }
    if (card.rows.length || card.cut) {
      const all = link(words.all[card.id], card.id === "notready" ? STATUS : APPROVALS, "text");
      // Its card's own, so a redraw gives the focus back to it and never to another card's.
      all.dataset.kind = card.id;
      const foot = h("div", "home-foot", all);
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
      return id && h("section", "nk-card home-card", h("h3", "nk-card-title", t().names[id]), blank(id), blank(id));
    }, () => null);
  }

  // The groups in the person's order, each with its cards, cardOf(card) each (null: not drawn). A group with nothing to draw and
  // nothing to say is left out. Attention stays where it is on the page while its group does, so its words are heard once.
  let shells = new Map();
  function drawGroups({ groups: all }, cardOf, saysOf) {
    const kept = new Map();
    const shown = all.flatMap((group, at) => {
      const found = group.cards.flatMap(({ card, size }) => {
        const node = card === ATTENTION ? attention : cardOf(card);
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
    // The gear stands on the titles' line; with a group that has none, or no group, it takes a line of its own.
    stage.toggleAttribute("data-room", !shown.length || [...kept.values()].some((shell) => shell.title.hidden));
    arrange(groups, shown.length ? shown : [h("p", "home-quiet home-empty", all.some(({ cards }) => cards.length) ? t().away : t().empty)], shown.find((node) => node.contains(attention)));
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
    stage.hidden = board.arranging();
    if (board.arranging()) {
      return;
    }
    pane.setAttribute("aria-label", t().home);
    attention.setAttribute("aria-label", t().attention);
    if (!state.sources) {
      drawLoading();
      return;
    }
    const found = viewOf(state.sources, { lang: deps.lang(), when, projectName: deps.projectName });
    drawAttention(found.attention);
    const offered = offeredBy(state.sources);
    const nodes = new Map(found.cards.map((card) => [card.id, card]));
    drawGroups(arrangement(), (card) => {
      const drawn = Object.hasOwn(WIDGETS, card) && nodes.get(WIDGETS[card].id);
      return drawn ? cardNode(drawn) : null;
    }, (group) => saidOf(askedOf(group, found, offered)));
    body.inert = false;
    split.loading(frameNode, false);
  }
  const redraw = () => keepFocus(frameNode, draw);

  // ---- Arrange: the groups' board in the page's place, one step of the history, so a phone's back ends it as Done does.
  let leave = () => {};
  const board = groupBoard(arranger, {
    lang: deps.lang,
    cards: () => Object.keys(WIDGETS).filter(offeredBy(state.sources)),
    about: (card) => (offeredBy(state.sources)(card) ? { name: WIDGETS[card].id === "attention" ? t().attention : t().names[WIDGETS[card].id], line: t().reefs[WIDGETS[card].id], sizes: sizesOf(card) } : null),
    shipped: () => shippedOf("top", deps.lang(), offeredBy(state.sources)),
    starts: () => ["top", "side"].map((id) => ({ id, label: t().starts[id], layout: shippedOf(id, deps.lang(), offeredBy(state.sources)) })),
    now: () => held,
    change: (next) => {
      held = next;
      const offered = offeredBy(state.sources);
      const later = Object.keys(WIDGETS).filter((card) => !offered(card) && !whereIs(next.layout, card));
      own = next.own ? { groups: next.layout.groups, later } : null;
      if (whose) {
        keepGroups(whose, own, undefined, later);
      }
    },
    done: () => leave(),
  });
  // What is arranged, held still while the mode is on: a read that ends meanwhile changes nothing under the hand.
  let held = null;
  function arrangeCards() {
    if (!state.sources || board.arranging()) {
      return;
    }
    again();
    held = { layout: arrangement(), own: Boolean(own) };
    frameNode.toggleAttribute("data-arranging", true);
    board.start();
    leave = deps.layer(() => ended());
    draw();
    pane.scrollTop = 0;
    deps.retitle();
  }
  // here: the Home still shows, so the focus goes back to Arrange.
  function ended(here = true) {
    if (!board.arranging()) {
      return;
    }
    closeMenu();
    const focused = arranger.contains(doc.activeElement) || doc.activeElement === doc.body;
    board.stop();
    frameNode.removeAttribute("data-arranging");
    draw();
    deps.retitle();
    if (here && focused && !section.hidden && gear) {
      gear.focus();
    }
  }
  if (gear) {
    gear.addEventListener("click", arrangeCards);
  }

  // Every source at once, one read at a time.
  async function read() {
    state.live = { ...state.live, reading: true };
    deps.changed();
    if (!state.sources) {
      draw();
    }
    const names = Object.keys(PATHS);
    const answers = await Promise.all(names.map((name) => asked(deps.get, { url: PATHS[name] }, CHECK_FOR)));
    // A disabled person (#3333) is refused every read: the full screen says so, never a Home with nothing in it.
    const disabled = answers.find((found) => found.code === "UserDisabled");
    if (disabled) {
      // Nothing of what was read stays, in memory or in the hidden page.
      state.sources = null;
      leave();
      state.live = { updated: null, reading: false, failed: false };
      draw();
      deps.disabled(disabled);
      return;
    }
    const now = Date.now();
    const sources = Object.fromEntries(names.map((name, at) => [name, sourceOf(answers[at], state.sources && state.sources[name], now)]));
    const lost = Object.values(sources).some((each) => each.state === "lost");
    // Never under a finger that holds a control.
    await released(doc);
    state.sources = sources;
    state.live = { updated: lost ? state.live.updated : now, reading: false, failed: answers.some((found) => found.status === 401) ? "ended" : lost };
    redraw();
  }
  function load() {
    state.reading ??= read().finally(() => {
      state.reading = null;
      deps.changed();
    });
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
      const card = groups.querySelector(`#home-${kind}`);
      card.scrollIntoView({ block: "nearest" });
      card.focus({ preventScroll: true });
    } else if (act === "retry") {
      control.setAttribute("aria-busy", "true");
      load();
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
    refresh: load,
    // Opened, and opened again: read anew, over what it held.
    // Another screen takes its place, with an address or with none (a Reef from the menu): the mode ends with it.
    left: () => ended(false),
    open: () => {
      leave();
      again();
      load();
    },
    redraw: () => {
      if (!section.hidden) {
        redraw();
        board.redraw();
      }
    },
    declared: () => ({ ...(board.arranging() ? { title: t().arrange, line: t().home, back: t().back, arrow: true } : { title: "", line: "", back: "", arrow: false }), tabs: [], tab: "", actions: [], live: { ...state.live, on: deps.polls(), every: EVERY } }),
    back: () => leave(),
  };
}
