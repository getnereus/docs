// Your profile (#2952, the journey #2942): the page in place of the account sheet, opened from the account at the menu's foot (the
// avatar in the top bar on a phone) at #/profile. Its tabs come from the core (Profile) and from the Reefs: a Reef's screen placed
// in the profile (place "profile" in GET /v1/screens, the webpush Reef's Devices) is mounted as a tab with the same element
// contract, as Settings mounts its Reefs' tabs. Profile is cards in as many columns as fit (the profile's own layout, not a kit
// frame): You (the name, the e-mail, the role and the groups), This session (how the person signed in, the instance, the CLI's
// sign-in command drawn as a terminal with its copy button, Install the portal while the browser offers it, #2894, Sign out)
// and More (Devices, and Settings on a phone, whose menu has no foot). Every text reaches the page through textContent; the pure part has a node test (test_profile.mjs).

export const TEXT = {
  en: {
    profile: "Profile", you: "You", admin: "Admin", noGroup: "No group",
    thisSession: "This session", signedInWith: "Signed in with", issuerOnly: "The instance's login",
    install: "Install the portal", installLine: "Opens in a window of its own", installAction: "Install",
    signOutTitle: "Sign out of this device", signOutLine: "Other devices stay signed in", signOut: "Sign out",
    comment: "# sign the CLI in to this instance", copy: "Copy the login command", copied: "Copied",
    more: "More", devices: "Devices", devicesLine: "Every device you use the portal on, and its notifications",
    settings: "Settings", settingsLine: "Theme, language, menu and lists", open: "Open",
    cards: "Your profile",
  },
  "pt-BR": {
    profile: "Perfil", you: "Você", admin: "Admin", noGroup: "Nenhum grupo",
    thisSession: "Esta sessão", signedInWith: "Entrou com", issuerOnly: "O login da instância",
    install: "Instalar o portal", installLine: "Abre numa janela própria", installAction: "Instalar",
    signOutTitle: "Sair deste dispositivo", signOutLine: "Os outros dispositivos continuam conectados", signOut: "Sair",
    comment: "# entre com a CLI nesta instância", copy: "Copiar o comando de login", copied: "Copiado",
    more: "Mais", devices: "Dispositivos", devicesLine: "Cada dispositivo em que você usa o portal, e as notificações dele",
    settings: "Configurações", settingsLine: "Tema, idioma, menu e listas", open: "Abrir",
    cards: "Seu perfil",
  },
};

export const textOf = (lang) => TEXT[lang] ?? TEXT.en;

const TABS_MOST = 6;
const slug = (tab) => String(tab).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

// #/profile and #/profile/<tab>: { tab }, or null for any other hash.
export function routeOf(hash) {
  const found = /^#\/profile(?:\/([a-z0-9-]+))?\/?$/.exec(typeof hash === "string" ? hash : "");
  return found ? { tab: found[1] || "profile" } : null;
}

export function hashOf(tab) {
  return tab && tab !== "profile" ? `#/profile/${tab}` : "#/profile";
}

// The tabs of the row: Profile, then each Reef's tab placed in the profile in the order it came; at most six.
export function tabsOf(reefs, t) {
  const reefTabs = (Array.isArray(reefs) ? reefs : [])
    .map((reef) => ({ id: slug(reef.tab), label: reef.label || reef.tab, reef }))
    .filter((tab, index, all) => tab.id && tab.id !== "profile" && all.findIndex((other) => other.id === tab.id) === index)
    .slice(0, TABS_MOST - 1);
  return [{ id: "profile", label: t.profile }, ...reefTabs];
}

// The CLI's sign-in command as a terminal (docs/agent/decks.md, "Commands on screen"): a comment line, then the command with
// the address on a line of its own, so it never scrolls sideways on a phone. Each line is a list of [class, text]: c the comment,
// p the prompt, n nereus, v the verb, a the value. Empty when the instance has no address.
export function loginLines(login, t) {
  const found = /^nereus (\S+) (\S+)$/.exec(typeof login === "string" ? login : "");
  if (!found) {
    return [];
  }
  return [
    [["c", t.comment]],
    [["p", "$ "], ["n", "nereus "], ["v", found[1]], ["", " \\"]],
    [["", "    "], ["a", found[2]]],
  ];
}

// The focus inside the cards, as a selector that finds the same control after they are drawn again (the install offer changes while
// someone is on a button): its id, else the data attribute that names its action; null when the focus is elsewhere.
function focusKey(cards, active) {
  if (!active || !cards.contains(active)) {
    return null;
  }
  if (active.id) {
    return `#${active.id}`;
  }
  for (const name of ["data-install", "data-action", "data-open"]) {
    if (active.hasAttribute(name)) {
      return `[${name}="${active.getAttribute(name)}"]`;
    }
  }
  return null;
}

// The focus back on the control's new counterpart; Sign out when it is gone (the Install row, once the person has chosen).
function giveFocusBack(cards, key) {
  if (key) {
    const target = cards.querySelector(key) || cards.querySelector("#profile-signout button");
    if (target) {
      target.focus();
    }
  }
}

// Draws the profile in its section and answers the shell as a screen does (ADR 0038's amendment): declared() is what it would
// send in nereus-heading (its tabs), and tab(id) is what the shell calls. deps: doc, section, icon(name), lang(), person()
// ({ name, email, face, admin, groups }), session() ({ via, host, instance, instanceHost, login }), reefs() (the Reefs' profile
// tabs), mount(item, panel), shown(panel, shown), settings() (opens Settings), changed() (the path and the tabs row follow),
// install (install.js's window.nereusInstall, or null: offered() and install()).
export function profileScreen(deps) {
  const { doc, section } = deps;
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
  const state = { tab: "profile" };
  const t = () => textOf(deps.lang());

  const cards = h("div", "profile-cards");
  cards.id = "profile-cards";
  const reefPanels = h("div", "profile-reefs");
  reefPanels.id = "profile-reefs";
  section.replaceChildren(cards, reefPanels);

  const card = (id, title) => {
    const box = h("section", "nk-card profile-card");
    box.id = id;
    box.append(h("h3", "nk-card-title", title));
    return box;
  };
  // One line of a card: a title and a line under it, and an optional control at its end (the kit's setting).
  const line = (title, under, control, id) => {
    const row = h("div", "nk-setting");
    if (id) {
      row.id = id;
    }
    const text = h("div", "nk-setting-text");
    text.append(h("div", "nk-setting-label", title));
    if (under) {
      text.append(h("div", "nk-setting-line", under));
    }
    row.append(text, ...(control ? [control] : []));
    return row;
  };
  const button = (label, extra = {}) => {
    const node = h("button", "nk-button", label);
    node.type = "button";
    for (const [key, value] of Object.entries(extra)) {
      node.setAttribute(key, value);
    }
    return node;
  };

  function youCard(words) {
    const person = deps.person();
    const box = card("profile-you", words.you);
    const who = h("div", "profile-who");
    const face = h("span", "avatar-face avatar-large profile-face", person.face);
    face.setAttribute("aria-hidden", "true");
    const names = h("div", "profile-names");
    names.append(h("b", "profile-name", person.name));
    if (person.email) {
      names.append(h("span", "profile-email", person.email));
    }
    who.append(face, names);
    const chips = h("div", "nk-chips profile-chips");
    chips.id = "profile-chips";
    if (person.admin) {
      const role = h("span", "nk-chip profile-role", words.admin);
      role.id = "profile-role";
      chips.append(role);
    }
    for (const group of person.groups) {
      chips.append(h("span", "nk-chip", group));
    }
    if (!person.groups.length) {
      chips.append(h("span", "profile-none", words.noGroup));
    }
    box.append(who, chips);
    return box;
  }

  function terminal(words, login) {
    const lines = loginLines(login, words);
    const box = h("div", "profile-term");
    box.id = "profile-term";
    const bar = h("div", "profile-term-bar");
    for (let dot = 0; dot < 3; dot += 1) {
      bar.append(h("i"));
    }
    bar.append(h("span", "", "~"));
    const copy = h("button", "profile-term-copy");
    copy.type = "button";
    copy.id = "profile-copy";
    copy.setAttribute("aria-label", words.copy);
    copy.append(deps.icon("copy"));
    copy.addEventListener("click", () => {
      const clip = doc.defaultView.navigator.clipboard;
      Promise.resolve(clip && clip.writeText(login)).then(() => {
        copy.setAttribute("aria-label", t().copied);
        copy.dataset.copied = "true";
        doc.defaultView.setTimeout(() => {
          copy.setAttribute("aria-label", t().copy);
          delete copy.dataset.copied;
        }, 2000);
      }).catch(() => {});
    });
    bar.append(copy);
    const pre = h("pre");
    const code = h("code");
    code.id = "profile-command";
    lines.forEach((parts, index) => {
      if (index) {
        code.append("\n");
      }
      for (const [kind, text] of parts) {
        code.append(kind ? h("span", `term-${kind}`, text) : text);
      }
    });
    pre.append(code);
    box.append(bar, pre);
    return box;
  }

  function sessionCard(words) {
    const session = deps.session();
    const box = card("profile-session", words.thisSession);
    box.append(line(session.via ? `${words.signedInWith} ${session.via}` : words.issuerOnly, session.host, null, "profile-via"));
    box.append(line(session.instance || "—", session.instanceHost || "", null, "profile-instance"));
    if (session.login) {
      box.append(terminal(words, session.login));
    }
    // Install the portal (#2894): only while the browser offers it (install.js, window.nereusInstall), never on its own.
    if (deps.install && deps.install.offered()) {
      const install = button(words.installAction, { "data-install": "" });
      install.addEventListener("click", () => deps.install.install());
      box.append(line(words.install, words.installLine, install, "profile-install"));
    }
    box.append(line(words.signOutTitle, words.signOutLine, button(words.signOut, { "data-action": "signout", "data-tone": "error" }), "profile-signout"));
    return box;
  }

  function moreCard(words) {
    const box = card("profile-more", words.more);
    const devices = tabsOf(deps.reefs(), words).find((tab) => tab.reef);
    if (devices) {
      const open = button(words.open, { "data-open": devices.id });
      open.addEventListener("click", () => go(hashOf(devices.id)));
      box.append(line(devices.label, words.devicesLine, open, "profile-devices"));
    }
    // A phone with the bar at the bottom has no menu foot: its way to Settings (#2951) is here; from 600 px, and in a phone's
    // drawer (#3040), the gear at the menu's foot is (CSS hides this line from 600 px).
    const settings = button(words.open, { "data-open": "settings" });
    settings.addEventListener("click", () => deps.settings());
    const row = line(words.settings, words.settingsLine, settings, "profile-settings");
    box.append(row);
    return box;
  }

  const go = (hash) => {
    if (doc.defaultView.location.hash === hash) {
      draw();
    } else {
      doc.defaultView.location.hash = hash;
    }
  };

  const tabs = () => tabsOf(deps.reefs(), t());
  const currentTab = () => tabs().find((tab) => tab.id === state.tab) || tabs()[0];

  function draw() {
    const words = t();
    // The route's tab stays asked for until it exists: a Reef's tab arrives with GET /v1/screens, after the first draw.
    const tab = currentTab();
    cards.hidden = Boolean(tab.reef);
    cards.setAttribute("aria-label", words.cards);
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
    } else {
      const held = focusKey(cards, doc.activeElement);
      cards.replaceChildren(youCard(words), sessionCard(words), moreCard(words));
      giveFocusBack(cards, held);
    }
    deps.changed();
  }

  return {
    open(route) {
      state.tab = route.tab;
      draw();
    },
    redraw: () => !section.hidden && draw(),
    // The Reef's screen shown in its tab, or null on Profile.
    reef: () => currentTab().reef || null,
    // What the profile declares to the shell: its tabs; Profile has no item, no actions and no live state.
    declared() {
      const tab = currentTab();
      return { title: "", back: "", arrow: false, tabs: tabs().map(({ id, label }) => ({ id, label, count: null })), tab: tab.id, actions: [], live: null };
    },
    tab(id) {
      go(hashOf(id));
    },
    back() {},
  };
}
