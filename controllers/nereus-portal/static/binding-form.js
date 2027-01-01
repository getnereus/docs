// A role given and taken away (#3418, ADR 0027): New binding, in the dialog that fits its content (#4871, form-dialog.js), which says what
// is given, to whom and where before the button is pressed, and Remove access, for the Roles screen (roles.js) and the Teams' Access tab
// (teams.js).
//
// A person is looked up as their handle is typed, by the API's own right to list the Users: who has it not is told so, whatever they type,
// and no list is asked for. What was typed and not chosen is sent as it was typed: the API says whether somebody has it.
//
// Each sends what the CLI sends (PUT and DELETE /v1/authorization/bindings/{name}). What a person may give is the API's to say: the
// screen says its refusal in its own words, and never guesses it before. Every text through textContent.

import { deletion, mark, replacement } from "./actions.js";
import { formDialog, rescope } from "./form-dialog.js";
import { CHECK_FOR } from "./onboard.js";
import { canIRequest, readRequest } from "./organizations.js";
import { deleteDialog } from "./project-delete.js";
import { clusterRefused, creates, deletes, endsOf, failureOf, foot, givesMore, holdOf, pickField, placeField, reasonOf, refusalLine, textOf as roleWords, typing, unreadOf, yamlOf } from "./role-form.js";
import { BINDINGS, NAME, TECH_LEAD, everything, ruleWords, sameNode, whoOf } from "./role-rules.js";
import { afterPress, searchList } from "./search-list.js";
import { shellWord, textOf as teamWords } from "./teams.js";

const NAME_MOST = 63;
const USERS = "/v1/core/users";
const HANDLE = "<handle>";

const TEXTS = {
  en: {
    newBinding: "New binding", heading: ["New ", "Binding"], giving: "Giving…", discards: "Nobody is given the role.", sum: "What it gives",
    role: "Role", searchRoles: "Search the roles", chooseRole: "Choose a role.", roleFromList: "Choose a role from the list.", noRole: (typed) => `No role matches "${typed}".`, roleFound: (name) => `${name}:`, allows: (first, more) => (more ? `${first} And ${more} more.` : first),
    who: "Who", kinds: { team: "A team", position: "A position", user: "One person" }, team: "Team", chooseTeam: "Choose a team", teamMissing: "Choose a team.", teamsNone: "No team can be read.",
    position: "Position", positionHelp: "Whoever holds it in the team, today and later.", positionInvalid: "A position takes lowercase letters, digits and '-'.",
    user: "Person", userHelp: "A handle, such as ana. Prefer a team when you can.", userMissing: "Nobody has this handle.", userInvalid: "A handle takes lowercase letters, digits and '-', starting with a letter.",
    searchPeople: "Type a handle", wholeHandle: "Type the whole handle", userFound: (name) => `Found ${name}:`, noPerson: (typed) => `Nobody matches "${typed}".`, looking: "Looking people up…",
    mayNotList: "You may not list people here, so no name is suggested. Type the whole handle: it is checked when you give access.",
    lookupFailed: "People could not be looked up, so no name is suggested. Type the whole handle, or try again.", lookAgain: "Try again",
    where: "Where", whereHelp: "It holds there and in everything under it.", whereOut: (below) => `This role can only be given ${below}.`,
    give: "Give access", incomplete: "Choose a role, and who gets it.", gives: (who, role, where) => `${who} will have ${role} ${where}.`,
    ends: {
      give: (role, who) => ({ saved: ["", role, ` given to ${who}`], failed: ["", role, ` was not given to ${who}`], unknown: ["", role, ` may not have been given to ${who}`] }),
      remove: (role, who) => ({ saved: ["", role, ` removed from ${who}`], failed: ["", role, ` was not removed from ${who}`], unknown: ["", role, ` may not have been removed from ${who}`], already: ["", role, ` was already removed from ${who}`], again: ["", role, ` was removed from ${who}, then given again`] }),
    },
    reads: "What you typed is still in the form. Try again checks first whether it was given.",
    notYet: "It is not given yet.", givenBefore: (role, who) => `${role} was given to ${who} by the try before this one. Give again to give this one too.`,
    givenWaits: (role, who) => `${role} was asked for ${who} by the try before this one, and waits for approval. Give again to give this one too.`,
    waits: (role, who) => `${role} waits for approval: ${who}`, already: "They have this role there already.",
    more: (at) => `It allows more than you have ${at}: choose another role, or ask an administrator.`,
    reasons: { subject: { team: "This team no longer exists.", user: "Nobody has this handle." }, role: "This role no longer exists.", reach: "This role cannot be given there.", last: "The last administrator stays: make somebody else one first." },
    removeAccess: "Remove access",
    deletion: { remove: "Remove", cancel: "Cancel", close: "Close", again: "Try again", checking: "Checking what is lost…", list: "", goesList: "" },
    title: (role, who) => `Remove ${role} from ${who}?`, failed: (role, who) => `${role} was not removed from ${who}`,
    lost: {
      team: (where) => `Its members lose this role ${where}.`, position: (where) => `Whoever holds the position loses this role ${where}.`, user: (where) => `The person loses this role ${where}.`,
      machine: (where) => `The machine loses this role ${where}.`,
    },
    lostWaiting: "It still waits for approval, so nobody loses access.",
  },
  "pt-BR": {
    newBinding: "Novo binding", heading: ["Novo ", "binding"], giving: "Dando…", discards: "Ninguém recebe o papel.", sum: "O que ele dá",
    role: "Papel", searchRoles: "Busque os papéis", chooseRole: "Escolha um papel.", roleFromList: "Escolha um papel da lista.", noRole: (typed) => `Nenhum papel combina com "${typed}".`, roleFound: (name) => `${name}:`, allows: (first, more) => (more ? `${first} E mais ${more}.` : first),
    who: "Quem", kinds: { team: "Um time", position: "Uma posição", user: "Uma pessoa" }, team: "Time", chooseTeam: "Escolha um time", teamMissing: "Escolha um time.", teamsNone: "Nenhum time pôde ser lido.",
    position: "Posição", positionHelp: "Quem a ocupar no time, hoje e depois.", positionInvalid: "Uma posição leva letras minúsculas, dígitos e '-'.",
    user: "Pessoa", userHelp: "Um handle, como ana. Prefira um time quando puder.", userMissing: "Ninguém tem este handle.", userInvalid: "Um handle leva letras minúsculas, dígitos e '-', e começa com uma letra.",
    searchPeople: "Digite um handle", wholeHandle: "Digite o handle inteiro", userFound: (name) => `${name} encontrado:`, noPerson: (typed) => `Ninguém combina com "${typed}".`, looking: "Buscando as pessoas…",
    mayNotList: "Você não pode listar pessoas aqui, então nenhum nome é sugerido. Digite o handle inteiro: ele é verificado quando você der o acesso.",
    lookupFailed: "Não foi possível buscar as pessoas, então nenhum nome é sugerido. Digite o handle inteiro, ou tente de novo.", lookAgain: "Tentar de novo",
    where: "Onde", whereHelp: "Vale ali e em tudo abaixo.", whereOut: (below) => `Este papel só pode ser dado ${below}.`,
    give: "Dar acesso", incomplete: "Escolha um papel, e quem o recebe.", gives: (who, role, where) => `${who} terá ${role} ${where}.`,
    ends: {
      give: (role, who) => ({ saved: ["", role, ` dado a ${who}`], failed: ["", role, ` não foi dado a ${who}`], unknown: ["", role, ` pode não ter sido dado a ${who}`] }),
      remove: (role, who) => ({ saved: ["", role, ` tirado de ${who}`], failed: ["", role, ` não foi tirado de ${who}`], unknown: ["", role, ` pode não ter sido tirado de ${who}`], already: ["", role, ` já tinha sido tirado de ${who}`], again: ["", role, ` foi tirado de ${who}, e depois dado de novo`] }),
    },
    reads: "O que você digitou continua no formulário. Tentar de novo verifica antes se foi dado.",
    notYet: "Ainda não foi dado.", givenBefore: (role, who) => `${role} foi dado a ${who} pela tentativa anterior. Dê de novo para dar este também.`,
    givenWaits: (role, who) => `${role} foi pedido para ${who} pela tentativa anterior, e espera aprovação. Dê de novo para dar este também.`,
    waits: (role, who) => `${role} espera aprovação: ${who}`, already: "Já tem este papel ali.",
    more: (at) => `Ele permite mais do que você tem ${at}: escolha outro papel, ou peça a um administrador.`,
    reasons: { subject: { team: "Este time não existe mais.", user: "Ninguém tem este handle." }, role: "Este papel não existe mais.", reach: "Este papel não pode ser dado ali.", last: "O último administrador fica: antes, faça de outra pessoa um." },
    removeAccess: "Tirar o acesso",
    deletion: { remove: "Tirar", cancel: "Cancelar", close: "Fechar", again: "Tentar de novo", checking: "Vendo o que se perde…", list: "", goesList: "" },
    title: (role, who) => `Tirar ${role} de ${who}?`, failed: (role, who) => `${role} não foi tirado de ${who}`,
    lost: {
      team: (where) => `Os membros perdem este papel ${where}.`, position: (where) => `Quem ocupa a posição perde este papel ${where}.`, user: (where) => `A pessoa perde este papel ${where}.`,
      machine: (where) => `A máquina perde este papel ${where}.`,
    },
    lostWaiting: "Ele ainda espera aprovação, então ninguém perde acesso.",
  },
};

export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

// ---- The requests, as the CLI sends them.
const at = (name) => `${BINDINGS}/${encodeURIComponent(name)}`;
export const createRequest = (name, spec, accessToken) => replacement(at(name), { spec, mustNotExist: true }, accessToken);
export const applyRequest = (name, spec, accessToken) => replacement(at(name), { spec, mustNotExist: false }, accessToken);
export const deleteRequest = (name, accessToken, dryRun) => deletion(`${at(name)}${dryRun ? "?dryRun=true" : ""}`, accessToken);
export const deleteCommand = (name) => `nereus authorization binding delete ${shellWord(name)}`;

// made: { role, team, position, user, owner }, a team by its id and an owner by its kind and id: names move, and two may share one.
export const specOf = ({ role, team, position, user, owner }) => ({ role, ...(user ? { user } : { team, ...(position ? { position } : {}) }), ...(owner ? { owner: { kind: owner.kind, id: owner.id } } : {}) });
export function createCommand(name, spec) {
  const { role, team, position, user, owner } = spec;
  return [
    `nereus authorization binding create ${name}`, `--role ${role ? shellWord(role) : "<role>"}`, user ? `--user ${user === HANDLE ? user : shellWord(user)}` : `--team ${team ? shellWord(team) : "<team>"}`,
    ...(position ? [`--position ${shellWord(position)}`] : []), ...(owner ? [`--owner ${owner.kind.toLowerCase()}/${shellWord(owner.id)}`] : []),
  ].join(" ");
}

// A Binding's name says who and what, and ends in a mark of the whole of it: the same thing given twice is one Binding, and two
// things never share a name.
export function nameOf(spec, who) {
  const whole = JSON.stringify([spec.role, spec.team || "", spec.position || "", spec.user || "", spec.owner ? `${spec.owner.kind.toLowerCase()}/${spec.owner.id}` : ""]);
  let sum = 0x811c9dc5;
  for (const each of whole) {
    sum = Math.imul(sum ^ each.codePointAt(0), 0x01000193) >>> 0;
  }
  const mark = sum.toString(36).padStart(7, "0");
  const said = [who, spec.position, spec.role].filter(Boolean).join("-").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+/, "");
  const named = /^[a-z]/.test(said) ? said : `b-${said}`;
  return `${named.slice(0, NAME_MOST - mark.length - 1).replace(/-+$/, "")}-${mark}`;
}

// Why nothing was given, in one short sentence. kind: team or user, whom the API did not find; where: the place, as a sentence says it.
export function bindReason(found, { kind, where }, words, reasons) {
  if (givesMore(found)) {
    return words.more(where);
  }
  if (clusterRefused(found)) {
    return reasonOf(found, reasons);
  }
  const byCode = { RoleNotFound: words.reasons.role, SubjectNotFound: words.reasons.subject[kind], RoleOutOfReach: words.reasons.reach, Refused: words.reasons.last };
  return Object.hasOwn(byCode, found.code) ? byCode[found.code] : reasonOf(found, reasons);
}

// Whether a place is the role's own or under it: elsewhere the API answers RoleOutOfReach.
export const within = (role, owner, pathOf) => !role || !role.owner || (Boolean(owner) && pathOf(owner).some((each) => sameNode(each, role.owner)));

// The Users as the lookup offers them: the handle, and under it the name, or the e-mail when there is none.
export const peopleOf = (items) => (Array.isArray(items) ? items : [])
  .filter((each) => each && each.metadata && each.metadata.name)
  .map(({ metadata, spec }) => ({ id: String(metadata.name), sub: String((spec && (spec.displayName || spec.email)) || "") }))
  .sort((one, other) => one.id.localeCompare(other.id, "en"));

// Who may be suggested: { people }, { refused: true } when the person may not list the Users, or { failed: true } when nobody knows. The
// right is asked first, of an administrator too, since what the page knows of them is as old as the page: to who has it not the API
// answers a list with what they may read, which says nothing of the others, so none is read. Nothing of what is typed is sent.
export async function lookup(ui) {
  const { ask, deps } = ui;
  const may = await ask(canIRequest({ verb: "list", reef: "core", kinds: "users" }, deps.token()), CHECK_FOR);
  if (!may.ok || !may.body || typeof may.body.allowed !== "boolean") {
    return { failed: true };
  }
  if (!may.body.allowed) {
    return { refused: true };
  }
  const found = await ask(readRequest(USERS, deps.token()), CHECK_FOR);
  if (found.status === 403) {
    return { refused: true };
  }
  return found.ok && found.body && Array.isArray(found.body.items) ? { people: peopleOf(found.body.items) } : { failed: true };
}

// ---- New binding. ui: the Roles screen's (role-form.js); role: the one it starts with, or null; starts:
// where the person may give one; mayGive(role): whether it can be given at any of them. What was given is told by the list it leaves to
// (roles.js). Resolves { name, role, who, held }, or null.
export async function bindSheet(ui, from, start, starts, mayGive) {
  const { h, kit, deps, doc, state } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  const said = roleWords(lang);
  const { reasons, cancel, close, waitsFirst } = said;
  const pathOf = (owner) => state.places.pathOf(owner);
  const narrowest = (role) => [...starts].reverse().find((node) => within(role, node, pathOf));
  let role = start;
  let kind = "user";
  let team = "";
  let owner = narrowest(role) || (role && role.owner) || null;
  let moved = false;
  const form = h("div", "team-form role-form");
  const refusal = refusalLine(ui);
  const allowsOf = ({ rules }) => {
    const allows = rules.map((rule) => ruleWords(rule, lang));
    return allows.length ? words.allows(allows[0], allows.length - 1) : "";
  };
  const roles = searchList(doc, {
    name: "role", label: words.role, required: true, placeholder: words.searchRoles, lead: "shield", none: words.noRole, found: (item) => words.roleFound(item.id),
    items: () => (state.roles || []).filter(mayGive).map((each) => ({ id: each.name, sub: allowsOf(each) })),
    pick: (name) => {
      role = (state.roles || []).find((each) => each.name === name) || null;
      // A role of a node is given only there and under it.
      owner = within(role, owner, pathOf) ? owner : narrowest(role) || role.owner;
      mark(roles.box, "");
      speak();
      // Left by a press on another field, which is not to be drawn again under it.
      afterPress(doc, () => paint());
    },
  });
  // What the lookup knows: the people, that the person may not list them, or that it failed; none of them while it is on its way.
  let known = {};
  const user = searchList(doc, {
    name: "user", label: words.user, required: true, help: words.userHelp, placeholder: words.searchPeople, lead: "me", least: 1, found: (item) => words.userFound(item.id),
    items: () => known.people || [], none: (typed) => (known.people ? words.noPerson(typed) : known.failed ? "" : words.looking),
    pick: () => {
      mark(user.box, "");
      speak();
    },
  });
  const note = h("div", "role-lookup");
  note.setAttribute("role", "status");
  const look = async () => {
    known = {};
    note.replaceChildren();
    known = await lookup(ui).catch(() => ({ failed: true }));
    if (known.refused) {
      user.plain();
      user.input.placeholder = words.wholeHandle;
    }
    if (known.refused || known.failed) {
      note.append(deps.icon(known.refused ? "lock" : "attention"), h("span", "", known.refused ? words.mayNotList : words.lookupFailed));
    }
    if (known.failed) {
      const again = ui.button("nk-button", words.lookAgain, { variant: "text", act: "look-again" });
      again.addEventListener("click", () => {
        look();
        user.input.focus();
      });
      note.append(again);
    }
    user.refresh();
  };
  const [teamSlot, whereSlot] = [h("div"), h("div")];
  const positionBox = kit.field(doc, { name: "position", label: words.position, value: TECH_LEAD, required: true, help: words.positionHelp });
  const position = positionBox.querySelector("input");
  const whoBox = h("div", "role-who");
  const whoWord = h("p", "nk-field-label", words.who);
  const star = h("span", "nk-field-star", "*");
  star.setAttribute("aria-hidden", "true");
  whoWord.append(star);
  const choice = h("div", "nk-segmented");
  choice.setAttribute("role", "group");
  choice.setAttribute("aria-label", words.who);
  choice.append(...["user", "team", "position"].map((id) => {
    const option = ui.button("", words.kinds[id], { id });
    option.addEventListener("click", () => {
      kind = id;
      for (const box of [user.box, teamSlot.firstElementChild, positionBox]) {
        mark(box, "");
      }
      paint();
    });
    return option;
  }));
  whoBox.append(whoWord, choice);
  const pair = h("div");
  pair.append(teamSlot, positionBox);
  const person = h("div", "role-person");
  person.append(user.node, note);
  const sum = h("aside", "role-sum");
  sum.setAttribute("aria-label", words.sum);
  sum.append(h("h3", "", words.sum));
  form.append(refusal.node, roles.node, whoBox, person, pair, whereSlot, sum);
  let say = () => {};

  const typed = () => user.input.value.trim();
  const made = () => ({ role: role ? role.name : "", owner, ...(kind === "user" ? { user: typed() } : { team, position: kind === "position" ? position.value.trim() : "" }) });
  const whole = (now) => Boolean(now.role && (kind === "user" ? now.user : now.team && (kind === "team" || now.position)));
  const who = (now) => whoOf({ user: "", machine: "", team: "", position: "", ...now }, ui.teamName, lang);
  // What the command and the YAML show: what is no handle, such as an e-mail, is in neither, nor in the name made of it.
  const shown = () => {
    const now = made();
    return kind === "user" && !NAME.test(now.user) ? { ...now, user: HANDLE } : now;
  };
  const named = () => {
    const now = shown();
    return whole(now) && now.user !== HANDLE ? nameOf(specOf(now), now.user || ui.teamName(now.team)) : "<name>";
  };
  const waits = holdOf(ui, "bindings", () => speak());
  const speak = () => {
    const now = made();
    const first = waits(owner);
    if (whole(now)) {
      say([words.gives(who(now).said, now.role, ui.placed(owner).inPlace), ...(first ? [waitsFirst] : [])].join(" "), { warning: role.rules.some(everything) });
    } else {
      say(words.incomplete);
    }
  };
  // Drawn again only when what it shows changed.
  const keys = new Map();
  const put = (slot, key, field) => {
    if (keys.get(slot) !== key) {
      keys.set(slot, key);
      slot.replaceChildren(field());
    }
  };
  const scope = () => (owner ? said.inPlace(ui.placed(owner).title) : ui.placed(null).inPlace);
  // A choice made: what follows from it drawn again, the focus on the same field.
  const paint = (name = "") => {
    refusal.say("");
    rescope(form, scope());
    for (const option of choice.children) {
      option.setAttribute("aria-pressed", String(option.dataset.id === kind));
    }
    const teams = (state.teams || []).map((each) => ({ id: each.id, label: ui.teamName(each.id) })).sort((one, other) => one.label.localeCompare(other.label, "en"));
    put(teamSlot, JSON.stringify([team, teams]), () => pickField(ui, {
      name: "team", label: words.team, value: team ? ui.teamName(team) : words.chooseTeam, tile: "groups", help: teams.length ? "" : words.teamsNone, locked: !teams.length,
      open: async (button) => {
        const picked = await kit.menu(button, [teams.map((each, index) => ({ id: `at:${index}`, label: each.label, checked: each.id === team }))]);
        if (picked) {
          team = teams[Number(picked.slice(3))].id;
          paint("team");
        }
      },
    }));
    pair.className = kind === "position" ? "role-pair" : "";
    pair.hidden = kind === "user";
    positionBox.hidden = kind !== "position";
    person.hidden = kind !== "user";
    put(whereSlot, JSON.stringify([owner, role && role.owner]), () => placeField(ui, {
      name: "where", label: words.where, value: owner, help: role && role.owner ? words.whereOut(ui.placed(role.owner).below) : words.whereHelp, more: role && role.owner ? [role.owner] : [],
      allowed: (node) => within(role, node, pathOf) && ui.may("create", "bindings", node), pick: (node) => {
        // Beyond the role's own place the choice stays as it was, and the line under it says why.
        moved = moved || within(role, node, pathOf);
        owner = within(role, node, pathOf) ? node : owner;
        paint("where");
      },
    }));
    speak();
    const field = name && form.querySelector(`[data-pick="${name}"]`);
    if (field) {
      field.focus();
    }
  };
  for (const input of [position, user.input]) {
    typing(input);
  }
  position.addEventListener("input", () => mark(positionBox, ""));
  user.input.addEventListener("input", () => mark(user.box, ""));
  for (const input of [position, user.input]) {
    input.addEventListener("input", () => {
      refusal.say("");
      speak();
    });
  }
  // Said as the field is left, and never in the way of the save: the list may be older than the person.
  user.input.addEventListener("blur", () => afterPress(doc, () => {
    if (known.people && typed() && !user.value() && !user.box.hasAttribute("data-invalid")) {
      mark(user.box, NAME.test(typed()) ? words.userMissing : words.userInvalid);
    }
  }));

  let done = null;
  const tries = creates(ui, { at, create: createRequest, apply: applyRequest, listed: (name) => (state.bindings || []).some((each) => each.name === name) });
  // One whose end nobody knows: its next try reads the API before it sends anything (creates).
  const unsure = (told) => (told.known === false && !told.signin ? { ...told, next: words.reads } : told);
  const send = async (now) => {
    const spec = specOf(now);
    const wanted = { name: nameOf(spec, now.user || ui.teamName(now.team)), spec, role: now.role, who: who(now).named };
    const { done: given, held, other, unread, found } = await tries.send(wanted);
    if (given) {
      done = { name: wanted.name, role: wanted.role, who: wanted.who, held };
      return held ? { held: true } : true;
    }
    if (other) {
      ui.load();
      return () => refusal.say(words[held ? "givenWaits" : "givenBefore"](other.role, other.who));
    }
    if (unread) {
      return unsure(unreadOf(unread, said));
    }
    if (found.code === "SubjectNotFound" && now.user) {
      return () => {
        mark(user.box, words.userMissing);
        user.input.focus();
      };
    }
    const why = found.code === "AlreadyExists" ? words.already : bindReason(found, { kind: now.user ? "user" : "team", where: ui.placed(now.owner).at }, words, reasons);
    return found.code === "Held" ? () => refusal.say(why) : unsure(failureOf(found, said, { why }));
  };
  // Each field that is missing says so, and the first has the focus.
  const wrong = () => {
    const now = made();
    const missing = [[roles.box, now.role ? "" : roles.input.value.trim() ? words.roleFromList : words.chooseRole]];
    if (kind === "user") {
      missing.push([user.box, !now.user ? said.required(words.user) : NAME.test(now.user) ? "" : words.userInvalid]);
    } else {
      missing.push([teamSlot.firstElementChild, now.team ? "" : words.teamMissing]);
    }
    if (kind === "position") {
      missing.push([positionBox, !now.position ? said.required(words.position) : NAME.test(now.position) ? "" : words.positionInvalid]);
    }
    missing.forEach(([box, why]) => mark(box, why));
    return missing.filter(([, why]) => why).map(([box]) => box);
  };
  const closed = formDialog(ui.anchor(from), {
    title: words.heading, scope: scope(), size: "fit", body: form, verb: words.give, busy: words.giving, words: { ...teamWords(lang).cli, cancel, close }, lost: words.discards,
    touched: () => Boolean(role !== start || (!role && roles.input.value) || typed() || team || moved || position.value !== TECH_LEAD),
    command: () => createCommand(named(), specOf(shown())), yaml: () => ({ name: named() === "<name>" ? words.newBinding : named(), file: "binding.yaml", text: yamlOf("Binding", named(), specOf(shown())) }),
    feedback: () => words.ends.give(made().role, who(made()).named),
    save: () => {
      refusal.say("");
      const [first] = wrong();
      if (first) {
        first.querySelector(".nk-field-input").focus();
        return false;
      }
      return send(made());
    },
  });
  say = foot(ui, form, sum);
  paint();
  if (role) {
    roles.set(role.name);
    user.input.focus();
  }
  look();
  await closed;
  if (!done && tries.unsure()) {
    ui.load();
  }
  return done;
}

// ---- Remove access. binding: role-rules.js's; ui: { doc, kit, deps, ask, placed, teamName, anchor }.
// It ends in the outcome (#4535); landed() is called as soon as it is gone, under the green. Resolves { deleted, said, line, again }:
// said once the green told it, line what is left to say when none did, again when it was given again since, and stays; or null.
export async function removeBinding(ui, from, binding, { unsure, landed }) {
  const { doc, kit, deps } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  const said = roleWords(lang);
  const { reasons } = said;
  const { kind, named } = whoOf(binding, ui.teamName, lang);
  const lost = binding.held ? words.lostWaiting : words.lost[kind](ui.placed(binding.owner).inPlace);
  const read = (found) => {
    if (found.ok) {
      return { state: "ready", lines: [lost], rows: [] };
    }
    if (found.code === "NotFound") {
      return { state: "gone", lines: [], rows: [] };
    }
    const last = found.code === "Refused" && !clusterRefused(found);
    return { state: "failed", lines: [whyOf(found)], rows: [], tab: null, again: !last && found.status !== 401 && found.status !== 403 };
  };
  const whyOf = (found) => (found.code === "Refused" && !clusterRefused(found) ? words.reasons.last : reasonOf(found, reasons));
  const ends = words.ends.remove(binding.role, named);
  const { again, ...asks } = deletes(ui, { url: at(binding.name), made: binding.made, request: (dryRun) => deleteRequest(binding.name, deps.token(), dryRun), words: said, whyOf });
  const answer = await deleteDialog(ui.anchor(from), { doc, kit, lang, icon: deps.icon }, {
    id: binding.name, name: binding.name, shown: binding.name, typed: false, command: deleteCommand(binding.name), heldCommand: deleteCommand(binding.name), cli: teamWords(lang).cli,
    words: { ...words.deletion, waits: reasons.held, title: () => words.title(binding.role, named), heldTitle: () => words.failed(binding.role, named), failedTitle: () => words.failed(binding.role, named) },
    read, unsure, landed: () => again() || landed(), feedback: (already) => endsOf(ends, already, again()), ...asks,
  });
  return answer && { ...answer, said: answer.said === true, again: again(), line: (answer.deleted ? ends.saved : ends.already).join("") };
}
