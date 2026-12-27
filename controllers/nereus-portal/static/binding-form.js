// A role given and taken away (#3418, ADR 0027): New binding, whose foot says what is given, to whom and where before the button is
// pressed, and Remove access, for the Roles screen (roles.js) and the Teams' Access tab (teams.js).
//
// Each sends what the CLI sends (PUT and DELETE /v1/authorization/bindings/{name}). What a person may give is the API's to say: the
// screen says its refusal in its own words, and never guesses it before. Every text through textContent.

import { deletion, mark, replacement } from "./actions.js";
import { ACT_FOR, CHECK_FOR } from "./onboard.js";
import { deleteDialog } from "./project-delete.js";
import { chipsOf, foot, givesMore, holdOf, pickField, placeField, reasonOf, refusalLine, sentOnce, textOf as roleWords, typing, yamlOf } from "./role-form.js";
import { BINDINGS, NAME, TECH_LEAD, everything, ruleWords, sameNode, whoOf } from "./role-rules.js";
import { shellWord, textOf as teamWords } from "./teams.js";

const NAME_MOST = 63;

const TEXTS = {
  en: {
    newBinding: "New binding", role: "Role", chooseRole: "Choose a role", allows: (first, more) => (more ? `${first} And ${more} more.` : first),
    who: "Who", kinds: { team: "A team", position: "A position", user: "One person" }, team: "Team", chooseTeam: "Choose a team", teamsNone: "No team can be read.",
    position: "Position", positionHelp: "Whoever holds it in the team, today and later.", positionInvalid: "A position takes lowercase letters, digits and '-'.",
    user: "Person", userHelp: "A handle, such as ana. Prefer a team when you can.", userMissing: "Nobody has this handle.",
    where: "Where", whereHelp: "It holds there and in everything under it.", whereOut: (below) => `This role can only be given ${below}.`,
    give: "Give access", incomplete: "Choose a role, and who gets it.", gives: (who, role, where) => `${who} will have ${role} ${where}.`,
    given: (role, who) => `${role} given: ${who}`, waits: (role, who) => `${role} waits for approval: ${who}`, already: "They have this role there already.",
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
    removed: (role, who) => `${role} removed from ${who}`,
  },
  "pt-BR": {
    newBinding: "Novo binding", role: "Papel", chooseRole: "Escolha um papel", allows: (first, more) => (more ? `${first} E mais ${more}.` : first),
    who: "Quem", kinds: { team: "Um time", position: "Uma posição", user: "Uma pessoa" }, team: "Time", chooseTeam: "Escolha um time", teamsNone: "Nenhum time pôde ser lido.",
    position: "Posição", positionHelp: "Quem a ocupar no time, hoje e depois.", positionInvalid: "Uma posição leva letras minúsculas, dígitos e '-'.",
    user: "Pessoa", userHelp: "Um handle, como ana. Prefira um time quando puder.", userMissing: "Ninguém tem este handle.",
    where: "Onde", whereHelp: "Vale ali e em tudo abaixo.", whereOut: (below) => `Este papel só pode ser dado ${below}.`,
    give: "Dar acesso", incomplete: "Escolha um papel, e quem o recebe.", gives: (who, role, where) => `${who} terá ${role} ${where}.`,
    given: (role, who) => `${role} dado: ${who}`, waits: (role, who) => `${role} espera aprovação: ${who}`, already: "Já tem este papel ali.",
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
    removed: (role, who) => `${role} tirado de ${who}`,
  },
};

export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

// ---- The requests, as the CLI sends them.
const at = (name) => `${BINDINGS}/${encodeURIComponent(name)}`;
export const createRequest = (name, spec, accessToken) => replacement(at(name), { spec, mustNotExist: true }, accessToken);
export const deleteRequest = (name, accessToken, dryRun) => deletion(`${at(name)}${dryRun ? "?dryRun=true" : ""}`, accessToken);
export const deleteCommand = (name) => `nereus authorization binding delete ${shellWord(name)}`;

// made: { role, team, position, user, owner }, a team by its id and an owner by its kind and id: names move, and two may share one.
export const specOf = ({ role, team, position, user, owner }) => ({ role, ...(user ? { user } : { team, ...(position ? { position } : {}) }), ...(owner ? { owner: { kind: owner.kind, id: owner.id } } : {}) });
export function createCommand(name, spec) {
  const { role, team, position, user, owner } = spec;
  return [
    `nereus authorization binding create ${name}`, `--role ${role ? shellWord(role) : "<role>"}`, user ? `--user ${shellWord(user)}` : `--team ${team ? shellWord(team) : "<team>"}`,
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
  const byCode = { RoleNotFound: words.reasons.role, SubjectNotFound: words.reasons.subject[kind], RoleOutOfReach: words.reasons.reach, Refused: words.reasons.last };
  return Object.hasOwn(byCode, found.code) ? byCode[found.code] : reasonOf(found, reasons);
}

// Whether a place is the role's own or under it: elsewhere the API answers RoleOutOfReach.
export const within = (role, owner, pathOf) => !role || !role.owner || (Boolean(owner) && pathOf(owner).some((each) => sameNode(each, role.owner)));

// ---- New binding. ui: the Roles screen's (role-form.js); role: the one it starts with, or null; starts:
// where the person may give one; mayGive(role): whether it can be given at any of them. Resolves { role, who, held }, or null.
export async function bindSheet(ui, from, start, starts, mayGive) {
  const { h, kit, deps, doc, state } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  const { reasons, cancel, close, waitsFirst } = roleWords(lang);
  const pathOf = (owner) => state.places.pathOf(owner);
  const narrowest = (role) => [...starts].reverse().find((node) => within(role, node, pathOf));
  let role = start;
  let kind = "team";
  let team = "";
  let owner = narrowest(role) || (role && role.owner) || null;
  const form = h("div", "team-form role-form");
  const refusal = refusalLine(ui);
  const [roleSlot, whoSlot, teamSlot, whereSlot] = [h("div"), h("div"), h("div"), h("div")];
  const positionBox = kit.field(doc, { name: "position", label: words.position, value: TECH_LEAD, required: true, help: words.positionHelp });
  const userBox = kit.field(doc, { name: "user", label: words.user, required: true, help: words.userHelp });
  const [position, user] = [positionBox, userBox].map((box) => box.querySelector("input"));
  form.append(refusal.node, roleSlot, h("p", "nk-field-label", words.who), whoSlot, teamSlot, positionBox, userBox, whereSlot);
  let say = () => {};

  const made = () => ({ role: role ? role.name : "", owner, ...(kind === "user" ? { user: user.value.trim() } : { team, position: kind === "position" ? position.value.trim() : "" }) });
  const whole = (now) => Boolean(now.role && (kind === "user" ? now.user : now.team && (kind === "team" || now.position)));
  const who = (now) => whoOf({ user: "", machine: "", team: "", position: "", ...now }, ui.teamName, lang);
  const named = () => {
    const now = made();
    return whole(now) ? nameOf(specOf(now), now.user || ui.teamName(now.team)) : "<name>";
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
  const choose = async (button, entries, checked, pick) => {
    const picked = await kit.menu(button, [entries.map((each, index) => ({ id: `at:${index}`, label: each.label, checked: each.id === checked }))]);
    if (picked) {
      pick(entries[Number(picked.slice(3))].id);
    }
  };
  // A choice made: the form drawn again, the focus on the same field.
  const paint = (name = "") => {
    refusal.say("");
    const said = role ? role.rules.map((rule) => ruleWords(rule, lang)) : [];
    roleSlot.replaceChildren(pickField(ui, {
      name: "role", label: words.role, value: role ? role.name : words.chooseRole, tile: role && role.locked ? "lock" : role && role.platform ? "verified-user" : "key", help: said.length ? words.allows(said[0], said.length - 1) : "",
      open: (button) => choose(button, (state.roles || []).filter(mayGive).map((each) => ({ id: each.name, label: each.name })), role && role.name, (picked) => {
        role = (state.roles || []).find((each) => each.name === picked) || role;
        // A role of a node is given only there and under it.
        owner = within(role, owner, pathOf) ? owner : narrowest(role) || role.owner;
        paint("role");
      }),
    }));
    whoSlot.replaceChildren(chipsOf(ui, { name: "who", label: words.who, options: Object.entries(words.kinds).map(([id, label]) => ({ id, label })), on: (id) => kind === id, press: (id) => {
      kind = id;
      paint();
      whoSlot.querySelector(`[data-id="${id}"]`).focus();
    } }));
    const teams = (state.teams || []).map((each) => ({ id: each.id, label: ui.teamName(each.id) })).sort((one, other) => one.label.localeCompare(other.label, "en"));
    teamSlot.replaceChildren(pickField(ui, {
      name: "team", label: words.team, value: team ? ui.teamName(team) : words.chooseTeam, tile: "groups", help: teams.length ? "" : words.teamsNone, locked: !teams.length,
      open: (button) => choose(button, teams, team, (picked) => {
        team = picked;
        paint("team");
      }),
    }));
    teamSlot.hidden = kind === "user";
    positionBox.hidden = kind !== "position";
    userBox.hidden = kind !== "user";
    whereSlot.replaceChildren(placeField(ui, {
      name: "where", label: words.where, value: owner, help: role && role.owner ? words.whereOut(ui.placed(role.owner).below) : words.whereHelp, more: role && role.owner ? [role.owner] : [],
      allowed: (node) => within(role, node, pathOf) && ui.may("create", "bindings", node), pick: (node) => {
        // Beyond the role's own place the choice stays as it was, and the line under it says why.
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
  for (const [box, input] of [[positionBox, position], [userBox, user]]) {
    typing(input);
    input.addEventListener("input", () => {
      mark(box, "");
      refusal.say("");
      speak();
    });
  }

  let done = null;
  const send = async (now) => {
    const spec = specOf(now);
    const name = nameOf(spec, now.user || ui.teamName(now.team));
    const found = await sentOnce(ui, createRequest(name, spec, deps.token()), at(name), spec);
    if (found.ok) {
      done = { role: now.role, who: who(now).named, held: Boolean(found.body.held) };
      return true;
    }
    refusal.say(found.code === "AlreadyExists" ? words.already : bindReason(found, { kind: now.user ? "user" : "team", where: ui.placed(now.owner).at }, words, reasons), found.status === 401);
    return false;
  };
  const closed = kit.sheet(ui.anchor(from), {
    title: words.newBinding, body: form, verb: words.give, words: { ...teamWords(lang).cli, cancel, close },
    command: () => createCommand(named(), specOf(made())), yaml: () => ({ name: named() === "<name>" ? words.newBinding : named(), file: "binding.yaml", text: yamlOf("Binding", named(), specOf(made())) }),
    save: () => {
      const now = made();
      const missing = roleWords(lang).required;
      refusal.say("");
      if (!now.role || (kind !== "user" && !now.team)) {
        refusal.say(missing(now.role ? words.team : words.role));
        form.querySelector(`[data-pick="${now.role ? "team" : "role"}"]`).focus();
        return false;
      }
      const [box, input, value, label, wrong] = kind === "user" ? [userBox, user, now.user, words.user, words.userMissing] : [positionBox, position, now.position, words.position, words.positionInvalid];
      if (kind !== "team" && !NAME.test(value)) {
        mark(box, value ? wrong : missing(label));
        input.focus();
        return false;
      }
      return send(now);
    },
  });
  say = foot(ui, form);
  paint();
  form.querySelector(`[data-pick="${role ? "team" : "role"}"]`).focus();
  await closed;
  return done;
}

// ---- Remove access. binding: role-rules.js's; ui: { doc, kit, deps, ask, placed, teamName, anchor }. Resolves { deleted }, or null.
export async function removeBinding(ui, from, binding, unsure) {
  const { doc, kit, deps } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  const { reasons } = roleWords(lang);
  const { kind, named } = whoOf(binding, ui.teamName, lang);
  const lost = binding.held ? words.lostWaiting : words.lost[kind](ui.placed(binding.owner).inPlace);
  const read = (found) => {
    if (found.ok) {
      return { state: "ready", lines: [lost], rows: [] };
    }
    if (found.code === "NotFound") {
      return { state: "gone", lines: [], rows: [] };
    }
    const last = found.code === "Refused";
    return { state: "failed", lines: [last ? words.reasons.last : reasonOf(found, reasons)], rows: [], tab: null, again: !last && found.status !== 401 && found.status !== 403 };
  };
  const send = (dryRun, wait) => ui.ask(deleteRequest(binding.name, deps.token(), dryRun), wait);
  const answer = await deleteDialog(ui.anchor(from), { doc, kit, lang, icon: deps.icon }, {
    id: binding.name, name: binding.name, shown: binding.name, typed: false, command: deleteCommand(binding.name), heldCommand: deleteCommand(binding.name), cli: teamWords(lang).cli,
    words: { ...words.deletion, title: () => words.title(binding.role, named), heldTitle: () => words.failed(binding.role, named), failedTitle: () => words.failed(binding.role, named) },
    read, check: () => send(true, CHECK_FOR), send: () => send(false, ACT_FOR), unsure,
  });
  return answer && { ...answer, said: words.removed(binding.role, named) };
}
