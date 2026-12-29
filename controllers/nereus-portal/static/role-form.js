// The Roles screen's writes (#3418): New role and Edit role, whose rules are added and removed one by one from what the instance
// serves (GET /v1/core/kinds), and Delete. What the button does is said over it, in the sheet's foot, before it is pressed.
//
// Each sends what the CLI sends (PUT and DELETE /v1/authorization/roles/{name}), and the command and the YAML shown do the same.
// The API decides: a refusal is one short sentence of this module, never the API's own message. Every text through textContent.

import { deletion, mark, replacement } from "./actions.js";
import { ACT_FOR, CHECK_FOR, sure, whyUnsure } from "./onboard.js";
import { readRequest } from "./organizations.js";
import { deleteSeveral } from "./delete-several.js";
import { deleteDialog } from "./project-delete.js";
import { BINDINGS, KINDS, NAME, ROLES, VERBS, bindingsOf, cap, exact, HELD, kindName, madeOf, reachOf, ruleRow, sameNode, whoOf } from "./role-rules.js";
import { lockField } from "./team-form.js";
import { shellWord, textOf as teamWords } from "./teams.js";
import { scalar, yamlLines } from "./yaml.js";

export const API_VERSION = "authorization.getnereus.dev/v1alpha1";
// The API's limits on a Role (reefs/authorization/roles.yaml).
const RULES_MOST = 64;

const TEXTS = {
  en: {
    lang: "en",
    cancel: "Cancel", close: "Close", save: "Save",
    newRole: "New role", editRole: (name) => `Edit role ${name}`,
    name: "Name", nameHelp: "Lowercase letters, digits and '-', starting with a letter.", nameKept: "A role keeps its name.",
    nameInvalid: "A name takes lowercase letters, digits and '-', starting with a letter, at most 63.", nameTaken: "Another role has this name: choose another.",
    required: (label) => `${label} is required.`,
    given: "Where it can be given", givenHelp: "There and in everything under it.", givenKept: "A role stays where it was created.",
    whole: "The whole installation", aProject: "Another Project…", chooseProject: "Choose the Project",
    rules: "Rules", addRule: "Add a rule", removeRule: (words) => `Remove the rule: ${words}`, added: "new", needsRule: "A role needs one rule at least.", mostRules: `A role takes ${RULES_MOST} rules at most.`,
    reef: "Reef", everyReef: "Every Reef", kindsOf: "What", allKinds: "All of them", may: "May", allVerbs: "Everything",
    chips: { see: "See", create: "Create", apply: "Change", delete: "Delete", deploy: "Deploy", connect: "Connect" },
    chooseRule: "Choose what, and what it may do.", add: "Add rule", hasRule: "The role has this rule already.", pending: "Add this rule first, or cancel it.",
    kindsReading: "Reading what this instance offers…", kindsUnread: "What this instance offers could not be read.", again: "Try again",
    newReach: "Nobody gets anything until you give this role.", waitsFirst: "It waits for approval first.", everythingReach: { all: "This role gives everything to whoever has it.", allButConnect: "Whoever has it may do everything, but not connect to an Environment." },
    editReach: (n) => `It changes at once for the ${n} ${n === 1 ? "Binding" : "Bindings"} of this role.`, editReachSeen: (n) => `It changes at once for whoever has it, ${n} ${n === 1 ? "Binding" : "Bindings"} you can see.`,
    editNobody: "Nobody has this role yet.", editUnseen: "It changes at once for whoever has it.",
    changes: (added, removed) => [added && `${added} ${added === 1 ? "rule" : "rules"} added`, removed && `${removed} removed`].filter(Boolean).join(", "),
    waits: (name) => `Role ${name} waits for approval`,
    // What each write ends in (#4535, outcome.js): its titles, each in its parts, why nobody knows, and what comes next.
    ends: {
      create: (name) => ({ saved: ["Role ", name, " created"], failed: ["Role ", name, " was not created"], unknown: ["Role ", name, " may not have been created"] }),
      save: (name) => ({ saved: ["Role ", name, " saved"], failed: ["Role ", name, " was not saved"], unknown: ["Role ", name, " may not have been saved"] }),
      remove: (name) => ({ saved: ["Role ", name, " deleted"], failed: ["Role ", name, " was not deleted"], unknown: ["Role ", name, " may not have been deleted"], already: ["Role ", name, " was already deleted"], again: ["Role ", name, " was deleted, then created again"] }),
      // A role the try before made, whose last choice was not written over it.
      part: (name) => ({ saved: ["Role ", name, " created"], failed: ["Role ", name, " was created, without the last change"], unknown: ["Role ", name, " was created, but may not have the last change"] }),
    },
    silent: "The API did not answer in time.", lost: "The connection dropped before the API answered.",
    unread: "It could not be read, so it is not known whether it was done.", notRead: "The role could not be read, so nothing changed.", notYet: "It is not saved yet.",
    madeBefore: (name) => `Role ${name} was created by the try before this one. Save again to create this one too.`,
    madeWaits: (name) => `Role ${name} was asked for by the try before this one, and waits for approval. Save again to create this one too.`,
    waitsAsIs: (name) => `Role ${name} was asked for by the try before this one, and waits for approval as it was: it takes no change until then.`,
    notChanged: (name) => `Role ${name} was created by the try before this one, without the last change.`,
    after: { check: "Check the list before you try again.", kept: "What you typed is still in the form.", signin: "What you typed is still in the form: copy it, then sign in again.", again: "Try again in a moment." },
    deletion: {
      remove: "Delete", cancel: "Cancel", close: "Close", again: "Try again", checking: "Checking who has it…", list: "Who has it", goesList: "",
      title: (name) => `Delete ${name}?`, heldTitle: (name) => `${name} is still in use`, failedTitle: (name) => `${name} was not deleted`,
    },
    deleteSeveral: {
      title: (n) => `Delete ${n} roles?`, text: "A role somebody has is not deleted, so nobody loses access.", leftOut: (n) => `${n} selected ${n === 1 ? "is" : "are"} left out: you cannot delete ${n === 1 ? "it" : "them"} here.`,
      part: (done, all) => `${done} of ${all} roles deleted`, remade: "It was deleted and made again since you selected it: this one stays.", saved: (names) => (names.length > 3 ? ["", `${names.length} roles`, " deleted"] : ["Roles ", names.join(", "), " deleted"]),
    },
    deleteText: "Nobody has it, so nobody loses access.", heldText: "Remove the access of these first.", heldUnseen: "Somebody you cannot see has it.",
    reasons: {
      more: "It allows more than you have there: ask an administrator.", forbidden: "You may not do this: ask an administrator.", last: "The last administrator would lose access, so nothing changed.",
      builtIn: "The platform's administrator role never changes.", changed: "It changed meanwhile: close and open it again.", writing: "Another change was being written: try again.", held: "It is not approved, so it takes no change.", gone: "This role no longer exists.", place: "This place no longer exists.",
      invalid: "The platform did not take it: check the fields.", ended: "Your session ended: sign in again.", busy: "Too many requests: wait a moment and try again.",
      down: "The platform could not check it, so nothing changed.", silent: "The platform did not answer: try again.",
    },
  },
  "pt-BR": {
    lang: "pt-BR",
    cancel: "Cancelar", close: "Fechar", save: "Salvar",
    newRole: "Novo papel", editRole: (name) => `Editar o papel ${name}`,
    name: "Nome", nameHelp: "Letras minúsculas, dígitos e '-', começando por uma letra.", nameKept: "Um papel mantém o nome.",
    nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', começando por uma letra, até 63.", nameTaken: "Outro papel tem este nome: escolha outro.",
    required: (label) => `${label} é obrigatório.`,
    given: "Onde pode ser dado", givenHelp: "Ali e em tudo abaixo.", givenKept: "Um papel fica onde foi criado.",
    whole: "A instalação inteira", aProject: "Outro Projeto…", chooseProject: "Escolha o Projeto",
    rules: "Regras", addRule: "Adicionar uma regra", removeRule: (words) => `Tirar a regra: ${words}`, added: "nova", needsRule: "Um papel precisa de uma regra, pelo menos.", mostRules: `Um papel leva no máximo ${RULES_MOST} regras.`,
    reef: "Reef", everyReef: "Todos os Reefs", kindsOf: "O quê", allKinds: "Todos", may: "Pode", allVerbs: "Tudo",
    chips: { see: "Ver", create: "Criar", apply: "Alterar", delete: "Apagar", deploy: "Fazer deploy", connect: "Conectar" },
    chooseRule: "Escolha o quê, e o que pode fazer.", add: "Adicionar", hasRule: "O papel já tem esta regra.", pending: "Adicione antes esta regra, ou cancele-a.",
    kindsReading: "Lendo o que esta instância oferece…", kindsUnread: "Não foi possível ler o que esta instância oferece.", again: "Tentar de novo",
    newReach: "Ninguém recebe nada até você dar este papel.", waitsFirst: "Antes, espera aprovação.", everythingReach: { all: "Este papel dá tudo a quem o tiver.", allButConnect: "Quem o tiver pode tudo, menos conectar a um Environment." },
    editReach: (n) => `Muda na hora para ${n === 1 ? "o 1 Binding" : `os ${n} Bindings`} deste papel.`, editReachSeen: (n) => `Muda na hora para quem o tem, ${n} ${n === 1 ? "Binding" : "Bindings"} que você pode ver.`,
    editNobody: "Ninguém tem este papel ainda.", editUnseen: "Muda na hora para quem o tem.",
    changes: (added, removed) => [added && `${added} ${added === 1 ? "regra nova" : "regras novas"}`, removed && `${removed} ${removed === 1 ? "tirada" : "tiradas"}`].filter(Boolean).join(", "),
    waits: (name) => `Papel ${name} espera aprovação`,
    ends: {
      create: (name) => ({ saved: ["Papel ", name, " criado"], failed: ["Papel ", name, " não foi criado"], unknown: ["Papel ", name, " pode não ter sido criado"] }),
      save: (name) => ({ saved: ["Papel ", name, " salvo"], failed: ["Papel ", name, " não foi salvo"], unknown: ["Papel ", name, " pode não ter sido salvo"] }),
      remove: (name) => ({ saved: ["Papel ", name, " apagado"], failed: ["Papel ", name, " não foi apagado"], unknown: ["Papel ", name, " pode não ter sido apagado"], already: ["Papel ", name, " já tinha sido apagado"], again: ["Papel ", name, " foi apagado, e depois criado de novo"] }),
      part: (name) => ({ saved: ["Papel ", name, " criado"], failed: ["Papel ", name, " foi criado, sem a última mudança"], unknown: ["Papel ", name, " foi criado, mas pode não ter a última mudança"] }),
    },
    silent: "A API não respondeu a tempo.", lost: "A conexão caiu antes de a API responder.",
    unread: "Não foi possível lê-lo, então não se sabe se foi feito.", notRead: "Não foi possível ler o papel, então nada mudou.", notYet: "Ainda não foi salvo.",
    madeBefore: (name) => `O papel ${name} foi criado pela tentativa anterior. Salve de novo para criar este também.`,
    madeWaits: (name) => `O papel ${name} foi pedido pela tentativa anterior, e espera aprovação. Salve de novo para criar este também.`,
    waitsAsIs: (name) => `O papel ${name} foi pedido pela tentativa anterior, e espera aprovação como estava: até lá, não muda.`,
    notChanged: (name) => `O papel ${name} foi criado pela tentativa anterior, sem a última mudança.`,
    after: { check: "Confira a lista antes de tentar de novo.", kept: "O que você digitou continua no formulário.", signin: "O que você digitou continua no formulário: copie e entre de novo.", again: "Tente de novo daqui a pouco." },
    deletion: {
      remove: "Apagar", cancel: "Cancelar", close: "Fechar", again: "Tentar de novo", checking: "Vendo quem o tem…", list: "Quem tem", goesList: "",
      title: (name) => `Apagar ${name}?`, heldTitle: (name) => `${name} ainda está em uso`, failedTitle: (name) => `${name} não foi apagado`,
    },
    deleteSeveral: {
      title: (n) => `Apagar ${n} papéis?`, text: "Um papel que alguém tem não é apagado, então ninguém perde acesso.", leftOut: (n) => (n === 1 ? "1 selecionado fica de fora: você não pode apagá-lo aqui." : `${n} selecionados ficam de fora: você não pode apagá-los aqui.`),
      part: (done, all) => `${done} de ${all} papéis apagados`, remade: "Ele foi apagado e criado de novo desde que você o selecionou: este fica.", saved: (names) => (names.length > 3 ? ["", `${names.length} papéis`, " apagados"] : ["Papéis ", names.join(", "), " apagados"]),
    },
    deleteText: "Ninguém o tem, então ninguém perde acesso.", heldText: "Tire antes o acesso destes.", heldUnseen: "Alguém que você não pode ver o tem.",
    reasons: {
      more: "Ele permite mais do que você tem ali: peça a um administrador.", forbidden: "Você não pode fazer isto: peça a um administrador.", last: "O último administrador perderia o acesso, então nada mudou.",
      builtIn: "O papel de administrador da plataforma nunca muda.", changed: "Ele mudou nesse meio-tempo: feche e abra de novo.", writing: "Outra mudança estava sendo gravada: tente de novo.", held: "Ele não está aprovado, então não muda.", gone: "Este papel não existe mais.", place: "Este lugar não existe mais.",
      invalid: "A plataforma não aceitou: confira os campos.", ended: "Sua sessão terminou: entre de novo.", busy: "Muitos pedidos: espere um pouco e tente de novo.",
      down: "A plataforma não conseguiu verificar, então nada mudou.", silent: "A plataforma não respondeu: tente de novo.",
    },
  },
};

export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

// ---- The requests, as the CLI sends them.
const at = (name) => `${ROLES}/${encodeURIComponent(name)}`;
export const createRequest = (name, spec, accessToken) => replacement(at(name), { spec, mustNotExist: true }, accessToken);
export const applyRequest = (name, spec, accessToken) => replacement(at(name), { spec, mustNotExist: false }, accessToken);
export const deleteRequest = (name, accessToken, dryRun) => deletion(`${at(name)}${dryRun ? "?dryRun=true" : ""}`, accessToken);

const ownerFlag = (owner) => (owner ? [`--owner ${owner.kind.toLowerCase()}/${shellWord(owner.id)}`] : []);
export const createCommand = (name, rules, owner) => [`nereus authorization role create ${name ? shellWord(name) : "<name>"}`, ...rules.map((rule) => `--rule '${exact(rule)}'`), ...ownerFlag(owner)].join(" ");
export const deleteCommand = (name) => `nereus authorization role delete ${shellWord(name)}`;
export const yamlOf = (kind, name, spec) => [`apiVersion: ${API_VERSION}`, `kind: ${kind}`, "metadata:", `  name: ${name && name !== "<name>" ? scalar(name) : "<name>"}`, "spec:", ...yamlLines(spec, "  "), ""].join("\n");

// The same object, whatever the order of its keys: what another person may have changed since the form opened.
export function sameSpec(one, other) {
  const plain = (value) => (Array.isArray(value) ? value.map(plain) : value && typeof value === "object" ? Object.keys(value).sort().map((key) => [key, plain(value[key])]) : value);
  return JSON.stringify(plain(one)) === JSON.stringify(plain(other));
}

// Whether the API refused because it gives more than the person has (#3418): its code is every refusal's Forbidden, so its
// sentence is what tells.
export const givesMore = (found) => found.code === "Forbidden" && /never gives more than they have/.test(found.message || "");

// A Refused that is not the last administrator's (api/last_administrator.py marks its own): the cluster's, in its own words.
export const clusterRefused = (found) => found.code === "Refused" && !found.lastAdministrator;

// Why nothing changed, in one short sentence.
export function reasonOf(found, reasons) {
  if (givesMore(found)) {
    return reasons.more;
  }
  if (clusterRefused(found) && found.message) {
    return found.message;
  }
  const byCode = { Refused: reasons.last, BuiltIn: reasons.builtIn, Conflict: reasons.writing, Held: reasons.held, NotFound: reasons.gone, OwnerNotFound: reasons.place };
  const byStatus = { 401: reasons.ended, 403: reasons.forbidden, 429: reasons.busy };
  if (Object.hasOwn(byCode, found.code)) {
    return byCode[found.code];
  }
  if (Object.hasOwn(byStatus, found.status)) {
    return byStatus[found.status];
  }
  return !found.status ? reasons.silent : found.status < 500 ? reasons.invalid : reasons.down;
}

// ---- The editor's pure part.
// What GET /v1/core/kinds answers, by Reef: [[reef, [plural, ...]], ...], in the alphabet's order.
export function offeredOf(items) {
  const reefs = new Map();
  for (const { reef, plural } of Array.isArray(items) ? items : []) {
    if (reef && plural) {
      reefs.set(reef, [...(reefs.get(reef) || []), plural].sort());
    }
  }
  return [...reefs].sort(([one], [other]) => (one < other ? -1 : 1));
}

// The verbs after a chip is pressed: "see" is list and get, "*" is all of them, and connect stays beside it, which "*" never gives (#3440).
export function pressed(verbs, id) {
  const has = (each) => verbs.includes(each);
  const all = (each) => each === "*" || each === "connect";
  const next = id === "see" ? (has("list") && has("get") ? verbs.filter((each) => each !== "list" && each !== "get") : [...verbs.filter((each) => each !== "*"), "list", "get"])
    : has(id) ? verbs.filter((each) => each !== id) : id === "*" ? [...verbs.filter(all), "*"] : [...(id === "connect" ? verbs : verbs.filter((each) => each !== "*")), id];
  return [...(next.includes("*") ? ["*"] : []), ...VERBS.filter((verb) => next.includes(verb))];
}

// ---- The pieces of a form. ui: the screen's own (roles.js): doc, kit, deps, h, button, ask, may, state, placed, heldBy, anchor, load.
// A choice of one among a few: the team form's Owner field, a button that opens the kit's menu.
export function pickField(ui, { name, label, value, tile, help = "", locked = false, open }) {
  const { h, deps } = ui;
  const box = h("div", "nk-field team-owner");
  const button = ui.button("nk-field-input team-owner-pick", null, { pick: name });
  button.disabled = locked;
  const tiled = h("span", "nk-pick-tile");
  tiled.setAttribute("aria-hidden", "true");
  tiled.append(deps.icon(tile));
  const end = h("span", locked ? "team-lock" : "team-owner-expand");
  end.setAttribute("aria-hidden", "true");
  end.append(deps.icon(locked ? "lock" : "expand-more"));
  button.append(tiled, h("span", "team-owner-path", value), end);
  button.setAttribute("aria-label", `${label}: ${value}`);
  if (!locked) {
    button.setAttribute("aria-haspopup", "menu");
    button.addEventListener("click", () => open(button));
  }
  const line = h("span", "nk-field-help", help);
  line.hidden = !help;
  const error = h("span", "nk-field-error");
  error.hidden = true;
  box.append(h("span", "nk-field-label", label), button, line, error);
  return box;
}

export const nodeIcon = (owner) => (!owner ? "hub" : owner.kind === "Organization" ? "apartment" : owner.kind === "Environment" ? "cloud" : "account-tree");

// Where a role, or a Binding, sits: the whole installation, the bar's Organization, its Project, more, and any other Project by the
// bar's own panel. allowed(owner): whether it is offered; pick(owner) once chosen.
export function placeField(ui, { name, label, value, help, locked = false, more = [], allowed, pick }) {
  const { deps, kit } = ui;
  const words = textOf(deps.lang());
  const organization = deps.organization();
  const project = deps.active();
  const nodes = [null, ...(organization ? [{ kind: "Organization", id: organization }] : []), ...(project ? [{ kind: "Project", id: project }] : []), ...more]
    .filter((node, index, all) => all.findIndex((each) => sameNode(each, node)) === index);
  const open = async (button) => {
    const offered = nodes.filter(allowed);
    const entries = offered.map((node, index) => ({ id: `node:${index}`, label: ui.placed(node).title, checked: sameNode(node, value) }));
    const picked = await kit.menu(button, [[...entries, ...(deps.choose && organization ? [{ id: "project", label: words.aProject }] : [])]]);
    if (picked === "project") {
      await deps.choose(button, { value: value && value.kind === "Project" ? value.id : null, title: words.chooseProject, pick: (id) => id && pick({ kind: "Project", id }) });
    } else if (picked) {
      pick(offered[Number(picked.slice(5))]);
    }
  };
  return pickField(ui, { name, label, value: ui.placed(value).title, tile: nodeIcon(value), help, locked, open });
}

// One or several of a few: the kit's chips, pressed or not. label: what a reader calls the group.
export function chipsOf(ui, { name, label, options, on, press }) {
  const box = ui.h("div", "nk-chips role-chips");
  box.setAttribute("role", "group");
  box.setAttribute("aria-label", label);
  box.dataset.chips = name;
  box.append(...options.map((each) => {
    const chip = ui.button("nk-chip", each.label, { id: each.id });
    chip.setAttribute("aria-pressed", String(on(each.id)));
    chip.addEventListener("click", () => press(each.id));
    return chip;
  }));
  return box;
}

// A refusal at the form's top, and the way to sign in when that is what it takes.
export function refusalLine(ui) {
  const node = ui.h("p", "nk-notice");
  node.dataset.tone = "error";
  node.setAttribute("role", "alert");
  node.hidden = true;
  return {
    node,
    say: (text, ended = false) => {
      const again = ui.button("nk-button", ui.words().signinAgain, { variant: "text", act: "signin" });
      again.addEventListener("click", () => ui.deps.again());
      node.replaceChildren(ui.h("span", "", text), ...(ended ? [again] : []));
      node.hidden = !text;
      if (text) {
        node.scrollIntoView({ block: "nearest" });
      }
    },
  };
}

// What the button does, over the buttons, while the form scrolls under it.
export function foot(ui, form) {
  const node = ui.h("p", "nk-notice role-gives");
  node.setAttribute("role", "status");
  form.closest(".nk-sheet").querySelector(".nk-sheet-actions").before(node);
  return (text, { small = "", warning = false } = {}) => {
    node.toggleAttribute("data-tone", false);
    if (warning) {
      node.dataset.tone = "warning";
    }
    const said = ui.h("span", "", text);
    said.append(...(small ? [ui.h("small", "", small)] : []));
    node.replaceChildren(...(warning ? [ui.deps.icon("attention")] : []), said);
  };
}

// Whether what the form creates at a place waits for approval: no until can-i says it of that place, and then told() draws the foot again.
export function holdOf(ui, kinds, told) {
  let at = null;
  let held = false;
  return (owner) => {
    const now = owner ? `${owner.kind}/${owner.id}` : "";
    if (now !== at) {
      at = now;
      held = false;
      ui.holds(kinds, owner).then((answer) => {
        if (answer && at === now) {
          held = true;
          told();
        }
      }).catch((error) => console.error(error));
    }
    return held;
  };
}

export function typing(input) {
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("autocapitalize", "none");
  input.maxLength = 63;
}

// ---- What a write ends in (#4535, outcome.js).
// The red of a write that did not go through: why, in one short sentence, and what comes next; known: false when no answer of
// the API's says whether it was done. typed: whether the box is a form, whose fields are kept.
export function failureOf(found, words, { why = reasonOf(found, words.reasons), typed = true } = {}) {
  if (!sure(found)) {
    return { known: false, why: whyUnsure(found, words.lang, found.late ? words.silent : words.lost), next: words.after.check };
  }
  const signin = found.status === 401;
  return { signin, why, next: typed ? (signin ? words.after.signin : words.after.kept) : found.status >= 500 ? words.after.again : "" };
}

// The same when what a lost write left could not be read (found: the read's answer): nothing is sent again before it is.
export function unreadOf(found, words, { typed = true } = {}) {
  const signin = found.status === 401;
  return { known: false, signin, why: signin ? words.reasons.ended : words.unread, next: !signin ? words.after.check : typed ? words.after.signin : "" };
}

// What the API holds at a url now: { object, held }, { none: true } when its own answer says that there is none (a bare 404 is a
// proxy's), or { unread }, the answer that says nothing.
export async function stored(ui, url) {
  const found = await ui.ask(readRequest(url, ui.deps.token()), CHECK_FOR);
  if (found.ok && found.body && found.body.object) {
    const { object } = found.body;
    return { object, held: Boolean(((object.metadata || {}).annotations || {})[HELD]) };
  }
  return found.code === "NotFound" ? { none: true } : { unread: found.ok ? {} : found };
}

// The clocks of the browser and of the API may differ by this much.
const SKEW_MS = 60_000;

// The creates of one form, each sent once: after one whose answer never came the API is read before anything else is sent.
// at(name): its url; create and apply(name, spec, token): its requests; listed(name): whether the lists had one before.
// send({ name, spec, ... }) resolves { done, held }; { other, held }, what an earlier try made under another name, to be said before
// this one goes; { unread }; or { found }, the API's refusal, or no sure answer. mine: an earlier try made this one with another
// spec; held too: it waits for an approval as it was, and nothing was sent. settle(wanted): the same of what is there, sending nothing.
export function creates(ui, { at, create, apply, listed }) {
  const lost = new Map();
  const left = async (each, wanted) => {
    const now = await stored(ui, at(each.wanted.name));
    if (now.unread || now.none) {
      return now.unread ? now : {};
    }
    const own = !each.listed && each.specs.some((spec) => sameSpec(spec, now.object.spec));
    // Only one made since is taken for this form's: somebody else's is never written over.
    const since = own && Date.parse((now.object.metadata || {}).creationTimestamp || "") >= each.at - SKEW_MS;
    if (each.wanted.name === wanted.name) {
      return own && sameSpec(now.object.spec, wanted.spec) ? { done: true, held: now.held } : since ? { mine: true, held: now.held } : {};
    }
    lost.delete(each.wanted.name);
    return since ? { other: each.wanted, held: now.held } : {};
  };
  const settle = async (wanted) => (lost.has(wanted.name) ? left(lost.get(wanted.name), wanted) : {});
  const send = async (wanted) => {
    for (const each of [...lost.values()].filter((one) => one.wanted.name !== wanted.name)) {
      const now = await left(each, wanted);
      if (now.unread || now.other) {
        return now;
      }
    }
    const before = await settle(wanted);
    if (before.done || before.unread || (before.mine && before.held)) {
      return before;
    }
    const { name, spec } = wanted;
    const kept = lost.get(name) || { wanted, specs: [], at: Date.now(), listed: listed(name) };
    // What the try before made is this form's: the last choice is written over it.
    const found = await ui.ask((before.mine ? apply : create)(name, spec, ui.deps.token()), ACT_FOR);
    if (found.ok) {
      return { done: true, held: (found.body && found.body.held) || false };
    }
    const silent = !sure(found);
    if (silent) {
      kept.specs.push(spec);
      lost.set(name, kept);
    }
    if (silent || (found.code === "AlreadyExists" && lost.has(name))) {
      const now = await settle(wanted);
      if (now.done || (now.unread && !silent)) {
        return now;
      }
      if (now.mine && !silent) {
        return send(wanted);
      }
    }
    return { found, mine: Boolean(before.mine) };
  };
  return { send, settle, unsure: () => lost.size > 0 };
}

// A delete of the object made (role-rules.js's madeOf) at a url, for deleteDialog: after one whose answer never came the API is
// read before anything else is sent, and one made again under the name is not the one asked about. request(dryRun): its request;
// whyOf(answer): why it was refused. again(): whether another took its place, which stays.
const GONE = { ok: false, status: 404, code: "NotFound" };
export function deletes(ui, { url, made, request, words, whyOf }) {
  let lost = false;
  let unread = false;
  let again = false;
  const settled = async () => {
    const now = await stored(ui, url);
    again = Boolean(now.object) && madeOf(now.object) !== made;
    return now.none || again ? GONE : now.unread || null;
  };
  return {
    again: () => again,
    check: async () => (lost && (await settled())) || ui.ask(request(true), CHECK_FOR),
    send: async () => {
      const now = lost ? await settled() : null;
      unread = Boolean(now) && now !== GONE;
      if (now) {
        return now;
      }
      const found = await ui.ask(request(false), ACT_FOR);
      lost = lost || !sure(found);
      return found.ok && found.body && found.body.held ? { ok: false, status: 409, code: "Held" } : found;
    },
    fails: (found) => (unread ? unreadOf(found, words, { typed: false }) : failureOf(found, words, { why: whyOf(found), typed: false })),
  };
}

// ---- New role and Edit role, which end in the outcome that fills the form (#4535). landed(name) is called as soon as it is saved, under
// the green. Resolves { name, held }, held the answer's field, or true, when a Gate holds it until it is approved, or null.
export async function roleSheet(ui, from, { role = null, start = null, landed = () => {} } = {}) {
  const { h, kit, deps, doc, state } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  const cli = teamWords(lang).cli;
  const before = role ? role.rules.map(exact) : [];
  let rules = role ? [...role.rules] : [];
  let owner = role ? role.owner : start;
  const form = h("div", "team-form role-form");
  const refusal = refusalLine(ui);
  const nameBox = kit.field(doc, { name: "name", label: words.name, value: role ? role.name : "", required: !role, readonly: Boolean(role), help: role ? words.nameKept : words.nameHelp });
  const input = nameBox.querySelector("input");
  typing(input);
  if (role) {
    lockField(doc, deps, nameBox);
  }
  const place = h("div");
  const list = h("ul", "role-rules");
  const rulesError = h("p", "nk-field-error");
  rulesError.setAttribute("role", "alert");
  rulesError.hidden = true;
  const add = ui.button("nk-button", null, { act: "add-rule" });
  add.append(deps.icon("add"), h("span", "", words.addRule));
  const editor = h("div", "role-editor");
  editor.hidden = true;
  form.append(refusal.node, nameBox, place, h("p", "nk-field-label", words.rules), list, rulesError, add, editor);
  let say = () => {};
  let save = null;
  // The rules of an edit whose answer never came.
  const lost = [];

  const differs = () => {
    const now = rules.map(exact);
    return { added: now.filter((each) => !before.includes(each)).length, removed: before.filter((each) => !now.includes(each)).length };
  };
  // How many a change reaches: a Binding that waits for its approval gives nothing yet, and a list may be a part of what there is.
  const reach = () => {
    const count = state.bindings ? ui.heldBy(role).filter((each) => !each.held).length : null;
    const every = count !== null && ui.may("list", "bindings");
    return every ? (count ? words.editReach(count) : words.editNobody) : count ? words.editReachSeen(count) : words.editUnseen;
  };
  const waits = holdOf(ui, "roles", () => tell());
  const tell = () => {
    const { added, removed } = differs();
    const changed = role && (added || removed) ? cap(words.changes(added, removed)) : "";
    const first = !role && waits(owner) ? words.waitsFirst : "";
    if (reachOf(rules)) {
      say(words.everythingReach[reachOf(rules)], { warning: true, small: [...(role ? [reach()] : []), ...(changed ? [`${changed}.`] : []), ...(first ? [first] : [])].join(" ") });
    } else {
      say(role ? reach() : [words.newReach, first].filter(Boolean).join(" "), { small: changed });
    }
    if (save && role) {
      // After a save with no answer the rules it opened with may be a change too.
      save.disabled = !added && !removed && !lost.length;
    }
  };
  const paint = () => {
    place.replaceChildren(placeField(ui, {
      name: "owner", label: words.given, value: owner, locked: Boolean(role), help: role ? words.givenKept : words.givenHelp, allowed: (node) => ui.may("create", "roles", node), pick: (node) => {
        owner = node;
        paint();
        place.querySelector("button").focus();
      },
    }));
    list.replaceChildren(...rules.map((rule, index) => ruleRow(doc, deps.icon, rule, lang, {
      added: role && !before.includes(exact(rule)) ? words.added : "",
      remove: { label: words.removeRule, run: () => {
        rules = rules.filter((each) => each !== rule);
        paint();
        // The next rule's button takes the focus of the one that went.
        const rest = list.querySelectorAll("button");
        (rest[Math.min(index, rest.length - 1)] || add).focus();
      } },
    })));
    list.hidden = !rules.length;
    rulesError.hidden = rulesError.hidden || rules.length > 0;
    tell();
  };

  // The rule's editor: a Reef, what of it and what may be done, each a chip; nothing is typed.
  let pending = false;
  const shut = () => {
    pending = false;
    rulesError.hidden = true;
    editor.hidden = true;
    editor.replaceChildren();
    add.hidden = false;
    add.focus();
  };
  async function edit() {
    if (rules.length >= RULES_MOST) {
      rulesError.textContent = words.mostRules;
      rulesError.hidden = false;
      return;
    }
    rulesError.hidden = true;
    add.hidden = true;
    editor.hidden = false;
    const cancel = ui.button("nk-button", words.cancel, { variant: "text", act: "rule-cancel" });
    cancel.addEventListener("click", shut);
    const actions = (...more) => {
      const row = h("div", "role-editor-actions");
      row.append(cancel, ...more);
      return row;
    };
    if (!state.kinds) {
      const reading = h("p", "role-hint", words.kindsReading);
      reading.setAttribute("role", "status");
      editor.replaceChildren(reading, actions());
      cancel.focus();
      const found = await ui.ask(readRequest(KINDS, deps.token()), CHECK_FOR);
      if (editor.hidden || !editor.isConnected) {
        return;
      }
      if (!found.ok) {
        const again = ui.button("nk-button", words.again, { act: "kinds-again" });
        again.addEventListener("click", edit);
        editor.replaceChildren(h("p", "role-hint", words.kindsUnread), actions(again));
        again.focus();
        return;
      }
      state.kinds = offeredOf(found.body.items);
    }
    const draft = { reef: state.kinds.length ? state.kinds[0][0] : "*", kinds: state.kinds.length ? [] : ["*"], verbs: [] };
    const ok = ui.button("nk-button", words.add, { act: "rule-add" });
    ok.addEventListener("click", () => {
      rules = [...rules, { reef: draft.reef, kinds: [...draft.kinds], verbs: [...draft.verbs] }];
      shut();
      paint();
    });
    const chosen = () => {
      pending = true;
      rulesError.hidden = true;
      drawEditor();
    };
    const drawEditor = () => {
      const had = editor.contains(doc.activeElement) ? doc.activeElement.closest("[data-chips]") && [doc.activeElement.closest("[data-chips]").dataset.chips, doc.activeElement.dataset.id] : null;
      const kinds = (state.kinds.find(([reef]) => reef === draft.reef) || [null, []])[1];
      const sees = draft.verbs.includes("list") && draft.verbs.includes("get");
      const connects = draft.reef === "environment" && (draft.kinds.includes("*") || draft.kinds.includes("environments"));
      if (!connects) {
        draft.verbs = draft.verbs.filter((verb) => verb !== "connect");
      }
      const ready = draft.kinds.length > 0 && draft.verbs.length > 0;
      const twice = ready && rules.some((each) => exact(each) === exact(draft));
      ok.disabled = !ready || twice;
      const preview = h("ul", "role-rules");
      preview.append(...(ready && !twice ? [ruleRow(doc, deps.icon, draft, lang)] : []));
      const label = (text) => h("p", "nk-field-label", text);
      editor.replaceChildren(
        label(words.reef), chipsOf(ui, { name: "reef", label: words.reef, options: [{ id: "*", label: words.everyReef }, ...state.kinds.map(([reef]) => ({ id: reef, label: reef }))], on: (id) => draft.reef === id, press: (id) => {
          Object.assign(draft, { reef: id, kinds: id === "*" ? ["*"] : [], verbs: draft.verbs });
          chosen();
        } }),
        ...(draft.reef === "*" ? [] : [label(words.kindsOf), chipsOf(ui, { name: "kinds", label: words.kindsOf, options: [...kinds.map((kind) => ({ id: kind, label: kindName(kind, lang) })), { id: "*", label: words.allKinds }], on: (id) => draft.kinds.includes(id), press: (id) => {
          draft.kinds = draft.kinds.includes(id) ? draft.kinds.filter((each) => each !== id) : id === "*" ? ["*"] : [...draft.kinds.filter((each) => each !== "*"), id];
          chosen();
        } })]),
        label(words.may), chipsOf(ui, { name: "verbs", label: words.may, options: [...Object.entries(words.chips).filter(([id]) => id !== "connect" || connects).map(([id, said]) => ({ id, label: said })), { id: "*", label: words.allVerbs }], on: (id) => (id === "see" ? sees : draft.verbs.includes(id)), press: (id) => {
          draft.verbs = pressed(draft.verbs, id);
          chosen();
        } }),
        ready && !twice ? preview : h("p", "role-hint", twice ? words.hasRule : words.chooseRule), actions(ok),
      );
      const [group, id] = had || ["reef", draft.reef];
      const chip = editor.querySelector(`[data-chips="${group}"] [data-id="${CSS.escape(id)}"]`);
      if (chip) {
        chip.focus({ preventScroll: Boolean(had) });
      }
    };
    drawEditor();
  }
  add.addEventListener("click", () => edit());

  const typed = () => (role ? role.name : input.value.trim());
  // What the spec has besides its rules stays as it was.
  const spec = () => ({ ...(role ? role.spec : owner ? { owner: { kind: owner.kind, id: owner.id } } : {}), rules });
  let done = null;
  const took = (name, held) => {
    done = { name, held };
    if (held) {
      return { held: true };
    }
    landed(name);
    return true;
  };
  const tries = creates(ui, { at, create: createRequest, apply: applyRequest, listed: (name) => (state.roles || []).some((each) => each.name === name) });
  // Before the form is back after an answer that never came: whether it was done after all.
  const told = (now) => () => {
    const { unread, mine, held } = now;
    const made = mine ? words[held ? "waitsAsIs" : "notChanged"](typed()) : words.notYet;
    refusal.say(unread ? unreadOf(unread, words).why : made, Boolean(unread) && unread.status === 401);
  };
  // Whether the try before made the role, whose last change is what this one's end tells.
  let part = false;
  const failed = (found, check) => (found.code === "Held" ? () => refusal.say(reasonOf(found, words.reasons)) : { ...failureOf(found, words), check });

  const create = async (wanted) => {
    const check = async () => {
      const now = await tries.settle(wanted);
      return now.done ? took(wanted.name, now.held) : told(now);
    };
    const { done: made, held, other, unread, mine, found } = await tries.send(wanted);
    part = Boolean(mine);
    if (made) {
      return took(wanted.name, held);
    }
    if (other) {
      ui.load();
      return () => refusal.say(words[held ? "madeWaits" : "madeBefore"](other.name));
    }
    if (mine && held) {
      return told({ mine, held });
    }
    if (unread) {
      return { ...unreadOf(unread, words), check };
    }
    if (found.code === "AlreadyExists") {
      return () => {
        mark(nameBox, words.nameTaken);
        input.focus();
      };
    }
    return failed(found, tries.unsure() ? check : null);
  };

  const change = async ({ name, spec: wanted }) => {
    const is = (now) => Boolean(now.object) && sameSpec(now.object.spec, wanted);
    const check = async () => {
      const now = await stored(ui, at(name));
      return is(now) ? took(name, now.held) : told(now);
    };
    // The API keeps no version of a role to compare: what it is now is read right before the write.
    const now = await stored(ui, at(name));
    if (now.none) {
      return { why: words.reasons.gone, next: "" };
    }
    if (now.unread) {
      const { unread } = now;
      if (lost.length) {
        return { ...unreadOf(unread, words), check };
      }
      // With no answer lost before it, nothing was sent: it is known not to be saved.
      const signin = unread.status === 401;
      return { signin, why: [401, 403, 429].includes(unread.status) ? reasonOf(unread, words.reasons) : words.notRead, next: signin ? words.after.signin : words.after.kept };
    }
    // Done by the try before; not while another choice of this form's may still be on its way.
    if (lost.length && is(now) && lost.every((each) => sameSpec(each, wanted))) {
      return took(name, now.held);
    }
    if (!sameSpec(now.object.spec, role.spec) && !lost.some((each) => sameSpec(each, now.object.spec))) {
      return { why: words.reasons.changed, next: words.after.kept };
    }
    const found = await ui.ask(applyRequest(name, wanted, deps.token()), ACT_FOR);
    if (found.ok) {
      return took(name, (found.body && found.body.held) || false);
    }
    if (!sure(found)) {
      lost.push(wanted);
      const after = await stored(ui, at(name));
      if (is(after)) {
        return took(name, after.held);
      }
    }
    return failed(found, lost.length ? check : null);
  };

  // What is sent stays what is shown until its answer is told.
  const send = async () => {
    form.inert = true;
    try {
      return await (role ? change : create)({ name: typed(), spec: spec() });
    } finally {
      form.inert = false;
    }
  };
  const closed = kit.sheet(ui.anchor(from), {
    title: role ? words.editRole(role.name) : words.newRole, body: form, verb: words.save, words: { ...cli, cancel: words.cancel, close: words.close },
    command: () => (role ? `nereus authorization role apply --from-file ${role.name}.yaml` : createCommand(typed(), rules, owner)),
    yaml: () => ({ name: typed() || words.newRole, file: `${typed() || "role"}.yaml`, text: yamlOf("Role", typed(), spec()) }),
    feedback: () => words.ends[role ? "save" : part ? "part" : "create"](typed()),
    save: () => {
      refusal.say("");
      const wrong = role ? "" : !typed() ? words.required(words.name) : !NAME.test(typed()) ? words.nameInvalid : "";
      mark(nameBox, wrong);
      // A rule still in the editor is part of what the person means: nothing goes without it.
      rulesError.textContent = pending ? words.pending : words.needsRule;
      rulesError.hidden = !pending && rules.length > 0;
      if (!wrong && pending) {
        (editor.querySelector('[data-act="rule-add"]:not(:disabled)') || editor.querySelector("button")).focus();
        rulesError.scrollIntoView({ block: "nearest" });
        return false;
      }
      if (wrong || !rules.length) {
        (wrong ? input : add.hidden ? editor.querySelector("button") : add).focus();
        return false;
      }
      return send();
    },
  });
  say = foot(ui, form);
  save = form.closest(".nk-sheet").querySelector('[data-act="ok"]');
  paint();
  await closed;
  if (!done && (lost.length || tries.unsure())) {
    ui.load();
  }
  return done;
}

// ---- Delete: a role somebody has is not deleted, and who has it is listed. It ends in the outcome (#4535); landed() is called as
// soon as it is gone, under the green. Resolves { deleted, said, again }, said once the green told it, again when another has its name, or null.
// The API names the Bindings in its sentence alone, so those listed are the ones the person may read.
// The titles of a delete: already when somebody else did it first, again when another took its place since.
export const endsOf = (ends, already, again) => ({ ...ends, ...(again ? { saved: ends.again } : already ? { saved: ends.already } : {}) });

export async function heldRows(ui, name) {
  const found = await ui.ask(readRequest(BINDINGS, ui.deps.token()), CHECK_FOR);
  const all = found.ok ? bindingsOf(found.body.items) : ui.state.bindings || [];
  return all.filter((each) => each.role === name).map((each) => ({ name: whoOf(each, ui.teamName, ui.deps.lang()).said, line: ui.placed(each.owner).line }));
}

export async function deleteRole(ui, from, role, { unsure, landed }) {
  const { doc, kit, deps } = ui;
  const words = textOf(deps.lang());
  let rows = [];
  const read = (found) => {
    if (found.ok) {
      return { state: "ready", lines: [words.deleteText], rows: [] };
    }
    if (found.code === "NotFound") {
      return { state: "gone", lines: [], rows: [] };
    }
    if (found.code === "InUse") {
      return { state: "held", lines: [rows.length ? words.heldText : words.heldUnseen], rows, tab: null };
    }
    return { state: "failed", lines: [reasonOf(found, words.reasons)], rows: [], tab: null, again: found.status !== 401 && found.status !== 403 && found.code !== "BuiltIn" };
  };
  const { check, send, fails, again } = deletes(ui, { url: at(role.name), made: role.made, request: (dryRun) => deleteRequest(role.name, deps.token(), dryRun), words, whyOf: (found) => reasonOf(found, words.reasons) });
  const holders = async (asked) => {
    const found = await asked();
    if (found.code === "InUse") {
      rows = await heldRows(ui, role.name);
    }
    return found;
  };
  const answer = await deleteDialog(ui.anchor(from), { doc, kit, lang: deps.lang(), icon: deps.icon }, {
    id: role.name, name: role.name, shown: role.name, typed: false, command: deleteCommand(role.name), heldCommand: `nereus authorization binding list --role ${shellWord(role.name)}`, cli: teamWords(deps.lang()).cli,
    words: { ...words.deletion, waits: words.reasons.held }, read, check: () => holders(check), send: () => holders(send), fails, unsure, landed: () => again() || landed(),
    feedback: (already) => endsOf(words.ends.remove(role.name), already, again()),
  });
  return answer && { ...answer, again: again() };
}

// ---- Delete several (#4688), one call each.
// Why the API said no, in its own words: its first line, without the command that sentence leads to, nor the role's path.
export function saidOf(found, name, reasons) {
  if (found.status === 401 || !found.message) {
    return reasonOf(found, reasons);
  }
  const line = found.message.split("\n")[0].replace(/\.\s+[^.]*:$/, ".").split(`authorization/roles/${name}`).join(name);
  return line.startsWith(name) ? line : cap(line);
}

// The delete of one of several, as delete-several.js's end. The API deletes by the name alone, so the role is read right before: one made
// again under the name since it was ticked stays. Only what is made between that read and the delete could still be taken. One whose answer never came is read: gone, or another made under its name
// since, it was deleted; else nobody knows, and the ones after it wait for the person when the API said nothing at all.
export async function deleteOne(ui, role) {
  const words = textOf(ui.deps.lang());
  const before = await stored(ui, at(role.name));
  if (before.none) {
    return { done: true, already: true };
  }
  if (before.object && madeOf(before.object) !== role.made) {
    return { done: false, why: words.deleteSeveral.remade };
  }
  // Who may delete a role may be one who cannot read it alone: a 403 stops nothing, the delete has its own answer.
  if (before.unread && before.unread.status !== 403) {
    const ended = before.unread.status === 401;
    return { done: false, why: ended ? words.reasons.ended : words.notRead, ...(ended || !before.unread.status ? { stop: true } : {}) };
  }
  const found = await ui.ask(deleteRequest(role.name, ui.deps.token(), false), ACT_FOR);
  if (found.ok) {
    return found.body && found.body.held ? { done: false, why: words.reasons.held } : { done: true };
  }
  if (found.code === "NotFound") {
    return { done: true, already: true };
  }
  if (sure(found)) {
    return { done: false, why: saidOf(found, role.name, words.reasons), ...(found.status === 401 ? { stop: true } : {}) };
  }
  const now = await stored(ui, at(role.name));
  if (now.none || (now.object && madeOf(now.object) !== role.made)) {
    return { done: true };
  }
  return { done: false, known: false, why: whyUnsure(found, words.lang, found.late ? words.silent : words.lost), ...(found.status ? {} : { stop: true }) };
}

// The question and what became of each; left: how many of the ticked are not asked about. ended(role, end) as each one ends.
export function deleteRoles(ui, from, roles, { left, ended }) {
  const { doc, kit, deps } = ui;
  const words = textOf(deps.lang()).deleteSeveral;
  return deleteSeveral(ui.anchor(from), { doc, kit, lang: deps.lang(), icon: deps.icon }, {
    items: roles, nameOf: (role) => role.name, title: words.title(roles.length), text: [words.text, ...(left ? [words.leftOut(left)] : [])].join(" "), part: words.part,
    saved: words.saved(roles.map((role) => role.name)), send: (role) => deleteOne(ui, role), ended,
  });
}
