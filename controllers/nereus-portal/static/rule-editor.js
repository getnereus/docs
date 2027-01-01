// The rules of a Role in its form (#4870, the mockup docs/specs/portal-pattern/new-screens.html): each saved rule an item of a list,
// edited and deleted in its place, and the one being written a card among them: one Reef, found in a list one searches, what of it and
// what may be done. What there is to choose is what the instance serves (GET /v1/core/kinds), never a list of this module; a Reef's
// words are text, never markup. The button that adds a rule is never off: pressed too soon, it points at the field that is missing.
import { mark } from "./actions.js";
import { readRequest } from "./organizations.js";
import { CHECK_FOR } from "./onboard.js";
import { KINDS, VERBS, cap, everything, exact, kindName, ruleWords } from "./role-rules.js";
import { searchList } from "./search-list.js";

// The API's limits on a Role (reefs/authorization/roles.yaml).
export const RULES_MOST = 64;

const TEXTS = {
  en: {
    rules: "Rules", allows: "what the role allows", count: (n) => `${n} of ${RULES_MOST}`,
    addA: "Add a rule", editThe: "Edit the rule", one: "one Reef per rule", edit: "Edit", remove: "Delete", editRule: (words) => `Edit the rule: ${words}`, removeRule: (words) => `Delete the rule: ${words}`,
    removed: (words) => `Rule deleted: ${words}`, undo: "Undo", add: "Add rule", save: "Save rule", cancel: "Cancel", again: "Try again", fresh: "new",
    reef: "Reef", search: "Search the Reefs", noReef: (typed) => `No Reef matches "${typed}".`, every: "Every Reef", everySub: "All of them, also those installed later.",
    kindsOf: (names) => `${names.length} ${names.length === 1 ? "kind" : "kinds"}: ${names.join(", ")}`,
    what: "What", allKinds: "All of them", allKindsSub: "Every kind of this Reef.", may: "May", allVerbs: "Everything", allVerbsSub: "Every action on what is chosen.", or: "or only these:",
    reefFirst: "Choose a Reef first: its kinds show here.", everyKind: "Every Reef takes every kind of each one.",
    says: (words) => `This rule: ${words}`, notYet: "The rule is read back here once it is whole.",
    chips: { see: "See", create: "Create", apply: "Change", delete: "Delete", deploy: "Deploy", connect: "Connect" },
    needs: { reef: "Choose the Reef this rule is about.", what: "Choose what: one kind at least, or All of them.", may: "Choose what it may do: one action at least, or Everything.", rule: "A role needs one rule at least." },
    twice: "The role has this rule already.", pending: "Add this rule first, or cancel it.", most: `A role takes ${RULES_MOST} rules at most.`,
    reading: "Reading what this instance offers…", unread: "What this instance offers could not be read.",
  },
  "pt-BR": {
    rules: "Regras", allows: "o que o papel permite", count: (n) => `${n} de ${RULES_MOST}`,
    addA: "Adicionar uma regra", editThe: "Editar a regra", one: "um Reef por regra", edit: "Editar", remove: "Apagar", editRule: (words) => `Editar a regra: ${words}`, removeRule: (words) => `Apagar a regra: ${words}`,
    removed: (words) => `Regra apagada: ${words}`, undo: "Desfazer", add: "Adicionar regra", save: "Salvar regra", cancel: "Cancelar", again: "Tentar de novo", fresh: "nova",
    reef: "Reef", search: "Buscar os Reefs", noReef: (typed) => `Nenhum Reef corresponde a "${typed}".`, every: "Todos os Reefs", everySub: "Todos eles, também os instalados depois.",
    kindsOf: (names) => `${names.length} ${names.length === 1 ? "tipo" : "tipos"}: ${names.join(", ")}`,
    what: "O quê", allKinds: "Todos eles", allKindsSub: "Todos os tipos deste Reef.", may: "Pode", allVerbs: "Tudo", allVerbsSub: "Todas as ações no que foi escolhido.", or: "ou só estes:",
    reefFirst: "Escolha um Reef primeiro: os tipos dele aparecem aqui.", everyKind: "Todos os Reefs levam todos os tipos de cada um.",
    says: (words) => `Esta regra: ${words}`, notYet: "A regra é lida aqui quando estiver completa.",
    chips: { see: "Ver", create: "Criar", apply: "Alterar", delete: "Apagar", deploy: "Fazer deploy", connect: "Conectar" },
    needs: { reef: "Escolha o Reef desta regra.", what: "Escolha o quê: ao menos um tipo, ou Todos eles.", may: "Escolha o que pode: ao menos uma ação, ou Tudo.", rule: "Um papel precisa de ao menos uma regra." },
    twice: "O papel já tem esta regra.", pending: "Adicione esta regra primeiro, ou cancele.", most: `Um papel leva no máximo ${RULES_MOST} regras.`,
    reading: "Lendo o que esta instância oferece…", unread: "Não foi possível ler o que esta instância oferece.",
  },
};
export const textOf = (lang) => (Object.hasOwn(TEXTS, lang) ? TEXTS[lang] : TEXTS.en);

// What GET /v1/core/kinds answers, by Reef: [[reef, [plural, ...]], ...], in the alphabet's order.
export function offeredOf(items) {
  const reefs = new Map();
  for (const { reef, plural } of Array.isArray(items) ? items : []) {
    if (reef && plural) {
      reefs.set(reef, [...(reefs.get(reef) || []), plural].sort());
    }
  }
  return [...reefs].sort(([one], [other]) => (one < other ? -1 : 1));
}

// The verbs after an action is pressed: "see" is list and get, "*" is all of them, and connect stays beside it, which "*" never gives (#3440).
export function pressed(verbs, id) {
  const has = (each) => verbs.includes(each);
  const all = (each) => each === "*" || each === "connect";
  const next = id === "see" ? (has("list") && has("get") ? verbs.filter((each) => each !== "list" && each !== "get") : [...verbs.filter((each) => each !== "*"), "list", "get"])
    : has(id) ? verbs.filter((each) => each !== id) : id === "*" ? [...verbs.filter(all), "*"] : [...(id === "connect" ? verbs : verbs.filter((each) => each !== "*")), id];
  return [...(next.includes("*") ? ["*"] : []), ...VERBS.filter((verb) => next.includes(verb))];
}

// The actions a rule is written with: the few a person is offered, and each of its own that none of those says (logs, or list without
// get), so an edit never drops what it does not show. "connect" means something on Environments alone (#3440).
export function actionsFor(draft, had = []) {
  const sees = (verbs) => verbs.includes("list") && verbs.includes("get");
  const offered = ["see", "create", "apply", "delete", "deploy"];
  const connects = (draft.reef === "environment" && draft.kinds.some((kind) => kind === "*" || kind === "environments")) || (draft.reef === "*" && had.includes("connect"));
  const others = had.filter((verb) => verb !== "*" && verb !== "connect" && !offered.includes(verb) && !(sees(had) && (verb === "list" || verb === "get")));
  return [...offered, ...(connects ? ["connect"] : []), ...others];
}

// What the rules give, one line each, its Reef first: "release: See and deploy Deliveries."
export const givesOf = (rules, lang) => rules.map((rule) => {
  const said = ruleWords(rule, lang);
  return rule.reef === "*" || said === exact(rule) ? said : `${rule.reef}: ${said}`;
});

// The rules of a form, drawn in node. ui: the screen's own (roles.js); rules: those it starts with; isNew(rule): whether a rule is said to be new;
// changed(): told of every change. Answers { node, rules(), touched() (a rule half written), check() (whether the rules can be saved: what stops it is said,
// and has the focus unless quiet) }.
export function rulesEditor(ui, { rules: start, isNew = () => false, changed }) {
  const { h, deps, doc, state } = ui;
  const lang = deps.lang();
  const words = textOf(lang);
  let rules = [...start];
  // The rule being written: its place among the rules, or their end for a new one; null while none is.
  let writing = null;
  let gone = null;
  let card = null;

  const button = (act, text, { glyph = "", variant = "outlined" } = {}) => {
    const node = ui.button("nk-button", null, { act, variant });
    node.append(...(glyph ? [deps.icon(glyph)] : []), h("span", "", text));
    return node;
  };
  const errorOf = (className = "nk-field-error") => {
    const node = h("p", className);
    node.setAttribute("role", "alert");
    node.hidden = true;
    return node;
  };
  const say = (error, text) => {
    error.textContent = text;
    error.hidden = !text;
  };

  const node = h("section", "role-rules-field");
  const title = h("h3", "role-rules-title", words.rules);
  const count = h("small", "role-rules-count");
  title.append(h("small", "", words.allows), count);
  const error = errorOf();
  const list = h("ul", "role-rule-items");
  node.append(title, error, list);

  const focus = (selector) => list.querySelector(selector)?.focus();
  const open = (index) => {
    if (index === rules.length && rules.length >= RULES_MOST) {
      say(error, words.most);
      return;
    }
    say(error, "");
    writing = index;
    gone = index === rules.length ? null : gone;
    draw();
    focus('input[name="reef"], [data-act="kinds-again"]');
  };
  const shut = () => {
    writing = null;
    draw();
    focus('[data-act="add-rule"]');
  };

  const itemOf = (rule, index) => {
    const said = ruleWords(rule, lang);
    const row = h("li", "role-rule-item");
    row.dataset.rule = exact(rule);
    const text = h("div", "role-rule-item-text");
    const name = h("b", "", rule.reef === "*" ? words.every : rule.reef);
    name.append(...(isNew(rule) ? [h("span", "role-rule-new", words.fresh)] : []));
    const line = h("span", "role-rule-words", said === exact(rule) ? "" : said);
    if (everything(rule)) {
      row.dataset.tone = "warning";
      line.prepend(deps.icon("attention"));
    }
    text.append(name, ...(line.childNodes.length ? [line] : []), h("code", "role-rule-exact", exact(rule)));
    const act = (id, glyph, label, short, run) => {
      const each = ui.button("nk-icon-action", null, { act: id });
      each.append(deps.icon(glyph));
      each.setAttribute("aria-label", label);
      each.title = short;
      // One rule is written at a time: the one open would be lost.
      each.disabled = writing !== null;
      each.addEventListener("click", run);
      return each;
    };
    row.append(text, act("rule-edit", "edit", words.editRule(said), words.edit, () => open(index)), act("rule-remove", "delete", words.removeRule(said), words.remove, () => {
      gone = { rule, index };
      rules = rules.filter((each) => each !== rule);
      writing = null;
      draw();
      focus('[data-act="rule-undo"]');
      changed();
    }));
    return row;
  };
  const undoOf = () => {
    const row = h("li", "role-rule-gone");
    const line = h("span", "", words.removed(ruleWords(gone.rule, lang)));
    line.setAttribute("role", "status");
    const undo = button("rule-undo", words.undo, { variant: "text" });
    undo.disabled = writing !== null;
    undo.addEventListener("click", () => {
      const { rule, index } = gone;
      rules.splice(index, 0, rule);
      gone = null;
      writing = null;
      draw();
      list.querySelector(`[data-rule="${CSS.escape(exact(rule))}"] [data-act="rule-remove"]`)?.focus();
      changed();
    });
    row.append(line, undo);
    return row;
  };
  const moreOf = () => {
    const row = h("li", "role-rule-more");
    const add = button("add-rule", words.addA, { glyph: "add", variant: "text" });
    add.disabled = writing !== null;
    add.addEventListener("click", () => open(rules.length));
    row.append(add);
    return row;
  };

  // A group of choices: the one that takes them all on a row of its own, over those it replaces.
  const group = (name, { label, all, sub, toggled }) => {
    const box = h("fieldset", "nk-field role-choice");
    box.dataset.required = "";
    box.dataset.chips = name;
    const whole = h("label", "role-all");
    const tick = h("input");
    tick.type = "checkbox";
    tick.dataset.id = "*";
    tick.setAttribute("role", "switch");
    const text = h("span", "");
    text.append(h("b", "", all), h("small", "", sub));
    const track = h("span", "role-all-track");
    whole.append(tick, track, text);
    tick.addEventListener("change", () => toggled(tick.checked));
    const ticks = h("div", "role-ticks");
    const wrong = errorOf();
    box.append(h("legend", "nk-field-label", label), whole, h("p", "nk-field-help", words.or), ticks, wrong);
    return { box, tick, ticks, fault: (said) => {
      box.toggleAttribute("data-invalid", Boolean(said));
      say(wrong, said);
      return said ? box : null;
    } };
  };
  const tickOf = (id, label, run) => {
    const line = h("label", "role-tick");
    const tick = h("input");
    tick.type = "checkbox";
    tick.dataset.id = id;
    tick.addEventListener("change", () => run(id));
    line.append(tick, label);
    return line;
  };

  // The card of the rule being written.
  function editorOf() {
    const before = rules[writing] || null;
    const node = h("li", "role-editor");
    const head = h("h4", "", before ? words.editThe : words.addA);
    head.append(h("small", "", words.one));
    const cancel = button("rule-cancel", words.cancel, { variant: "text" });
    cancel.addEventListener("click", shut);
    // The first rule has nothing to go back to.
    const ways = (...more) => {
      const row = h("div", "role-editor-actions");
      row.append(...more, ...(rules.length ? [cancel] : []));
      return row;
    };
    const none = { node, touched: () => false, hold: () => {} };
    if (!state.kinds) {
      const reading = h("p", "role-hint", words.reading);
      reading.setAttribute("role", "status");
      node.append(head, reading, ways());
      // Again only asks when the person does; the card that waits is filled once it is answered, if it is still the one open.
      const read = async () => {
        const found = await ui.ask(readRequest(KINDS, deps.token()), CHECK_FOR);
        if (found.ok) {
          state.kinds = offeredOf(found.body.items);
        }
        if (card !== none || !node.isConnected) {
          return;
        }
        const had = node.contains(doc.activeElement) || doc.activeElement === doc.body;
        if (found.ok) {
          draw();
        } else {
          const again = button("kinds-again", words.again);
          again.addEventListener("click", () => draw());
          node.replaceChildren(head, h("p", "role-hint", words.unread), ways(again));
        }
        if (had) {
          focus('[data-act="kinds-again"], input[name="reef"]');
        }
      };
      read();
      return none;
    }

    const draft = before ? { reef: before.reef, kinds: [...before.kinds], verbs: [...before.verbs] } : { reef: null, kinds: [], verbs: [] };
    const first = JSON.stringify(draft);
    // What each "all" took the place of, back when it is turned off.
    let [oneKinds, oneVerbs] = [[], []];
    const kindsIn = (reef) => (state.kinds.find(([each]) => each === reef) || [null, []])[1];
    const reefs = () => {
      const offered = state.kinds.map(([id, kinds]) => ({ id, sub: words.kindsOf(kinds.map((kind) => kindName(kind, lang))) }));
      // The Reef of a rule stays a choice when this instance no longer serves it.
      const own = before && before.reef !== "*" && !offered.some(({ id }) => id === before.reef) ? [{ id: before.reef }] : [];
      return [{ id: "*", title: words.every, sub: words.everySub, every: true }, ...own, ...offered];
    };
    const reef = searchList(doc, { name: "reef", label: words.reef, required: true, placeholder: words.search, items: reefs, none: words.noReef, pick: (id) => {
      if (id === draft.reef) {
        return;
      }
      draft.reef = id;
      draft.kinds = id === "*" ? ["*"] : [];
      oneKinds = [];
      mark(reef.box, "");
      what.fault("");
      drawKinds();
      drawVerbs();
      told();
    } });
    const what = group("kinds", { label: words.what, all: words.allKinds, sub: words.allKindsSub, toggled: (on) => {
      [oneKinds, draft.kinds] = on ? [draft.kinds, ["*"]] : [[], oneKinds];
      what.fault("");
      drawVerbs();
      told();
    } });
    const may = group("verbs", { label: words.may, all: words.allVerbs, sub: words.allVerbsSub, toggled: (on) => {
      const connect = draft.verbs.filter((verb) => verb === "connect");
      [oneVerbs, draft.verbs] = on ? [draft.verbs.filter((verb) => verb !== "connect"), pressed(draft.verbs, "*")] : [[], [...oneVerbs, ...connect]];
      may.fault("");
      told();
    } });
    const line = h("p", "role-says");
    line.setAttribute("aria-live", "polite");
    const wrong = errorOf();
    const add = button("rule-add", before ? words.save : words.add, { glyph: before ? "check" : "add" });
    const pair = h("div", "role-pair");
    pair.append(what.box, may.box);
    node.append(head, reef.node, pair, line, wrong, ways(add));

    function drawKinds() {
      const own = before && before.reef === draft.reef ? before.kinds.filter((kind) => kind !== "*") : [];
      const kinds = [...new Set([...kindsIn(draft.reef), ...own])];
      what.ticks.replaceChildren(...(draft.reef && draft.reef !== "*" ? kinds.map((kind) => tickOf(kind, kindName(kind, lang), (id) => {
        draft.kinds = draft.kinds.includes(id) ? draft.kinds.filter((each) => each !== id) : [...draft.kinds, id];
        what.fault("");
        drawVerbs();
        told();
      })) : [h("p", "role-hint", draft.reef === "*" ? words.everyKind : words.reefFirst)]));
    }
    // Drawn again only when what is offered changed: the one with the focus stays.
    let offered = "";
    function drawVerbs() {
      const ids = actionsFor(draft, before ? before.verbs : []);
      if (!ids.includes("connect")) {
        draft.verbs = draft.verbs.filter((verb) => verb !== "connect");
      }
      if (offered !== ids.join()) {
        offered = ids.join();
        may.ticks.replaceChildren(...ids.map((id) => tickOf(id, words.chips[id] || cap(id), (each) => {
          draft.verbs = pressed(draft.verbs, each);
          may.fault("");
          told();
        })));
      }
    }
    function told() {
      const every = draft.kinds.includes("*");
      what.tick.checked = every;
      what.tick.disabled = !draft.reef || draft.reef === "*";
      for (const tick of what.ticks.querySelectorAll("input")) {
        tick.checked = every || draft.kinds.includes(tick.dataset.id);
        tick.disabled = every;
      }
      const all = draft.verbs.includes("*");
      may.tick.checked = all;
      for (const tick of may.ticks.querySelectorAll("input")) {
        const { id } = tick.dataset;
        const on = id === "see" ? draft.verbs.includes("list") && draft.verbs.includes("get") : draft.verbs.includes(id);
        // Everything is not connect, which only a rule that names it gives.
        tick.checked = on || (all && id !== "connect");
        tick.disabled = all && id !== "connect";
      }
      const whole = draft.reef && draft.kinds.length && draft.verbs.length;
      line.toggleAttribute("data-empty", !whole);
      line.textContent = whole ? words.says(ruleWords(draft, lang)) : words.notYet;
      say(wrong, "");
    }
    if (draft.reef) {
      reef.set(draft.reef);
    }
    drawKinds();
    drawVerbs();
    told();

    add.addEventListener("click", () => {
      const missing = [
        [draft.reef ? "" : words.needs.reef, (said) => mark(reef.box, said), reef.input],
        [!draft.reef || draft.kinds.length ? "" : words.needs.what, what.fault, what.box],
        [draft.verbs.length ? "" : words.needs.may, may.fault, may.box],
      ];
      missing.forEach(([said, fault]) => fault(said));
      const at = missing.find(([said]) => said);
      if (at) {
        const to = at[2].matches("input") ? at[2] : at[2].querySelector("input:not(:disabled)");
        to.focus();
        at[2].scrollIntoView({ block: "nearest" });
        return;
      }
      const rule = { reef: draft.reef, kinds: [...draft.kinds], verbs: [...draft.verbs] };
      if (rules.some((each, index) => index !== writing && exact(each) === exact(rule))) {
        say(wrong, words.twice);
        return;
      }
      // Saved as it was, it is the same rule.
      rules = before ? rules.map((each) => (each !== before ? each : exact(before) === exact(rule) ? before : rule)) : [...rules, rule];
      gone = null;
      say(error, "");
      shut();
      changed();
    });
    return {
      node, touched: () => JSON.stringify(draft) !== first || (!draft.reef && Boolean(reef.input.value.trim())),
      hold: () => {
        say(wrong, words.pending);
        add.focus();
        wrong.scrollIntoView({ block: "nearest" });
      },
    };
  }

  function draw() {
    // A role with no rule yet has the card open: there is nothing else to do here, but to undo the delete of its only one.
    if (!rules.length && !gone) {
      writing = 0;
    }
    card = null;
    count.textContent = words.count(rules.length);
    list.replaceChildren();
    const rows = rules.map((rule, index) => (writing === index ? null : itemOf(rule, index)));
    if (gone) {
      rows.splice(gone.index, 0, undoOf());
    }
    if (writing !== null) {
      card = editorOf();
    }
    list.append(...rows.map((row) => row || card.node), ...(writing === rules.length ? [card.node] : [moreOf()]));
  }
  draw();

  return {
    node, rules: () => [...rules], touched: () => Boolean(card && card.touched()),
    check: (quiet = false) => {
      if (card && card.touched()) {
        card.hold();
        return false;
      }
      say(error, rules.length ? "" : words.needs.rule);
      if (!rules.length && !quiet) {
        focus('input[name="reef"], [data-act="kinds-again"], [data-act="add-rule"]');
      }
      return rules.length > 0;
    },
  };
}
