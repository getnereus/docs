// A role given and taken away (#3418, ADR 0027): New binding, whose foot says what is given, to whom and where before the button is
// pressed, and Remove access, for the Roles screen (roles.js) and the Teams' Access tab (teams.js).
//
// Each sends what the CLI sends (PUT and DELETE /v1/authorization/bindings/{name}). What a person may give is the API's to say: the
// screen says its refusal in its own words, and never guesses it before. Every text through textContent.

import { deletion, mark, replacement } from "./actions.js";
import { deleteDialog } from "./project-delete.js";
import { chipsOf, clusterRefused, creates, deletes, endsOf, failureOf, foot, givesMore, holdOf, pickField, placeField, reasonOf, refusalLine, textOf as roleWords, typing, unreadOf, yamlOf } from "./role-form.js";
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
    ends: {
      give: (role, who) => ({ saved: ["", role, ` given to ${who}`], failed: ["", role, ` was not given to ${who}`], unknown: ["", role, ` may not have been given to ${who}`] }),
      remove: (role, who) => ({ saved: ["", role, ` removed from ${who}`], failed: ["", role, ` was not removed from ${who}`], unknown: ["", role, ` may not have been removed from ${who}`], already: ["", role, ` was already removed from ${who}`], again: ["", role, ` was removed from ${who}, then given again`] }),
    },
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
    newBinding: "Novo binding", role: "Papel", chooseRole: "Escolha um papel", allows: (first, more) => (more ? `${first} E mais ${more}.` : first),
    who: "Quem", kinds: { team: "Um time", position: "Uma posição", user: "Uma pessoa" }, team: "Time", chooseTeam: "Escolha um time", teamsNone: "Nenhum time pôde ser lido.",
    position: "Posição", positionHelp: "Quem a ocupar no time, hoje e depois.", positionInvalid: "Uma posição leva letras minúsculas, dígitos e '-'.",
    user: "Pessoa", userHelp: "Um handle, como ana. Prefira um time quando puder.", userMissing: "Ninguém tem este handle.",
    where: "Onde", whereHelp: "Vale ali e em tudo abaixo.", whereOut: (below) => `Este papel só pode ser dado ${below}.`,
    give: "Dar acesso", incomplete: "Escolha um papel, e quem o recebe.", gives: (who, role, where) => `${who} terá ${role} ${where}.`,
    ends: {
      give: (role, who) => ({ saved: ["", role, ` dado a ${who}`], failed: ["", role, ` não foi dado a ${who}`], unknown: ["", role, ` pode não ter sido dado a ${who}`] }),
      remove: (role, who) => ({ saved: ["", role, ` tirado de ${who}`], failed: ["", role, ` não foi tirado de ${who}`], unknown: ["", role, ` pode não ter sido tirado de ${who}`], already: ["", role, ` já tinha sido tirado de ${who}`], again: ["", role, ` foi tirado de ${who}, e depois dado de novo`] }),
    },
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
  if (clusterRefused(found)) {
    return reasonOf(found, reasons);
  }
  const byCode = { RoleNotFound: words.reasons.role, SubjectNotFound: words.reasons.subject[kind], RoleOutOfReach: words.reasons.reach, Refused: words.reasons.last };
  return Object.hasOwn(byCode, found.code) ? byCode[found.code] : reasonOf(found, reasons);
}

// Whether a place is the role's own or under it: elsewhere the API answers RoleOutOfReach.
export const within = (role, owner, pathOf) => !role || !role.owner || (Boolean(owner) && pathOf(owner).some((each) => sameNode(each, role.owner)));

// ---- New binding. ui: the Roles screen's (role-form.js); role: the one it starts with, or null; starts:
// where the person may give one; mayGive(role): whether it can be given at any of them; landed(role): called as soon as it is given,
// under the green it ends in (#4535). Resolves { role, who, held }, or null.
export async function bindSheet(ui, from, start, starts, mayGive, landed = () => {}) {
  const { h, kit, deps, doc, state } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  const said = roleWords(lang);
  const { reasons, cancel, close, waitsFirst } = said;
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
    const allows = role ? role.rules.map((rule) => ruleWords(rule, lang)) : [];
    roleSlot.replaceChildren(pickField(ui, {
      name: "role", label: words.role, value: role ? role.name : words.chooseRole, tile: role && role.locked ? "lock" : role && role.platform ? "verified-user" : "key", help: allows.length ? words.allows(allows[0], allows.length - 1) : "",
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
  const tries = creates(ui, { at, create: createRequest, apply: applyRequest, listed: (name) => (state.bindings || []).some((each) => each.name === name) });
  const send = async (now) => {
    const spec = specOf(now);
    const wanted = { name: nameOf(spec, now.user || ui.teamName(now.team)), spec, role: now.role, who: who(now).named };
    const took = (held) => {
      done = { role: wanted.role, who: wanted.who, held };
      if (held) {
        return { held: true };
      }
      landed(wanted.role);
      return true;
    };
    // Before the form is back after an answer that never came: whether it was done after all.
    const check = async () => {
      const left = await tries.settle(wanted);
      return left.done ? took(left.held) : () => refusal.say(!left.unread ? words.notYet : unreadOf(left.unread, said).why, Boolean(left.unread) && left.unread.status === 401);
    };
    const { done: given, held, other, unread, found } = await tries.send(wanted);
    if (given) {
      return took(held);
    }
    if (other) {
      ui.load();
      return () => refusal.say(words[held ? "givenWaits" : "givenBefore"](other.role, other.who));
    }
    if (unread) {
      return { ...unreadOf(unread, said), check };
    }
    const why = found.code === "AlreadyExists" ? words.already : bindReason(found, { kind: now.user ? "user" : "team", where: ui.placed(now.owner).at }, words, reasons);
    return found.code === "Held" ? () => refusal.say(why) : { ...failureOf(found, said, { why }), check: tries.unsure() ? check : null };
  };
  const closed = kit.sheet(ui.anchor(from), {
    title: words.newBinding, body: form, verb: words.give, words: { ...teamWords(lang).cli, cancel, close },
    command: () => createCommand(named(), specOf(made())), yaml: () => ({ name: named() === "<name>" ? words.newBinding : named(), file: "binding.yaml", text: yamlOf("Binding", named(), specOf(made())) }),
    feedback: () => words.ends.give(made().role, who(made()).named),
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
      // What is sent stays what is shown until its answer is told.
      form.inert = true;
      return send(now).finally(() => {
        form.inert = false;
      });
    },
  });
  say = foot(ui, form);
  paint();
  form.querySelector(`[data-pick="${role ? "team" : "role"}"]`).focus();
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
