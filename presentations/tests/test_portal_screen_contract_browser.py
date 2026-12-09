"""What a screen declares to the portal's shell (#2948, ADR 0038 amended), in a real browser: a small fixture screen sends
nereus-heading with its tabs, its main action and its live state, the shell draws the tabs row, the top bar's action and
the status bar's left, and a pick reaches the screen (tab(id), act(id), back()). A screen that sends none of the fields
draws as before. The portal's real files (index.html, app.js, app.css, screens.js) on the stand of the navigation tests.
Skips when there is no browser."""
import pathlib
import re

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
      paused: () => say({ live: { on: false } }),
      clear: () => say({ title: null, back: null, tabs: null, tab: null, action: null, live: null }),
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
    this.replaceChildren(line("given", [this.appBar, this.kit, this.split].join(" ")), picked, ...buttons);
  }
});
"""


def fixture(reef="fixture", tab="Fixture", element="nereus-fixture", first="To decide", action="New session"):
  return {"reef": reef, "tab": tab, "element": element, "module": f"{element}.js", "icon": "waves", "source": FIXTURE % (element, first, action)}


def on_fixture(opened, width=1440, height=900, locale="en-US", items=None, **words):
  page = opened(items or [fixture(**words), navigation.TIDE], width=width, height=height, locale=locale)
  page.locator('#tabs [data-tab="fixture"]').click()
  page.locator("nereus-fixture .declare").wait_for()
  return page


def test_the_portal_gives_a_screen_the_bar_the_kit_and_the_split_frame(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  expect(page.locator("nereus-fixture .given")).to_have_text("true /kit.css /split.js")


def test_a_screen_s_tabs_action_and_live_state_reach_the_shell_and_a_pick_reaches_the_screen(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  navigation.menu_width(page, 244)
  # Before it declares anything: no row, no action, nothing at the status bar's left.
  for hidden in ("#reef-tabs", "#shell-action", "#shell-live", "#shell-updated"):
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
  # The main action in the top bar, inside it.
  action = page.locator("#shell-action")
  expect(action).to_be_visible()
  expect(action).to_have_text("New session")
  box = rect(page, "#shell-action")
  assert box["y"] >= top["y"] and box["y"] + box["height"] <= top["y"] + top["height"] and box["x"] + box["width"] <= 1440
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
  # null clears each: the row, the action and the bar's left go.
  page.locator("nereus-fixture .clear").click()
  for hidden in ("#reef-tabs", "#shell-action", "#shell-live", "#shell-updated"):
    expect(page.locator(hidden)).to_be_hidden()


def test_what_a_screen_declared_shows_only_while_it_is_the_screen_shown(portal_page):
  opened, expect = portal_page
  page = on_fixture(opened)
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  for destination in ("ideas", "status"):
    page.locator(f'#tabs [data-tab="{destination}"]').click()
    expect(page.locator("#reef-tabs")).to_be_hidden()
    expect(page.locator("#reef-tabs [data-own]")).to_have_count(0)
    expect(page.locator("#shell-action")).to_be_hidden()
  # The home says its own live state, never the fixture's.
  expect(page.locator("#shell-live")).to_have_text("Live")
  page.locator('#tabs [data-tab="fixture"]').click()
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  expect(page.locator("#shell-action")).to_be_visible()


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
  page.locator('#tabs [data-tab="ideas"]').click()
  expect(page.locator("nereus-tide p")).to_have_text("Tide")
  expect(page.locator("#app-title")).to_have_text("Tide")
  for hidden in ("#reef-tabs", "#shell-action", "#shell-live", "#shell-updated", "#app-back"):
    expect(page.locator(hidden)).to_be_hidden()
  assert rect(page, "main.card")["y"] == pytest.approx(52, abs=1)


def test_a_reef_of_several_screens_keeps_its_screens_as_the_row_s_tabs(portal_page):
  opened, expect = portal_page
  items = [fixture(reef="presentations", tab="Sessions"), {**navigation.PRESENTATIONS[1]}, navigation.TIDE]
  page = opened(items, width=1440, height=900)
  page.locator('#tabs [data-tab="presentations"]').click()
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs [data-screen]:visible")).to_have_count(2)
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(0)
  # Its action and its live state are still the shell's to draw.
  expect(page.locator("#shell-action")).to_be_visible()
  expect(page.locator("#shell-live")).to_be_visible()


@pytest.mark.parametrize("width", [340, 390])
@pytest.mark.parametrize("locale,first,action", [("en-US", "To decide", "New session"), ("pt-BR", "Para decidir", "Nova sessão")])
def test_on_a_phone_the_tabs_and_the_action_stay_inside_their_bars(portal_page, width, locale, first, action):
  opened, expect = portal_page
  page = on_fixture(opened, width=width, height=844, locale=locale, first=first, action=action)
  page.locator("nereus-fixture .declare").click()
  expect(page.locator("#reef-tabs [data-own]")).to_have_count(3)
  expect(page.locator("#shell-action")).to_have_text(action)
  top = rect(page, "#app-bar")
  for selector in ("#shell-action", "#avatar", "#app-title"):
    box = rect(page, selector)
    assert box["x"] >= 0 and box["x"] + box["width"] <= width + 0.5, selector
    assert box["y"] >= top["y"] and box["y"] + box["height"] <= top["y"] + top["height"] + 0.5, selector
  # The action never covers the title, and the avatar stays at the end.
  title, button, avatar = rect(page, "#app-title"), rect(page, "#shell-action"), rect(page, "#avatar")
  assert title["x"] + title["width"] <= button["x"] + 0.5 and button["x"] + button["width"] <= avatar["x"] + 0.5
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
  page.locator('#tabs [data-tab="ideas"]').click()
  assert rect(page, "nereus-tide")["x"] > rect(page, "main.card")["x"]
  assert page.evaluate("getComputedStyle(document.querySelector('main.card')).overflowY") == "auto"
