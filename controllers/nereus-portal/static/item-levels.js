// What an opened item says of itself (#4755) and the commands of its panel Commands (#4867, nds/patterns/item-tabs): a Reef's kind declares its
// sentence per state and its commands (spec.screen), reef-screen.js draws them in tabs (item-tabs.js); a kind that declares none keeps
// the item it had.
//
// The declaration is untrusted, as the object is: a wording is split by its {id}s once, so a value that holds an {id} is a value, and
// all of it reaches the page through textContent. It is pure, so node runs it (test_item_levels.mjs).
import { VALUE_MOST, listOf, matches, own, said, textOf } from "./reef-read.js";

// empty: a Ready object that nothing names yet.
const STATES = ["ready", "pending", "failed", "deleting", "empty"];
const SENTENCES_MOST = 2;
const WORDINGS_MOST = 8;
const COMMANDS_MOST = 3;
// Verbs that delete and change nothing of the object: a contract is untrusted, and its command is made to be run.
const VERBS = ["get", "list", "join", "follow"];
const KIND = /^[a-z][a-z0-9-]{0,62}$/;
const OPTIONS_MOST = 6;
// The options each verb may show, and whether one takes a value: a closed list, as reef_screen.py's OPTIONS, since a person pastes what is
// shown. A declaration already stored is not trusted either.
const OPTIONS = { get: { output: true }, list: { output: true }, join: {}, follow: { since: true, once: false, reads: false } };
// A value is typed as it is: nothing the shell reads.
const WORD = /^[A-Za-z0-9]([A-Za-z0-9._-]{0,58}[A-Za-z0-9])?$/;
// What breaks a line, or is no character a person sees: a title and a comment have none.
const BROKEN = /[\x00-\x1f\x7f-\x9f\u2028\u2029]/;
// The longest value the large sentence says, a Room's whole description.
const SAID_MOST = 200;

// A command's options, [[name, value or ""]]; null when one cannot be read, and the command is then left out whole.
// Null when one of them is not the verb's: the command goes whole, since without an option it is another command.
function optionsOf(value, verb) {
  if (value !== undefined && !Array.isArray(value)) {
    return null;
  }
  const known = own(OPTIONS, verb) ?? {};
  const options = listOf(value).map((each) => [own(each, "name"), own(each, "value") ?? ""]);
  const holds = ([name, word]) => typeof name === "string" && Object.hasOwn(known, name) && (known[name] ? matches(WORD, word) : word === "");
  return options.length <= OPTIONS_MOST && options.every(holds) ? options : null;
}

// A text whose every language is one line; null for any other.
function lineOf(value) {
  const text = textOf(value);
  return text && !Object.values(text).some((each) => BROKEN.test(each)) ? text : null;
}

// What a kind declares, checked again: { sentence: { ready: [[text]], ..., under }, commands: [{ title, line, verb, kind, comment, options }] }; null for a kind
// with no sentence of a Ready object that can be read.
export function levelsOf(value) {
  const declared = own(value, "sentence");
  const sentence = {};
  for (const state of STATES) {
    const sentences = listOf(own(declared, state)).slice(0, SENTENCES_MOST).map((each) => listOf(each).slice(0, WORDINGS_MOST).map(textOf).filter(Boolean)).filter((each) => each.length);
    if (sentences.length) {
      sentence[state] = sentences;
    }
  }
  if (!sentence.ready) {
    return null;
  }
  const under = textOf(own(declared, "under"));
  const commands = listOf(own(value, "commands")).map((each) => ({ title: lineOf(own(each, "title")), line: textOf(own(each, "line")), verb: own(each, "verb"), kind: own(each, "kind") ?? "", comment: own(each, "comment") === undefined ? "" : lineOf(own(each, "comment")), options: optionsOf(own(each, "options"), own(each, "verb")) }))
    .filter((each) => each.title && each.line && each.options && each.comment !== null && VERBS.includes(each.verb) && (each.kind === "" || (each.verb === "list" && matches(KIND, each.kind)))).slice(0, COMMANDS_MOST);
  return { sentence: under ? { ...sentence, under } : sentence, commands };
}

// A text in parts, [{ text, value }], value for what the object says; null when one of its {id}s has no value, or one longer than most.
// Its values are asked in the language the text itself is in, English for one whose words are not in the person's.
export function phrased(text, lang, valueOf, most = SAID_MOST) {
  const spoken = Object.hasOwn(text, lang) || !said(text, lang).replace(/\{[a-z0-9-]+\}/g, "").trim() ? lang : "en";
  const valueIn = (id) => {
    const value = valueOf(id, spoken);
    return value !== null && value.length <= most ? value : null;
  };
  const parts = said(text, lang).split(/\{([a-z][a-z0-9-]*)\}/).map((each, at) => (at % 2 ? { text: valueIn(each), value: true } : { text: each, value: false }));
  return parts.some((each) => each.text === null) ? null : parts.filter((each) => each.text);
}

const idsOf = (text, lang) => [...said(text, lang).matchAll(/\{([a-z][a-z0-9-]*)\}/g)].map(([, id]) => id);

// A sentence that is one value alone, as a Room's description, is plain, with nothing around it to stand out from, and ends as a sentence does.
function whole(parts) {
  const [only, ...rest] = parts;
  return rest.length || !only?.value ? parts : [{ text: /[.!?\u2026]$/.test(only.text) ? only.text : `${only.text}.`, value: false }];
}

// Of each sentence, the first wording that is whole: { sentences: [parts], alone: the ids that are a sentence
// by themselves, which the item need not say twice }.
export function sentenceFor(sentences, lang, valueOf) {
  const [found, alone] = [[], []];
  for (const wordings of sentences) {
    for (const text of wordings) {
      const parts = phrased(text, lang, valueOf);
      if (parts) {
        found.push(whole(parts));
        if (parts.length === 1 && parts[0].value) {
          alone.push(...idsOf(text, lang));
        }
        break;
      }
    }
  }
  return { sentences: found, alone };
}

// What an opened item says, from its kind's levels. state: { key, word } or null; unused: nothing names it, and every list that could
// was read; helper: what the kind is, for a state with no sentence; torn: it is called Ready and not Ready at once; valueOf(id, lang): a value in words, null with none; commandOf(verb, kind): the command of this object, or of the list of another kind; null for one the screen does not have.
export function itemLevels({ sentence, commands }, { state, torn = false, unused, helper, lang, valueOf, commandOf }) {
  // What is said of it claims nothing its Nereid denies.
  const key = torn ? "pending" : state?.key ?? "ready";
  const declared = key === "ready" && unused && sentence.empty ? sentence.empty : sentence[key];
  const spoken = sentenceFor(declared || [], lang, valueOf);
  // What it is, whatever its state: what a Ready one says.
  const what = sentenceFor((unused && sentence.empty) || sentence.ready, lang, valueOf);
  const under = sentence.under ? phrased(sentence.under, lang, valueOf) : null;
  const runs = commands.map((each) => ({ each, line: phrased(each.line, lang, valueOf, VALUE_MOST) })).map((run) => ({ ...run, command: run.line && commandOf(run.each.verb, run.each.kind) })).filter(({ command }) => command);
  return {
    sentences: spoken.sentences.length ? spoken.sentences : [[{ text: helper, value: false }]],
    under: under ? under.map((each) => each.text).join("") : "",
    commands: runs.map(({ each, line, command }) => ({ title: said(each.title, lang), line, comment: each.comment ? said(each.comment, lang) : "", command: [command, ...each.options.map(([name, word]) => `--${name}${word && ` ${word}`}`)].join(" ") })),
    what: what.sentences.length ? what.sentences : [[{ text: helper, value: false }]],
    alone: what.alone,
  };
}
