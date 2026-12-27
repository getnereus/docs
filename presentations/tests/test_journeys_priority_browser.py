"""Prioritise on the Journeys screen (#4439, spec 0020): the reference board Reef's real screen inside the real portal, on the
stand-in of test_journeys_browser.py, which takes the order and says who may write it. The person moves a journey with up and
down, or drags it on a computer, and saves: the rows are renumbered and a snack names it. A refused save keeps the old order and
says why and what comes next; while the mode is open nothing cuts in. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("journeys_live_browser", str(HERE / "test_journeys_live_browser.py"))
events = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(events)
listed = events.listed
journeys, screen_of, baseline = listed.journeys, listed.screen_of, listed.baseline
NAME = "example-api-2d2582a082-{}"
ORDER = [9101, 9131, 9141, 9111, 9121, 9171, 9161, 9151, 9181]
MOVED = [9101, 9131, 9111, 9141, 9121, 9171, 9161, 9151, 9181]
PHONE, DESK = (390, 844), (1440, 900)


def names(numbers):
  return [NAME.format(number) for number in numbers]


def prioritise(opened, expect, size=PHONE, may=True, **more):
  """Opens the mode."""
  page = opened(*size, may=may, **more)
  screen = screen_of(page)
  screen.get_by_role("button", name="Prioritise").click()
  expect(screen.locator("[data-row]")).to_have_count(9)
  return page, screen


def in_order(screen, expect, numbers):
  expect(screen.locator("[data-row] .jtitle .num")).to_have_text([f"#{number}" for number in numbers])
  expect(screen.locator("[data-row] .place")).to_have_text([str(place) for place in range(1, len(numbers) + 1)])


def button(screen, name):
  return screen.get_by_role("button", name=name, exact=True)


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_a_saved_order_renumbers_the_rows_and_a_snack_names_the_journey_that_moved(journeys, size):
  opened, expect = journeys
  page, screen = prioritise(opened, expect, size)
  expect(screen.get_by_text("The coordinating agents follow this order. They are told when it changes.")).to_be_visible()
  expect(button(screen, "Save priority")).to_have_attribute("aria-disabled", "true")
  expect(button(screen, "Move #9101 up")).to_have_attribute("aria-disabled", "true")
  expect(button(screen, "Move #9181 down")).to_have_attribute("aria-disabled", "true")
  expect(screen.locator("[data-row]", has_text="on the main shot")).to_contain_text("#9131")
  button(screen, "Move #9111 up").click()
  in_order(screen, expect, MOVED)
  expect(button(screen, "Move #9111 up")).to_be_focused()
  expect(screen.locator("#said")).to_have_text("#9111 is now 3 of 9")
  page.stand.order_free.clear()
  button(screen, "Save priority").click()
  expect(button(screen, "Saving…")).to_have_attribute("aria-busy", "true")
  expect(button(screen, "Saving…")).to_be_disabled()
  expect(button(screen, "Cancel")).to_have_attribute("aria-disabled", "true")
  button(screen, "Move #9111 down").dispatch_event("click")
  in_order(screen, expect, MOVED)
  page.stand.order_free.set()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9111 is now priority 3")
  assert page.stand.orders == [("/v1/board/journeys", {"version": "a" * 12, "journeys": names(MOVED)})]
  expect(screen.locator("[data-row]")).to_have_count(0)
  expect(button(screen, "Prioritise")).to_be_focused()
  places = screen.locator(".row .place" if size == PHONE else "#side .tile .place")
  expect(places).to_have_text(["1", "3", "4", "5"])
  expect(screen.locator(".row .jtitle .num" if size == PHONE else "#side .tile .tname .num")).to_have_text(["#9101", "#9111", "#9141", "#9121"])


def test_the_first_place_is_said_as_first_and_a_second_save_goes_from_the_version_of_the_one_before(journeys):
  opened, expect = journeys
  page, screen = prioritise(opened, expect)
  button(screen, "Move #9131 up").click()
  button(screen, "Save priority").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9131 is now first")
  button(screen, "Prioritise").click()
  button(screen, "Move #9131 down").click()
  button(screen, "Save priority").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9101 is now first")
  assert [asked["version"] for _, asked in page.stand.orders] == ["a" * 12, "b" * 12]


def test_cancel_and_an_order_put_back_write_nothing(journeys):
  opened, expect = journeys
  page, screen = prioritise(opened, expect)
  button(screen, "Move #9101 down").click()
  expect(button(screen, "Save priority")).to_have_attribute("aria-disabled", "false")
  button(screen, "Move #9101 up").click()
  expect(button(screen, "Save priority")).to_have_attribute("aria-disabled", "true")
  button(screen, "Move #9101 down").click()
  button(screen, "Cancel").click()
  expect(button(screen, "Prioritise")).to_be_focused()
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9141", "#9111", "#9121"])
  assert page.stand.orders == []


@pytest.mark.parametrize(("may", "size"), [(False, PHONE), (None, PHONE), (False, DESK)])
def test_who_may_not_change_the_order_sees_the_numbers_and_no_control(journeys, may, size):
  opened, expect = journeys
  page = opened(*size, may=may)
  screen = screen_of(page)
  expect(screen.locator(".place").first).to_be_visible()
  page.wait_for_function("() => { const { priority } = document.querySelector('nereus-journeys'); return priority.kit && !priority.asking; }")
  expect(button(screen, "Prioritise")).to_have_count(0)
  if may is None:  # it did not answer: the next list asks again
    page.stand.may = True
    listed.refresh(page)
    expect(button(screen, "Prioritise")).to_be_visible()


# What a refused save says.

def error(code, message="the API's own words", **more):
  return {"error": {"code": code, "message": message, **more}}


def refused(opened, expect, answer, size=PHONE):
  page, screen = prioritise(opened, expect, size)
  button(screen, "Move #9111 up").click()
  page.stand.ordering = answer
  button(screen, "Save priority").click()
  alert = screen.get_by_role("alert")
  expect(alert).to_be_visible()
  return page, screen, alert


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_an_order_somebody_else_saved_first_is_said_with_the_way_to_see_it(journeys, size):
  opened, expect = journeys
  page, screen, alert = refused(opened, expect, (409, error("OrderChanged", version="c" * 12, journeys=[9181])), size)
  expect(alert).to_contain_text("The priority was not saved")
  expect(alert).to_contain_text("Somebody else saved another order first.")
  in_order(screen, expect, MOVED)  # what the person did is still there to see
  page.stand.reorder([9181, *ORDER[:-1]], "c" * 12)
  alert.get_by_role("button", name="See the order now").click()
  expect(screen.locator("[data-row]")).to_have_count(0)
  expect((screen.locator(".row .jtitle .num") if size == PHONE else screen.locator("#side .tile .tname .num")).first).to_have_text("#9181")


@pytest.mark.parametrize(("answer", "why", "step"), [
  ((409, error("OrderChanged", version="a" * 12)), "A journey of this order is no longer open.", "See the order now"),
  ((404, error("NotFound")), "A journey of this order is no longer open.", "See the order now"),
  ((409, error("Conflict")), "Another order is being saved at this moment.", "Try again"),
  ((503, error("Incomplete")), "The write stopped halfway.", "See the order now"),
  ((503, error("ReefMissing", "the board reef is not installed")), "the board reef is not installed", "Try again"),
])
def test_a_refused_save_keeps_the_old_order_and_says_why(journeys, answer, why, step):
  opened, expect = journeys
  page, screen, alert = refused(opened, expect, answer)
  expect(alert).to_contain_text(why)
  expect(alert.get_by_role("button", name=step)).to_be_visible()
  expect(alert).to_contain_text("saved only in part" if answer[1].get("error", {}).get("code") == "Incomplete" else "The priority was not saved")
  expect(button(screen, "Save priority")).to_be_enabled()
  button(screen, "Cancel").click()
  expect(alert).to_have_count(0)
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9141", "#9111", "#9121"])


def test_try_again_sends_the_same_order(journeys):
  opened, expect = journeys
  page, screen, alert = refused(opened, expect, listed.AWAY)
  page.stand.ordering = None
  alert.get_by_role("button", name="Try again").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9111 is now priority 3")
  assert page.stand.orders[0] == page.stand.orders[1]


def test_a_save_with_no_answer_is_not_known_and_the_order_can_be_seen_or_sent_again(journeys):
  opened, expect = journeys
  page, screen, alert = refused(opened, expect, (502, {}))
  expect(alert).to_contain_text("It is not known whether the priority was saved")
  expect(alert).to_contain_text("The platform did not answer. Check the connection.")
  expect(alert).not_to_contain_text("not saved")
  expect(button(screen, "Save priority")).to_be_enabled()
  page.stand.reorder(names(MOVED), "b" * 12)
  alert.get_by_role("button", name="See the order now").click()
  expect(screen.locator("[data-row]")).to_have_count(0)
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9111", "#9141", "#9121"])


def test_an_order_changed_after_a_save_with_no_answer_that_was_written_is_saved_over_it(journeys):
  """The order there is the person's own, its answer lost: nobody else is blamed for it."""
  opened, expect = journeys
  page, screen, _ = refused(opened, expect, (502, {}))
  page.stand.ordering = [(409, error("OrderChanged", version="c" * 12, journeys=MOVED))]
  button(screen, "Move #9181 up").click()
  button(screen, "Save priority").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9111 is now priority 3")
  expect(screen.locator("[data-row]")).to_have_count(0)
  last = names([*MOVED[:-2], 9181, 9151])
  assert [(sent["version"], sent["journeys"]) for _, sent in page.stand.orders] == [("a" * 12, names(MOVED)), ("a" * 12, last), ("c" * 12, last)]


def test_after_a_save_with_no_answer_another_s_order_is_still_said_and_kept(journeys):
  opened, expect = journeys
  page, screen, alert = refused(opened, expect, (502, {}))
  page.stand.ordering = (409, error("OrderChanged", version="c" * 12, journeys=[9181, *ORDER[:-1]]))
  button(screen, "Save priority").click()
  expect(alert).to_contain_text("Somebody else saved another order first.")
  assert len(page.stand.orders) == 2


def test_the_refusal_goes_with_the_mode_and_with_no_order_left_nothing_is_tried_again(journeys):
  opened, expect = journeys
  page, screen, alert = refused(opened, expect, listed.AWAY, DESK)
  page.evaluate("() => { location.hash = '#/board/journeys/9111'; }")
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(alert).to_have_count(0)
  button(screen, "Prioritise").click()
  button(screen, "Move #9111 up").click()
  page.stand.order_free.clear()
  button(screen, "Save priority").click()
  expect(button(screen, "Saving…")).to_be_visible()
  page.evaluate("() => { location.hash = '#/board/journeys/9141'; }")
  expect(screen.locator("[data-row]")).to_have_count(0)
  page.stand.order_free.set()
  expect(alert).to_contain_text("the board reef is not installed")
  expect(alert).to_contain_text("To change the order, open Prioritise again.")
  expect(alert.get_by_role("button", name="Try again")).to_have_count(0)


def test_who_lost_the_right_meanwhile_is_told_and_has_the_control_no_more(journeys):
  opened, expect = journeys
  _, screen, alert = refused(opened, expect, listed.DENIED)
  expect(alert).to_contain_text("You may no longer change the priority.")
  expect(alert).to_contain_text("An administrator of the platform gives this access.")
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9141", "#9111", "#9121"])
  expect(button(screen, "Prioritise")).to_have_count(0)


# While the mode is open.


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_nothing_cuts_in_while_the_mode_is_open_and_the_news_comes_with_cancel(journeys, size):
  opened, expect = journeys
  page, screen = prioritise(opened, expect, size, answer=events.board(), events=[])
  page.wait_for_function("() => document.querySelector('nereus-journeys').caught")
  button(screen, "Move #9101 down").click()
  events.red(page)
  events.go(page, 7)
  listed.refresh(page)
  page.wait_for_function("() => document.querySelector('nereus-journeys').waiting")
  in_order(screen, expect, [9131, 9101, *ORDER[2:]])
  expect(screen.locator(".nk-snack")).to_have_count(0)
  if size == DESK:
    expect(screen.locator("#title")).to_contain_text("#9131")
    expect(screen.locator(".shot [data-action=pick]")).to_have_count(0)
  button(screen, "Cancel").click()
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(screen.locator(".nk-snack")).to_contain_text("Main shot: #9111, it went red")


def test_an_order_saved_meanwhile_by_another_shows_after_cancel(journeys):
  opened, expect = journeys
  page, screen = prioritise(opened, expect)
  page.stand.reorder([9181, *ORDER[:-1]], "c" * 12)
  listed.refresh(page)
  page.wait_for_function("() => document.querySelector('nereus-journeys').waiting")
  in_order(screen, expect, ORDER)
  button(screen, "Cancel").click()
  expect(screen.locator(".row .jtitle .num").first).to_have_text("#9181")


def test_a_save_says_which_order_the_person_saw_whatever_was_read_since(journeys):
  """The API refuses it then, and the other person's order stands."""
  opened, expect = journeys
  page, screen = prioritise(opened, expect)
  page.stand.reorder(names([9181, *ORDER[:-1]]), "c" * 12)
  listed.refresh(page)
  page.wait_for_function("() => document.querySelector('nereus-journeys').version === 'cccccccccccc'")
  page.stand.ordering = (409, error("OrderChanged", version="c" * 12, journeys=[9181]))
  button(screen, "Move #9111 up").click()
  button(screen, "Save priority").click()
  expect(screen.get_by_role("alert")).to_contain_text("Somebody else saved another order first.")
  assert [sent["version"] for _, sent in page.stand.orders] == ["a" * 12]


# The next answer the screen reads comes when window.late() is called, and window.taken says that the screen has it. Held in the page: with the test's routes on, the browser
# keeps a write waiting behind a read of the same address, which it does not do for a person.
LATE = """(screen) => { const { read, readList } = screen;
screen.readList = async () => { delete screen.readList; await readList.call(screen); window.taken = true; };
screen.read = async (...asked) => {
  delete screen.read;
  const body = await read.apply(screen, asked);
  await new Promise((go) => { window.late = go; });
  return body;
}; screen.refresh(); }"""


def test_a_list_asked_for_before_a_save_and_answered_after_it_changes_nothing(journeys):
  opened, expect = journeys
  page, screen = prioritise(opened, expect)
  screen.evaluate(LATE)
  page.wait_for_function("() => window.late")
  button(screen, "Move #9111 up").click()
  button(screen, "Save priority").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9111 is now priority 3")
  page.stand.free.clear()  # the next list, which would put it right, is not here yet
  page.evaluate("() => window.late()")
  page.wait_for_function("() => window.taken")
  expect(screen.locator(".row .jtitle .num")).to_have_text(["#9101", "#9111", "#9141", "#9121"])
  page.wait_for_function("() => document.querySelector('nereus-journeys').version === 'bbbbbbbbbbbb'")


@pytest.mark.parametrize("size", [PHONE, DESK], ids=["phone", "desk"])
def test_a_journey_github_no_longer_has_is_not_in_the_order_and_a_save_takes_it_out(journeys, size):
  """It keeps its place until an order leaves it out (spec 0020). Here it is the one on the main shot, too."""
  opened, expect = journeys
  answer = json.loads(json.dumps(listed.NINE))
  gone = next(each for each in answer if each["status"]["number"] == 9131)
  gone["status"]["conditions"] = [{"type": "Ready", "status": "False", "reason": "NotFound"}]
  page = opened(*size, may=True, answer=answer)
  screen = screen_of(page)
  expect(screen.locator("#title")).to_contain_text("#9131")
  button(screen, "Prioritise").click()
  in_order(screen, expect, [each for each in ORDER if each != 9131])
  button(screen, "Move #9111 up").click()
  button(screen, "Save priority").click()
  expect(screen.locator(".nk-snack")).to_contain_text("Priority saved: #9111 is now priority 2")
  assert page.stand.orders[0][1]["journeys"] == names([9101, 9111, 9141, 9121, 9171, 9161, 9151, 9181])
  expect(screen.locator("#title")).not_to_contain_text("#9131")


def test_the_events_card_says_who_moved_what_and_which_agent_read_it(journeys):
  opened, expect = journeys
  page = events.live(opened, width=1440, height=900, may=True)
  screen = screen_of(page)
  saved = {**events.event("journey.prioritized", 1, 1, at=1), "actorname": "ana", "data": {"version": "c" * 12, "previous": "a" * 12, "replaced": ORDER, "journeys": [9181, *ORDER[:-1]]}}
  read = {**events.event("journey.priorityread", 1, 1, at=2), "data": {"order": 2, "agent": "halia", "version": "c" * 12}}
  unknown = {**events.event("journey.priorityread", 2, 1, at=3), "data": {"order": 3, "agent": "doto", "version": "f" * 12}}
  page.stand.reorder([9181, *ORDER[:-1]], "c" * 12)
  page.stand.say(saved, unknown, read)
  page.wait_for_function("() => [...document.querySelector('nereus-journeys').heard.values()].some(({ kind }) => kind === 'read')")
  events.go(page, 3)
  told = screen.locator("[data-card=events] .event")
  expect(told.nth(0)).to_contain_text("halia read the new priority")
  expect(told.nth(1)).to_contain_text("ana moved #9181 to priority 1")
  expect(told.filter(has_text="doto read")).to_have_count(0)  # a version that is no order of the board
  screen.evaluate("(screen) => screen.follow()")  # another person's order: the list is read again
  expect(screen.locator("#side .tile .tname .num").first).to_have_text("#9181")


# On a computer.


def test_a_row_is_dragged_to_its_place_and_nothing_is_drawn_under_it(journeys):
  opened, expect = journeys
  page, screen = prioritise(opened, expect, DESK)
  row = lambda number: screen.locator(f"[data-row='{NAME.format(number)}']")  # noqa: E731
  start, end = row(9141).locator(".jtitle").bounding_box(), row(9101).bounding_box()
  page.mouse.move(start["x"] + 20, start["y"] + 8)
  page.mouse.down()
  page.mouse.move(start["x"] + 20, start["y"] - 40)
  page.mouse.move(start["x"] + 20, end["y"] + 4)
  expect(row(9141)).to_have_attribute("data-dragging", "")
  expect(row(9101)).to_have_attribute("data-drop", "before")
  screen.evaluate("(screen) => { screen.language = 'pt-BR'; screen.letGo(); screen.render(); }")
  expect(row(9141)).to_have_attribute("data-dragging", "")
  page.mouse.up()
  expect(button(screen, "Salvar prioridade")).to_be_visible()
  in_order(screen, expect, [9141, 9101, 9131, *ORDER[3:]])


def test_the_strip_follows_the_person_s_order_and_an_address_ends_the_mode(journeys):
  opened, expect = journeys
  page, screen = prioritise(opened, expect, DESK)
  button(screen, "Move #9131 up").click()
  expect(screen.locator(".shot .posn")).to_contain_text("1 of 9")
  screen.locator(".shot [data-action=next]").click()
  expect(screen.locator("#title")).to_contain_text("#9101")
  expect(screen.locator("[data-row]", has_text="on the main shot")).to_contain_text("#9101")
  page.evaluate("() => { location.hash = '#/board/journeys/9111'; }")
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(screen.locator("[data-row]")).to_have_count(0)


FITS = """(host) => { const found = [], root = host.shadowRoot; for (const node of root.querySelectorAll('.savebar button, .order .row, .updown, .head-acts > *')) {
  const box = node.getBoundingClientRect(), pane = node.closest('.screen').getBoundingClientRect();
  if (node.scrollWidth > node.clientWidth + 1 || box.left < pane.left - 1 || box.right > pane.right + 1) found.push(node.className || node.textContent); } return found; }"""


def fits(page):
  page.wait_for_function(f"() => ({FITS})(document.querySelector('nereus-journeys')).length === 0")


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("width", [320, 390, 840, 1100, 1440])
def test_the_mode_fits_every_width_with_long_titles(journeys, width, locale):
  opened, expect = journeys
  long = json.loads(json.dumps(listed.NINE))
  for each in long:
    each["status"] |= {"title": listed.LONG, "progress": {"done": 14, "total": 38}}
  page = opened(width, 800, locale=locale, answer=long, may=True)
  screen = screen_of(page)
  expect(screen.locator("[data-action=prioritise]")).to_be_visible()
  fits(page)
  screen.locator("[data-action=prioritise]").click()
  expect(screen.locator("[data-row]")).to_have_count(9)
  fits(page)
  baseline.assert_no_overflow(page)
  for each in screen.locator(".updown button, .savebar button").all():
    box = each.bounding_box()
    assert box["width"] >= 43.9 and box["height"] >= 43.9


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("size", [PHONE, DESK], ids=["390x844", "1440x900"])
def test_the_mode_matches_its_baseline(journeys, size, scheme):
  opened, expect = journeys
  page, screen = prioritise(opened, expect, size, scheme=scheme)
  if size == DESK:
    expect(screen.locator("[data-card=steps] li").first).to_be_visible()
  button(screen, "Move #9111 up").click()
  in_order(screen, expect, MOVED)
  page.mouse.move(0, 0)
  baseline.matches(page, f"journeys-prioritise-{size[0]}x{size[1]}-{scheme}")
