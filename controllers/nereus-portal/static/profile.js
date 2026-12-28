// Your profile (#2952), a hub since #4373 (the mockup docs/specs/portal-pattern/your-profile.html, layout C): the kit's Split at
// #/profile, a row per section at the left, each saying where things stand, and the section beside it, or in its place on one pane.
// The sections are the core's (You, Sign-in and security, Access, Devices and keys, Preferences) and the Reefs': a Reef's screen placed
// in the profile or in Settings (place "profile" or "settings" in GET /v1/screens) is a section of its own, in the order it came, but for the one named Devices, which joins the
// Machines (machines.js) in Devices and keys. A Reef's screen says its row's summary in its nereus-heading (screens.js). A summary
// says only what was read: reading and a failed read are said, never a zero. Every text reaches the page through textContent; the pure
// part has a node test (test_profile.mjs).

import { formatCommand, tokensOf } from "./actions.js";
import { itemHeader } from "./item-header.js";
import { addressOf } from "./settings.js";

export const TEXT = {
  en: {
    hub: "Your profile", reading: "Reading…", failed: "Could not be read", notRead: (what) => `${what} not read`,
    you: "You", "sign-in": "Sign-in and security", access: "Access", devices: "Devices and keys", preferences: "Preferences",
    name: "Name", email: "E-mail", username: "Username", instance: "This instance",
    linked: (n, all) => `${n} of ${all} ways to sign in linked`,
    role: "Your role", admin: "Administrator", adminLine: "You administer this whole instance", noRole: "Not an administrator",
    roleUnread: "Your role could not be read",
    places: "Organizations and teams", placesName: "Organizations", organization: "Organization", organizations: (n) => (n === 0 ? "No Organization" : n === 1 ? "1 Organization" : `${n} Organizations`),
    teams: (n) => (n === 1 ? "1 team" : `${n} teams`), teamOf: (owner) => `Team of ${owner}`, placesLine: "Where you belong, and as what", noPlace: "You are in no Organization yet", placesUnread: "Your Organizations could not be read", noUser: "This sign-in has no user, so it is in no Organization",
    groups: "Groups of the login", groupsLine: "Read from the login each time you sign in", noGroup: "No group",
    machines: (n) => (n === 0 ? "No machine" : n === 1 ? "1 machine" : `${n} machines`), machinesName: "Machines", noMachines: "No access to machines",
    thisSession: "This session", signedInWith: "Signed in with", issuerOnly: "The instance's login",
    install: "Install the portal", installLine: "Opens in a window of its own", installAction: "Install",
    signOutCard: "Sign out", signOutTitle: "This device", signOutLine: "Other devices stay signed in", signOut: "Sign out",
    comment: "# sign the CLI in to this instance", copy: "Copy the login command", copied: "Copied",
    theme: (name) => `${name} theme`,
  },
  "pt-BR": {
    hub: "Seu perfil", reading: "Lendo…", failed: "Não foi possível ler", notRead: (what) => `${what}: não foi possível ler`,
    you: "Você", "sign-in": "Entrada e segurança", access: "Acesso", devices: "Dispositivos e chaves", preferences: "Preferências",
    name: "Nome", email: "E-mail", username: "Nome de usuário", instance: "Esta instância",
    linked: (n, all) => `${n} de ${all} formas de entrar vinculadas`,
    role: "Seu papel", admin: "Administrador", adminLine: "Você administra esta instância inteira", noRole: "Você não administra esta instância",
    roleUnread: "Não foi possível ler o seu papel",
    places: "Organizações e times", placesName: "Organizações", organization: "Organização", organizations: (n) => (n === 0 ? "Nenhuma Organização" : n === 1 ? "1 Organização" : `${n} Organizações`),
    teams: (n) => (n === 1 ? "1 time" : `${n} times`), teamOf: (owner) => `Time de ${owner}`, placesLine: "Onde você está, e em que posição", noPlace: "Você ainda não está em nenhuma Organização", placesUnread: "Não foi possível ler as suas Organizações", noUser: "Este login não tem usuário, então não está em nenhuma Organização",
    groups: "Grupos do login", groupsLine: "Lidos do login cada vez que você entra", noGroup: "Nenhum grupo",
    machines: (n) => (n === 0 ? "Nenhuma máquina" : n === 1 ? "1 máquina" : `${n} máquinas`), machinesName: "Máquinas", noMachines: "Sem acesso a máquinas",
    thisSession: "Esta sessão", signedInWith: "Entrou com", issuerOnly: "O login da instância",
    install: "Instalar o portal", installLine: "Abre numa janela própria", installAction: "Instalar",
    signOutCard: "Sair", signOutTitle: "Este dispositivo", signOutLine: "Os outros dispositivos continuam conectados", signOut: "Sair",
    comment: "# entre com a CLI nesta instância", copy: "Copiar o comando de login", copied: "Copiado",
    theme: (name) => `Tema ${name.toLowerCase()}`,
  },
};

export const textOf = (lang) => TEXT[lang] ?? TEXT.en;

const ICONS = { you: "me", "sign-in": "lock", access: "shield", devices: "laptop", preferences: "settings" };
// The names of an address no Reef's section takes: the core's own, and those of the former tabs of the profile and of Settings.
const RESERVED = [...Object.keys(ICONS), "profile", "machines", "general", "about"];
const slug = (tab) => String(tab).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

// #/profile, #/profile/<section> and #/profile/<section>/<item>: { section, item }, or null for any other hash. The addresses of the
// tabs before the hub lead to the section that holds what they showed.
export function routeOf(hash) {
  const found = /^#\/profile(?:\/([a-z0-9-]+)(?:\/([a-z0-9-]+))?)?\/?$/.exec(typeof hash === "string" ? hash : "");
  if (!found) {
    return addressOf(hash);
  }
  const [, section = null, item = null] = found;
  if (section === "machines") {
    return { section: "devices", item: "machines" };
  }
  return { section: section === "profile" ? null : section, item };
}

export function hashOf(section = null, item = null) {
  return `#/profile${section ? `/${section}${item ? `/${item}` : ""}` : ""}`;
}

// The hub's rows: { id, title, icon, reefs (the Reefs' screens the section holds) }, the core's in their order, each other Reef's
// before Preferences.
export function sectionsOf(reefs, t) {
  const core = (id) => ({ id, title: t[id], icon: ICONS[id], reefs: [] });
  const sections = [core("you"), core("sign-in"), core("access"), core("devices")];
  const taken = (id) => RESERVED.includes(id) || sections.some((each) => each.id === id);
  for (const reef of Array.isArray(reefs) ? reefs : []) {
    const own = slug(reef.tab);
    if (own === "devices" && reef.place !== "settings") {
      sections.find((each) => each.id === own).reefs.push(reef);
      continue;
    }
    const id = taken(own) ? slug(`${reef.reef}-${reef.tab}`) : own;
    if (id && !taken(id)) {
      sections.push({ id, title: reef.label || reef.tab, icon: reef.icon || "default", reefs: [reef] });
    }
  }
  return [...sections, core("preferences")];
}

// One line from what several reads said, each { name, text } or { name, state }: reading until all answered, and a part whose
// read failed says so beside the others.
export function joined(parts, t) {
  if (parts.some((part) => part.state === "reading")) {
    return { state: "reading" };
  }
  if (parts.length && parts.every((part) => part.state === "failed")) {
    return { state: "failed" };
  }
  return { text: parts.map((part) => (part.state === "failed" ? t.notRead(part.name) : part.text)).filter(Boolean).join(" · ") };
}

// The person's Organizations and their teams, from GET /v1/me: null when it did not say, [] for none.
export function placesOf(person) {
  if (!person || !Array.isArray(person.organizations)) {
    return null;
  }
  return person.organizations.filter((each) => each && each.id).map((each) => ({
    name: String(each.name || each.id),
    teams: (Array.isArray(each.teams) ? each.teams : []).filter((team) => team && team.name).map((team) => ({ name: String(team.name), owner: String((team.owner && team.owner.name) || each.name || each.id),
      // The person's own positions there (#4377), as the Members have them: none when the API gives none.
      positions: (Array.isArray(team.positions) ? team.positions : []).filter((position) => position && typeof position === "string") })),
  }));
}

// What Access's row says of the person ({ administrator, user, organizations } as GET /v1/me gives them).
export function accessSummary(person, t) {
  const places = placesOf(person);
  const teams = (places || []).reduce((sum, each) => sum + each.teams.length, 0);
  const parts = [
    ...(person.administrator === true ? [{ text: t.admin }] : person.administrator === false ? [] : [{ name: t.role, state: "failed" }]),
    ...(places ? [{ text: t.organizations(places.length) }, ...(teams ? [{ text: t.teams(teams) }] : [])]
      : person.user === null ? (person.administrator === false ? [{ text: t.noRole }] : []) : [{ name: t.placesName, state: "failed" }]),
  ];
  return joined(parts, t);
}

// The CLI's sign-in command as a terminal (docs/agent/decks.md, "Commands on screen"): a comment line, then the command as
// actions.js's formatCommand writes it (#3410), the text the terminal shows and Copy copies. Empty when the instance has no address.
export function loginText(login, t) {
  const typed = formatCommand(login);
  return typed ? `${t.comment}\n${typed}` : "";
}

// The focus inside the cards, so that the same control has it after they are drawn again (the install offer changes while someone is
// on a button): a selector (its id, else the data attribute that names its action) and the card it is in; null when it is elsewhere.
function focusOf(cards, active) {
  if (!active || !cards.contains(active)) {
    return null;
  }
  const card = active.closest("section[id]");
  const name = ["data-install", "data-action", "data-sign-in", "data-machine", "data-set"].find((each) => active.hasAttribute(each));
  const value = active.dataset.value ? `[data-value="${CSS.escape(active.dataset.value)}"]` : "";
  return { control: active.id ? `#${active.id}` : name ? `[${name}="${CSS.escape(active.getAttribute(name))}"]${value}` : "", card: card ? `#${card.id}` : "" };
}

// The focus back on the control's new counterpart; on its card when it is gone (Install, once the person has chosen).
function giveFocusBack(cards, held) {
  if (!held) {
    return;
  }
  const target = (held.control && cards.querySelector(held.control)) || (held.card && cards.querySelector(held.card));
  if (target) {
    // A card or a line, drawn again, takes the focus only when told it may.
    if (!target.matches(":is(button, a, input, select, textarea, [tabindex])")) {
      target.tabIndex = -1;
    }
    target.focus({ preventScroll: true });
  }
}

// Draws the profile in its section and answers the shell as a screen does (ADR 0038's amendment): declared() is what it would
// send in nereus-heading (the section shown, as an item beside its list), and back() is what the shell calls. deps: doc, section, split
// (split.js), icon(name), lang(), person() ({ name, email, username, face, administrator, user, organizations, groups }), session()
// ({ via, account, host, instance, instanceHost, login }), reefs() (the Reefs' screens placed in the profile), mount(item, panel), shown(panel,
// shown), said(item) (what that screen says of its row: { text }, { state } or null), preferences
// (settings.js's cards: draw(item) and look()), trail (back.js's stack), arrow() (the shell's way back, which takes the focus), changed() (the path follows), install (install.js's window.nereusInstall, or null: offered() and install()), signIns
// and machines (sign-ins.js's and machines.js's cards: open(), draw() and summary()), signOut (sign-out.js's row: row() and wire(button)).
export function profileScreen(deps) {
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
  const state = { section: null, item: null, drawn: null };
  const t = () => textOf(deps.lang());

  const frameNode = h("div", "nk-split");
  frameNode.id = "profile-split";
  frameNode.dataset.pane = "list";
  const list = h("section", "nk-pane-list");
  list.id = "profile-hub";
  const who = h("div", "profile-who");
  who.id = "profile-who";
  const rows = h("div", "nk-pane-rows");
  rows.id = "profile-rows";
  list.append(who, rows);
  const one = h("section", "nk-pane-item");
  one.id = "profile-one";
  const header = itemHeader(doc, { icon: deps.icon, ids: { head: "profile-head", name: "profile-title" } });
  header.line.hidden = true;
  header.facts.hidden = true;
  const body = h("div", "nk-item-body");
  const main = h("div", "nk-item-main");
  // The Reefs' screens of the section, then the core's cards.
  const reefPanels = h("div", "profile-reefs");
  reefPanels.id = "profile-reefs";
  const cards = h("div", "nk-item-main profile-cards");
  cards.id = "profile-cards";
  main.append(reefPanels, cards);
  body.append(main);
  one.append(header.head, body);
  frameNode.append(list, one);
  section.replaceChildren(frameNode);
  const frame = split.splitFrame(frameNode, { words: () => ({ widen: "", narrow: "" }), onClose: () => back(), onLayout: () => draw() });

  const card = (id, title) => {
    const box = h("section", "nk-card nk-settings");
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

  function drawWho(words) {
    const person = deps.person();
    const { instance } = deps.session();
    const face = h("span", "avatar-face avatar-large profile-face", person.face);
    face.setAttribute("aria-hidden", "true");
    const names = h("div", "profile-names");
    names.append(h("b", "profile-name", person.name));
    for (const text of [person.email, [person.administrator === true ? words.admin : "", instance].filter(Boolean).join(" · ")]) {
      if (text) {
        names.append(h("span", "profile-email", text));
      }
    }
    who.replaceChildren(face, names);
  }

  function youCards(words) {
    const person = deps.person();
    const box = card("profile-you", words.you);
    for (const [id, title, text] of [["name", words.name, person.name], ["email", words.email, person.email], ["username", words.username, person.username]]) {
      if (text) {
        box.append(line(title, text, null, `profile-you-${id}`));
      }
    }
    const { instance, instanceHost } = deps.session();
    const place = card("profile-place", words.instance);
    place.append(line(instance || "—", instanceHost || "", null, "profile-instance"));
    // Install the portal (#2894): only while the browser offers it (install.js, window.nereusInstall), never on its own.
    if (deps.install && deps.install.offered()) {
      const install = button(words.installAction, { "data-install": "" });
      install.addEventListener("click", () => deps.install.install());
      place.append(line(words.install, words.installLine, install, "profile-install"));
    }
    return [box, place];
  }

  function terminal(words, login) {
    const text = loginText(login, words);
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
      Promise.resolve(clip && clip.writeText(text)).then(() => {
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
    // `nereus login <address>` has no group: its second word is the verb, the address a value.
    const classes = { comment: "c", prompt: "p", cli: "n", group: "v", verb: "a", name: "a", opt: "a" };
    tokensOf(text).forEach((parts, index) => {
      if (index) {
        code.append("\n");
      }
      for (const [kind, part] of parts) {
        code.append(classes[kind] ? h("span", `term-${classes[kind]}`, part) : part);
      }
    });
    pre.append(code);
    box.append(bar, pre);
    return box;
  }

  function signInCards(words) {
    const session = deps.session();
    const signIns = deps.signIns.draw();
    const box = card("profile-session", words.thisSession);
    const via = line(session.via ? `${words.signedInWith} ${session.via}` : words.issuerOnly, session.host, null, "profile-via");
    // The account of the way in use (#4455), under the way; none is said until it is known, never the User's e-mail in its place.
    if (session.via && session.account) {
      const account = h("div", "nk-setting-line", session.account);
      account.id = "profile-via-account";
      via.querySelector(".nk-setting-label").after(account);
    }
    box.append(via);
    if (session.login) {
      box.append(terminal(words, session.login));
    }
    const out = card("profile-leave", words.signOutCard);
    out.append(line(words.signOutTitle, words.signOutLine, button(words.signOut, { "data-action": "signout", "data-tone": "error" }), "profile-signout"));
    const every = deps.signOut.row();
    const all = every.action && button(every.action, { id: "profile-signout-every", "data-tone": "error" });
    if (all) {
      deps.signOut.wire(all);
    }
    out.append(line(every.title, every.line, all, "profile-signout-all"));
    return [...(signIns ? [signIns] : []), box, out];
  }

  function accessCards(words) {
    const person = deps.person();
    const role = card("profile-access", words.role);
    const [title, under] = person.administrator === true ? [words.admin, words.adminLine] : person.administrator === false ? [words.noRole, ""] : [words.roleUnread, ""];
    role.append(line(title, under, null, "profile-role"));
    const places = card("profile-places", words.places);
    const found = placesOf(person);
    if (found && found.some((each) => each.teams.some((team) => team.positions.length))) {
      places.append(h("p", "nk-setting-line", words.placesLine));
    }
    if (!found || !found.length) {
      places.append(line(found ? words.noPlace : person.user === null ? words.noUser : words.placesUnread));
    }
    for (const each of found || []) {
      places.append(line(each.name, words.organization));
      for (const team of each.teams) {
        const row = line(team.name, words.teamOf(team.owner));
        row.classList.add("profile-nested");
        row.querySelector(".nk-setting-label").append(...team.positions.flatMap((position) => [" ", h("span", "nk-state-chip", position)]));
        places.append(row);
      }
    }
    const groups = card("profile-groups", words.groups);
    const chips = h("div", "nk-chips profile-chips");
    chips.id = "profile-chips";
    chips.append(...(person.groups.length ? person.groups.map((group) => h("span", "nk-chip", group)) : [h("span", "profile-none", words.noGroup)]));
    groups.append(h("p", "nk-setting-line", words.groupsLine), chips);
    return [role, places, groups];
  }

  const CARDS = { you: youCards, "sign-in": signInCards, access: accessCards, devices: () => [deps.machines.draw()], preferences: () => deps.preferences.draw(state.item) };

  // What a row of the hub says: { text }, { state: "reading" | "failed" } or null when its screen says nothing.
  function summaryOf(each, words) {
    const person = deps.person();
    if (each.id === "you") {
      return { text: [person.name, person.email].filter(Boolean).join(" · ") };
    }
    if (each.id === "sign-in") {
      const { via } = deps.session();
      const ways = deps.signIns.summary();
      return ways.absent ? { text: via ? `${words.signedInWith} ${via}` : words.issuerOnly } : ways.state ? ways : { text: words.linked(ways.linked, ways.all) };
    }
    if (each.id === "access") {
      return accessSummary(person, words);
    }
    if (each.id === "devices") {
      const own = deps.machines.summary();
      const machines = { name: words.machinesName, ...(own.state ? own : { text: own.refused ? words.noMachines : words.machines(own.count) }) };
      return joined([...each.reefs.map((reef) => ({ name: reef.label || reef.tab, ...deps.said(reef) })), machines], words);
    }
    if (each.id === "preferences") {
      const { theme, language } = deps.preferences.look();
      return { text: `${words.theme(theme)} · ${language}` };
    }
    return deps.said(each.reefs[0]);
  }

  function drawHub(all, shown, words) {
    drawWho(words);
    const held = doc.activeElement && rows.contains(doc.activeElement) ? doc.activeElement.dataset.section : null;
    rows.replaceChildren(...all.map((each) => {
      const row = h("button", "nk-pane-row");
      row.type = "button";
      row.dataset.section = each.id;
      if (each.id === shown) {
        row.setAttribute("aria-current", "true");
      }
      const tile = h("span", "nk-pane-row-tile");
      tile.append(deps.icon(each.icon));
      const said = summaryOf(each, words);
      const text = said ? (said.state ? words[said.state] : said.text) : "";
      const meta = h("span", "nk-pane-row-meta", text);
      meta.title = text;
      if (said && said.state) {
        meta.dataset.state = said.state;
      }
      const next = h("span", "nk-pane-row-next");
      next.setAttribute("aria-hidden", "true");
      next.append(deps.icon("chevron-right"));
      row.append(tile, h("span", "nk-pane-row-name", each.title), next, meta);
      return row;
    }));
    const again = held && rows.querySelector(`[data-section="${held}"]`);
    if (again) {
      again.focus();
    }
  }

  const sections = () => sectionsOf(deps.reefs(), t());
  // The section shown: the route's, once it exists (a Reef's comes with GET /v1/screens, after the first draw), else You beside the hub.
  const shownOf = (all) => all.find((each) => each.id === state.section) || (frame.two() ? all[0] : null);

  function drawReefs(all, shown) {
    const reefs = all.flatMap((each) => each.reefs || []);
    // One whose Reef is no longer installed (#4550).
    [...reefPanels.children].filter((panel) => !reefs.some((each) => each.id === panel.dataset.panel)).forEach((panel) => panel.remove());
    for (const reef of reefs) {
      let panel = [...reefPanels.children].find((each) => each.dataset.panel === reef.id);
      if (!panel) {
        panel = h("div");
        panel.dataset.panel = reef.id;
        panel.hidden = true;
        reefPanels.append(panel);
      }
      deps.shown(panel, Boolean(shown) && shown.reefs.includes(reef));
      // Mounted out of sight too: its row in the hub says what it read.
      deps.mount(reef, panel);
    }
  }

  // The focus from what went out of sight to what took its place: the shell's arrow over a section alone, else the hub's row of the
  // section it was in. Nothing moves while what had it is still drawn, or once the draw gave it to a control.
  const drawnNow = (node) => Boolean(node) && node !== doc.body && node.isConnected && node.getClientRects().length > 0;
  function land(before, left) {
    if (!before || drawnNow(before) || drawnNow(doc.activeElement)) {
      return;
    }
    const target = state.drawn && !frame.two() ? deps.arrow() : rows.querySelector(`[data-section="${CSS.escape(state.drawn || left || "")}"]`);
    if (target) {
      target.focus({ preventScroll: true });
    }
  }

  function draw() {
    const words = t();
    const all = sections();
    const shown = shownOf(all);
    const active = doc.activeElement;
    const before = section.contains(active) || active === deps.arrow() ? active : null;
    const left = state.drawn;
    // On one pane the shell's bar names the section and has the way back: the section's own header is a wide window's.
    header.head.hidden = !frame.two();
    frame.set({ chosen: Boolean(shown) });
    list.setAttribute("aria-label", words.hub);
    drawHub(all, shown && shown.id, words);
    drawReefs(all, shown);
    if (shown) {
      one.setAttribute("aria-label", shown.title);
      header.name.textContent = shown.title;
      header.tile.replaceChildren(deps.icon(shown.icon));
      const held = focusOf(cards, doc.activeElement);
      const drawn = CARDS[shown.id] ? CARDS[shown.id](words) : [];
      cards.hidden = !drawn.length;
      cards.replaceChildren(...drawn);
      giveFocusBack(cards, held);
      if (state.drawn !== shown.id) {
        one.scrollTop = 0;
        split.settle(one);
      }
      reveal();
    }
    state.drawn = shown && shown.id;
    deps.changed();
    land(before, left);
  }

  // The item the address names, brought in sight once it is there.
  function reveal() {
    const target = state.item && cards.querySelector(`#profile-${CSS.escape(state.item)}, [data-item="${CSS.escape(state.item)}"]`);
    if (target) {
      state.item = null;
      target.scrollIntoView({ block: "nearest" });
      // A setting's own control; else the card, so that no Enter after a link signs out, unlinks or deletes.
      const control = target.querySelector('[data-set][aria-pressed="true"], .nk-switch[data-set]') || target;
      if (control === target) {
        target.tabIndex = -1;
      }
      control.focus({ preventScroll: true });
    }
  }

  const go = (hash) => {
    if (doc.defaultView.location.hash === hash) {
      draw();
    } else {
      doc.defaultView.location.hash = hash;
    }
  };

  // Where the arrow leads (NDS NV2): the section this one was opened from, else the hub.
  const cameFrom = () => {
    const from = routeOf(deps.trail.from());
    return from && sections().find((each) => each.id === from.section);
  };
  const back = () => deps.trail.back(hashOf());

  // A link of a section, a Reef's in its shadow root too, to another section: a plain tap keeps where the person was.
  section.addEventListener("click", (event) => {
    const link = event.composedPath().find((node) => node.tagName === "A");
    const hash = link && link.getAttribute("href");
    if (!hash || !routeOf(hash) || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    event.preventDefault();
    deps.trail.open(hash);
  });

  rows.addEventListener("click", (event) => {
    const row = event.target.closest("[data-section]");
    if (row) {
      go(hashOf(row.dataset.section));
    }
  });

  return {
    // The route asked for. entering: the person comes from another screen, so what the rows say is read again.
    open(route, entering = true) {
      state.section = route.section;
      state.item = route.item;
      draw();
      const shown = shownOf(sections());
      if (entering || (shown && shown.id === "sign-in")) {
        deps.signIns.open();
      }
      if (entering || (shown && shown.id === "devices")) {
        deps.machines.open();
      }
    },
    redraw: () => !section.hidden && draw(),
    // The section shown, or null: the menu marks Settings while it is Preferences.
    shown: () => (shownOf(sections()) || { id: null }).id,
    // The Reef's screen shown in the section, or null.
    reef: () => (shownOf(sections()) || { reefs: [] }).reefs[0] || null,
    // The sections, as the top bar's search finds them (#2953).
    records: () => sections().map(({ id, title }) => ({ id, title })),
    declared() {
      const shown = shownOf(sections());
      return { title: shown ? shown.title : "", back: (cameFrom() || { title: t().hub }).title, arrow: Boolean(shown) && !frame.two(), tabs: [], tab: "", actions: [], live: null };
    },
    back,
  };
}
