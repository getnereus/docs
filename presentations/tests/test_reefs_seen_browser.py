"""The portal sees a change of the Reefs with no reload (#4550): it reads GET /v1/screens again on coming back to it and on a
list's refresh, and applies what changed in place, on a phone and on a desktop. The notice of a kind nobody looks after, New, the
menu and the open screen follow the answer; an open form, dialog or menu is never moved, and an answer that failed or is the same
draws nothing. Skips when there is no browser."""
import copy
import datetime
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


forms = load("reef_screen_form_browser", HERE / "test_reef_screen_form_browser.py")
split = load("presentations_split_browser", HERE / "test_presentations_split_browser.py")
reefs, lists_page = forms.reefs, forms.lists_page
PHONE, DESKTOP = reefs.PHONE, reefs.DESKTOP
SIZES = pytest.mark.parametrize("size", [PHONE, DESKTOP])
SCREEN = "nereus-reef-screen:visible"
NOTICE = f"{SCREEN} .nk-reef-unserved"
REFRESH = f'{SCREEN} .nk-pane-list .nk-refresh [data-act="refresh"]'
GONE = "This Reef is no longer installed."
LATER = {"name": "tide", "icon": "waves", "kinds": {}}
WATCH = """() => {
  window.__drawn = 0;
  const seen = new MutationObserver((all) => { window.__drawn += all.length; });
  for (const node of [document.getElementById("tabs"), document.querySelector(".nk-reef-unserved")]) {
    seen.observe(node, { childList: true, subtree: true });
  }
}"""


class Screens:
  """GET /v1/screens from here on: answer is what it says, held keeps the reads waiting, count how many were asked."""

  def __init__(self, page, answer):
    self.page, self.answer, self.held, self.count, self.waiting = page, (200, answer), False, 0, []
    self.minutes = 0
    page.route("**/v1/screens", self.read)

  def read(self, route):
    self.count += 1
    if self.held:
      self.waiting.append(route)
    else:
      route.fulfill(status=self.answer[0], json=self.answer[1])

  def says(self, answer, status=200):
    self.answer = (status, answer)

  def release(self):
    self.held = False
    for route in self.waiting:
      route.fulfill(status=self.answer[0], json=self.answer[1])
    self.waiting = []

  def back(self, minutes=1):
    """The person comes back to the portal, minutes after the last time."""
    self.minutes += minutes
    self.page.clock.set_fixed_time(moved(reefs.lists.NOW, self.minutes))
    self.page.evaluate("""() => { for (const state of ['hidden', 'visible']) {
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => state });
      document.dispatchEvent(new Event('visibilitychange')); } }""")

  def asked(self, wanted):
    """Exactly wanted reads, once whatever was on its way is in."""
    for _ in range(60):
      if self.count >= wanted:
        break
      self.page.wait_for_timeout(50)
    self.page.wait_for_timeout(150)
    assert self.count == wanted


def moved(now, minutes):
  return datetime.datetime.fromisoformat(now.replace("Z", "+00:00")) + datetime.timedelta(minutes=minutes)


def answer(served=True, more=(), without=()):
  """The Reefs as the API says them: the scm Reef looked after or not, with more of them, or without some."""
  found = (reefs.api() if served else reefs.unserved("mandate", "forgejo"))["/v1/screens"][1]
  found = copy.deepcopy(found)
  found["reefs"] = [each for each in [*found["reefs"], *more] if each["name"] not in without]
  return found


def at(opened, size, first, start="#/scm/mirrors", may=("create", "apply")):
  page = opened(size, "light", api={**reefs.api(), "/v1/screens": (200, first)}, person=reefs.ADMIN)
  page.locator('#tabs [data-tab="scm"]').wait_for(state="attached")
  forms.Api(page, may)
  page.evaluate("(hash) => { location.hash = hash; }", start)
  page.locator(f"{SCREEN} .nk-split:not([data-loading])").wait_for()
  return page, Screens(page, first)


@SIZES
@pytest.mark.parametrize("way", ["refresh", "back"])
def test_a_mandate_made_elsewhere_takes_the_notice_away_and_one_deleted_brings_it(lists_page, size, way):
  opened, expect = lists_page
  page, api = at(opened, size, answer(served=False))
  see = page.locator(REFRESH).click if way == "refresh" else api.back
  fab = page.locator("#shell-fab")
  expect(page.locator(NOTICE)).to_be_visible()
  expect(fab).to_be_hidden()
  api.says(answer(served=True))
  see()
  expect(page.locator(NOTICE)).to_be_hidden()
  expect(fab).to_be_visible()
  api.says(answer(served=False))
  see()
  expect(page.locator(NOTICE)).to_contain_text("The Nereid forgejo is installed, and no Mandate gives it this Reef.")
  expect(fab).to_be_hidden()
  api.asked(2)


@SIZES
def test_a_reef_installed_meanwhile_is_in_the_menu_and_one_removed_leaves_it(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, answer())
  ids = lambda: page.locator("#tabs [data-tab]").evaluate_all("(all) => all.map((each) => each.dataset.tab)")  # noqa: E731
  first = ids()
  api.says(answer(more=[LATER], without=["edge"]))
  api.back()
  expect(page.locator('#tabs [data-tab="tide"]')).to_be_attached()
  expect(page.locator('#tabs [data-tab="edge"]')).not_to_be_attached()
  assert sorted(ids()) == sorted([*(each for each in first if each != "edge"), "tide"])
  # The screen the person is on stays as it was, and its menu row still says where they are.
  expect(page.locator(f"{SCREEN} .nk-pane-row")).to_have_count(4)
  reefs.navigation.through_the_menu(page, "tide")
  expect(page.locator("nereus-reef-bare:visible")).to_contain_text("This Reef has no screen yet")
  api.says(answer())
  api.back()
  expect(page.locator('#tabs [data-tab="edge"]')).to_be_attached()
  expect(page.locator('#screen > [data-panel="nowhere"] h2')).to_have_text(GONE)


@SIZES
def test_a_reef_that_leaves_while_its_screen_is_open_says_so_and_opens_again_when_it_is_back(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, answer(), "#/scm/mirrors/legacy")
  api.says(answer(without=["scm"]))
  api.back()
  told = page.locator('#screen > [data-panel="nowhere"]')
  expect(told).to_be_visible()
  expect(told.locator("h2")).to_have_text(GONE)
  expect(page.locator("nereus-reef-screen")).to_have_count(0)
  expect(page.locator("#shell-fab")).to_be_hidden()
  # Any other address is one nobody has.
  page.evaluate("location.hash = '#/never/was'")
  expect(told.locator("h2")).to_have_text("This page does not exist.")
  page.evaluate("location.hash = '#/scm/mirrors/legacy'")
  expect(told.locator("h2")).to_have_text(GONE)
  api.says(answer())
  api.back()
  expect(page.locator(f"{SCREEN} .nk-item-title")).to_contain_text("legacy")
  expect(told).to_be_hidden()


@SIZES
@pytest.mark.parametrize("change", ["unserved", "removed"])
def test_a_form_half_filled_keeps_its_text(lists_page, size, change):
  opened, expect = lists_page
  page, api = at(opened, size, answer())
  page.locator("#shell-fab").click()
  sheet = page.locator(forms.SHEET)
  name = sheet.locator("input").first
  name.fill("half-wri")
  api.says(answer(served=False) if change == "unserved" else answer(without=["scm"]))
  api.back()
  api.asked(1)
  expect(name).to_have_value("half-wri")
  expect(name).to_be_focused()
  expect(page.locator('#tabs [data-tab="scm"]')).to_be_attached()
  page.keyboard.press("Escape")
  leave = page.locator("dialog[open].nk-dialog button").last
  if sheet.count() and leave.count():
    leave.click()
  expect(sheet).to_have_count(0)
  if change == "unserved":
    expect(page.locator(NOTICE)).to_be_visible()
  else:
    expect(page.locator('#screen > [data-panel="nowhere"] h2')).to_have_text(GONE)


@SIZES
def test_a_failed_read_and_the_same_answer_draw_nothing(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, answer(served=False), "#/scm/mirrors/legacy")
  expect(page.locator(f"{SCREEN} .nk-item-title")).to_contain_text("legacy")
  page.locator(f'{SCREEN}[data-can-delete="known"]').wait_for()
  page.evaluate(WATCH)
  api.back()
  api.asked(1)
  api.says({"error": {"code": 503, "message": "cannot read the screens"}}, 503)
  api.back()
  api.says({"error": {"code": 401, "message": "sign in"}}, 403)
  api.back()
  # An answer that is none takes no Reef away.
  api.says({})
  api.back()
  api.asked(4)
  page.wait_for_function("() => window.__drawn === 0")
  expect(page.locator(NOTICE)).to_be_visible()
  expect(page.locator('#tabs [data-tab="edge"]')).to_be_attached()


def test_the_same_answer_is_not_applied_and_one_that_failed_to_be_drawn_is_again(lists_page):
  opened, expect = lists_page
  page, api = at(opened, DESKTOP, answer())
  page.evaluate("""() => { const shown = document.querySelector("nereus-reef-screen"); const own = shown.revise;
    window.__told = 0; shown.revise = function (reef) { window.__told += 1; return own.call(this, reef); }; }""")
  # The stand-in writes the first answer with other spaces than the next ones.
  api.back()
  api.asked(1)
  page.evaluate("window.__told = 0")
  api.back()
  api.asked(2)
  page.wait_for_function("() => window.__told === 0")
  # The menu's tabs refuse the new Reef once: the same answer, read again, draws it.
  page.evaluate("""() => { const row = document.getElementById("reef-tabs");
    row.append = () => { delete row.append; throw new Error("once"); }; }""")
  api.says(answer(more=[LATER]))
  api.back()
  api.asked(3)
  page.wait_for_function("() => window.__told > 0")
  page.wait_for_function("() => !Object.hasOwn(document.getElementById('reef-tabs'), 'append')")
  expect(page.locator('#tabs [data-tab="tide"]')).not_to_be_attached()
  api.back()
  expect(page.locator('#tabs [data-tab="tide"]')).to_be_attached()
  api.asked(4)
  page.evaluate("window.__told = 0")
  api.back()
  api.asked(5)
  page.wait_for_function("() => window.__told === 0")


@SIZES
def test_an_empty_answer_takes_no_reef_away_and_is_read_again_at_once(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, answer())
  had = page.locator("#tabs [data-tab]").count()
  for number, empty in enumerate(({"items": [], "reefs": []}, {"items": []}), 1):
    api.says(empty)
    api.back(1 if number == 1 else 0)
    api.asked(number)
  expect(page.locator("#tabs [data-tab]")).to_have_count(had)
  expect(page.locator(f"{SCREEN} .nk-pane-row")).to_have_count(4)
  api.says(answer(served=False))
  api.back(0)
  expect(page.locator(NOTICE)).to_be_visible()


def test_the_focus_stays_on_a_row_of_the_menu_that_stays(lists_page):
  opened, expect = lists_page
  page, api = at(opened, DESKTOP, answer(more=[{**LATER, "name": "reefb"}]))
  row = page.locator('#tabs [data-tab="reefb"]')
  page.evaluate("""() => { const area = document.querySelector('#tabs [data-tab="reefb"]').closest(".menu-panel").dataset.panelOf;
    const button = document.querySelector(`#tabs button[data-area="${area}"]`);
    if (button.getAttribute("aria-expanded") !== "true") { button.click(); } }""")
  expect(row).to_be_visible()
  row.focus()
  expect(row).to_be_focused()
  page.evaluate("""() => { window.__left = 0;
    document.querySelector('#tabs [data-tab="reefb"]').addEventListener("blur", () => { window.__left += 1; }); }""")
  api.says(answer(more=[{**LATER, "name": "aaa"}, {**LATER, "name": "reefb"}, LATER]))
  api.back()
  expect(page.locator('#tabs [data-tab="tide"]')).to_be_attached()
  expect(row).to_be_focused()
  page.wait_for_function("() => window.__left === 0")
  # In the order of the answer, though the row that stays never moved.
  ids = page.locator("#tabs [data-tab]").evaluate_all("(all) => all.map((each) => each.dataset.tab)")
  assert [each for each in ids if each in ("aaa", "reefb", "tide")] == ["aaa", "reefb", "tide"]


@SIZES
def test_a_press_in_flight_is_never_drawn_under(lists_page, size):
  opened, expect = lists_page
  page, api = at(opened, size, answer(served=False))
  # The mark listrow.js keeps on the page while a finger holds a row with actions, which a Reef's list has none of.
  page.evaluate("document.documentElement.setAttribute('data-nk-press', '')")
  api.says(answer())
  api.back()
  api.asked(1)
  expect(page.locator(NOTICE)).to_be_visible()
  page.evaluate("document.documentElement.removeAttribute('data-nk-press')")
  expect(page.locator(NOTICE)).to_be_hidden()


@SIZES
def test_a_dialog_of_a_reefs_own_screen_keeps_its_text(lists_page, size):
  """leagore's real module: its New session is a dialog inside the screen's shadow root."""
  opened, expect = lists_page
  own = answer()
  own["items"] = [*own["items"], *split.ITEMS[:1]]
  page, api = at(opened, size, own)
  page.route("**/v1/presentations/sessions", lambda route: route.fulfill(status=200, json={"items": split.SESSIONS}))
  # A desktop opens the first Session by itself.
  page.route("**/v1/presentations/sessions/*", lambda route: route.fulfill(status=200, json=split.detail(route.request.url.rsplit("/", 1)[1])))
  page.route("**/v1/presentations/presentations", lambda route: route.fulfill(status=200, json={"items": split.DECKS}))
  page.route("**/reefs/presentations/ui/*", lambda route: route.fulfill(
    status=200, body=(split.UI / route.request.url.split("?")[0].rsplit("/", 1)[1]).read_text(),
    content_type="text/javascript" if ".js" in route.request.url else "text/css"))
  page.evaluate("location.hash = '#/presentations/sessions'")
  page.locator("nereus-presentations-drive").get_by_text("platform-day").first.wait_for()
  page.locator("#shell-fab").click()
  name = page.locator('[data-role="new-session-name"]')
  name.fill("half-wri")
  api.says(answer())
  api.back()
  api.asked(1)
  expect(name).to_have_value("half-wri")
  expect(name).to_be_focused()
  page.keyboard.press("Escape")
  expect(page.locator("nereus-presentations-drive")).to_have_count(0)
  expect(page.locator('#screen > [data-panel="nowhere"] h2')).to_have_text(GONE)


def test_offline_keeps_what_is_there(lists_page):
  opened, expect = lists_page
  page, api = at(opened, PHONE, answer(served=False))
  page.unroute("**/v1/screens")
  page.route("**/v1/screens", lambda route: route.abort())
  api.back()
  page.wait_for_timeout(300)
  expect(page.locator(NOTICE)).to_be_visible()
  expect(page.locator(f"{SCREEN} .nk-pane-row")).to_have_count(4)


def test_it_reads_once_per_return_never_two_at_a_time_nor_right_after_another(lists_page):
  opened, expect = lists_page
  page, api = at(opened, DESKTOP, answer(served=False))
  api.back(0)
  api.asked(0)
  api.held = True
  api.back()
  api.asked(1)
  page.locator(REFRESH).click()
  api.asked(1)
  api.says(answer())
  api.release()
  expect(page.locator(NOTICE)).to_be_hidden()
  # Opened from the menu long after the last read, a Reef's screen reads too; its own addresses do not.
  page.evaluate("location.hash = '#/profile'")
  expect(page.locator(SCREEN)).to_have_count(0)
  api.says(answer(served=False))
  api.minutes += 5
  page.clock.set_fixed_time(moved(reefs.lists.NOW, api.minutes))
  page.evaluate("location.hash = '#/scm/mirrors'")
  expect(page.locator(NOTICE)).to_be_visible()
  page.clock.set_fixed_time(moved(reefs.lists.NOW, api.minutes + 5))
  page.evaluate("location.hash = '#/scm/mirrors/legacy'")
  api.asked(2)


def test_an_open_menu_does_not_move_until_it_closes(lists_page):
  opened, expect = lists_page
  page, api = at(opened, PHONE, answer(more=[{**LATER, "name": "reefb"}, {**LATER, "name": "reefc"}, {**LATER, "name": "reefd"}]))
  page.locator("#menu").click()
  page.locator("#tabs[data-open]").wait_for()
  api.says(answer(more=[LATER]))
  api.back()
  api.asked(1)
  expect(page.locator('#tabs [data-tab="tide"]')).not_to_be_attached()
  expect(page.locator('#tabs [data-tab="reefb"]')).to_be_attached()
  page.keyboard.press("Escape")
  expect(page.locator('#tabs [data-tab="tide"]')).to_be_attached()
  expect(page.locator('#tabs [data-tab="reefb"]')).not_to_be_attached()


@SIZES
def test_a_kind_that_leaves_or_comes_follows_the_contract(lists_page, size):
  """A newer contract, with the Reef in place: its tabs and its rows of the menu."""
  opened, expect = lists_page
  page, api = at(opened, size, answer())
  less = answer()
  scm = next(each for each in less["reefs"] if each["name"] == "scm")
  scm["screen"]["kinds"] = [each for each in scm["screen"]["kinds"] if each["kind"] != "mirrors"]
  api.says(less)
  api.back()
  expect(page.locator('#screen > [data-panel="nowhere"] h2')).to_have_text("This page does not exist.")
  expect(page.locator('#tabs [data-reef="scm"][data-kind="mirrors"]')).to_have_count(0)
  api.says(answer())
  api.back()
  expect(page.locator(f"{SCREEN} .nk-pane-row")).to_have_count(4)
  expect(page.locator("#reef-tabs [data-own]")).to_have_text(["Connections3", "Mirrors4"])


def test_what_was_filtered_and_the_focus_stay(lists_page):
  opened, expect = lists_page
  page, api = at(opened, DESKTOP, answer(served=False))
  find = page.locator(f"{SCREEN} .nk-find input")
  find.fill("bil")
  api.says(answer())
  api.back()
  expect(page.locator(NOTICE)).to_be_hidden()
  expect(find).to_have_value("bil")
  expect(find).to_be_focused()
  expect(page.locator(f"{SCREEN} .nk-pane-row")).to_have_count(1)
