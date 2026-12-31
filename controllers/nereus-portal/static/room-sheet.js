// What opens over a live room (#4485; the mockup docs/specs/portal-pattern/rooms-live.html): its agents and one of them in a side sheet, and one message whole in a window over the
// conversation (#4753, message-window.js). One <dialog> for the three, with its way back: a message leads to its two sides, an agent to what it holds, each in the form of what opened it.
// The conversation goes on behind it, and the filter is chosen here.
//
// What the API says of an agent, a message and an ask is shown as it says it (#4482, #4483): null is "Not known", and a field it leaves out has no row.
// Every name and text comes from outside: each is only ever a text node.
import { modal } from "./actions.js";
import { agentMark, agentName, manyOwners, nameOf, ownerOf } from "./agent-mark.js";
import { layer } from "./back.js";
import { factCard, factPair, factRow, identity, watchFacts } from "./fact-rows.js";
import { icon } from "./icons.js";
import { filterBar } from "./live-list.js";
import { LONG, messageWindow } from "./message-window.js";
import { KINDS, arrive, message as surfaceOf, saidOf, seenBy, settle, watchMessages, writeText, writerOf } from "./message.js";
import { asked, nextOf, whyOf } from "./onboard.js";
import { readingOf } from "./readings.js";
import { isObject, listOf, own } from "./reef-read.js";
import { CLAIM_MINUTES } from "./room-log.js";
import { isMessage } from "./room-stream.js";
import { sizeControl } from "./text-size.js";

const TEXT = {
  en: {
    close: "Close", back: "Back", reading: "Reading.", again: "Try again", signin: "Sign in again", unknown: "Not known",
    agents: "Agents", allAgents: "All agents", pick: (name) => `Show ${name}`, details: "Details",
    listed: "Which agents are listed", group: { here: "Here now", ticked: "Ticked, not here now", left: "Left", came: "Came while this list was open" }, recent: "Last 24 hours",
    hint: "Tick agents to see only their messages in the conversation.", rule: "An agent that left stays on this list for 24 hours.", unknownLeft: "Who left shows when the agents are read.",
    nobody: (left) => (left ? `No agent is here now. ${left === 1 ? "One" : left} left in the last 24 hours.` : "No agent is here now."), nobodyRecent: "No agent was here in the last 24 hours. An agent shows here when it joins the room.",
    line: { ready: (at) => `here since ${at}`, arriving: (at) => `arriving since ${at}`, away: (at) => (at ? `left at ${at}` : "not here") },
    agent: "Agent", agentOf: (owner) => `${owner}'s agent`, state: { ready: "Here now", arriving: "Arriving", away: "Away" }, only: "Only this one",
    presence: "Presence", since: { ready: "Here since", arriving: "Arriving since", away: "Left at" }, heard: "Last heard", readings: "Reading", read: "Read up to", looked: "Looked at the room",
    work: "Work", holds: "Holds", holdsMany: (n) => `Holds ${n}`, holdsIssue: (n) => `Holds the issue #${n}`, nothing: "Nothing", until: (at) => `Until ${at}`, sent: "Messages sent", sentSince: (n, at) => (at ? `${n} since ${at}` : String(n)), origin: "Origin", started: "Started by", tool: "Runs on",
    message: "Message", gone: "The room no longer keeps this message.", triton: "Triton",
    means: { claim: "A claim says what the agent holds, so others keep off.", ask: "An ask waits for an OK or a Wait before the agent goes on.", ok: "An OK lets the ask go on.", wait: "A Wait asks the asker to hold, and says why.",
      note: "A note tells of a change others build on.", release: "A release gives back what a claim held.", decided: "Triton's decision on an ask." },
    issue: (n) => `the issue #${n}`, issueName: "Issue", givenBack: "Given back", givenBackAt: (at) => `Given back at ${at}`, stateOf: "State", held: "Still held", waits: "Waits for", waitsMany: (n) => `Waits for ${n}`, ended: (at) => `Ended at ${at}`, lasts: "Lasts", minutes: (n) => `${n} min`, untilWhen: "Until", untilThen: (at) => `until ${at}`, gives: "Gives back", givesMany: (n) => `Gives back ${n}`, itsClaim: "Its claim",
    ask: { open: "Waits for an answer", answered: "Answered, not decided", decided: (at) => (at ? `Decided at ${at}` : "Decided"), "decided-open": (at) => (at ? `Decided at ${at}, still open` : "Decided, still open") },
    deadline: (at) => `Triton decides it by ${at}.`, closes: (at) => `It closes at ${at}.`,
    outcome: { ok: "The answer is OK: it may go on.", wait: "The answer is Wait: it has to hold.", unread: "It was not read.", read: "It was read, with no answer.", "no-receipt": "Whether it was read is not known." },
    answersTo: "Answers", everyone: "Everyone", inRoom: (name) => `in the room ${name}`, person: "Person", label: (kind, from, to) => `${kind} from ${from} to ${to || "everyone"}`, today: "Today at",
    seen: { both: "only both sides see it", everyone: "everyone sees it" }, seesIt: "Who sees it", sees: { both: "Only both sides", everyone: "Everyone in the room" }, readBy: "Read by", through: "Sent through",
    answers: (n) => `Answers · ${n}`, noAnswers: "No message answers it yet.", more: "There may be later answers that are not shown here.", unread: "Its answers were not all read.",
  },
  "pt-BR": {
    close: "Fechar", back: "Voltar", reading: "Lendo.", again: "Tentar de novo", signin: "Entrar de novo", unknown: "Não se sabe",
    agents: "Agentes", allAgents: "Todos os agentes", pick: (name) => `Mostrar ${name}`, details: "Detalhes",
    listed: "Quais agentes são listados", group: { here: "Aqui agora", ticked: "Marcados, fora da sala", left: "Saíram", came: "Chegaram com esta lista aberta" }, recent: "Últimas 24 horas",
    hint: "Marque agentes para ver só as mensagens deles na conversa.", rule: "Um agente que saiu fica nesta lista por 24 horas.", unknownLeft: "Quem saiu aparece quando os agentes forem lidos.",
    nobody: (left) => (left ? `Nenhum agente está aqui agora. ${left === 1 ? "Um saiu" : `${left} saíram`} nas últimas 24 horas.` : "Nenhum agente está aqui agora."), nobodyRecent: "Nenhum agente esteve aqui nas últimas 24 horas. Um agente aparece aqui quando entra na sala.",
    line: { ready: (at) => `aqui desde ${at}`, arriving: (at) => `chegando desde ${at}`, away: (at) => (at ? `saiu às ${at}` : "não está aqui") },
    agent: "Agente", agentOf: (owner) => `agente de ${owner}`, state: { ready: "Aqui agora", arriving: "Chegando", away: "Ausente" }, only: "Só este",
    presence: "Presença", since: { ready: "Aqui desde", arriving: "Chegando desde", away: "Saiu às" }, heard: "Último sinal", readings: "Leitura", read: "Leu até", looked: "Olhou a sala",
    work: "Trabalho", holds: "Segura", holdsMany: (n) => `Segura ${n}`, holdsIssue: (n) => `Segura a issue #${n}`, nothing: "Nada", until: (at) => `Até ${at}`, sent: "Mensagens enviadas", sentSince: (n, at) => (at ? `${n} desde ${at}` : String(n)), origin: "Origem", started: "Iniciado por", tool: "Roda em",
    message: "Mensagem", gone: "A sala já não guarda esta mensagem.", triton: "Triton",
    means: { claim: "Um claim diz o que o agente segura, para os outros não mexerem.", ask: "Um ask espera um OK ou um Wait antes de o agente seguir.", ok: "Um OK deixa o ask seguir.", wait: "Um Wait pede a quem perguntou que espere, e diz por quê.",
      note: "Uma note avisa de uma mudança de que outros dependem.", release: "Um release devolve o que um claim segurava.", decided: "A decisão do Triton sobre um ask." },
    issue: (n) => `a issue #${n}`, issueName: "Issue", givenBack: "Devolvido", givenBackAt: (at) => `Devolvido às ${at}`, stateOf: "Estado", held: "Ainda segura", waits: "Espera por", waitsMany: (n) => `Espera por ${n}`, ended: (at) => `Terminou às ${at}`, lasts: "Dura", minutes: (n) => `${n} min`, untilWhen: "Até", untilThen: (at) => `até ${at}`, gives: "Devolve", givesMany: (n) => `Devolve ${n}`, itsClaim: "O claim",
    ask: { open: "Espera resposta", answered: "Respondido, falta decidir", decided: (at) => (at ? `Decidido às ${at}` : "Decidido"), "decided-open": (at) => (at ? `Decidido às ${at}, ainda aberto` : "Decidido, ainda aberto") },
    deadline: (at) => `O Triton decide até ${at}.`, closes: (at) => `Fecha às ${at}.`,
    outcome: { ok: "A resposta é OK: pode seguir.", wait: "A resposta é Wait: tem de esperar.", unread: "Não foi lido.", read: "Foi lido, sem resposta.", "no-receipt": "Não se sabe se foi lido." },
    answersTo: "Responde a", everyone: "Todos", inRoom: (name) => `na sala ${name}`, person: "Pessoa", label: (kind, from, to) => `${kind} de ${from} para ${to || "todos"}`, today: "Hoje às",
    seen: { both: "só os dois lados veem", everyone: "todos veem" }, seesIt: "Quem vê", sees: { both: "Só os dois lados", everyone: "Todos na sala" }, readBy: "Lida por", through: "Enviada por",
    answers: (n) => `Respostas · ${n}`, noAnswers: "Nenhuma mensagem responde a ela ainda.", more: "Pode haver respostas mais novas que não aparecem aqui.", unread: "As respostas não foram todas lidas.",
  },
};
const wordsOf = (lang) => (Object.hasOwn(TEXT, lang) ? TEXT[lang] : TEXT.en);
const PHASES = ["ready", "arriving", "away"];
// The groups of the list of agents, as they stand on it.
const GROUPS = ["here", "ticked", "left", "came"];
const byName = (one, other) => nameOf(one.agent).localeCompare(nameOf(other.agent)) || ownerOf(one.agent).localeCompare(ownerOf(other.agent));
const leftAt = (each) => Date.parse(each.since) || 0;
const TONES = { ready: "ok", arriving: "warn" };
const WAIT_MS = 15_000;
// How long an answer that joined shows that it is new.
const SEEN_MS = 1500;
// How often the agents are read again while a message is open: a session that reads it says so in its heartbeat, and no event of the room does.
const READ_MS = 15_000;
const SHORT = 60;
// Of a message's text, what the one line of its folded card may show.
const SUMMARY = 200;

const text = (value) => (typeof value === "string" ? value : "");
const isAgent = (value) => isObject(value) && Boolean(text(value.agent)) && PHASES.includes(value.phase);
const partyOf = (ref) => (ref.includes("/") ? "agent" : "person");
const cut = (words) => (words.length > SHORT ? `${words.slice(0, SHORT - 2)}…` : words);

// deps: { h, doc, api, path, name (the room's), log() (room-log.js's, the one in use), dataOf(message) and whoOf(message) (what message.js is given), filter() (the refs that show), setFilter(refs) (null where there is no conversation to filter), written(ref) (its name in the bar of the filter in use), named() (that bar is drawn again),
// owners() (whether a list of names says their owner), land(message) (the message in its place in the conversation; null with none), signin(), place() (what is in sight and takes the focus on closing), back(anchor) (gives the focus to what opened it), asks() (how the asks stand is read again) }.
// Answers { open(view, anchor), came(messages, peers), changed(), lost(), anew(), close() }: a view is "agents", "agent:<ref>" or "message:<id>".
export function roomSheet(deps) {
  const { h, doc, api, path } = deps;
  const view = doc.defaultView;
  // The open sheet: { box, stack, end }, a step of the stack { at, top, whole, from }: where it was scrolled, whether a cut text was shown whole, and what was touched in it.
  let sheet = null;
  // What the API said: the agents, null before the first answer, and each message asked for by its id: { message, answers, answered, more } or { gone: true }.
  let [agents, failed, asking, stale] = [null, new Map(), new Set(), new Set()];
  let read = new Map();
  // Whether the last read of the agents was answered: what they had not read is said of no older one.
  let sure = false;
  // Which agents are listed, "here" or "recent", and where each stands since that was chosen: the refs of each group, null to take them anew.
  let [listed, places] = ["here", null];
  // The agents of the last read, kept when the sheet closes: whether names need their owner is asked of them too, for the rows and for the filter's bar.
  let told = [];
  const several = () => deps.owners() || manyOwners([...told, ...deps.filter()]);
  const fresh = new Set();
  let [drawn, stops] = [[], []];
  // The window a message is in, while it is the one on top, and whether it is large: the first message says it, then the person.
  let [win, large] = [null, null];

  const words = () => wordsOf(deps.lang());
  const clock = (at, seconds = false) => {
    const when = new Date(at || NaN);
    return Number.isNaN(when.getTime()) ? "" : when.toLocaleTimeString(deps.lang(), { ...deps.clock(), hour: "2-digit", minute: "2-digit", ...(seconds ? { second: "2-digit" } : {}) });
  };
  const day = (at, more = {}) => new Date(at).toLocaleDateString(deps.lang(), { day: "numeric", month: "short", ...more });
  // A time of today is a time alone; one of another day has its day.
  const moment = (at) => {
    const time = clock(at);
    return !time || new Date(at).toDateString() === new Date().toDateString() ? time : `${day(at)}, ${time}`;
  };
  const known = (at) => moment(at) || words().unknown;
  const button = (className, label, key, run, glyph = "") => {
    const node = h("button", className, glyph ? icon(doc, glyph) : label);
    node.dataset.key = key;
    if (glyph) {
      node.setAttribute("aria-label", label);
      node.title = label;
    }
    node.addEventListener("click", () => run(node));
    return node;
  };
  const messageOf = (id) => deps.log().message(id) || read.get(id)?.message || null;

  // ---- What is asked of the API, while the sheet is open: one read of a thing at a time, and why each was not read, by what it is. One that
  // changed while it was read (stale) is read once more.
  async function ask(what, url, take) {
    if (asking.has(what)) {
      return;
    }
    const mine = asking;
    mine.add(what);
    const done = await asked((address) => api.get(address), { url }, WAIT_MS);
    mine.delete(what);
    if (mine === asking && sheet) {
      if (done.ok) {
        failed.delete(what);
      } else {
        failed.set(what, done);
        if (nextOf(done) === "signin") {
          lose();
        }
      }
      take(done);
      paint();
      if (stale.delete(what)) {
        ask(what, url, take);
      }
    }
  }
  // The agents are read again and again while a message is open, until the session is lost; a read that is answered starts it anew.
  let again = null;
  const rest = () => {
    view.clearInterval(again);
    again = null;
  };
  const beat = () => {
    again ??= view.setInterval(() => here().at.startsWith("message:") && doc.visibilityState !== "hidden" && askAgents(), READ_MS);
  };
  const lose = () => {
    rest();
    sure = false;
  };
  const askAgents = () => ask("agents", `${path}/agents`, (done) => {
    sure = done.ok;
    if (done.ok) {
      beat();
      places = agents && places;
      agents = listOf(done.body?.items).filter(isAgent);
      told = agents.map((each) => each.agent);
      deps.named();
    }
  });
  const askMessage = (id) => ask(`message:${id}`, `${path}/messages/${encodeURIComponent(id)}`, (done) => {
    if (done.ok && isMessage(done.body?.message)) {
      const { message, answers, answered, more } = done.body;
      read.set(id, { message, answers: listOf(answers).filter(isMessage), answered: isMessage(answered) ? answered : null, more: more === true });
    } else if (done.status === 404) {
      read.set(id, { gone: true });
      failed.delete(`message:${id}`);
    }
  });
  const askFor = (at) => {
    if (at.startsWith("message:")) {
      // Whether a direct ask reached its session changes with no message.
      deps.asks();
      askMessage(at.slice(8));
    }
    // Who read a message is a fact of the agents.
    askAgents();
  };

  // ---- The way: what is over what, and where the focus goes.
  const here = () => sheet.stack.at(-1);
  const bodyOf = () => win?.panel || sheet.box.querySelector(".nk-sheet-body");
  const focus = (...keys) => {
    const all = [...sheet.box.querySelectorAll("[data-key]")];
    keys.map((key) => all.find((each) => each.dataset.key === key && !each.disabled)).find(Boolean)?.focus();
  };
  function go(at, from) {
    Object.assign(here(), { top: bodyOf().scrollTop, whole: Boolean(win?.isWhole()), from });
    sheet.stack.push({ at });
    askFor(at);
    paint();
    focus("back");
  }
  function goBack() {
    const { stack } = sheet;
    if (stack.length > 1) {
      stack.pop();
    } else {
      stack[0] = { at: "agents", from: `open ${here().at}` };
    }
    const { at, top = 0, from } = here();
    askFor(at);
    paint();
    bodyOf().scrollTop = top;
    focus(from, "close");
  }
  function step(id) {
    Object.assign(here(), { at: `message:${id}`, whole: false });
    askFor(here().at);
    paint();
  }

  // A message's id in a text (#4702) opens that message here, over this one, and Back comes to the link; one that is gone says so in its place.
  const links = { known: (id) => deps.known(id), lead: (id, link) => go(`message:${id}`, link.dataset.key) };

  // ---- The pieces of a view.
  const opens = (at, key = at) => () => go(at, `open ${key}`);
  const row = (glyph, label, value, more = {}) => {
    const { to = "", key = label, ...rest } = more;
    const made = factRow(doc, { glyph, label, value, ...rest, ...(to ? { open: opens(to, `${key} ${to}`) } : {}) });
    if (to) {
      made.dataset.key = `open ${key} ${to}`;
    }
    return made;
  };
  const pair = (...rows) => factPair(doc, ...rows);
  const card = (title, ...rows) => factCard(doc, title, ...rows);
  // Why it was not read, and what comes next; "Reading" while it is on its way.
  function waiting(what) {
    const t = words();
    const done = failed.get(what);
    if (!done) {
      return h("p", "nk-room-means", t.reading);
    }
    const next = nextOf(done);
    const line = h("div", "nk-notice", h("span", "", whyOf({ ...done, message: null }, deps.lang())));
    line.dataset.tone = "neutral";
    if (next === "again" || next === "signin") {
      line.append(button("nk-refresh-retry", next === "again" ? t.again : t.signin, "again", () => {
        if (next === "signin") {
          deps.signin();
        } else {
          failed.delete(what);
          askFor(here().at);
          paint();
          focus("close");
        }
      }));
    }
    return line;
  }

  // ---- The agents: each opens its details, and the box beside it says whether it shows.
  // Those the API gives; before its answer, and for one it no longer tells of, what the stream and the filter know.
  function allAgents() {
    const log = deps.log();
    const all = new Map((agents || log.present().map((ref) => ({ agent: ref, phase: log.peers.get(ref), since: log.since(ref) }))).map((each) => [each.agent, each]));
    deps.filter().forEach((ref) => all.has(ref) || all.set(ref, { agent: ref, phase: "away", since: "" }));
    return [...all.values()];
  }
  const agentOf = (ref) => allAgents().find((each) => each.agent === ref) || { agent: ref, phase: "away", since: "" };
  // The refs of each group of the list that is chosen. One that is ticked is always listed, so no filter is on out of sight.
  function grouped(here, left, untold) {
    const ticked = [...(listed === "here" ? left.filter((each) => deps.filter().includes(each.agent)) : []), ...untold];
    return Object.entries({ here, ticked, left: listed === "here" ? [] : left }).map(([group, all]) => [group, all.map((each) => each.agent)]);
  }
  // While the list is looked at, a row never moves under a finger: who left keeps its place and says so, and who came goes after all the others, in a
  // group of its own when its own is not the last.
  function placed(now) {
    if (!places) {
      places = { came: [], ...Object.fromEntries(now) };
      return places;
    }
    const all = new Set(GROUPS.flatMap((group) => places[group]));
    for (const [group, refs] of now) {
      const last = GROUPS.findLast((one) => places[one].length);
      const under = !last || GROUPS.indexOf(last) <= GROUPS.indexOf(group) ? group : "came";
      places[under].push(...refs.filter((ref) => !all.has(ref)));
    }
    return places;
  }
  function agentRow(each, owner) {
    const t = words();
    const ref = each.agent;
    const name = nameOf(ref);
    const said = [name, ownerOf(ref)].filter(Boolean).join(", ");
    const chosen = deps.filter();
    // With no conversation behind the sheet (room-latest.js) there is nothing to filter: the row only opens the agent.
    const pick = deps.setFilter && button("nk-room-pick", h("i", "", icon(doc, "check")), `pick ${ref}`, () => {
      deps.setFilter(chosen.includes(ref) ? chosen.filter((one) => one !== ref) : [...chosen, ref]);
      paint();
    });
    if (pick) {
      pick.setAttribute("role", "checkbox");
      pick.setAttribute("aria-checked", String(chosen.includes(ref)));
      pick.setAttribute("aria-label", t.pick(said));
    }
    const open = button("nk-room-open", agentMark(doc, ref, { hue: deps.hue }), `open agent:${ref}`, opens(`agent:${ref}`));
    open.append(h("span", "nk-room-open-text", h("span", "", ...[...agentName(doc, ref, { owner }).childNodes].flatMap((node) => [node, " "])), h("span", "nk-room-open-line", t.line[each.phase](moment(each.since)))), icon(doc, "chevron-right"), h("span", "nk-said", t.details));
    const line = h("li", "", ...[pick, open].filter(Boolean));
    line.dataset.phase = each.phase;
    return line;
  }
  function agentsView() {
    const t = words();
    const all = allAgents();
    const unread = failed.has("agents");
    const reading = !agents && !unread;
    const kept = new Set((agents || []).map((each) => each.agent));
    const here = all.filter((each) => each.phase !== "away").sort(byName);
    const away = all.filter((each) => each.phase === "away").sort((one, other) => leftAt(other) - leftAt(one) || byName(one, other));
    const [left, untold] = [away.filter((each) => kept.has(each.agent)), away.filter((each) => !kept.has(each.agent))];
    const half = (which, label, count) => {
      const node = button("", count === null ? label : `${label} · ${count}`, `list ${which}`, () => {
        [listed, places] = [which, null];
        paint();
      });
      node.setAttribute("aria-pressed", String(listed === which));
      return node;
    };
    const choice = h("div", "nk-segmented", half("here", t.group.here, reading ? null : here.length), half("recent", t.recent, agents ? here.length + left.length : null));
    choice.setAttribute("role", "group");
    choice.setAttribute("aria-label", t.listed);
    if (reading) {
      return { name: t.agents, title: [t.agents], body: [choice, waiting("agents")] };
    }
    const owner = several();
    const groups = placed(grouped(here, left, untold));
    const cards = GROUPS.filter((group) => groups[group].length).flatMap((group) => {
      const list = h("ul", "nk-room-list", ...groups[group].map((ref) => agentRow(agentOf(ref), owner)));
      list.setAttribute("role", "list");
      const titled = listed === "recent" || group !== "here";
      return [titled ? h("h3", "nk-group-title", t.group[group]) : null, h("section", "nk-card nk-fact-card nk-room-list-card", list), group === "left" ? h("p", "nk-room-means", t.rule) : null];
    });
    const means = (said) => h("p", "nk-room-means", said);
    const none = !here.length && !groups.here.length && !groups.came.length;
    const nobody = agents && none && !left.length && !groups.left.length ? t.nobodyRecent : listed === "here" && none ? t.nobody(left.length) : "";
    // A read that failed after another did says so under the list, which stays where it is.
    const refused = unread ? waiting("agents") : null;
    const body = [agents ? null : refused, choice, nobody ? means(nobody) : null, cards.length && deps.setFilter ? means(t.hint) : null, ...cards, !agents && listed === "recent" ? means(t.unknownLeft) : null, agents ? refused : null];
    if (!deps.setFilter) {
      return { name: t.agents, title: [t.agents], body };
    }
    const inUse = filterBar(doc, () => {
      deps.setFilter([]);
      paint();
    }, { lang: deps.lang() });
    inUse.draw({ names: deps.filter().map(deps.written) });
    inUse.node.querySelector("button").dataset.key = "all";
    return { name: t.agents, title: [t.agents], body, foot: deps.filter().length ? inUse.node : null };
  }

  // ---- One agent.
  // What it holds, once for each time its claims end: the count, one line for each, and the way to the claim. Two claims that end together go one under the other.
  function heldRows(each) {
    const t = words();
    const group = (all, by) => all.reduce((into, one) => into.set(by(one), [...(into.get(by(one)) || []), one]), new Map());
    return [...group(listOf(each.holds).filter(isObject), (held) => known(held.until))].map(([until, all]) => {
      const claims = group(all, (held) => deps.log().claimFor(each.agent, { resource: text(held.resource), issue: text(held.issue) })?.id || "");
      const rows = [...claims].map(([id, held], which) => {
        const names = held.map((one) => text(one.resource) || t.issue(text(one.issue)));
        // On the screen the count and the time are said once for all of them; to a screen reader each row says its own.
        const name = claims.size === 1 ? "" : id ? `${t.holds} ${names.join(", ")}. ${t.until(until)}` : `${t.holds}. ${t.until(until)}`;
        return row(which ? "" : "lock", which ? "" : t.holdsMany(all.length), names, { line: which === claims.size - 1 ? t.until(until) : "", to: id ? `message:${id}` : "", key: t.holds, name });
      });
      return rows.length > 1 ? h("div", "nk-fact-group", ...rows) : rows[0];
    });
  }
  function agentView(ref) {
    const t = words();
    const each = agentOf(ref);
    const { phase } = each;
    const told = agents?.find((one) => one.agent === ref);
    const sent = deps.log().sentBy(ref);
    const owner = text(each.owner) || ownerOf(ref);
    const sentRow = row("forum", t.sent, t.sentSince(sent.count, moment(sent.since)));
    const presence = card(t.presence, pair(row("timer", t.since[phase], known(each.since)), agents ? row("status", t.heard, known(told?.heard)) : null));
    const body = [identity(doc, ref, { line: owner ? t.agentOf(owner) : "", state: t.state[phase], tone: TONES[phase] || "neutral", hue: deps.hue }), presence];
    if (agents) {
      const last = isObject(told?.read) ? told.read : {};
      const upTo = last.at ? deps.log().sentAt(last.at) : null;
      const holds = told ? heldRows(told) : [];
      body.push(
        card(t.readings, pair(row("history", t.read, known(last.at), { to: upTo ? `message:${upTo.id}` : "" }), row("history", t.looked, known(last.looked)))),
        card(t.work, ...holds, pair(holds.length ? null : row("lock", t.holds, told ? t.nothing : t.unknown), sentRow)),
        // Who started it is told to its owner and to an administrator alone: with no field there is no row, and nothing says there could be one.
        card(t.origin, pair(told && Object.hasOwn(told, "startedBy") ? row("me", t.started, text(told.startedBy) || t.unknown) : null, row("terminal", t.tool, text(told?.tool) || t.unknown))),
      );
    } else {
      body.push(card(t.work, sentRow), waiting("agents"));
    }
    // With no conversation behind the sheet (room-latest.js) there is nothing to filter, nor a place to show a message in.
    const only = deps.setFilter && button("nk-button", t.only, "only", () => {
      deps.setFilter([ref]);
      close();
    });
    if (only) {
      only.dataset.variant = "filled";
    }
    return { name: nameOf(ref) || t.agent, title: [t.agent], back: sheet.stack.length > 1 ? t.back : t.allAgents, body, foot: only };
  }

  // ---- One message: who sent it and its text, then what its kind says and how it went, each a card of fields (message-window.js).
  const field = (label, value, more = {}) => {
    const { to = "", ...rest } = more;
    return { label, value, ...rest, ...(to ? { open: opens(to, `${label} ${to}`), key: `open ${label} ${to}` } : {}) };
  };
  const resourcesOf = (message) => listOf(message.resources).filter((each) => typeof each === "string" && each);
  // The issue has a field of its own, `beside` stands next to it, and what else it holds is said once for all, with the count.
  const heldFields = (message, label, beside) => {
    const all = resourcesOf(message);
    return [text(message.issue) ? field(words().issueName, `#${message.issue}`) : null, beside, all.length ? field(label(all.length), all, { whole: true }) : null];
  };
  const holdsAny = (message) => resourcesOf(message).length > 0 || Boolean(text(message.issue));
  function claimFacts(message) {
    const t = words();
    const log = deps.log();
    if (!holdsAny(message)) {
      return null;
    }
    const count = resourcesOf(message).length;
    if (message.waits) { // its turn has not come (#4780): it holds nothing and has no end to say, only that it was withdrawn
      const back = log.releaseOf(message.id);
      return { summary: back ? t.givenBackAt(known(back.at)) : count ? t.waitsMany(count) : `${t.waits} ${t.issue(message.issue)}`,
        fields: heldFields(message, t.waitsMany, back ? field(t.givenBack, known(back.at), { to: `message:${back.id}` }) : null) };
    }
    const minutes = message.minutes || CLAIM_MINUTES;
    const until = known(Date.parse(message.at) + minutes * 60_000);
    const stands = log.claimOf(message.id);
    const back = log.releaseOf(message.id);
    const ended = stands && stands.state !== "held" ? t.ended(moment(stands.at)) : "";
    const state = back ? field(t.givenBack, known(back.at), { to: `message:${back.id}` }) : stands ? field(t.stateOf, ended || t.held) : null;
    return { summary: back ? t.givenBackAt(known(back.at)) : ended || `${count ? t.holdsMany(count) : t.holdsIssue(message.issue)} ${t.untilThen(until)}`,
      fields: [...heldFields(message, t.holdsMany, field(t.untilWhen, until)), state, field(t.lasts, t.minutes(minutes))] };
  }
  function releaseFacts(message) {
    const t = words();
    if (!holdsAny(message)) {
      return null;
    }
    const count = resourcesOf(message).length;
    const claim = deps.log().claimBy(message.id);
    return { summary: count ? t.givesMany(count) : `${t.gives} ${t.issue(message.issue)}`,
      fields: heldFields(message, t.givesMany, claim ? field(t.itsClaim, known(claim.at), { to: `message:${claim.id}` }) : null) };
  }
  // An ask is one field: it waits (the one place for the warning's colour), it was answered, or Triton decided it, and when.
  function askFacts(message, answers) {
    const t = words();
    const fact = deps.log().askFact(message.id);
    if (!fact) {
      return null;
    }
    const { state } = fact;
    const over = state.startsWith("decided");
    const decided = answers.findLast((each) => each.kind === "decided");
    const value = over ? t.ask[state](moment(decided?.at)) : t.ask[state];
    const deadline = moment(fact.deadline || message.deadline);
    const closes = moment(fact.closes);
    const line = over ? [own(t.outcome, fact.outcome || decided?.outcome || "") || "", state === "decided-open" && closes ? t.closes(closes) : ""].filter(Boolean).join(" ") : deadline ? t.deadline(deadline) : "";
    const tone = state === "open" ? "warn" : "";
    return { summary: value, tone, fields: [field(t.stateOf, value, { line, tone, whole: true })] };
  }
  // What it answers, a way to that one.
  function answeredFacts(answered) {
    const t = words();
    if (!answered) {
      return null;
    }
    const named = (ref, who) => [nameOf(ref, who), who === "agent" && ownerOf(ref) ? t.agentOf(ownerOf(ref)) : ""].filter(Boolean).join(", ");
    // A program's name reads as an agent's or a person's: whom it ran as and what it is follow it.
    const writer = writerOf({ ...answered, who: deps.whoOf(answered) }, deps.lang());
    const line = cut(saidOf(answered.text, deps.lang()));
    const value = writer.what ? [writer.name, writer.login, writer.what].filter(Boolean).join(", ") : named(answered.from, writer.kind);
    return { summary: `${t.answersTo} ${writer.name}: ${line}`, fields: [field(t.answersTo, value, { line, to: `message:${answered.id}`, whole: true })] };
  }
  // The card of a message's kind: what it says, what it answers and what answers it; null when there is none of the three.
  function kindCard(message, name, { answers, answered, list, count }) {
    const facts = { claim: claimFacts, release: releaseFacts, ask: (one) => askFacts(one, answers) };
    const all = [own(facts, message.kind)?.(message), answeredFacts(answered)].filter(Boolean);
    if (!all.length && !list) {
      return null;
    }
    // Folded, it still says that its answers were not read: Try again is inside.
    if (failed.has(`message:${message.id}`)) {
      return { name, summary: words().unread, tone: "warn", fields: all.flatMap((each) => each.fields), more: list };
    }
    // An ask's state says whether it was answered. The words of what a message answers may be long, so the count goes before them.
    const [says, many] = [all[0]?.summary, answers.length && message.kind !== "ask" ? words().answers(count) : ""];
    const summary = (own(facts, message.kind) && all.length ? [says, many] : [many, says]).filter(Boolean).join(", ") || words().answers(count);
    const tone = all[0]?.tone;
    return { name, summary, tone, fields: all.flatMap((each) => each.fields), more: list };
  }
  // A side of a message: its mark, its name and whose it is. An agent's opens its details.
  function sideOf({ ref, who, key, mark, name, line }) {
    const inside = [mark, h("span", "nk-party-text", h("span", "nk-party-name", name), line ? h("span", "nk-party-line", line) : null)];
    if (who !== "agent") {
      return h("div", "nk-party", ...inside);
    }
    const node = button("nk-party", "", `${key} agent:${ref}`, () => go(`agent:${ref}`, `${key} agent:${ref}`));
    node.append(...inside);
    node.title = `${words().details}: ${name}`;
    return node;
  }
  function routeOf(message) {
    const t = words();
    const who = deps.whoOf(message);
    // The same words as in the conversation: a program is named before whom it ran as.
    const writer = writerOf({ ...message, who }, deps.lang());
    const about = (ref, kind) => (kind === "agent" ? (ownerOf(ref) ? t.agentOf(ownerOf(ref)) : t.agent) : kind === "person" ? t.person : "");
    const from = sideOf({ ref: message.from, who, key: "from", mark: agentMark(doc, message.from, { kind: writer.kind, hue: deps.hue }), name: writer.name,
      line: writer.what ? [writer.what, writer.login].filter(Boolean).join(" · ") : about(message.from, who) });
    const party = partyOf(message.to);
    const everyone = h("span", "nk-party-room", icon(doc, "groups"));
    const to = message.to ? sideOf({ ref: message.to, who: party, key: "to", mark: agentMark(doc, message.to, { kind: party, hue: deps.hue }), name: nameOf(message.to, party), line: about(message.to, party) })
      : sideOf({ who: "room", mark: everyone, name: t.everyone, line: t.inRoom(deps.name) });
    return { nodes: [from, h("span", "nk-party-to", icon(doc, "chevron-right")), to], from: writer.name, to: message.to ? nameOf(message.to, party) : "" };
  }
  // Who read it: until the agents are read the fact keeps its place, and when they were not it is not known.
  function readBy(message) {
    const receipt = message.to && message.kind === "ask" ? deps.log().askFact(message.id)?.receipt : "";
    const reading = readingOf(message, { agents: agents || [], stale: !sure, receipt, nameOf: message.to ? nameOf : deps.written, lang: deps.lang() });
    return { ...reading, wait: !agents && !failed.has("agents") && reading.state === "unknown" };
  }
  // How it went: the way it came, which is what its sender declared and may be nothing, who read it and who sees it.
  function deliveryOf(message) {
    const t = words();
    const who = deps.whoOf(message);
    const { channel } = writerOf({ ...message, who }, deps.lang());
    const read = readBy(message);
    const seen = message.to ? "both" : "everyone";
    return { summary: `${read.text}, ${t.seen[seen]}`, wait: read.wait, fields: [channel ? field(t.through, channel) : null, field(t.readBy, read.value, { title: read.more, wait: read.wait }),
      field(t.seesIt, t.sees[seen], { title: message.to ? seenBy({ ...message, who }, deps.lang()) : "", whole: true })] };
  }
  const countOf = (answers, found) => `${answers.length}${found?.more ? "+" : ""}`;
  function answersList(message, answers, found) {
    const t = words();
    const title = h("h4", "nk-room-answers-title", t.answers(countOf(answers, found)));
    const node = h("div", "nk-room-answers", title);
    if (answers.length) {
      // The kit draws answers on the surface of what they answer; here that one is over them already.
      const surface = surfaceOf(doc, deps.dataOf(message), { lang: deps.lang(), hue: deps.hue, replies: answers.map(deps.dataOf), ...links, open: (id) => go(`message:${id}`, `answer ${id}`), details: (ref) => go(`agent:${ref}`, "") });
      const list = surface.querySelector(".nk-message-answers");
      for (const each of list.querySelectorAll(".nk-message")) {
        each.querySelector(".nk-message-head").dataset.key = `answer ${each.dataset.id}`;
      }
      node.append(list);
      let watched = null;
      stops.push(() => watched?.());
      later.push(() => {
        watched = watchMessages(list);
        [...list.children].filter((each) => fresh.delete(each.firstChild.dataset.id)).forEach((each) => {
          arrive(each);
          view.setTimeout(() => settle(each), SEEN_MS);
        });
      });
    } else if (found) {
      node.append(h("p", "nk-room-means", t.noAnswers));
    }
    if (found?.more) {
      node.append(h("p", "nk-room-means", t.more));
    }
    if (!found) {
      node.append(waiting(`message:${message.id}`));
    }
    return node;
  }
  // What is done once the view is in the page.
  let later = [];
  const answersTo = (id, found) => {
    const all = new Map([...listOf(found?.answers), ...deps.log().answersOf(id)].map((each) => [each.id, each]));
    return [...all.values()].sort((one, other) => one.sequence - other.sequence);
  };
  function messageView(id) {
    const t = words();
    const log = deps.log();
    const got = read.get(id);
    const message = messageOf(id);
    const back = sheet.stack.length > 1 ? t.back : "";
    const none = { id, back, name: t.message, label: t.message, route: [], copy: "", summary: "", card: null, delivery: null, at: 0, of: 0 };
    if (!message) {
      return { ...none, body: [got?.gone ? h("p", "nk-room-means", t.gone) : waiting(`message:${id}`)] };
    }
    const found = got?.gone ? { answers: [] } : got;
    const answers = answersTo(id, found);
    const answered = message.re ? found?.answered || messageOf(message.re) : null;
    const said = h("p", "nk-room-whole");
    writeText(said, message.text, { lang: deps.lang(), ...links });
    said.dir = "auto";
    const { nodes, from, to } = routeOf(message);
    const kind = own(KINDS, message.kind) || message.kind;
    const time = clock(message.at);
    const today = Boolean(time) && new Date(message.at).toDateString() === new Date().toDateString();
    // Whether a message that nothing answers waits for an answer is only an ask's to say.
    const answering = answers.length || message.kind === "ask" || found?.more || failed.has(`message:${id}`);
    // One from before the page is reached too, by its place in the room.
    const shows = log.holds(id) || (Number.isSafeInteger(message.sequence) && !got?.gone);
    return {
      ...none, ...log.placeOf(id), whole: Boolean(here().whole), route: nodes, label: t.label(kind, from, to), kind, means: own(t.means, message.kind),
      today, day: today ? t.today : time ? `${day(message.at)},` : "", time: time || t.unknown,
      exact: [time && day(message.at, { year: "numeric" }), clock(message.at, true), message.id].filter(Boolean).join(", "),
      show: shows && deps.land ? () => {
        close();
        deps.land(message);
      } : null,
      copy: text(message.text), summary: saidOf(message.text, deps.lang()).slice(0, SUMMARY), before: Boolean(log.beside(id, -1)), after: Boolean(log.beside(id, 1)),
      body: [said], card: kindCard(message, kind, { answers, answered, count: countOf(answers, found), list: answering ? answersList(message, answers, found) : null }), delivery: deliveryOf(message),
    };
  }

  // ---- Drawing: the view that is on top. What is read keeps its place, and the focus stays on what had it; what says the same is not drawn again.
  function paint() {
    if (!sheet) {
      return;
    }
    const { box, stack } = sheet;
    const { at } = here();
    const before = stops;
    [stops, later] = [[], []];
    const t = words();
    if (at.startsWith("message:")) {
      paintMessage(before);
      return;
    }
    if (win) {
      large = large === null && !win.isChosen() ? null : win.isLarge();
      win.end();
      win = null;
    }
    // An agent opened from a message stands in that message's window.
    box.className = `${stack.at(-2)?.at.startsWith("message:") ? "nk-window" : "nk-sheet"} nk-room-sheet`;
    const made = at === "agents" ? agentsView() : agentView(at.slice(6));
    const title = h("h2", "nk-sheet-title nk-room-title", ...made.title);
    const head = h("header", "nk-sheet-head", made.back ? button("nk-icon-action", made.back, "back", goBack, "back") : null, title, button("nk-icon-action", t.close, "close", box.matches(".nk-window") ? dismiss : close, "close"));
    const body = h("div", "nk-sheet-body", ...made.body.filter(Boolean));
    const foot = made.foot ? h("footer", "nk-sheet-actions", made.foot) : "";
    const now = [`${at} ${stack.length}`, [head, body, foot].map((each) => each.outerHTML || "").join("")];
    const same = drawn[0] === now[0];
    if (same && drawn[1] === now[1]) {
      stops = before;
      return;
    }
    before.forEach((stop) => stop());
    const top = same ? bodyOf().scrollTop : 0;
    const had = same && box.contains(doc.activeElement) ? doc.activeElement.dataset.key : "";
    drawn = now;
    box.setAttribute("aria-label", made.name);
    box.replaceChildren(head, body, foot);
    stops.push(watchFacts(body));
    later.forEach((run) => run());
    body.scrollTop = top;
    if (had) {
      focus(had, "close");
    }
  }

  // The message on top: its window stays from one to the next.
  function paintMessage(before) {
    const id = here().at.slice(8);
    const made = messageView(id);
    // Its text may come after the window: the size waits for it, unless the person set one meanwhile.
    const message = messageOf(id);
    if (large === null && message) {
      large = win?.isChosen() ? win.isLarge() : text(message.text).length > LONG;
      win?.large(large);
    }
    if (!win) {
      sheet.box.className = "nk-window nk-room-sheet";
      const size = sizeControl(doc, { target: sheet.box, lang: deps.lang() });
      win = messageWindow(sheet.box, { h, tools: [size.node], textKeys: size.keys, lang: deps.lang(), close: dismiss, large: Boolean(large), goBack, step: (by) => step(deps.log().beside(here().at.slice(8), by).id) });
      drawn = [];
    }
    [...made.body, made.card?.more].filter(Boolean).flatMap((each) => [...each.querySelectorAll(".nk-message-here")]).forEach((link, which) => {
      link.dataset.key = `lead ${which}`;
    });
    if (!win.draw(made)) {
      stops = before;
      return;
    }
    before.forEach((stop) => stop());
    later.forEach((run) => run());
  }

  const close = () => sheet?.end(true);
  // The window's own Close gives the focus back to what opened it, as Escape does.
  const dismiss = () => sheet.end(false);
  async function open(at, anchor) {
    if (sheet) {
      return;
    }
    [agents, failed, asking, stale, read, drawn] = [null, new Map(), new Set(), new Set(), new Map(), []];
    [listed, places] = ["here", null];
    [win, large] = [null, null];
    fresh.clear();
    let leave = () => {};
    // The focus goes back to what does not move the conversation; what opened it takes it from there, unless it was closed to go elsewhere.
    const went = await modal(deps.place(), (box, end) => {
      sheet = { box, stack: [{ at }], end };
      leave = layer(view, () => end(false));
      sure = false;
      beat();
      askFor(at);
      paint();
      return win?.panel || box.querySelector('[data-key="close"]');
    });
    rest();
    stops.forEach((stop) => stop());
    win?.end();
    win = null;
    [stops, sheet] = [[], null];
    leave();
    if (!went) {
      deps.back(anchor);
    }
  }

  return {
    open,
    close,
    several,
    // What came: an answer joins what it answers, and who came or left, and what the open agent took or gave back, is told again by the API.
    came(messages, peers) {
      if (!sheet) {
        return;
      }
      messages.forEach((each) => `message:${each.re}` === here().at && fresh.add(each.id));
      const { at } = here();
      const moved = messages.filter((each) => ["claim", "release"].includes(each.kind));
      if (asking.has("agents") && (peers || moved.length)) {
        stale.add("agents");
      } else if (peers || moved.some((each) => at === `agent:${each.from}`)) {
        askAgents();
      }
      paint();
    },
    // The session ended: nothing is read until a read is answered again.
    lost() {
      lose();
      paint();
    },
    // How something stands changed.
    changed: paint,
    // The room's log was made again: its ids name other messages now.
    anew: () => sheet?.stack.some((each) => each.at.startsWith("message:")) && sheet.end(false),
  };
}
