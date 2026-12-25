// A Project's Edit (#3723) and an Organization's (#3750), shared by the Projects screen (projects.js) and the Organizations
// screen (organizations.js): who is offered it, its sheet and what comes after. kind is "project" unless given.
//
// The sheet is Edit team's (team-form.js): Name, the parent locked, since a Project never moves, and Repository; an
// Organization has its Name alone. Save sends what changed, the name first: PATCH /v1/tenancy/{plural}/{id} {"name"}, as
// `nereus project rename` does, then PUT /v1/tenancy/projects/{id} with the rest of the spec, as `nereus tenancy apply`
// does. When the second fails the sheet stays, the list has the name saved, and Save sends the repository alone.
//
// The id never changes, so the item stays chosen under its new name. The Project's team keeps its own name: nothing here
// looks it up by the Project's. Each text is one short sentence, never the API's own message, which names commands and
// codes for the CLI. Every name comes from the API and is written through textContent.
//
// The pure part runs in node (test_node_edit.mjs); editSheet and nodeEditor draw.

import { amendment, mark, replacement } from "./actions.js";
import { ACT_FOR, CHECK_FOR, nameRule } from "./onboard.js";
import { PLURALS, TENANCY, giveBack, reasonOf, screenRights, textOf as deleteTextOf } from "./project-delete.js";
import { lockField, ownerField } from "./team-form.js";
import { yamlLines } from "./yaml.js";

const PLATFORM = "getnereus.dev/platform";
// What the CRD takes as a repository (reefs/tenancy/projects.yaml).
const REPOSITORY = /^https:\/\/\S+$/;
const REPOSITORY_MOST = 2048;

const TEXTS = {
  en: {
    edit: "Edit",
    editOf: (name) => `Edit ${name}`,
    save: "Save",
    title: { project: (name) => `Edit Project ${name}`, organization: (name) => `Edit Organization ${name}` },
    name: "Name",
    nameHelp: "Lowercase letters, digits and '-', starting with a letter.",
    nameInvalid: "A name takes lowercase letters, digits and '-', starting with a letter, at most 63.",
    renameHint: "The old name stops working in commands and files.",
    required: (label) => `${label} is required.`,
    parent: { organization: "Organization", project: "Parent Project" },
    parentHelp: "A Project stays where it was created.",
    repository: "Repository",
    optional: "optional",
    repositoryHelp: "An address that starts with https://",
    repositoryInvalid: "A repository's address starts with https://.",
    repositoryUser: "A repository's address takes no user name or password.",
    taken: { project: (parent) => `${parent} already has a Project with this name: choose another.`, organization: () => "Another Organization has this name: choose another." },
    refusedName: "This name cannot be used here: choose another.",
    locked: {
      platform: "The platform's own Project keeps its name.",
      old: "Created before names could change: this one stays.",
      organization: "It is the platform's, or older than the rename: its name stays.",
    },
    nameSaved: "The name was saved.",
    repositoryNotSaved: "The repository was not saved: try again.",
    changedMeanwhile: "It changed while you edited: check and save again.",
    nowIs: (name) => `Now: ${name}`,
    gone: { project: (name) => `${name} was deleted meanwhile.`, organization: (name) => `${name} was deleted meanwhile.` },
    forbidden: (name) => `You may not edit ${name}.`,
    refused: "The API refused the change.",
    saved: { project: (name) => `Project ${name} saved`, organization: (name) => `Organization ${name} saved` },
    // The file names its object by the name (ADR 0039), so before the rename it would make another one.
    fileAfterRename: "Run the rename first: without it, this file creates another one.",
  },
  "pt-BR": {
    edit: "Editar",
    editOf: (name) => `Editar ${name}`,
    save: "Salvar",
    title: { project: (name) => `Editar Projeto ${name}`, organization: (name) => `Editar Organização ${name}` },
    name: "Nome",
    nameHelp: "Letras minúsculas, dígitos e '-', começando por uma letra.",
    nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', começando por uma letra, até 63.",
    renameHint: "O nome antigo para de funcionar em comandos e arquivos.",
    required: (label) => `${label} é obrigatório.`,
    parent: { organization: "Organização", project: "Projeto pai" },
    parentHelp: "Um Projeto fica onde foi criado.",
    repository: "Repositório",
    optional: "opcional",
    repositoryHelp: "Um endereço que começa com https://",
    repositoryInvalid: "O endereço de um repositório começa com https://.",
    repositoryUser: "O endereço de um repositório não leva usuário nem senha.",
    taken: { project: (parent) => `${parent} já tem um Projeto com este nome: escolha outro.`, organization: () => "Outra Organização tem este nome: escolha outro." },
    refusedName: "Este nome não pode ser usado aqui: escolha outro.",
    locked: {
      platform: "O Projeto da própria plataforma mantém o nome.",
      old: "Criado antes de os nomes poderem mudar: este fica.",
      organization: "Ela é da plataforma, ou anterior à troca de nome: o nome fica.",
    },
    nameSaved: "O nome foi salvo.",
    repositoryNotSaved: "O repositório não foi salvo: tente de novo.",
    changedMeanwhile: "Mudou enquanto você editava: confira e salve de novo.",
    nowIs: (name) => `Agora: ${name}`,
    gone: { project: (name) => `${name} foi apagado nesse meio-tempo.`, organization: (name) => `${name} foi apagada nesse meio-tempo.` },
    forbidden: (name) => `Você não pode editar ${name}.`,
    refused: "A API recusou a mudança.",
    saved: { project: (name) => `Projeto ${name} salvo`, organization: (name) => `Organização ${name} salva` },
    fileAfterRename: "Rode a troca de nome antes: sem ela, este arquivo cria outro.",
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// ---- The requests.
// Whether the person may change the Projects at a node ({kind, id}), as `nereus authorization can-i apply` asks it; an
// Organization is asked at itself. It is the right both writes ask.
export const editQuestion = (node, kind = "project") => ({ verb: "apply", reef: "tenancy", kinds: PLURALS[kind], owner: { kind: node.kind, id: node.id } });
const at = (id, kind) => `${TENANCY}/${PLURALS[kind]}/${encodeURIComponent(id)}`;
export const renameRequest = (id, name, accessToken, kind = "project") => amendment(at(id, kind), { name }, accessToken);
// The rest of the spec as it is stored, without the name: an apply never renames. An empty repository is none.
export function repositoryRequest(item, repository, accessToken) {
  const { name: _, repository: before, ...spec } = item.spec;
  return replacement(at(item.metadata.name, "project"), { spec: { ...spec, ...(repository ? { repository } : {}) }, mustNotExist: false }, accessToken);
}

// ---- What the sheet knows.
// Why a Project keeps its name, or "": the platform's own ("platform"), or one made before ids, whose name is its id
// ("old"). An Organization comes from GET /v1/me, which says only its id and its name: the two alike is either.
export function lockOf(item, kind = "project") {
  const { metadata = {}, spec = {} } = item;
  if (kind === "organization") {
    return metadata.name === spec.name ? "organization" : "";
  }
  return (metadata.labels || {})[PLATFORM] === "true" ? "platform" : spec.name ? "" : "old";
}

// Which of an address's rules a typed one breaks, as the word that says it, or "".
export function repositoryFault(typed) {
  if (!typed) {
    return "";
  }
  if (typed.length > REPOSITORY_MOST || !REPOSITORY.test(typed)) {
    return "repositoryInvalid";
  }
  try {
    const { username, password } = new URL(typed);
    return username || password ? "repositoryUser" : "";
  } catch {
    return "repositoryInvalid";
  }
}
export const repositoryOk = (typed) => !repositoryFault(typed);

// The commands that do what Save does: the rename when the name changed, the apply when the rest did, and the apply alone
// when nothing changed yet. path: what names the node (organizations.js commandPathOf).
export function commandsOf({ kind = "project", path, before, name, moves }) {
  const renames = name !== before;
  return [
    ...(renames ? [`nereus ${kind} rename ${path} ${name}`] : []),
    ...(moves || !renames ? [`nereus tenancy apply --from-file ${name}.yaml`] : []),
  ].join("\n");
}

// The file `nereus tenancy apply` takes: the object by its name, under its parent's path (ADR 0039).
export function fileOf({ kind = "project", name, parent = null, repository = "" }) {
  const spec = { ...(parent ? { parent: { kind: parent.kind, id: parent.path } } : {}), ...(repository ? { repository } : {}) };
  const file = { apiVersion: "tenancy.getnereus.dev/v1alpha1", kind: kind === "project" ? "Project" : "Organization", metadata: { name }, spec };
  return `${yamlLines(file, "", []).join("\n")}\n`;
}

// Why nothing was saved, in one short sentence.
export function whyNot(answer, name, lang, kind = "project") {
  const words = textOf(lang);
  if (answer.code === "NotFound") {
    return words.gone[kind](name);
  }
  const generic = deleteTextOf(lang);
  return reasonOf(answer, name, { ...generic, forbidden: words.forbidden, refused: words.refused, conflict: words.changedMeanwhile, unread: generic.failed });
}
// Whether the write may have run: no answer, or a failure of the API's own.
const unsureOf = (answer) => !(answer.status < 500);
// Whether the same write can go through when sent again.
const againHelps = (answer) => unsureOf(answer) || answer.status === 409 || answer.status === 429;

// ---- The sheet.
// spec: { kind, item (the object as listed), parent ({ kind, id, name (its own), shown (its path on the screen), path (its
// path in a command) }, null for an Organization), command (what names the node now, given its name), cli (the command
// button's words), rename(name), write(item, repository) and read(), each resolving the API's answer, changed(item) (the
// lists take what was saved, or what the API holds now), unsure() (a write may have run: the lists are read again behind) }.
// Resolves { name, changed (something was saved, or may have been), done (closed by a Save that went through) }.
export async function editSheet(anchor, { doc, kit, lang, icon }, { kind = "project", item, parent, command, cli, rename, write, read, changed, unsure }) {
  const words = textOf(lang);
  const view = doc.defaultView;
  const project = kind === "project";
  // The object as the API last said it.
  let held = item;
  const nameOf = () => held.spec.name || held.metadata.name;
  const repositoryOf = () => held.spec.repository || "";
  const lock = lockOf(item, kind);
  let saved = false;

  const body = doc.createElement("div");
  body.className = "team-form";
  const notice = doc.createElement("p");
  notice.className = "nk-notice";
  notice.setAttribute("role", "alert");
  notice.hidden = true;
  const refuse = (tone, message) => {
    notice.dataset.tone = tone;
    notice.textContent = message;
    notice.hidden = false;
  };
  const typing = (input) => {
    input.autocomplete = "off";
    input.spellcheck = false;
    input.setAttribute("autocapitalize", "none");
  };
  const nameBox = kit.field(doc, { name: "name", label: words.name, value: nameOf(), required: !lock, readonly: Boolean(lock), help: lock ? words.locked[lock] : words.nameHelp });
  const nameInput = nameBox.querySelector("input");
  const nameHelp = nameBox.querySelector(".nk-field-help");
  typing(nameInput);
  nameInput.maxLength = 63;
  if (lock) {
    lockField(doc, { icon }, nameBox);
  }
  body.append(notice, nameBox);
  let repositoryBox = null;
  let repositoryInput = null;
  if (project) {
    const above = ownerField(doc, { icon }, { id: "node-edit-parent", label: words.parent[parent.kind.toLowerCase()], locked: true });
    above.button.name = "parent";
    above.show(parent, parent.shown, { help: words.parentHelp });
    repositoryBox = kit.field(doc, { name: "repository", label: words.repository, value: repositoryOf(), optional: words.optional, help: words.repositoryHelp });
    repositoryInput = repositoryBox.querySelector("input");
    repositoryInput.type = "url";
    repositoryInput.inputMode = "url";
    typing(repositoryInput);
    repositoryInput.addEventListener("input", () => mark(repositoryBox, ""));
    body.append(above.box, repositoryBox);
  }
  const typedName = () => (lock ? nameOf() : nameInput.value.trim());
  const typedRepository = () => (project ? repositoryInput.value.trim() : "");
  // The fields whose write ended with no answer, each with what was sent: what the API holds is unknown until it is read.
  const doubts = new Map();

  // Under Name: its rule; once it differs, what a rename costs; after a save or a conflict, what happened to it.
  let note = "";
  const hint = () => {
    if (!lock) {
      nameHelp.textContent = note || (typedName() && typedName() !== nameOf() ? words.renameHint : words.nameHelp);
    }
  };
  nameInput.addEventListener("input", () => {
    note = "";
    mark(nameBox, "");
    hint();
  });
  const sheetOf = () => body.closest(".nk-sheet");
  const titled = () => {
    const sheet = sheetOf();
    if (sheet) {
      sheet.querySelector(".nk-sheet-title").textContent = words.title[kind](nameOf());
      sheet.setAttribute("aria-label", words.title[kind](nameOf()));
    }
  };
  const fields = [["name", nameInput, nameOf], ...(project ? [["repository", repositoryInput, repositoryOf]] : [])];
  // What the API holds now: the title, the hint and the lists follow it, a field the person did not change too, and what
  // the person typed stays: the old value typed back over a write in doubt is one.
  const hold = (next) => {
    const untouched = fields.filter(([field, input, of]) => !doubts.has(field) && input.value.trim() === of());
    held = next;
    for (const [, input, of] of untouched) {
      input.value = of();
    }
    titled();
    hint();
    changed(held);
  };
  // Reads what a write in doubt left; with no answer the doubt stays, and the next Save reads first.
  const settle = async () => {
    const now = await read();
    if (now.ok && now.body.object) {
      hold(now.body.object);
      const took = fields.filter(([field, , of]) => doubts.get(field) === of()).map(([field]) => field);
      saved = saved || took.length > 0;
      doubts.clear();
      if (took.includes("name")) {
        note = words.nameSaved;
        hint();
      }
    }
    return now;
  };
  // The object a write answered, or, when it has none, the one held with what was sent.
  const objectOf = (answer, spec) => (answer.body && answer.body.object && answer.body.object.spec ? answer.body.object : { ...held, spec });

  const renamed = async (name) => {
    const answer = await rename(name);
    if (answer.ok) {
      saved = true;
      hold(objectOf(answer, { ...held.spec, name }));
      return true;
    }
    if (answer.code === "Conflict") {
      // Nothing typed is wrong: it says to look again, in the warning's tone, never the error's.
      const now = await read();
      if (now.ok && now.body.object) {
        note = words.nowIs(now.body.object.spec.name);
        hold(now.body.object);
      }
      refuse("warning", words.changedMeanwhile);
      nameInput.focus();
      return false;
    }
    const wrong = { AlreadyExists: () => words.taken[kind](parent && parent.name), Immutable: () => words.refusedName, Invalid: () => words.refusedName };
    if (Object.hasOwn(wrong, answer.code)) {
      mark(nameBox, wrong[answer.code]());
      nameInput.focus();
    } else {
      refuse("error", whyNot(answer, nameOf(), lang, kind));
      if (unsureOf(answer)) {
        doubts.set("name", name);
        await settle();
      }
      if (unsureOf(answer) || answer.code === "NotFound") {
        unsure();
      }
    }
    return false;
  };
  const moved = async (repository, after) => {
    // One whose id is its name: an apply of a name nothing has makes a Project, so it is read first (#4167 closes the rest).
    const there = lock ? await read() : { ok: true };
    const answer = there.ok ? await write(held, repository) : there;
    if (answer.ok) {
      saved = true;
      const { repository: _, ...spec } = held.spec;
      hold(objectOf(answer, { ...spec, ...(repository ? { repository } : {}) }));
      return true;
    }
    if (there.ok && unsureOf(answer)) {
      doubts.set("repository", repository);
      await settle();
      if (!doubts.size && repositoryOf() === repository) {
        return true;
      }
    }
    if (after) {
      note = words.nameSaved;
      hint();
    }
    mark(repositoryBox, againHelps(answer) && !doubts.size ? words.repositoryNotSaved : whyNot(answer, nameOf(), lang, kind));
    repositoryInput.focus();
    if (unsureOf(answer) || answer.code === "NotFound") {
      unsure();
    }
    return false;
  };
  const save = () => {
    notice.hidden = true;
    if (doubts.size) {
      return (async () => {
        const now = await settle();
        if (!doubts.size) {
          return save();
        }
        refuse("error", whyNot(now, nameOf(), lang, kind));
        return false;
      })();
    }
    const name = typedName();
    const repository = typedRepository();
    const renames = name !== nameOf();
    const moves = repository !== repositoryOf();
    const wrongName = !name ? words.required(words.name) : renames && !nameRule.test(name) ? words.nameInvalid : "";
    const fault = moves ? repositoryFault(repository) : "";
    const wrongRepository = fault ? words[fault] : "";
    mark(nameBox, wrongName);
    if (project) {
      mark(repositoryBox, wrongRepository);
    }
    if (wrongName || wrongRepository) {
      (wrongName ? nameInput : repositoryInput).focus();
      return false;
    }
    if (!renames && !moves) {
      return true;
    }
    return (async () => (!renames || await renamed(name)) && (!moves || moved(repository, renames)))();
  };

  // The command and the file follow the fields; a name that cannot be one leaves the name as it is.
  const named = () => (nameRule.test(typedName()) ? typedName() : nameOf());
  const commands = () => commandsOf({ kind, path: command(nameOf()), before: nameOf(), name: named(), moves: typedRepository() !== repositoryOf() });
  const yaml = () => ({
    name: named(), file: `${named()}.yaml`, text: fileOf({ kind, name: named(), parent, repository: typedRepository() }),
    ...(named() !== nameOf() ? { hint: words.fileAfterRename } : {}),
  });
  // The person left the screen under it (the browser's back): the sheet goes too, unless a write is on its way.
  const left = () => {
    const sheet = sheetOf();
    if (sheet && !sheet.hasAttribute("data-holding")) {
      sheet.querySelector('[data-act="cancel"]').click();
    }
  };
  view.addEventListener("hashchange", left);
  const done = await kit.sheet(anchor, { title: words.title[kind](nameOf()), body, verb: words.save, command: commands, yaml, words: cli, save });
  view.removeEventListener("hashchange", left);
  return { name: nameOf(), changed: saved || doubts.size > 0, done: Boolean(done) && saved };
}

// ---- The screens' part: { may(id), edit(id, from) }.
// deps: the screen's own (doc, kit, icon, lang, token, me, section). screen: kind ("project" unless given), what
// project-delete.js's projectDeleter takes (send, canI, gen, org, path, node, cli, rowsNode, one, anchor, load, redraw,
// reloadMe) and item(id) (the object as listed), parent(id) (editSheet's, null for an Organization), path(id), command(id,
// name) (what names the node in a command), read(id) (the API's answer with the object) and changed(id, item) (the lists
// take it and are drawn).
export function nodeEditor(deps, screen) {
  const { doc, kit } = deps;
  const kind = screen.kind || "project";
  const rights = screenRights(deps, screen, editQuestion, "canEdit");
  let open = false;

  async function edit(id, from) {
    const item = screen.item(id);
    if (open || !item) {
      return;
    }
    open = true;
    const lang = deps.lang();
    const org = screen.org();
    // A 403 says the rights held here are old.
    const sent = (request) => screen.send(request, ACT_FOR).then((answer) => {
      if (answer.status === 403) {
        rights.refresh();
      }
      return answer;
    });
    const same = () => screen.org() === org;
    let answer = null;
    try {
      answer = await editSheet(screen.anchor(from), { doc, kit, lang, icon: deps.icon }, {
        kind, item, parent: screen.parent(id), cli: screen.cli(),
        command: (name) => screen.command(id, name),
        rename: (name) => sent(renameRequest(id, name, deps.token(), kind)),
        write: (now, repository) => sent(repositoryRequest(now, repository, deps.token())),
        read: () => screen.read(id, CHECK_FOR),
        changed: (now) => same() && screen.changed(id, now),
        unsure: () => same() && screen.load(),
      });
    } finally {
      open = false;
    }
    giveBack(deps, screen, "edit", id, from);
    if (!answer.changed) {
      return;
    }
    if (answer.done) {
      kit.snack(screen.anchor(null), textOf(lang).saved[kind](answer.name));
    }
    if (same()) {
      await screen.load();
    }
    // The bar's context names the Organization and the active Project.
    await screen.reloadMe();
  }

  return { may: rights.may, edit };
}
