"""The portal's rows of tabs by keyboard alone (#4495, static/tabs.js), in a real browser: Left and Right move the focus
round the row, Home and End go to its ends, and moving opens nothing; Enter or Space opens. Tab enters a row at the chosen
tab and leaves it. A hidden or a disabled tab is skipped, and a row drawn again keeps the focus and never scrolls the page.
The rows: a screen's own tabs, a Reef's screens, the wall's, and a row a Reef draws in its own shadow root.
Skips when there is no browser."""
import pytest
from test_portal_screen_contract_browser import navigation

portal_page = navigation.portal_page
SHELL = "#reef-tabs [data-own={}]"
WALL = "#wall-tabs [data-wall-tab={}]"
INNER = "nereus-rows .inner-{}"
ASIDE = ("ArrowUp", "ArrowDown", "Alt+ArrowRight", "Control+ArrowRight", "Shift+ArrowRight")

# Six tabs declared to the shell, more than a phone's width, and a row of the screen's own with a hidden and a disabled tab;
# "again" on the window is a refresh of Live, "fewer" takes the tab in the middle away.
FIXTURE = """customElements.define("nereus-rows", class extends HTMLElement {
  connectedCallback() {
    const say = (detail) => this.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, composed: true, detail }));
    const names = ["topics", "queues", "subscriptions", "dead-letters", "schemas", "access"];
    const row = (ids) => ids.map((id, n) => ({ id, label: "The " + id, count: n }));
    this.attachShadow({ mode: "open" }).innerHTML = `<p class="picked"></p><button type="button" class="before">Before</button>
      <div role="tablist">${["one", "gone", "off", "two", "three"].map((id) => `<button type="button" role="tab" class="inner-${id}"
        aria-selected="${id === "one"}">${id}</button>`).join("")}</div>
      <div role="radiogroup" class="nk-segmented"><button type="button" role="radio" class="day">Day</button></div>
      <button type="button" class="after">After</button><div class="tall"></div>`;
    const find = (name) => this.shadowRoot.querySelector("." + name);
    find("inner-gone").hidden = true;
    find("inner-off").disabled = true;
    find("tall").style.height = "3000px";
    const tell = (word) => { find("picked").textContent += word + " "; };
    this.shadowRoot.querySelector("[role=tablist]").addEventListener("click", (event) => tell("inner:" + event.target.textContent));
    this.tab = (id) => { tell("tab:" + id); say({ tab: id }); };
    say({ tabs: row(names), tab: "queues", live: { on: true, updated: "2026-12-08T08:07:00Z" } });
    window.addEventListener("again", () => say({ tabs: row(names), live: { on: true, updated: "2026-12-08T08:08:00Z" } }));
    window.addEventListener("fewer", () => say({ tabs: row(names.filter((id) => id !== "subscriptions")) }));
  }
});
"""
ROWS = {"reef": "fixture", "tab": "Rows", "element": "nereus-rows", "module": "rows.js", "icon": "waves", "source": FIXTURE}


def on_rows(opened, **size):
  page = opened([ROWS, navigation.TIDE], **{"width": 1440, "height": 900, **size})
  navigation.through_the_menu(page, "fixture")
  page.locator(SHELL.format("access")).wait_for(state="attached")
  return page


def walk(page, expect, row, steps):
  """Presses each key and finds the focus on the tab it leads to."""
  for key, tab in steps:
    page.keyboard.press(key)
    expect(page.locator(row.format(tab))).to_be_focused()


def sent(page, event):
  page.evaluate("(name) => { window.dispatchEvent(new Event(name)); }", event)


def test_a_screen_s_tabs_are_walked_by_keyboard_and_only_enter_or_space_opens(portal_page):
  opened, expect = portal_page
  page = on_rows(opened)
  picked = page.locator("nereus-rows .picked")
  page.locator(SHELL.format("queues")).focus()
  walk(page, expect, SHELL, [("ArrowRight", "subscriptions"), ("ArrowLeft", "queues"), ("Home", "topics"), ("ArrowLeft", "access"),
                             ("ArrowRight", "topics"), ("End", "access")])
  # Another key, or an arrow with a modifier (the browser's own back), is not the row's.
  walk(page, expect, SHELL, [(key, "access") for key in ASIDE if not key.startswith("Alt")])
  expect(picked).to_have_text("")
  expect(page.locator(SHELL.format("queues"))).to_have_attribute("aria-selected", "true")
  page.keyboard.press("Enter")
  expect(picked).to_have_text("tab:access ")
  expect(page.locator(SHELL.format("access"))).to_have_attribute("aria-selected", "true")
  expect(page.locator(SHELL.format("access"))).to_be_focused()
  walk(page, expect, SHELL, [("Home", "topics")])
  page.keyboard.press("Space")
  expect(picked).to_have_text("tab:access tab:topics ")
  expect(page.locator(SHELL.format("topics"))).to_be_focused()


def test_tab_enters_the_row_at_the_chosen_tab_and_leaves_it(portal_page):
  opened, expect = portal_page
  page = on_rows(opened)
  page.locator("nereus-rows .before").focus()
  page.keyboard.press("Shift+Tab")
  expect(page.locator(SHELL.format("queues"))).to_be_focused()
  # Left from a tab that is not the chosen one, the row is entered at the chosen one again.
  for moved in ("Home", "End"):
    page.keyboard.press(moved)
    page.keyboard.press("Tab")
    expect(page.locator("nereus-rows .before")).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(page.locator(SHELL.format("queues"))).to_be_focused()


def test_a_row_drawn_again_keeps_the_focus_and_never_scrolls_the_page(portal_page):
  opened, expect = portal_page
  page = on_rows(opened, width=390, height=844)
  page.locator(SHELL.format("queues")).focus()
  walk(page, expect, SHELL, [("End", "access"), ("ArrowLeft", "schemas")])
  # A mark on the node: the same element, not one drawn in its place, so a Space held over a refresh still opens.
  page.locator(SHELL.format("schemas")).evaluate("(tab) => { tab.dataset.mark = 'same'; }")
  scrolled = page.evaluate_handle("""() => {
    const all = [document.scrollingElement, ...document.querySelectorAll("main, #screen, #screen > *")];
    const box = all.find((each) => { each.scrollTop = 300; return each.scrollTop === 300; });
    window.addEventListener("where", () => { document.body.dataset.where = String(box.scrollTop); });
    return box;
  }""")
  assert scrolled.as_element(), "nothing scrolls on this page"
  sent(page, "again")
  expect(page.locator("#shell-updated")).to_contain_text("08")
  expect(page.locator(SHELL.format("schemas"))).to_be_focused()
  expect(page.locator(SHELL.format("schemas"))).to_have_attribute("data-mark", "same")
  # A row with other tabs is built anew: the focus still stays on its tab.
  sent(page, "fewer")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(5)
  expect(page.locator(SHELL.format("schemas"))).to_be_focused()
  expect(page.locator(SHELL.format("schemas"))).to_be_in_viewport(ratio=0)
  sent(page, "where")
  expect(page.locator("body")).to_have_attribute("data-where", "300")
  page.keyboard.press("Tab")
  expect(page.locator("nereus-rows .before")).to_be_focused()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_focused_tab_shows_whole_with_its_ring_on_a_phone(portal_page, scheme):
  opened, expect = portal_page
  page = on_rows(opened, width=390, height=844, scheme=scheme)
  colour = page.evaluate("""() => {
    const probe = document.body.appendChild(document.createElement("i"));
    probe.style.color = "var(--nereus-primary)";
    const colour = getComputedStyle(probe).color;
    probe.remove();
    return colour;
  }""")
  page.locator(SHELL.format("queues")).focus()
  for key, tab in (("End", "access"), ("ArrowRight", "topics"), ("ArrowLeft", "access"), ("ArrowLeft", "schemas")):
    walk(page, expect, SHELL, [(key, tab)])
    at = page.locator(SHELL.format(tab))
    expect(at).to_be_in_viewport(ratio=1)
    # The ring is inside the tab: the row cuts what passes its edge.
    expect(at).to_have_css("outline-style", "solid")
    expect(at).to_have_css("outline-offset", "-2px")
    expect(at).to_have_css("outline-color", colour)


def test_a_reef_s_screens_are_walked_and_enter_opens_one(portal_page):
  opened, expect = portal_page
  page = opened([*navigation.PRESENTATIONS, navigation.TIDE], width=1440, height=900)
  navigation.through_the_menu(page, "presentations")
  tabs = page.locator("#reef-tabs [data-screen]:visible")
  expect(tabs).to_have_count(2)
  tabs.nth(0).focus()
  # The other Reefs' tabs are in the row too, hidden: End stops at this Reef's last.
  page.keyboard.press("End")
  expect(tabs.nth(1)).to_be_focused()
  expect(tabs.nth(0)).to_have_attribute("aria-selected", "true")
  page.keyboard.press("ArrowRight")
  expect(tabs.nth(0)).to_be_focused()
  page.keyboard.press("ArrowLeft")
  page.keyboard.press("Enter")
  expect(tabs.nth(1)).to_have_attribute("aria-selected", "true")
  expect(tabs.nth(1)).to_be_focused()
  expect(tabs.nth(1)).to_have_attribute("tabindex", "0")
  expect(tabs.nth(0)).to_have_attribute("tabindex", "-1")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_wall_s_tabs_are_walked_by_keyboard(portal_page, scheme):
  opened, expect = portal_page
  page = navigation.home(opened([], width=1280, height=720, scheme=scheme, api=navigation.ENVIRONMENTS))
  page.goto(page.stand.url + "/#/wall/environments")
  navigation.wall(page)
  overview = page.locator(WALL.format("overview"))
  expect(overview).to_have_attribute("tabindex", "0")
  overview.focus()
  walk(page, expect, WALL, [("ArrowRight", "history"), ("ArrowRight", "live"), ("ArrowLeft", "history"), ("Home", "live"), ("End", "history")])
  expect(page.locator(WALL.format("history"))).to_have_css("outline-style", "solid")
  expect(overview).to_have_attribute("aria-selected", "true")
  page.keyboard.press("Enter")
  expect(page.locator(WALL.format("history"))).to_have_attribute("aria-selected", "true")
  expect(page.locator("#wall-soon")).to_be_visible()
  expect(page.locator(WALL.format("history"))).to_be_focused()


def test_a_row_in_a_reef_s_own_shadow_root_skips_the_hidden_and_the_disabled_and_a_radio_group_is_left_alone(portal_page):
  opened, expect = portal_page
  page = on_rows(opened)
  page.locator(INNER.format("one")).focus()
  walk(page, expect, INNER, [("ArrowRight", "two"), ("End", "three"), ("ArrowRight", "one"), ("ArrowLeft", "three")])
  page.keyboard.press("Tab")
  expect(page.locator("nereus-rows .day")).to_be_focused()
  walk(page, expect, "nereus-rows .{}", [(key, "day") for key in ("ArrowRight", "Home", "End")])
  page.keyboard.press("Shift+Tab")
  expect(page.locator(INNER.format("one"))).to_be_focused()
  expect(page.locator("nereus-rows .picked")).to_have_text("")


def test_a_row_nobody_walked_with_the_arrows_is_one_stop_of_the_tab_key(portal_page):
  opened, expect = portal_page
  page = on_rows(opened)
  # The Reef draws no tabindex: from above the row is entered at its first tab, and the next Tab leaves it.
  page.locator("nereus-rows .before").focus()
  walk(page, expect, "nereus-rows .{}", [("Tab", "inner-one"), ("Tab", "day"), ("Shift+Tab", "inner-one"), ("Shift+Tab", "before")])


def test_a_row_nobody_walked_is_left_backwards_in_one_step_and_then_entered_at_the_chosen_tab(portal_page):
  opened, expect = portal_page
  page = on_rows(opened)
  page.locator("nereus-rows .day").focus()
  walk(page, expect, "nereus-rows .{}", [("Shift+Tab", "inner-three"), ("Shift+Tab", "before"), ("Tab", "inner-one")])


def test_tab_leaves_the_row_from_a_tab_that_was_clicked_after_the_arrows(portal_page):
  opened, expect = portal_page
  page = on_rows(opened)
  page.locator(INNER.format("one")).focus()
  walk(page, expect, INNER, [("ArrowRight", "two")])
  page.locator(INNER.format("one")).click()
  expect(page.locator(INNER.format("one"))).to_be_focused()
  walk(page, expect, "nereus-rows .{}", [("Tab", "day")])
