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

// The screens GET /v1/screens answered, each checked again: an entry with a bad value is left out, never half-shown.
export function screens(answer) {
  const items = answer && Array.isArray(answer.items) ? answer.items : [];
  return items.filter((item) => item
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
}

// The screens placed in Settings (#2951), each a tab of Settings beside the core's General and About, in the order they came.
export function settingsTabs(items) {
  return items.filter((item) => item.place === "settings");
}

// The screens placed in the profile page (#2952), each a tab beside the core's Profile: the webpush Reef's Devices.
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
// own, which it reads from the hash. The item, or null for any other hash.
export const tabSlug = (tab) => String(tab).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");

export function screenRoute(hash, items) {
  const found = /^#\/([a-z0-9-]+)\/([a-z0-9-]+)(?:\/|$)/.exec(typeof hash === "string" ? hash : "");
  return (found && (Array.isArray(items) ? items : []).find((item) => item.reef === found[1] && tabSlug(item.tab) === found[2])) || null;
}

// Whether a hash names a screen of another destination than the one now open (#2222): then it is a stale link, and the
// portal clears it so the old screen does not read it when it opens again.
export function staleHash(hash, destination, items) {
  const named = screenRoute(hash, items);
  return Boolean(named) && named.reef !== destination;
}

// How the destinations are shown (Material 3): a navigation bar (under 600 dp) or a rail (600 dp and up) for 2 to 5,
// which CSS chooses by width; more than 5 go to a modal navigation drawer behind a menu button.
export const MOST_IN_A_BAR = 5;

export function navigation(count) {
  return count > MOST_IN_A_BAR ? "drawer" : "bar";
}

// The menu's groups (#2709, #2944): each destination sits under Platform or Work, with a heading and a divider between
// groups (You went away with its one destination, Devices and notifications, now Settings' Notifications tab, #2951). A small map keyed by the destination's id (a reef's name, or the portal's own: status, environments); anything it does not
// name, a reef installed later, is Work.
export const DRAWER_GROUPS = ["platform", "work"];
export const DRAWER_GROUP_OF = { status: "platform", environments: "platform", usage: "platform" };
export const DEFAULT_DRAWER_GROUP = "work";

export const groupOf = (id) => DRAWER_GROUP_OF[id] ?? DEFAULT_DRAWER_GROUP;

// The destinations' ids as the drawer shows them: [{ group, ids }] in the order of DRAWER_GROUPS, a group with none left out, the
// ids of a group in the order they came.
export function drawerGroups(ids) {
  return DRAWER_GROUPS.map((group) => ({ group, ids: ids.filter((id) => groupOf(id) === group) })).filter((each) => each.ids.length > 0);
}

export function moduleUrl(screen) {
  return `/reefs/${screen.reef}/ui/${screen.module}`;
}

// The api an element gets (ADR 0022): get, post, put and delete, each a fetch bound to /v1 with the person's token. token()
// is read on every call and kept in this closure: the token itself is never given to the element. fetcher is the fetch
// captured at load (NATIVE_FETCH), never window.fetch read at call time; tests pass their own.
// renew (#1758), when given, gets a new access token: a 401 renews once and retries the call once with token() read
// again, since a phone whose screen was locked wakes with an expired token before the background renew runs. Calls
// refused together share one renew. A second 401, or a renew that fails, reaches the element as the first answer did.
// fresh (#3255), when given, is awaited before every call: it renews first when the token expired or is about to (a
// phone's tab back from the background, whose timers did not run), so the call goes out with a live token.
export function bound(token, fetcher = NATIVE_FETCH, renew = null, fresh = null) {
  let renewing = null;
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
  const send = (method, path, body) => {
    const headers = { Authorization: `Bearer ${token()}`, Accept: "application/json" };
    const init = { method, headers, cache: "no-store", credentials: "omit" };
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(body);
    }
    return fetcher(path, init);
  };
  const request = async (method, path, body) => {
    if (!allowed(path)) {
      throw new Error(`the portal sends only paths of /v1: ${String(path).slice(0, 80)}`);
    }
    if (fresh) {
      await Promise.resolve().then(fresh).catch(() => {});
    }
    const first = await send(method, path, body);
    if (first.status !== 401 || !renew) {
      return first;
    }
    try {
      await renewOnce();
    } catch (error) {
      return first;
    }
    return send(method, path, body);
  };
  return Object.freeze({
    get: (path) => request("GET", path),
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
    // The Split frame's behaviour (#2948): the module a screen that lists items imports (splitFrame), served and versioned
    // with the portal like the kit; a screen given none (an older portal) draws as it did before the frame.
    element.split = "/split.js";
    // The kit's menu (#3153): the module a screen imports for its item's ⋮ and its header's (menu(anchor, groups)); not "actions", a name screens already use.
    element.actionKit = "/actions.js";
    // The NDS list row (#3406, nds/components/list-row; #3622): the module a screen imports for its rows' actions by swipe,
    // long press and hover (swipeRow, swipeList), served and versioned with the portal like the kit.
    element.listRow = "/listrow.js";
    // The top app bar is the portal's (#2704): a screen showing one item asks for its title and back arrow there with
    // nereus-heading ({ title, back }, a null title gives the bar back), and the portal calls its back() on the arrow (#2730).
    // The same event declares its tabs, its actions (the FAB, #3153) and its live state (#2948, declared below): the
    // portal calls its tab(id) and act(id).
    element.appBar = true;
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
const TITLE_MOST = 200;
const LABEL_MOST = 40;
const ID_MOST = 64;
const NOTHING_DECLARED = { title: "", back: "", arrow: true, tabs: [], tab: "", actions: [], live: null };

const text = (value, most) => (typeof value === "string" ? value.trim().slice(0, most) : "");

function tabsOf(value) {
  const tabs = [];
  for (const each of Array.isArray(value) ? value : []) {
    const id = text(each && each.id, ID_MOST);
    const label = text(each && each.label, LABEL_MOST);
    if (!id || !label || tabs.some((tab) => tab.id === id) || tabs.length === TABS_MOST) {
      continue;
    }
    tabs.push({ id, label, count: Number.isInteger(each.count) && each.count >= 0 ? each.count : null });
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

function liveOf(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return null;
  }
  const updated = typeof value.updated === "string" ? Date.parse(value.updated) : NaN;
  return { on: value.on === true, updated: Number.isFinite(updated) ? updated : null };
}

// before is what the shell had for this screen (undefined on its first heading), detail the event's. Returns
// { title, back, arrow, tabs, tab, actions, live }: back is the arrow's label and arrow whether the bar shows it (back:
// false is an item beside its list, a title with no arrow); a tab's count is a whole number or null; live is
// { on, updated } with updated in milliseconds or null.
export function declared(before, detail) {
  const had = before || NOTHING_DECLARED;
  const sent = detail && typeof detail === "object" ? detail : {};
  const has = (key) => Object.hasOwn(sent, key);
  const tabs = has("tabs") ? tabsOf(sent.tabs) : had.tabs;
  const tab = has("tab") ? text(sent.tab, ID_MOST) : had.tab;
  return {
    title: has("title") ? text(sent.title, TITLE_MOST) : had.title,
    back: has("back") ? text(sent.back, TITLE_MOST) : had.back,
    arrow: has("back") ? sent.back !== false : had.arrow,
    tabs,
    tab: tabs.some((each) => each.id === tab) ? tab : "",
    actions: has("actions") ? actionsOf(sent.actions) : has("action") ? actionsOf([sent.action]) : had.actions,
    live: has("live") ? liveOf(sent.live) : had.live,
  };
}

// The menu's DOM order (#2709, #2944), by where the menu is (nav.js place()): in the drawer and at the side (the rail, the pinned
// menu), per group (a divider before every group but the first, then its heading) its destinations; in a phone's bar, the
// destinations alone as they came, so the focus order matches what is seen (WCAG 2.4.3).
// [{ type: "group", group, divider } | { type: "tab", id }].
export function drawerLayout(ids, place) {
  if (!["drawer", "rail", "pinned"].includes(place)) {
    return ids.map((id) => ({ type: "tab", id }));
  }
  return drawerGroups(ids).flatMap((found, index) => [{ type: "group", group: found.group, divider: index > 0 }, ...found.ids.map((id) => ({ type: "tab", id }))]);
}
