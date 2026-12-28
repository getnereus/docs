// A Project's Edit (#3723) and an Organization's (#3750), shared by the Projects screen (projects.js) and the Organizations
// screen (organizations.js): who is offered it, its sheet and what comes after. kind is "project" unless given.
//
// The sheet is Edit team's (team-form.js): Name, the parent locked, since a Project never moves, and Repository; an
// Organization has its Name alone. Save sends what changed, the name first: PATCH /v1/tenancy/{plural}/{id} {"name"}, as
// `nereus project rename` does, then PUT /v1/tenancy/projects/{id} with the rest of the spec, as `nereus tenancy apply`
// does. It ends in the outcome that fills the sheet (#4471, NDS AF5). When the second fails the red says that only a part
// was saved, the list has the name saved, and Save sends the repository alone. After an answer that never came, what the API
// holds is read before anything is said to be saved, or sent again. Every Save reads it first, and stops on a field that
// somebody else changed too (meanwhile.js, #4545).
//
// The id never changes, so the item stays chosen under its new name. The Project's team keeps its own name: nothing here
// looks it up by the Project's. Each text is one short sentence, never the API's own message, which names commands and
// codes for the CLI. Every name comes from the API and is written through textContent.
//
// The pure part runs in node (test_node_edit.mjs); editSheet and nodeEditor draw.

import { amendment, mark, replacement } from "./actions.js";
import { metOf, sayNow, textOf as meanwhileOf } from "./meanwhile.js";
import { ACT_FOR, CHECK_FOR, nameRule, sure, whyUnsure } from "./onboard.js";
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
    gone: { project: (name) => `${name} was deleted meanwhile.`, organization: (name) => `${name} was deleted meanwhile.` },
    forbidden: (name) => `You may not edit ${name}.`,
    refused: "The API refused the change.",
    // The outcome's titles, each in its parts; partly and maybePartly: the name was saved before the repository was not.
    ends: {
      project: (name) => ({
        saved: ["Project ", name, " saved"], failed: ["Project ", name, " was not saved"], unknown: ["Project ", name, " may not have been saved"],
        partly: ["Project ", name, " was only partly saved"], maybePartly: ["Project ", name, " may be only partly saved"],
      }),
      organization: (name) => ({
        saved: ["Organization ", name, " saved"], failed: ["Organization ", name, " was not saved"], unknown: ["Organization ", name, " may not have been saved"],
        partly: ["Organization ", name, " was only partly saved"], maybePartly: ["Organization ", name, " may be only partly saved"],
      }),
    },
    unread: "It could not be read, so it is not known whether it was saved.",
    notYet: "It is not saved yet.",
    check: "Check it before you save it again.",
    kept: "What you typed is still in the form.",
    signin: "What you typed is still in the form: copy it, then sign in again.",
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
    gone: { project: (name) => `${name} foi apagado nesse meio-tempo.`, organization: (name) => `${name} foi apagada nesse meio-tempo.` },
    forbidden: (name) => `Você não pode editar ${name}.`,
    refused: "A API recusou a mudança.",
    ends: {
      project: (name) => ({
        saved: ["Projeto ", name, " salvo"], failed: ["Projeto ", name, " não foi salvo"], unknown: ["Projeto ", name, " talvez não tenha sido salvo"],
        partly: ["Projeto ", name, " foi salvo só em parte"], maybePartly: ["Projeto ", name, " talvez tenha sido salvo só em parte"],
      }),
      organization: (name) => ({
        saved: ["Organização ", name, " salva"], failed: ["Organização ", name, " não foi salva"], unknown: ["Organização ", name, " talvez não tenha sido salva"],
        partly: ["Organização ", name, " foi salva só em parte"], maybePartly: ["Organização ", name, " talvez tenha sido salva só em parte"],
      }),
    },
    unread: "Não foi possível ler, então não se sabe se foi salvo.",
    notYet: "Ainda não foi salvo.",
    check: "Confira antes de salvar de novo.",
    kept: "O que você digitou continua no formulário.",
    signin: "O que você digitou continua no formulário: copie e entre de novo.",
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
  return reasonOf(answer, name, { ...generic, forbidden: words.forbidden, refused: words.refused, conflict: meanwhileOf(lang).changed, unread: generic.failed });
}

// ---- The sheet.
// spec: { kind, item (the object as listed), parent ({ kind, id, name (its own), shown (its path on the screen), path (its
// path in a command) }, null for an Organization), command (what names the node now, given its name), cli (the command
// button's words), rename(name), write(item, repository) and read(), each resolving the API's answer, changed(item) (the
// lists take what was saved, or what the API holds now), unsure() (a write may have run: the lists are read again behind) }.
// Resolves { changed }: whether something was saved, or may have been.
export async function editSheet(anchor, { doc, kit, lang, icon }, { kind = "project", item, parent, command, cli, rename, write, read, changed, unsure }) {
  const words = textOf(lang);
  const meanwhile = meanwhileOf(lang);
  const view = doc.defaultView;
  const project = kind === "project";
  // The object as the API last said it.
  let held = item;
  const nameOf = (from = held) => from.spec.name || from.metadata.name;
  const repositoryOf = (from = held) => from.spec.repository || "";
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
  let inDoubt = false;
  // What was sent with no sure answer, by field, until the field is seen to change: found there, it is this form's own.
  const sent = new Map();
  // Whether the name was saved and the repository was not, in this Save or one before it.
  let partly = false;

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
  // the person typed stays: the old value typed back over a write in doubt is one. Resolves the fields that somebody else
  // changed too, each to another value, with the one it has now under it.
  const hold = (next) => {
    const met = fields.map(([field, input, of]) => [field, input, of, metOf({ first: of(), typed: input.value.trim(), now: of(next), sent: sent.get(field) })]);
    for (const [field, , of] of fields.filter(([, , of]) => of(next) !== of())) {
      sent.delete(field);
    }
    held = next;
    for (const [, input, of] of met.filter(([, , , how]) => how === "theirs")) {
      input.value = of();
    }
    const clash = met.filter(([, , , how]) => how === "both");
    for (const [field, , of] of clash) {
      const line = meanwhile.nowIs(of() || meanwhile.none);
      if (field === "name") {
        note = line;
      } else {
        sayNow(doc, repositoryBox, line);
      }
    }
    titled();
    hint();
    changed(held);
    return clash;
  };
  // The form back for the person to choose: the next Save sends what is typed, on purpose.
  const told = (clash) => () => {
    refuse("error", meanwhile.changed);
    ((clash[0] && clash[0][1]) || nameInput).focus();
  };
  // Reads what a write in doubt left; with no answer the doubt stays, and the next Save reads first. Resolves the read's
  // answer and the fields somebody else changed too.
  const settle = async () => {
    const now = await read();
    let clash = [];
    let took = [];
    if (now.ok && now.body.object) {
      clash = hold(now.body.object);
      took = fields.filter(([field, , of]) => doubts.get(field) === of()).map(([field]) => field);
      saved = saved || took.length > 0;
      doubts.clear();
      if (took.includes("name")) {
        note = words.nameSaved;
        hint();
        partly = typedRepository() !== repositoryOf();
      }
    }
    return { now, clash, took };
  };
  // The object a write answered, or, when it has none, the one held with what was sent.
  const objectOf = (answer, spec) => (answer.body && answer.body.object && answer.body.object.spec ? answer.body.object : { ...held, spec });

  // A red (outcome.js's answer) for a write that did not go through, or that no answer says went through.
  const waits = () => refuse("warning", deleteTextOf(lang).waits);
  const failed = (answer) => {
    if (!sure(answer) || answer.code === "NotFound") {
      unsure();
    }
    if (answer.status === 401) {
      return { signin: true, known: doubts.size ? false : undefined, why: whyNot(answer, nameOf(), lang, kind), next: words.signin, check: doubts.size ? check : null };
    }
    if (doubts.size) {
      return { known: false, why: words.unread, next: words.check, check };
    }
    return { why: whyNot(answer, nameOf(), lang, kind), next: answer.status === 403 ? deleteTextOf(lang).ask : words.kept };
  };
  // A write with no answer: what the API holds now says whether it went through; read and not there, it may still be on its
  // way. Resolves true once it did.
  const doubted = async (field, value, answer) => {
    doubts.set(field, value);
    sent.set(field, [...(sent.get(field) || []), value]);
    inDoubt = true;
    const { clash } = await settle();
    // Before the field's own outcome: with the name saved, the repository is written next, over what somebody else left.
    if (clash.length) {
      unsure();
      return told(clash);
    }
    const of = fields.find(([each]) => each === field)[2];
    if (!doubts.size && of() === value) {
      return true;
    }
    unsure();
    return { known: false, why: whyUnsure(answer, lang, answer.late ? deleteTextOf(lang).silent : deleteTextOf(lang).lost), next: words.check, check };
  };
  // Before the form is back: what is there now. Green when it is all that is typed.
  const check = async () => {
    const { clash } = await settle();
    if (doubts.size) {
      return () => refuse("warning", words.unread);
    }
    if (clash.length) {
      return told(clash);
    }
    return saved && typedName() === nameOf() && typedRepository() === repositoryOf() ? true : () => refuse("warning", words.notYet);
  };

  const renamed = async (name) => {
    const answer = await rename(name);
    if (answer.ok) {
      saved = true;
      const clash = hold(objectOf(answer, { ...held.spec, name }));
      return clash.length ? told(clash) : true;
    }
    if (answer.code === "Held") {
      return waits;
    }
    if (answer.code === "Conflict") {
      // Changed between the read and the write.
      const now = await read();
      return told(now.ok && now.body.object ? hold(now.body.object) : []);
    }
    const wrong = { AlreadyExists: () => words.taken[kind](parent && parent.name), Immutable: () => words.refusedName, Invalid: () => words.refusedName };
    if (Object.hasOwn(wrong, answer.code)) {
      return () => {
        mark(nameBox, wrong[answer.code]());
        nameInput.focus();
      };
    }
    return !sure(answer) ? doubted("name", name, answer) : failed(answer);
  };
  const moved = async (repository) => {
    const answer = await write(held, repository);
    if (answer.ok) {
      saved = true;
      const { repository: _, ...spec } = held.spec;
      hold(objectOf(answer, { ...spec, ...(repository ? { repository } : {}) }));
      return true;
    }
    if (answer.code === "Held") {
      return waits;
    }
    return !sure(answer) ? doubted("repository", repository, answer) : failed(answer);
  };
  const both = async (name, repository, renames, moves) => {
    const first = !renames || await renamed(name);
    partly = partly || (renames && moves && nameOf() === name);
    if (first !== true || !moves) {
      // The rename went through, and its answer had a repository somebody else changed: what is left to choose is that alone.
      if (first !== true && renames && moves && nameOf() === name && !doubts.size) {
        note = words.nameSaved;
        hint();
      }
      return first;
    }
    const second = await moved(repository);
    if (second === true) {
      partly = false;
    } else if (partly) {
      note = words.nameSaved;
      hint();
    }
    return second;
  };
  // What the API holds just before the write: what to answer when it cannot be sent, or null. It is held against the form, so
  // nobody's change is written over in silence, and a Project somebody deleted is not made again by an apply of its name.
  const looked = async () => {
    const now = await read();
    if (!now.ok || !now.body.object) {
      const red = failed(now.ok ? {} : now);
      return now.code === "NotFound" || red.signin || now.status === 403 ? red : { ...red, why: meanwhile.unchecked };
    }
    const clash = hold(now.body.object);
    return clash.length ? told(clash) : null;
  };
  const checked = async () => {
    const stop = await looked();
    if (stop) {
      return stop;
    }
    const [name, repository] = [typedName(), typedRepository()];
    const [renames, moves] = [name !== nameOf(), repository !== repositoryOf()];
    partly = partly && moves;
    // Somebody else gave it the same values: they are there.
    return renames || moves ? both(name, repository, renames, moves) : true;
  };
  const save = () => {
    notice.hidden = true;
    if (project) {
      sayNow(doc, repositoryBox, "");
    }
    if (doubts.size) {
      return (async () => {
        const { now, clash, took } = await settle();
        if (doubts.size) {
          return failed(now);
        }
        if (clash.length) {
          return told(clash);
        }
        // The first read since the write says it is not there: never done, or undone by somebody else since. Nobody can tell,
        // so it is said before it is sent again.
        const undone = !took.length && (typedName() !== nameOf() || typedRepository() !== repositoryOf());
        return undone ? () => refuse("warning", words.notYet) : save();
      })();
    }
    const name = typedName();
    const repository = typedRepository();
    const renames = name !== nameOf();
    const moves = repository !== repositoryOf();
    partly = partly && moves;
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
    // Nothing to send: all of it was saved before, which is still said, or nothing was changed.
    return renames || moves ? checked() : saved ? Promise.resolve(true) : true;
  };
  const feedback = () => {
    const { saved: whole, failed: not, unknown, partly: part, maybePartly } = words.ends[kind](nameOf());
    return partly ? { saved: whole, failed: part, unknown: maybePartly } : { saved: whole, failed: not, unknown };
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
  await kit.sheet(anchor, { title: words.title[kind](nameOf()), body, verb: words.save, command: commands, yaml, words: cli, save, feedback });
  view.removeEventListener("hashchange", left);
  return { changed: saved || inDoubt };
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
    if (same()) {
      await screen.load();
    }
    // The bar's context names the Organization and the active Project.
    await screen.reloadMe();
  }

  return { may: rights.may, edit };
}
