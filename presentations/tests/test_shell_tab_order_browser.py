"""The way of the Tab key through the portal's shell (#3250), on a phone and on a desktop: "Skip to content", the top bar, the menu,
the row of the tabs, the screen's content, the status bar and the FAB last. An entry of the menu chosen by the keyboard gives the
focus to the screen's content, and one chosen by a pointer leaves it where it was."""
import importlib.machinery
import importlib.util
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


roles = load("roles_browser", HERE / "test_roles_browser.py")
navigation = load("navigation_browser", HERE / "test_portal_navigation_browser.py")
still_page = roles.still_page
PHONE, DESK = (390, 844), (1280, 800)
SIZES = pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desktop"])
ORDER = ["skip", "app-bar", "tabs", "shell-row", "content", "status-bar", "shell-fab-zone"]
# The part of the shell that has the focus; the page itself, once the last stop is passed, is none.
PART = """() => {
  const at = document.activeElement;
  if (!at || at === document.body) { return null; }
  const part = at.closest("#skip, #app-bar, #tabs, #shell-row, main.card, #status-bar, #shell-fab-zone");
  return part ? part.id || "content" : at.outerHTML.slice(0, 120);
}"""
IN_CONTENT = f"() => ({PART})() === 'content'"
SKIP_AWAY = "() => document.getElementById('skip').getBoundingClientRect().bottom <= 0"


def opened_at(opened, size, route):
  page = opened(roles.roles_stand(), size, "light", roles.org.NOW, route)
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  page.locator(f"#{route.removeprefix('#/')} .nk-split:not([data-loading])").first.wait_for()
  page.evaluate("() => document.activeElement && document.activeElement.blur()")
  return page


def parts_by_tab(page, presses=150):
  """The parts of the shell in the order Tab reaches them from the page's start, each named once per visit."""
  found = []
  for _ in range(presses):
    page.keyboard.press("Tab")
    part = page.evaluate(PART)
    if part is None or (part == "skip" and found and found[-1] != "skip"):
      return found
    if not found or found[-1] != part:
      found.append(part)
  raise AssertionError(f"Tab never left the page: {found}")


@SIZES
@pytest.mark.parametrize("route", ["#/roles", "#/organizations"])
def test_tab_goes_through_the_bar_and_the_menu_before_the_content_and_the_fab_is_last(still_page, size, route):
  opened, _ = still_page
  page = opened_at(opened, size, route)
  found = parts_by_tab(page)
  assert found == [part for part in ORDER if part in found]
  assert {"skip", "app-bar", "content"} <= set(found)
  # A phone's closed drawer is off the path (#3336); a desktop's pinned menu is on it.
  assert ("tabs" in found) == (size == DESK)
  if page.locator("#shell-fab").is_visible():
    assert found[-1] == "shell-fab-zone"


@SIZES
def test_skip_to_content_shows_with_the_focus_and_gives_it_to_the_content(still_page, size):
  opened, expect = still_page
  page = opened_at(opened, size, "#/roles")
  skip = page.get_by_role("button", name="Skip to content")
  page.wait_for_function(SKIP_AWAY)
  page.keyboard.press("Tab")
  expect(skip).to_be_focused()
  # Whole inside the window (a viewport ratio of 1 fails on a fraction of a pixel).
  at = skip.bounding_box()
  assert at["x"] >= 0 and at["y"] >= 0 and at["x"] + at["width"] <= size[0], at
  page.keyboard.press("Enter")
  expect(page.locator("main.card")).to_be_focused()
  expect(page).to_have_url(re.compile("#/roles$"))
  page.wait_for_function(SKIP_AWAY)
  page.keyboard.press("Tab")
  page.wait_for_function(IN_CONTENT)


@SIZES
def test_an_entry_chosen_by_the_keyboard_gives_the_focus_to_the_content(still_page, size):
  opened, expect = still_page
  page = opened_at(opened, size, "#/roles")
  entry = page.locator('#tabs [data-tab="organizations"]')
  if size == PHONE:
    page.locator("#menu").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#tabs")).to_have_attribute("data-open", "")
  area = entry.evaluate("(node) => node.closest('.menu-panel').dataset.panelOf")
  button = page.locator(f'#tabs button[data-area="{area}"]')
  if button.get_attribute("aria-expanded") == "false":
    button.focus()
    page.keyboard.press("Enter")
    # An area that only opens keeps the focus on its own row.
    expect(button).to_be_focused()
  entry.focus()
  page.keyboard.press("Enter")
  page.locator("#organizations:not([hidden])").wait_for()
  expect(page.locator("#scrim")).to_be_hidden()
  expect(page.locator("main.card")).to_be_focused()
  page.keyboard.press("Tab")
  page.wait_for_function(IN_CONTENT)


def test_an_entry_chosen_by_the_pointer_keeps_the_focus_on_it(still_page):
  opened, expect = still_page
  page = opened_at(opened, DESK, "#/roles")
  navigation.through_the_menu(page, "organizations")
  page.locator("#organizations:not([hidden])").wait_for()
  expect(page.locator('#tabs [data-tab="organizations"]')).to_be_focused()
