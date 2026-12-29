// The sheet of a live room (#4485; the mockup docs/specs/portal-pattern/rooms-live.html): its agents, one of them, and one message whole. One sheet for the three, with its
// way back: a message leads to its sender, an agent to what it holds. The conversation goes on behind it, and the filter is chosen here.
//
// What the API says of an agent, a message and an ask is shown as it says it (#4482, #4483): null is "Not known", and a field it leaves out has no row.
// Every name and text comes from outside: each is only ever a text node.
import { modal } from "./actions.js";
import { agentMark, agentName, manyOwners, nameOf, ownerOf } from "./agent-mark.js";
import { layer } from "./back.js";
import { factCard, factPair, factRow, identity, watchFacts } from "./fact-rows.js";
import { icon } from "./icons.js";
import { filterBar } from "./live-list.js";
import { KINDS, arrive, message as surfaceOf, saidOf, seenBy, settle, watchMessages, writeText, writerOf } from "./message.js";
import { asked, copy, nextOf, whyOf } from "./onboard.js";
import { isObject, listOf, own } from "./reef-read.js";
import { CLAIM_MINUTES } from "./room-log.js";
import { isMessage } from "./room-stream.js";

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
    work: "Work", holds: "Holds", nothing: "Nothing", until: (at) => `Until ${at}`, sent: "Messages sent", sentSince: (n, at) => (at ? `${n} since ${at}` : String(n)), origin: "Origin", started: "Started by", tool: "Runs on",
    message: "Message", earlier: "Previous message", later: "Next message", gone: "The room no longer keeps this message.", triton: "Triton",
    means: { claim: "A claim says what the agent holds, so others keep off.", ask: "An ask waits for an OK or a Wait before the agent goes on.", ok: "An OK lets the ask go on.", wait: "A Wait asks the asker to hold, and says why.",
      note: "A note tells of a change others build on.", release: "A release gives back what a claim held.", decided: "Triton's decision on an ask." },
    issue: (n) => `the issue #${n}`, forIssue: (n) => `For #${n}`, givenBack: "Given back", stateOf: "State", held: "Still held", ended: (at) => `Ended at ${at}`, lasts: "Lasts", minutes: (n) => `${n} min`, untilWhen: "Until", gives: "Gives back", itsClaim: "Its claim",
    ask: { open: "Waits for an answer", answered: "Answered, not decided", decided: (at) => (at ? `Decided at ${at}` : "Decided"), "decided-open": (at) => (at ? `Decided at ${at}, still open` : "Decided, still open") },
    deadline: (at) => `Triton decides it by ${at}.`, closes: (at) => `It closes at ${at}.`,
    outcome: { ok: "The answer is OK: it may go on.", wait: "The answer is Wait: it has to hold.", unread: "It was not read.", read: "It was read, with no answer.", "no-receipt": "Whether it was read is not known." },
    delivery: "Delivery", answersTo: "Answers", to: "To", room: "The whole room", direct: (name) => `${name}, direct`, when: "When", reached: (name) => `Reached ${name}'s session`,
    receipt: { read: "Yes", unread: "Not yet", "no-receipt": "Not known" }, id: "Id of the message", copy: "Copy", copied: "Copied", uncopied: "Not copied",
    answers: (n) => `Answers · ${n}`, noAnswers: "No message answers it yet.", more: "There may be later answers that are not shown here.", unread: "Its answers were not all read.", show: "Show in the conversation",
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
    work: "Trabalho", holds: "Segura", nothing: "Nada", until: (at) => `Até ${at}`, sent: "Mensagens enviadas", sentSince: (n, at) => (at ? `${n} desde ${at}` : String(n)), origin: "Origem", started: "Iniciado por", tool: "Roda em",
    message: "Mensagem", earlier: "Mensagem anterior", later: "Próxima mensagem", gone: "A sala já não guarda esta mensagem.", triton: "Triton",
    means: { claim: "Um claim diz o que o agente segura, para os outros não mexerem.", ask: "Um ask espera um OK ou um Wait antes de o agente seguir.", ok: "Um OK deixa o ask seguir.", wait: "Um Wait pede a quem perguntou que espere, e diz por quê.",
      note: "Uma note avisa de uma mudança de que outros dependem.", release: "Um release devolve o que um claim segurava.", decided: "A decisão do Triton sobre um ask." },
    issue: (n) => `a issue #${n}`, forIssue: (n) => `Para #${n}`, givenBack: "Devolvido", stateOf: "Estado", held: "Ainda segura", ended: (at) => `Terminou às ${at}`, lasts: "Dura", minutes: (n) => `${n} min`, untilWhen: "Até", gives: "Devolve", itsClaim: "O claim",
    ask: { open: "Espera resposta", answered: "Respondido, falta decidir", decided: (at) => (at ? `Decidido às ${at}` : "Decidido"), "decided-open": (at) => (at ? `Decidido às ${at}, ainda aberto` : "Decidido, ainda aberto") },
    deadline: (at) => `O Triton decide até ${at}.`, closes: (at) => `Fecha às ${at}.`,
    outcome: { ok: "A resposta é OK: pode seguir.", wait: "A resposta é Wait: tem de esperar.", unread: "Não foi lido.", read: "Foi lido, sem resposta.", "no-receipt": "Não se sabe se foi lido." },
    delivery: "Entrega", answersTo: "Responde a", to: "Para", room: "A sala toda", direct: (name) => `${name}, direta`, when: "Quando", reached: (name) => `Chegou à sessão de ${name}`,
    receipt: { read: "Sim", unread: "Ainda não", "no-receipt": "Não se sabe" }, id: "Id da mensagem", copy: "Copiar", copied: "Copiado", uncopied: "Não copiado",
    answers: (n) => `Respostas · ${n}`, noAnswers: "Nenhuma mensagem responde a ela ainda.", more: "Pode haver respostas mais novas que não aparecem aqui.", unread: "As respostas não foram todas lidas.", show: "Mostrar na conversa",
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
const SAID_MS = 2000;
// How long an answer that joined shows that it is new.
const SEEN_MS = 1500;
const SHORT = 60;

const text = (value) => (typeof value === "string" ? value : "");
const isAgent = (value) => isObject(value) && Boolean(text(value.agent)) && PHASES.includes(value.phase);
const partyOf = (ref) => (ref.includes("/") ? "agent" : "person");
const cut = (words) => (words.length > SHORT ? `${words.slice(0, SHORT - 2)}…` : words);

// deps: { h, doc, api, path, log() (room-log.js's, the one in use), dataOf(message) and whoOf(message) (what message.js is given), filter() (the refs that show), setFilter(refs), written(ref) (its name in the bar of the filter in use), named() (that bar is drawn again),
// owners() (whether a list of names says their owner), land(message) (the message in its place in the conversation), signin(), place() (what is in sight and takes the focus on closing), back(anchor) (gives the focus to what opened it), asks() (how the asks stand is read again) }.
// Answers { open(view, anchor), came(messages, peers), changed(), anew(), close() }: a view is "agents", "agent:<ref>" or "message:<id>".
export function roomSheet(deps) {
  const { h, doc, api, path } = deps;
  const view = doc.defaultView;
  // The open sheet: { box, stack, end }, a step of the stack { at, top, from }: where it was scrolled, and what was touched in it.
  let sheet = null;
  // What the API said: the agents, null before the first answer, and each message asked for by its id: { message, answers, answered, more } or { gone: true }.
  let [agents, failed, asking, stale] = [null, new Map(), new Set(), new Set()];
  let read = new Map();
  // Which agents are listed, "here" or "recent", and where each stands since that was chosen: the refs of each group, null to take them anew.
  let [listed, places] = ["here", null];
  // The agents of the last read, kept when the sheet closes: whether names need their owner is asked of them too, for the rows and for the filter's bar.
  let told = [];
  const several = () => deps.owners() || manyOwners([...told, ...deps.filter()]);
  const fresh = new Set();
  let [drawn, stops] = [[], []];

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
      }
      take(done);
      paint();
      if (stale.delete(what)) {
        ask(what, url, take);
      }
    }
  }
  const askAgents = () => ask("agents", `${path}/agents`, (done) => {
    if (done.ok) {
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
    } else {
      askAgents();
    }
  };

  // ---- The way: what is over what, and where the focus goes.
  const here = () => sheet.stack.at(-1);
  const bodyOf = () => sheet.box.querySelector(".nk-sheet-body");
  const focus = (...keys) => {
    const all = [...sheet.box.querySelectorAll("[data-key]")];
    keys.map((key) => all.find((each) => each.dataset.key === key && !each.disabled)).find(Boolean)?.focus();
  };
  function go(at, from) {
    Object.assign(here(), { top: bodyOf().scrollTop, from });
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
  function step(id, key) {
    here().at = `message:${id}`;
    askFor(here().at);
    paint();
    bodyOf().scrollTop = 0;
    focus(key, "close");
  }

  // A message's id in a text (#4702) opens that message here, over this one, and Back comes to the link; one that is gone says so in its place.
  const links = { known: (id) => deps.known(id), lead: (id, link) => go(`message:${id}`, link.dataset.key) };

  // ---- The pieces of a view.
  const opens = (at, key = at) => () => go(at, `open ${key}`);
  const row = (glyph, label, value, more = {}) => {
    const { to = "", ...rest } = more;
    const made = factRow(doc, { glyph, label, value, ...rest, ...(to ? { open: opens(to, `${label} ${to}`) } : {}) });
    if (to) {
      made.dataset.key = `open ${label} ${to}`;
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
    const pick = button("nk-room-pick", h("i", "", icon(doc, "check")), `pick ${ref}`, () => {
      deps.setFilter(chosen.includes(ref) ? chosen.filter((one) => one !== ref) : [...chosen, ref]);
      paint();
    });
    pick.setAttribute("role", "checkbox");
    pick.setAttribute("aria-checked", String(chosen.includes(ref)));
    pick.setAttribute("aria-label", t.pick(said));
    const open = button("nk-room-open", agentMark(doc, ref, { hue: deps.hue }), `open agent:${ref}`, opens(`agent:${ref}`));
    open.append(h("span", "nk-room-open-text", h("span", "", ...[...agentName(doc, ref, { owner }).childNodes].flatMap((node) => [node, " "])), h("span", "nk-room-open-line", t.line[each.phase](moment(each.since)))), icon(doc, "chevron-right"), h("span", "nk-said", t.details));
    const line = h("li", "", pick, open);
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
    const body = [agents ? null : refused, choice, nobody ? means(nobody) : null, cards.length ? means(t.hint) : null, ...cards, !agents && listed === "recent" ? means(t.unknownLeft) : null, agents ? refused : null];
    const inUse = filterBar(doc, () => {
      deps.setFilter([]);
      paint();
    }, { lang: deps.lang() });
    inUse.draw({ names: deps.filter().map(deps.written) });
    inUse.node.querySelector("button").dataset.key = "all";
    return { name: t.agents, title: [t.agents], body, foot: deps.filter().length ? inUse.node : null };
  }

  // ---- One agent.
  function heldRows(each) {
    const t = words();
    return listOf(each.holds).filter(isObject).map((held) => {
      const claim = deps.log().claimFor(each.agent, { resource: text(held.resource), issue: text(held.issue) });
      return row("lock", t.holds, text(held.resource) || t.issue(text(held.issue)), { line: t.until(known(held.until)), to: claim ? `message:${claim.id}` : "" });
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
    const only = button("nk-button", t.only, "only", () => {
      deps.setFilter([ref]);
      close();
    });
    only.dataset.variant = "filled";
    return { name: nameOf(ref) || t.agent, title: [t.agent], back: sheet.stack.length > 1 ? t.back : t.allAgents, body, foot: only };
  }

  // ---- One message: who sent it and its text, its facts in groups, each said once, then what answers it.
  const heldBy = (message) => listOf(message.resources).filter((each) => typeof each === "string" && each).join(", ") || (text(message.issue) ? words().issue(message.issue) : "");
  function claimCard(message) {
    const t = words();
    const log = deps.log();
    const what = heldBy(message);
    if (!what) {
      return null;
    }
    const minutes = message.minutes || CLAIM_MINUTES;
    const stands = log.claimOf(message.id);
    const back = log.releaseOf(message.id);
    const state = back ? row("check", t.givenBack, known(back.at), { to: `message:${back.id}` })
      : stands ? row("status", t.stateOf, stands.state === "held" ? t.held : t.ended(moment(stands.at))) : null;
    return card(KINDS.claim, pair(row("lock", t.holds, what, { line: message.issue && listOf(message.resources).length ? t.forIssue(message.issue) : "" }), state),
      pair(row("timer", t.lasts, t.minutes(minutes)), row("timer", t.untilWhen, known(Date.parse(message.at) + minutes * 60_000))));
  }
  function releaseCard(message) {
    const t = words();
    const what = heldBy(message);
    const claim = deps.log().claimBy(message.id);
    return what ? card(KINDS.release, pair(row("check", t.gives, what), claim ? row("lock", t.itsClaim, known(claim.at), { to: `message:${claim.id}` }) : null)) : null;
  }
  // An ask is one row: it waits (the one place for the warning mark), it was answered, or Triton decided it, and when.
  function askCard(message, answers) {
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
    return card(KINDS.ask, row(over ? "check" : state === "open" ? "attention" : "forum", t.stateOf, value, { line, tone: state === "open" ? "warn" : "" }));
  }
  function deliveryCard(message, answered) {
    const t = words();
    const receipt = message.to && message.kind === "ask" ? deps.log().askFact(message.id)?.receipt : "";
    const name = nameOf(message.to, partyOf(message.to));
    const named = (ref, who) => [nameOf(ref, who), who === "agent" && ownerOf(ref) ? t.agentOf(ownerOf(ref)) : ""].filter(Boolean).join(", ");
    const when = row("timer", t.when, clock(message.at, true) || t.unknown, { line: clock(message.at) ? day(message.at, { year: "numeric" }) : "" });
    // A program's name reads as an agent's or a person's: whom it ran as and what it is follow it.
    const writer = answered ? writerOf({ ...answered, who: deps.whoOf(answered) }, deps.lang()) : null;
    const id = row("copy", t.id, message.id, { end: button("nk-refresh-retry", t.copy, "copy", async (node) => {
      const said = await copy(view.navigator, message.id);
      node.textContent = said === "copied" ? t.copied : t.uncopied;
      view.setTimeout(() => {
        node.textContent = t.copy;
      }, SAID_MS);
    }) });
    id.classList.add("nk-room-id");
    return card(t.delivery,
      answered ? row("forum", t.answersTo, writer.what ? [writer.name, writer.login, writer.what].filter(Boolean).join(", ") : named(answered.from, writer.kind), { line: cut(saidOf(answered.text, deps.lang())), to: `message:${answered.id}` }) : null,
      ...(message.to
        ? [row("lock", t.to, t.direct(named(message.to, partyOf(message.to))), { line: seenBy({ ...message, who: deps.whoOf(message) }, deps.lang()) }), Object.hasOwn(t.receipt, receipt || "") ? row(receipt === "read" ? "check" : "status", t.reached(name), t.receipt[receipt]) : null, when]
        : [pair(row("groups", t.to, t.room), when)]),
      id);
  }
  function senderOf(message) {
    const t = words();
    const who = deps.whoOf(message);
    const owner = who === "agent" ? ownerOf(message.from) : "";
    const writer = writerOf({ ...message, who }, deps.lang());
    // The same words as in the conversation: a program is named before whom it ran as, and the line says what it is and its channel.
    const name = h("span", "nk-agent-name", writer.name);
    const line = [owner && !writer.app ? t.agentOf(owner) : "", writer.line].filter(Boolean).join(" · ");
    const inside = [agentMark(doc, message.from, { kind: writer.kind, hue: deps.hue }),
      h("span", "nk-room-open-text", writer.app ? h("span", "", name, " ", h("span", "nk-agent-owner", message.from)) : name, line ? h("span", "nk-room-open-line", line) : null)];
    if (who !== "agent") {
      return h("div", "nk-room-open", ...inside);
    }
    const at = `agent:${message.from}`;
    const node = button("nk-room-open", inside[0], `open ${at}`, opens(at));
    node.append(inside[1], icon(doc, "chevron-right"));
    return node;
  }
  function answersCard(message, answers, found) {
    const t = words();
    const title = h("h3", "nk-card-title", t.answers(`${answers.length}${found?.more ? "+" : ""}`));
    const node = h("section", "nk-card nk-fact-card nk-room-answers", title);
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
    if (!message) {
      return { name: t.message, title: [t.message], back, body: [got?.gone ? h("p", "nk-room-means", t.gone) : waiting(`message:${id}`)] };
    }
    const found = got?.gone ? { answers: [] } : got;
    const answers = answersTo(id, found);
    const answered = message.re ? found?.answered || messageOf(message.re) : null;
    const said = h("p", "nk-room-whole");
    writeText(said, message.text, { lang: deps.lang(), ...links });
    said.dir = "auto";
    const means = own(t.means, message.kind);
    const facts = { claim: claimCard, release: releaseCard, ask: (one) => askCard(one, answers) };
    const move = (glyph, label, by) => {
      const to = log.beside(id, by);
      const node = button("nk-icon-action", label, `move ${by}`, () => step(log.beside(id, by).id, `move ${by}`), glyph);
      node.disabled = !to;
      return node;
    };
    // One from before the page is reached too, by its place in the room.
    const show = log.holds(id) || (Number.isSafeInteger(message.sequence) && !got?.gone) ? button("nk-button", t.show, "show", () => {
      close();
      deps.land(message);
    }) : null;
    if (show) {
      show.dataset.variant = "filled";
    }
    return {
      name: t.message, back, title: [h("span", "nk-message-kind", own(KINDS, message.kind) || message.kind), h("span", "", clock(message.at))],
      moves: [move("arrow-upward", t.earlier, -1), move("arrow-downward", t.later, 1)],
      body: [h("section", "nk-card nk-fact-card nk-room-read", senderOf(message), said, means ? h("p", "nk-room-means", means) : null), own(facts, message.kind)?.(message), deliveryCard(message, answered), answersCard(message, answers, found)],
      foot: show,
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
    const made = at === "agents" ? agentsView() : at.startsWith("agent:") ? agentView(at.slice(6)) : messageView(at.slice(8));
    const title = h("h2", "nk-sheet-title nk-room-title", ...made.title);
    const head = h("header", "nk-sheet-head", made.back ? button("nk-icon-action", made.back, "back", goBack, "back") : null, title, ...(made.moves || []), button("nk-icon-action", t.close, "close", close, "close"));
    const body = h("div", "nk-sheet-body", ...made.body.filter(Boolean));
    body.querySelectorAll(".nk-message-here").forEach((link, which) => {
      link.dataset.key = `lead ${which}`;
    });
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

  const close = () => sheet?.end(true);
  async function open(at, anchor) {
    if (sheet) {
      return;
    }
    [agents, failed, asking, stale, read, drawn] = [null, new Map(), new Set(), new Set(), new Map(), []];
    [listed, places] = ["here", null];
    fresh.clear();
    let leave = () => {};
    // The focus goes back to what does not move the conversation; what opened it takes it from there, unless it was closed to go elsewhere.
    const went = await modal(deps.place(), (box, end) => {
      box.className = "nk-sheet nk-room-sheet";
      sheet = { box, stack: [{ at }], end };
      leave = layer(view, () => end(false));
      askFor(at);
      paint();
      return box.querySelector('[data-key="close"]');
    });
    stops.forEach((stop) => stop());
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
      } else if ((peers && !at.startsWith("message:")) || moved.some((each) => at === `agent:${each.from}`)) {
        askAgents();
      }
      paint();
    },
    // How something stands changed.
    changed: paint,
    // The room's log was made again: its ids name other messages now.
    anew: () => sheet?.stack.some((each) => each.at.startsWith("message:")) && sheet.end(false),
  };
}
