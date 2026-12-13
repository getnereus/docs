"""The shell's FAB never covers a screen's content (#3237): a Session open on one pane declares no action, and beside the
list its controls keep the FAB's room, so no FAB sits over its Next; Usage's Week scrolls its last card above the FAB; the extended FAB folds while the content scrolls down and unfolds
at the top; while New day off is open, no FAB. In headless Chromium inside the real portal, with leagore's and the usage
reference's real screens on their stand-in APIs. Skips when there is no browser."""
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


split = load("presentations_split_fab_room", HERE / "test_presentations_split_browser.py")
usage = load("usage_shell_fab_room", HERE / "test_usage_shell_browser.py")
screen = split.screen
usage_shell = usage.usage_shell

SESSIONS = "nereus-presentations-drive"


def apart(one, other):
  """Two boxes that do not intersect."""
  return (one["x"] + one["width"] <= other["x"] or other["x"] + other["width"] <= one["x"]
          or one["y"] + one["height"] <= other["y"] or other["y"] + other["height"] <= one["y"])


def fab_shown(page):
  return page.evaluate("!document.getElementById('shell-fab-zone').hidden")


@pytest.mark.parametrize("size", [(390, 844), (1440, 900)])
def test_an_open_session_has_no_fab_over_its_next_and_new_session_once_closed(screen, size):
  opened, expect = screen
  stand, page = opened(width=size[0], height=size[1])
  if size[0] < 748:
    page.locator(f"{SESSIONS} .nk-pane-row").first.click()
  expect(page.locator(f"{SESSIONS} .nk-item-head .nk-item-title")).to_contain_text("platform-day")
  following = page.locator(f"{SESSIONS} [data-role=next]")
  expect(following).to_be_visible()
  page.wait_for_timeout(300)
  # On one pane the Session takes the screen and no FAB shows; beside the list New session stays, above Next's row.
  assert fab_shown(page) == (size[0] >= 748)
  if fab_shown(page):
    assert apart(page.locator("#shell-fab").bounding_box(), following.bounding_box())
  page.locator(f"{SESSIONS} [data-split-close]:visible, {SESSIONS} [data-role=back]:visible").first.click()
  expect(page.locator("#shell-fab")).to_have_text("New session")


def test_week_s_last_card_scrolls_above_the_fab_on_a_phone(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  usage.settled(page)
  page.evaluate("document.querySelector('main.card').scrollTop = 1e6")
  page.wait_for_timeout(200)
  last = page.locator("nereus-usage #board .nk-card").last.bounding_box()
  fab = page.locator("#shell-fab").bounding_box()
  assert last["y"] + last["height"] <= fab["y"], (last, fab)


def test_the_extended_fab_folds_while_scrolling_down_and_unfolds_at_the_top(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  usage.settled(page)
  fab = page.locator("#shell-fab")
  expect(fab).not_to_have_attribute("data-folded", "")
  page.locator("main.card").hover()
  page.mouse.wheel(0, 400)
  expect(fab).to_have_attribute("data-folded", "")
  page.evaluate("document.querySelector('main.card').scrollTop = 0")
  expect(fab).not_to_have_attribute("data-folded", "")


def test_new_day_off_shows_no_fab_and_it_comes_back_once_marked(usage_shell):
  opened, expect = usage_shell
  page = opened(390, 844)
  usage.settled(page)
  page.locator("#shell-fab").click()
  screen = page.locator("nereus-usage")
  expect(screen.locator(".nk-item-title > span:first-child")).to_have_text("New day off")
  expect(page.locator("#shell-fab-zone")).to_be_hidden()
  screen.locator("#off-date").fill("2026-12-24")
  screen.locator("#off-reason").fill("Christmas Eve")
  screen.locator("[data-action=off-mark]").click()
  expect(screen.locator(".nk-pane-row[data-key=new]")).to_have_count(0)
  expect(page.locator("#shell-fab-zone")).to_be_visible()
