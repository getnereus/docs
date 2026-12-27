"""The portal's menu never jumps on load (#2943, #2944), in headless Chromium on the navigation tests' stand with a slow
GET /v1/screens: a recorder samples the menu at every animation frame from the page's start, so each test reads what a
person saw while the API had not answered. The window's width alone gives the menu's place: from 600 px it is at the side
from the first frame, pinned or away (#3787) as the person left it, for any count of destinations; under 600 px the mode of the
last visit (the bar or the drawer) holds from the first paint. The menu shows only once its destinations and areas are
laid out. Skips when there is no browser."""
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
# mode and the menu's choice on <html>, the menu's box, its destinations and areas, and the room the shell
# leaves for it (where the content starts and ends).
RECORDER = """
window.__menu = [];
(function tick() {
  const tabs = document.getElementById("tabs");
  const main = document.querySelector("main");
  if (tabs && main) {
    const box = tabs.getBoundingClientRect();
    const content = main.getBoundingClientRect();
    window.__menu.push({
      there: !tabs.hidden,
      // Away (#3787), what is seen of the menu is its button.
      seen: !tabs.hidden && getComputedStyle(document.getElementById("menu-pin")).visibility !== "hidden",
      nav: document.documentElement.dataset.nav || null,
      menu: document.documentElement.dataset.menu || null,
      x: box.x, y: box.y, width: box.width, height: box.height,
      tabs: tabs.querySelectorAll("[data-tab]").length,
      groups: tabs.querySelectorAll("[data-area]").length,
      room: content.x + " " + content.bottom,
    });
  }
  requestAnimationFrame(tick);
})();
"""
REMEMBER = "try { window.localStorage.setItem('nereus.nav', '%s'); } catch (error) {}\n"
REMEMBER_MENU = "try { window.localStorage.setItem('nereus.menu', '%s'); window.localStorage.setItem('nereus.menu.narrow', '%s'); } catch (error) {}\n"
SIX_REEFS = [*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE, *navigation.MORE]
FEW_REEFS = [*navigation.PRESENTATIONS, navigation.TIDE, navigation.USAGE]


def recorded(page):
  """The frames so far, once one shows the menu: the browser says it is visible before the next frame is recorded, so on a
  busy machine a test that read them right then found none with it. A menu that never shows still fails, after 5 s."""
  for _ in range(100):
    found = page.evaluate("window.__menu")
    if any(frame["seen"] for frame in found):
      break
    page.wait_for_timeout(50)
  return found


def frames(page):
  found = recorded(page)
  there = [frame for frame in found if frame["there"]]
  # The API was slow: the home was on the screen for many frames before the screens arrived.
  assert len(there) > 20, len(there)
  return found, there, [frame for frame in found if frame["seen"]]


@pytest.mark.parametrize("items,count", [(FEW_REEFS, 4), (SIX_REEFS, 7)], ids=["four", "seven"])
@pytest.mark.parametrize("remembered", ["bar", "drawer"])
@pytest.mark.parametrize("width,height,menu,place", [(1440, 900, None, "pinned"), (1440, 900, "pinned", "pinned"), (1440, 900, "away", "away"), (1000, 800, None, "pinned"), (999, 800, None, "away"), (900, 800, "pinned", "pinned")])
def test_from_600_px_the_menu_is_at_the_side_from_the_first_frame_and_never_changes_place(portal_page, items, count, remembered, width, height, menu, place):
  """#2944: the window's width alone gives the menu's place. Whatever the count of destinations and the mode the last visit
  kept for a phone, the menu is at the side from the first frame (pinned or away, as the person left it at that width),
  its room never changes, and it shows only with every destination and area."""
  opened, expect = portal_page
  script = RECORDER + REMEMBER % remembered + (REMEMBER_MENU % (menu, menu) if menu else "")
  page = opened(items, width=width, height=height, script=script, slow=1)
  found, there, seen = frames(page)
  # The choice never waits for the API: on <html> from the first frame.
  assert {frame["menu"] for frame in found} == {place}
  # At the side, the whole height above the status bar, never at the bottom, never the drawer; the content never moves.
  assert {(frame["x"], frame["y"], frame["width"], frame["height"]) for frame in there} == {(0, 0, 244, height - 30)}
  assert {frame["room"] for frame in there} == {f"{244 if place == 'pinned' else 0} {height - 30}"}
  # It waits unseen, in its place, and shows whole: every destination, and its areas laid out.
  assert seen and len(seen) < len(there)
  assert {(frame["tabs"], frame["groups"] > 0) for frame in seen} == {(count, True)}
  expect(page.locator("#menu-pin")).to_be_visible()
  expect(page.locator("#menu")).to_be_hidden()


def test_on_a_phone_the_remembered_mode_holds_from_the_first_paint(portal_page):
  opened, expect = portal_page
  page = opened(SIX_REEFS, script=RECORDER + REMEMBER % "drawer", slow=1)
  found, there, seen = frames(page)
  assert {frame["nav"] for frame in found} == {"drawer"}
  # The drawer is over the page, off screen: the content keeps the window down to the status line, and never moves.
  assert {frame["room"] for frame in there} == {"0 818"}
  assert all(frame["height"] == 844 for frame in there)
  assert {(frame["tabs"], frame["groups"] > 0) for frame in seen} == {(7, True)}


def test_on_a_phone_the_bar_shows_only_with_every_destination_and_keeps_its_place_meanwhile(portal_page):
  opened, expect = portal_page
  page = opened(FEW_REEFS, script=RECORDER, slow=1)
  found, there, seen = frames(page)
  assert {frame["nav"] for frame in found} == {"bar"}
  # The bar's room is kept while it waits, so nothing moves when it shows: 64 px at the bottom, under the status line.
  assert {frame["room"] for frame in there} == {"0 754"}
  assert {(frame["y"], frame["height"]) for frame in there} == {(780, 64)}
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
  # The count chooses a phone's mode on a computer too, where it changes nothing on the screen: ready for the next phone visit.
  page = opened(SIX_REEFS, width=1440, height=900)
  expect(page.locator("#tabs")).to_be_visible()
  assert page.evaluate("window.localStorage.getItem('nereus.nav')") == "drawer"


def test_the_menu_still_shows_when_the_screens_do_not_load(portal_page):
  opened, expect = portal_page
  page = opened([], api={"/v1/screens": (503, {"error": {"code": 503, "message": "cannot read the screens"}})})
  expect(page.locator("#tabs")).to_be_visible()
  assert page.locator("#tabs [data-tab]").count() == 1


# Five destinations before the Environments' first answer (Status, Organizations, Projects, Teams and one reef), six after it.
MEMBER = {**navigation.ANA, "organizations": [{"id": "acme", "name": "Acme"}]}
MEMBER_REEFS = [*navigation.PRESENTATIONS]


@pytest.mark.parametrize("remembered", ["bar", "drawer"])
def test_on_a_phone_the_bar_never_shows_while_the_environments_are_on_their_way(portal_page, remembered):
  """The owner's phone, the portal installed (2026-12-14): the count chose the bar from the five destinations it knew, the
  bar showed for the whole of the Environments' first read, then the sixth destination turned it into the drawer, which slid
  away in sight. The mode waits for that answer, and so does the menu: on a phone with six destinations the bar is never
  seen, whatever the last visit kept, and the drawer never crosses the screen."""
  opened, expect = portal_page

  def late(page):
    page.stand.delays["/v1/environment/environments"] = 1.5

  page = opened(MEMBER_REEFS, width=412, height=900, touch=True, person=MEMBER, api=navigation.ENVIRONMENTS,
                script=RECORDER + REMEMBER % remembered, before=late)
  page.locator('#tabs [data-tab="environments"]').wait_for(state="attached")
  page.locator("#tabs[data-ready]").wait_for(state="attached")
  navigation.settled(page, lambda box: box["x"] + box["width"] <= 0)
  found = recorded(page)
  # The Environments were slow: many frames knew five destinations only.
  assert len([frame for frame in found if frame["there"] and frame["tabs"] == 5]) > 20
  assert [frame for frame in found if frame["seen"] and frame["nav"] == "bar"] == []
  assert [frame for frame in found if frame["seen"] and frame["x"] + frame["width"] > 0] == []
  assert {(frame["nav"], frame["tabs"]) for frame in found if frame["seen"]} == {("drawer", 6)}
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")


def test_from_600_px_the_menu_shows_without_waiting_for_the_environments(portal_page):
  """At the side the menu's place never depends on the count: a slow Environments' first read keeps it away for no frame
  past the screens', and their destination joins it when the answer comes."""
  opened, expect = portal_page

  def late(page):
    page.stand.delays["/v1/environment/environments"] = 2.5

  page = opened(MEMBER_REEFS, width=768, height=900, person=MEMBER, api=navigation.ENVIRONMENTS, script=RECORDER, before=late)
  page.locator('#tabs [data-tab="environments"]').wait_for(state="attached")
  found = recorded(page)
  # Seen with the five destinations known before the answer, for many frames.
  assert len([frame for frame in found if frame["seen"] and frame["tabs"] == 5]) > 20


def test_on_a_phone_an_environments_answer_that_never_comes_keeps_no_menu_away(portal_page):
  """The wait for the Environments' first answer has a deadline: past it, a phone's menu shows with what it knows."""
  opened, expect = portal_page

  def stalled(page):
    page.stand.delays["/v1/environment/environments"] = 6

  page = opened(MEMBER_REEFS, width=412, height=900, touch=True, person=MEMBER, api=navigation.ENVIRONMENTS,
                script=RECORDER, before=stalled)
  page.locator("#tabs[data-ready]").wait_for(state="attached", timeout=5000)
  expect(page.locator('#tabs [data-tab="environments"]')).to_have_count(0)
  expect(page.locator("#tabs")).to_be_visible()


def test_on_a_phone_the_menu_waits_for_the_environments_never_for_their_signals(portal_page):
  """The Environments answer at once and one Environment's health is slow: a phone's menu shows with the whole count well
  before the wait's 3 s deadline, as the drawer, never the bar of five destinations."""
  opened, expect = portal_page
  signals = "/v1/environment/environments/shop-dev/signals"

  def slow_signals(page):
    page.stand.delays[signals] = 6

  page = opened(MEMBER_REEFS, width=412, height=900, touch=True, person=MEMBER,
                api={**navigation.ENVIRONMENTS, signals: (200, {})}, script=RECORDER + REMEMBER % "bar", before=slow_signals)
  page.locator("#tabs[data-ready]").wait_for(state="attached", timeout=2500)
  found = recorded(page)
  assert [frame for frame in found if frame["seen"] and frame["nav"] == "bar"] == []
  expect(page.locator("html")).to_have_attribute("data-nav", "drawer")
