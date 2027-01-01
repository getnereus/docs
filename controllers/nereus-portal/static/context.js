// The context in the bar (#3292, step 3 of journey #3289; the design: docs/specs/0017-user-onboarding/project-picker.html):
// a breadcrumb, `org / … / project`, names the current Organization (switcher.js's, #2893) and the one active Project, and
// every part opens one panel to change them: the Organization (a "Change" only for a person in 2 or more), a search, the
// recent Projects as chips, the Project tree to drill into (GET /v1/tenancy/projects: a Project's place is its
// spec.parent, its id metadata.name, its shown name spec.name) and "All Projects". A parent in the breadcrumb makes that
// Project the active one. The breadcrumb has the bar's top row to itself at every width (#3323, option G of the mockup) and
// folds to `org / … / project` when its parts do not fit. With a Project active, the panel's "Project details" opens its
// detail on the Projects screen (#3326). The panel is the kit's .nk-sheet[data-form="popover"]: a bottom sheet on a phone, a
// popover under the breadcrumb from 600 px.
//
// The active Project is kept per Organization in this browser (localStorage "nereus.project", {<org id>: <project id>},
// and its recent Projects in "nereus.project.recent", {<org id>: [<project id>, ...]}), never in the URL; a storage that
// refuses still works for the page, and an id the tree no longer lists reads as "All Projects". Picking another
// Organization opens its screen, as the switcher did. Only the Environments read the active Project in this step: those
// whose spec.owner is exactly it (ADR 0041, no sub-projects); "All Projects" lists all of them.
//
// The pure part runs in node (test_context.mjs); contextPanel draws the breadcrumb and the panel. Every text through
// textContent.

import { asked } from "./onboard.js";
import { PROJECTS, READ_FOR, organizationsOf, readRequest, refId, routeOf } from "./organizations.js";
import { KEY as ORGANIZATION, currentOrganization, keep as keepOrganization, picked as pickedOrganization, storedOf as storedOrganization } from "./switcher.js";

export const KEY = "nereus.project";
export const RECENT = "nereus.project.recent";
export const RECENT_MOST = 4;
// How often a screen that is read again has the tree read again too: a Project is renamed or moved by others.
const TREE_EVERY_MS = 60_000;
const ID = /^[a-z0-9][a-z0-9-]{0,62}$/;

const TEXTS = {
  en: {
    context: "Context",
    organization: "Organization",
    change: "Change",
    close: "Close",
    find: "Find a Project",
    recent: "Recent Projects",
    projects: "Projects",
    allProjects: "All Projects",
    whole: (organization) => `the whole of ${organization}`,
    thisProject: "this Project",
    subProjects: (n) => (n ? `${n} ${n === 1 ? "sub-project" : "sub-projects"}` : "no sub-project"),
    found: (n) => `Found · ${n}`,
    none: "No Project matches.",
    up: "Up",
    open: (name) => `Open ${name}`,
    active: (name) => `${name} is now the active Project`,
    noneActive: "No active Project: the whole Organization",
    folded: (path) => `Context: ${path}`,
    activeProject: "Active Project",
    details: "Project details",
    // The panel's multi mode (#3296): the Projects an Environment serves.
    manyTitle: "Projects it serves",
    manyScope: (name) => `Tick each Project it serves. A sub-project is served only when ticked. The active Project stays ${name}.`,
    manyDone: (n) => `Done · ${n} selected`,
    // The panel's one mode (#3417): a form's one node, such as a team's Owner.
    oneScope: (name) => `Only for this form: the active Project stays ${name}.`,
    subsAll: (every, n) => `${every ? "Clear" : "Select"} with sub-projects · ${n}`,
  },
  "pt-BR": {
    context: "Contexto",
    organization: "Organization",
    change: "Trocar",
    close: "Fechar",
    find: "Encontrar um Project",
    recent: "Projects recentes",
    projects: "Projects",
    allProjects: "Todos os Projects",
    whole: (organization) => `toda a ${organization}`,
    thisProject: "este Project",
    subProjects: (n) => (n ? `${n} ${n === 1 ? "sub-project" : "sub-projects"}` : "nenhum sub-project"),
    found: (n) => `Encontrados · ${n}`,
    none: "Nenhum Project encontrado.",
    up: "Subir",
    open: (name) => `Abrir ${name}`,
    active: (name) => `${name} agora é o Project ativo`,
    noneActive: "Nenhum Project ativo: a Organization toda",
    folded: (path) => `Contexto: ${path}`,
    activeProject: "Project ativo",
    details: "Detalhes do Project",
    manyTitle: "Projects que ele atende",
    manyScope: (name) => `Marque cada Project que ele atende. Um sub-project só é atendido quando marcado. O Project ativo continua ${name}.`,
    manyDone: (n) => `Pronto · ${n} ${n === 1 ? "selecionado" : "selecionados"}`,
    oneScope: (name) => `Só para este formulário: o Project ativo continua ${name}.`,
    subsAll: (every, n) => `${every ? "Desmarcar" : "Marcar"} com sub-projects · ${n}`,
  },
};

export function textOf(lang) {
  return TEXTS[lang] || TEXTS.en;
}

// ---- The tree, as the panel reads it.

const kindIs = (ref, kind) => Boolean(ref) && typeof ref === "object" && String(ref.kind || "").toLowerCase() === kind;
const byName = (a, b) => a.name.localeCompare(b.name) || a.id.localeCompare(b.id);

// The Projects of an Organization's tree: id -> {id, name, parent} (parent: a Project's id, null at the root). A node
// whose chain of parents does not reach the Organization (another one's, a cycle, a parent gone) is left out.
export function treeOf(items, org) {
  const all = new Map();
  for (const item of Array.isArray(items) ? items : []) {
    const id = String((item && item.metadata && item.metadata.name) || "");
    const spec = (item && item.spec) || {};
    if (id && !all.has(id)) {
      all.set(id, { id, name: String(spec.name || id), ref: spec.parent || spec.owner || null });
    }
  }
  const tree = new Map();
  for (const node of all.values()) {
    const seen = new Set();
    let at = node;
    while (at && !seen.has(at.id) && kindIs(at.ref, "project")) {
      seen.add(at.id);
      at = all.get(refId(at.ref));
    }
    if (org && at && !seen.has(at.id) && kindIs(at.ref, "organization") && refId(at.ref) === org) {
      tree.set(node.id, { id: node.id, name: node.name, parent: kindIs(node.ref, "project") ? refId(node.ref) : null });
    }
  }
  return tree;
}

// A Project's path from the root of the tree to it, [{id, name}]; [] for none or an id the tree does not list.
export function pathOf(tree, id) {
  const path = [];
  const seen = new Set();
  let at = id && tree ? tree.get(id) : null;
  while (at && !seen.has(at.id)) {
    seen.add(at.id);
    path.unshift({ id: at.id, name: at.name });
    at = at.parent ? tree.get(at.parent) : null;
  }
  return path;
}

// A node's children by name: the roots for null.
export function childrenOf(tree, id) {
  return [...(tree ? tree.values() : [])].filter((node) => node.parent === (id || null)).sort(byName);
}

// How many Projects sit under a Project, at any depth.
export function belowOf(tree, id) {
  return childrenOf(tree, id).reduce((sum, child) => sum + 1 + belowOf(tree, child.id), 0);
}

// A Project and every one under it, at any depth (#3296): itself first, then its children by name, each before its own.
export function subsOf(tree, id) {
  if (!tree || !tree.has(id)) {
    return [];
  }
  return [id, ...childrenOf(tree, id).flatMap((child) => subsOf(tree, child.id))];
}

// Select with sub-projects (#3296): ticks a Project and those under it now, by name (one made later is not ticked); when
// every one is ticked already, it clears them all.
export function subsToggled(tree, id, values) {
  const all = subsOf(tree, id);
  if (all.every((each) => values.includes(each))) {
    return values.filter((each) => !all.includes(each));
  }
  return [...values, ...all.filter((each) => !values.includes(each))];
}

// A Project's two letters for its tile, the same shape for every Project: its name's first two letters.
export function lettersOf(name) {
  const letters = String(name || "").toLowerCase().replace(/[^a-z0-9]/g, "");
  return letters.slice(0, 2).toUpperCase();
}

// ---- The breadcrumb.

// The breadcrumb's parts: the Organization, then "All Projects", or the active Project's path (folded, when fold, into
// `…` and the last; a path of one Project never folds). kind: org, all, fold, parent (a tap makes it active) or project
// (the active one); current marks the last.
export function crumbsOf(organization, path, fold, words = textOf("en"), only = false) {
  const parts = [{ kind: "org", label: organization ? organization.name : "" }];
  // The Organizations screen (#3327): nothing there depends on the active Project, so the bar names the Organization alone.
  if (only) {
    return [{ ...parts[0], current: true }];
  }
  if (!path.length) {
    return [...parts, { kind: "all", label: words.allProjects, current: true }];
  }
  const last = path[path.length - 1];
  if (fold && path.length > 1) {
    parts.push({ kind: "fold", label: "…", title: path.slice(0, -1).map((each) => each.name).join(" / ") });
  } else {
    parts.push(...path.slice(0, -1).map((each) => ({ kind: "parent", id: each.id, label: each.name })));
  }
  return [...parts, { kind: "project", id: last.id, label: last.name, current: true }];
}

// Whether the route is the Organizations screen's, listed or opened (#3327): the breadcrumb is then the Organization alone.
export function onlyOrganization(hash) {
  return /^#\/organizations(\/|$)/.test(String(hash || ""));
}

// The panel's line for the active Project (#3323): its path and "Project details", a link to its detail on the
// Projects screen (#3326, projects.js); null with no Organization or no active Project.
export function detailOf(organization, path, words = textOf("en")) {
  if (!organization || !path.length) {
    return null;
  }
  const last = path[path.length - 1];
  return {
    hash: `#/projects/projects/${encodeURIComponent(last.id)}`,
    path: path.map((each) => each.name).join(" › "),
    label: words.activeProject,
    trail: words.details,
  };
}

// ---- The panel's rows.

// The drill list at a node (null: the roots). With a node, the opened Project is the first row, named after it, "this
// Project · N sub-projects", its radio in its children's column; at the roots, "All Projects" comes first. Each row:
// {id ("" for All Projects), name, letters, line, self, checked, drill (it has children to open)}.
export function drillOf(tree, at, active, organization, words = textOf("en")) {
  const node = at && tree ? tree.get(at) : null;
  const row = (each, self = false) => {
    const children = childrenOf(tree, each.id).length;
    const sub = words.subProjects(children ? belowOf(tree, each.id) : 0);
    return { id: each.id, name: each.name, letters: lettersOf(each.name), line: sub, self, lead: self ? words.thisProject : "", checked: each.id === active, drill: !self && children > 0 };
  };
  const head = node
    ? { title: pathOf(tree, node.id).map((each) => each.name).join(" › "), up: node.parent || "" }
    : { title: words.projects, up: null };
  const first = node
    ? [row(node, true)]
    : [{ id: "", name: words.allProjects, letters: "", line: words.whole(organization ? organization.name : ""), self: false, lead: "", checked: !active, drill: false }];
  return { head, rows: [...first, ...childrenOf(tree, node ? node.id : null).map((each) => row(each))] };
}

// The path of every owner the person reads, as the CLI's --owner takes it (#4311): "project/<id>" -> "project/acme/shop", over all
// their Organizations. One that is not here, a Project of an Organization they are not in or one that is gone, is known by its id alone.
export function pathsOf(items, organizations) {
  const paths = {};
  for (const { id, name } of organizations) {
    paths[`organization/${id}`] = `organization/${name}`;
    const tree = treeOf(items, id);
    for (const project of tree.keys()) {
      paths[`project/${project}`] = `project/${[name, ...pathOf(tree, project).map((each) => each.name)].join("/")}`;
    }
  }
  return paths;
}

// The Projects whose name holds the text (any case), each with its path for a line; none for an empty text.
export function foundOf(tree, text, active) {
  const asked = String(text || "").trim().toLowerCase();
  if (!asked) {
    return [];
  }
  return [...(tree ? tree.values() : [])]
    .filter((node) => node.name.toLowerCase().includes(asked))
    .sort(byName)
    .map((node) => ({ id: node.id, name: node.name, letters: lettersOf(node.name), line: pathOf(tree, node.id).map((each) => each.name).join(" › "), self: false, lead: "", checked: node.id === active, drill: false }));
}

// Where the drill opens: at the active Project's parent, so it shows among its siblings; the roots for none.
export function openedAt(tree, active) {
  const node = active && tree ? tree.get(active) : null;
  return node ? node.parent : null;
}

// ---- What is kept in this browser.

function readMap(storage, key) {
  try {
    const value = storage ? JSON.parse(storage.getItem(key) || "null") : null;
    return value && typeof value === "object" && !Array.isArray(value) ? value : {};
  } catch {
    return {};
  }
}

function writeMap(storage, key, value) {
  try {
    if (storage) {
      storage.setItem(key, JSON.stringify(value));
    }
  } catch {
    // Not kept: the choice still holds for this page.
  }
}

// The Project kept for an Organization, or null: none kept, a refusing storage, or a value that is no id.
export function keptOf(storage, org) {
  const value = org ? readMap(storage, KEY)[org] : null;
  return typeof value === "string" && ID.test(value) ? value : null;
}

// The active Project: the one kept, while the tree lists it; null ("All Projects") once a tree read without it. Before
// the tree is read (tree null), the one kept; when its read failed (failed, no tree), "All Projects", the kept one left
// as it is for the next read.
export function activeOf(kept, tree, failed = false) {
  if (!kept || (failed && !tree)) {
    return null;
  }
  return !tree || tree.has(kept) ? kept : null;
}

// Whose a new object is, as the bar says it (#3786): the active Project, or the Organization with "All Projects": { kind, id, path },
// path as the CLI's --owner takes it. null while the bar cannot tell: no Organization, or a Project kept that no read tree names yet.
export function placeOf(organization, kept, tree) {
  if (!organization || (kept && !tree)) {
    return null;
  }
  const path = pathOf(tree, kept);
  const last = path.at(-1);
  return last ? { kind: "Project", id: last.id, path: `project/${[organization, ...path].map((each) => each.name).join("/")}` }
    : { kind: "Organization", id: organization.id, path: `organization/${organization.name}` };
}

// The recent Projects of an Organization, the last chosen first, those the tree lists (all, before it is read).
export function recentOf(storage, org, tree) {
  const found = org ? readMap(storage, RECENT)[org] : null;
  return (Array.isArray(found) ? found : []).filter((id) => typeof id === "string" && ID.test(id) && (!tree || tree.has(id))).slice(0, RECENT_MOST);
}

// Keeps a choice for an Organization: the active Project (null for "All Projects") and, for a Project, its place first
// among the recent ones.
export function choose(storage, org, id) {
  if (!org) {
    return;
  }
  const kept = readMap(storage, KEY);
  if (id) {
    kept[org] = id;
  } else {
    delete kept[org];
  }
  writeMap(storage, KEY, kept);
  if (id) {
    const recent = readMap(storage, RECENT);
    const before = Array.isArray(recent[org]) ? recent[org].filter((each) => each !== id) : [];
    recent[org] = [id, ...before].slice(0, RECENT_MOST);
    writeMap(storage, RECENT, recent);
  }
}

// The choices of this page, per Organization, with the storage as their persistence: a storage that refuses (a private
// window, setItem throwing) or none still keeps the choice for the page. { kept(org), recent(org, tree), choose(org, id) }.
export function keeperOf(storage) {
  const memory = new Map();
  const of = (org) => {
    if (!memory.has(org)) {
      memory.set(org, { kept: keptOf(storage, org), recent: recentOf(storage, org, null) });
    }
    return memory.get(org);
  };
  return {
    kept: (org) => (org ? of(org).kept : null),
    recent: (org, tree) => (org ? of(org).recent.filter((id) => !tree || tree.has(id)) : []),
    choose(org, id) {
      if (!org) {
        return;
      }
      const now = of(org);
      now.kept = id || null;
      if (id) {
        now.recent = [id, ...now.recent.filter((each) => each !== id)].slice(0, RECENT_MOST);
      }
      choose(storage, org, id || null);
    },
    // A Project ticked in the multi panel (#3296): first among the recent Projects, the active one left as it was.
    remember(org, id) {
      if (!org || !id) {
        return;
      }
      const now = of(org);
      now.recent = [id, ...now.recent.filter((each) => each !== id)].slice(0, RECENT_MOST);
      const recent = readMap(storage, RECENT);
      recent[org] = now.recent;
      writeMap(storage, RECENT, recent);
    },
  };
}

// ---- What reads the active Project.

// The Environments of the active Project: those whose spec.owner is exactly it (kind Project, the same id; ADR 0041, no
// sub-projects). null ("All Projects") keeps every one.
export function inProject(items, id) {
  const all = Array.isArray(items) ? items : [];
  if (!id) {
    return all;
  }
  return all.filter((item) => {
    const owner = item && item.spec ? item.spec.owner : null;
    return kindIs(owner, "project") && refId(owner) === id;
  });
}

// ---- The drawing.

// Draws the breadcrumb into its nav and answers { draw(), reload(), current(), project(), place() }. deps: doc, nav
// (#context-crumb), kit (actions.js: modal, snack), icon(name), me() (GET /v1/me's answer now), hash() (the location's),
// one (a MediaQueryList, or null: there the top bar is one row, and app.css shows the parents or their fold, as bar-fit.js says),
// storage (localStorage, or null), go(hash), fetcher, token(), lang(), wide (a MediaQueryList of min-width 600 px: a
// popover there, a bottom sheet under it), changed() (the active Project changed: what reads it draws again), placed() (whose a new object is changed, its name
// read or its Organization included, or the path of any owner). draw() runs
// on every route and after /v1/me is read again; reload() reads the tree again (a Project made or left).
export function contextPanel(deps) {
  const { doc, nav, kit } = deps;
  // failed: the last read of the tree failed and none was read before (the filter falls back to "All Projects").
  const state = { org: null, items: null, tree: null, failed: false, reading: null, active: null, placed: "null", open: null };
  const keeper = keeperOf(deps.storage);
  const words = () => textOf(deps.lang());
  const phone = () => !(deps.wide && deps.wide.matches);
  const organization = () => currentOrganization(deps.me(), routeOf(deps.hash()), storedOrganization(deps.storage));
  const active = () => activeOf(keeper.kept(state.org), state.tree, state.failed);
  // Nothing between two Organizations: the tree is still the one left.
  const owner = () => {
    const now = organization();
    return now && now.id === state.org ? placeOf(now, keeper.kept(state.org), state.tree) : null;
  };

  // Drawn from the last tree read, whichever Organization is current; made again only when it or the Organizations changed.
  let known = { items: null, all: "", paths: {} };
  const paths = () => {
    const all = JSON.stringify(organizationsOf(deps.me()));
    if (known.items !== state.items || known.all !== all) {
      known = { items: state.items, all, paths: pathsOf(state.items, organizationsOf(deps.me())) };
    }
    return known.paths;
  };

  const el = (tag, className, text) => {
    const node = doc.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  };
  const glyph = (name, className) => {
    const box = el("span", className);
    box.setAttribute("aria-hidden", "true");
    box.append(deps.icon(name));
    return box;
  };

  // The active Project moved (a pick, another Organization, a tree that no longer lists it): what reads it draws again.
  function settle() {
    const now = active();
    if (now !== state.active) {
      state.active = now;
      deps.changed();
    }
    const [placed, shown] = [JSON.stringify(owner()), paths()];
    if (placed !== state.placed || shown !== state.paths) {
      Object.assign(state, { placed, paths: shown });
      deps.placed?.();
    }
  }

  // Whether the tree is now as the API has it. An answer that a later read overtook is not used.
  let [turn, used, askedAt, text] = [0, 0, 0, ""];
  async function read() {
    const [org, mine] = [state.org, ++turn];
    askedAt = Date.now();
    const found = await asked(deps.fetcher, readRequest(PROJECTS, deps.token()), READ_FOR);
    if (org !== state.org || mine < used) {
      return org === state.org;
    }
    const ok = Boolean(found.ok && found.body && Array.isArray(found.body.items));
    const got = ok ? JSON.stringify(found.body.items) : text;
    used = ok ? mine : used;
    // Nothing new: nothing is drawn, so the focus and an open panel stay as they are.
    if (state.tree && got === text) {
      return ok;
    }
    text = got;
    // A refused or failed read keeps what was read before: the kept Project holds until a tree answers without it.
    if (ok) {
      state.items = found.body.items;
      state.tree = treeOf(found.body.items, org);
      state.failed = false;
    } else {
      state.failed = !state.tree;
    }
    drawCrumb();
    settle();
    if (state.open) {
      state.open.render();
    }
    return ok;
  }

  function reload() {
    state.reading = read().finally(() => {
      state.reading = null;
    });
    return state.reading;
  }

  function part(label, kind, current) {
    const button = el("button", "context-part");
    button.type = "button";
    button.dataset.kind = kind;
    const name = el("span", "context-part-name", label);
    button.append(name);
    if (current) {
      button.setAttribute("aria-current", "true");
    }
    return button;
  }

  function drawCrumb() {
    const now = organization();
    const texts = words();
    const kept = active();
    // Before the tree answers, a kept Project shows as "…" in its place: no id on screen, and no "All Projects" that a
    // moment later turns into the Project.
    const path = pathOf(state.tree, kept);
    const shownPath = path.length || !kept ? path : [{ id: kept, name: "…" }];
    const several = organizationsOf(deps.me()).length > 1;
    nav.hidden = !now;
    nav.setAttribute("aria-label", texts.context);
    const only = onlyOrganization(deps.hash());
    lay(crumbsOf(now, shownPath, false, texts, only), texts, several);
    if (only) {
      return;
    }
    // The path folds to `org / … / project` only when it does not fit its row whole (a deep path, a phone, a narrow
    // window): the row overflows, or a part's name is cut.
    if (deps.one && deps.one.matches) {
      if (shownPath.length > 1) {
        const [org, ...rest] = crumbsOf(now, shownPath, false, texts);
        lay([org, crumbsOf(now, shownPath, true, texts)[1], ...rest], texts, several);
      }
      return;
    }
    const cut = () => nav.scrollWidth > nav.clientWidth + 1 || [...nav.querySelectorAll(".context-part-name")].some((name) => name.scrollWidth > name.clientWidth + 1);
    if (shownPath.length > 1 && cut()) {
      lay(crumbsOf(now, shownPath, true, texts), texts, several);
    }
  }

  function lay(parts, texts, several) {
    const children = [];
    parts.forEach((each, at) => {
      if (at) {
        const sep = el("span", "context-sep", "/");
        sep.setAttribute("aria-hidden", "true");
        sep.dataset.before = each.kind;
        children.push(sep);
      }
      const button = part(each.label, each.kind, each.current);
      if (each.kind === "parent") {
        button.dataset.id = each.id;
        button.title = each.label;
      } else {
        button.setAttribute("aria-haspopup", "dialog");
        button.setAttribute("aria-expanded", String(Boolean(state.open)));
      }
      if (each.kind === "org") {
        button.title = `${texts.organization}: ${each.label}`;
        button.setAttribute("aria-label", `${texts.organization}: ${each.label}`);
        button.prepend(glyph("apartment", "context-part-icon"));
        if (several) {
          button.append(glyph("expand-more", "context-part-arrow"));
        }
      } else if (each.kind === "fold") {
        button.title = each.title;
        button.setAttribute("aria-label", texts.folded(each.title));
      } else if (each.current) {
        button.title = each.label;
        button.append(glyph("expand-more", "context-part-arrow"));
      }
      children.push(button);
    });
    nav.replaceChildren(...children);
  }

  function draw() {
    const now = organization();
    // The route's Organization, or the first when the one kept is gone, becomes the one kept (#2893).
    if (now) {
      keepOrganization(deps.storage, now.id);
    }
    const id = now ? now.id : null;
    if (id !== state.org) {
      state.org = id;
      state.tree = null;
      state.failed = false;
      if (id) {
        reload();
      }
    }
    drawCrumb();
    settle();
  }

  // Makes a Project (or "All Projects", "") the active one, keeps it, and says so, by the name the tree gives: never an id.
  function use(id) {
    keeper.choose(state.org, id || null);
    drawCrumb();
    settle();
    const node = id && state.tree ? state.tree.get(id) : null;
    if (!id || node) {
      kit.snack(nav, id ? words().active(node.name) : words().noneActive);
    }
  }

  deps.one?.addEventListener("change", drawCrumb);
  nav.addEventListener("click", (event) => {
    const button = event.target.closest(".context-part");
    if (!button) {
      return;
    }
    if (button.dataset.kind === "parent") {
      use(button.dataset.id);
      return;
    }
    openPanel(button);
  });

  // From 600 px the panel is a popover under the breadcrumb, above it when the room below is short; on a phone the
  // stylesheet makes it a bottom sheet. Opened from a form (the Serves card's multi mode, #3296), it sits under the button
  // that opened it, as wide as it (360 px at least).
  function place(box, field) {
    for (const side of ["top", "left", "bottom", "maxHeight", "width"]) {
      box.style[side] = "";
    }
    if (phone()) {
      return;
    }
    const view = doc.defaultView;
    const at = (field ? field.anchor : nav).getBoundingClientRect();
    if (field) {
      box.style.width = `${Math.min(Math.max(at.width, 360), view.innerWidth - 32)}px`;
    }
    const width = box.offsetWidth;
    const room = view.innerHeight - at.bottom - 24;
    const above = at.top - 24;
    box.style.left = `${Math.max(16, Math.min(at.left, view.innerWidth - width - 16))}px`;
    if (room >= 320 || room >= above) {
      box.style.top = `${at.bottom + 6}px`;
      box.style.maxHeight = `${room}px`;
    } else {
      box.style.bottom = `${view.innerHeight - at.top + 6}px`;
      box.style.maxHeight = `${above}px`;
    }
  }

  function pickRow(row, onPick, onDrill, many = false) {
    const box = el("div", "nk-pick");
    if (row.self) {
      box.dataset.self = "";
    }
    const choose = el("button", "nk-pick-choose");
    choose.type = "button";
    choose.setAttribute("role", many ? "checkbox" : "radio");
    choose.setAttribute("aria-checked", String(row.checked));
    choose.dataset.id = row.id;
    const radio = el("span", "nk-pick-radio");
    radio.setAttribute("aria-hidden", "true");
    choose.append(radio);
    if (row.letters) {
      const tile = el("span", "nk-pick-tile", row.letters);
      tile.setAttribute("aria-hidden", "true");
      choose.append(tile);
    }
    const text = el("span", "nk-pick-text");
    const line = el("span", "nk-pick-line");
    if (row.lead) {
      line.append(el("b", "", row.lead), doc.createTextNode(` · ${row.line}`));
    } else {
      line.textContent = row.line;
    }
    text.append(el("span", "nk-pick-title", row.name), line);
    choose.append(text);
    choose.addEventListener("click", () => onPick(row.id));
    box.append(choose);
    if (row.drill) {
      const drill = el("button", "nk-pick-drill");
      drill.type = "button";
      drill.dataset.id = row.id;
      drill.setAttribute("aria-label", words().open(row.name));
      drill.append(glyph("chevron-right"));
      drill.addEventListener("click", () => onDrill(row.id));
      box.append(drill);
    }
    return box;
  }

  // field: null for the breadcrumb's panel; for the Projects an Environment serves (#3296), { anchor, values, many: true,
  // pick(ids) }: the same panel for that form only, no Organization and no "All Projects", the active Project left as it
  // was, a box to tick on each row, a tick that stays open, "Select with sub-projects" under a Project with children, and
  // Done. For a form's one node (#3417, a team's Owner), { anchor, value, one: true, title, organization, pick(id) }: the
  // same, a radio per row, a pick that closes it; organization ({name, line}) puts the Organization above the Projects,
  // picked as "".
  function openPanel(anchor, field = null) {
    if (state.open) {
      return null;
    }
    if (!state.tree && !state.reading && state.org) {
      reload();
    }
    const many = Boolean(field && field.many);
    const one = Boolean(field && field.one);
    // The Projects ticked when it opened: only those ticked since join the recent ones (#3296).
    const before = new Set(many ? field.values : []);
    // The Organization whose tree it shows: the form's (New environment's may be another than the bar's, #3296), else
    // the bar's; another one's tree is drawn from the Projects read for the bar.
    const orgOf = () => (many && field.org) || state.org;
    let other = { items: null, tree: null };
    const treeNow = () => {
      if (orgOf() === state.org || !state.items) {
        return orgOf() === state.org ? state.tree : null;
      }
      if (other.items !== state.items) {
        other = { items: state.items, tree: treeOf(state.items, orgOf()) };
      }
      return other.tree;
    };
    const ticked = (id) => many && field.values.includes(id);
    const checkedId = () => (field ? (one ? field.value || null : null) : active());
    const view = { at: openedAt(treeNow(), checkedId()), q: "", orgOpen: false };
    anchor.setAttribute("aria-expanded", "true");
    const resize = () => {
      if (state.open) {
        state.open.place();
      }
    };
    doc.defaultView.addEventListener("resize", resize);
    const done = kit.modal(anchor, (box, close) => {
      const texts = words();
      box.className = "nk-sheet";
      box.dataset.form = "popover";
      box.id = "context-panel";
      box.setAttribute("role", "dialog");
      const named = many ? texts.manyTitle : one ? String(field.title || "") : texts.context;
      box.setAttribute("aria-label", named);
      if (field) {
        box.dataset.for = many ? "many" : "one";
      }
      const handle = el("div", "nk-sheet-handle");
      handle.setAttribute("aria-hidden", "true");
      const head = el("header", "nk-sheet-head");
      const title = el("h2", "nk-sheet-title", named);
      const shut = el("button", "nk-icon-action");
      shut.type = "button";
      shut.dataset.act = "close";
      shut.setAttribute("aria-label", texts.close);
      shut.append(deps.icon("close"));
      shut.addEventListener("click", () => close(false));
      head.append(title, shut);
      const body = el("div", "nk-sheet-body nk-picker");
      const orgPart = el("div", "nk-picker-orgs");
      const search = el("label", "nk-find nk-picker-find");
      search.append(glyph("search", "nk-find-icon"));
      const input = el("input");
      input.type = "search";
      input.id = "context-find";
      input.placeholder = texts.find;
      input.setAttribute("aria-label", texts.find);
      input.autocomplete = "off";
      input.spellcheck = false;
      search.append(input);
      const list = el("div", "nk-picker-list");
      body.append(orgPart, search, list);
      box.append(handle, head, body);
      const done = many ? el("button", "nk-button nk-picker-done") : null;
      if (done) {
        done.type = "button";
        done.dataset.variant = "filled";
        done.dataset.act = "done";
        done.addEventListener("click", () => close(true));
        const bar = el("footer", "nk-picker-foot");
        bar.append(done);
        box.append(bar);
      }

      // A tick (many): the list drawn again with the focus where it was, on the row or the button that ticked.
      const ticks = (values, again) => {
        field.values = values;
        field.pick(values);
        renderList();
        const back = again && list.querySelector(again);
        if (back) {
          back.focus();
        }
      };
      const pick = (id) => {
        if (one) {
          close(true);
          field.pick(id || "");
          return;
        }
        if (many) {
          if (!id) {
            return;
          }
          const values = ticked(id) ? field.values.filter((each) => each !== id) : [...field.values, id];
          ticks(values, `.nk-pick-choose[data-id="${CSS.escape(id)}"]`);
          return;
        }
        close(true);
        if ((id || null) !== active()) {
          use(id);
        } else {
          keeper.choose(state.org, id || null);
        }
      };
      const drill = (id) => {
        view.at = id || null;
        renderList();
        const first = list.querySelector(".nk-pick-choose");
        if (first) {
          first.focus();
        }
      };

      function renderOrgs() {
        const t = words();
        if (field) {
          // Only for this form: the line says the active Project stays.
          const kept = active();
          const node = kept && state.tree ? state.tree.get(kept) : null;
          const name = node ? node.name : t.allProjects;
          const scope = el("p", "nk-picker-scope", one ? t.oneScope(name) : t.manyScope(name));
          if (!one || !field.organization) {
            orgPart.replaceChildren(scope);
            return;
          }
          // The Organization as one of the choices, above its Projects (the mockup's team owner).
          const group = el("div", "nk-picker-rows");
          group.setAttribute("role", "radiogroup");
          group.setAttribute("aria-label", t.organization);
          group.append(pickRow({ id: "", name: field.organization.name, letters: "", line: field.organization.line, lead: "", checked: field.value === "", drill: false }, pick));
          orgPart.replaceChildren(scope, el("h3", "nk-picker-title", t.organization), group);
          return;
        }
        const all = organizationsOf(deps.me());
        const now = organization();
        const line = el(all.length > 1 ? "button" : "div", "nk-picker-org");
        line.append(glyph("apartment", "nk-picker-org-icon"));
        const text = el("span", "nk-picker-org-text");
        text.append(el("small", "", t.organization), el("b", "", now ? now.name : ""));
        line.append(text);
        const rows = [];
        if (all.length > 1) {
          line.type = "button";
          line.setAttribute("aria-expanded", String(view.orgOpen));
          line.append(el("span", "nk-picker-org-trail", view.orgOpen ? t.close : t.change));
          line.addEventListener("click", () => {
            view.orgOpen = !view.orgOpen;
            renderOrgs();
            orgPart.querySelector(".nk-picker-org").focus();
          });
          if (view.orgOpen) {
            const group = el("div", "nk-picker-rows");
            group.setAttribute("role", "radiogroup");
            group.setAttribute("aria-label", t.organization);
            for (const each of all) {
              group.append(pickRow({ id: each.id, name: each.name, letters: "", line: "", lead: "", checked: Boolean(now && now.id === each.id), drill: false }, (id) => {
                const next = pickedOrganization(id, now);
                if (!next) {
                  view.orgOpen = false;
                  renderOrgs();
                  return;
                }
                close(true);
                keepOrganization(deps.storage, next.id);
                deps.go(next.hash);
              }));
            }
            rows.push(group);
          }
        }
        // The active Project's line (#3323): its path, and "Project details", which opens its detail.
        const detail = detailOf(now, pathOf(state.tree, active()), t);
        if (detail) {
          const link = el("a", "nk-picker-org nk-picker-detail");
          link.href = detail.hash;
          link.dataset.act = "details";
          link.append(glyph("account-tree", "nk-picker-org-icon"));
          const words = el("span", "nk-picker-org-text");
          words.append(el("small", "", detail.label), el("b", "", detail.path));
          link.append(words, el("span", "nk-picker-org-trail", detail.trail));
          link.addEventListener("click", (event) => {
            event.preventDefault();
            close(true);
            deps.go(detail.hash);
          });
          rows.push(link);
        }
        orgPart.replaceChildren(line, ...rows);
      }

      function renderList() {
        const t = words();
        const now = checkedId();
        const parts = [];
        if (view.q.trim()) {
          const found = foundOf(treeNow(), view.q, now);
          const head = el("div", "nk-picker-head");
          head.append(el("h3", "nk-picker-title", t.found(found.length)));
          const group = el("div", "nk-picker-rows");
          group.setAttribute("role", many ? "group" : "radiogroup");
          group.setAttribute("aria-label", t.projects);
          group.append(...found.map((row) => pickRow({ ...row, checked: many ? ticked(row.id) : row.checked }, pick, drill, many)));
          parts.push(head, group);
          if (!found.length) {
            parts.push(el("p", "nk-picker-none", t.none));
          }
          list.replaceChildren(...parts);
          return;
        }
        // Only the recent Projects the tree names: no id on screen before it answers.
        const recent = treeNow() ? keeper.recent(orgOf(), treeNow()) : [];
        if (recent.length) {
          const box = el("div", "nk-picker-recent");
          const lead = glyph("history", "nk-picker-recent-icon");
          const chips = el("div", "nk-chips");
          chips.setAttribute("role", "group");
          chips.setAttribute("aria-label", t.recent);
          for (const id of recent) {
            const chip = el("button", "nk-chip", treeNow().get(id).name);
            chip.type = "button";
            chip.dataset.id = id;
            chip.setAttribute("aria-pressed", String(many ? ticked(id) : id === now));
            chip.addEventListener("click", () => pick(id));
            chips.append(chip);
          }
          box.append(lead, chips);
          parts.push(box);
        }
        if (view.at && (!treeNow() || !treeNow().has(view.at))) {
          view.at = null;
        }
        const drilled = drillOf(treeNow(), view.at, now, organization(), t);
        const head = el("div", "nk-picker-head");
        if (drilled.head.up !== null) {
          const up = el("button", "nk-icon-action nk-picker-up");
          up.type = "button";
          up.setAttribute("aria-label", t.up);
          up.append(deps.icon("back"));
          up.addEventListener("click", () => drill(drilled.head.up));
          head.append(up);
        }
        head.append(el("h3", "nk-picker-title", drilled.head.title));
        const group = el("div", "nk-picker-rows");
        group.setAttribute("role", many ? "group" : "radiogroup");
        group.setAttribute("aria-label", t.projects);
        for (const row of drilled.rows.filter((each) => !field || each.id)) {
          group.append(pickRow({ ...row, checked: many ? ticked(row.id) : row.checked }, pick, drill, many));
          const under = many ? subsOf(treeNow(), row.id) : [];
          if (under.length > 1) {
            const every = under.every((each) => field.values.includes(each));
            const all = el("button", "nk-pick-subs", t.subsAll(every, under.length));
            all.type = "button";
            all.dataset.subs = row.id;
            all.addEventListener("click", () => ticks(subsToggled(treeNow(), row.id, field.values), `.nk-pick-subs[data-subs="${CSS.escape(row.id)}"]`));
            group.append(all);
          }
        }
        parts.push(head, group);
        list.replaceChildren(...parts);
        if (done) {
          done.textContent = t.manyDone(field.values.length);
        }
      }

      input.addEventListener("input", () => {
        view.q = input.value;
        renderList();
      });
      renderOrgs();
      renderList();
      state.open = {
        render: () => {
          renderOrgs();
          renderList();
        },
        place: () => place(box, field),
      };
      return phone() ? shut : input;
    });
    // The dialog is in the page now: placed under the breadcrumb before its first frame.
    if (state.open) {
      state.open.place();
    }
    done.then(() => {
      state.open = null;
      doc.defaultView.removeEventListener("resize", resize);
      if (field) {
        // The Projects ticked here join the recent ones once the panel closes, so its chips hold still while it is open;
        // those already ticked when it opened (an Edit's Projects) are no new choice.
        for (const id of (many ? field.values : []).filter((each) => !before.has(each))) {
          keeper.remember(orgOf(), id);
        }
        anchor.setAttribute("aria-expanded", "false");
        return;
      }
      const kind = anchor.dataset.kind;
      drawCrumb();
      // The breadcrumb was drawn again: the focus goes back to the part that opened the panel (by its role: org, fold,
      // project or all), else to the current part, unless it went somewhere else in between (another screen's form).
      const focused = doc.activeElement;
      if (!focused || focused === doc.body || !focused.isConnected) {
        const again = nav.querySelector(`.context-part[data-kind="${kind}"]`) || nav.querySelector('.context-part[aria-current="true"]');
        if (again) {
          again.focus();
        }
      }
    });
    return done;
  }

  // The Projects an Environment serves (#3296): the panel in its multi mode, values the ids ticked; pick(ids) on every
  // tick; org: the form's Organization when it is not the bar's. Resolves once it closes.
  function chooseMany(anchor, { values = [], pick = () => {}, org = null } = {}) {
    return openPanel(anchor, { anchor, values: [...values], many: true, org, pick }) || Promise.resolve(false);
  }

  // A form's one node (#3417, a team's Owner): value the id chosen ("" the Organization, null none); title the panel's;
  // organization {name, line} offers the Organization, else only Projects; pick(id) once one is picked. The active
  // Project stays. Resolves once it closes.
  function chooseOne(anchor, { value = null, title = "", organization = null, pick = () => {} } = {}) {
    return openPanel(anchor, { anchor, value, one: true, title, organization, pick }) || Promise.resolve(false);
  }

  // A wider or narrower window may fit the whole path again, or no longer.
  doc.defaultView.addEventListener("resize", () => {
    if (!nav.hidden) {
      drawCrumb();
    }
  });
  // Another tab's change of Organization is this one's too, unless an Organization's own address says which here: drawing then would
  // write that one back, and two tabs would answer each other for ever.
  doc.defaultView.addEventListener("storage", (event) => {
    const now = organization();
    if ((event.key === ORGANIZATION || event.key === null) && (now ? now.id : null) !== state.org) {
      draw();
    }
  });
  if (deps.wide && deps.wide.addEventListener) {
    deps.wide.addEventListener("change", () => {
      drawCrumb();
      if (state.open) {
        state.open.place();
      }
    });
  }

  draw();
  return {
    draw,
    reload,
    current: () => (organization() || { id: null }).id,
    project: () => active(),
    place: owner,
    paths,
    // The paths by a tree read now, for a sentence that says whose an object is; null when it could not be read.
    pathsNow: async () => ((await reload()) ? paths() : null),
    // A screen is read again: so is the tree, at most once a minute.
    due: () => {
      if (state.org && Date.now() - askedAt >= TREE_EVERY_MS) {
        reload();
      }
    },
    // The Projects screen's Make active (#3326): as a pick in the panel, said in a snack.
    activate: (id) => {
      if ((id || null) !== active()) {
        use(id);
      }
    },
    tree: () => state.tree,
    // The tree of the Organization that is the current one now, null while the one read is another's.
    treeNow: () => (state.org === (organization() || { id: null }).id ? state.tree : null),
    chooseMany,
    chooseOne,
  };
}
