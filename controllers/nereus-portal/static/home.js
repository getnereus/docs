// The portal's Home (#4851, the approved mockup docs/specs/portal-pattern/home.html, arrangement A): what needs the person, and
// the screen the portal opens on. One group, "Needs you", of four pieces: Attention, which sums the others with a way to each, and
// the cards Approvals (the requests they may decide), Your requests (their own, answered in the last 7 days) and Not ready (the
// Nereids, and the Environments that failed). A card opens an item on its own screen and decides nothing.
//
// Everything is a GET with the person's own rights: approvals?decidable=true, approvals?mine=true, /v1/status and the Environments.
// A source is read, none or lost. None (a refusal, or a Reef not installed) draws nothing and nothing says so. Lost (no answer, or
// the server's failure) is said by its card and by Attention, which then claims nothing about it; what was read before stays, dated
// (NDS RL1). A card with nothing in it is not drawn.
//
// The pure part runs in node (test_home.mjs); homeScreen draws the section. Every text through textContent.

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

// ---- The screen.
// deps: { doc, section, split, icon(name), lang(), get(path) (the session's), clock() (Settings' { hour12 }), projectName(id), polls(), changed(), trail }.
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
  let layout = readLayout("home", ids);

  // The frame, drawn once: the item's pane alone, whose body is the page.
  const frameNode = h("div", "nk-split");
  frameNode.id = "home-split";
  const pane = h("section", "nk-pane-item");
  pane.id = "home-page";
  const body = h("div", "nk-item-body home-body");
  const title = h("h2", "home-group-title");
  // What Attention says stays one node, so a screen reader hears it when it changes, and only then.
  const attention = h("section", "nk-card home-attention");
  const said = h("p", "home-said");
  said.setAttribute("role", "status");
  const parts = h("div", "home-parts");
  attention.append(said, parts);
  const cards = h("div", "home-cards");
  body.append(title, attention, cards);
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
    parts.replaceChildren(...(lead ? [h("span", "home-lead", lead)] : []), ...found.map(({ id, count }) => {
      const node = button(words.parts[id](count), "jump", { kind: id, variant: "text" });
      node.classList.add("home-part");
      return node;
    }));
    parts.hidden = !parts.childNodes.length;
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
    const folded = layout.collapsed.includes(card.id);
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
    cards.replaceChildren(...ids.map((id) => h("section", "nk-card home-card", h("h3", "nk-card-title", t().names[id]), blank(id), blank(id))));
  }

  function draw() {
    title.textContent = t().group;
    pane.setAttribute("aria-label", t().home);
    attention.setAttribute("aria-label", t().attention);
    if (!state.sources) {
      drawLoading();
      return;
    }
    const found = viewOf(state.sources, { lang: deps.lang(), when, projectName: deps.projectName });
    drawAttention(found.attention);
    cards.replaceChildren(...found.cards.map(cardNode));
    body.inert = false;
    split.loading(frameNode, false);
  }
  const redraw = () => keepFocus(frameNode, draw);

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

  body.addEventListener("click", (event) => {
    const control = event.target.closest("button[data-act]");
    if (!control) {
      return;
    }
    const { act, kind } = control.dataset;
    if (act === "fold") {
      layout = { ...layout, collapsed: layout.collapsed.includes(kind) ? layout.collapsed.filter((id) => id !== kind) : [...layout.collapsed, kind] };
      keepLayout("home", layout);
      redraw();
    } else if (act === "jump") {
      const card = cards.querySelector(`#home-${kind}`);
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
    open: () => { load(); },
    redraw: () => !section.hidden && redraw(),
    declared: () => ({ title: "", line: "", back: "", arrow: false, tabs: [], tab: "", actions: [], live: { ...state.live, on: deps.polls(), every: EVERY } }),
    back() {},
  };
}
