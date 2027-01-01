// The keys of every row of tabs (#4495, WAI-ARIA's tabs that open on Enter), one helper for the shell's rows and the ones a
// Reef draws: Left and Right move the focus round the row, Home and End go to its ends, and moving opens nothing, since
// opening a tab may read from the API; Enter or Space, the button's own click, opens. A row is a role="tablist" with its
// role="tab" buttons and their aria-selected: listen(document) hears it wherever it is, in an open shadow root too. A row
// that answers a key itself keeps it (preventDefault), and a radio group is no row of tabs.

const STEPS = { ArrowRight: 1, ArrowLeft: -1 };

const tabsOf = (row) => [...row.querySelectorAll('[role="tab"]')];
const usable = (tab) => !tab.disabled && tab.getAttribute("aria-disabled") !== "true" && tab.getClientRects().length > 0;
const focusedOf = (row) => {
  const active = row.getRootNode().activeElement;
  return tabsOf(row).find((tab) => tab === active) || null;
};

// Where a key leads from tab at of count, or -1 for a key that is not the row's.
export function targetOf(key, at, count) {
  if (key === "Home" || key === "End") {
    return key === "Home" ? 0 : count - 1;
  }
  return Object.hasOwn(STEPS, key) ? (at + STEPS[key] + count) % count : -1;
}

// One tab of the row is on the Tab key's path: the focused one, so Tab leaves the row from it, else the chosen one.
export function settle(row) {
  const tabs = tabsOf(row);
  const shown = tabs.filter(usable);
  const stop = focusedOf(row) || shown.find((tab) => tab.getAttribute("aria-selected") === "true") || shown[0];
  for (const tab of tabs) {
    tab.tabIndex = tab === stop || !stop ? 0 : -1;
  }
  row.addEventListener("focusout", left);
}

function left(event) {
  // The window left with the focus still on a tab is not the row left.
  if (!event.currentTarget.contains(event.relatedTarget) && !focusedOf(event.currentTarget)) {
    settle(event.currentTarget);
  }
}

// Shows a tab whole in a row wider than its window, moving the row alone: scrollIntoView would move the page too.
export function reveal(row, tab) {
  const style = row.ownerDocument.defaultView.getComputedStyle(row);
  const room = parseFloat(style.scrollPaddingLeft) || 0;
  const box = row.getBoundingClientRect();
  const at = tab.getBoundingClientRect();
  const before = at.left - box.left - room;
  // The padding at the end holds what covers the row there (Arrange, #3631).
  const after = at.right - box.right + Math.max(room, parseFloat(style.paddingRight) || 0);
  if (before < 0) {
    row.scrollLeft += before;
  } else if (after > 0) {
    row.scrollLeft += Math.min(after, before);
  }
}

export function focusTab(row, tab) {
  tab.focus({ preventScroll: true });
  settle(row);
  reveal(row, tab);
}

function pressed(event) {
  const from = event.composedPath()[0];
  const tab = from && from.closest ? from.closest('[role="tab"]') : null;
  const row = tab && tab.closest('[role="tablist"]');
  if (!row) {
    return;
  }
  // Any key first, Tab among them: it is heard before the focus moves, so Tab leaves a row nobody walked, or one clicked
  // since. Not on focusin: a focus that moves inside one shadow root never reaches the document.
  settle(row);
  if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  const shown = tabsOf(row).filter(usable);
  const to = targetOf(event.key, shown.indexOf(tab), shown.length);
  if (to < 0 || !shown[to]) {
    return;
  }
  event.preventDefault();
  focusTab(row, shown[to]);
}

export function listen(doc) {
  doc.addEventListener("keydown", pressed);
}
