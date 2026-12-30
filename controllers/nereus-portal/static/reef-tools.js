// The card that turns the MCP tools on and off (#4705), the piece `tools` of the Installation's contract (ADR 0022: a contract names a
// piece of the portal's kit and never brings one). A row is a rule of spec.mcp.tools: one tool, or every tool of a Reef (`<reef>_*`).
//
// The API decides everything (api/mcp_routes.py): what a rule changes is what its dry run answers, and nothing here works out which
// tool is on. One rule goes in one PUT /v1/tools/{name}. GET /v1/tools leaves out the tools the person may not call and says how many
// (hidden), so a count is whole only with none; a tool the API does not say of is taken as one that writes. Lists and answers are
// untrusted: every value reaches the page through textContent.
//
// The first half is pure, so node runs it (test_reef_tools.mjs).
import { putBy } from "./actions.js";
import { ACT_FOR, CHECK_FOR, asked, sure } from "./onboard.js";
import { boxes, formWords, noticeIn, redOf } from "./reef-form.js";
import { isObject, listOf, matches, own, valueAt } from "./reef-read.js";
import { shellWord } from "./teams.js";

const count = (n, one, more) => `${n} ${n === 1 ? one : more}`;
const TEXTS = {
  en: {
    title: "MCP tools", without: "With no rule, a tool that only reads is on, and one that writes is off.", add: "Choose another tool", on: "On", off: "Off",
    writes: "It writes", reads: "It only reads", unsaid: "It may write", none: "No tool of this name is installed now", noneSeen: "You may call no tool of this name", reading: "Reading…", unread: "What it reaches could not be read",
    every: (reef) => `Every tool of ${reef}`, starts: (start) => `Every tool that starts with ${start}`, figure: (on, all) => `${on} of ${all} on`, figureSeen: (on, all) => `${on} on, of the ${all} you may call`,
    now: (on) => (on ? "On now" : "Off now"), whole: (n) => `${count(n, "tool", "tools")}, and the ones it brings later`, wholeSeen: (n) => `${count(n, "tool", "tools")} you may call, and every other it has or brings`,
    ask: (rule, on) => `Turn ${on ? "on" : "off"} ${rule}?`, verb: (on) => (on ? "Turn on" : "Turn off"), cancel: "Cancel", save: "Save",
    move: (n, on) => `${count(n, "tool turns", "tools turn")} ${on ? "on" : "off"}: `, reaches: (n) => `The rule reaches ${count(n, "tool", "tools")}: `, it: (one) => (one ? "it" : "them"),
    change: (what) => `A model may then change the platform with ${what}.`, look: (what) => `A model can then read with ${what}: ${what === "it" ? "it changes" : "they change"} nothing.`,
    acts: "It acts as the person who connected it, with that person's rights.", sees: (one) => `A model connected now sees ${one ? "it" : "them"} when it connects again.`,
    lost: (one) => `No model can use ${one ? "it" : "them"} any more.`, refusedNext: "A model connected now is refused at its next call.",
    untold: (n, also, on) => `The rule ${also ? "also " : ""}reaches ${count(n, "tool", "tools")} you may not call${on ? `: a model may then change the platform with ${n === 1 ? "it" : "them"}` : ""}.`,
    waits: "No tool of this name is installed now: the rule waits for one.", already: (one, on, seen) => `No tool ${seen ? "you may call " : ""}changes: ${one ? "it is" : "they are"} ${on ? "on" : "off"} already, and the rule keeps ${one ? "it" : "them"} ${on ? "on" : "off"}.`, still: (seen) => `No tool ${seen ? "you may call " : ""}changes now.`, later: "A tool that comes later under this name is on too, also one that writes.",
    late: (names, one, on) => `${names} turned ${on ? "on" : "off"} too: something changed while you were asked.`,
    more: (n) => ` and ${n} more`, stays: (names, one, on, by) => `${names} ${one ? "stays" : "stay"} ${on ? "on" : "off"}, by ${by === "own" ? (one ? "its own rule" : "their own rules") : "another rule"}`,
    done: (rule, on) => `${rule} turned ${on ? "on" : "off"}`,
    kept: (rule, on) => `${rule} is still ${on ? "on" : "off"}.`, nothing: "Nothing changed.", forbidden: "You may no longer change the MCP tools. Ask an administrator for that right.", signIn: "Your sign-in ended: sign in again.",
    unknown: (rule, on) => `It is not known whether ${rule} turned ${on ? "on" : "off"}: no sure answer came.`, was: (on) => `It was still ${on ? "on" : "off"} when read again.`, ruleless: "It still had no rule when read again.", check: "Check again", isNow: (rule, on) => `${rule} is ${on ? "on" : "off"} now.`,
    turn: "Turn it", tool: "Tool", canUse: "A model can use it", cannotUse: "No model can use it", choose: "Choose a tool first.", all: "Every tool has its rule.", unlisted: "A tool you may not call is not listed here: the CLI takes its name.",
  },
  "pt-BR": {
    title: "Ferramentas MCP", without: "Sem regra, uma ferramenta que só lê fica ligada, e uma que escreve fica desligada.", add: "Escolher outra ferramenta", on: "Ligada", off: "Desligada",
    writes: "Escreve", reads: "Só lê", unsaid: "Pode escrever", none: "Nenhuma ferramenta com este nome está instalada agora", noneSeen: "Você não pode chamar nenhuma ferramenta com este nome", reading: "Lendo…", unread: "Não foi possível ler o que ela alcança",
    every: (reef) => `Todas as ferramentas de ${reef}`, starts: (start) => `Todas as ferramentas que começam com ${start}`, figure: (on, all) => `${on} de ${all} ${all === 1 ? "ligada" : "ligadas"}`, figureSeen: (on, all) => `${on} ${on === 1 ? "ligada" : "ligadas"}, de ${all} que você pode chamar`,
    now: (on) => (on ? "Ligada agora" : "Desligada agora"), whole: (n) => `${count(n, "ferramenta", "ferramentas")}, e as que vierem depois`, wholeSeen: (n) => `${count(n, "ferramenta", "ferramentas")} que você pode chamar, e todas as outras, de agora e de depois`,
    ask: (rule, on) => `${on ? "Ligar" : "Desligar"} ${rule}?`, verb: (on) => (on ? "Ligar" : "Desligar"), cancel: "Cancelar", save: "Salvar",
    move: (n, on) => `${count(n, "ferramenta", "ferramentas")} ${n === 1 ? "será" : "serão"} ${on ? "ligada" : "desligada"}${n === 1 ? "" : "s"}: `, reaches: (n) => `A regra alcança ${count(n, "ferramenta", "ferramentas")}: `, it: (one) => (one ? "ela" : "elas"),
    change: (what) => `Um modelo poderá então alterar a plataforma com ${what}.`, look: (what) => `Um modelo poderá então ler com ${what}, sem alterar nada.`,
    acts: "Ele age como a pessoa que o conectou, com os direitos dela.", sees: () => "Um modelo já conectado passa a ver a mudança quando conectar de novo.",
    lost: (one) => `Nenhum modelo poderá mais usar ${one ? "esta ferramenta" : "estas ferramentas"}.`, refusedNext: "Um modelo já conectado é recusado na próxima chamada.",
    untold: (n, also, on) => `A regra ${also ? "também " : ""}alcança ${count(n, "ferramenta", "ferramentas")} que você não pode chamar${on ? `: um modelo talvez possa alterar a plataforma com ${n === 1 ? "ela" : "elas"}` : ""}.`,
    waits: "Nenhuma ferramenta com este nome está instalada agora: a regra espera por uma.", already: (one, on, seen) => `Nenhuma ferramenta ${seen ? "que você pode chamar " : ""}muda: ${one ? "ela já está" : "elas já estão"} ${on ? "ligada" : "desligada"}${one ? "" : "s"}, e a regra mantém assim.`, still: (seen) => `Nenhuma ferramenta ${seen ? "que você pode chamar " : ""}muda agora.`, later: "Uma ferramenta que vier depois com este nome também fica ligada, mesmo uma que escreve.",
    late: (names, one, on) => `${names} também ${one ? "foi" : "foram"} ${on ? "ligada" : "desligada"}${one ? "" : "s"}: algo mudou enquanto você respondia.`,
    more: (n) => ` e mais ${n}`, stays: (names, one, on, by) => `${names} ${one ? "continua" : "continuam"} ${on ? "ligada" : "desligada"}${one ? "" : "s"}, ${by === "own" ? "pela própria regra" : "por outra regra"}`,
    done: (rule, on) => (rule.endsWith("_*") ? `Ferramentas ${rule} ${on ? "ligadas" : "desligadas"}` : `Ferramenta ${rule} ${on ? "ligada" : "desligada"}`),
    kept: (rule, on) => `A regra ${rule} continua ${on ? "ligada" : "desligada"}.`, nothing: "Nada mudou.", forbidden: "Você não pode mais alterar as ferramentas MCP. Peça esse direito a um administrador.", signIn: "Seu login acabou: entre de novo.",
    unknown: (rule, on) => `Não se sabe se a regra ${rule} foi ${on ? "ligada" : "desligada"}: não veio uma resposta certa.`, was: (on) => `Ela ainda estava ${on ? "ligada" : "desligada"} quando foi lida de novo.`, ruleless: "Ela ainda não existia quando foi lida de novo.", check: "Verificar de novo", isNow: (rule, on) => `A regra ${rule} está ${on ? "ligada" : "desligada"} agora.`,
    turn: "O que fazer", tool: "Ferramenta", canUse: "Um modelo pode usar", cannotUse: "Nenhum modelo pode usar", choose: "Escolha uma ferramenta primeiro.", all: "Todas as ferramentas já têm uma regra.", unlisted: "Uma ferramenta que você não pode chamar não aparece aqui: a CLI recebe o nome dela.",
  },
};
const textsOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

const TOOLS = "/v1/tools";
// A rule as the API takes it (nereus.tools.RULE), so nothing else reaches an address or a command.
const RULE = /^[a-z0-9]+(_[a-z0-9]+)*(_\*)?$/;
const RULE_MOST = 64;
const CORE = "core";
// The names a snackbar gives; the question before a change gives them all.
export const NAMES_MOST = 4;
// A line of the confirmation is cut at 400 (actions.js).
const LINE = 360;

const isRule = (value) => matches(RULE, value) && value.length <= RULE_MOST;
const isPattern = (rule) => rule.endsWith("_*");
const reached = (rule, name) => name === rule || (isPattern(rule) && name.startsWith(rule.slice(0, -1)));
const patternOf = (reef) => `${reef.replaceAll("-", "_")}_*`;
const isOn = (tool) => own(tool, "state") === "on";
const byName = ([one], [other]) => (one < other ? -1 : one > other ? 1 : 0);

// The Installation's rules, [rule, on], by name, so a row stays where it is when it turns. One in both lists is off, as the API reads it.
export function rulesOf(object) {
  const of = (key) => listOf(valueAt(object, `.spec.mcp.tools.${key}`)).filter(isRule);
  return [...new Map([...of("enabled").map((rule) => [rule, true]), ...of("disabled").map((rule) => [rule, false])])].sort(byName);
}

const toolsIn = (value) => listOf(value).filter((each) => isObject(each) && isRule(each.name) && typeof each.reef === "string");

// GET /v1/tools as read: { items, hidden }, hidden null when the API does not say how many it left out; null for no list.
export function listingOf(body) {
  const [items, hidden] = [own(body, "items"), own(body, "hidden")];
  return Array.isArray(items) ? { items: toolsIn(items), hidden: Number.isInteger(hidden) ? hidden : null } : null;
}

function kindOf(tool, words) {
  const method = valueAt(tool, ".route.method");
  return typeof method !== "string" ? words.unsaid : method === "GET" ? words.reads : words.writes;
}

// What a rule reaches, under its name.
export function lineOf(rule, { items, hidden }, lang) {
  const words = textsOf(lang);
  const found = items.filter(({ name }) => reached(rule, name));
  if (!found.length) {
    return hidden === 0 ? words.none : words.noneSeen;
  }
  if (!isPattern(rule)) {
    return kindOf(found[0], words);
  }
  const whole = found.every(({ reef }) => reef === found[0].reef) && patternOf(found[0].reef) === rule;
  return `${whole ? words.every(found[0].reef) : words.starts(rule.slice(0, -1))} · ${words[hidden === 0 ? "figure" : "figureSeen"](found.filter(isOn).length, found.length)}`;
}

export const commandOf = (rule, on) => `nereus mcp tool ${on ? "enable" : "disable"} ${rule ? shellWord(rule) : "<tool>"}`;

// The names after a line's start, in as many lines as they take, none of them cut.
function named(start, names) {
  const lines = [start];
  names.forEach((name, at) => {
    const word = `${name}${at === names.length - 1 ? "." : ", "}`;
    if (lines.at(-1).length + word.length > LINE) {
      lines.push("");
    }
    lines[lines.length - 1] += word;
  });
  return lines.map((each) => each.trim());
}

// The tools of an answer that the rule did not turn, in one sentence with no stop; "" for none. rules: the Installation's.
function apartOf(found, rules, on, words, most = Infinity) {
  const apart = found.filter((each) => isOn(each) !== on).map(({ name }) => name);
  if (!apart.length) {
    return "";
  }
  const by = apart.every((name) => rules.some(([rule]) => rule === name)) ? "own" : "another";
  return words.stays(`${apart.slice(0, most).join(", ")}${apart.length > most ? words.more(apart.length - most) : ""}`, apart.length === 1, !on, by);
}

// The tools a dry run says will change; with one that does not say what it was, null.
const movesOf = (found) => (found.every(({ was }) => was === "on" || was === "off") ? found.filter(({ was, state }) => was !== state) : null);

// What is asked before a change, from the dry run's answer: the tools that change, by name when the rule is a Reef's, and what follows.
export function questionOf(answer, rules, rule, on, lang) {
  const words = textsOf(lang);
  const found = toolsIn(own(answer, "tools"));
  // Said whatever changes now: the rule stays, and takes what the Reef brings.
  const later = on && isPattern(rule) ? [words.later] : [];
  const hidden = own(answer, "hidden");
  const untold = Number.isInteger(hidden) && hidden > 0 ? [words.untold(hidden, found.length > 0, on)] : [];
  if (!found.length) {
    return [...(untold.length ? untold : [words.waits]), ...later];
  }
  const known = movesOf(found);
  const moves = known ?? found.filter((each) => isOn(each) === on);
  if (known && !moves.length) {
    const apart = apartOf(found, rules, on, words);
    return [...(apart ? [words.still(untold.length > 0), `${apart}.`] : [words.already(found.length === 1, on, untold.length > 0)]), ...untold, ...later];
  }
  const one = moves.length === 1;
  const names = (all) => all.map(({ name }) => name);
  const which = !isPattern(rule) ? [] : known ? named(words.move(moves.length, on), names(moves)) : named(words.reaches(found.length), names(found));
  if (!on) {
    return [...which, ...untold, words.lost(one), words.refusedNext];
  }
  const writes = moves.filter((each) => each.writes !== false);
  // By name when the others only read, unless that is too long for a line.
  const all = names(writes).join(", ");
  const what = writes.length === moves.length || all.length > LINE - 80 ? words.it(one) : all;
  // That nothing changes is said only of a rule whose every tool is known here.
  const means = writes.length ? [words.change(what)] : untold.length ? [] : [words.look(words.it(one))];
  return [...which, ...untold, ...means, ...later, words.acts, words.sees(one)];
}

// What is said once the API took it.
export function doneOf(answer, rules, rule, on, lang) {
  const words = textsOf(lang);
  const apart = apartOf(toolsIn(own(answer, "tools")), rules, on, words, NAMES_MOST);
  return `${words.done(rule, on)}${apart ? `. ${apart}` : ""}`;
}

// The tools the write turned that its question did not name: something else changed in between.
export function lateOf(asked, done) {
  const found = toolsIn(own(asked, "tools"));
  const said = (movesOf(found) ?? found).map(({ name }) => name);
  return toolsIn(own(done, "tools")).filter(({ name, was, state }) => (was === "on" || was === "off") && was !== state && !said.includes(name));
}

// What may still get a rule: every tool of a Reef, and each tool. The core's come first and take no pattern, since their names do not start with its own.
export function choicesOf({ items, hidden }, rules, lang) {
  const words = textsOf(lang);
  const free = ({ value }) => !rules.some(([rule]) => rule === value);
  const reefs = [...new Set(items.map(({ reef }) => reef))].sort((one, other) => (other === CORE) - (one === CORE) || (one < other ? -1 : 1));
  return reefs.flatMap((reef) => {
    const mine = items.filter((each) => each.reef === reef).sort((one, other) => byName([one.name], [other.name]));
    const value = patternOf(reef);
    // What the rule reaches, as its row counts it: by name, also a tool of another Reef.
    const every = { value, title: words.every(reef), line: words[hidden === 0 ? "whole" : "wholeSeen"](items.filter(({ name }) => reached(value, name)).length) };
    return [...(reef === CORE || !isRule(value) ? [] : [every]), ...mine.map((each) => ({ value: each.name, title: each.name, line: `${kindOf(each, words)} · ${words.now(isOn(each))}` }))];
  }).filter(free);
}

// Why nothing changed, a sentence. checking: it was the dry run, which writes nothing whatever became of it.
export function reasonOf(answer, lang, checking = false) {
  const [words, forms] = [textsOf(lang), formWords(lang)];
  if (answer.status === 401 || answer.status === 403) {
    return answer.status === 401 ? words.signIn : words.forbidden;
  }
  const refusal = answer.status >= 400 && answer.status < 500;
  const why = redOf(answer, forms, lang, { line: checking && !refusal ? forms.unchecked : "" }).why;
  return `${why.charAt(0).toUpperCase()}${why.slice(1)}`;
}

// ---- The card.

let ids = 0;
// deps, from the screen: { h, doc, kit, lang, cli, api, path (the Installation's address), may(), again() (reads the screen's lists again),
// say(line) (its snackbar), kept (kept() of this item's card in another language) }. redraw(object) hears of each read of the Installation.
function cardOf(object, { h, doc, kit, lang, cli, api, path, may, again, say, kept = null }) {
  const words = textsOf(lang);
  ids += 1;
  const id = `reef-tools-${ids}`;
  const figure = h("span", "nk-card-count");
  const title = h("h3", "nk-card-title", h("span", "", words.title), figure);
  const list = h("ul", "nk-elements");
  const without = h("p", "nk-card-foot", words.without);
  const add = h("button", "nk-button", words.add);
  add.dataset.act = "tool-add";
  const adds = h("div", "reef-given-act", add);
  const element = h("div", "nk-card reef-tools", title, without);
  // The rows by their rule: the same ones as long as the rule stands, so a redraw takes no focus and no dialog's way back.
  const rows = new Map();
  let [source, rules, listing, unread, turn] = [object, rulesOf(object), null, false, 0];
  let [writer, turning, ended] = [false, false, false];
  // The notices over the rows, by the rule each is of: { tone, text(lang) }, with { on } while what was sent has no sure answer, and
  // { stays } for one that another read does not take away.
  const notices = new Map(kept);

  const stateIn = (rule) => rules.find(([each]) => each === rule)?.[1];
  const readTools = async () => {
    const mine = ++turn;
    const found = await asked(() => api.get(TOOLS), { url: TOOLS }, CHECK_FOR);
    const read = found.ok ? listingOf(found.body) : null;
    if (mine === turn) {
      // A read that fails leaves no count of before a change.
      [listing, unread] = [read, !read];
      draw();
    }
    return read;
  };

  function rowOf(rule, at) {
    if (!rows.has(rule)) {
      const [label, line, turnIt] = [h("div", "nk-setting-label", rule), h("div", "nk-setting-line"), h("button", "nk-switch")];
      label.id = `${id}-${rule}`;
      line.id = `${id}-${rule}-line`;
      turnIt.dataset.act = "tool-switch";
      turnIt.setAttribute("role", "switch");
      turnIt.setAttribute("aria-labelledby", label.id);
      turnIt.setAttribute("aria-describedby", line.id);
      turnIt.addEventListener("click", () => press(turnIt, rule));
      const node = h("div", "nk-setting", h("div", "nk-setting-text", label, line), turnIt);
      node.dataset.key = rule;
      rows.set(rule, { node, line, turnIt });
    }
    const { node, line, turnIt } = rows.get(rule);
    turnIt.setAttribute("aria-checked", String(rules[at][1]));
    const said = listing ? lineOf(rule, listing, lang) : unread ? words.unread : words.reading;
    if (line.textContent !== said) {
      line.textContent = said;
    }
    return node;
  }

  const boxesOf = new WeakMap();
  const boxOf = (rule) => {
    const notice = notices.get(rule);
    if (!boxesOf.has(notice)) {
      const box = h("div", "nk-notice", h("span", "", notice.text(lang)));
      box.dataset.tone = notice.tone;
      box.setAttribute("role", notice.tone === "neutral" ? "status" : "alert");
      if (notice.on !== undefined) {
        const check = h("button", "nk-button", words.check);
        check.dataset.act = "tool-check";
        check.addEventListener("click", () => settle(rule, check));
        box.append(check);
      }
      boxesOf.set(notice, box);
    }
    return boxesOf.get(notice);
  };
  // Takes away what was said, but never that a write is not known.
  const clear = (gone) => notices.forEach((notice, rule) => notice.on === undefined && gone(notice) && notices.delete(rule));

  function draw() {
    if (ended) {
      return;
    }
    writer = may() === "yes";
    figure.textContent = rules.length ? String(rules.length) : "";
    for (const rule of [...rows.keys()].filter((each) => stateIn(each) === undefined)) {
      rows.delete(rule);
    }
    element.classList.toggle("nk-settings", writer);
    if (!writer) {
      list.replaceChildren(...rules.map(([rule, on]) => h("li", "", h("span", "nk-element-name", rule), h("span", "nk-element-value", on ? words.on : words.off))));
    }
    const wanted = [title, ...[...notices.keys()].map(boxOf), ...(writer ? rules.map(([rule], at) => rowOf(rule, at)) : rules.length ? [list] : []), without, ...(writer ? [adds] : [])];
    // Only what is not in its place moves: a node taken out loses the focus.
    [...element.children].filter((each) => !wanted.includes(each)).forEach((each) => each.remove());
    wanted.forEach((each, at) => element.children[at] !== each && element.insertBefore(each, element.children[at] || null));
    if (writer && !listing && !unread && !turn) {
      readTools();
    }
  }

  function redraw(now = source) {
    if (now !== source) {
      const before = JSON.stringify(rules);
      [source, rules] = [now, rulesOf(now)];
      if (!turning && JSON.stringify(rules) !== before) {
        clear(({ stays }) => !stays);
      }
      told();
      if (writer) {
        readTools();
      }
    }
    draw();
  }

  // A change with no sure answer that a read shows done is known now; never before.
  function told() {
    notices.forEach(({ on }, rule) => {
      if (on !== undefined && stateIn(rule) === on) {
        notices.set(rule, { tone: "neutral", text: (of) => textsOf(of).isNow(rule, on) });
      }
    });
  }

  // What became of it: the Installation read by its own address.
  async function settle(rule, from = null) {
    const sent = notices.get(rule);
    const { on } = sent;
    from?.setAttribute("aria-busy", "true");
    const found = await asked(() => api.get(path), { url: path }, CHECK_FOR);
    const now = found.ok ? own(found.body, "object") : null;
    // Settled meanwhile by another read, or sent again.
    if (ended || notices.get(rule) !== sent) {
      return;
    }
    if (isObject(now)) {
      rules = rulesOf(now);
      told();
    }
    if (notices.get(rule) === sent) {
      const [had, read] = [stateIn(rule), isObject(now)];
      notices.set(rule, { tone: "error", on, text: (of) => [textsOf(of).unknown(rule, on), read ? (had === undefined ? textsOf(of).ruleless : textsOf(of).was(had)) : ""].filter(Boolean).join(" ") });
    }
    draw();
    if (from && doc.activeElement === doc.body) {
      (boxOf(rule).querySelector('[data-act="tool-check"]') || rows.get(rule)?.turnIt || add).focus({ preventScroll: true });
    }
    readTools();
    again();
  }

  // One rule: the dry run, so a refusal comes before the question; the question; then the write. Answers { done, asked }, the two answers,
  // { refused } with why(lang), { unsure } or null for no.
  async function change(rule, on, anchor) {
    const at = `${TOOLS}/${encodeURIComponent(rule)}`;
    const body = { state: on ? "on" : "off" };
    const send = (to, wait) => asked(() => putBy(api, to, body), { url: to }, wait);
    const dry = await send(`${at}?dryRun=true`, CHECK_FOR);
    if (!dry.ok) {
      return { refused: (of) => reasonOf(dry, of, true) };
    }
    if (ended) {
      return null;
    }
    const yes = await kit.confirm(anchor(), {
      verb: words.verb(on), name: rule, title: words.ask(rule, on), what: questionOf(dry.body, rules, rule, on, lang), command: commandOf(rule, on), words: cli,
      button: words.verb(on), cancel: words.cancel, icon: on ? "edit" : "stop-circle", tone: "primary",
    });
    if (!yes) {
      return null;
    }
    const answer = await send(at, ACT_FOR);
    return answer.ok ? { done: answer.body, asked: dry.body } : sure(answer) ? { refused: (of) => reasonOf(answer, of) } : { unsure: true };
  }

  // Who left the item meanwhile has no card to read: the snackbar says it.
  function landed(rule, on, found) {
    if (found.unsure && ended) {
      say(words.unknown(rule, on));
      return;
    }
    if (found.unsure) {
      notices.set(rule, { tone: "error", on, text: (of) => textsOf(of).unknown(rule, on) });
      draw();
      settle(rule);
      return;
    }
    rules = [...rules.filter(([each]) => each !== rule), [rule, on]].sort(byName);
    const late = lateOf(found.asked, found.done);
    const lateIn = (of) => textsOf(of).late(late.map(({ name }) => name).join(", "), late.length === 1, on);
    // One that may write was turned with nobody asked, so it stays on the page.
    const holds = !ended && late.some(({ writes }) => writes !== false);
    if (holds) {
      notices.set(rule, { tone: "warning", stays: true, text: lateIn });
    }
    say(`${doneOf(found.done, rules, rule, on, lang)}${late.length && !holds ? `. ${lateIn(lang)}` : ""}`);
    draw();
    readTools();
    again();
  }

  async function press(from, rule) {
    if (turning) {
      return;
    }
    turning = true;
    const on = !stateIn(rule);
    clear(() => true);
    notices.delete(rule);
    draw();
    from.setAttribute("aria-busy", "true");
    try {
      const found = await change(rule, on, () => from);
      if (found?.refused) {
        const had = stateIn(rule) ?? !on;
        const text = (of) => `${textsOf(of).kept(rule, had)} ${found.refused(of)}`;
        if (ended) {
          say(text(lang));
          return;
        }
        notices.set(rule, { tone: "error", text });
        draw();
        boxOf(rule).scrollIntoView({ block: "nearest" });
      } else if (found) {
        landed(rule, on, found);
      }
    } finally {
      turning = false;
      from.removeAttribute("aria-busy");
    }
  }

  async function choose() {
    if (turning) {
      return;
    }
    const { h: make, pick } = boxes(doc, kit, formWords(lang), lang);
    const { element: refusal, refuse, clear } = noticeIn(make);
    // One is chosen or the box says so, so none is asked for with a star.
    const entry = (name, label, more) => ({ id: name, label: { en: label }, help: null, example: "", required: false, control: "pick", options: [], type: { type: "string", default: "" }, ...more });
    const state = pick(entry("state", words.turn, { options: [{ value: "on", label: { en: words.on }, line: words.canUse }, { value: "off", label: { en: words.off }, line: words.cannotUse }] }), "on");
    const unlisted = make("p", "nk-field-help", words.unlisted);
    unlisted.hidden = true;
    const tool = pick(entry("tool", words.tool, { empty: words.all }), "", async () => {
      const found = await readTools();
      unlisted.hidden = !found || found.hidden === 0;
      return found ? { state: "read", options: choicesOf(found, rules, lang) } : { state: "failed", options: [] };
    });
    const picked = () => [tool.get(), state.get() === "on"];
    let found = null;
    const body = make("div", "reef-form", refusal, state.element, tool.element, unlisted);
    await kit.sheet(add, {
      title: words.add, body, verb: words.save, words: { ...cli, cancel: words.cancel, close: formWords(lang).close }, command: () => commandOf(...picked()),
      save: () => {
        clear();
        const [rule, on] = picked();
        if (!rule) {
          tool.say(words.choose);
          tool.focus();
          return false;
        }
        return change(rule, on, () => (body.contains(doc.activeElement) ? doc.activeElement : body)).then((answer) => {
          if (answer?.refused) {
            return refuse(`${words.nothing} ${answer.refused(lang)}`);
          }
          found = answer && { rule, on, answer };
          return Boolean(answer);
        });
      },
    });
    if (found) {
      clear(() => true);
      notices.delete(found.rule);
      landed(found.rule, found.on, found.answer);
    }
  }
  add.addEventListener("click", choose);
  draw();
  return { element, redraw, kept: () => notices, end: () => { ended = true; } };
}

export const tools = {
  id: "tools",
  icon: "edit",
  verb: "apply",
  // Its card takes the Installation as it is read again, and stays the same one.
  follows: true,
  // No button in the bar, and no card drawn from the object alone.
  offered: () => false,
  read: () => null,
  shows: () => true,
  // A right of its own (#3933): who may change the Installation does not get it with that.
  questions: () => [{ verb: "apply", reef: "core", kinds: "tools" }],
  card: cardOf,
};
