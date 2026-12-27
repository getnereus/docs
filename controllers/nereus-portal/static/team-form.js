// A team's form (#3417; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html, its newTeam and editTeam
// dialog, "the same form"), in the kit's sheet (actions.js sheet(): a side sheet on a desktop, the whole window on a phone).
//
// New team, the verb Create: Name (required, checked as `nereus teams create` checks a team's NAME), Owner (the context
// panel's one mode, context.js chooseOne, never a text box: make project-field; preselected with the Project given, else
// the active one, else the Organization for who may create a team there) and Access, read-only: the developer binding the
// team is created with on its Project (none for a team of the Organization). Create sends what the CLI sends: PUT
// /v1/teams/teams/<name> {"spec": {"owner"}, "mustNotExist": true} (`nereus teams create <name> --owner project/<path>`),
// then PUT /v1/authorization/bindings/<name>-developer {"spec": {"role": "developer", "team": <name>, "owner"},
// "mustNotExist": true} (`nereus authorization binding create <name>-developer --role developer --team <name> --owner
// project/<path>`). A refusal of the team stays in the sheet (AlreadyExists under the Name); a refused binding keeps the
// team and is said with the command that gives it.
//
// Edit team (owner, 2026-12-19, on #3417): read-only for now. Name and Owner locked (a team is not renamed nor moved
// through the API: #3545), Access read-only with a link to the team's Access tab, and Save writes what the API lets a
// team change, its description: PUT /v1/teams/teams/<id> {"spec": {"owner": <its own>, "description"}, "mustNotExist":
// false}, as `nereus teams apply --from-file` does. It ends in the kit's outcome (#4461, outcome.js), green once the API
// answered and red when it was not saved; one an approval holds is neither: the form says that it waits.
//
// The screen offers either only to who may (can-i, fail closed): the callers ask it. The pure part runs in node; newTeam
// and editTeam draw the sheet. Every text through textContent.

import { asked, messageOf, nextOf, whyOf } from "./onboard.js";
import { canIRequest, commandPathOf, readRequest, request } from "./organizations.js";
import { lettersOf } from "./context.js";
import { mark as marked } from "./actions.js";
import { shellWord } from "./teams.js";

export const TEAMS = "/v1/teams/teams";
export const BINDINGS = "/v1/authorization/bindings";
export const ROLE = "developer";
// teams_service.NAME and NAME_RULE: what `nereus teams create` accepts as a team's NAME.
export const NAME = /^[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
// A Project's team leaves room for its binding's name, <name>-developer, at most 63 like any name.
export const PROJECT_NAME_MOST = 63 - `-${ROLE}`.length;
// How long a write and a can-i wait for the API (onboard.js's ACT_FOR and CHECK_FOR).
const ACT_FOR = 20_000;
const CHECK_FOR = 10_000;

const TEXTS = {
  en: {
    newTeam: "New team",
    create: "Create",
    editTitle: (name) => `Edit team ${name}`,
    save: "Save",
    name: "Name",
    nameRule: "lowercase letters, digits and '-', starting with a letter, ending in a letter or digit, at most 63",
    nameRoom: `at most ${PROJECT_NAME_MOST} characters in a Project: its binding adds -developer, and a name has at most 63`,
    bindingLong: (name) => `its binding ${name}-developer passes 63 characters: pick a shorter binding name in its command`,
    nameHelp: "Lowercase letters, digits and '-', such as payments-oncall",
    nameLocked: "A name stays: create a new team to rename",
    owner: "Owner",
    ownerTitle: "Owner of this team",
    ownerActive: "A Project, the active one",
    ownerProject: "A Project",
    ownerOrganization: "The Organization",
    ownerNone: "Choose a Project",
    choose: "Choose…",
    ownerLocked: "A team does not move to another Project: create it there",
    organizationLine: "A team of the Organization, over all its Projects",
    description: "Description",
    optional: "optional",
    access: "Access",
    accessNone: "No binding names this team",
    accessTab: "Its Access tab",
    required: (label) => `${label} is required.`,
    created: (name) => `Team ${name} created`,
    unbound: (name) => `Team ${name} created, without its developer binding`,
    runYourself: "Run it where you are signed in to Nereus.",
    // The outcome's titles, each in its parts: before the name, the name, after it.
    saved: (name) => ["Team ", name, " saved"],
    notSaved: (name) => ["Team ", name, " was not saved"],
    unknown: (name) => ["Team ", name, " may not be saved"],
    // Why nobody knows: no answer in time, or none at all.
    silent: "The API did not answer in time.",
    lost: "The connection dropped before the API answered.",
    // What the team read again says of that save, in the form.
    landed: "It was saved: the team has this description.",
    differs: (now) => (now ? `The team does not have your description. It has now: ${now}` : "The team does not have your description. It has none now."),
    unread: "The team could not be read, so it is not known whether it was saved.",
    waits: (name) => `Team ${name} waits for an approval: nothing changes before it is given.`,
    // What comes next after a save that failed, by onboard.js's nextOf.
    next: {
      check: "Check the team before you save again.",
      again: "What you typed is still in the form. Try again in a moment.",
      change: "What you typed is still in the form: change it there and save again.",
      ask: "What you typed is still in the form. Ask a tech-lead of the team, or an administrator.",
      signin: "What you typed is still in the form: copy it, then sign in again.",
    },
    cli: { show: "Show CLI command", title: "CLI command", runs: "The portal runs the same as this command.", shows: "The portal shows the same as this command.", command: "The command", copy: "Copy", copied: "Copied", selected: "Selected", close: "Close" },
    showCommand: "Show command",
    late: "The API did not answer in time: try again.",
    unreachable: "The API could not be reached: try again.",
  },
  "pt-BR": {
    newTeam: "Novo time",
    create: "Criar",
    editTitle: (name) => `Editar time ${name}`,
    save: "Salvar",
    name: "Nome",
    nameRule: "letras minúsculas, dígitos e '-', começando por uma letra, terminando em letra ou dígito, no máximo 63",
    nameRoom: `no máximo ${PROJECT_NAME_MOST} caracteres num Project: o binding acrescenta -developer, e um nome tem no máximo 63`,
    bindingLong: (name) => `o binding ${name}-developer passa de 63 caracteres: escolha um nome de binding mais curto no comando`,
    nameHelp: "Letras minúsculas, dígitos e '-', como payments-oncall",
    nameLocked: "Um nome fica: crie um time novo para renomear",
    owner: "Dono",
    ownerTitle: "Dono deste time",
    ownerActive: "Um Project, o ativo",
    ownerProject: "Um Project",
    ownerOrganization: "A Organization",
    ownerNone: "Escolha um Project",
    choose: "Escolher…",
    ownerLocked: "Um time não muda de Project: crie-o lá",
    organizationLine: "Um time da Organization, sobre todos os seus Projects",
    description: "Descrição",
    optional: "opcional",
    access: "Acesso",
    accessNone: "Nenhum binding cita este time",
    accessTab: "A aba Acesso dele",
    required: (label) => `${label} é obrigatório.`,
    created: (name) => `Time ${name} criado`,
    unbound: (name) => `Time ${name} criado, sem o binding de developer`,
    runYourself: "Rode onde você está conectado ao Nereus.",
    saved: (name) => ["Time ", name, " salvo"],
    notSaved: (name) => ["Time ", name, " não foi salvo"],
    unknown: (name) => ["Time ", name, " talvez não esteja salvo"],
    silent: "A API não respondeu a tempo.",
    lost: "A conexão caiu antes de a API responder.",
    landed: "Foi salvo: o time tem esta descrição.",
    differs: (now) => (now ? `O time não tem a sua descrição. Agora tem: ${now}` : "O time não tem a sua descrição. Agora não tem nenhuma."),
    unread: "Não foi possível ler o time, então não se sabe se foi salvo.",
    waits: (name) => `O time ${name} espera uma aprovação: nada muda antes dela.`,
    next: {
      check: "Confira o time antes de salvar de novo.",
      again: "O que você digitou continua no formulário. Tente de novo daqui a pouco.",
      change: "O que você digitou continua no formulário: mude lá e salve de novo.",
      ask: "O que você digitou continua no formulário. Peça a um tech-lead do time, ou a um administrador.",
      signin: "O que você digitou continua no formulário: copie e entre de novo.",
    },
    cli: { show: "Mostrar o comando da CLI", title: "Comando da CLI", runs: "O portal faz o mesmo que este comando.", shows: "O portal mostra o mesmo que este comando.", command: "O comando", copy: "Copiar", copied: "Copiado", selected: "Selecionado", close: "Fechar" },
    showCommand: "Mostrar comando",
    late: "A API não respondeu a tempo: tente de novo.",
    unreachable: "A API não pôde ser alcançada: tente de novo.",
  },
};

export function textOf(lang) {
  return TEXTS[lang] || TEXTS.en;
}

// ---- The pure part.

export const nameOk = (name) => NAME.test(String(name || ""));
const kindOf = (owner) => String((owner && owner.kind) || "").toLowerCase();
const at = (base, name) => `${base}/${encodeURIComponent(name)}`;

// can-i about a team at a node: create (New team) or update (Edit team), as `nereus authorization can-i <verb>
// teams/teams --project <p>` asks it. Allowed only on allowed: true; anything else, an error or a timeout: no.
export const teamQuestion = (verb, owner) => ({ verb, reef: "teams", kinds: "teams", owner: { kind: kindOf(owner), id: owner.id } });
export const mayOf = (found) => Boolean(found && found.ok && found.body && found.body.allowed === true);
export const askMay = (fetcher, verb, owner, accessToken) => asked(fetcher, canIRequest(teamQuestion(verb, owner), accessToken), CHECK_FOR).then(mayOf);

// The two writes of Create, as the CLI sends them.
export const createRequest = (name, owner, accessToken) => request("PUT", at(TEAMS, name), { spec: { owner: { kind: owner.kind, id: owner.id } }, mustNotExist: true }, accessToken);
export const bindingName = (name) => `${name}-${ROLE}`;
export const bindingRequest = (name, project, accessToken) => request("PUT", at(BINDINGS, bindingName(name)), {
  spec: { role: ROLE, team: name, owner: { kind: "Project", id: project } }, mustNotExist: true,
}, accessToken);
// Edit's one write: the team applied again with its own owner and the description (none when emptied).
export function editRequest(team, description, accessToken) {
  const text = String(description || "").trim();
  return request("PUT", at(TEAMS, team.id), { spec: { owner: { kind: team.owner.kind, id: team.owner.id }, ...(text ? { description: text } : {}) }, mustNotExist: false }, accessToken);
}

// Whether the API said what became of a write: its own refusal or failure, never a silence, a dropped connection or a
// gateway's page (#4461). What it did not say may still have been written.
export const answered = (done) => Boolean(done.ok || done.message || done.code || (done.status >= 400 && done.status < 500));

// The team of NAME name on owner among the teams listed, by its id; "" for none (the portal reads a team by its NAME
// under its owner, as the CLI does).
export function teamIdOf(items, name, owner) {
  const found = (Array.isArray(items) ? items : []).find((item) => {
    const spec = (item && item.spec) || {};
    const at = spec.owner || {};
    return spec.name === name && kindOf(at) === kindOf(owner) && (at.id || at.name) === owner.id;
  });
  return found && found.metadata && typeof found.metadata.name === "string" ? found.metadata.name : "";
}
// Whether a team's members (GET /v1/teams/teams/<id>'s "members") are none but user's: a team just created has none.
export function onlyMine(members, user) {
  return Array.isArray(members) && members.every((each) => each && each.spec && user && each.spec.user === user);
}

// The commands behind Show CLI command. owner: {kind, id} or null; where: what commandPathOf names a Project by
// ("acme/core/api", or its id), the Organization's NAME for one. A placeholder (<name>) is no value.
// binding: the binding's name when it is not <name>-developer (a placeholder for one past 63 characters).
export function bindingCommand(name, path, binding = "") {
  const typed = name ? shellWord(name) : "<name>";
  return `nereus authorization binding create ${binding || `${typed}-${ROLE}`} --role ${ROLE} --team ${typed} --owner project/${shellWord(path)}`;
}
export function createCommand(name, owner, where) {
  const typed = name ? shellWord(name) : "<name>";
  if (!owner) {
    return `nereus teams create ${typed} --owner <owner>`;
  }
  if (kindOf(owner) === "organization") {
    return `nereus teams create ${typed} --owner organization/${shellWord(where)}`;
  }
  return `nereus teams create ${typed} --owner project/${shellWord(where)}\n${bindingCommand(name, where)}`;
}
export function editCommand(name) {
  const typed = shellWord(name);
  return `nereus teams get ${typed} --output yaml > ${typed}.yaml\nnereus teams apply --from-file ${typed}.yaml`;
}

// ---- The sheet's pieces.

function maker(doc) {
  return (tag, className = "", words = null) => {
    const made = doc.createElement(tag);
    if (className) {
      made.className = className;
    }
    if (words !== null) {
      made.textContent = words;
    }
    return made;
  };
}

// The lock at the end of a read-only field.
export function lockField(doc, deps, box) {
  const lock = maker(doc)("span", "team-lock");
  lock.setAttribute("aria-hidden", "true");
  lock.append(deps.icon("lock"));
  box.querySelector("input").after(lock);
  box.classList.add("team-locked");
}

// The Owner: the kit's field look around a button that opens the context panel (none when locked), the node's tile and
// path, a line under it; locked, a lock icon. id names the button, and its line `${id}-help`.
export function ownerField(doc, deps, { id, label, locked = false }) {
  const h = maker(doc);
  const box = h("div", "nk-field team-owner");
  box.toggleAttribute("data-required", !locked);
  const name = h("span", "nk-field-label", label);
  const button = h("button", "nk-field-input team-owner-pick");
  button.type = "button";
  button.id = id;
  button.name = "owner";
  if (locked) {
    button.disabled = true;
  } else {
    button.setAttribute("aria-haspopup", "dialog");
  }
  const tile = h("span", "nk-pick-tile");
  tile.setAttribute("aria-hidden", "true");
  const path = h("span", "team-owner-path");
  const end = h("span", locked ? "team-lock" : "team-owner-expand");
  end.setAttribute("aria-hidden", "true");
  end.append(deps.icon(locked ? "lock" : "expand-more"));
  button.append(tile, path, end);
  const help = h("span", "nk-field-help");
  help.id = `${id}-help`;
  const error = h("span", "nk-field-error");
  error.id = `${id}-error`;
  error.hidden = true;
  button.setAttribute("aria-describedby", `${help.id} ${error.id}`);
  box.append(name, button, help, error);
  const show = (owner, shown, line) => {
    const organization = kindOf(owner) === "organization";
    tile.replaceChildren(organization ? deps.icon("apartment") : doc.createTextNode(owner ? lettersOf(shown.split(" › ").pop()) : ""));
    tile.hidden = !owner;
    path.textContent = owner ? shown : "";
    if (!owner) {
      path.append(h("b", "", line.choose));
    }
    help.textContent = line.help;
    button.value = owner ? `${kindOf(owner)}/${owner.id}` : "";
  };
  return { box, button, show };
}

// Access, read-only: a row per binding ("developer · payments", "team-lead · payments · tech-lead only"), or a line
// that there is none; link: a link under it (Edit's, to the team's Access tab).
function accessBox(doc, words, { id, rows, link = null }) {
  const h = maker(doc);
  const box = h("div", "team-access");
  box.id = id;
  box.append(h("p", "nk-field-label", words.access));
  const list = h("div", "team-access-rows");
  box.append(list);
  const draw = (lines) => {
    list.replaceChildren(...(lines.length ? lines.map((line) => h("p", "team-access-row", line)) : [h("p", "team-access-none", words.accessNone)]));
  };
  draw(rows);
  if (link) {
    const go = h("a", "team-access-link", words.accessTab);
    go.href = link;
    box.append(go);
  }
  return { box, list, draw };
}

// ---- New team.

// The sheet. deps: doc, kit (actions.js), icon(name), lang(), fetcher, token(), org() ({id, name} or null), active() (the
// active Project's id or null), user() (the person's User, GET /v1/me's), pathOf(id) (a Project's NAMEs from the top, [] when unknown), tree() (the
// context's Projects, [{id, name, parent}]), choose (context.js's
// chooseOne, or null: the Owner stays as given). start: {owner: {kind, id} or null, name, path (its path when the tree
// does not hold it), locked (the Serves card's: the team a Project misses, Name and Owner as given, #3417 review)}.
// Create writes the team, then its binding, inside the sheet's save, so the sheet stays busy until both answered.
// Resolves null when nothing was created, else {team: {id, name, owner}, bound, refusal, command}: bound false with the
// API's refusal and the command that gives the binding.
export async function newTeam(anchor, deps, start = {}) {
  const { doc, kit } = deps;
  const words = textOf(deps.lang());
  const h = maker(doc);
  const org = deps.org ? deps.org() : null;
  const active = deps.active ? deps.active() : null;
  const pathOf = (id) => {
    const names = deps.pathOf ? deps.pathOf(id) : [];
    return names.length ? names : id === (start.owner && start.owner.id) && start.path ? String(start.path).split("/") : [id];
  };
  const f = {
    owner: start.owner || (active ? { kind: "Project", id: active } : null),
    mayOrganization: false,
    busy: null,
  };
  const body = h("div", "team-form");
  const refusal = h("p", "nk-notice");
  refusal.dataset.tone = "error";
  refusal.setAttribute("role", "alert");
  refusal.hidden = true;
  const locked = Boolean(start.locked && start.owner && start.name);
  const nameBox = kit.field(doc, { name: "name", label: words.name, value: start.name || "", required: !locked, readonly: locked, help: locked ? "" : words.nameHelp });
  const input = nameBox.querySelector("input");
  if (locked) {
    lockField(doc, deps, nameBox);
  }
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("autocapitalize", "none");
  input.maxLength = 63;
  const owner = ownerField(doc, deps, { id: "team-new-owner", label: words.owner, locked });
  const access = accessBox(doc, words, { id: "team-new-access-box", rows: [] });
  access.list.id = "team-new-access";
  body.append(kit.legend(doc), refusal, nameBox, owner.box, access.box);

  const where = () => (!f.owner ? "" : kindOf(f.owner) === "organization" ? (org ? org.name : f.owner.id) : pathOf(f.owner.id).join("/"));
  // What a command names the owner by (#3693): never the path the screen says, which stops short of the Organization.
  const commanded = () => (f.owner && kindOf(f.owner) === "project" ? commandPathOf(deps.tree ? deps.tree() : [], f.owner.id, org) : where());
  const shown = () => (!f.owner ? "" : kindOf(f.owner) === "organization" ? where() : pathOf(f.owner.id).join(" › "));
  const sync = () => {
    const help = !f.owner ? words.ownerNone : kindOf(f.owner) === "organization" ? words.ownerOrganization : f.owner.id === active ? words.ownerActive : words.ownerProject;
    owner.show(f.owner, shown(), { help, choose: words.choose });
    const project = f.owner && kindOf(f.owner) === "project";
    access.box.hidden = !project;
    access.draw(project ? [`${ROLE} · ${shown()}`] : []);
  };
  sync();
  // The Organization as an owner, for who may create a team there; preselected when nothing else is.
  if (org && !locked) {
    askMay(deps.fetcher, "create", { kind: "Organization", id: org.id }, deps.token()).then((may) => {
      f.mayOrganization = may;
      if (may && !f.owner && body.isConnected) {
        f.owner = { kind: "Organization", id: org.id };
        marked(owner.box, "");
        sync();
      }
    });
  }
  if (!deps.choose) {
    owner.button.disabled = true;
  }
  owner.button.addEventListener("click", () => {
    if (!deps.choose || f.busy || locked) {
      return;
    }
    const value = !f.owner ? null : kindOf(f.owner) === "organization" ? "" : f.owner.id;
    deps.choose(owner.button, {
      value,
      title: words.ownerTitle,
      organization: f.mayOrganization && org ? { name: org.name, line: words.organizationLine } : null,
      pick: (id) => {
        f.owner = id ? { kind: "Project", id } : org ? { kind: "Organization", id: org.id } : null;
        marked(owner.box, "");
        sync();
        owner.button.focus();
      },
    });
  });
  input.addEventListener("input", () => marked(nameBox, ""));

  let made = null;
  // A Create whose answer never came (late, or the connection lost) may have made the team: the next Create's
  // AlreadyExists for the same name and owner is that team, and the binding is written then (#3417 review).
  let unsure = "";
  // When the lost Create was sent, by this browser's clock: a team made before it (less a minute for the clocks' skew)
  // is not this Create's.
  let sentAt = 0;
  const SKEW_MS = 60_000;
  const keyOf = (name, target) => `${name}@${kindOf(target)}/${target.id}`;
  // Hardening: the team AlreadyExists names after a lost answer is taken as this Create's only when it sits on the same
  // owner, was made after the lost Create was sent and has no member but this person (the API records no creator); its
  // id, else "".
  const ours = async (name, target) => {
    const listed = await asked(deps.fetcher, readRequest(TEAMS, deps.token()), ACT_FOR);
    const id = listed.ok ? teamIdOf(listed.body.items, name, target) : "";
    if (!id) {
      return "";
    }
    const read = await asked(deps.fetcher, readRequest(at(TEAMS, id), deps.token()), ACT_FOR);
    const made = Date.parse((read.ok && read.body.object && read.body.object.metadata && read.body.object.metadata.creationTimestamp) || "");
    return read.ok && made >= sentAt - SKEW_MS && onlyMine(read.body.members, deps.user ? deps.user() : "") ? id : "";
  };
  const fill = (name, target) => {
    if (!name) {
      return words.required(words.name);
    }
    if (!nameOk(name)) {
      return words.nameRule;
    }
    // Locked (the Serves card's), the Name is the team the Project misses: made whatever its length, its binding said.
    return !locked && kindOf(target) === "project" && name.length > PROJECT_NAME_MOST ? words.nameRoom : "";
  };
  const save = () => {
    refusal.hidden = true;
    const name = input.value.trim();
    const target = f.owner ? { ...f.owner } : null;
    const wrong = fill(name, target);
    marked(nameBox, wrong);
    marked(owner.box, target ? "" : words.required(words.owner));
    if (wrong) {
      input.focus();
      return false;
    }
    if (!target) {
      owner.button.focus();
      return false;
    }
    f.busy = (async () => {
      const startedAt = Date.now();
      const answer = await asked(deps.fetcher, createRequest(name, target, deps.token()), ACT_FOR);
      const again = answer.code === "AlreadyExists" && unsure === keyOf(name, target) ? await ours(name, target) : "";
      if (!answer.ok && !again) {
        const said = messageOf(answer, words);
        if (answer.status === undefined) {
          // The first lost Create of this name and owner counts: a team made during it is still this one.
          if (unsure !== keyOf(name, target)) {
            sentAt = startedAt;
          }
          unsure = keyOf(name, target);
        }
        if (answer.code === "AlreadyExists") {
          marked(nameBox, said);
          input.focus();
        } else {
          refusal.textContent = said;
          refusal.hidden = false;
        }
        return false;
      }
      const body = answer.ok ? answer.body : { id: again };
      const id = String(body.id || (body.object && body.object.metadata && body.object.metadata.name) || "");
      made = { team: { id, name, owner: target }, bound: true, refusal: "", command: "" };
      if (kindOf(target) === "project" && name.length > PROJECT_NAME_MOST) {
        made.bound = false;
        made.refusal = words.bindingLong(name);
        made.command = bindingCommand(name, commanded(), "<binding>");
      } else if (kindOf(target) === "project") {
        const bound = await asked(deps.fetcher, bindingRequest(name, target.id, deps.token()), ACT_FOR);
        if (!bound.ok) {
          made.bound = false;
          made.refusal = whyOf(bound, deps.lang());
          made.command = bindingCommand(name, commanded());
        }
      }
      return true;
    })().finally(() => {
      f.busy = null;
    });
    return f.busy;
  };
  await kit.sheet(anchor, { title: words.newTeam, body, verb: words.create, command: () => createCommand(input.value.trim(), f.owner, commanded()), words: words.cli, save });
  return made;
}

// What New team says once done (point 5): "Team <name> created", or, through the kit's refused (NDS M2), what
// is missing, why and Show command. after: a text after the success (what the Serves card's bind did), never in the why of
// what is missing. Resolves once it goes.
export async function told(kit, anchor, made, lang, after = "") {
  const words = textOf(lang);
  if (made.bound) {
    return kit.snack(anchor, [words.created(made.team.name), after].filter(Boolean).join("; "));
  }
  return kit.refused(anchor, {
    what: words.unbound(made.team.name), why: made.refusal,
    // The person's own step: the dialog never says that the portal runs it.
    next: { label: words.showCommand, run: () => kit.commandModal(anchor, made.command, { ...words.cli, runs: words.runYourself, shows: words.runYourself }) },
  });
}

// ---- Edit team.

// The sheet. deps as newTeam's. team: {id, name, owner, description}; path: its owner's path as shown ("payments", or
// the Organization's NAME); access: its rows as shown; link: the hash of its Access tab; done(): called as soon as the API
// saved it, so the screen reads again under the green, and when a write with no answer may have changed it; doubt: such a
// write went before, so the team is read before the form shows it. Resolves {team, saved, doubt}, once the sheet went: doubt
// when the answer of a write never came, which may still reach the team.
export async function editTeam(anchor, deps, { team, path, access, link, done = null, doubt = false }) {
  const { doc, kit } = deps;
  const words = textOf(deps.lang());
  const h = maker(doc);
  const body = h("div", "team-form");
  // What the form says over its fields until the next Save (#4461): that an approval holds the write, neither saved nor
  // failed, or what the team holds after an answer that never came.
  const notice = h("p", "nk-notice");
  notice.setAttribute("role", "alert");
  notice.hidden = true;
  const say = (text, tone = "warning") => {
    notice.dataset.tone = tone;
    notice.replaceChildren(...(tone === "warning" ? [deps.icon("attention")] : []), h("span", "", text));
    notice.hidden = false;
    notice.scrollIntoView({ block: "nearest" });
  };
  const nameBox = kit.field(doc, { name: "name", label: words.name, value: team.name, readonly: true, help: words.nameLocked });
  lockField(doc, deps, nameBox);
  const owner = ownerField(doc, deps, { id: "team-edit-owner", label: words.owner, locked: true });
  owner.show(team.owner, path, { help: words.ownerLocked, choose: "" });
  const description = kit.field(doc, { name: "description", label: words.description, value: team.description || "", optional: words.optional });
  const rows = accessBox(doc, words, { id: "team-edit-access", rows: access, link });
  body.append(notice, nameBox, owner.box, description, rows.box);
  const typed = description.querySelector("input");
  let saved = false;
  // The description the API holds, null when nobody knows it: a write whose answer never came may have changed it.
  let held = String(team.description || "").trim();
  // The text of that write, which may still arrive after a read: only the same text counts as nothing to save.
  let sent = null;
  let saving = false;
  const read = async () => {
    const found = await asked(deps.fetcher, readRequest(at(TEAMS, team.id), deps.token()), CHECK_FOR);
    held = found.ok && found.body.object ? String((found.body.object.spec || {}).description || "").trim() : null;
  };
  // Before the form is back after an answer that never came: the team again, and the screen under the form. What
  // the team holds is said once the form is back: Save writes over it.
  const check = async () => {
    await Promise.allSettled([read(), done ? done() : null]);
    return () => (held === typed.value.trim() ? say(words.landed, "neutral") : say(held === null ? words.unread : words.differs(held)));
  };
  if (doubt) {
    const view = doc.defaultView;
    const from = view.location.hash;
    await kit.busy(anchor, read);
    if (view.location.hash !== from) {
      return { team, saved, doubt };
    }
    typed.value = held === null ? typed.value : held;
  }
  const save = () => {
    notice.hidden = true;
    // Nothing changed: nothing to write.
    const text = typed.value.trim();
    if (text === held && (sent === null || sent === text)) {
      return true;
    }
    saving = true;
    return (async () => {
      const answer = await asked(deps.fetcher, editRequest(team, typed.value, deps.token()), ACT_FOR);
      saving = false;
      if (!answered(answer)) {
        held = null;
        sent = text;
        return { known: false, why: answer.late ? words.silent : words.lost, next: words.next.check, check };
      }
      if (answer.code === "Held" || (answer.ok && answer.body.held)) {
        say(answer.ok ? words.waits(team.name) : messageOf(answer, words));
        return false;
      }
      if (!answer.ok) {
        return { why: whyOf(answer, deps.lang()), next: words.next[nextOf(answer)], check: sent === null ? null : check };
      }
      saved = true;
      held = text;
      sent = null;
      if (done) {
        done();
      }
      return true;
    })();
  };
  // A click on the Access link leaves the sheet for the tab.
  rows.box.querySelector("a").addEventListener("click", (event) => {
    // While Save runs the sheet holds: the link waits too.
    if (saving) {
      event.preventDefault();
      return;
    }
    const shut = rows.box.closest(".nk-sheet") && rows.box.closest(".nk-sheet").querySelector('[data-act="close"]');
    if (shut) {
      shut.click();
    }
  });
  await kit.sheet(anchor, { title: words.editTitle(team.name), body, verb: words.save, command: editCommand(team.name), words: words.cli, save, feedback: { saved: words.saved(team.name), failed: words.notSaved(team.name), unknown: words.unknown(team.name) } });
  return { team, saved, doubt: held === null || sent !== null };
}

