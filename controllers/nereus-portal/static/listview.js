// The lists' Group by and Sort (#3259 built them in the Organizations, #3293 in the Teams; extracted at #3297, the
// Environments, per #3289's rule: a shared piece leaves its screen at its second use). The mockup:
// docs/specs/0017-user-onboarding/project-picker.html. Each list keeps its choice on the device through its screen's
// kept; this module only reads and orders. Pure functions, so node runs them (test_listview.mjs).

export const SORT_DEFAULT = { key: "name", dir: "asc" };

const own = (list, value) => Array.isArray(list) && list.includes(value);

// A kept order ("field:dir") read back; an unknown field or direction gives Name ascending.
export function sortOf(kept, keys, fallback = SORT_DEFAULT) {
  const [key, dir] = String(kept || "").split(":");
  return own(keys, key) && (dir === "asc" || dir === "desc") ? { key, dir } : { ...fallback };
}

// A kept group read back; an unknown one gives the list's default.
export function groupOf(kept, keys, fallback = "none") {
  return own(keys, kept) ? kept : fallback;
}

// The order after a pick of the Sort menu or a click on a column title: a direction keeps the field, the field chosen
// again reverses it, another field starts ascending.
export function nextSort(now, picked) {
  if (picked === "asc" || picked === "desc") {
    return { key: now.key, dir: picked };
  }
  return { key: picked, dir: picked === now.key && now.dir === "asc" ? "desc" : "asc" };
}

// The Sort menu's entries for the kit's menu(anchor, groups): the fields, then the order; words { fields, dirNames }.
export function sortMenu(keys, now, words) {
  return [
    keys.map((key) => ({ id: key, label: words.fields[key], checked: now.key === key })),
    ["asc", "desc"].map((dir) => ({ id: dir, label: words.dirNames[dir], checked: now.dir === dir })),
  ];
}

// The Group by menu's entries: one group of the choices, "none" among them.
export function groupMenu(keys, now, labels) {
  return [keys.map((key) => ({ id: key, label: labels[key], checked: now === key }))];
}

// A column title's aria-sort: its direction when it is the active one, else none.
export function ariaSort(now, key) {
  return now.key === key ? (now.dir === "asc" ? "ascending" : "descending") : null;
}

const byText = (a, b) => String(a).localeCompare(String(b), "en");

// A comparison by value(row): text alphabetically, numbers as numbers, dir "asc" or "desc"; a value with nothing to
// compare (null or undefined: Never, No lead) goes last in both directions; a tie by name(row), ascending.
export function compare(value, dir, name) {
  const sign = dir === "desc" ? -1 : 1;
  return (x, y) => {
    const [a, b] = [value(x), value(y)];
    const none = [a, b].map((each) => each === null || each === undefined);
    if (none[0] !== none[1]) {
      return none[0] ? 1 : -1;
    }
    if (!none[0]) {
      const found = typeof a === "string" || typeof b === "string" ? byText(a, b) : a - b;
      if (found) {
        return sign * found;
      }
    }
    return byText(name(x), name(y));
  };
}

// The rows in groups by label(row), each label once with its rows in their order: [{ label, rows }]. The labels follow
// `order` when given (the ones it does not name after them, by name), else by name; those in `last` go last, in its order.
export function grouped(rows, label, { order = null, last = [] } = {}) {
  const groups = new Map();
  for (const row of Array.isArray(rows) ? rows : []) {
    const key = label(row);
    groups.set(key, [...(groups.get(key) || []), row]);
  }
  const rank = (key) => (own(last, key) ? 1e6 + last.indexOf(key) : order && own(order, key) ? order.indexOf(key) : order ? 1e3 : 0);
  return [...groups]
    .sort(([a], [b]) => rank(a) - rank(b) || byText(a, b))
    .map(([key, list]) => ({ label: key, rows: list }));
}
