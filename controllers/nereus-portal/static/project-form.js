// The sheet that asks a NAME (#3434), shared by the Organizations' New Project and New organization (organizations.js) and
// the Projects screen's New Project and New sub-project (projects.js): one field in the kit's sheet (actions.js sheet()),
// checked as the CLI checks a NAME, and the command behind Show CLI command. The write runs while the sheet is open, its
// Create busy (NDS AF1), and ends in the outcome that fills it (#4471, NDS AF5): a name taken is said under it instead, and
// an approval that holds the write is neither green nor red. After an answer that never came nothing is sent again, nor said
// to be made, before the list, read again, says whether it is there. Every text through textContent.

import { mark as marked } from "./actions.js";
import { answered, nameRule, nextOf, whyOf } from "./onboard.js";

const TEXTS = {
  en: {
    create: "Create",
    projectIn: (organization) => `New Project in ${organization}`,
    subProjectIn: (project) => `New sub-project in ${project}`,
    projectName: "Project name",
    nameHint: "Lowercase letters, digits and '-', starting with a letter. Its team takes the same name.",
    nameInvalid: "A name takes lowercase letters, digits and '-', starting with a letter, at most 63.",
    required: (label) => `${label} is required.`,
    // The outcome's titles, each in its parts.
    ends: {
      project: (name) => ({ saved: ["Project ", name, " created"], failed: ["Project ", name, " was not created"], unknown: ["Project ", name, " may not have been created"] }),
      subProject: (name) => ({ saved: ["Sub-project ", name, " created"], failed: ["Sub-project ", name, " was not created"], unknown: ["Sub-project ", name, " may not have been created"] }),
      organization: (name) => ({ saved: ["Organization ", name, " created"], failed: ["Organization ", name, " was not created"], unknown: ["Organization ", name, " may not have been created"] }),
    },
    silent: "The API did not answer in time.",
    lost: "The connection dropped before the API answered.",
    unread: "The list could not be read, so it is not known whether it was created.",
    notThere: (name) => `${name} does not exist yet.`,
    taken: (name) => `${name} exists already: choose another name.`,
    waits: (name) => `${name} waits for an approval: nothing changes before it is given.`,
    // What comes next, by nextOf's answer, and check after an answer that never came.
    next: {
      check: "Check the list before you create it again.",
      again: "What you typed is still in the form. Try again in a moment.",
      change: "What you typed is still in the form: change it there and send it again.",
      ask: "What you typed is still in the form. Ask an administrator.",
      signin: "What you typed is still in the form: copy it, then sign in again.",
    },
  },
  "pt-BR": {
    create: "Criar",
    projectIn: (organization) => `Novo Projeto em ${organization}`,
    subProjectIn: (project) => `Novo subprojeto em ${project}`,
    projectName: "Nome do Projeto",
    nameHint: "Letras minúsculas, dígitos e '-', começando por uma letra. O time dele leva o mesmo nome.",
    nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', começando por uma letra, até 63.",
    required: (label) => `${label} é obrigatório.`,
    ends: {
      project: (name) => ({ saved: ["Projeto ", name, " criado"], failed: ["Projeto ", name, " não foi criado"], unknown: ["Projeto ", name, " talvez não tenha sido criado"] }),
      subProject: (name) => ({ saved: ["Subprojeto ", name, " criado"], failed: ["Subprojeto ", name, " não foi criado"], unknown: ["Subprojeto ", name, " talvez não tenha sido criado"] }),
      organization: (name) => ({ saved: ["Organização ", name, " criada"], failed: ["Organização ", name, " não foi criada"], unknown: ["Organização ", name, " talvez não tenha sido criada"] }),
    },
    silent: "A API não respondeu a tempo.",
    lost: "A conexão caiu antes de a API responder.",
    unread: "Não foi possível ler a lista, então não se sabe se foi criado.",
    notThere: (name) => `${name} ainda não existe.`,
    taken: (name) => `${name} já existe: escolha outro nome.`,
    waits: (name) => `${name} espera uma aprovação: nada muda antes dela.`,
    next: {
      check: "Confira a lista antes de criar de novo.",
      again: "O que você digitou continua no formulário. Tente de novo daqui a pouco.",
      change: "O que você digitou continua no formulário: mude lá e envie de novo.",
      ask: "O que você digitou continua no formulário. Peça a um administrador.",
      signin: "O que você digitou continua no formulário: copie e entre de novo.",
    },
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// The hold of an object an approval waits for (api/holds.py).
const HELD = "authorization.getnereus.dev/approval";
const metaOf = (item) => (item && item.metadata) || {};
const nameIn = (item) => String((item && item.spec && item.spec.name) || metaOf(item).name || "");
// How far this browser's clock may be behind the API's.
const SKEW = 60000;

// The creates whose answer never came, by place and name: { had: the ids of that name listed before the first try, at: when it
// was sent }. Kept past the sheet, and for both screens, so none is sent again before the list says whether it was made.
const unanswered = new Map();

// The object a create whose answer never came made, among items: of that name, not listed before it was sent, nor older.
export function madeOf(items, name, { had, at }) {
  return (Array.isArray(items) ? items : []).find((item) => {
    const created = Date.parse(metaOf(item).creationTimestamp || "");
    return nameIn(item) === name && !had.has(metaOf(item).name) && !(created < at - SKEW);
  }) || null;
}
// Whether no answer says what became of a write: none came, or a gateway's, which gave up on the API.
export const unsureOf = (answer) => !answered(answer) || answer.status === 502 || answer.status === 504;

// deps: { doc, kit (actions.js), lang }. title, label and help: the sheet's words; cli: the command's (COMMAND_WORDS's);
// command(name): the CLI's command for what is typed. kind: of ends (project, subProject, organization); place: a word for
// where it is made, the same on every screen. send(name) and read() resolve the API's answers (onboard.js asked): the create's,
// { id }, and the list's; inside(item): whether an item of it is in that place; items(): the ones known now. made(name, id):
// called as soon as it is known to be there, so the green goes onto it; unsure(): it may be there, and the screen reads its
// lists again. Resolves true once made, "held" when it waits for an approval, false when closed.
export async function nameSheet(anchor, { doc, kit, lang }, { title, label, help, cli, command, kind, place, send, read, inside = () => true, items = () => [], made, unsure = () => {} }) {
  const words = textOf(lang);
  const fields = doc.createElement("div");
  fields.className = "org-fields";
  const refusal = doc.createElement("p");
  refusal.className = "nk-notice";
  refusal.setAttribute("role", "alert");
  refusal.hidden = true;
  const say = (message, tone = "warning") => {
    refusal.dataset.tone = tone;
    refusal.textContent = message;
    refusal.hidden = false;
  };
  const box = kit.field(doc, { name: "name", label, help, required: true });
  const input = box.querySelector("input");
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("autocapitalize", "none");
  input.maxLength = 63;
  input.addEventListener("input", () => marked(box, ""));
  fields.append(refusal, box);
  const typed = () => input.value.trim();
  const keyOf = (name) => `${place}/${name}`;
  const mine = (list) => (Array.isArray(list) ? list : []).filter(inside);

  // What the list says of a create whose answer never came: true once it is there, { held: true }, false, null when the list
  // cannot be read, or what says that the name was taken before it.
  const look = async (name) => {
    const answer = await read();
    if (!answer.ok || !answer.body || !Array.isArray(answer.body.items)) {
      return null;
    }
    const there = madeOf(mine(answer.body.items), name, unanswered.get(keyOf(name)));
    if (!there) {
      // One of that name that was there before: no news of the create, and no other can be made.
      return mine(answer.body.items).some((item) => nameIn(item) === name) ? () => {
        marked(box, words.taken(name));
        input.focus();
      } : false;
    }
    unanswered.delete(keyOf(name));
    if ((metaOf(there).annotations || {})[HELD]) {
      return { held: true };
    }
    made(name, metaOf(there).name);
    return true;
  };
  const check = async (name) => {
    const there = await look(name);
    return there || (() => say(there === null ? words.unread : words.notThere(name)));
  };
  const unread = (name) => ({ known: false, why: words.unread, next: words.next.check, check: () => check(name) });
  const write = async (name) => {
    const key = keyOf(name);
    if (unanswered.has(key)) {
      const there = await look(name);
      if (there !== false) {
        return there || unread(name);
      }
    }
    const before = { had: new Set(mine(items()).filter((item) => nameIn(item) === name).map((item) => metaOf(item).name)), at: Date.now() };
    const answer = await send(name);
    if (answer.ok) {
      unanswered.delete(key);
      if (answer.body && answer.body.held) {
        return { held: true };
      }
      made(name, String((answer.body && answer.body.id) || ""));
      return true;
    }
    if (answer.code === "Held") {
      return () => say(words.waits(name));
    }
    if (answer.code === "AlreadyExists") {
      // One of an earlier try that landed after the list was read is still this one.
      const there = unanswered.has(key) ? await look(name) : false;
      if (there !== false) {
        return there || unread(name);
      }
      return () => {
        marked(box, answer.message || whyOf(answer, lang));
        input.focus();
      };
    }
    if (unsureOf(answer)) {
      unanswered.set(key, unanswered.get(key) || before);
      unsure();
      return { known: false, why: answer.late ? words.silent : words.lost, next: words.next.check, check: () => check(name) };
    }
    if (answer.status >= 500) {
      unsure();
    }
    return { signin: answer.status === 401, why: whyOf(answer, lang), next: words.next[nextOf(answer)], check: unanswered.has(key) ? () => check(name) : null };
  };
  const save = () => {
    refusal.hidden = true;
    const name = typed();
    const wrong = !name ? words.required(label) : nameRule.test(name) ? "" : words.nameInvalid;
    marked(box, wrong);
    if (wrong) {
      input.focus();
      return false;
    }
    return write(name);
  };
  const done = await kit.sheet(anchor, { title, body: fields, verb: words.create, command: () => command(typed()), words: cli, save, feedback: () => words.ends[kind](typed()) });
  if (done === "held") {
    kit.snack(anchor.isConnected ? anchor : doc.body, words.waits(typed()));
    unsure();
  }
  return done;
}
