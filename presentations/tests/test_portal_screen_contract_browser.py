"""What a screen declares to the portal's shell (#2948, ADR 0038 amended), in a real browser: a small fixture screen sends
nereus-heading with its tabs, its actions and its live state, the shell draws the tabs row, the FAB or the FAB menu at the
bottom right (#3153) and the status bar's left, and a pick reaches the screen (tab(id), act(id), back()). A screen that sends none of the fields
draws as before. The portal's real files (index.html, app.js, app.css, screens.js) on the stand of the navigation tests.
Skips when there is no browser."""
import pathlib
import re
import time

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_browser", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page
rect = navigation.rect

# The fixture: what the portal gave it, a button per declaration, and every pick the shell told it, in order.
FIXTURE = """customElements.define("%s", class extends HTMLElement {
  connectedCallback() {
    const say = (detail) => this.dispatchEvent(new CustomEvent("nereus-heading", { bubbles: true, composed: true, detail }));
    const line = (name, text) => {
      const p = document.createElement("p");
      p.className = name;
      p.textContent = text;
      return p;
    };
    const picked = line("picked", "");
    const tell = (word) => { picked.textContent += word + " "; };
    this.tab = (id) => { tell("tab:" + id); say({ tab: id }); };
    this.act = (id) => tell("act:" + id);
    this.back = () => { tell("back"); say({ title: null }); };
    const tabs = [{ id: "decide", label: "%s", count: 2 }, { id: "mine", label: "My requests" }, { id: "history", label: "History", count: 0 }];
    const all = { tabs, tab: "decide", action: { id: "new", label: "%s" }, live: { on: true, updated: "2026-12-08T08:07:00Z" } };
    const says = {
      declare: () => say(all),
      beside: () => say({ title: "trial-env-1702", back: false }),
      one: () => say({ title: "trial-env-1702", back: "Back to the requests" }),
      marked: () => say({ tabs: tabs.map((each) => (each.id === "mine" ? { ...each, mark: { tone: "failed", label: "<b>1</b> failed" } } : each)) }),
      paused: () => say({ live: { on: false } }),
      two: () => say({ actions: [{ id: "create", label: "New environment", icon: "cloud" }, { id: "apply", label: "Apply a file" }] }),
      clear: () => say({ title: null, back: null, tabs: null, tab: null, actions: null, live: null }),
      frame: () => this.setAttribute("data-frame", "split"),
    };
    const buttons = Object.entries(says).map(([name, run]) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = name;
      button.textContent = name;
      button.addEventListener("click", run);
      return button;
    });
    this.replaceChildren(line("given", [this.appBar, this.kit, this.split, this.actionKit].join(" ")), picked, ...buttons);
  }
});
"""


def fixture(reef="fixture", tab="Fixture", element="nereus-fixture", first="To decide", action="New session"):
  return {"reef": reef, "tab": tab, "element": element, "module": f"{element}.js", "icon": "waves", "source": FIXTURE % (element, first, action)}


def on_fixture(opened, width=1440, height=900, locale="en-US", items=None, **words):
  page = opened(items or [fixture(**words), navigation.TIDE], width=width, height=height, locale=locale)
  navigation.through_the_menu(page, "fixture")
  page.locator("nereus-fixture .declare").wait_for()
  return page


def test_the_portal_gives_a_screen_the_bar_the_kit_the_split_frame_and_the_kit_s_menu(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  expect(page.locator("nereus-fixture .given")).to_have_text("true /kit.css /split.js /actions.js")


def still(page, timeout_ms=3000):
  """Waits until no animation runs (the FAB menu's pills rise), polling from Python: the CSP refuses an eval."""
  end = time.monotonic() + timeout_ms / 1000
  while page.evaluate("document.getAnimations().filter((each) => each.playState === 'running').length") and time.monotonic() < end:
    page.wait_for_timeout(50)


def fab_in_its_corner(page, width, height):
  """The FAB sits at the bottom right, inside the window, above the status bar (and a phone's navigation bar)."""
  box, bar = rect(page, "#shell-fab"), rect(page, "#status-bar")
  assert box["x"] + box["width"] <= width and box["x"] + box["width"] >= width - 32, box
  assert box["y"] + box["height"] <= bar["y"] + 0.5 and box["y"] + box["height"] >= bar["y"] - 32, (box, bar)
  top = rect(page, "#app-bar")
  assert box["y"] >= top["y"] + top["height"]


def test_a_screen_s_tabs_action_and_live_state_reach_the_shell_and_a_pick_reaches_the_screen(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  navigation.menu_width(page, 244)
  # Before it declares anything: no row, no action, nothing at the status bar's left.
  for hidden in ("#reef-tabs", "#shell-fab", "#shell-live", "#shell-updated"):
    expect(page.locator(hidden)).to_be_hidden()
  page.locator("nereus-fixture .declare").click()
  own = page.locator("#reef-tabs [data-own]")
  expect(own).to_have_count(3)
  expect(own.nth(0)).to_have_text("To decide2")
  expect(own.nth(0).locator(".tab-count")).to_have_text("2")
  # A count of none, and a count of zero, show no number.
  expect(own.nth(1).locator(".tab-count")).to_have_count(0)
  expect(own.nth(2).locator(".tab-count")).to_have_count(0)
  assert [own.nth(n).get_attribute("aria-selected") for n in range(3)] == ["true", "false", "false"]
  assert all(own.nth(n).get_attribute("role") == "tab" for n in range(3))
  # The row is the shell's: 42 px under the top bar, the tabs at the left, each as wide as its name.
  row, top = rect(page, "#reef-tabs"), rect(page, "#app-bar")
  assert row["y"] == pytest.approx(top["y"] + top["height"], abs=1) and row["height"] == pytest.approx(42, abs=1)
  first, last = rect(page, "#reef-tabs [data-own] >> nth=0"), rect(page, "#reef-tabs [data-own] >> nth=2")
  assert first["x"] <= 244 + 24 and last["x"] + last["width"] < 244 + 420
  # One action (the older field, a list of one): the round plus, its name its aria-label (#3509), at the bottom right; the
  # top bar has none.
  action = page.locator("#shell-fab")
  expect(action).to_be_visible()
  expect(action).to_have_attribute("aria-label", "New session")
  expect(action).to_have_text("")
  expect(action).not_to_have_attribute("aria-haspopup", "menu")
  fab_in_its_corner(page, 1440, 900)
  expect(page.locator("#shell-action")).to_have_count(0)
  # Live and the time of the last update at the status bar's left.
  expect(page.locator("#shell-live")).to_be_visible()
  expect(page.locator("#shell-live")).to_have_text("Live")
  expect(page.locator("#shell-updated")).to_have_text(re.compile(r"^updated \d\d:\d\d( [AP]M)?$"))
  # A pick reaches the screen, which says what is selected now.
  own.nth(2).click()
  expect(page.locator("nereus-fixture .picked")).to_have_text("tab:history ")
  own = page.locator("#reef-tabs [data-own]")
  assert [own.nth(n).get_attribute("aria-selected") for n in range(3)] == ["false", "false", "true"]
  # The keyboard stays on the tab it picked, though the row was drawn again.
  assert page.evaluate("document.activeElement.dataset.own") == "history"
  action.click()
  expect(page.locator("nereus-fixture .picked")).to_have_text("tab:history act:new ")
  # Not live: the bar says so, with no time.
  page.locator("nereus-fixture .paused").click()
  expect(page.locator("#shell-live")).to_have_text("Manual")
  expect(page.locator("#shell-updated")).to_be_hidden()
  # null clears each: the row, the FAB and the bar's left go.
  page.locator("nereus-fixture .clear").click()
  for hidden in ("#reef-tabs", "#shell-fab", "#shell-live", "#shell-updated"):
    expect(page.locator(hidden)).to_be_hidden()


def test_a_tab_s_mark_is_an_icon_with_the_screen_s_words_never_markup(portal_page):
  """#4757: any screen may declare it; the words are its title and part of the tab's name, and the tab keeps the focus."""
  opened, expect = portal_page
  page = on_fixture(opened)
  page.locator("nereus-fixture .declare").click()
  mine = page.locator('#reef-tabs [data-own="mine"]')
  before = rect(page, '#reef-tabs [data-own="history"]')
  mine.focus()
  page.locator("nereus-fixture .marked").dispatch_event("click")
  mark = mine.locator(".tab-mark")
  expect(mark).to_have_attribute("title", "<b>1</b> failed")
  expect(mark.locator("svg")).to_be_visible()
  expect(mark.locator("b")).to_have_count(0)
  expect(mine).to_have_accessible_name("My requests <b>1</b> failed")
  expect(mine).to_have_text("My requests")
  expect(mine).to_be_focused()
  assert rect(page, '#reef-tabs [data-own="history"]') == before
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs .tab-mark")).to_have_count(0)


def test_what_a_screen_declared_shows_only_while_it_is_the_screen_shown(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  for destination in ("ideas", "status"):
    navigation.through_the_menu(page, destination)
    expect(page.locator("#reef-tabs")).to_be_hidden()
    expect(page.locator("#reef-tabs [data-own]")).to_have_count(0)
    expect(page.locator("#shell-fab")).to_be_hidden()
  # The home says its own live state, never the fixture's.
  expect(page.locator("#shell-live")).to_have_text("Live")
  navigation.through_the_menu(page, "fixture")
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  expect(page.locator("#shell-fab")).to_be_visible()


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_two_actions_are_the_fab_menu_and_a_pick_reaches_the_screen(portal_page, width, height):
  opened, expect = portal_page
  page = on_fixture(opened, width=width, height=height)
  page.locator("nereus-fixture .two").click()
  fab = page.locator("#shell-fab")
  # The speed dial (#3509): the plus with no label, Create its name.
  expect(fab).to_have_attribute("aria-label", "Create")
  expect(fab).to_have_text("")
  expect(fab).to_have_attribute("aria-haspopup", "menu")
  expect(fab).to_have_attribute("aria-expanded", "false")
  fab_in_its_corner(page, width, height)
  items = page.locator("#shell-fab-items [role=menuitem]")
  expect(page.locator("#shell-fab-items")).to_be_hidden()
  fab.click()
  expect(fab).to_have_attribute("aria-expanded", "true")
  expect(items).to_have_count(2)
  expect(items.nth(0)).to_have_text("New environment")
  expect(items.nth(1)).to_have_text("Apply a file")
  # The entries rise above the FAB, inside the window, and the first takes the focus.
  still(page)
  for n in range(2):
    box = rect(page, f"#shell-fab-items [role=menuitem] >> nth={n}")
    assert box["y"] + box["height"] <= rect(page, "#shell-fab")["y"] and box["x"] >= 0 and box["x"] + box["width"] <= width
  expect(items.nth(0)).to_be_focused()
  # Escape closes it and gives the focus back.
  page.keyboard.press("Escape")
  expect(page.locator("#shell-fab-items")).to_be_hidden()
  expect(fab).to_be_focused()
  fab.click()
  items.nth(1).click()
  expect(page.locator("nereus-fixture .picked")).to_have_text("act:apply ")
  expect(page.locator("#shell-fab-items")).to_be_hidden()
  expect(fab).to_have_attribute("aria-expanded", "false")


def test_with_an_item_open_the_fab_stays_the_plus_with_its_label_as_the_tooltip(portal_page):
  """#3509: closed, the FAB is the round plus whether an item is open or not (the extended FAB of #3153 is retired)."""
  opened, expect = portal_page
  page = on_fixture(opened)
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", "New session")
  page.locator("nereus-fixture .beside").click()
  fab = page.locator("#shell-fab")
  expect(fab).to_have_attribute("title", "New session")
  expect(fab).to_have_attribute("aria-label", "New session")
  still(page)
  box = rect(page, "#shell-fab")
  assert box["width"] == pytest.approx(56, abs=1) and box["height"] == pytest.approx(56, abs=1)
  fab.click()
  expect(page.locator("nereus-fixture .picked")).to_have_text("act:new ")
  # The item closes: the same plus, the same label.
  page.locator("nereus-fixture .one").click()
  page.locator("#app-back").click()
  expect(fab).to_have_attribute("aria-label", "New session")
  expect(fab).to_have_text("")


def test_an_item_beside_its_list_has_its_title_in_the_path_and_no_back_arrow(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  page.locator("nereus-fixture .beside").click()
  expect(page.locator("#app-title")).to_have_text("trial-env-1702")
  expect(page.locator("#app-subtitle")).to_have_text("Fixture")
  expect(page.locator("#app-back")).to_be_hidden()
  # A screen showing one item alone (a label, as before #2948) has the arrow, which calls its back().
  page.locator("nereus-fixture .one").click()
  expect(page.locator("#app-back")).to_be_visible()
  expect(page.locator("#app-back")).to_have_attribute("aria-label", "Back to the requests")
  page.locator("#app-back").click()
  expect(page.locator("nereus-fixture .picked")).to_have_text("back ")
  expect(page.locator("#app-title")).to_have_text("Fixture")
  expect(page.locator("#app-back")).to_be_hidden()


def test_an_older_screen_that_declares_nothing_draws_as_before(portal_page):
  opened, expect = portal_page
  page = opened([navigation.TIDE, navigation.USAGE], width=1440, height=900)
  navigation.through_the_menu(page, "ideas")
  expect(page.locator("nereus-tide p")).to_have_text("Tide")
  expect(page.locator("#app-title")).to_have_text("Tide")
  for hidden in ("#reef-tabs", "#shell-fab", "#shell-live", "#shell-updated", "#app-back"):
    expect(page.locator(hidden)).to_be_hidden()
  assert rect(page, "main.card")["y"] == pytest.approx(56 + 1, abs=1)


def test_a_reef_of_several_screens_keeps_its_screens_as_the_row_s_tabs(portal_page):
  opened, expect = portal_page
  items = [fixture(reef="presentations", tab="Sessions"), {**navigation.PRESENTATIONS[1]}, navigation.TIDE]
  page = opened(items, width=1440, height=900)
  navigation.through_the_menu(page, "presentations")
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs [data-screen]:visible")).to_have_count(2)
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(0)
  # Its action and its live state are still the shell's to draw.
  expect(page.locator("#shell-fab")).to_be_visible()
  expect(page.locator("#shell-live")).to_be_visible()


@pytest.mark.parametrize("width", [340, 390])
@pytest.mark.parametrize("locale,first,action", [("en-US", "To decide", "New session"), ("pt-BR", "Para decidir", "Nova sessão")])
def test_on_a_phone_the_tabs_stay_inside_their_bar_and_the_fab_in_its_corner(portal_page, width, locale, first, action):
  opened, expect = portal_page
  page = on_fixture(opened, width=width, height=844, locale=locale, first=first, action=action)
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  expect(page.locator("#shell-fab")).to_have_attribute("aria-label", action)
  fab_in_its_corner(page, width, 844)
  top = rect(page, "#app-bar")
  for selector in ("#avatar", "#app-title"):
    box = rect(page, selector)
    assert box["x"] >= 0 and box["x"] + box["width"] <= width + 0.5, selector
    assert box["y"] >= top["y"] and box["y"] + box["height"] <= top["y"] + top["height"] + 0.5, selector
  assert page.evaluate("(() => { const title = document.getElementById('app-title'); return title.scrollWidth <= title.clientWidth; })()")
  # The row scrolls sideways on its own, never the page.
  assert page.evaluate("document.documentElement.scrollWidth") <= width
  assert rect(page, "#reef-tabs")["width"] == pytest.approx(width, abs=1)


@pytest.mark.parametrize("width,height", [(390, 844), (1440, 900)])
def test_a_screen_that_is_a_frame_gets_the_whole_content_area_with_no_padding(portal_page, width, height):
  opened, expect = portal_page
  page = on_fixture(opened, width=width, height=height)
  before = rect(page, "nereus-fixture")
  page.locator("nereus-fixture .frame").click()
  expect(page.locator("nereus-fixture")).to_have_attribute("data-frame", "split")
  area, frame = rect(page, "main.card"), rect(page, "nereus-fixture")
  assert before["x"] > area["x"]
  for key in ("x", "y", "width", "height"):
    assert frame[key] == pytest.approx(area[key], abs=1), key
  # The area no longer scrolls: each pane of the frame does.
  assert page.evaluate("getComputedStyle(document.querySelector('main.card')).overflowY") == "hidden"
  # Another screen keeps the content's own padding and scroll.
  navigation.through_the_menu(page, "ideas")
  assert rect(page, "nereus-tide")["x"] > rect(page, "main.card")["x"]
  assert page.evaluate("getComputedStyle(document.querySelector('main.card')).overflowY") == "auto"
