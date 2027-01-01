// A Project's Delete (#3722; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html, dialog projDelete), shared
// by the Projects screen (projects.js) and an opened Organization's Projects tab (organizations.js), and an Organization's
// (#3750, organizations.js): who is offered it, its dialog and what comes after. kind is "project" unless given.
//
// The API decides (cli/src/nereus/tenancy_delete.py); this module only says what it answers. The dialog opens at once and
// asks DELETE /v1/tenancy/{plural}/{id}?dryRun=true: what goes with the Project (its own team, with how many members), or a
// 409 InUse with each object that holds it and where it is. The delete itself asks for the name. The portal never asks for
// the API's cascade (owner, 2026-12-22).
//
// Each text is one short sentence, at most two in the confirmation (owner, 2026-12-24): never the API's own message, which
// names commands and codes for the CLI. Every name comes from the API and is written through textContent.
//
// The pure part runs in node (test_project_delete.mjs); deleteDialog and projectDeleter draw. deleteDialog is also the one
// of a Reef's objects (reef-screen.js, #3786), with its own words and its own reading of the answers.

import { deletion } from "./actions.js";
import { deleteSeveral } from "./delete-several.js";
import { ACT_FOR, CHECK_FOR, sure, whyUnsure } from "./onboard.js";

export const TENANCY = "/v1/tenancy";
export const PLURALS = { project: "projects", organization: "organizations" };
// The tab of an opened Project or Organization that lists each kind it can hold (OPEN_TABS of projects.js and of
// organizations.js); any other kind has none here.
const TABS_OF = {
  project: new Map([["environments", "environments"], ["teams", "teams"], ["projects", "sub-projects"]]),
  organization: new Map([["environments", "environments"], ["teams", "teams"], ["projects", "projects"]]),
};

const capital = (word) => word.charAt(0).toUpperCase() + word.slice(1);

const TEXTS = {
  en: {
    lang: "en",
    remove: "Delete",
    removeOf: (name) => `Delete ${name}`,
    title: (name) => `Delete ${name}?`,
    heldTitle: (name) => `${name} cannot be deleted yet`,
    failedTitle: (name) => `${name} was not deleted`,
    checking: "Checking what goes with it…",
    teamGoes: (name, n) => `Its team ${name} goes too${n ? `, with ${n} ${n === 1 ? "member" : "members"}` : ""}.`,
    alsoGo: "These go too.",
    final: "This cannot be undone.",
    withMembers: (n) => `with ${n} ${n === 1 ? "member" : "members"}`,
    holds: "It still holds these: delete or move them first.",
    holdsSome: "It still holds something.",
    list: "What it holds",
    goesList: "What goes with it",
    kinds: { project: "Sub-project", environment: "Environment", team: "Team" },
    where: (kind, name) => `${kind} in ${name}`,
    placed: (name, parent) => `${name} in ${parent}`,
    typeName: (name) => `Type ${name} to confirm`,
    cancel: "Cancel",
    close: "Close",
    again: "Try again",
    openProject: (name) => `Open ${name}`,
    done: (name) => `${name} deleted`,
    already: (name) => `${name} was already deleted`,
    // The outcome's titles, each in its parts.
    ends: (name) => ({ saved: ["", name, " deleted"], failed: ["", name, " was not deleted"], unknown: ["", name, " may not have been deleted"], already: ["", name, " was already deleted"] }),
    forbidden: (name) => `You may not delete ${name}.`,
    ended: "Your session ended: sign in again.",
    audit: "The audit of this instance rests on it, so it stays.",
    unread: "What it holds could not be read: try again.",
    partly: "Only a part of it was deleted: try again to finish.",
    conflict: "It changed meanwhile: try again.",
    busy: "Too many requests: wait a moment and try again.",
    failed: "The API failed: try again.",
    refused: "The API refused the delete.",
    unreachable: "The API could not be reached: check the connection and try again.",
    late: "The API did not answer in time: try again.",
    // The outcome's (#4470): why nobody knows, and what comes next.
    silent: "The API did not answer in time.",
    lost: "The connection dropped before the API answered.",
    look: "Check the list before you delete again.",
    ask: "Ask an administrator.",
    waits: "It waits for an approval: nothing changes before it is given.",
    // Several at once (#4695), each with what goes with it, or why it stays, under its name.
    several: {
      title: (n, all) => (n < all ? `Delete ${n} of ${all} Projects?` : `Delete ${n} Projects?`), noneTitle: "None of them can be deleted yet", text: "This cannot be undone.", noneText: "Nothing was deleted.", heldText: "Delete or move what each one holds first.",
      leftOut: (n) => `${n} selected ${n === 1 ? "is" : "are"} left out: you may not delete ${n === 1 ? "it" : "them"}.`,
      alone: "Nothing goes with it.", alsoGo: (names) => `These go too: ${names}.`, after: (names) => `Goes after ${names}, with its own team if it has one.`, stays: (names) => `It stays: it still holds ${names}.`,
      more: (names, n) => `${names} and ${n} more`, and: " and ", part: (done, all) => `${done} of ${all} Projects deleted`,
      saved: (names) => (names.length > 3 ? ["", `${names.length} Projects`, " deleted"] : ["Projects ", names.join(", "), " deleted"]),
    },
  },
  "pt-BR": {
    lang: "pt-BR",
    remove: "Apagar",
    removeOf: (name) => `Apagar ${name}`,
    title: (name) => `Apagar ${name}?`,
    heldTitle: (name) => `${name} ainda não pode ser apagado`,
    failedTitle: (name) => `${name} não foi apagado`,
    checking: "Vendo o que vai junto…",
    teamGoes: (name, n) => `O time ${name} vai junto${n ? `, com ${n} ${n === 1 ? "membro" : "membros"}` : ""}.`,
    alsoGo: "Estes vão junto.",
    final: "Não dá para desfazer.",
    withMembers: (n) => `com ${n} ${n === 1 ? "membro" : "membros"}`,
    holds: "Ele ainda tem estes: apague ou mova antes.",
    holdsSome: "Ele ainda tem alguma coisa.",
    list: "O que ele tem",
    goesList: "O que vai junto",
    kinds: { project: "Subprojeto", environment: "Environment", team: "Time" },
    where: (kind, name) => `${kind} em ${name}`,
    placed: (name, parent) => `${name} em ${parent}`,
    typeName: (name) => `Digite ${name} para confirmar`,
    cancel: "Cancelar",
    close: "Fechar",
    again: "Tentar de novo",
    openProject: (name) => `Abrir ${name}`,
    done: (name) => `${name} apagado`,
    already: (name) => `${name} já tinha sido apagado`,
    ends: (name) => ({ saved: ["", name, " apagado"], failed: ["", name, " não foi apagado"], unknown: ["", name, " talvez não tenha sido apagado"], already: ["", name, " já tinha sido apagado"] }),
    forbidden: (name) => `Você não pode apagar ${name}.`,
    ended: "Sua sessão terminou: entre de novo.",
    audit: "A auditoria desta instância depende dele, então ele fica.",
    unread: "Não foi possível ler o que ele tem: tente de novo.",
    partly: "Só uma parte foi apagada: tente de novo para terminar.",
    conflict: "Ele mudou nesse meio-tempo: tente de novo.",
    busy: "Muitos pedidos: espere um pouco e tente de novo.",
    failed: "A API falhou: tente de novo.",
    refused: "A API recusou apagar.",
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
    silent: "A API não respondeu a tempo.",
    lost: "A conexão caiu antes de a API responder.",
    look: "Confira a lista antes de apagar de novo.",
    ask: "Peça a um administrador.",
    waits: "Espera uma aprovação: nada muda antes dela.",
    several: {
      title: (n, all) => (n < all ? `Apagar ${n} de ${all} Projetos?` : `Apagar ${n} Projetos?`), noneTitle: "Nenhum deles pode ser apagado ainda", text: "Não dá para desfazer.", noneText: "Nada foi apagado.", heldText: "Apague ou mova antes o que cada um tem.",
      leftOut: (n) => (n === 1 ? "1 selecionado fica de fora: você não pode apagá-lo." : `${n} selecionados ficam de fora: você não pode apagá-los.`),
      alone: "Nada vai junto.", alsoGo: (names) => `Estes vão junto: ${names}.`, after: (names) => `Vai depois de ${names}, com o time próprio, se tiver.`, stays: (names) => `Ele fica: ainda tem ${names}.`,
      more: (names, n) => `${names} e mais ${n}`, and: " e ", part: (done, all) => `${done} de ${all} Projetos apagados`,
      saved: (names) => (names.length > 3 ? ["", `${names.length} Projetos`, " apagados"] : ["Projetos ", names.join(", "), " apagados"]),
    },
  },
};

// What an Organization's says otherwise (#3750): "ela" in pt-BR, and a Project under it is no sub-project.
const ORGANIZATION = {
  en: {
    heldTitle: (name) => `${name} cannot be deleted yet`,
    failedTitle: (name) => `${name} was not deleted`,
    holds: "It still holds these: delete or move them first.",
    holdsSome: "It still holds something.",
    list: "What it holds",
    kinds: { project: "Project", environment: "Environment", team: "Team" },
    ends: (name) => ({ saved: ["Organization ", name, " deleted"], failed: ["Organization ", name, " was not deleted"], unknown: ["Organization ", name, " may not have been deleted"], already: ["Organization ", name, " was already deleted"] }),
    audit: "The audit of this instance rests on it, so it stays.",
    unread: "What it holds could not be read: try again.",
    conflict: "It changed meanwhile: try again.",
  },
  "pt-BR": {
    heldTitle: (name) => `${name} ainda não pode ser apagada`,
    failedTitle: (name) => `${name} não foi apagada`,
    holds: "Ela ainda tem estes: apague ou mova antes.",
    holdsSome: "Ela ainda tem alguma coisa.",
    list: "O que ela tem",
    kinds: { project: "Projeto", environment: "Environment", team: "Time" },
    ends: (name) => ({ saved: ["Organização ", name, " apagada"], failed: ["Organização ", name, " não foi apagada"], unknown: ["Organização ", name, " talvez não tenha sido apagada"], already: ["Organização ", name, " já tinha sido apagada"] }),
    audit: "A auditoria desta instância depende dela, então ela fica.",
    unread: "Não foi possível ler o que ela tem: tente de novo.",
    conflict: "Ela mudou nesse meio-tempo: tente de novo.",
  },
};

export function textOf(lang, kind = "project") {
  const spoken = Object.hasOwn(TEXTS, lang) ? lang : "en";
  return kind === "organization" ? { ...TEXTS[spoken], ...ORGANIZATION[spoken] } : TEXTS[spoken];
}

// ---- The requests.
// Whether the person may delete the Projects at a node ({kind, id}), as `nereus authorization can-i delete` asks it; an
// Organization is asked at itself.
export const deleteQuestion = (node, kind = "project") => ({ verb: "delete", reef: "tenancy", kinds: PLURALS[kind], owner: { kind: node.kind, id: node.id } });
export const deleteRequest = (id, accessToken, dryRun, kind = "project") => deletion(`${TENANCY}/${PLURALS[kind]}/${encodeURIComponent(id)}${dryRun ? "?dryRun=true" : ""}`, accessToken);

// ---- What the API answers, in the screen's words.
const objects = (list) => (Array.isArray(list) ? list.filter((each) => each && typeof each === "object") : []);
const said = (value) => (typeof value === "string" ? value : "");
const kindOf = (item, words) => {
  const kind = said(item.singular);
  return Object.hasOwn(words.kinds, kind) ? words.kinds[kind] : capital(kind);
};
// The name of the node an object is on: the API says it as "project payments". Of a node it says the node itself, and one
// that holds the Project deleted (name) is right under it.
const whereOf = (item, name) => (item.plural === "projects" ? name : said(item.under).replace(/^\S+ /, ""));

// Why nothing was deleted, or not all of it, in one short sentence. The code says more than the status: a delete stopped
// midway (Incomplete) carries the status of what stopped it.
export function reasonOf(answer, name, words) {
  const byCode = { AuditHeld: words.audit, Incomplete: words.partly, Unavailable: words.unread, Conflict: words.conflict };
  if (Object.hasOwn(byCode, answer.code)) {
    return byCode[answer.code];
  }
  const byStatus = { 401: words.ended, 403: words.forbidden(name), 429: words.busy };
  if (Object.hasOwn(byStatus, answer.status)) {
    return byStatus[answer.status];
  }
  if (!answer.status) {
    return answer.late ? words.late : words.unreachable;
  }
  return answer.status < 500 ? words.refused : words.failed;
}

// The same for the outcome that fills the dialog (outcome.js's answer, #4470): why, what comes next when the reason does not
// say it, and known: false when no answer says whether it was deleted.
export function failureOf(answer, name, words, known = sure(answer)) {
  if (!known) {
    const why = answer.code === "Incomplete" ? words.partly : (answer.status && words.broke) || whyUnsure(answer, words.lang, answer.late ? words.silent : words.lost);
    return { known: false, why, next: words.look };
  }
  return { why: reasonOf(answer, name, words), next: answer.status === 403 ? words.ask : "", signin: answer.status === 401 };
}

// Whether asking again can help: not for the audit, nor for who may not or is signed out.
const helps = (answer) => answer.code === "Incomplete" || !(answer.code === "AuditHeld" || answer.status === 401 || answer.status === 403);

// What the dialog shows for an answer of the dry run, or for a refusal of the delete: state "ready" (what goes, and the name
// to type), "held" (what holds it, tab the opened Project's tab that lists the first of them the portal can show), "gone"
// (it does not exist) or "failed" (again: whether asking again can help).
export function checkedOf(answer, id, name, words, kind = "project") {
  if (answer.ok) {
    if (!Array.isArray(answer.body.gone)) {
      return { state: "failed", lines: [words.unread], rows: [], tab: null, again: true };
    }
    const more = objects(answer.body.gone).filter((each) => !(each.plural === PLURALS[kind] && each.id === id));
    const members = (each) => (Number.isInteger(each.members) ? each.members : 0);
    if (more.length === 1 && more[0].plural === "teams") {
      return { state: "ready", lines: [words.teamGoes(said(more[0].name), members(more[0])), words.final], rows: [], tab: null };
    }
    const rows = more.map((each) => ({ name: said(each.name), line: [kindOf(each, words), ...(members(each) ? [words.withMembers(members(each))] : [])].join(" ") }));
    return { state: "ready", lines: [...(rows.length ? [words.alsoGo] : []), words.final], rows, tab: null };
  }
  if (answer.code === "NotFound") {
    return { state: "gone", lines: [], rows: [], tab: null };
  }
  if (answer.code === "InUse") {
    const holds = objects(answer.holds);
    const tabs = TABS_OF[kind];
    const shown = holds.find((each) => tabs.has(each.plural));
    // Without the cascade all of it is right under the Organization, whose name the title says: its kind alone.
    const lineOf = (each) => (kind === "organization" ? kindOf(each, words) : words.where(kindOf(each, words), whereOf(each, name)));
    return {
      state: "held", lines: [holds.length ? words.holds : words.holdsSome], tab: shown ? tabs.get(shown.plural) : null,
      rows: holds.map((each) => ({ name: said(each.name), line: lineOf(each) })),
    };
  }
  return { state: "failed", lines: [reasonOf(answer, name, words)], rows: [], tab: null, again: helps(answer) };
}

// Several names in a sentence: three of them at most, then how many more.
const NAMES_MOST = 3;
function namesOf(names, words) {
  if (names.length > NAMES_MOST) {
    return words.more(names.slice(0, NAMES_MOST).join(", "), names.length - NAMES_MOST);
  }
  return names.length < 2 ? names.join("") : names.slice(0, -1).join(", ") + words.and + names[names.length - 1];
}

// What a delete of several does to each (#4695): nodes, { id, name, depth, answer }, answer the API's to its dry run. Answers them in the order
// they are sent, the deepest first, so a Project goes after the ones ticked under it: { id, name, stays, held, line }, stays when it is not sent at all, held when that is for what it holds, and
// line what goes with it or why it stays. One already gone is sent, and said so then.
export function severalPlan(nodes, words) {
  const goes = new Set();
  return [...nodes].sort((a, b) => b.depth - a.depth).map(({ id, name, answer }) => {
    const found = checkedOf(answer, id, name, words);
    const plan = (stays, line, held = false) => {
      if (!stays) {
        goes.add(id);
      }
      return { id, name, stays, held, line };
    };
    if (found.state === "gone") {
      return plan(false, "");
    }
    if (found.state === "ready") {
      const [first] = found.lines;
      return plan(false, found.rows.length ? words.several.alsoGo(namesOf(found.rows.map((each) => each.name), words.several)) : found.lines.length > 1 ? first : words.several.alone);
    }
    if (found.state === "held") {
      const holds = objects(answer.holds);
      const rest = holds.filter((each) => !(each.plural === PLURALS.project && goes.has(each.id)));
      const names = (each) => namesOf(each.map((one) => said(one.name)), words.several);
      if (holds.length && !rest.length) {
        return plan(false, words.several.after(names(holds)));
      }
      return plan(true, rest.length ? words.several.stays(names(rest)) : found.lines[0], true);
    }
    return plan(true, found.lines[0]);
  });
}

// ---- Who is offered it.
// Whether the person may delete, or edit (#3723), each Project of a list, by can-i: a right at a node holds for all under it, so the question
// starts at the Organization and goes down only where the answer is no, FLIGHT questions at once. The answers outlive a load
// (the live refresh is one): asked again on another Organization, once GET /v1/me was read again (me() is another object)
// and by refresh(), the answer before holding until the new one comes. A question that failed is no answer: the one before
// holds, nothing under it is asked, and the next load asks it again. The API decides every delete anyway.
// question(node) is what can-i is asked at a node, scope(path) what the answers are kept for: the Organization unless given.
// ask(question) resolves the API's answer, gen() names the load, asking(pending) hears of a question sent or answered,
// known() is called once every answer is in and one of them changed. may(path), path from the Organization to the Project,
// each { kind, id }: no until the first answer. unsure(path): whether that no is only a question that failed.
const FLIGHT = 4;

export function nodeRights({ ask, gen, me, known, asking, question = (node) => deleteQuestion(node), scope = (path) => path[0].id }) {
  const answers = new Map();
  const queue = [];
  let wanted = new Map();
  let org = null;
  let load = null;
  let person = me();
  let round = 0;
  let flying = 0;
  let moved = false;

  const settle = (node, mine, found) => {
    if (answers.get(node.id) !== mine) {
      return;
    }
    mine.pending = false;
    mine.failed = !(found && found.ok && found.body);
    if (!mine.failed) {
      const value = found.body.allowed === true;
      moved = moved || value !== mine.value;
      mine.value = value;
    }
    for (const path of wanted.values()) {
      advance(path);
    }
  };
  const pump = () => {
    while (flying < FLIGHT && queue.length) {
      const [node, mine] = queue.shift();
      if (answers.get(node.id) === mine) {
        flying += 1;
        ask(question(node)).catch(() => null).then((found) => {
          flying -= 1;
          settle(node, mine, found);
          pump();
        });
      }
    }
    if (!flying) {
      asking(false);
      if (moved) {
        moved = false;
        known();
      }
    }
  };
  const start = (node) => {
    const before = answers.get(node.id);
    const mine = { value: Boolean(before && before.value), pending: true, failed: false, load, round };
    answers.set(node.id, mine);
    queue.push([node, mine]);
    asking(true);
    pump();
  };
  const advance = (path) => {
    for (const node of path) {
      const held = answers.get(node.id);
      if (!held || held.round !== round || (held.failed && held.load !== load)) {
        start(node);
        return;
      }
      if (held.pending || held.failed || held.value) {
        return;
      }
    }
  };
  const refresh = () => {
    person = me();
    round += 1;
    for (const path of wanted.values()) {
      advance(path);
    }
  };
  return {
    refresh,
    may(path) {
      if (scope(path) !== org) {
        org = scope(path);
        answers.clear();
        wanted = new Map();
      }
      if (gen() !== load) {
        load = gen();
        wanted = new Map();
      }
      if (me() !== person) {
        refresh();
      }
      const last = path[path.length - 1];
      if (!wanted.has(last.id)) {
        wanted.set(last.id, path);
        advance(path);
      }
      return path.some((node) => (answers.get(node.id) || {}).value === true);
    },
    unsure(path) {
      const held = path.map((node) => answers.get(node.id) || {});
      return held.some((each) => each.failed) && !held.some((each) => each.value === true);
    },
  };
}

// The name of a Project's parent (the Organization's for a root) when another Project of the tree has its name, else null:
// what tells the two apart in the dialog.
export function parentNameOf(tree, id, orgName) {
  const node = tree.find((each) => each.id === id);
  if (!node || !tree.some((each) => each.id !== id && each.name === node.name)) {
    return null;
  }
  const parent = tree.find((each) => each.id === node.parent);
  return parent ? parent.name : orgName;
}

// The row that takes the focus once id is gone: the one that came after it, else the one before, of those listed now.
export function nextRow(before, id, now) {
  const at = before.indexOf(id);
  if (at < 0) {
    return null;
  }
  return [...before.slice(at + 1), ...before.slice(0, at).reverse()].find((each) => now.includes(each)) || null;
}

// ---- The dialog.
// spec: { id, name, shown (the name as the dialog says it, with its place when two have it), command, heldCommand, cli (the command button's words), check() and send(), each resolving the API's
// answer, unsure() (the delete may have run, or a part of it: the lists are read again behind) }. Resolves null when closed,
// { tab } to open the Project, or the Organization, on that tab, or { deleted: true } or { deleted: false } (it was gone already).
// Of a Reef's object: words; read(answer) in the place of checkedOf, whose row with a hash resolves { hash } when chosen
// and whose state "changed" resolves { changed: true }; known, what the dialog says at once with no check(), since a Reef's
// API may not know a dry run; a held answer's own command and heading, in the place of heldCommand and heldTitle (a team's, #3697); exact, the name taken with no space around it; and glyph, the
// icon of what is asked when it is no delete (a Registry's purge, #3728). typed false asks for no name (#3418): what goes is made
// again in a moment, as a role nobody has.
// feedback (#4470, NDS AF5): the delete ends in the outcome that fills this dialog, by kit.settle: feedback(already) gives its
// titles { saved, failed, unknown }, already when somebody else deleted it first, and landed() is called once, as soon as it
// is known to be gone, so the green goes onto the list without it. The answer then has said: true. What holds it, and an
// approval that holds the delete, are said by the dialog itself, neither green nor red. fails(answer): the red of a delete that
// was not done, in the caller's own words (#4535), in the place of failureOf. knows(answer): whether it says for sure what became of
// the delete, onboard.js's rule unless the screen knows more of its own codes.
export async function deleteDialog(anchor, { doc, kit, lang, icon }, { kind = "project", id, name, shown, command, heldCommand, cli, check, send, unsure, known = null, exact = false, glyph = "delete", typed: named = true, feedback = null, landed = () => {}, words = textOf(lang, kind), read = (answer) => checkedOf(answer, id, name, words, kind), fails = null, knows = sure }) {
  const view = doc.defaultView;
  // The delete on its way: its answer counts even when the dialog was taken away meanwhile.
  let sending = null;
  let leave = () => {};
  const answer = await kit.modal(anchor, (box, close) => {
    const h = (tag, className, text = "") => {
      const node = doc.createElement(tag);
      node.className = className;
      node.textContent = text;
      return node;
    };
    const button = (act, variant, tone) => {
      const node = h("button", "nk-button");
      node.type = "button";
      node.dataset.act = act;
      node.dataset.variant = variant;
      if (tone) {
        node.dataset.tone = tone;
      }
      return node;
    };
    box.className = "nk-dialog project-delete";
    box.dataset.tone = "error";
    box.setAttribute("role", "alertdialog");
    const mark = h("span", "nk-dialog-icon");
    mark.append(icon(glyph));
    const title = h("h2", "nk-dialog-title");
    title.id = "project-delete-title";
    const text = h("div", "project-delete-text");
    text.id = "project-delete-text";
    text.setAttribute("aria-live", "polite");
    box.setAttribute("aria-labelledby", title.id);
    box.setAttribute("aria-describedby", text.id);
    const list = h("ul", "nk-list project-delete-list");
    const middle = h("div", "project-delete-middle");
    const refusal = h("p", "project-delete-refusal");
    refusal.setAttribute("role", "alert");
    refusal.hidden = true;
    const actions = h("div", "nk-dialog-actions");
    box.append(mark, title, text, list, middle, refusal, actions);

    // The focus follows what is drawn, unless it is in another dialog over this one (the command's).
    const focus = (node) => {
      const now = doc.activeElement;
      if (!now || now === doc.body || !now.isConnected || box.contains(now)) {
        node.focus();
      }
    };
    // Once all of it is drawn: a list longer than its room scrolls, by the keys too.
    const reach = () => {
      if (list.scrollHeight > list.clientHeight + 1) {
        list.tabIndex = 0;
      }
    };
    const cancelOf = (label) => {
      const cancel = button("cancel", "text");
      cancel.classList.add("cancel");
      cancel.textContent = label;
      cancel.addEventListener("click", () => close(null));
      return cancel;
    };
    const linkTo = (hash, said) => {
      const link = h("a", "project-delete-link");
      link.href = hash;
      link.append(...said, icon("chevron-right"));
      link.addEventListener("click", (event) => {
        if (!event.ctrlKey && !event.metaKey && !event.shiftKey) {
          event.preventDefault();
          close({ hash });
        }
      });
      return link;
    };
    const frame = (state, { heading, lines, rows = [], label = "" }) => {
      box.dataset.state = state;
      title.textContent = heading;
      text.replaceChildren(...(lines.length ? [h("p", "nk-dialog-text", lines.join(" "))] : []));
      list.replaceChildren(...rows.map((row) => {
        const item = h("li", "");
        const said = [h("span", "project-delete-name", row.name), h("span", "project-delete-line", row.line)];
        item.append(...(row.hash ? [linkTo(row.hash, said)] : said));
        return item;
      }));
      list.hidden = !rows.length;
      list.setAttribute("aria-label", label);
      list.removeAttribute("tabindex");
      refusal.hidden = true;
      middle.replaceChildren();
    };

    const show = (found) => {
      if (found.state === "gone") {
        close({ deleted: false });
      } else if (found.state === "changed") {
        close({ changed: true });
      } else if (found.state === "held") {
        frame("held", { heading: found.heading || words.heldTitle(shown), lines: found.lines, rows: found.rows, label: words.list });
        middle.append(kit.commandButton(doc, found.command || heldCommand, { words: cli }));
        const cancel = cancelOf(found.tab ? words.cancel : words.close);
        actions.replaceChildren(cancel);
        if (found.tab) {
          const open = button("open", "filled");
          open.textContent = words.openProject(name);
          open.addEventListener("click", () => close({ tab: found.tab }));
          actions.append(open);
        }
        reach();
        focus(cancel);
      } else if (found.state === "failed") {
        frame("failed", { heading: words.failedTitle(shown), lines: found.lines });
        const cancel = cancelOf(words.close);
        actions.replaceChildren(cancel);
        if (found.again) {
          const again = button("again", "filled");
          again.textContent = words.again;
          again.addEventListener("click", ask);
          actions.append(again);
        }
        focus(cancel);
      } else {
        ready(found);
      }
    };

    // The delete that ends in the outcome (feedback). lost: an answer never came, so the object gone is this delete's.
    let lost = false;
    let already = false;
    const gone = (byOther) => {
      already = byOther;
      landed();
      return true;
    };
    const readAgain = async () => {
      const next = check ? read(await check()) : { state: "failed" };
      return next.state === "gone" ? gone(false) : next.state === "held" ? () => show(next) : null;
    };
    const sendOnce = async () => {
      sending = send();
      const done = await sending;
      if (!box.isConnected) {
        return false;
      }
      sending = null;
      if (done.ok) {
        return gone(false);
      }
      if (done.code === "Held") {
        return () => {
          refusal.className = "nk-notice";
          refusal.dataset.tone = "warning";
          refusal.textContent = words.waits;
          refusal.hidden = false;
        };
      }
      const next = read(done);
      if (next.state === "gone") {
        return gone(!lost);
      }
      if (next.state !== "failed" && knows(done)) {
        return () => show(next);
      }
      const red = fails ? fails(done) : failureOf(done, name, words, knows(done));
      lost = lost || !knows(done) || red.known === false;
      if (lost || done.status >= 500 || done.code === "Incomplete") {
        unsure();
      }
      // The reader's own words, when it has some and the screen gave no red of its own (fails); and while an answer is missing, no
      // refusal says that nothing was deleted.
      const why = !fails && knows(done) && next.lines.length ? { why: next.lines[0] } : {};
      return { ...red, ...why, ...(lost ? { known: false } : {}), check: lost ? readAgain : null };
    };
    const write = (ok, waits) => kit.settle(box, (done) => close(done ? { deleted: !already, said: true } : null), ok, {
      send: sendOnce, feedback: () => feedback(already), waits,
      // With no name to type, what was pressed.
      back: { focus: () => ((named ? box.querySelector('[data-act="name"]') : box.querySelector('[data-act="ok"]')) || box.querySelector(".cancel")).focus() },
    });

    const ready = (found) => {
      frame("ready", { heading: words.title(shown), lines: found.lines, rows: found.rows, label: words.goesList });
      const asks = named ? words.typeName(name) : name;
      const field = kit.field(doc, { name: "confirm-name", label: asks });
      // Whole, where the kit cuts a label: the person copies the name from it.
      field.querySelector(".nk-field-label").textContent = asks;
      const typed = field.querySelector("input");
      typed.dataset.act = "name";
      typed.autocomplete = "off";
      typed.spellcheck = false;
      typed.setAttribute("autocapitalize", "none");
      // None for what no command deletes by the name the person reads.
      const shows = command ? [kit.commandButton(doc, command, { words: cli })] : [];
      middle.append(...shows, ...(named ? [field] : []));
      const cancel = cancelOf(words.cancel);
      const ok = button("ok", "filled", "error");
      ok.textContent = words.remove;
      ok.disabled = named;
      actions.replaceChildren(cancel, ok);
      const right = () => !named || (exact ? typed.value : typed.value.trim()) === name;
      const first = named ? typed : cancel;
      typed.addEventListener("input", () => {
        ok.disabled = !right();
      });
      const act = () => {
        if (sending || !right()) {
          return;
        }
        refusal.hidden = true;
        if (feedback) {
          write(ok, [cancel, ...shows, typed]);
          return;
        }
        // Nothing leaves the dialog while the delete runs: its answer is said here.
        box.dataset.holding = "";
        cancel.disabled = true;
        typed.readOnly = true;
        sending = send();
        kit.busy(ok, () => sending).then((done) => {
          if (!box.isConnected) {
            return;
          }
          sending = null;
          delete box.dataset.holding;
          cancel.disabled = false;
          typed.readOnly = false;
          const next = done.ok ? { state: "done" } : read(done);
          if (next.state === "done") {
            close({ deleted: true });
          } else if (next.state === "failed") {
            refusal.textContent = next.lines[0];
            refusal.hidden = false;
            focus(first);
            if (!(done.status < 500) || done.code === "Incomplete") {
              unsure();
            }
          } else {
            show(next);
          }
        });
      };
      ok.addEventListener("click", act);
      typed.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
          event.preventDefault();
          act();
        }
      });
      reach();
      focus(first);
      return first;
    };

    // The dry run: Cancel holds the focus meanwhile, and an answer after the dialog closed is dropped.
    const ask = () => {
      frame("checking", { heading: words.title(shown), lines: [words.checking] });
      const cancel = cancelOf(words.cancel);
      const ok = button("ok", "filled", "error");
      ok.textContent = words.remove;
      ok.disabled = true;
      ok.setAttribute("aria-busy", "true");
      actions.replaceChildren(cancel, ok);
      focus(cancel);
      check().then((done) => {
        if (box.isConnected) {
          show(read(done));
        }
      });
      return cancel;
    };

    // The person left the screen under it (the browser's back): the question goes too, unless the delete is on its way.
    const moved = () => {
      if (!box.hasAttribute("data-holding")) {
        close(null);
      }
    };
    view.addEventListener("hashchange", moved);
    leave = () => view.removeEventListener("hashchange", moved);
    return known ? ready(known) : ask();
  });
  leave();
  if (!answer && sending) {
    const done = await sending;
    return done.ok || done.code === "NotFound" ? { deleted: done.ok } : null;
  }
  return answer || null;
}

// The nodes can-i is asked at, in order, for one of a screen: from the Organization down to a Project, or an Organization alone.
const pathTo = (screen, id) => (screen.kind === "organization"
  ? [{ kind: "organization", id }]
  : [{ kind: "organization", id: screen.org() }, ...screen.path(id).map((each) => ({ kind: "project", id: each }))]);

// nodeRights for a screen's Projects or its Organizations. mark: the section's data-* that says whether can-i answered
// ("asked" or "known"), for who waits on it: a test before an absence.
export function screenRights(deps, screen, question, mark) {
  const kind = screen.kind || "project";
  const rights = nodeRights({
    ask: screen.canI, gen: screen.gen, me: deps.me, question: (node) => question(node, kind),
    ...(kind === "organization" ? { scope: () => "" } : {}),
    asking: (pending) => {
      const key = kind === "organization" ? `${mark}Organization` : mark;
      const settled = !pending && deps.section.dataset[key] === "asked";
      deps.section.dataset[key] = pending ? "asked" : "known";
      if (settled && screen.answered) {
        screen.answered();
      }
    },
    known: () => {
      if (!deps.section.hidden) {
        screen.redraw();
      }
    },
  });
  return { refresh: rights.refresh, may: (id) => rights.may(pathTo(screen, id)) };
}

// A dialog closed after the list was drawn again under it: the button that opened it is gone, so the one drawn in its
// place (role's) takes the focus, else the row, else what the item's bar still offers.
export function giveBack({ doc, section }, screen, role, id, from) {
  const now = doc.activeElement;
  if (section.hidden || !from || from.isConnected || (now && now !== doc.body)) {
    return;
  }
  const key = CSS.escape(id);
  const kind = screen.kind || "project";
  const button = from.dataset.role === role ? screen.one.querySelector(`[data-role="${role}"][data-${kind === "project" ? "project" : "id"}="${key}"]`) : null;
  const places = [button, screen.button && screen.button(role), screen.rowsNode.querySelector(`[data-kind="${kind}"][data-id="${key}"]`), ...screen.one.querySelectorAll(".nk-item-bar button")];
  const next = places.find((each) => each && each.getClientRects().length);
  if (next) {
    next.focus({ preventScroll: true });
  }
}

// ---- The screens' part: { may(id), offers(id), remove(id, from), removeSeveral(ids, left, from), refocus() }.
// deps: the screen's own (doc, kit, icon, lang, token, section, activate). screen: kind ("project" unless given), send(sent, wait) and canI(question),
// each resolving the API's answer, gen() (its load), org() (its id),
// path(id) (the Project's ids from the root), node(id), tree() (every Project of the Organization), orgName(), command(id),
// cli(), rows() (the ids listed), rowsNode, one (the item's pane), filter,
// chosen(), active(), anchor(), drop(id) (out of the lists held), leave(id) (its item closes), open(id, tab), draw(),
// redraw() (the focus kept), load() and reloadMe(); answered(), when can-i's every answer is in, a no too, for a screen that says no only then; and,
// for a table of Projects whose rows are ticked (#4695), ended(id, end) as each one of several ends, toTick(), the checkbox of the first
// that stayed, button(role), the shell's own, and closed(), once a dialog left in doubt is gone and the lists are read. refocus() is called at the end of each draw.
export function projectDeleter(deps, screen) {
  const { doc, kit, section } = deps;
  const kind = screen.kind || "project";
  const rights = screenRights(deps, screen, deleteQuestion, "canDelete");
  let open = false;
  // The row that takes the focus while the lists are drawn again after a delete, and what had it before.
  let target = null;

  const refocus = () => {
    if (!target || section.hidden) {
      return;
    }
    const now = doc.activeElement;
    if (now && now !== doc.body && now.isConnected && now.getClientRects().length && !target.from.includes(now)) {
      return;
    }
    const row = target.id && screen.rowsNode.querySelector(`[data-kind="${kind}"][data-id="${CSS.escape(target.id)}"]`);
    const next = row || screen.filter;
    next.focus({ preventScroll: true });
    next.scrollIntoView({ block: "nearest" });
  };

  // What comes after: the Project out of the lists at once, its parent active when it was the active one, its item closed,
  // the focus on the next row, then everything read again. A person who moved away meanwhile is only told.
  function after(id, { org, at, shown, wasChosen, parent, from }) {
    if (screen.org() !== org) {
      return;
    }
    const wasActive = screen.active() === id;
    screen.drop(id);
    if (wasActive && deps.activate) {
      deps.activate(parent);
    }
    if (!section.hidden && doc.defaultView.location.hash === at) {
      if (wasChosen) {
        screen.leave(id);
      }
      const now = screen.rows();
      target = { id: nextRow(shown, id, now) || (now.includes(parent) ? parent : now[0] || null), from: [from] };
    }
    if (!section.hidden) {
      screen.draw();
    }
  }

  async function remove(id, from) {
    const node = screen.node(id);
    if (open || !node) {
      return;
    }
    open = true;
    target = null;
    const lang = deps.lang();
    const words = textOf(lang, kind);
    const parent = parentNameOf(screen.tree(), id, screen.orgName());
    const shown = parent === null ? node.name : words.placed(node.name, parent);
    // A 403 says the rights held here are old.
    const sent = (dryRun, wait) => screen.send(deleteRequest(id, deps.token(), dryRun, kind), wait).then((done) => {
      if (done.status === 403) {
        rights.refresh();
      }
      return done;
    });
    const was = { org: screen.org(), at: doc.defaultView.location.hash, shown: screen.rows(), wasChosen: screen.chosen() === id, parent: node.parent || null, from };
    let reread = null;
    let answer = null;
    // Out of the lists as soon as it is known to be gone, so the green goes onto them without it.
    let taken = false;
    const landed = () => {
      if (!taken) {
        taken = true;
        after(id, was);
      }
    };
    const ends = words.ends(shown);
    try {
      const command = screen.command(id);
      answer = await deleteDialog(screen.anchor(from), { doc, kit, lang, icon: deps.icon }, {
        kind, id, name: node.name, shown, command, heldCommand: `${command} --cascade --dry-run`, cli: screen.cli(),
        check: () => sent(true, CHECK_FOR),
        send: () => sent(false, ACT_FOR),
        feedback: (already) => ({ ...ends, ...(already ? { saved: ends.already } : {}) }), landed,
        unsure: () => {
          if (screen.org() === was.org) {
            reread = screen.load();
          }
        },
      });
    } finally {
      open = false;
    }
    if (answer && answer.tab) {
      screen.open(id, answer.tab);
      return;
    }
    if (!answer && !reread) {
      if (doc.defaultView.location.hash === was.at) {
        giveBack(deps, screen, "delete", id, from);
      }
      return;
    }
    try {
      if (answer) {
        landed();
        refocus();
        // Gone before anything was pressed: no green said it.
        if (!answer.said) {
          kit.snack(screen.anchor(null), (answer.deleted ? ends.saved : ends.already).join(""));
        }
        if (screen.org() === was.org) {
          await screen.load();
        }
      } else {
        // Closed after a delete with no answer: the lists read behind say whether it went.
        await reread;
        if (screen.closed) {
          screen.closed();
        }
        const now = screen.rows();
        target = { id: now.includes(id) ? id : nextRow(was.shown, id, now), from: [] };
        refocus();
      }
      // The person's teams and the bar's context follow; the screen may draw once more, so the focus is held until then.
      await screen.reloadMe();
    } finally {
      target = null;
    }
  }

  // One of several, as delete-several.js's end: what the API says of this delete, and, when no answer came, what a dry run says of the Project now.
  async function removeOne(id, name, words) {
    const sent = (dryRun, wait) => screen.send(deleteRequest(id, deps.token(), dryRun, kind), wait);
    const done = await sent(false, ACT_FOR);
    if (done.status === 403) {
      rights.refresh();
    }
    if (done.ok || done.code === "NotFound") {
      return { done: true, already: !done.ok };
    }
    if (done.code === "Held") {
      return { done: false, why: words.waits };
    }
    if (done.code === "InUse") {
      const names = namesOf(objects(done.holds).map((each) => said(each.name)), words.several);
      return { done: false, why: names ? words.several.stays(names) : words.holdsSome };
    }
    const red = failureOf(done, name, words);
    if (red.known === false) {
      const now = await sent(true, CHECK_FOR);
      return now.code === "NotFound" ? { done: true } : { done: false, known: false, why: red.why, stop: !done.status };
    }
    return { done: false, why: red.why, stop: done.status === 401 };
  }

  // Several (#4695): what goes with each is read first, by the API's dry run, and said under its name; then one call each, the deepest first.
  // left: how many of the ticked are not asked about.
  async function removeSeveral(ids, left, from) {
    const nodes = ids.map((id) => screen.node(id)).filter(Boolean);
    if (open || !nodes.length) {
      return;
    }
    open = true;
    target = null;
    const lang = deps.lang();
    const words = textOf(lang, kind);
    const was = { org: screen.org(), at: doc.defaultView.location.hash, shown: screen.rows(), active: screen.active() ? screen.path(screen.active()) : [] };
    const here = () => !section.hidden && screen.org() === was.org && doc.defaultView.location.hash === was.at;
    const shownOf = ({ id, name }) => {
      const parent = parentNameOf(screen.tree(), id, screen.orgName());
      return parent === null ? name : words.placed(name, parent);
    };
    let ends = null;
    try {
      const answers = new Map();
      await kit.busy(from, async () => {
        const queue = [...nodes];
        await Promise.all(Array.from({ length: FLIGHT }, async () => {
          for (let node = queue.shift(); node; node = queue.shift()) {
            answers.set(node.id, await screen.send(deleteRequest(node.id, deps.token(), true, kind), CHECK_FOR));
          }
        }));
      });
      // The person went on meanwhile: nothing opens over another screen.
      if (!here()) {
        return;
      }
      const plan = severalPlan(nodes.map((node) => ({ id: node.id, name: node.name, depth: screen.path(node.id).length, answer: answers.get(node.id) })), words)
        .map((each) => ({ ...each, shown: shownOf(each) }));
      const none = plan.every((each) => each.stays);
      const { several } = words;
      const text = none ? (plan.some((each) => each.held) ? several.heldText : several.noneText) : several.text;
      ends = await deleteSeveral(screen.anchor(from), { doc, kit, lang, icon: deps.icon }, {
        items: plan, nameOf: (each) => each.shown, lineOf: (each) => each.line, none,
        title: none ? several.noneTitle : several.title(plan.filter((each) => !each.stays).length, plan.length), text: [text, ...(left ? [several.leftOut(left)] : [])].join(" "),
        part: several.part, saved: several.saved(plan.map((each) => each.shown)),
        send: (each) => (each.stays ? { done: false, why: each.line } : removeOne(each.id, each.name, words)),
        ended: (each, end) => {
          if (screen.org() !== was.org) {
            return;
          }
          screen.ended(each.id, end);
          if (end.done) {
            screen.drop(each.id);
          }
          if (!section.hidden) {
            screen.draw();
          }
        },
      });
    } finally {
      open = false;
    }
    if (!ends || screen.org() !== was.org) {
      return;
    }
    // The active Project gone, the nearest one over it that stayed is the active one.
    if (was.active.length && deps.activate && !screen.node(was.active[was.active.length - 1])) {
      deps.activate([...was.active].reverse().find((id) => screen.node(id)) || null);
    }
    const focus = () => {
      const went = ends.find(({ end }) => end.done);
      const next = went && nextRow(was.shown, went.item.id, screen.rows());
      const row = next && screen.rowsNode.querySelector(`[data-kind="${kind}"][data-id="${CSS.escape(next)}"]`);
      (screen.toTick() || row || screen.filter).focus({ preventScroll: true });
    };
    if (here()) {
      focus();
    }
    await screen.load();
    await screen.reloadMe();
  }

  return {
    may: rights.may,
    // The same for a row that is ticked: null while can-i has not answered, so nobody is shown a no that is none.
    offers: (id) => rights.may(id) || (section.dataset.canDelete === "asked" ? null : false),
    // Whether its dialog is on the screen.
    asking: () => open,
    remove,
    removeSeveral,
    refocus,
  };
}
