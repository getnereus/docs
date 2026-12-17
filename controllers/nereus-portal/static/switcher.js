// The current Organization (#2893, spec 0017 "Several Organizations"): the route's on the Organizations screens, else
// the last one chosen in this browser (localStorage, its id), else the first of GET /v1/me; an id /v1/me no longer lists
// gives way to the first. Picking another opens its screen (#/organizations/<id>), whatever screen is shown, and keeps
// it; picking the current one changes nothing. The bar's button that drew it gave way to the context's breadcrumb
// (#3292, context.js): its first part is the Organization, and its panel lists the Organizations of a person in more
// than one, in /v1/me's order, the current one checked.
//
// Pure, so node runs it (test_switcher.mjs).

import { hashOf, organizationsOf, routeOf } from "./organizations.js";

export const KEY = "nereus.organization";
const ID = /^[a-z0-9][a-z0-9-]{0,62}$/;

// The current Organization ({id, name}) or null: the route's, else the one kept, else the first; only one /v1/me lists.
export function currentOrganization(me, route, stored) {
  const all = organizationsOf(me);
  const find = (id) => (id ? all.find((each) => each.id === id) : undefined);
  return find(route && route.org) || find(stored) || all[0] || null;
}

// The button's label: "Organization" stays untranslated, as the portal names the kind.
export function labelOf(name) {
  return name ? `Organization: ${name}` : "Organization";
}

// What the bar shows: the button only for more than one Organization, its name and label, and the kit menu's entries.
export function switcherOf(me, current) {
  const all = organizationsOf(me);
  const id = current ? current.id : "";
  return {
    shown: all.length > 1,
    name: current ? current.name : "",
    label: labelOf(current ? current.name : ""),
    items: all.map((each) => ({ id: each.id, label: each.name, icon: "apartment", checked: each.id === id })),
  };
}

// What a pick does: null for the current one or no pick (the menu only closes), else the Organization to keep and open.
export function picked(id, current) {
  if (!id || (current && current.id === id)) {
    return null;
  }
  return { id, hash: hashOf({ org: id }) };
}

// The id kept in this browser, or null: a storage that refuses, or a value that is no id, reads as none.
export function storedOf(storage) {
  try {
    const value = storage ? storage.getItem(KEY) : null;
    return typeof value === "string" && ID.test(value) ? value : null;
  } catch {
    return null;
  }
}

export function keep(storage, id) {
  try {
    if (storage && storedOf(storage) !== id) {
      storage.setItem(KEY, id);
    }
  } catch {
    // Not kept: the switch still holds for this page.
  }
}
