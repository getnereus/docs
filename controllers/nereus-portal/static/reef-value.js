// New secret and New value (#3743), one piece a Reef's contract names (ADR 0022): `value`, the plus of a list of Secrets and a button of an
// opened one. Only the CLI encrypts a value, on the person's machine, so each opens the command that does it, in the dialog of a New screen
// (form-dialog.js) as tall as what it holds. There is no field for a value, and nothing is sent: what is copied is the command as shown.
// A name and a key come from the API, untrusted: each is one word of the command, and reaches the page through textContent.
import { commandBody } from "./actions.js";
import { formDialog } from "./form-dialog.js";
import { flag } from "./reef-form.js";
import { listOf, valueAt } from "./reef-read.js";
import { proposals, secretName } from "./reef-secrets.js";
import { shellWord } from "./teams.js";

const TEXTS = {
  en: {
    newSecret: "New secret", newValue: "New value", secretTitle: ["New ", "Secret"], valueTitle: ["New ", "Value"],
    inVault: (vault) => `in vault ${vault}`, ofSecret: (name) => `of ${name}`, runs: "Run it on your machine: the value is encrypted there, and the portal never sees it.",
    fill: "<name> is the secret's name, and <KEY> is the variable that holds its value: export it (export NAME), or the command does not see it. Repeat --from-env for each key.",
    every: "Put each new value in its variable and export it (export NAME), or the command does not see it. Every key is written again, so none may be left out.",
    leaves: (file) => `It leaves ${file} in the folder where you run it, with the value encrypted.`,
    copy: "Copy", copied: "Copied", selected: "Selected: copy it by hand", close: "Close",
  },
  "pt-BR": {
    newSecret: "Novo secret", newValue: "Novo valor", secretTitle: ["Novo ", "secret"], valueTitle: ["Novo ", "valor"],
    inVault: (vault) => `no vault ${vault}`, ofSecret: (name) => `de ${name}`, runs: "Rode na sua máquina: o valor é criptografado ali, e o portal nunca o vê.",
    fill: "<name> é o nome do secret, e <KEY> é a variável que guarda o valor: exporte-a (export NOME), ou o comando não a vê. Repita --from-env para cada chave.",
    every: "Coloque cada valor novo na sua variável e exporte-a (export NOME), ou o comando não a vê. Todas as chaves são escritas de novo, então nenhuma pode faltar.",
    leaves: (file) => `Ele deixa ${file} na pasta onde você o roda, com o valor criptografado.`,
    copy: "Copiar", copied: "Copiado", selected: "Selecionado: copie à mão", close: "Fechar",
  },
};
const textsOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

// ---- The commands, pure, so node runs them (test_reef_value.mjs).

// The vault the CLI takes when none is given, written so the person sees where to change it.
const VAULT = "default";
export const NEW_SECRET = `nereus secrets create <name> --vault ${VAULT} --from-env <KEY>`;

// The keys the secret asks for, never those its Nereid stored (status.keys), which may lag: an apply replaces the secret whole, and would lose one.
const askedKeys = (object) => listOf(valueAt(object, ".spec.keys")).filter((each) => typeof each === "string" && each).sort();

// The file New value leaves, named so that it is nobody's: the shell empties it before the CLI starts. `apply` reads no standard input.
const fileOf = (object) => `${secretName(object).replace("/", ".")}.secret.yaml`;

// `create` refuses a secret that exists, and says to write it as a file, then apply the file: this is that, in one line. An apply replaces the
// secret whole, so every key is in it. A key that is no variable's name takes one named after the secret, as a Binding's variable is proposed.
export function newValueOf(object) {
  const [vault, name] = secretName(object).split("/");
  const keys = askedKeys(object);
  const variables = proposals(name, keys);
  const given = keys.map((key) => flag("from-env", variables.get(key) === key ? key : `${key}=${variables.get(key)}`));
  const file = shellWord(fileOf(object));
  return [`nereus secrets create ${shellWord(name)}`, flag("vault", vault), ...(given.length ? given : ["--from-env <KEY>"]), `--dry-run --output yaml > ${file} && nereus secrets apply --from-file ${file}`].join(" ");
}

// ---- The dialog.

async function make(anchor, { doc, lang }, { object }) {
  const words = textsOf(lang);
  const { body, foot } = commandBody(doc, object ? newValueOf(object) : NEW_SECRET, { ...words, lines: [words.runs, ...(object ? [words.every, words.leaves(fileOf(object))] : [words.fill])] });
  await formDialog(anchor, {
    title: object ? words.valueTitle : words.secretTitle, scope: object ? words.ofSecret(secretName(object)) : words.inVault(VAULT), size: "fit", body, ...foot,
  });
  // Nothing was made here, so there is nothing to follow.
  return null;
}

export const value = {
  id: "value",
  icon: "code",
  verb: "create",
  makes: true,
  // A Secret has no owner: the API asks for the right on the instance, wherever the bar is.
  owned: false,
  fresh: (lang) => textsOf(lang).newSecret,
  label: (lang) => textsOf(lang).newValue,
  read: () => null,
  offered: (object) => Boolean(secretName(object)),
  questions: () => [{ verb: "apply", reef: "secrets", kinds: "secrets" }],
  make,
};
