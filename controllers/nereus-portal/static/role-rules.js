// What a role allows, who has it and where, in words a person reads (#3418, ADR 0027): the pure part of the Roles screen
// (roles.js), which its forms and the Access tab of the Teams share. A rule is said in a sentence with the exact rule beside it;
// one that has no words here is the exact rule itself, never a sentence that says less or more than it. Every text through
// textContent.

import { nodeRights } from "./project-delete.js";
import { canIRequest, refId } from "./organizations.js";
import { ADMINISTRATOR, HELD, TECH_LEAD } from "./teams.js";

export { ADMINISTRATOR, HELD, TECH_LEAD };
export const REEF = "authorization";
export const ROLES = "/v1/authorization/roles";
export const BINDINGS = "/v1/authorization/bindings";
export const KINDS = "/v1/core/kinds";
export const NAME = /^[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
// The mark of the role the API never changes nor deletes; a role's name never makes it one.
export const BUILT_IN = "authorization.getnereus.dev/built-in";
// On a Binding at an Environment: the uid of the one it was written for (#3867).
const ENVIRONMENT_UID = "environment.getnereus.dev/environment-uid";
// The roles the platform makes for the whole installation and lets a person edit (ADR 0040, #3300).
const SHIPPED = ["developer", "team-lead", "environment-deployer"];
// The verbs in the order a sentence says them, as the Role's CRD takes them.
export const VERBS = ["list", "get", "create", "apply", "delete", "deploy", "render", "logs", "connect", "publish", "can-i", "drive", "assist", "request", "report"];

const TEXTS = {
  en: {
    and: "and",
    verbs: {
      see: "see", list: "list", get: "open", create: "create", apply: "change", delete: "delete", deploy: "deploy", deployInto: "deploy into", render: "render",
      logs: "read the logs of", connect: "connect to", publish: "publish", "can-i": "ask what others may do with", drive: "present", assist: "assist",
      request: "ask to create", report: "report the usage of",
    },
    kinds: { organizations: "Organizations", projects: "Projects", teams: "Teams", members: "Members", invitations: "Invitations", roles: "Roles" },
    everywhere: "everything, in every Reef",
    wholeReef: (reef) => `everything of the Reef ${reef}`,
    rule: (verbs, things) => `${verbs} ${things}.`,
    allVerbs: (things) => `Do everything with ${things}.`,
    allButConnect: (things) => `Do everything with ${things}, but not connect to them.`,
    allOfReef: (reef) => `Do everything in the Reef ${reef}.`,
    everything: "Do everything, in every Reef, also those installed later.",
    everythingButConnect: "Do everything, in every Reef, but not connect to an Environment.",
    who: { team: (team) => `Every member of ${team}`, position: (position, team) => `Whoever is ${position} in ${team}`, user: (user) => user, machine: (machine) => `Machine ${machine}` },
    positionOf: (position, team) => `${position} of ${team}`,
    nodeKinds: { organization: "Organization", project: "Project", environment: "Environment" },
    whole: "The whole installation",
    placeLine: (kind, name, raw) => (raw === "environment" ? `Only Environment ${name}` : `${kind} ${name} and everything under it`),
    at: (kind, name, raw) => (raw ? `in ${kind} ${name}` : "in the whole installation"),
    below: (at, raw) => (raw ? `${at} and under it` : at),
    inPlace: (kind, name, raw) => (!raw ? "in the whole installation" : raw === "environment" ? `only in Environment ${name}` : `in ${kind} ${name} and everything under it`),
  },
  "pt-BR": {
    and: "e",
    verbs: {
      see: "ver", list: "listar", get: "abrir", create: "criar", apply: "alterar", delete: "apagar", deploy: "fazer deploy de", deployInto: "fazer deploy em", render: "renderizar",
      logs: "ler os logs de", connect: "conectar a", publish: "publicar", "can-i": "perguntar o que outros podem com", drive: "apresentar", assist: "auxiliar",
      request: "pedir para criar", report: "enviar o uso de",
    },
    kinds: { organizations: "Organizações", projects: "Projetos", teams: "Times", members: "Membros", invitations: "Convites", roles: "Papéis" },
    everywhere: "tudo, em todos os Reefs",
    wholeReef: (reef) => `tudo do Reef ${reef}`,
    rule: (verbs, things) => `${verbs} ${things}.`,
    allVerbs: (things) => `Fazer tudo com ${things}.`,
    allButConnect: (things) => `Fazer tudo com ${things}, menos conectar a eles.`,
    allOfReef: (reef) => `Fazer tudo no Reef ${reef}.`,
    everything: "Fazer tudo, em todos os Reefs, também nos instalados depois.",
    everythingButConnect: "Fazer tudo, em todos os Reefs, menos conectar a um Environment.",
    who: { team: (team) => `Todo membro de ${team}`, position: (position, team) => `Quem for ${position} em ${team}`, user: (user) => user, machine: (machine) => `Máquina ${machine}` },
    positionOf: (position, team) => `${position} de ${team}`,
    nodeKinds: { organization: "Organização", project: "Projeto", environment: "Environment" },
    whole: "A instalação inteira",
    placeLine: (kind, name, raw) => (raw === "environment" ? `Só o Environment ${name}` : `${kind} ${name} e tudo abaixo ${raw === "organization" ? "dela" : "dele"}`),
    at: (kind, name, raw) => (raw ? `${raw === "organization" ? "na" : "no"} ${kind} ${name}` : "na instalação inteira"),
    below: (at, raw) => (raw ? `${at} e abaixo` : at),
    inPlace: (kind, name, raw) => (!raw ? "na instalação inteira" : raw === "environment" ? `só no Environment ${name}` : `${raw === "organization" ? "na" : "no"} ${kind} ${name} e em tudo abaixo ${raw === "organization" ? "dela" : "dele"}`),
  },
};

export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);
export const cap = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const joined = (parts, and) => (parts.length < 2 ? parts.join("") : `${parts.slice(0, -1).join(", ")} ${and} ${parts[parts.length - 1]}`);

// ---- The objects, as the screen reads them.
const idOf = (item) => String((item && item.metadata && item.metadata.name) || "");
const listOf = (value) => (Array.isArray(value) ? value.filter((each) => typeof each === "string") : []);
const byText = (a, b) => a.localeCompare(b, "en");
const annotations = (item) => (item.metadata && item.metadata.annotations) || {};

// An owner with its kind as the objects write it (Project) and its id; null, the whole installation.
export function ownerOf(ref) {
  const id = refId(ref);
  return id ? { kind: cap(String(ref.kind || "").toLowerCase()), id } : null;
}

// Each role by name: spec as it is stored, locked (the API never changes it), platform (the platform made it), held (a Gate holds it).
// Which object of the name it is: one deleted and made again is another.
export const madeOf = (item) => String((item && item.metadata && (item.metadata.uid || item.metadata.creationTimestamp)) || "");

export function rolesOf(items) {
  return (Array.isArray(items) ? items : []).filter(idOf).map((item) => {
    const spec = item.spec || {};
    const name = idOf(item);
    const owner = ownerOf(spec.owner);
    const locked = annotations(item)[BUILT_IN] === "true";
    return {
      name, spec, made: madeOf(item), owner, locked, platform: locked || (SHIPPED.includes(name) && !owner), held: Boolean(annotations(item)[HELD]),
      rules: (Array.isArray(spec.rules) ? spec.rules : []).map((rule) => ({ reef: String((rule && rule.reef) || ""), kinds: listOf(rule && rule.kinds), verbs: listOf(rule && rule.verbs) })),
    };
  }).sort((a, b) => byText(a.name, b.name));
}

export function bindingsOf(items) {
  return (Array.isArray(items) ? items : []).filter(idOf).map((item) => {
    const { role, owner, team, position, user, machine } = item.spec || {};
    return {
      name: idOf(item), made: madeOf(item), role: String(role || ""), owner: ownerOf(owner), team: String(team || ""), position: String(position || ""), user: String(user || ""), machine: String(machine || ""),
      held: Boolean(annotations(item)[HELD]), uid: String(annotations(item)[ENVIRONMENT_UID] || ""),
    };
  }).sort((a, b) => byText(a.name, b.name));
}

// ---- A rule.
export const exact = (rule) => `${rule.reef}:${rule.kinds.join(",")}:${rule.verbs.join(",")}`;
export const everything = (rule) => rule.reef === "*" && rule.kinds.includes("*") && rule.verbs.includes("*");
export const kindName = (plural, lang) => {
  const { kinds } = textOf(lang);
  return Object.hasOwn(kinds, plural) ? kinds[plural] : cap(plural);
};

// Whether "*" leaves connect out here: only a rule that names it gives it (#3440).
const environments = (rule) => (rule.reef === "environment" || rule.reef === "*") && (rule.kinds.includes("*") || rule.kinds.includes("environments"));
const misses = (rule) => rule.verbs.includes("*") && !rule.verbs.includes("connect") && environments(rule);
// How far a role reaches, all its rules together: "all", "allButConnect", or "" when it does not give everything.
export const reachOf = (rules) => (!rules.some(everything) ? "" : rules.some((rule) => rule.verbs.includes("connect") && environments(rule)) ? "all" : "allButConnect");

// The rule in a sentence, or the rule itself when no sentence says it whole.
export function ruleWords(rule, lang) {
  const words = textOf(lang);
  const everyKind = rule.kinds.includes("*");
  const anyVerb = rule.verbs.includes("*");
  if (everything(rule)) {
    return misses(rule) ? words.everythingButConnect : words.everything;
  }
  if (!rule.reef || !rule.kinds.length || !rule.verbs.length || (rule.reef === "*" && !everyKind) || rule.verbs.some((verb) => verb !== "*" && !VERBS.includes(verb))) {
    return exact(rule);
  }
  const kinds = joined(rule.kinds.map((kind) => kindName(kind, lang)), words.and);
  if (anyVerb) {
    return misses(rule) ? words.allButConnect(everyKind ? words.wholeReef(rule.reef) : kinds) : everyKind ? words.allOfReef(rule.reef) : words.allVerbs(kinds);
  }
  const things = rule.reef === "*" ? words.everywhere : everyKind ? words.wholeReef(rule.reef) : kinds;
  const sees = rule.verbs.includes("list") && rule.verbs.includes("get");
  const into = !everyKind && rule.kinds.every((kind) => kind === "environments");
  const verbs = [
    ...(sees ? [words.verbs.see] : []),
    ...VERBS.filter((verb) => rule.verbs.includes(verb) && !(sees && (verb === "list" || verb === "get"))).map((verb) => words.verbs[verb === "deploy" && into ? "deployInto" : verb]),
  ];
  return words.rule(cap(joined(verbs, words.and)), things);
}

// A rule's row: its sentence, with the exact rule beside it once the two differ. added: the word on a rule not saved yet;
// remove: { label, run }.
export function ruleRow(doc, icon, rule, lang, { added = "", remove = null } = {}) {
  const make = (tag, className, text = null) => {
    const node = doc.createElement(tag);
    node.className = className;
    if (text !== null) {
      node.textContent = text;
    }
    return node;
  };
  const text = exact(rule);
  const words = ruleWords(rule, lang);
  const row = make("li", "role-rule");
  row.dataset.rule = text;
  const said = make("span", "role-rule-words");
  if (words !== text) {
    said.append(make("span", "", words));
    row.append(said);
  }
  if (everything(rule)) {
    row.dataset.tone = "warning";
    said.prepend(icon("attention"));
  }
  row.append(make("code", "role-rule-exact", text));
  if (added) {
    (words !== text ? said : row).append(make("span", "role-rule-new", added));
  }
  if (remove) {
    row.toggleAttribute("data-edit", true);
    const button = make("button", "nk-icon-action");
    button.type = "button";
    button.setAttribute("aria-label", remove.label(words));
    button.title = button.getAttribute("aria-label");
    button.append(icon("close"));
    button.addEventListener("click", remove.run);
    row.append(button);
  }
  return row;
}

// ---- Where: the nodes the person reads, and how a sentence says one.
const keyOf = (ref) => (ref ? `${ref.kind.toLowerCase()}/${ref.id}` : "");
export const sameNode = (a, b) => keyOf(a) === keyOf(b);

// { all, pathOf(owner), line(owner), name(owner), known(owner) }: every Organization and Project by its path; pathOf, from the
// top down to the owner itself; name, the node's own, or its path when another of its kind has the same. One nobody listed is
// known by its id.
export function placesOf(organizations, projects) {
  const nodes = new Map();
  const add = (kind, items, up) => {
    for (const item of Array.isArray(items) ? items : []) {
      if (idOf(item)) {
        const ref = { kind, id: idOf(item) };
        nodes.set(keyOf(ref), { ...ref, name: String((item.spec && item.spec.name) || ref.id), up: up(item) });
      }
    }
  };
  add("Organization", organizations, () => null);
  add("Project", projects, (item) => ownerOf(item.spec && item.spec.parent));
  const pathOf = (owner) => {
    const path = [];
    for (let ref = owner; ref && !path.some((each) => sameNode(each, ref)); ref = (nodes.get(keyOf(ref)) || {}).up || null) {
      path.unshift({ kind: ref.kind, id: ref.id });
    }
    return path;
  };
  const plain = (ref) => (nodes.get(keyOf(ref)) || { name: ref.id }).name;
  const seen = new Map();
  for (const { kind, name } of nodes.values()) {
    seen.set(`${kind}/${name}`, (seen.get(`${kind}/${name}`) || 0) + 1);
  }
  const line = (owner) => pathOf(owner).map(plain).join(" › ");
  const known = (owner) => nodes.has(keyOf(owner));
  return {
    pathOf, line, known,
    name: (owner) => (known(owner) && seen.get(`${owner.kind}/${plain(owner)}`) > 1 ? line(owner) : plain(owner)),
    all: [...nodes.values()].map(({ kind, id }) => ({ kind, id })).sort((a, b) => byText(line(a), line(b))),
  };
}

// The words of a place, each a part of a sentence: title, line, at, below and inPlace.
export function placeWords(places, owner, lang) {
  const words = textOf(lang);
  const raw = owner ? owner.kind.toLowerCase() : "";
  const kind = Object.hasOwn(words.nodeKinds, raw) ? words.nodeKinds[raw] : owner ? owner.kind : "";
  const name = owner ? places.name(owner) : "";
  const at = words.at(kind, name, raw);
  return { title: raw ? `${kind} ${name}` : words.whole, line: raw ? words.placeLine(kind, name, raw) : words.whole, at, below: words.below(at, raw), inPlace: words.inPlace(kind, name, raw) };
}

// Who a Binding gives its role to: said, a whole sentence's subject, and named, in a title. teamName(id): the team's name, or its id.
export function whoOf(binding, teamName, lang) {
  const words = textOf(lang);
  if (binding.user || binding.machine) {
    return { kind: binding.user ? "user" : "machine", said: binding.user ? words.who.user(binding.user) : words.who.machine(binding.machine), named: binding.user || words.who.machine(binding.machine) };
  }
  const team = teamName(binding.team);
  return binding.position ? { kind: "position", said: words.who.position(binding.position, team), named: words.positionOf(binding.position, team) } : { kind: "team", said: words.who.team(team), named: team };
}

// Where can-i is asked about a Binding, as the API asks its delete: at its owner, an Environment by its name and the uid the Binding
// was written for; at the installation (null) when nothing says which Environment it was.
export const rightNode = ({ owner, uid }) => (!owner || owner.kind !== "Environment" ? owner : uid ? { kind: owner.kind, id: `${owner.id}.${uid}` } : null);

// ---- What the person may do, asked of can-i at the whole installation first and then down to the node: a yes above holds below.
export const question = (verb, kinds, owner = null) => ({ verb, reef: REEF, kinds, ...(owner ? { owner: { kind: owner.kind.toLowerCase(), id: owner.id } } : {}) });

// may(verb, kinds, owner), false until can-i said yes, or, of a create, that a Gate would hold it for the person (ADR 0031): that one
// is asked for by the same form. ask(request) resolves the API's answer, token() the person's; gen() names
// the load, known() is called once new answers are in; pathOf(owner) as placesOf's.
export function rightsOf({ ask, token, gen, me, pathOf, known, asking }) {
  const kept = new Map();
  const waiting = new Set();
  const top = { kind: "", id: "" };
  const of = (verb, kinds) => {
    const key = `${verb} ${kinds}`;
    if (!kept.has(key)) {
      kept.set(key, nodeRights({
        ask: async (sent) => {
          const found = await ask(canIRequest(sent, token()));
          return verb === "create" && found.ok && found.body && found.body.ask ? { ...found, body: { ...found.body, allowed: true } } : found;
        },
        gen, me, known, scope: () => "",
        question: (node) => question(verb, kinds, node.id ? node : null),
        asking: (pending) => {
          waiting[pending ? "add" : "delete"](key);
          asking(waiting.size > 0);
        },
      }));
    }
    return kept.get(key);
  };
  return {
    may: (verb, kinds, owner = null) => of(verb, kinds).may([top, ...(owner ? pathOf(owner) : [])]),
    refresh: () => kept.forEach((each) => each.refresh()),
  };
}
