"""The live Journeys screen on a phone (#4436, spec 0020): the reference board Reef's real screen inside the real portal, on the
stand-in of test_journeys_browser.py with a scripted stream of the agents' events. A new red takes the main shot for its time and
gives it back; a cut is held under Pin and while one journey is read; a folded card gets its dot; an event asks for a reading of
what it changed, once for a burst; nothing moves under a finger, nor the scroll or the focus; the shell says how old the last event
is. Time is the test's: the clock stands still until it is set. Skips when there is no browser."""
import copy
import datetime
import importlib.machinery
import importlib.util
import itertools
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("journeys_list_browser", str(HERE / "test_journeys_browser.py"))
listed = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(listed)
journeys, screen_of, finger = listed.journeys, listed.screen_of, listed.finger
NOW, JOURNEYS, FOLLOW, ITEMS_OF = listed.NOW, listed.JOURNEYS, listed.FOLLOW, listed.ITEMS_OF
NAME = "example-api-2d2582a082-{}"
SERIAL = itertools.count(1)


def moment(seconds=0):
  return (NOW + datetime.timedelta(seconds=seconds)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def event(what, journey, item, at=0, **data):
  """One event as the followed list gives it, taken at seconds after NOW."""
  return {"specversion": "1.0", "id": f"k-{next(SERIAL)}", "type": f"dev.getnereus.board.{what}.v1", "received": moment(at), "time": moment(at), "actor": "user:ana",
          "data": {"journey": f"example/api#{journey}", "item": f"example/api#{item}", "order": 1, **data}}


def board(**states):
  """The nine journeys; states: another state by number (_9111="red"), a red one from NOW."""
  found = copy.deepcopy(listed.NINE)
  for each in found:
    said = states.get(f"_{each['status']['number']}")
    if said:
      each["state"] = said
      if said == "red":
        each["redRounds"] = {"count": 1, "hours": 24, "last": moment(1)}
      if said == "waits":
        each["activity"]["asks"] = [{"item": f"example/api#{each['status']['number'] + 1}", "agent": "galene", "line": "wait or fail at once?", "at": moment(1)}]
  return found


def go(page, seconds):
  """The clock, the server's too, at seconds after NOW, and what is due then."""
  page.stand.now = NOW + datetime.timedelta(seconds=seconds)
  page.clock.set_fixed_time(page.stand.now)
  screen_of(page).evaluate("(screen) => screen.beat()")


def heard(page, number, times=1):
  """Waits until the screen has the events said."""
  page.wait_for_function("([number, times]) => [...document.querySelector('nereus-journeys').heard.values()].filter((each) => each.journey.endsWith(`#${number}`)).length >= times", arg=[number, times])


def live(opened, events=(), **more):
  page = opened(answer=board(), events=list(events), **more)
  page.wait_for_function("() => document.querySelector('nereus-journeys')?.caught")
  return page


def red(page, number=9111, at=1):
  page.stand.answer = board(**{f"_{number}": "red"})
  page.stand.say(event("pullrequest.red", number, number + 7, at, pull_request="example/api#9204", round="0" * 8))
  heard(page, number)


def asked(page, path=JOURNEYS):
  return [each for each in page.stand.asked if each.startswith(path)]


def test_a_new_red_takes_the_main_shot_for_twenty_seconds_and_gives_it_back_to_the_one_that_waits(journeys):
  opened, expect = journeys
  page = live(opened)
  screen, title, snack = screen_of(page), screen_of(page).locator("#title"), screen_of(page).locator(".nk-snack")
  expect(title).to_contain_text("#9131")
  red(page)
  go(page, 6)
  expect(title).to_contain_text("#9111")
  expect(screen.locator(".shot .nk-state-chip")).to_have_text("Went red")
  expect(snack).to_have_text("Main shot: #9111, it went red")
  expect(snack).to_have_css("animation-name", "none")  # reduced motion, as the fixture asks
  expect(screen.locator(".shot")).to_have_css("animation-name", "none")
  go(page, 25)
  expect(title).to_contain_text("#9111")
  go(page, 27)
  expect(title).to_contain_text("#9131")
  expect(snack).to_have_text("Main shot: back to #9131, it waits for you")


def test_a_cut_under_pin_is_held_and_told_and_happens_once_unpinned(journeys):
  opened, expect = journeys
  page = live(opened)
  screen, title, snack = screen_of(page), screen_of(page).locator("#title"), screen_of(page).locator(".nk-snack")
  screen.locator(".shot [data-action=pin]").click()
  red(page)
  go(page, 6)
  expect(snack).to_have_text("#9111 went red. Pinned: the main shot stays on #9131")
  expect(title).to_contain_text("#9131")
  screen.locator(".shot [data-action=next]").click()  # the pin follows the person
  expect(title).to_contain_text("#9141")
  go(page, 40)
  expect(title).to_contain_text("#9141")
  screen.locator(".shot [data-action=pin]").click()
  expect(title).to_contain_text("#9111")
  expect(snack).to_have_text("Main shot: #9111, it went red")


def test_a_journey_the_person_went_to_stays_until_another_begins_to_wait(journeys):
  opened, expect = journeys
  page = opened(answer=[each for each in board() if each["status"]["number"] != 9131], events=[])
  page.wait_for_function("() => document.querySelector('nereus-journeys')?.caught")
  screen, title = screen_of(page), screen_of(page).locator("#title")
  screen.locator(".row", has_text="#9101").click()
  expect(title).to_contain_text("#9101")
  page.stand.answer = [each for each in board(_9121="waits") if each["status"]["number"] != 9131]
  page.stand.say(event("item.reported", 9101, 9106, 1, agent="halia", line="all rows restored"), event("item.asked", 9121, 9122, 1, agent="galene", line="wait or fail at once?"))
  heard(page, 9121)
  go(page, 7)
  expect(title).to_contain_text("#9121")
  expect(screen.locator(".report")).to_contain_text("galene #9122 asks: wait or fail at once?")
  expect(screen.locator(".nk-snack")).to_have_text("Main shot: #9121, it waits for you")


def test_what_is_read_while_the_picker_is_open_cuts_once_it_closes_and_never_over_the_person_s_choice(journeys):
  opened, expect = journeys
  page = live(opened)
  screen, title = screen_of(page), screen_of(page).locator("#title")

  def picker():
    screen.locator(".shot [data-action=pick]").click()
    page.wait_for_function("() => history.state && history.state.nereusLayer === true")

  picker()
  red(page)
  go(page, 6)
  expect(screen.locator("#picker")).to_be_visible()
  expect(title).to_contain_text("#9131")
  page.keyboard.press("Escape")
  expect(title).to_contain_text("#9111")
  go(page, 27)
  expect(title).to_contain_text("#9131")
  page.wait_for_function("() => !(history.state && history.state.nereusLayer)")
  picker()
  red(page, 9121, at=30)
  go(page, 37)
  screen.locator(".prow", has_text="#9161").click()
  expect(title).to_contain_text("#9161")
  expect(screen.locator(".nk-snack")).to_have_text("#9121 went red")
  go(page, 60)
  expect(title).to_contain_text("#9161")


def test_an_event_is_told_on_its_journey_marks_the_folded_card_and_cuts_nothing_there(journeys):
  opened, expect = journeys
  page = live(opened, [event("item.released", 9131, 9137, -60, agent="doto")])
  screen = screen_of(page)
  screen.locator(".shot [data-action=open]").click()
  events, dot = screen.locator('[data-card="events"]'), screen.locator('[data-card="events"] .nk-card-new')
  expect(events.locator(".nk-card-summary")).to_have_text("last event 1 min ago")
  expect(dot).to_have_count(0)  # what came before the screen opened is no news
  page.stand.say(event("item.reported", 9131, 9137, 2, agent="doto", line="<b>see</b> http://example.com/x and https://example.com/y"), event("item.reported", 9131, 9999, 2, agent="doto", line="on no step"))
  heard(page, 9131, 3)
  go(page, 3)
  expect(dot).to_have_count(1)
  expect(events.locator(".nk-card-summary")).to_have_text("last event just now")
  events.locator("[data-card-control=toggle]").click()
  expect(events.locator(".event").first).to_contain_text("doto #9137 <b>see</b> … and https://example.com/y")
  expect(events.locator("a, b b")).to_have_count(0)
  expect(events).not_to_contain_text("on no step")
  expect(dot).to_have_count(0)
  red(page, at=4)
  go(page, 11)
  expect(screen.locator(".nk-snack")).to_have_text("#9111 went red")
  expect(screen.locator("#title")).to_contain_text("#9131")
  screen.locator("#body [data-action=back]").click()
  expect(screen.locator(".shot #title")).to_contain_text("#9111")  # held until the person came back


def test_a_burst_makes_one_reading_of_the_journey_it_names_and_never_of_the_list(journeys):
  opened, expect = journeys
  page = live(opened)
  before = len(asked(page))
  page.stand.say(*(event("item.reported", 9101, 9106, 0, agent="halia", line=f"line {at}") for at in range(30)))
  heard(page, 9101, 30)
  go(page, 3)
  assert len(asked(page)) == before  # the API may still answer from what it read before the event
  go(page, 6)
  page.wait_for_function("() => { const screen = document.querySelector('nereus-journeys'); return !screen.rereading && !screen.changed.size; }")
  assert asked(page)[before:] == [f"{JOURNEYS}/{NAME.format(9101)}"] and asked(page, ITEMS_OF) == []
  expect(page.locator("#shell-live-text")).to_have_text("Live · event 6 s ago")


def test_the_shell_says_how_old_the_last_event_is_and_live_alone_with_none(journeys):
  opened, expect = journeys
  page = live(opened)
  chip, updated = page.locator("#shell-live-text"), page.locator("#shell-updated")
  expect(chip).to_have_text("Live")
  page.stand.say(event("item.claimed", 9101, 9106, 0, agent="halia"))
  heard(page, 9101)
  go(page, 4)
  expect(chip).to_have_text("Live · event 4 s ago")
  expect(updated).to_be_hidden()
  page.evaluate("() => { document.documentElement.setAttribute('data-live', 'off'); document.dispatchEvent(new CustomEvent('nereus-prefs')); }")
  expect(chip).not_to_contain_text("event")


def test_nothing_is_drawn_under_a_finger_and_a_cut_moves_no_row_and_no_focus(journeys):
  opened, expect = journeys
  page = live(opened, height=640)
  screen = screen_of(page)
  title, scroll = screen.locator("#title"), screen.locator("#scroll")
  cdp = page.context.new_cdp_session(page)
  scroll.evaluate("(node) => { node.scrollTop = node.scrollHeight; }")
  expect(screen.locator("#compact")).to_be_visible()
  row = screen.locator(".row", has_text="#9121")
  row.focus()
  was, box = row.bounding_box()["y"], row.bounding_box()
  cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": box["x"] + 40, "y": box["y"] + 20}]})
  red(page)
  page.stand.answer[3]["activity"] = {"agents": 0}  # no last report, no forecast: a main shot of another height
  page.stand.answer[3]["forecast"] = {"tooEarly": True}
  go(page, 6)
  page.wait_for_function("() => { const screen = document.querySelector('nereus-journeys'); return !screen.rereading && screen.waiting; }")
  expect(title).to_contain_text("#9131")
  cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []})
  expect(title).to_contain_text("#9111")
  page.wait_for_function("([row, was]) => Math.abs(row.getBoundingClientRect().top - was) <= 1", arg=[row.element_handle(), was])
  expect(row).to_be_focused()


def test_who_may_not_follow_the_events_has_the_readings_as_before(journeys):
  opened, expect = journeys
  page = opened(answer=board())
  screen = screen_of(page)
  expect(screen.locator("#title")).to_contain_text("#9131")
  page.stand.answer = board(_9111="red")
  listed.refresh(page)
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(page.locator("#shell-live-text")).to_have_text("Live")


def test_a_lost_stream_keeps_the_journeys_and_its_time_and_the_shell_says_it(journeys):
  opened, expect = journeys
  page = live(opened, [event("item.claimed", 9101, 9106, -4, agent="halia")])
  chip, updated = page.locator("#shell-live-text"), page.locator("#shell-updated")
  expect(chip).to_have_text("Live · event 4 s ago")
  page.clock.set_fixed_time(NOW + datetime.timedelta(seconds=90))
  page.stand.cut((503, {"error": {"code": "Unavailable", "message": "try again in a moment"}}))
  page.wait_for_function("() => document.querySelector('nereus-journeys').lost")
  expect(chip).to_have_text("Could not update")
  expect(updated).to_contain_text("02:21")
  expect(screen_of(page).locator(".row")).to_have_count(4)
  go(page, 300)
  listed.refresh(page)  # the journeys are still read, and the time is the events'
  expect(updated).to_contain_text("02:21")
  expect(chip).to_have_text("Could not update")
  page.stand.refusal = None
  page.wait_for_function("(was) => document.querySelector('nereus-journeys').caught > was", arg=(NOW.timestamp() + 100) * 1000, timeout=40000)
  page.stand.say(event("item.released", 9101, 9106, 298, agent="halia"))
  page.wait_for_function("() => !document.querySelector('nereus-journeys').lost", timeout=40000)
  expect(chip).to_have_text("Live · event 2 s ago")


def test_the_events_go_away_when_the_person_may_no_longer_follow_them(journeys):
  opened, expect = journeys
  page = live(opened, [event("item.released", 9131, 9137, -60, agent="doto")])
  screen, chip = screen_of(page), page.locator("#shell-live-text")
  screen.locator(".shot [data-action=open]").click()
  events = screen.locator('[data-card="events"]')
  events.locator("[data-card-control=toggle]").click()
  expect(events).to_contain_text("gave it back")
  expect(chip).to_have_text("Live · event 1 min ago")
  page.stand.cut((403, {"error": {"code": "AccessRequired", "message": "you have no granted Access to nereus-board"}}))
  expect(events).not_to_contain_text("gave it back")
  expect(events).to_contain_text("asks you")  # what the journey itself says stays
  expect(chip).to_have_text("Live")
