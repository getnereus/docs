// An opened item in three levels (#4755, nds/patterns/item-levels, the mockup docs/specs/portal-pattern/item-levels.html): what
// matters, one large sentence with the state; what the person does with it, cards; the rest, quiet, to the side on a wide screen and
// below on a narrow one. A Reef's kind declares its sentence (spec.screen, reef-screen.js draws it here); a kind that declares none
// keeps the item it had.
//
// The declaration is untrusted, as the object is: a wording is split by its {id}s once, so a value that holds an {id} is a value, and
// all of it reaches the page through textContent. The first half is pure, so node runs it (test_item_levels.mjs).
import { VALUE_MOST, listOf, own, said, textOf } from "./reef-read.js";
import { stateChip } from "./state.js";

// empty: a Ready object that nothing names yet.
const STATES = ["ready", "pending", "failed", "deleting", "empty"];
const SENTENCES_MOST = 2;
const WORDINGS_MOST = 8;
const COMMANDS_MOST = 3;
// Verbs that delete and change nothing of the object: a contract is untrusted, and its command is made to be run.
const VERBS = ["get", "list", "join"];
// The longest value the large sentence says, a Room's whole description.
const SAID_MOST = 200;
const COPIED_MS = 2000;

// What a kind declares, checked again: { sentence: { ready: [[text]], ..., under }, commands: [{ title, line, verb }] }; null for a kind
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
  const commands = listOf(own(value, "commands")).map((each) => ({ title: textOf(own(each, "title")), line: textOf(own(each, "line")), verb: own(each, "verb") }))
    .filter((each) => each.title && each.line && VERBS.includes(each.verb)).slice(0, COMMANDS_MOST);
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

// Of each sentence, the first wording that is whole: { sentences: [parts], told: the ids they say }.
export function sentenceFor(sentences, lang, valueOf) {
  const [found, told] = [[], []];
  for (const wordings of sentences) {
    for (const text of wordings) {
      const parts = phrased(text, lang, valueOf);
      if (parts) {
        found.push(whole(parts));
        told.push(...idsOf(text, lang));
        break;
      }
    }
  }
  return { sentences: found, told };
}

// What an opened item says, from its kind's levels. state: { key, word } or null; unused: nothing names it, and every list that could
// was read; helper: what the kind is, for a state with no sentence; torn: it is called Ready and not Ready at once; valueOf(id, lang): a value in words, null with none; commandOf(verb).
export function itemLevels({ sentence, commands }, { state, torn = false, unused, helper, lang, valueOf, commandOf }) {
  // What is said of it claims nothing its Nereid denies.
  const key = torn ? "pending" : state?.key ?? "ready";
  const declared = key === "ready" && unused && sentence.empty ? sentence.empty : sentence[key];
  const spoken = sentenceFor(declared || [], lang, valueOf);
  const under = sentence.under ? phrased(sentence.under, lang, valueOf) : null;
  const runs = commands.map((each) => ({ each, line: phrased(each.line, lang, valueOf, VALUE_MOST) })).filter(({ line }) => line);
  return {
    sentences: spoken.sentences.length ? spoken.sentences : [[{ text: helper, value: false }]],
    under: under ? under.map((each) => each.text).join("") : "",
    commands: runs.map(({ each, line }) => ({ title: said(each.title, lang), line, command: commandOf(each.verb) })),
    told: [...new Set(["name", ...spoken.told, ...(under ? idsOf(sentence.under, lang) : []), ...runs.flatMap(({ each }) => idsOf(each.line, lang))])],
  };
}

// ---- Drawn. h(tag, class, ...children) makes an element, a string child as its text.

const partsIn = (h, parts) => parts.map((each) => (each.value ? h("strong", "", each.text) : each.text));

// What matters: the sentence, its values in bold, then its state, since when and the quiet line, then why.
export function levelLead(doc, h, { sentences, under, state, why, message, since }) {
  const text = h("p", "nk-level-sentence", ...sentences.flatMap((parts, at) => [at ? " " : "", h("span", "", ...partsIn(h, parts))]));
  const line = h("div", "nk-level-state", state ? stateChip(doc, state.key, state.word) : null, since ? h("span", "", since) : null, under ? h("span", "", under) : null);
  const box = h("div", "nk-level-lead", text, line.childElementCount ? line : null, message ? h("p", "nk-level-why", why ? h("b", "", `${why}. `) : null, message) : null);
  box.dataset.state = state?.key || "ready";
  return box;
}

// A command to run, on one line with its Copy, which says "Copied" only for what was: a clipboard that refuses leaves it selected.
export function commandLine(doc, h, command, words) {
  const text = h("code", "", command);
  const button = h("button", "nk-level-copy", words.copy);
  button.type = "button";
  button.dataset.id = `copy ${command}`;
  button.setAttribute("aria-live", "polite");
  let timer = null;
  const say = (word) => {
    button.textContent = word;
    clearTimeout(timer);
    timer = setTimeout(() => {
      button.textContent = words.copy;
    }, COPIED_MS);
  };
  const byHand = () => {
    doc.defaultView.getSelection().selectAllChildren(text);
    say(words.selected);
  };
  button.addEventListener("click", () => {
    const board = doc.defaultView.navigator.clipboard;
    if (board) {
      board.writeText(command).then(() => say(words.copied), byHand);
    } else {
      byHand();
    }
  });
  return h("div", "nk-level-command", text, button);
}

// What is inside a command's card.
export const commandCard = (doc, h, { line, command }, words) => [h("p", "nk-level-line", ...partsIn(h, line)), commandLine(doc, h, command, words)];
