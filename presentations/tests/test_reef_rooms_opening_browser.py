"""A live room opens with its latest messages, whatever their age (#4560): when those of the last 30 minutes do not fill the window, the page before them
is read by itself, once, and put over them with the end in view. A room that keeps none says so, a busy one reads nothing more, and a read that failed waits
for a touch. Drawn on the scripted stream of test_reef_rooms_live_browser.py, at 390 x 844 and 1440 x 900. NEREUS_SHOTS=<folder> keeps a picture of the quiet
room. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import os
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


searches = load("reef_rooms_search_browser", HERE / "test_reef_rooms_search_browser.py")
live, sheets = searches.live, searches.sheets
lists_page, m, p = searches.lists_page, live.m, live.p
PHONE, DESKTOP = live.PHONE, live.DESKTOP
WIDTHS = pytest.mark.parametrize("size", [PHONE, DESKTOP])
AGENTS = ("ana/doto", "bruno/thoe", "nereus/galene")
OLDER = [m(at, f"{9 + at // 60:02}:{at % 60:02}", AGENTS[at % 3], "note", f"The build number {at} is green.") for at in range(1, 61)]
LATEST = [m(at, "14:3" + str(at - 61), AGENTS[at % 3], "note", f"The build number {at} is green.") for at in range(61, 64)]
READ = [{"before": "61", "limit": "100"}]
FULL = "() => { const box = document.querySelector('.nk-room-stream'); return box.scrollHeight > box.clientHeight + 100; }"
AT_END = "() => { const box = document.querySelector('.nk-room-stream'); return box.scrollHeight - box.scrollTop - box.clientHeight < 2; }"


class Opening:
  """A room about to be watched: what it keeps, and what is asked of it."""

  def __init__(self, lists_page, kept, size=PHONE, holds=False, fails=None):
    self.room = live.opened_room(lists_page, size)
    self.page, self.expect, self.screen, self.stream = self.room.page, self.room.expect, self.room.screen, self.room.stream
    self.kept = searches.Kept(self.page, kept)
    self.kept.holds, self.kept.fails = holds, fails
    self.facts = sheets.Facts(self.page)
    self.facts.kept = list(kept)
    self.empty, self.earlier, self.unread = self.stream.locator(".nk-empty"), self.screen.locator(".nk-room-earlier"), self.screen.locator(".nk-room-unread")

  def watch(self, given, last=63):
    """The stream gives those of the last 30 minutes, then says how far the room has gone."""
    self.screen.locator('[data-act="live"]:visible').click()
    self.page.wait_for_function("() => window.__room.control")
    self.room.say(live.here(*AGENTS), *given, {"event": "caught-up", "sequence": last})
    self.room.is_("live")
    return self

  def row(self, sequence):
    return self.stream.locator(f'[data-id="m-{sequence:04d}"]')

  def reads(self, count):
    """So many reads were asked, and no more comes."""
    for _ in range(50):
      if len(self.kept.asked) >= count:
        break
      self.page.wait_for_timeout(100)
    self.page.wait_for_timeout(500)
    assert len(self.kept.asked) == count, self.kept.asked

  def let(self):
    self.reads(1)
    self.kept.let()

  def at_the_end(self, last):
    self.page.wait_for_function(FULL)
    self.page.wait_for_function(AT_END)
    self.expect(self.row(last)).to_be_in_viewport()


def nothing_new(opening):
  opening.expect(opening.room.pill).to_be_hidden()
  opening.expect(opening.stream.locator(".nk-stream-turn:not([data-day])")).to_have_count(0)
  # What a screen reader hears is one count of all that is new: of the one that comes now, and none of those read.
  opening.room.say(m(900, "14:35", "ana/doto", "note", "This one is new."))
  opening.expect(opening.screen.locator(".nk-stream-news")).to_have_text("1 new message in ops.")


@WIDTHS
def test_a_room_with_three_messages_of_the_last_30_minutes_opens_full_at_the_end_with_one_read(lists_page, size):
  opening = Opening(lists_page, [*OLDER, *LATEST], size).watch(LATEST)
  opening.expect(opening.row(60)).to_be_in_viewport()
  opening.at_the_end(63)
  opening.reads(1)
  assert opening.kept.asked == READ
  if os.environ.get("NEREUS_SHOTS"):
    opening.page.screenshot(path=str(pathlib.Path(os.environ["NEREUS_SHOTS"]) / f"opening-{size[0]}.png"))
  nothing_new(opening)
  live.whole(opening.page, "opened")


@WIDTHS
def test_a_room_with_none_of_the_last_30_minutes_opens_with_the_older_ones_never_as_empty(lists_page, size):
  opening = Opening(lists_page, OLDER, size, holds=True).watch([], last=60)
  opening.reads(1)
  opening.expect(opening.empty).to_be_hidden()
  opening.kept.let()
  opening.at_the_end(60)
  opening.expect(opening.empty).to_be_hidden()
  opening.reads(1)
  nothing_new(opening)


@WIDTHS
def test_a_room_that_keeps_none_says_so_and_reads_nothing(lists_page, size):
  opening = Opening(lists_page, [], size).watch([], last=0)
  opening.expect(opening.stream.locator(".nk-empty-title")).to_have_text("No message yet")
  opening.reads(0)
  opening.room.say(m(1, "14:35", "ana/doto", "note", "The first one."))
  opening.expect(opening.row(1)).to_be_in_viewport()
  opening.reads(0)


@WIDTHS
def test_a_room_that_let_go_of_all_it_had_says_no_message_after_one_read(lists_page, size):
  opening = Opening(lists_page, [], size).watch([], last=60)
  opening.expect(opening.stream.locator(".nk-empty-title")).to_have_text("No message yet")
  opening.expect(opening.earlier).to_be_hidden()
  opening.reads(1)


@WIDTHS
def test_a_busy_room_reads_nothing_more_at_its_start(lists_page, size):
  busy = [m(at, "14:20", AGENTS[at % 3], "note", f"The build number {at} is green.") for at in range(61, 121)]
  opening = Opening(lists_page, [*OLDER, *busy], size).watch(busy, last=120)
  opening.at_the_end(120)
  opening.reads(0)
  opening.expect(opening.earlier).to_have_text("Earlier messages")


@WIDTHS
def test_a_page_shorter_than_the_window_is_read_once_and_a_cut_reads_none_again(lists_page, size):
  opening = Opening(lists_page, [*OLDER, *LATEST], size)
  # A page may be short and still have one before it (GET .../messages, #4483).
  opening.kept.said = lambda query: {"status": 200, "json": {"messages": [OLDER[-1]["message"]], "previous": 60}}
  opening.watch(LATEST)
  opening.expect(opening.row(60)).to_be_in_viewport()
  opening.expect(opening.earlier).to_be_visible()
  opening.reads(1)
  opening.room.lose("open")
  opening.room.act.click()
  opening.room.tried(2)
  opening.room.say(live.here(*AGENTS), {"event": "caught-up", "sequence": 63})
  opening.room.is_("live")
  opening.reads(1)


@WIDTHS
def test_what_comes_while_the_page_is_read_stays_at_the_end_in_order(lists_page, size):
  opening = Opening(lists_page, [*OLDER, *LATEST], size, holds=True).watch(LATEST)
  opening.reads(1)
  opening.room.say(m(64, "14:34", "ana/doto", "note", "While it is read."))
  opening.kept.let()
  opening.expect(opening.row(60)).to_be_attached()
  opening.at_the_end(64)
  ids = opening.room.ids()
  assert ids == sorted(ids) and ids[-5:] == ["m-0060", "m-0061", "m-0062", "m-0063", "m-0064"]
  opening.expect(opening.room.pill).to_be_hidden()
  opening.expect(opening.screen.locator(".nk-stream-news")).to_have_text("1 new message in ops.")
  opening.reads(1)


def test_a_burst_longer_than_what_is_drawn_while_the_page_is_read_keeps_the_end(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST], holds=True).watch(LATEST)
  opening.reads(1)
  opening.room.say(*[live.note(at) for at in range(64, 274)])
  opening.kept.let()
  opening.page.wait_for_function("() => document.querySelector('.nk-room-earlier').getAttribute('aria-busy') === 'false'")
  opening.at_the_end(273)
  opening.expect(opening.room.pill).to_be_hidden()
  opening.reads(1)


def test_paused_while_the_page_is_read_it_is_drawn_and_what_comes_waits(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST], holds=True).watch(LATEST)
  opening.reads(1)
  opening.room.act.click()
  opening.room.say(m(64, "14:34", "ana/doto", "note", "While it is paused."))
  opening.kept.let()
  opening.at_the_end(63)
  opening.expect(opening.room.said).to_have_text("Paused 1 message waits.")
  opening.room.act.click()
  opening.expect(opening.row(64)).to_be_attached()
  opening.reads(1)


@WIDTHS
def test_a_read_that_failed_leaves_what_is_there_and_waits_for_a_touch(lists_page, size):
  opening = Opening(lists_page, [*OLDER, *LATEST], size, fails=503).watch(LATEST)
  opening.expect(opening.unread).to_have_text("The earlier messages were not read.")
  opening.expect(opening.row(63)).to_be_in_viewport()
  opening.reads(1)
  opening.kept.fails = None
  opening.earlier.click()
  opening.expect(opening.row(60)).to_be_attached()
  opening.expect(opening.unread).to_be_hidden()


def test_a_quiet_room_whose_read_failed_is_not_said_to_be_empty(lists_page):
  opening = Opening(lists_page, OLDER, fails=503).watch([], last=60)
  opening.expect(opening.unread).to_be_visible()
  opening.expect(opening.empty).to_be_hidden()
  opening.kept.fails = None
  opening.earlier.click()
  opening.expect(opening.row(60)).to_be_attached()
  opening.at_the_end(60)
  opening.reads(2)


def test_an_agent_that_arrives_while_the_page_is_read_stays_under_it(lists_page):
  opening = Opening(lists_page, OLDER, holds=True).watch([], last=60)
  opening.reads(1)
  opening.room.say(p("ana/halia", "ready"))
  opening.expect(opening.stream.locator(".nk-message-event")).to_be_visible()
  opening.kept.let()
  opening.at_the_end(60)
  opening.page.wait_for_function("() => document.querySelector('.nk-messages').lastElementChild.querySelector('.nk-message-event, .nk-message-said') !== null")
  opening.reads(1)


@pytest.mark.parametrize("comes", [False, True])
def test_pages_with_nothing_to_show_are_read_five_at_most_and_a_touch_reads_on_to_the_end(lists_page, comes):
  opening = Opening(lists_page, OLDER, holds=True)
  answers = opening.kept.said
  # A page may be empty and still have one before it: the person may not see what it holds.
  opening.kept.said = lambda query: answers(query) if int(query["before"]) <= 501 else {"status": 200, "json": {"messages": [], "previous": int(query["before"]) - 100}}
  opening.watch([], last=1000)
  opening.reads(1)
  if comes:
    opening.room.say(p("ana/halia", "ready"))
  opening.kept.holds = False
  opening.kept.let()
  opening.reads(5)
  assert [each["before"] for each in opening.kept.asked] == ["1001", "901", "801", "701", "601"]
  opening.expect(opening.empty).to_be_hidden()
  opening.earlier.click()
  opening.expect(opening.row(60)).to_be_attached()
  opening.at_the_end(60)
  opening.reads(6)


def test_a_touch_on_what_waits_while_the_page_is_read_leads_there_and_the_page_comes(lists_page):
  ask = m(62, "14:31", "bruno/thoe", "ask", "May I take the registry?")
  given = [LATEST[0], ask, LATEST[2]]
  opening = Opening(lists_page, [*OLDER, *given], holds=True)
  opening.facts.asks = [sheets.fact(ask, "open")]
  opening.watch(given)
  opening.reads(1)
  opening.kept.holds = False
  opening.screen.locator(".nk-stream-wait:visible").click()
  opening.page.wait_for_function("() => document.activeElement.closest('[data-id]')?.dataset.id === 'm-0062'")
  opening.kept.let()
  opening.expect(opening.row(60)).to_be_attached()
  opening.expect(opening.row(62)).to_be_in_viewport()
  opening.reads(2)


def test_a_filter_set_while_the_page_is_read_and_taken_away_fills_the_room_again(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST], holds=True).watch(LATEST)
  opening.reads(1)
  sheets.choose(searches.Choosing(opening), PHONE, "ana/doto")
  opening.kept.holds = False
  opening.kept.let()
  opening.reads(1)
  opening.expect(opening.row(63)).to_be_attached()
  opening.expect(opening.stream.locator(".nk-message")).to_have_count(1)
  opening.screen.locator(".nk-stream-filter button").click()
  opening.at_the_end(63)
  opening.reads(2)


def test_a_search_opened_and_closed_while_the_page_is_read_leaves_the_room_full(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST], holds=True).watch(LATEST)
  opening.reads(1)
  opening.page.locator("#jump-open:visible").click()
  opening.kept.holds = False
  opening.screen.locator(".nk-stream-search").get_by_role("button", name="Close search").click()
  opening.kept.let()
  opening.at_the_end(63)
  opening.reads(2)


def test_the_whole_window_taken_while_the_page_is_read_shows_it_at_the_end(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST], holds=True).watch(LATEST)
  opening.reads(1)
  opening.screen.locator('[data-role="full"]').click()
  opening.expect(opening.page.locator("html")).to_have_attribute("data-full", "")
  opening.kept.let()
  opening.at_the_end(63)
  opening.reads(1)


def test_a_room_opened_behind_another_tab_is_full_when_it_is_looked_at(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST])
  opening.screen.locator('[data-act="live"]:visible').click()
  opening.page.wait_for_function("() => window.__room.control")
  opening.room.seen(False)
  opening.room.say(live.here(*AGENTS), *LATEST, {"event": "caught-up", "sequence": 63})
  opening.room.seen(True)
  opening.at_the_end(63)
  opening.reads(1)
  nothing_new(opening)


def test_leaving_while_the_page_is_read_breaks_nothing(lists_page):
  opening = Opening(lists_page, [*OLDER, *LATEST], holds=True)
  broke = []
  opening.page.on("pageerror", lambda error: broke.append(str(error)))
  opening.watch(LATEST)
  opening.reads(1)
  opening.page.locator("#app-back").click()
  opening.expect(opening.screen.locator(".nk-room-live")).to_have_count(0)
  opening.kept.let()
  opening.page.wait_for_timeout(300)
  assert broke == []


@pytest.mark.parametrize("older", ["bruno/thoe", "bruno"])
def test_the_row_of_what_a_message_answers_says_the_owner_as_to_does(lists_page, older):
  ask = m(61, "14:30", older, "ask", "May I take the registry?")
  opening = Opening(lists_page, [ask, m(62, "14:31", "ana/doto", "ok", "Yes.", re="m-0061", to=older)]).watch([ask, m(62, "14:31", "ana/doto", "ok", "Yes.", re="m-0061", to=older)], last=62)
  opening.stream.locator('[data-id="m-0062"] .nk-message-head').click()
  value = opening.page.locator('dialog.nk-room-sheet .nk-fact:has(.nk-fact-label:text-is("Answers")) .nk-fact-value')
  opening.expect(value).to_have_text("thoe, bruno's agent" if "/" in older else "bruno")
