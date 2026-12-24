// An object as YAML, as PyYAML (the CLI's writer) prints it (#3399): the Environments' Show YAML wrote it first, and the
// screens of the Reefs (#3786, reef-screen.js) are its second use. Pure functions, so node runs them.

const PLAIN = /^[A-Za-z0-9][A-Za-z0-9._/-]*$/;
const WORDS = /^(y|yes|n|no|true|false|on|off|null|~)$/i;
// What YAML 1.1 reads as a number or a date: ints, floats, octal, hex, binary, underscores, base 60 and timestamps.
const NUMBERS = /^[-+]?(0[xX][0-9a-fA-F_]+|0[bB][01_]+|[0-9][0-9_]*(\.[0-9_]*)?([eE][-+]?[0-9]+)?|[0-9][0-9_]*(:[0-5]?[0-9])+(\.[0-9_]*)?)$|^[0-9]{4}-[0-9]{1,2}-[0-9]{1,2}/;
export const scalar = (value) => (typeof value === "string" && (!PLAIN.test(value) || WORDS.test(value) || NUMBERS.test(value)) ? JSON.stringify(value) : String(value));

const KEY_FIRST = ["kind", "id", "name"];

// A mapping's lines: an array is a sequence whose dashes sit at its key's indent, an empty one is [] and an empty mapping
// {}; kind, id and name come first in a mapping, the rest as given.
export function yamlLines(value, indent, order = KEY_FIRST) {
  const place = (key) => (order.includes(key) ? order.indexOf(key) : order.length);
  return Object.entries(value).sort(([one], [other]) => place(one) - place(other)).flatMap(([name, each]) => {
    const key = scalar(name);
    if (Array.isArray(each)) {
      return each.length ? [`${indent}${key}:`, ...yamlItems(each, indent)] : [`${indent}${key}: []`];
    }
    if (each && typeof each === "object") {
      return Object.keys(each).length ? [`${indent}${key}:`, ...yamlLines(each, `${indent}  `)] : [`${indent}${key}: {}`];
    }
    return [`${indent}${key}: ${scalar(each)}`];
  });
}

function yamlItems(list, indent) {
  return list.flatMap((each) => {
    if (each && typeof each === "object" && !Array.isArray(each) && Object.keys(each).length) {
      const [first, ...rest] = yamlLines(each, `${indent}  `);
      return [`${indent}- ${first.slice(indent.length + 2)}`, ...rest];
    }
    if (Array.isArray(each) && each.length) {
      const [first, ...rest] = yamlItems(each, `${indent}  `);
      return [`${indent}- ${first.slice(indent.length + 2)}`, ...rest];
    }
    return [`${indent}- ${each && typeof each === "object" ? (Array.isArray(each) ? "[]" : "{}") : scalar(each)}`];
  });
}
