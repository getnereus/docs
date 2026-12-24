// The sheet that asks a NAME (#3434), shared by the Organizations' New Project and New organization (organizations.js) and
// the Projects screen's New Project and New sub-project (projects.js): one field in the kit's sheet (actions.js sheet()),
// checked as the CLI checks a NAME, and the command behind Show CLI command. With send, the write runs while the sheet is
// open, its Create busy (NDS AF1): a refusal stays in the sheet, under the Name when it is taken, else over the field.
// Every text through textContent.

import { messageOf, nameRule } from "./onboard.js";

const TEXTS = {
  en: {
    create: "Create",
    projectIn: (organization) => `New Project in ${organization}`,
    subProjectIn: (project) => `New sub-project in ${project}`,
    projectName: "Project name",
    nameHint: "Lowercase letters, digits and '-', starting with a letter. Its team takes the same name.",
    nameInvalid: "A name takes lowercase letters, digits and '-', starting with a letter, at most 63.",
    required: (label) => `${label} is required.`,
    projectMade: (name, organization) => `Project ${name} created in ${organization}`,
    subProjectMade: (name, project) => `Sub-project ${name} created in ${project}`,
    unreachable: "The API could not be reached: check the connection and try again.",
    late: "The API did not answer in time: try again.",
  },
  "pt-BR": {
    create: "Criar",
    projectIn: (organization) => `Novo Projeto em ${organization}`,
    subProjectIn: (project) => `Novo subprojeto em ${project}`,
    projectName: "Nome do Projeto",
    nameHint: "Letras minúsculas, dígitos e '-', começando por uma letra. O time dele leva o mesmo nome.",
    nameInvalid: "Um nome leva letras minúsculas, dígitos e '-', começando por uma letra, até 63.",
    required: (label) => `${label} é obrigatório.`,
    projectMade: (name, organization) => `Projeto ${name} criado em ${organization}`,
    subProjectMade: (name, project) => `Subprojeto ${name} criado em ${project}`,
    unreachable: "Não foi possível falar com a API: confira a conexão e tente de novo.",
    late: "A API não respondeu a tempo: tente de novo.",
  },
};

export function textOf(lang) {
  return Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en;
}

// A field's error under it, as the kit marks one (actions.js checked()); "" clears it.
export function marked(box, message) {
  const input = box.querySelector(".nk-field-input");
  const error = box.querySelector(".nk-field-error");
  box.toggleAttribute("data-invalid", Boolean(message));
  input.setAttribute("aria-invalid", String(Boolean(message)));
  error.textContent = message;
  error.hidden = !message;
}

// deps: { doc, kit (actions.js), lang }. title, label and help: the sheet's words; cli: the command's (COMMAND_WORDS's);
// command(name): the CLI's command for what is typed. send(name), when given, resolves the API's answer (onboard.js
// asked). Resolves the name typed once saved, null when closed.
export async function nameSheet(anchor, { doc, kit, lang }, { title, label, help, cli, command, send = null }) {
  const words = textOf(lang);
  const fields = doc.createElement("div");
  fields.className = "org-fields";
  const refusal = doc.createElement("p");
  refusal.className = "nk-notice";
  refusal.dataset.tone = "error";
  refusal.setAttribute("role", "alert");
  refusal.hidden = true;
  const box = kit.field(doc, { name: "name", label, help, required: true });
  const input = box.querySelector("input");
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("autocapitalize", "none");
  input.maxLength = 63;
  input.addEventListener("input", () => marked(box, ""));
  fields.append(refusal, box);
  const typed = () => input.value.trim();
  const write = async (name) => {
    const answer = await send(name);
    if (answer.ok) {
      return true;
    }
    const said = messageOf(answer, words);
    if (answer.code === "AlreadyExists") {
      marked(box, said);
    } else {
      refusal.textContent = said;
      refusal.hidden = false;
    }
    return false;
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
    return send ? write(name) : true;
  };
  const saved = await kit.sheet(anchor, { title, body: fields, verb: words.create, command: () => command(typed()), words: cli, save });
  return saved ? typed() : null;
}
