// The screens of other reefs in the portal (ADR 0022, #1105): a reef's Nereid serves an ES module that defines a
// custom element, its contract names it, and the portal reads the installed reefs' screens from GET /v1/screens. A tab
// per screen; on its first open the portal imports /reefs/<reef>/ui/<module> (the portal's Nereid forwards it, only for
// the files the contract lists), creates the element and sets api, lang and its theme attribute (light or dark, #2357)
// and nothing else; the palette reaches it through the --nereus-* properties of :root. A module that fails shows the error line of ADR 0012 in its own tab only.
// When a panel goes from hidden to shown again (a destination or a tab chosen), the portal dispatches nereus-screen-shown (#2728)
// on that panel's element: a plain CustomEvent with no detail, which does not bubble, so only the screen it names hears it. A screen
// that keeps a list reads it again then; the event is not sent on the first mount (the screen reads when it gets api), nor when a
// navigation leaves the panel shown, nor to a panel whose screen failed. A screen also hears the page's own visibilitychange.
// Every dependency (fetch, import, the document, customElements, timers) is passed in, so tests run it in node.
// Every text reaches the page through textContent, never as HTML.
import { stepperOf } from "./stepper.js";

// The browser's own fetch, captured when the portal loads this module, before any reef module is imported: a reef module
// that replaces window.fetch cannot intercept the portal's calls nor the api it hands out.
const NATIVE_FETCH = globalThis.fetch.bind(globalThis);

// How long the element may take to be defined after its module loaded (ADR 0022).
export const DEFINE_TIMEOUT_MS = 10000;

const REEF = /^[a-z][a-z0-9-]{0,40}$/;
const ELEMENT = /^nereus-[a-z0-9]+(-[a-z0-9]+)*$/;
const FILE = /^[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}$/;
const ICON = /^[a-z0-9-]{1,40}$/;
const MAX_TAB = 40;
// The portal's own element for a Reef's declared screen (reef-screen.js).
const DECLARED = "nereus-reef-screen";
// And for the page of an installed Reef with no screen, which has an address and a row in the menu (#3787).
const BARE = "nereus-reef-bare";
// The first words of the core's own addresses, which its screens read, a wrong one included. A Reef that declares a screen and has one
// of these names shows none: its menu entry and its address would open the core's.
export const CORE_ROUTES = ["home", "status", "nereids", "environments", "wall", "organizations", "projects", "teams", "users", "roles", "settings", "profile"];
// The Reefs whose screens the portal draws itself under another name: the tenancy's Organizations and Projects, Environments, and
// the authentication's Invitations, in Teams (the Reef teams is of CORE_ROUTES). None of them says it has no screen (#3787).
const OWN_SCREENS = ["tenancy", "environment", "authentication"];
// Where a Reef's screen sits (#2951): a destination of the menu (the default, as before), a tab of Settings, or a tab of the
// person's profile page (#2952).
export const PLACES = ["destination", "settings", "profile"];
// Each field of an error line has its own limit (ADR 0012, rule 7): what an element dispatches is untrusted input.
const MAX_FIELD = 300;
export const FIELDS = ["message", "cause", "check", "fix"];
// The labels of the error line, as the CLI prints them (ADR 0012).
// The labels of ADR 0012's four fields, in words a person reads and in the language the portal shows (#2330).
const LABELS = {
  en: { message: "What happened", cause: "Why", check: "Check", fix: "What to do" },
  pt: { message: "O que aconteceu", cause: "Por quê", check: "Verificar", fix: "O que fazer" },
};

// The screens GET /v1/screens answered, each checked again: an entry with a bad value is left out, never half-shown. After the
// Nereids' come the Reefs that declare a screen in their contract (#3786): one destination each, drawn by the portal's own
// reef-screen.js from the declaration; read is its declarationOf, which gives null for one it cannot read.
export function screens(answer, read = () => null) {
  const items = answer && Array.isArray(answer.items) ? answer.items : [];
  const served = items.filter((item) => item
    && typeof item.reef === "string" && REEF.test(item.reef)
    && typeof item.tab === "string" && item.tab.trim().length > 0 && item.tab.length <= MAX_TAB
    && typeof item.element === "string" && ELEMENT.test(item.element)
    && typeof item.module === "string" && FILE.test(item.module) && item.module.endsWith(".js")
    && (item.place === undefined || PLACES.includes(item.place)))
    .map((item) => ({
      id: `${item.reef}/${item.element}`,
      reef: item.reef,
      tab: item.tab,
      element: item.element,
      module: item.module,
      icon: typeof item.icon === "string" && ICON.test(item.icon) ? item.icon : "default",
      place: item.place || "destination",
    }));
  return served.concat(reefsOf(answer, read).map((declared) => own(declared, DECLARED, "destination")));
}

// Each with the menu's area its contract names, when the portal knows it (#3787).
const placed = (entry, declared) => {
  const area = declared && entry.screen ? entry.screen.area : null;
  return typeof area === "string" && Object.hasOwn(PLACE_OF_AREA, area) ? { ...declared, area } : declared;
};
const reefsOf = (answer, read) => (answer && Array.isArray(answer.reefs) ? answer.reefs : []).map((entry) => placed(entry, read(entry))).filter((declared) => declared && !CORE_ROUTES.includes(declared.name));
// What the portal draws of a Reef by itself, as an item.
const own = (declared, element, place) => ({
  id: `${declared.name}/${element}`,
  reef: declared.name,
  tab: declared.title.en.slice(0, MAX_TAB),
  element,
  module: "reef-screen.js",
  icon: ICON.test(declared.icon) ? declared.icon : "default",
  place,
  declared,
});

// The page of each installed Reef none of these screens is of (owner, 2026-12-24), a row of the menu under Other Reefs (#3787); read is
// reef-screen.js's bareOf.
export function pages(answer, items, read) {
  return reefsOf(answer, read).filter((declared) => !OWN_SCREENS.includes(declared.name) && !items.some((item) => item.reef === declared.name)).map((declared) => own(declared, BARE, "address"));
}

// The screens placed in Settings (#2951), each a tab of Settings beside the core's General and About, in the order they came.
export function settingsTabs(items) {
  return items.filter((item) => item.place === "settings");
}

// The screens placed in the profile (#2952), each a section of its hub (#4373): the webpush Reef's Devices.
export function profileTabs(items) {
  return items.filter((item) => item.place === "profile");
}

// The navigation's destinations (#1838, Material 3): one per reef, in the order its first screen comes, each holding
// its screens (shown as primary tabs when there are several). A reef with one screen is named by that screen's tab; a
// reef with several by its own name, which the portal translates when it knows the reef (label: null) and else
// title-cases. The contract is unchanged: every item of GET /v1/screens already carries its reef (ADR 0022).
export function destinations(items) {
  const found = new Map();
  for (const item of items.filter((each) => each.place === "destination")) {
    if (!found.has(item.reef)) {
      found.set(item.reef, { id: item.reef, reef: item.reef, icon: item.icon, screens: [] });
    }
    found.get(item.reef).screens.push(item);
  }
  return [...found.values()].map((destination) => ({
    ...destination,
    label: destination.screens.length === 1 ? destination.screens[0].tab : null,
    fallback: destination.reef.split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" "),
  }));
}

// The route of a reef's screen (#2222): #/<reef>/<tab>/... opens the screen of that reef whose tab, lowercased with every run of
// other characters as a dash, is <tab> (#/authorization/approvals/<name> opens the Approvals tab); what follows is the screen's
// own, which it reads from the hash. A declared screen's <tab> is a kind's plural,
// and none, #/<reef>, opens its first kind; any address of a Reef with no screen is its page. Past the plural comes an object's name alone, after its Environment for a kind in one (#4584). The item, or null for any other hash.
export const tabSlug = (tab) => String(tab).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

export function screenRoute(address, items) {
  // What follows a ? is asked of the screen, as the tab of an item (#4867), and is no part of the place.
  const [hash] = (typeof address === "string" ? address : "").split("?");
  const found = /^#\/([a-z0-9-]+)(?:\/?$|\/([a-z0-9-]+)(?:\/|$))/.exec(hash);
  const kindOf = ({ kinds }) => !found[2] || !kinds.length || kinds.some((kind) => kind.plural === found[2] && (kind.scoped ? /^(\/|(\/[^/]+){1,2}\/?)?$/ : /^(\/|\/[^/]+\/?)?$/).test(hash.slice(`#/${found[1]}/${found[2]}`.length)));
  const names = (item) => (item.declared ? kindOf(item.declared) : tabSlug(item.tab) === found[2]);
  return (found && (Array.isArray(items) ? items : []).find((item) => item.reef === found[1] && names(item))) || null;
}

// Whether a hash is an address the portal does not have (#3786; owner, 2026-12-24): a Reef that is not installed, or a kind
// its screen does not have. An address under a Reef whose Nereid serves the screen is that screen's to read.
export function unknownRoute(address, items) {
  const [hash] = (typeof address === "string" ? address : "").split("?");
  const found = /^#\/([^/]+)(\/.*)?$/.exec(hash);
  if (!found || CORE_ROUTES.includes(found[1])) {
    return false;
  }
  const mine = items.filter((item) => item.reef === found[1]);
  return !mine.some((item) => !item.declared) && !screenRoute(hash, mine);
}

// Whether a hash names a screen of another destination than the one now open (#2222): then it is a stale link, and the
// portal clears it so the old screen does not read it when it opens again.
export function staleHash(hash, destination, items) {
  const named = screenRoute(hash, items);
  return Boolean(named) && named.reef !== destination;
}

// How the entries are shown on a phone (Material 3): a navigation bar for 2 to 5; more than 5 go to a modal navigation drawer
// behind a menu button, by area (#3787).
export const MOST_IN_A_BAR = 5;

export function navigation(count) {
  return count > MOST_IN_A_BAR ? "drawer" : "bar";
}

// The menu's areas (#3787, the drawing docs/specs/portal-pattern/your-profile.html), in their order, each with its icon: Platform and
// Work hold the portal's own screens and those of the Reefs named here, and every other Reef sits in the area its contract names
// (spec.screen.area). Operations has no area of its own: its Reefs sit in Platform, as do, under Other Reefs, those that name none.
export const AREA_ICONS = { platform: "status", work: "me", ship: "rocket-launch", source: "folder", data: "storage", network: "web", security: "shield" };
export const AREAS = Object.keys(AREA_ICONS);
export const DRAWER_GROUP_OF = { status: "platform", environments: "platform", usage: "platform", users: "platform" };
const WORK = ["organizations", "projects", "teams", "roles", "authorization", "presentations"];
const PLACE_OF_AREA = { ship: "ship", source: "source", data: "data", network: "network", security: "security", operations: "platform" };

const placeOf = (id, area) => DRAWER_GROUP_OF[id] ?? (WORK.includes(id) ? "work" : Object.hasOwn(PLACE_OF_AREA, area) ? PLACE_OF_AREA[area] : null);
export const groupOf = (id, area) => placeOf(id, area) ?? "platform";

// The menu's entries, each { id, area, kinds } (kinds: whether it opens one of its kinds, not itself), by area: ids the entries with
// a row of their own, reefs those with a row per kind, and other the ones that name no area; in the order they came, an empty area
// left out.
export function areasOf(entries) {
  const split = (found) => ({ ids: found.filter((each) => !each.kinds).map((each) => each.id), reefs: found.filter((each) => each.kinds).map((each) => each.id) });
  return AREAS.map((area) => {
    const mine = entries.filter((each) => groupOf(each.id, each.area) === area);
    const placed = (each) => placeOf(each.id, each.area) !== null;
    return { area, ...split(mine.filter(placed)), other: split(mine.filter((each) => !placed(each))), size: mine.length };
  }).filter((each) => each.size).map(({ size, ...each }) => each);
}

export function moduleUrl(screen) {
  return screen.declared ? `/${screen.module}` : `/reefs/${screen.reef}/ui/${screen.module}`;
}

// The api an element gets (ADR 0022): get, post, put and delete, each a fetch bound to /v1 with the person's token. token()
// is read on every call and kept in this closure: the token itself is never given to the element. fetcher is the fetch
// captured at load (NATIVE_FETCH), never window.fetch read at call time; tests pass their own.
// renew (#1758), when given, gets a new access token: a 401 renews once and retries the call once with token() read
// again, since a phone whose screen was locked wakes with an expired token before the background renew runs. Calls
// refused together share one renew. A second 401, or a renew that fails, reaches the element as the first answer did.
// fresh (#3255), when given, is awaited before every call: it renews first when the token expired or is about to (a
// phone's tab back from the background, whose timers did not run), so the call goes out with a live token.
// over (#3280), when given, says whether the sign-in is over: the token endpoint refused the refresh token, so no renew can
// work. Once the API refused a call then, every later call is answered 401 here and sends nothing, whatever polls, until
// the person signs in again, which loads the page anew.
export function bound(token, fetcher = NATIVE_FETCH, renew = null, fresh = null, over = null) {
  let renewing = null;
  let ended = false;
  const renewOnce = () => {
    renewing ??= Promise.resolve().then(renew).finally(() => { renewing = null; });
    return renewing;
  };
  // The portal's own forward refuses the same (server.py, _is_api): a dot segment, a backslash or any percent sign in
  // the path, so no path of the API but /v1's is reached. The query is free.
  const allowed = (path) => {
    const route = typeof path === "string" ? path.split("?")[0] : "";
    return (route === "/v1" || route.startsWith("/v1/")) && !route.split("/").some((part) => part === "." || part === "..") && !/[\\%]/.test(route);
  };
  const send = (method, path, body, signal) => {
    const headers = { Authorization: `Bearer ${token()}`, Accept: "application/json" };
    const init = { method, headers, cache: "no-store", credentials: "omit", ...(signal ? { signal } : {}) };
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }
    return fetcher(path, init);
  };
  const request = async (method, path, body, signal) => {
    if (!allowed(path)) {
      throw new Error(`the portal sends only paths of /v1: ${String(path).slice(0, 80)}`);
    }
    if (ended) {
      return new Response("{}", { status: 401, headers: { "Content-Type": "application/json" } });
    }
    if (fresh) {
      await Promise.resolve().then(fresh).catch(() => {});
    }
    const first = await send(method, path, body, signal);
    if (first.status !== 401 || !renew) {
      return first;
    }
    try {
      await renewOnce();
    } catch (error) {
      ended = Boolean(over && over());
      return first;
    }
    return send(method, path, body, signal);
  };
  return Object.freeze({
    // signal, when given, cancels the read (#3724).
    get: (path, { signal } = {}) => request("GET", path, undefined, signal),
    post: (path, body) => request("POST", path, body),
    // put (#2112): the Usage tab marks a day off with PUT /v1/usage/dayoffs/<date>, as the CLI does.
    put: (path, body) => request("PUT", path, body),
    delete: (path) => request("DELETE", path),
  });
}

function clean(value) {
  return String(value ?? "").replace(/[\u0000-\u001f\u007f]+/g, " ").trim().slice(0, MAX_FIELD);
}

// The four fields of ADR 0012, cleaned, from what an element dispatched or what the portal saw.
export function problem(detail) {
  const found = {};
  for (const field of FIELDS) {
    found[field] = clean(detail && detail[field]);
  }
  found.message = found.message || "the screen cannot work";
  return found;
}

// The error line of a screen that did not load, naming the reef and the file (ADR 0022).
export function loadFailure(screen, error) {
  const url = moduleUrl(screen);
  return problem({
    message: `the screen ${screen.tab} of reef ${screen.reef} did not load: ${url}`,
    cause: (error && error.message) || String(error),
    check: `nereus status (the reef ${screen.reef} and its Nereid Ready), then open ${url}`,
    fix: "reload the page; when it fails again, the reef's Nereid serves a broken screen: update or reinstall the reef",
  });
}

// Shows the error line in the panel, one row per field, replacing what it held.
export function showProblem(doc, panel, fields, lang = "en") {
  const labels = LABELS[String(lang).toLowerCase().startsWith("pt") ? "pt" : "en"];
  const list = doc.createElement("dl");
  list.className = "problem";
  list.setAttribute("role", "alert");
  for (const field of FIELDS) {
    if (!fields[field]) {
      continue;
    }
    const term = doc.createElement("dt");
    term.textContent = labels[field];
    const value = doc.createElement("dd");
    if (field === "fix") {
      term.className = "fix";
      value.className = "fix";
    }
    value.textContent = fields[field];
    list.append(term, value);
  }
  panel.replaceChildren(list);
  return list;
}

function defined(registry, element, timeoutMs, timers) {
  return new Promise((resolve, reject) => {
    const timer = timers.set(() => reject(new Error(`the element <${element}> was not defined within ${timeoutMs / 1000} s`)), timeoutMs);
    registry.whenDefined(element).then(() => {
      timers.clear(timer);
      resolve();
    }, reject);
  });
}

// The element each panel holds, so showing the panel can tell it (a panel with a failed screen holds none).
const elements = new WeakMap();

// Shows or hides a screen's panel; on the change from hidden to shown the panel's element hears nereus-screen-shown (#2728).
export function setShown(panel, shown) {
  const was = !panel.hidden;
  panel.hidden = !shown;
  const element = elements.get(panel);
  if (shown && !was && element) {
    element.dispatchEvent(new CustomEvent("nereus-screen-shown"));
  }
}

// Opens a screen in its panel: imports its module, waits for its element, creates it with api and lang, and listens for
// nereus-error and nereus-focus (a screen showing one item asks for the whole view: the panel's data-focused, #1761). Any failure shows the error line in this panel only; the promise never rejects. Returns the element, or
// null when it failed.
// A screen whose sign-in ended (#1910: a 401 after the renewal) dispatches nereus-signin with detail.resume, what it
// wants back; deps.signin(resume) signs in again, and deps.resume, when given, is set on the element before api.
export async function open(screen, panel, deps) {
  const { doc, importer, registry, api, lang, theme, nav, signin, resume } = deps;
  const timeoutMs = deps.timeoutMs ?? DEFINE_TIMEOUT_MS;
  const timers = deps.timers ?? { set: (run, ms) => setTimeout(run, ms), clear: (id) => clearTimeout(id) };
  try {
    await importer(moduleUrl(screen));
    await defined(registry, screen.element, timeoutMs, timers);
    const element = doc.createElement(screen.element);
    if (resume !== undefined) {
      element.resume = resume;
    }
    element.api = api;
    element.lang = lang;
    // The portal's kit (#2705): the stylesheet a screen links in its shadow root, versioned with the portal.
    element.kit = "/kit.css";
    // A section of the profile (#4373): the page around it is the frame, so the screen gets no Split nor item header and fills its
    // section with cards; an older one draws what it did before the frame.
    if (screen.section) {
      element.section = true;
    }
    // The Split frame's behaviour (#2948): the module a screen that lists items imports (splitFrame), served and versioned
    // with the portal like the kit; a screen given none (an older portal) draws as it did before the frame.
    if (!screen.section) {
      element.split = "/split.js";
    }
    // The kit's menu (#3153): the module a screen imports for its item's ⋮ and its header's (menu(anchor, groups)); not "actions", a name screens already use.
    element.actionKit = "/actions.js";
    // The NDS list row (#3406, nds/components/list-row; #3622): the module a screen imports for its rows' actions by swipe,
    // long press and hover (swipeRow, swipeList), served and versioned with the portal like the kit.
    element.listRow = "/listrow.js";
    // The NDS item header (#3514, nds/components/item-header; #3617): the module a screen on the Split builds its chosen
    // item's header with (itemHeader); a screen given none (an older portal) draws as it did before the frame.
    if (!screen.section) {
      element.itemHeader = "/item-header.js";
    }
    // The NDS card (#3631, nds/components/card): the module a screen collapses and reorders its cards with (cardBoard); it
    // declares arrange in its heading, and the portal calls its arrange(what) from the tabs' line.
    element.cardKit = "/card.js";
    // The full-screen button (#4484, NDS NV6): the module a screen imports for it (fullButton); it declares full in its heading,
    // and the portal calls its full(on), and step(id) for the step it declares.
    element.fullKit = "/full.js";
    // A New screen of its own (#4870, NDS form-dialog): the dialog and what the list does after it (formDialog, landed), and the list one searches.
    element.formKit = "/form-dialog.js";
    element.searchKit = "/search-list.js";
    // The step of the history a sheet of the screen's own takes, so a phone's back closes it (layer, #4430).
    element.backKit = "/back.js";
    // The way back from an item it opened at an address of its own (#4431, NDS NV2 to NV4): the shell's from-stack.
    element.trail = deps.trail;
    // The top app bar is the portal's (#2704): a screen showing one item asks for its title and back arrow there with
    // nereus-heading ({ title, back }, a null title gives the bar back), and the portal calls its back() on the arrow (#2730).
    // The same event declares its tabs, its actions (the FAB, #3153) and its live state (#2948, declared below): the
    // portal calls its tab(id) and act(id).
    element.appBar = true;
    // A declared screen (#3786) is the portal's own code: it gets what it draws, Settings' clock, the way back and the bar's place.
    if (screen.declared) {
      Object.assign(element, { reef: screen.declared, clock: deps.clock, admin: deps.admin, reefs: deps.reefs, place: deps.place, owners: deps.owners, ownersNow: deps.ownersNow, ownersDue: deps.ownersDue, placeGone: deps.placeGone });
    }
    if (nav) {
      element.setAttribute("nav", nav);
    }
    if (theme) {
      element.setAttribute("theme", theme);
    }
    element.addEventListener("nereus-error", (event) => showProblem(doc, panel, problem(event.detail), lang));
    element.addEventListener("nereus-signin", (event) => signin && signin(event.detail ? event.detail.resume : undefined));
    // A screen reports how many requests wait for the person (#2666): the portal draws it on the screen's destination.
    element.addEventListener("nereus-count", (event) => deps.count && deps.count(screen.reef, event.detail ? event.detail.count : undefined));
    element.addEventListener("nereus-heading", (event) => deps.heading && deps.heading(element, event.detail || {}));
    element.addEventListener("nereus-focus", (event) => panel.setAttribute("data-focused", String(Boolean(event.detail && event.detail.focused === true))));
    panel.replaceChildren(element);
    elements.set(panel, element);
    return element;
  } catch (error) {
    showProblem(doc, panel, loadFailure(screen, error), lang);
    return null;
  }
}

// What a screen declares to the shell (#2948, ADR 0038 amended): its nereus-heading says its title and back arrow, and
// its tabs, its actions and its live state, which the shell draws (the path, the tabs row, the FAB or the FAB menu at the
// bottom right, #3153, and the status bar's left). A field left out keeps what the shell had and null clears it; everything a screen sends is
// untrusted, so each text is trimmed and capped and the tabs are a handful.
export const TABS_MOST = 6;
export const ACTIONS_MOST = 6;
export const COMMANDS_MOST = 10;
const TITLE_MOST = 200;
const LABEL_MOST = 40;
const ID_MOST = 64;
const NOTHING_DECLARED = { title: "", back: "", arrow: true, tabs: [], tab: "", actions: [], live: null };

const text = (value, most) => (typeof value === "string" ? value.trim().slice(0, most) : "");

// A tab's mark (#4757): a tone the shell knows how to draw, with its words; any other shape is none.
const MARK_TONES = ["failed"];
function markOf(value) {
  const label = text(value && value.label, LABEL_MOST);
  return label && MARK_TONES.includes(value.tone) ? { mark: { tone: value.tone, label } } : {};
}

function tabsOf(value) {
  const tabs = [];
  for (const each of Array.isArray(value) ? value : []) {
    const id = text(each && each.id, ID_MOST);
    const label = text(each && each.label, LABEL_MOST);
    if (!id || !label || tabs.some((tab) => tab.id === id) || tabs.length === TABS_MOST) {
      continue;
    }
    tabs.push({ id, label, count: Number.isInteger(each.count) && each.count >= 0 ? each.count : null, ...markOf(each.mark) });
  }
  return tabs;
}

// One action: {id, label, icon}, the icon a name of icons.js (an unknown one draws "default"), empty when none is given.
function actionOf(value) {
  const id = text(value && value.id, ID_MOST);
  const label = text(value && value.label, LABEL_MOST);
  return id && label ? { id, label, icon: text(value.icon, LABEL_MOST) } : null;
}

// The actions (#3153): a list of up to ACTIONS_MOST, each id once; an older screen's one action is a list of one.
function actionsOf(value) {
  const actions = [];
  for (const each of Array.isArray(value) ? value : []) {
    const action = actionOf(each);
    if (action && !actions.some((kept) => kept.id === action.id) && actions.length < ACTIONS_MOST) {
      actions.push(action);
    }
  }
  return actions;
}

// The opened item's buttons (#4691), in the order they are drawn: an action each, danger on one that destroys.
function commandsOf(value) {
  const commands = [];
  for (const each of Array.isArray(value) ? value : []) {
    const command = actionOf(each);
    if (command && !commands.some((kept) => kept.id === command.id) && commands.length < COMMANDS_MOST) {
      commands.push({ ...command, ...(each.danger === true ? { danger: true } : {}) });
    }
  }
  return commands;
}

// An opened item that has its name and its buttons in a header of its own (#4867, item-tabs.js): { kind, commands }, the kind's name, which the
// bar says beside the way back, and whether it has Commands, which act("commands", from) opens; null for one the bar names.
function itemOf(value) {
  const kind = value && typeof value === "object" ? text(value.kind, TITLE_MOST) : "";
  return kind ? { kind, commands: value.commands === true } : null;
}

// What a section of the profile says of its row in the hub (#4373): { text }, or { state } while it is reading or its read failed.
function summaryOf(value) {
  const said = value && typeof value === "object" ? value : {};
  if (said.state === "reading" || said.state === "failed") {
    return { state: said.state };
  }
  const line = text(said.text, TITLE_MOST);
  return line ? { text: line } : null;
}

function liveOf(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return null;
  }
  const [updated, event] = [value.updated, value.event].map((time) => (typeof time === "string" ? Date.parse(time) : time));
  return {
    on: value.on === true,
    updated: Number.isFinite(updated) ? updated : null,
    ...(Number.isFinite(value.every) && value.every > 0 ? { every: value.every } : {}),
    ...(Number.isFinite(event) ? { event } : {}),
    ...(value.reading === true ? { reading: true } : {}),
    ...(value.failed === true || value.failed === "ended" ? { failed: value.failed } : {}),
  };
}

// before is what the shell had for this screen (undefined on its first heading), detail the event's. Returns
// { title, back, arrow, tabs, tab, actions, live }: back is the arrow's label and arrow whether the bar shows it (back:
// false is an item beside its list, a title with no arrow); a tab's count is a whole number or null; live is
// { on, updated } with updated in milliseconds or null (sent so, or as an ISO time), and, when the screen says them,
// every in seconds, reading and failed, true or "ended" (#3510, refresh.js). arrange (#3631, card.js) is there only for a
// screen whose cards reorder: "off", or "on" while they do. full (#4484, full.js) is there only for a screen that offers the
// whole window: "off", or "on" while it has it; step, the id of a view of its own that a phone's back leaves (a room's Live). find (#4485) is the name of the bar's
// search while a view of the screen's has one of its own, which the shell then opens with element.find(). stepper (#4689, stepper.js) is
// { at, of, before, after }, the opened item's place in its list's order and the ones beside it, each { hash, name } or null.
// list (#4690) is "table" while the screen's frame shows its list as a table (split.js's table()), which then draws the actions
// over itself in the FAB's place; anything else is rows.
// commands (#4691) are the opened item's buttons, while its list is a table: [{ id, label, icon, danger }], which the shell draws in
// the row under the top bar, after the tabs; it calls the screen's act(id, from), from the button pressed.
export function declared(before, detail) {
  const had = before || NOTHING_DECLARED;
  const sent = detail && typeof detail === "object" ? detail : {};
  const has = (key) => Object.hasOwn(sent, key);
  const tabs = has("tabs") ? tabsOf(sent.tabs) : had.tabs;
  const tab = has("tab") ? text(sent.tab, ID_MOST) : had.tab;
  const arrange = has("arrange") ? sent.arrange : had.arrange;
  const full = has("full") ? sent.full : had.full;
  const step = has("step") ? text(sent.step, ID_MOST) : had.step;
  const stepper = has("stepper") ? stepperOf(sent.stepper) : had.stepper;
  const commands = has("commands") ? commandsOf(sent.commands) : had.commands || [];
  const list = has("list") ? sent.list : had.list;
  const item = has("item") ? itemOf(sent.item) : had.item;
  const find = has("find") ? text(sent.find, TITLE_MOST) : had.find;
  return {
    title: has("title") ? text(sent.title, TITLE_MOST) : had.title,
    back: has("back") ? text(sent.back, TITLE_MOST) : had.back,
    arrow: has("back") ? sent.back !== false : had.arrow,
    tabs,
    // With no tab drawn (an item over its table, #4694) it still says which of the menu's rows the screen is in.
    tab: !tabs.length || tabs.some((each) => each.id === tab) ? tab : "",
    actions: has("actions") ? actionsOf(sent.actions) : has("action") ? actionsOf([sent.action]) : had.actions,
    live: has("live") ? liveOf(sent.live) : had.live,
    ...(has("summary") ? { summary: summaryOf(sent.summary) } : had.summary ? { summary: had.summary } : {}),
    ...(arrange === "off" || arrange === "on" ? { arrange } : {}),
    ...(full === "off" || full === "on" ? { full } : {}),
    ...(step ? { step } : {}),
    ...(find ? { find } : {}),
    ...(stepper ? { stepper } : {}),
    ...(list === "table" ? { list } : {}),
    ...(commands.length ? { commands } : {}),
    ...(item ? { item } : {}),
    ...((has("room") ? sent.room === true : had.room) ? { room: true } : {}),
  };
}

