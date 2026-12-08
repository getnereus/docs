"""The portal's menu never jumps on load (#2943), in headless Chromium on the navigation tests' stand with a slow
GET /v1/screens: a recorder samples the menu at every animation frame from the page's start, so each test reads what a
person saw while the API had not answered. The mode of the last visit (the bar, the rail or the drawer) holds from the
first paint, and the menu shows only once its destinations and groups are laid out. Skips when there is no browser."""
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation_stand", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page

# One sample per animation frame: whether the menu is there (not [hidden]) and can be seen (not visibility: hidden), the
# mode on <html>, the menu's box, its destinations and group headings, and the room the body leaves for it.
RECORDER = """
window.__menu = [];
(function tick() {
  const tabs = document.getElementById("tabs");
  if (tabs && document.body) {
    const box = tabs.getBoundingClientRect();
    const body = getComputedStyle(document.body);
    window.__menu.push({
      there: !tabs.hidden,
      seen: !tabs.hidden && getComputedStyle(tabs).visibility !== "hidden",
      nav: document.documentElement.dataset.nav || null,
      y: box.y, width: box.width, height: box.height,
      tabs: tabs.querySelectorAll("[data-tab]").length,
      groups: tabs.querySelectorAll(".drawer-group").length,
      room: body.paddingLeft + " " + body.paddingBottom,
    });
  }
  requestAnimationFrame(tick);
})();
"""
REMEMBER = "try { window.localStorage.setItem('nereus.nav', '%s'); } catch (error) {}\n"
SIX_REEFS = [*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE, *navigation.MORE]
FEW_REEFS = [*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE]


def frames(page):
  found = page.evaluate("window.__menu")
  there = [frame for frame in found if frame["there"]]
  # The API was slow: the home was on the screen for many frames before the screens arrived.
  assert len(there) > 20, len(there)
  return found, there, [frame for frame in found if frame["seen"]]


def test_on_a_computer_the_remembered_drawer_is_at_the_left_with_its_groups_from_the_first_frame_it_shows(portal_page):
  opened, expect = portal_page
  page = opened(SIX_REEFS, width=1440, height=900, script=RECORDER + REMEMBER % "drawer", slow=1)
  found, there, seen = frames(page)
  # The mode never waits for the API: the drawer from the first frame, and the page's room for it never changes.
  assert {frame["nav"] for frame in found} == {"drawer"}
  assert {frame["room"] for frame in there} == {"16px 16px"}
  # Never at the bottom, never the rail: whenever it can be seen it is the drawer, whole, with every destination and group.
  assert seen and all(frame["y"] == 0 and frame["height"] == 900 and frame["width"] == 320 for frame in there)
  assert {(frame["tabs"], frame["groups"] > 0) for frame in seen} == {(7, True)}
  page.locator("#menu").click()
  navigation.settled(page, lambda box: box["x"] == 0)
  expect(page.locator("#tabs .drawer-group").first).to_be_visible()


def test_on_a_computer_the_rail_keeps_its_place_and_shows_only_with_every_destination(portal_page):
  opened, expect = portal_page
  page = opened(FEW_REEFS, width=1440, height=900, script=RECORDER, slow=1)
  found, there, seen = frames(page)
  assert {frame["nav"] for frame in found} == {"bar"}
  # At the side from the first frame, never at the bottom; its room is kept while it waits, so nothing moves when it shows.
  assert {frame["room"] for frame in there} == {"112px 16px"}
  assert all(frame["y"] == 0 and frame["height"] == 900 and frame["width"] == 96 for frame in there)
  assert len(seen) < len(there)
  assert {frame["tabs"] for frame in seen} == {4}
  expect(page.locator("#tabs")).to_be_visible()


def test_on_a_phone_the_remembered_mode_holds_from_the_first_paint(portal_page):
  opened, expect = portal_page
  page = opened(SIX_REEFS, script=RECORDER + REMEMBER % "drawer", slow=1)
  found, there, seen = frames(page)
  assert {frame["nav"] for frame in found} == {"drawer"}
  assert len({frame["room"] for frame in there}) == 1
  assert all(frame["height"] == 844 for frame in there)
  assert {(frame["tabs"], frame["groups"] > 0) for frame in seen} == {(7, True)}


def test_on_a_phone_the_bar_shows_only_with_every_destination_and_keeps_its_place_meanwhile(portal_page):
  opened, expect = portal_page
  page = opened(FEW_REEFS, script=RECORDER, slow=1)
  found, there, seen = frames(page)
  assert {frame["nav"] for frame in found} == {"bar"}
  # The bar's room is kept while it waits, so nothing moves when it shows.
  assert len({frame["room"] for frame in there}) == 1
  assert len(seen) < len(there)
  assert {frame["tabs"] for frame in seen} == {4}
  expect(page.locator("#tabs")).to_be_visible()


def test_the_mode_the_count_chose_is_kept_for_the_next_visit(portal_page):
  opened, expect = portal_page
  page = opened(SIX_REEFS)
  navigation.settled(page, lambda box: box["x"] + box["width"] <= 0)
  assert page.evaluate("window.localStorage.getItem('nereus.nav')") == "drawer"
  page = opened(FEW_REEFS, script=REMEMBER % "drawer")
  expect(page.locator("#tabs")).to_be_visible()
  assert page.evaluate("window.localStorage.getItem('nereus.nav')") == "bar"


def test_the_menu_still_shows_when_the_screens_do_not_load(portal_page):
  opened, expect = portal_page
  page = opened([], api={"/v1/screens": (503, {"error": {"code": 503, "message": "cannot read the screens"}})})
  expect(page.locator("#tabs")).to_be_visible()
  assert page.locator("#tabs [data-tab]").count() == 1
