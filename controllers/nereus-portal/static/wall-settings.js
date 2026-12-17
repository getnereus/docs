// The wall's Settings (#2741, spec 0014's glass wall): what a device keeps for its wall (localStorage, KEY), and the pure
// functions the sheet runs on it: the ladder's order and switches as the director's settings, the filter by Organization
// and Project, the tabs' rotation, the header chip and the changes a paused wall holds. No DOM. Run by
// test_wall_settings.mjs (node --test).
//
// The ladder (owner, 2026-12-08): the kinds of event highest first; its order is the director's rank, each kind with its
// switch (may it take the main shot). A kind missing from a stored order (a new kind) takes its default place: right after
// the kind it follows by default. A failure still cuts in at once wherever it sits (the director's rule 4, by kind).
//
// The Organization of an Environment is its Project's tenancy parent, read once from the tenancy reef as the person
// (stand-in until the Environment's status carries its owner's path, #2962). The Team filter waits for #2963.

import { DEFAULTS as DIRECTOR } from "./director.js";

export const KEY = "nereus.wall.settings";

export const LADDER = ["failed", "pressure", "ready", "deleting", "deleted", "requested", "step", "deployment", "recovered"];

export const TABS = ["live", "overview", "history"];

export const CHOICES = {
  updates: ["live", "refresh"],
  tabFor: [10000, 15000, 30000, 60000],
  hold: [10000, 20000, 30000, 60000],
  quiet: ["rotate", "oldest"],
  quietRotate: [30000, 60000, 120000],
  // The right column's items: kept by the column itself (nereus.wall.column, #2740), offered here.
  count: [0, 1, 2, 3, 4, 5, 6],
};

const SWITCHES = ["rotateTabs", "follow"];

export const DEFAULTS = Object.freeze({
  organization: "",
  project: "",
  updates: "live",
  rotateTabs: false,
  tabFor: 15000,
  hold: 20000,
  order: [...LADDER],
  may: { failed: true, pressure: true, ready: true, deleting: false, deleted: false, requested: true, step: true, deployment: false, recovered: false },
  follow: true,
  quiet: "rotate",
  quietRotate: 60000,
});

function fresh() {
  return { ...DEFAULTS, order: [...DEFAULTS.order], may: { ...DEFAULTS.may } };
}

// A stored order: its known kinds once, in its order; each missing kind after the kind it follows by default, or first.
function orderOf(stored) {
  const order = [];
  for (const kind of Array.isArray(stored) ? stored : []) {
    if (LADDER.includes(kind) && !order.includes(kind)) {
      order.push(kind);
    }
  }
  LADDER.forEach((kind, index) => {
    if (order.includes(kind)) {
      return;
    }
    const before = LADDER.slice(0, index).reverse().find((each) => order.includes(each));
    order.splice(before ? order.indexOf(before) + 1 : 0, 0, kind);
  });
  return order;
}

// What the device keeps, read back: each value outside its choices takes its default.
export function load(raw) {
  let stored;
  try {
    stored = typeof raw === "string" && raw ? JSON.parse(raw) : null;
  } catch {
    stored = null;
  }
  const settings = fresh();
  if (!stored || typeof stored !== "object" || Array.isArray(stored)) {
    return settings;
  }
  for (const key of ["organization", "project"]) {
    if (typeof stored[key] === "string") {
      settings[key] = stored[key];
    }
  }
  for (const [key, values] of Object.entries(CHOICES).filter(([key]) => key !== "count")) {
    if (values.includes(stored[key])) {
      settings[key] = stored[key];
    }
  }
  for (const key of SWITCHES) {
    if (typeof stored[key] === "boolean") {
      settings[key] = stored[key];
    }
  }
  settings.order = orderOf(stored.order);
  const may = stored.may && typeof stored.may === "object" ? stored.may : {};
  for (const kind of LADDER) {
    if (typeof may[kind] === "boolean") {
      settings.may[kind] = may[kind];
    }
  }
  return settings;
}

// What the device writes: only the settings the sheet knows.
export function save(settings) {
  return JSON.stringify(Object.fromEntries(Object.keys(DEFAULTS).map((key) => [key, settings[key]])));
}

// The reset button: the default order and switches back; the rest stays.
export function reset(settings) {
  return { ...settings, order: [...LADDER], may: { ...DEFAULTS.may } };
}

// One kind moved: by a step (-1 up, 1 down; it stops at the ends) or to a place ({to: index}, a drop).
export function move(order, kind, by) {
  const next = [...order];
  const from = next.indexOf(kind);
  if (from < 0) {
    return next;
  }
  const to = by && typeof by === "object" ? by.to : from + by;
  if (!Number.isInteger(to) || to < 0 || to >= next.length || to === from) {
    return next;
  }
  next.splice(from, 1);
  next.splice(to, 0, kind);
  return next;
}

// The order as the director's ranks: the first kind the highest.
export function ranks(order) {
  const list = orderOf(order);
  return Object.fromEntries(list.map((kind, index) => [kind, (list.length - index) * 10]));
}

// The director's settings from the sheet's; what the sheet does not set stays the director's.
export function directorSettings(settings) {
  return {
    ...DIRECTOR,
    hold: settings.hold,
    follow: settings.follow,
    rotate: settings.quiet === "rotate",
    quietRotate: settings.quietRotate,
    may: { ...DIRECTOR.may, ...settings.may },
    rank: ranks(settings.order),
  };
}

// One setting changed from the sheet; a value outside its choices changes nothing. An Organization clears the Project.
export function choose(settings, key, value) {
  if (key === "organization") {
    return { ...settings, organization: typeof value === "string" ? value : "", project: "" };
  }
  if (key === "project") {
    return { ...settings, project: typeof value === "string" ? value : "" };
  }
  if ((CHOICES[key] && CHOICES[key].includes(value)) || (SWITCHES.includes(key) && typeof value === "boolean")) {
    return { ...settings, [key]: value };
  }
  return settings;
}

const idOf = (item) => ((item && item.metadata) || {}).name || "";
const nameOf = (item) => ((item && item.spec) || {}).name || idOf(item);
const parentRef = (item) => {
  const parent = ((item && item.spec) || {}).parent;
  return parent && typeof parent === "object" ? { kind: String(parent.kind || ""), id: parent.id || parent.name || "" } : { kind: "", id: "" };
};
const byName = (a, b) => a.name.localeCompare(b.name);

// The Projects as a tree (ADR 0015: a Project's parent is an Organization or another Project, #2741 on k3d-nereus): each
// Project's chain of Projects, root first, and the Organization that chain climbs to ("" when it climbs to none, or loops).
function tree(projects) {
  const byId = new Map((Array.isArray(projects) ? projects : []).map((each) => [idOf(each), each]));
  const climbed = new Map();
  const climb = (id) => {
    if (climbed.has(id)) {
      return climbed.get(id);
    }
    const chain = [];
    const seen = new Set();
    let organization = "";
    for (let at = id; byId.has(at) && !seen.has(at); ) {
      seen.add(at);
      chain.unshift(at);
      const parent = parentRef(byId.get(at));
      if (parent.kind.toLowerCase() === "organization") {
        organization = parent.id;
        break;
      }
      at = parent.kind.toLowerCase() === "project" ? parent.id : "";
    }
    const found = { chain, organization, path: chain.map((each) => nameOf(byId.get(each))).join("/") };
    climbed.set(id, found);
    return found;
  };
  return { byId, climb };
}

// The menus: every Organization, and the Projects of the chosen one (all with none), nested ones by their path.
export function menus(organizations, projects, settings) {
  const orgs = (Array.isArray(organizations) ? organizations : []).map((each) => ({ id: idOf(each), name: nameOf(each) })).sort(byName);
  const { byId, climb } = tree(projects);
  const list = [...byId.keys()]
    .filter((id) => !settings.organization || climb(id).organization === settings.organization)
    .map((id) => ({ id, name: climb(id).path }))
    .sort(byName);
  return { organizations: orgs, projects: list };
}

// The rows the filter leaves: by Project (that Project and those under it), by the Organization a row's Project climbs to
// (or the Organization that owns it itself, owner organization/<id>); a row it cannot place is left out. `project` is the
// owner's id (environments.js).
export function filterRows(rows, settings, projects) {
  const all = Array.isArray(rows) ? rows : [];
  if (!settings.organization && !settings.project) {
    return all;
  }
  const { climb } = tree(projects);
  const byOrg = (row) => String(row.owner || "").startsWith("organization/");
  const orgOf = (row) => (byOrg(row) ? row.project : climb(row.project).organization);
  const inProject = (row) => !byOrg(row) && (row.project === settings.project || climb(row.project).chain.includes(settings.project));
  return all.filter((row) => (!settings.project || inProject(row)) && (!settings.organization || orgOf(row) === settings.organization));
}

// The feed's events of the subjects shown (and the removed ones kept); null names, the whole feed.
export function filterEvents(feed, names) {
  if (!names) {
    return feed;
  }
  const shown = new Set(names);
  return (Array.isArray(feed) ? feed : []).filter((each) => each && shown.has(each.subject));
}

// The header's chip: "organization · project" by NAME, a nested Project by its path, the Organization climbed to from the
// Project when only it is set.
export function chip(settings, organizations, projects) {
  const { byId, climb } = tree(projects);
  const found = settings.project ? climb(settings.project) : null;
  const orgId = settings.organization || (found ? found.organization : "");
  const org = (Array.isArray(organizations) ? organizations : []).find((each) => idOf(each) === orgId);
  const project = settings.project ? (byId.has(settings.project) ? found.path : settings.project) : "";
  return [org ? nameOf(org) : orgId, project].filter(Boolean).join(" · ");
}

// The tabs' rotation: Live, Overview, History, then Live again.
export function nextTab(tab) {
  const index = TABS.indexOf(tab);
  return index < 0 ? TABS[0] : TABS[(index + 1) % TABS.length];
}

// A paused wall's pending changes: the Environments new, gone, or with another phase or level since it was applied.
export function pending(shown, latest) {
  const before = new Map((Array.isArray(shown) ? shown : []).map((row) => [row.name, row]));
  const now = Array.isArray(latest) ? latest : [];
  const names = new Set(now.map((row) => row.name));
  const changed = now.filter((row) => {
    const was = before.get(row.name);
    return !was || was.phase !== row.phase || was.level !== row.level;
  }).length;
  return changed + [...before.keys()].filter((name) => !names.has(name)).length;
}
