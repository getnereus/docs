// Preferences (#4373), the section of Your profile that Settings (#2951) became: General's settings in three cards and About in a
// fourth, one line each, the control at its end. General holds the theme (theme.js), the language (app.js), the menu (nav.js)
// and the ones prefs.js keeps: each is kept in this browser, since no store holds them for the account yet.
// About reads what GET /v1/status and GET /v1/screens already answer. A former address, #/settings/<tab>/<setting>, is read by
// addressOf(). The pure part (the rows, the address) has a node test (test_settings.mjs); preferences() draws it, with every
// text through textContent.

export const TEXT = {
  en: {
    about: "About", portal: "Portal", details: "Details", thisDevice: "This device",
    groups: { look: "Look", time: "Language and time", lists: "Lists and menu" },
    names: { theme: "Theme", language: "Language", menu: "Menu", density: "Density", first: "Open the first item", clock: "Clock", live: "Live updates", account: "Your account in the menu", instance: "Instance", version: "Portal version" },
    lines: {
      theme: "Auto follows this device", language: "The language of the portal's words", menu: "Pinned open, or hidden behind its button",
      density: "How tall each row is", first: "On a computer, a list opens with its first item chosen", clock: "How times are written",
      live: "Lists refresh while the screen is visible", account: "A small menu, or a bar with the theme and Settings", instance: "The name and address of this Nereus", version: "The shell and the kit travel together",
    },
    options: { auto: "Auto", light: "Light", dark: "Dark", pinned: "Pinned", away: "Hidden", comfortable: "Comfortable", compact: "Compact", bar: "Bar", "12": "12 h", "24": "24 h" },
    on: "On", off: "Off",
    reef: (name) => `${name} Reef`,
  },
  "pt-BR": {
    about: "Sobre", portal: "Portal", details: "Detalhes", thisDevice: "Este dispositivo",
    groups: { look: "Aparência", time: "Idioma e horário", lists: "Listas e menu" },
    names: { theme: "Tema", language: "Idioma", menu: "Menu", density: "Densidade", first: "Abrir o primeiro item", clock: "Relógio", live: "Atualização ao vivo", account: "Sua conta no menu", instance: "Instância", version: "Versão do portal" },
    lines: {
      theme: "Automático segue este dispositivo", language: "O idioma das palavras do portal", menu: "Fixo aberto, ou oculto atrás do botão",
      density: "A altura de cada linha", first: "No computador, uma lista abre com o primeiro item escolhido", clock: "Como as horas são escritas",
      live: "As listas se atualizam enquanto a tela está visível", account: "Um menu pequeno, ou uma barra com o tema e as Configurações", instance: "O nome e o endereço deste Nereus", version: "O shell e o kit andam juntos",
    },
    options: { auto: "Automático", light: "Claro", dark: "Escuro", pinned: "Fixo", away: "Oculto", comfortable: "Confortável", compact: "Compacta", bar: "Barra", "12": "12 h", "24": "24 h" },
    on: "Ligado", off: "Desligado",
    reef: (name) => `Reef ${name}`,
  },
};

export const textOf = (lang) => TEXT[lang] ?? TEXT.en;

const LANGUAGES = [["en", "English"], ["pt-BR", "Português"]];

// A theme's label: the portal's own words for the ones it has (Light, Dark), else the theme's name in the language, else its name.
const themeName = (theme, language, t) => t.options[theme.id] || (theme.names && theme.names[language]) || theme.name;

// The rows of General from the values now: { theme, themes, language, menu, density, first, clock, live, account, place }. A phone's bar of destinations (place, nav.js)
// has no foot, so no setting for the account in it.
export function generalItems(values, t) {
  const choice = (id, group, options, chosen) => ({
    id, group: t.groups[group], name: t.names[id], line: t.lines[id],
    value: (options.find(([key]) => key === chosen) || options[0])[1],
    control: { type: "choice", options, chosen },
  });
  const onOff = (id, group, on) => ({ id, group: t.groups[group], name: t.names[id], line: t.lines[id], value: on ? t.on : t.off, control: { type: "switch", on } });
  const words = (keys) => keys.map((key) => [key, t.options[key]]);
  // Automatic and each theme of the list (theme.js, #3467): values.themes is window.nereusTheme.themes.
  const themes = values.themes || [];
  // The clock with none chosen is the language's own: 24 hours in pt-BR, 12 in English.
  const clock = values.clock || (values.language === "pt-BR" ? "24" : "12");
  return [
    choice("theme", "look", [["auto", t.options.auto], ...themes.map((theme) => [theme.id, themeName(theme, values.language, t)])], values.theme),
    choice("density", "look", words(["comfortable", "compact"]), values.density),
    choice("language", "time", LANGUAGES, values.language),
    choice("clock", "time", words(["12", "24"]), clock),
    onOff("first", "lists", values.first !== "off"),
    onOff("live", "lists", values.live !== "off"),
    choice("menu", "lists", words(["pinned", "away"]), values.menu),
    ...(values.place === "bar" ? [] : [choice("account", "lists", [["menu", t.names.menu], ["bar", t.options.bar]], values.account)]),
  ];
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
  const fact = (id, name, line, value) => ({ id, name, line, value });
  const reefs = new Map();
  for (const item of Array.isArray(screens) ? screens : []) {
    if (!reefs.has(item.reef)) {
      reefs.set(item.reef, []);
    }
    reefs.get(item.reef).push(item.tab);
  }
  const titled = (reef) => reef.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
  return [
    fact("instance", t.names.instance, host || t.lines.instance, (installation && (installation.alias || installation.name)) || "—"),
    fact("version", t.names.version, t.lines.version, versionOf("core")),
    ...[...reefs].map(([reef, tabs]) => fact(`reef-${reef}`, tabs.length === 1 ? tabs[0] : titled(reef), t.reef(reef), versionOf(reef))),
  ];
}

// What a former address of Settings names (#4373): the section of the profile that has it now and the setting there, or null for any
// other hash. General and About are Preferences; a Reef's tab is a section under its own name.
export function addressOf(hash) {
  const found = /^#\/settings(?:\/([a-z0-9-]+)(?:\/([a-z0-9-]+))?)?\/?$/.exec(typeof hash === "string" ? hash : "");
  if (!found) {
    return null;
  }
  const [, tab = "general", item = null] = found;
  if (tab === "about") {
    // The instance is named on About's own line.
    return { section: "preferences", item: item && item !== "instance" ? item : "about" };
  }
  return { section: tab === "general" ? "preferences" : tab, item };
}

// What the top bar's search finds (#2953): each setting, and About, by its name.
export function recordsOf(values, t) {
  return [...generalItems(values, t).map(({ id, name }) => ({ id, name })), { id: "about", name: t.about }];
}

// What the hub's row says of Preferences.
export function lookOf(values, t) {
  const value = (id) => generalItems(values, t).find((item) => item.id === id).value;
  return { theme: value("theme"), language: value("language") };
}

// The section's cards. deps: doc, lang(), values() (General's values now), set(id, value), about() ({ status, screens, host }).
export function preferences(deps) {
  const { doc } = deps;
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
  const t = () => textOf(deps.lang());
  // The versions of the Reefs, folded until asked for.
  let open = false;

  const controlOf = (item) => {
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
    const group = h("span", "nk-segmented");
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
  const card = (id, title, note) => {
    const box = h("section", "nk-card nk-settings");
    box.id = id;
    const name = h("h3", "nk-card-title", title);
    if (note) {
      const chip = h("span", "nk-state-chip", note);
      chip.dataset.tone = "quiet";
      name.append(chip);
    }
    box.append(name);
    return box;
  };
  const line = (item, title, under, control) => {
    const row = h("div", "nk-setting");
    row.dataset.item = item;
    const text = h("div", "nk-setting-text");
    text.append(h("div", "nk-setting-label", title), h("div", "nk-setting-line", under));
    row.append(text, ...(control ? [control] : []));
    return row;
  };

  function aboutCard(words) {
    const [instance, version, ...reefs] = aboutItems(deps.about(), words);
    const box = card("profile-about", words.about);
    const more = h("button", "nk-button", words.details);
    more.type = "button";
    more.id = "profile-versions";
    more.dataset.variant = "text";
    more.setAttribute("aria-expanded", String(open));
    more.setAttribute("aria-controls", "profile-reef-versions");
    const list = h("div", "set-versions");
    list.id = "profile-reef-versions";
    list.hidden = !open;
    list.append(...reefs.map((reef) => line(reef.id, reef.name, `${reef.line} · ${reef.value}`)));
    more.addEventListener("click", () => {
      open = !open;
      list.hidden = !open;
      more.setAttribute("aria-expanded", String(open));
    });
    const place = [instance.value, deps.about().host].filter((text) => text && text !== "—").join(" · ");
    box.append(line("version", `${words.portal} ${version.value}`, place, reefs.length ? more : null), list);
    return box;
  }

  return {
    // The cards; item is the setting an address names: a Reef's version opens the list it is in.
    draw(item = null) {
      const words = t();
      open = open || String(item).startsWith("reef-");
      const cards = new Map();
      for (const setting of generalItems(deps.values(), words)) {
        if (!cards.has(setting.group)) {
          cards.set(setting.group, card(`profile-set-${cards.size + 1}`, setting.group, words.thisDevice));
        }
        cards.get(setting.group).append(line(setting.id, setting.name, setting.line, controlOf(setting)));
      }
      return [...cards.values(), aboutCard(words)];
    },
    look: () => lookOf(deps.values(), t()),
    records: () => recordsOf(deps.values(), t()),
  };
}
