// What a Reef's contract and an object of the API are read with (#3786): both come from outside, so a value is taken by its
// own keys alone, a text is a string of the contract's, and nothing is trusted to be of its type. reef-screen.js draws with it and
// reef-form.js writes with it. Pure, so node runs it.

export const TEXT_MOST = 200;
export const VALUE_MOST = 2000;
// A line a phone still shows with its buttons.
export const LINE_MOST = 160;

export const isObject = (value) => Boolean(value) && typeof value === "object" && !Array.isArray(value);
export const own = (value, key) => (isObject(value) && Object.hasOwn(value, key) ? value[key] : undefined);
export const matches = (pattern, value) => typeof value === "string" && pattern.test(value);
export const listOf = (value) => (Array.isArray(value) ? value : []);

// A text of the contract: an object of languages, en required. null when it is none.
export function textOf(value) {
  const words = isObject(value) ? Object.entries(value).filter(([, each]) => typeof each === "string" && each.trim()) : [];
  const text = Object.fromEntries(words.map(([lang, each]) => [lang, each.trim().slice(0, TEXT_MOST)]));
  return Object.hasOwn(text, "en") ? text : null;
}

export const said = (text, lang) => (Object.hasOwn(text, lang) ? text[lang] : text.en);

// What a path leads to, by own properties only: __proto__ and constructor find nothing.
export function valueAt(object, path) {
  return path.split(".").slice(1).reduce((value, key) => own(value, key), object);
}

// Up to the first stop that ends a sentence, with the quote or bracket that closes after it; the one of "e.g." ends none.
const SENTENCE = /^.*?(?:[^.].|\.[^a-z])[.!?]["')\]”’»]*(?=\s|$)/i;

// A refusal that sends no list says the API's own sentence, its first, when it is one a person can read; else ours.
export function sentenceOf(message, ours, most = LINE_MOST) {
  const line = (message || "").split("\n")[0].trim();
  const [first] = SENTENCE.exec(line) || [line];
  return first && first.length <= most && !/namespace/i.test(first) ? first : ours;
}

const HOLD = /^authorization\.[a-z0-9.-]+\/approval$/;
// Whether a Gate holds an object (ADR 0031, gates and approvals): its create is written, and nothing runs until then.
export const isHeld = (object) => Object.entries(valueAt(object, ".metadata.annotations") || {}).some(([key, value]) => HOLD.test(key) && Boolean(value));
