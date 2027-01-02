"""A list has no band between its tabs and its table (#4911): from 840 px on, refresh is at the top right, where an opened item's is, and
the time of the last read in the status line; the Home's line goes the same way, its gear beside the refresh (the mockup
docs/specs/portal-pattern/home-widgets.html). NEREUS_SHOTS=<folder> keeps a picture of each step. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


items = load("item_tabs_browser_bar", HERE / "test_item_tabs_browser.py")
roles = load("roles_browser_bar", HERE / "test_roles_browser.py")
projects = load("projects_table_browser_bar", HERE / "test_projects_table_browser.py")
home = load("portal_home_browser_bar", HERE / "test_portal_home_browser.py")
rooms, baseline, lists, lists_page = items.rooms, items.baseline, items.lists, items.lists_page
roles_page, tree_page = roles.still_page, projects.still_page
portal_page = home.portal_page

WIDE = [(1280, 800), (1920, 1080)]
SCHEMES = ["light", "dark"]
SCREEN_AT = items.SCREEN_AT
REFRESH = '#app-item [data-act="refresh"]'
UPDATED = re.compile(r"^updated \d")


def shot(page, step, scheme):
  if os.environ.get("NEREUS_SHOTS"):
    page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"{step}-{page.viewport_size['width']}-{scheme}.png"))


def place(page):
  page.locator(REFRESH).wait_for()
  box = page.locator(REFRESH).bounding_box()
  return [round(box[key]) for key in ("x", "y", "width", "height")]


def bare(page, expect, screen, table):
  """Refresh at the top right and the time in the status line, no line over the table, which starts where the line was."""
  expect(page.locator(table)).to_be_visible()
  expect(page.locator("#app-item").get_by_role("button", name="Refresh", exact=True)).to_be_visible()
  expect(page.locator(f"{screen} .nk-refresh:visible")).to_have_count(0)
  expect(page.locator("#shell-updated")).to_have_text(UPDATED)
  expect(page.locator("#shell-live")).to_be_hidden()
  box = page.locator(REFRESH).bounding_box()
  assert box["y"] < 64 and box["x"] > page.viewport_size["width"] - 150, box
  above = page.evaluate("() => Math.max(...[...document.querySelectorAll('#app-bar, #reef-tabs, #shell-commands')].map((node) => node.getBoundingClientRect().bottom))")
  gap = page.locator(table).bounding_box()["y"] - above
  assert 0 <= gap < 30, gap


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("size", WIDE)
def test_the_rooms_list_has_its_refresh_where_an_opened_room_s_is(lists_page, size, scheme):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, size, "rooms", scheme=scheme)
  bare(page, expect, SCREEN_AT, f"{SCREEN_AT} .nk-data-table")
  shot(page, "rooms-list", scheme)
  there = place(page)
  page.evaluate("() => { location.hash = '#/rooms/rooms/ops'; }")
  expect(page.locator(f"{SCREEN_AT} .nk-itab-name")).to_be_visible()
  expect(page.locator("#app-item").get_by_role("button", name="Commands")).to_be_visible()
  assert place(page) == there


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("size", WIDE)
def test_the_roles_list_has_its_refresh_where_an_opened_role_s_is(roles_page, size, scheme):
  opened, expect = roles_page
  page = opened(roles.roles_stand(), size, scheme, roles.org.NOW, "#/roles")
  page.locator("#roles:not([hidden]) #roles-split:not([data-loading]):not([hidden])").wait_for()
  bare(page, expect, "#roles", "#roles .nk-data-table")
  shot(page, "roles-list", scheme)
  there = place(page)
  page.evaluate("() => { location.hash = '#/roles/release-manager'; }")
  expect(page.locator("#roles .nk-itab-head")).to_be_visible()
  expect(page.locator("#app-item").get_by_role("button", name="Commands")).to_be_visible()
  assert place(page) == there


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("size", WIDE)
def test_the_projects_list_has_its_refresh_where_an_opened_project_s_is(tree_page, size, scheme):
  opened, expect = tree_page
  page = projects.projects.opened_on(opened, projects.org.org_stand(), size, scheme=scheme)
  bare(page, expect, "#projects", projects.TABLE)
  shot(page, "projects-list", scheme)
  there = place(page)
  page.evaluate("(hash) => { location.hash = hash; }", f"#/projects/projects/{projects.API}")
  expect(page.locator("#projects .nk-itab-head")).to_be_visible()
  expect(page.locator("#app-item").get_by_role("button", name="Commands")).to_be_visible()
  expect(page.locator("#projects .nk-refresh:visible")).to_have_count(0)
  assert place(page) == there


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("size", WIDE)
def test_the_home_has_its_refresh_and_its_gear_in_the_top_bar(portal_page, size, scheme):
  opened, expect = portal_page
  home.SIZES[str(size[0])] = size
  page = home.opened_home(opened, home.BUSY, str(size[0]), scheme=scheme, person={**home.navigation.ANA, "user": "ana"})
  bar = page.locator("#app-item")
  gear = bar.locator("#home-arrange")
  expect(bar.get_by_role("button", name="Refresh", exact=True)).to_be_visible()
  expect(gear).to_be_visible()
  expect(page.locator("#home .nk-refresh:visible")).to_have_count(0)
  expect(page.locator("#shell-updated")).to_have_text(re.compile(r"^Updated .+, and every 30 s while this page is open$"))
  expect(page.locator("#shell-live")).to_be_hidden()
  # Both are in sight by now: the refresh first, then the gear.
  first, second = (each.bounding_box() for each in (page.locator(REFRESH), gear))
  assert first["x"] < second["x"], (first, second)
  shot(page, "home", scheme)
  # Arrange takes the bar, and Done gives the focus back to the gear.
  gear.focus()
  page.keyboard.press("Enter")
  page.locator(".nk-groups").wait_for()
  expect(bar).to_be_hidden()
  page.keyboard.press("Escape")
  expect(gear).to_be_focused()


def test_the_keyboard_reaches_the_refresh_of_a_list_and_keeps_the_focus(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, WIDE[0], "rooms")
  again = page.locator("#app-item").get_by_role("button", name="Refresh", exact=True)
  again.focus()
  with page.expect_request(lambda asked: asked.url.endswith("/v1/rooms/rooms"), timeout=5000):
    page.keyboard.press("Enter")
  expect(again).to_have_attribute("aria-busy", "false")
  expect(again).to_be_focused()


def test_offline_a_list_says_so_in_the_status_line_and_over_the_table(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, WIDE[0], "rooms")
  expect(page.locator(f"{SCREEN_AT} .nk-refresh:visible")).to_have_count(0)
  page.context.set_offline(True)
  expect(page.locator("#shell-live")).to_have_text("Offline")
  expect(page.locator(f"{SCREEN_AT} .nk-refresh:visible")).to_have_count(1)
  expect(page.locator(f"{SCREEN_AT} .nk-refresh-text:visible")).to_have_text(re.compile("^Offline · last read "))
  page.context.set_offline(False)
  expect(page.locator(f"{SCREEN_AT} .nk-refresh:visible")).to_have_count(0)


def test_on_a_phone_the_list_keeps_its_line(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, (390, 844), "rooms")
  expect(page.locator(f"{SCREEN_AT} .nk-refresh:visible")).to_have_count(1)
  expect(page.locator("#app-item")).to_be_hidden()


def test_a_failed_read_stays_said_with_its_retry_while_the_next_one_runs(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, WIDE[0], "rooms")
  again = page.locator("#app-item").get_by_role("button", name="Refresh", exact=True)
  page.route("**/v1/rooms/rooms", lambda route: route.fulfill(status=503, json={"error": {"code": "Unavailable", "message": "try later"}}))
  again.click()
  line = page.locator(f"{SCREEN_AT} .nk-pane-list > .nk-refresh")
  expect(line).to_contain_text("Could not update")
  expect(page.locator("#shell-live")).to_be_visible()
  held = []
  page.route("**/v1/rooms/rooms", lambda route: held.append(route))
  retry = line.get_by_role("button", name="Retry")
  retry.focus()
  page.keyboard.press("Enter")
  expect(page.locator(REFRESH)).to_have_attribute("aria-busy", "true")
  # The read is on its way: what failed is still said, and Retry stays under the pointer.
  expect(line).to_contain_text("Could not update")
  expect(retry).to_be_focused()
  held[0].fulfill(status=200, json={"items": rooms.ROOMS})
  expect(line).to_be_hidden()
  expect(page.locator(REFRESH)).to_be_focused()


def test_the_focus_goes_to_the_top_bar_when_the_window_grows_past_the_line(lists_page):
  opened, expect = lists_page
  page, _ = rooms.opened_at(opened, (800, 900), "rooms")
  page.locator(f'{SCREEN_AT} .nk-pane-list > .nk-refresh [data-act="refresh"]').focus()
  page.set_viewport_size({"width": 1280, "height": 900})
  expect(page.locator(f"{SCREEN_AT} .nk-refresh:visible")).to_have_count(0)
  expect(page.locator(REFRESH)).to_be_focused()


def test_the_home_s_gear_keeps_the_focus_when_its_line_is_drawn_again_and_when_the_window_grows(portal_page):
  opened, expect = portal_page
  home.SIZES["800"] = (800, 900)
  page = home.opened_home(opened, home.BUSY, "800", person={**home.navigation.ANA, "user": "ana"})
  gear = page.locator("#home-arrange")
  gear.focus()
  # What the portal draws every 10 s, and on every read.
  page.evaluate("() => window.dispatchEvent(new Event('online'))")
  expect(gear).to_be_focused()
  page.set_viewport_size({"width": 1280, "height": 900})
  expect(page.locator("#app-item > #home-arrange")).to_be_focused()
