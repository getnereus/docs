// Settings (#2951, the redesign #2942), the core's screen on the kit's Split: one setting is one row (its name, what it
// does, its value now), found by name in the filter, with chips for where it applies; the item beside the list shows its
// control. Its tabs come from the core (General and About) and from the Reefs: a Reef's screen placed in Settings
// (place "settings" in GET /v1/screens) is mounted as a tab with the same element contract, never as a destination.
// The route is #/settings/<tab>/<setting>. General holds the theme (theme.js), the language (app.js), the menu (nav.js)
// and the four the owner kept (prefs.js): each is kept in this browser, since no store holds them for the account yet.
// About reads what GET /v1/status and GET /v1/screens already answer. The pure part (the rows, the filter, the route)
// has a node test (test_settings.mjs); settingsScreen() draws it, with every text through textContent.

export const TEXT = {
  en: {
    general: "General", about: "About",
    groups: { appearance: "Appearance", lists: "Lists", time: "Time", portal: "Portal", reefs: "Reefs with a screen" },
    names: { theme: "Theme", language: "Language", menu: "Menu", density: "Density", first: "Open the first item", clock: "Clock", live: "Live updates", instance: "Instance", version: "Portal version" },
    lines: {
      theme: "Auto follows this device", language: "The language of the portal's words", menu: "Pinned open, or a rail of icons",
      density: "How tall each row is", first: "On a computer, a list opens with its first item chosen", clock: "How times are written",
      live: "Lists refresh while the screen is visible", instance: "The name and address of this Nereus", version: "The shell and the kit travel together",
    },
    options: { auto: "Auto", light: "Light", dark: "Dark", pinned: "Pinned", rail: "Rail", comfortable: "Comfortable", compact: "Compact", "12": "12 h", "24": "24 h" },
    on: "On", off: "Off",
    reef: (name) => `${name} Reef`,
    settings: (n) => (n === 1 ? "1 setting" : `${n} settings`),
    atDefaults: "all at their defaults",
    changed: (n) => (n === 1 ? "1 changed" : `${n} changed`),
    thisInstance: "This instance",
    chips: { all: "All", device: "This device", account: "Your account", portal: "Portal", reefs: "Reefs" },
    filter: "Filter settings",
    none: "No setting has that name.",
    nothingTitle: "No setting chosen",
    nothingLine: "Choose one in the list to see it here.",
    now: "Now", appliesTo: "Applies to", group: "Group", keptIn: "Kept in", thisBrowser: "this browser", details: "Details",
    scopes: { device: "This device", account: "Your account", portal: "Portal", reefs: "Reefs" },
    widen: "Use the whole width", narrow: "Show the list again", close: "Close",
    list: "Settings", item: "The setting chosen",
  },
  "pt-BR": {
    general: "Geral", about: "Sobre",
    groups: { appearance: "Aparência", lists: "Listas", time: "Horário", portal: "Portal", reefs: "Reefs com tela" },
    names: { theme: "Tema", language: "Idioma", menu: "Menu", density: "Densidade", first: "Abrir o primeiro item", clock: "Relógio", live: "Atualização ao vivo", instance: "Instância", version: "Versão do portal" },
    lines: {
      theme: "Automático segue este dispositivo", language: "O idioma das palavras do portal", menu: "Fixo aberto, ou uma faixa de ícones",
      density: "A altura de cada linha", first: "No computador, uma lista abre com o primeiro item escolhido", clock: "Como as horas são escritas",
      live: "As listas se atualizam enquanto a tela está visível", instance: "O nome e o endereço deste Nereus", version: "O shell e o kit andam juntos",
    },
    options: { auto: "Automático", light: "Claro", dark: "Escuro", pinned: "Fixo", rail: "Faixa", comfortable: "Confortável", compact: "Compacta", "12": "12 h", "24": "24 h" },
    on: "Ligado", off: "Desligado",
    reef: (name) => `Reef ${name}`,
    settings: (n) => (n === 1 ? "1 configuração" : `${n} configurações`),
    atDefaults: "todas no padrão",
    changed: (n) => (n === 1 ? "1 alterada" : `${n} alteradas`),
    thisInstance: "Esta instância",
    chips: { all: "Todas", device: "Este dispositivo", account: "Sua conta", portal: "Portal", reefs: "Reefs" },
    filter: "Filtrar configurações",
    none: "Nenhuma configuração tem esse nome.",
    nothingTitle: "Nenhuma configuração escolhida",
    nothingLine: "Escolha uma na lista para vê-la aqui.",
    now: "Agora", appliesTo: "Vale para", group: "Grupo", keptIn: "Guardada em", thisBrowser: "este navegador", details: "Detalhes",
    scopes: { device: "Este dispositivo", account: "Sua conta", portal: "Portal", reefs: "Reefs" },
    widen: "Usar a largura toda", narrow: "Mostrar a lista de novo", close: "Fechar",
    list: "Configurações", item: "A configuração escolhida",
  },
};

export const textOf = (lang) => TEXT[lang] ?? TEXT.en;

// The core's tabs; a Reef's settings tabs sit between them.
export const CORE_TABS = ["general", "about"];
const TABS_MOST = 6;
const LANGUAGES = [["en", "English"], ["pt-BR", "Português"]];
// The value each setting has on a first visit; the language is the person's own (the browser's) and never counts as changed.
const DEFAULTS = { theme: "auto", menu: "pinned", density: "comfortable", first: "on", clock: "", live: "on" };

// A tab's slug, as screens.js names a Reef's tab in a route.
const slug = (tab) => String(tab).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

// A theme's label: the portal's own words for the ones it has (Light, Dark), else the theme's name in the language, else its name.
const themeName = (theme, language, t) => t.options[theme.id] || (theme.names && theme.names[language]) || theme.name;

// The rows of General from the values now: { theme, themes, language, menu, density, first, clock, live }.
export function generalItems(values, t) {
  const choice = (id, group, options, chosen) => ({
    id, group: t.groups[group], name: t.names[id], line: t.lines[id], scope: "device",
    value: (options.find(([key]) => key === chosen) || options[0])[1],
    control: { type: "choice", options, chosen },
    changed: Object.hasOwn(DEFAULTS, id) && chosen !== DEFAULTS[id],
  });
  const onOff = (id, group, on) => ({
    id, group: t.groups[group], name: t.names[id], line: t.lines[id], scope: "device",
    value: on ? t.on : t.off, control: { type: "switch", on }, changed: !on,
  });
  const words = (keys) => keys.map((key) => [key, t.options[key]]);
  // Automatic and each theme of the list (theme.js, #3467): values.themes is window.nereusTheme.themes.
  const themes = values.themes || [];
  // The clock with none chosen is the language's own: 24 hours in pt-BR, 12 in English.
  const clock = values.clock || (values.language === "pt-BR" ? "24" : "12");
  return [
    choice("theme", "appearance", [["auto", t.options.auto], ...themes.map((theme) => [theme.id, themeName(theme, values.language, t)])], values.theme),
    choice("language", "appearance", LANGUAGES, values.language),
    choice("menu", "appearance", words(["pinned", "rail"]), values.menu),
    choice("density", "lists", words(["comfortable", "compact"]), values.density),
    onOff("first", "lists", values.first !== "off"),
    { ...choice("clock", "time", words(["12", "24"]), clock), changed: Boolean(values.clock) },
    onOff("live", "time", values.live !== "off"),
  ];
}

// How many settings moved from their default.
export function changedCount(items) {
  return items.filter((item) => item.changed).length;
}

// The rows of About: the instance (its alias, else its name, and the API's host), the portal's version (the core's, which
// the portal is released with) and each Reef with a screen, named as the menu names it, with its Nereid's version.
export function aboutItems({ status, screens, host }, t) {
  const installation = status && status.installation;
  const rows = status && Array.isArray(status.items) ? status.items : [];
  const versionOf = (reef) => {
    const found = rows.find((row) => row.reef === reef && row.version && row.version !== "-");
    return found ? found.version : "—";
  };
  const fact = (id, group, name, line, value) => ({ id, group: t.groups[group], name, line, value, scope: group, control: null, changed: false });
  const reefs = new Map();
  for (const item of Array.isArray(screens) ? screens : []) {
    if (!reefs.has(item.reef)) {
      reefs.set(item.reef, []);
    }
    reefs.get(item.reef).push(item.tab);
  }
  const titled = (reef) => reef.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
  return [
    fact("instance", "portal", t.names.instance, host || t.lines.instance, (installation && (installation.alias || installation.name)) || "—"),
    fact("version", "portal", t.names.version, t.lines.version, versionOf("core")),
    ...[...reefs].map(([reef, tabs]) => fact(`reef-${reef}`, "reefs", tabs.length === 1 ? tabs[0] : titled(reef), t.reef(reef), versionOf(reef))),
  ];
}

// The rows a filter by name and a chip leave.
export function visible(items, { search = "", chip = "all" } = {}) {
  const wanted = search.trim().toLowerCase();
  return items.filter((item) => (chip === "all" || item.scope === chip) && (!wanted || item.name.toLowerCase().includes(wanted)));
}

export function chipCounts(items, chips) {
  return Object.fromEntries(chips.map((chip) => [chip, visible(items, { chip }).length]));
}

// The tabs of the row: General, each Reef's settings tab in the order it came, then About; at most six.
export function tabsOf(reefs, t) {
  const middle = (Array.isArray(reefs) ? reefs : []).slice(0, TABS_MOST - CORE_TABS.length)
    .map((reef) => ({ id: slug(reef.tab), label: reef.label || reef.tab, reef }))
    .filter((tab, index, all) => tab.id && !CORE_TABS.includes(tab.id) && all.findIndex((other) => other.id === tab.id) === index);
  return [{ id: "general", label: t.general }, ...middle, { id: "about", label: t.about }];
}

// #/settings, #/settings/<tab> and #/settings/<tab>/<setting>: { tab, setting }, or null for any other hash.
export function routeOf(hash) {
  const found = /^#\/settings(?:\/([a-z0-9-]+)(?:\/([a-z0-9-]+))?\/?)?$/.exec(typeof hash === "string" ? hash : "");
  return found ? { tab: found[1] || "general", setting: found[2] || null } : null;
}

export function hashOf(tab, setting = null) {
  return `#/settings/${tab}${setting ? `/${setting}` : ""}`;
}

const CHIPS = { general: ["all", "device", "account"], about: ["all", "portal", "reefs"] };

// Draws Settings in its section and answers the shell as a screen does (ADR 0038's amendment): declared() is what it
// would send in nereus-heading (its tabs, the setting's name as the title, the back arrow of a narrow frame), and tab(id)
// and back() are what the shell calls. deps: doc, section, split (split.js), icon(name), lang(), values() (General's
// values now), set(id, value), about() ({ status, screens, host }), reefs() (the Reefs' settings tabs), mount(item, panel)
// (mounts a Reef's screen once), shown(panel, shown) (shows or hides a Reef's panel, telling its screen as screens.js
// does), changed() (the path and the tabs row follow).
export function settingsScreen(deps) {
  const { doc, section, split } = deps;
  const h = (tag, className, text) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined && text !== null) {
      node.textContent = text;
    }
    return node;
  };
  const state = { tab: "general", setting: null, closed: false, search: "", chip: "all" };
  const t = () => textOf(deps.lang());

  // The frame, drawn once: the list's pane, the item's pane, and a panel per Reef's tab beside it.
  const frameNode = h("div", "nk-split");
  frameNode.id = "set-split";
  frameNode.dataset.pane = "list";
  const list = h("section", "nk-pane-list");
  list.id = "set-list";
  const head = h("div", "nk-pane-head");
  const summary = h("div", "nk-pane-summary");
  summary.id = "set-summary";
  const dot = h("span", "nk-dot");
  dot.setAttribute("aria-hidden", "true");
  const summaryTitle = h("b");
  const summaryLine = h("span", "nk-pane-summary-line");
  summary.append(dot, summaryTitle, summaryLine);
  const find = h("label", "nk-find");
  find.setAttribute("role", "search");
  const findIcon = h("span", "nk-find-icon");
  findIcon.setAttribute("aria-hidden", "true");
  findIcon.append(deps.icon("search"));
  const input = h("input");
  input.type = "search";
  input.id = "set-find";
  input.autocomplete = "off";
  input.spellcheck = false;
  input.setAttribute("enterkeyhint", "search");
  find.append(findIcon, input);
  const chips = h("div", "nk-chips");
  chips.id = "set-chips";
  chips.setAttribute("role", "group");
  head.append(summary, find, chips);
  const rows = h("div", "nk-pane-rows");
  rows.id = "set-rows";
  list.append(head, rows);

  const one = h("section", "nk-pane-item");
  one.id = "set-one";
  const nothing = h("div", "nk-nothing");
  nothing.id = "set-nothing";
  const nothingIcon = h("span", "nk-nothing-icon");
  nothingIcon.setAttribute("aria-hidden", "true");
  nothingIcon.append(deps.icon("settings"));
  const nothingTitle = h("h2");
  const nothingLine = h("p");
  const nothingTiles = h("div", "nk-tiles");
  nothing.append(nothingIcon, nothingTitle, nothingLine, nothingTiles);
  const itemHead = h("header", "nk-item-head");
  itemHead.id = "set-head";
  const top = h("div", "nk-item-top");
  const tile = h("span", "nk-item-tile");
  tile.setAttribute("aria-hidden", "true");
  tile.append(deps.icon("settings"));
  const titles = h("div", "nk-item-titles");
  const title = h("h2", "nk-item-title");
  const name = h("span");
  name.id = "set-name";
  const value = h("span", "nk-item-state");
  value.id = "set-value";
  value.dataset.tone = "neutral";
  title.append(name, value);
  const line = h("p", "nk-item-line");
  line.id = "set-line";
  titles.append(title, line);
  const actions = h("div", "nk-item-actions");
  const widen = h("button", "nk-icon-action nk-item-widen");
  widen.type = "button";
  widen.id = "set-widen";
  widen.setAttribute("data-split-widen", "");
  widen.append(deps.icon("fullscreen"), deps.icon("fullscreen-exit"));
  const close = h("button", "nk-icon-action");
  close.type = "button";
  close.id = "set-close";
  close.setAttribute("data-split-close", "");
  close.append(deps.icon("close"));
  actions.append(widen, close);
  top.append(tile, titles, actions);
  const facts = h("dl", "nk-facts");
  facts.id = "set-facts";
  itemHead.append(top, facts);
  const body = h("div", "nk-item-body");
  body.id = "set-body";
  const main = h("div", "nk-item-main");
  const card = h("section", "nk-card");
  card.id = "set-card";
  const cardTitle = h("h3", "nk-card-title");
  const control = h("div", "nk-setting");
  control.id = "set-control";
  card.append(cardTitle, control);
  main.append(card);
  const side = h("aside", "nk-side");
  const detailsCard = h("section", "nk-card");
  const detailsTitle = h("h3", "nk-card-title");
  const details = h("dl", "nk-pairs");
  details.id = "set-details";
  detailsCard.append(detailsTitle, details);
  side.append(detailsCard);
  body.append(main, side);
  one.append(nothing, itemHead, body);
  frameNode.append(list, one);
  const reefPanels = h("div", "set-reefs");
  reefPanels.id = "set-reefs";
  section.replaceChildren(frameNode, reefPanels);

  const frame = split.splitFrame(frameNode, {
    words: () => ({ widen: t().widen, narrow: t().narrow }),
    onClose: () => {
      state.closed = true;
      leave();
    },
    onLayout: () => draw(),
  });

  const tabs = () => tabsOf(deps.reefs(), t());
  const currentTab = () => tabs().find((tab) => tab.id === state.tab) || tabs()[0];
  const items = () => (state.tab === "about" ? aboutItems(deps.about(), t()) : generalItems(deps.values(), t()));
  // The setting shown: the route's, else side by side the first row (Open the first item), which the route does not name.
  const shownId = (all, shown) => {
    if (state.setting && all.some((item) => item.id === state.setting)) {
      return state.setting;
    }
    return !state.closed && frame.first() && shown.length ? shown[0].id : null;
  };
  let picked = null;

  const go = (hash) => {
    if (doc.defaultView.location.hash === hash) {
      draw();
    } else {
      doc.defaultView.location.hash = hash;
    }
  };
  function leave() {
    state.setting = null;
    go(hashOf(state.tab));
  }

  const pair = (term, text) => {
    const box = h("div");
    box.append(h("dt", "", term), h("dd", "", text));
    return box;
  };
  const controlOf = (item) => {
    if (!item.control) {
      return null;
    }
    if (item.control.type === "switch") {
      const button = h("button", "nk-switch");
      button.type = "button";
      button.setAttribute("role", "switch");
      button.setAttribute("aria-checked", String(item.control.on));
      button.setAttribute("aria-label", item.name);
      button.dataset.set = item.id;
      button.addEventListener("click", () => deps.set(item.id, item.control.on ? "off" : "on"));
      return button;
    }
    const group = h("span", "segmented set-choice");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", item.name);
    for (const [key, word] of item.control.options) {
      const button = h("button", "", word);
      button.type = "button";
      button.dataset.set = item.id;
      button.dataset.value = key;
      button.setAttribute("aria-pressed", String(key === item.control.chosen));
      button.addEventListener("click", () => deps.set(item.id, key));
      group.append(button);
    }
    return group;
  };

  function drawList(all, shown, words) {
    const changed = changedCount(all);
    if (state.tab === "about") {
      // As the mockup: "This instance" and its name.
      summaryTitle.textContent = words.thisInstance;
      summaryLine.textContent = (all[0] && all[0].value) || "—";
    } else {
      summaryTitle.textContent = words.settings(all.length);
      summaryLine.textContent = changed ? words.changed(changed) : words.atDefaults;
    }
    input.setAttribute("aria-label", words.filter);
    input.placeholder = words.filter;
    const wanted = CHIPS[state.tab === "about" ? "about" : "general"];
    if (!wanted.includes(state.chip)) {
      state.chip = "all";
    }
    const counts = chipCounts(all, wanted);
    chips.setAttribute("aria-label", words.filter);
    chips.replaceChildren(...wanted.map((chip) => {
      const button = h("button", "nk-chip");
      button.type = "button";
      button.dataset.filter = chip;
      button.setAttribute("aria-pressed", String(chip === state.chip));
      button.append(h("span", "", words.chips[chip]), h("span", "nk-chip-count", String(counts[chip])));
      button.addEventListener("click", () => {
        state.chip = chip;
        draw();
      });
      return button;
    }));
    const groups = new Map();
    for (const item of shown) {
      if (!groups.has(item.group)) {
        groups.set(item.group, []);
      }
      groups.get(item.group).push(item);
    }
    const nodes = [];
    if (!shown.length) {
      nodes.push(h("p", "nk-pane-none", words.none));
    }
    for (const [group, members] of groups) {
      nodes.push(h("h3", "nk-group-title", `${group} · ${members.length}`));
      for (const item of members) {
        const row = h("button", "nk-pane-row");
        row.type = "button";
        row.dataset.setting = item.id;
        if (item.id === picked) {
          row.setAttribute("aria-current", "true");
        }
        const rowTile = h("span", "nk-pane-row-tile");
        rowTile.append(deps.icon("settings"));
        const mark = h("span", "nk-item-state", item.value);
        mark.dataset.tone = "neutral";
        const meta = h("span", "nk-pane-row-meta", item.line);
        meta.title = item.line;
        row.append(rowTile, h("span", "nk-pane-row-name", item.name), mark, meta);
        nodes.push(row);
      }
    }
    rows.replaceChildren(...nodes);
  }

  function drawItem(all, words) {
    const item = all.find((each) => each.id === picked);
    nothing.hidden = Boolean(item);
    itemHead.hidden = !item;
    body.hidden = !item;
    if (!item) {
      nothingTitle.textContent = words.nothingTitle;
      nothingLine.textContent = words.nothingLine;
      const wanted = CHIPS[state.tab === "about" ? "about" : "general"];
      const counts = chipCounts(all, wanted);
      nothingTiles.replaceChildren(...wanted.map((chip) => {
        const box = h("div", "nk-tile");
        box.append(h("span", "nk-tile-label", words.chips[chip]), h("b", "nk-tile-value", String(counts[chip])));
        return box;
      }));
      return;
    }
    name.textContent = item.name;
    value.textContent = item.value;
    line.textContent = item.line;
    close.setAttribute("aria-label", words.close);
    facts.replaceChildren(pair(words.now, item.value), pair(words.appliesTo, words.scopes[item.scope]));
    cardTitle.textContent = item.name;
    const text = h("div", "nk-setting-text");
    text.append(h("div", "nk-setting-label", item.name), h("div", "nk-setting-line", item.line));
    const made = controlOf(item);
    control.replaceChildren(text, ...(made ? [made] : []));
    detailsTitle.textContent = words.details;
    // The kit's pairs: dt and dd side by side, straight in the list.
    details.replaceChildren(
      ...[[words.appliesTo, words.scopes[item.scope]], [words.group, item.group], ...(item.control ? [[words.keptIn, words.thisBrowser]] : [])]
        .flatMap(([term, text]) => [h("dt", "", term), h("dd", "", text)]),
    );
  }

  function draw() {
    const words = t();
    const tab = currentTab();
    state.tab = tab.id;
    list.setAttribute("aria-label", words.list);
    one.setAttribute("aria-label", words.item);
    // A Reef's tab: its own screen in its panel, mounted on its first open; the core's frame steps aside.
    frameNode.hidden = Boolean(tab.reef);
    for (const panel of reefPanels.children) {
      deps.shown(panel, Boolean(tab.reef) && panel.dataset.panel === tab.reef.id);
    }
    if (tab.reef) {
      let panel = [...reefPanels.children].find((each) => each.dataset.panel === tab.reef.id);
      if (!panel) {
        panel = h("div");
        panel.dataset.panel = tab.reef.id;
        reefPanels.append(panel);
      }
      deps.shown(panel, true);
      deps.mount(tab.reef, panel);
      picked = null;
      deps.changed();
      return;
    }
    const all = items();
    const shown = visible(all, state);
    picked = shownId(all, shown);
    frame.set({ chosen: Boolean(picked) });
    drawList(all, shown, words);
    drawItem(all, words);
    deps.changed();
  }

  rows.addEventListener("click", (event) => {
    const row = event.target.closest("[data-setting]");
    if (!row) {
      return;
    }
    // A click on the chosen row leaves nothing chosen, as on every Split.
    if (row.dataset.setting === picked && frame.two()) {
      state.closed = true;
      leave();
      return;
    }
    state.closed = false;
    split.settle(one);
    go(hashOf(state.tab, row.dataset.setting));
  });
  input.addEventListener("input", () => {
    state.search = input.value;
    draw();
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && input.value) {
      event.preventDefault();
      input.value = "";
      state.search = "";
      draw();
    }
  });
  for (const type of ["nereus-prefs", "nereus-theme", "nereus-nav"]) {
    doc.addEventListener(type, () => !section.hidden && draw());
  }

  return {
    // The route asked for: its tab and setting.
    open(route) {
      if (route.tab !== state.tab) {
        state.closed = false;
        state.search = "";
        state.chip = "all";
        input.value = "";
      }
      state.tab = route.tab;
      state.setting = route.setting;
      if (route.setting) {
        state.closed = false;
      }
      draw();
    },
    redraw: () => !section.hidden && draw(),
    // Every setting of the core's tabs as the top bar's search finds it (#2953): its tab, its id, its name and its line.
    // A setting is a record a person can change: About's facts (a version, a Reef) have no control and are left out.
    records: () => [["general", generalItems(deps.values(), t())], ["about", aboutItems(deps.about(), t())]]
      .flatMap(([tab, found]) => found.filter((each) => each.control).map(({ id, name, line }) => ({ tab, id, name, line }))),
    // The Reef's screen shown in its tab, or null on a core tab.
    reef: () => currentTab().reef || null,
    // What Settings declares to the shell: its tabs, and the setting shown as the title, with the back arrow of a narrow frame.
    declared() {
      const tab = currentTab();
      const all = tab.reef ? [] : items();
      const item = all.find((each) => each.id === picked);
      const narrow = !frame.two();
      return {
        title: item ? item.name : "", back: "", arrow: Boolean(item) && narrow,
        tabs: tabs().map(({ id, label }) => ({ id, label, count: null })), tab: tab.id, actions: [], live: null,
      };
    },
    tab(id) {
      go(hashOf(id));
    },
    back() {
      leave();
    },
  };
}
