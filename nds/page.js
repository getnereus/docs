// The pages the docs build writes (scripts/docs/nds_pages.py, #3672) work without this module: their address alone says which
// tab and which state show. It adds the theme's button, the current link's name for a screen reader, and keeps the focus on
// the link pressed.
const { nereusTheme } = window;

// An address that opened an entry in one theme before the pages were redesigned (?theme=<id>) still opens the live entry; the index has none.
if (document.querySelector("[data-nds-tab]") && new URLSearchParams(location.search).has("theme")) location.replace(`live.html${location.search}${location.hash}`);

const button = document.querySelector(".nds-mode");
const names = new Map([["auto", "automatic"], ...nereusTheme.themes.map((theme) => [theme.id, theme.name.toLowerCase()])]);

function sayTheme() {
  const choice = nereusTheme.choice();
  button.setAttribute("aria-label", `Theme: ${names.get(choice)}. Change it`);
  button.title = button.getAttribute("aria-label");
  // The list's third theme and the ones after it take the icon of their base.
  const mode = choice === "auto" ? "auto" : nereusTheme.themes.find((theme) => theme.id === choice).base;
  for (const icon of button.children) icon.toggleAttribute("hidden", icon.dataset.ndsMode !== mode);
}
button.addEventListener("click", () => {
  nereusTheme.choose(nereusTheme.next());
  sayTheme();
});
button.hidden = false;
sayTheme();

// The current link of a list: the one the address names, else the first.
let pressed = null;
function current() {
  for (const list of document.querySelectorAll(".nds-tabs, .nds-parts")) {
    const links = [...list.querySelectorAll("a")];
    const now = links.find((link) => link.hash === location.hash) || links[0];
    for (const link of links) link.toggleAttribute("aria-current", link === now);
    if (now) now.setAttribute("aria-current", "true");
  }
  if (pressed && pressed.offsetParent) pressed.focus({ preventScroll: true });
  pressed = null;
}
document.addEventListener("click", (event) => {
  pressed = event.target.closest(".nds-tabs a, .nds-parts a");
});
window.addEventListener("hashchange", current);
current();
