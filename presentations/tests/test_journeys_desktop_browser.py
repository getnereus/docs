"""The Journeys screen on a computer (#4432, spec 0020): the reference board Reef's real screen inside the real portal, on the
stand-in of test_journeys_browser.py. The main shot with its five cards stands beside the column of the others, the cards in
two columns once the screen has 996 px, what the portal's menu leaves of a 1240 px window; the picker is a menu; a card is dragged to its place, across the columns too; an address puts its
journey on the main shot. Nothing overflows, overlaps or is cut from 840 to 1440 px in both languages, the widths between 840
and 1240 px that the mockup did not draw among them. Skips when there is no browser."""
import importlib.machinery
import importlib.util
import json
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, file):
  loader = importlib.machinery.SourceFileLoader(name, str(HERE / file))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
  loader.exec_module(module)
  return module


one, events = load("journey_browser", "test_journey_browser.py"), load("journeys_live_browser", "test_journeys_live_browser.py")
listed, journeys, baseline = one.listed, one.journeys, one.baseline
card, in_order, screen_of, NAMES = one.card, one.in_order, one.listed.screen_of, one.NAMES
KEY = "nereus.cards.journey.desk"
OTHERS = ["#9101", "#9141", "#9111", "#9121"]


def shown(opened, expect, width=1440, height=900, title="#9131", **more):
  """Opens the screen on a computer, its steps read."""
  page = opened(width, height, **more)
  screen = screen_of(page)
  expect(screen.locator(".shot #title")).to_contain_text(title)
  expect(card(screen, "steps").locator("li").first).to_be_visible()
  return page, screen


def in_columns(page, count):
  """Waits until the cards stand in that many columns."""
  page.wait_for_function("(count) => new Set([...document.querySelector('nereus-journeys').shadowRoot.getElementById('column').children].map((each) => Math.round(each.getBoundingClientRect().left))).size === count", arg=count)


def placed(page, rule, timeout=30000):
  """Waits until a rule on the boxes of the screen holds; at(selector) is the box of its first piece."""
  page.wait_for_function("() => { const root = document.querySelector('nereus-journeys').shadowRoot, at = (selector) => root.querySelector(selector).getBoundingClientRect(); return " + rule + "; }", timeout=timeout)


UNDER = "Math.abs(at('#picker').left - at('.shot .pos').left - 6) <= 1 && Math.abs(at('#picker').top - at('.shot .pos').bottom + 2) <= 1"


def drag(page, handle, to, above=True):
  """The mouse takes a handle to a card: over its first pixels, or its last."""
  start, end = handle.bounding_box(), to.bounding_box()
  page.mouse.move(start["x"] + start["width"] / 2, start["y"] + start["height"] / 2)
  page.mouse.down()
  y = end["y"] + (4 if above else end["height"] - 4)
  page.mouse.move(end["x"] + 40, (start["y"] + y) / 2)
  page.mouse.move(end["x"] + 60, y)


@pytest.mark.parametrize(("width", "columns"), [(1100, 1), (1440, 2)])
def test_the_main_shot_and_its_five_cards_stand_beside_the_others_by_priority(journeys, width, columns):
  opened, expect = journeys
  page, screen = shown(opened, expect, width)
  in_order(screen, expect, NAMES)
  expect(screen.locator("#column [aria-expanded=true]")).to_have_count(5)
  in_columns(page, columns)
  tiles = screen.locator("#side .tile")
  expect(tiles).to_have_count(4)
  for at, number in enumerate(OTHERS):
    expect(tiles.nth(at)).to_contain_text(number)
  expect(tiles.first).to_contain_text("50% by Wed · 85% by Fri next week")
  expect(tiles.nth(3)).to_contain_text("Too early to forecast")
  placed(page, "at('#side .tile').left >= at('.shot').right")
  # The cards hold the figures and the chart, so the main shot does not; and it is the journey already, so its title opens nothing.
  expect(screen.locator(".shot .figures, .shot .dist, [data-action=open]")).to_have_count(0)
  expect(screen.locator(".shot .report")).to_contain_text("Should a call over the limit wait or fail at once?")
  expect(screen.locator(".shot .acts")).to_have_text("PinFold")
  expect(screen.get_by_text("Prioritise")).to_have_count(0)  # this person may not (#4439)
  expect(page.locator("#app-title")).to_have_text("Journeys")
  screen.locator("#side .quiet").click()
  expect(screen.locator("#side .row")).to_have_count(4)
  assert {path for path in page.stand.asked if path.startswith("/v1/board")} == {"/v1/board/journeys", "/v1/board/items?journey=example-api-2d2582a082-9131"}


def test_a_journey_of_the_column_takes_the_main_shot_and_its_pin_holds_it_there(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  screen.locator("#side [data-action=show]").first.click()
  expect(screen.locator("#title")).to_contain_text("#9101")
  expect(screen.locator("#body [data-action=pick]")).to_be_focused()
  expect(card(screen, "steps").locator("li")).to_have_count(9)
  expect(screen.locator("#side .tile").first).to_contain_text("#9131")
  expect(screen.locator(".shot [data-action=pin]")).to_have_attribute("aria-pressed", "false")
  screen.get_by_role("button", name="Put #9111 on the main shot and pin it").click()
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(screen.locator(".shot [data-action=pin]")).to_have_text("Pinned")
  assert "journeys/" not in page.url  # the list's own address: a journey's is a link's


def test_the_position_opens_a_menu_under_it_that_the_keyboard_walks(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  position = screen.locator(".shot [data-action=pick]")
  expect(position).to_have_attribute("aria-haspopup", "menu")
  position.click()
  menu = screen.get_by_role("menu", name="Journeys by priority")
  expect(menu.get_by_role("menuitem")).to_have_count(9)
  expect(position).to_have_attribute("aria-expanded", "true")
  expect(menu.locator("[aria-current]")).to_be_focused()
  placed(page, f"at('#picker').width === 440 && {UNDER}")
  page.keyboard.press("Tab")
  expect(menu.get_by_role("menuitem").nth(2)).to_be_focused()
  page.keyboard.press("Shift+Tab")
  page.keyboard.press("Escape")
  expect(screen.locator("#picker")).to_be_hidden()
  expect(position).to_be_focused()
  expect(position).to_have_attribute("aria-expanded", "false")
  position.click()
  page.mouse.click(1300, 880)  # beside it
  expect(screen.locator("#picker")).to_be_hidden()
  position.click()
  page.keyboard.press("End")
  page.keyboard.press("Enter")
  expect(screen.locator("#title")).to_contain_text("#9181")


def test_the_strip_comes_back_in_one_line_and_fold_leaves_the_cards_and_every_journey(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect, 1100)
  compact = screen.locator("#compact")
  expect(compact).to_be_hidden()
  screen.locator("#scroll").evaluate("(node) => { node.scrollTop = 400; }")
  expect(compact).to_be_visible()
  expect(compact).to_contain_text("Rate limits hold across every replica")
  placed(page, "at('#compact').height < 64")
  expect(screen.locator("#side .tile").first).to_be_in_viewport()
  compact.locator("[data-action=pick]").click()
  expect(screen.locator("#picker [aria-current]")).to_be_focused()
  placed(page, "at('#picker').top > at('#compact').top")
  page.keyboard.press("Escape")
  compact.locator("[data-action=fold]").click()
  expect(screen.locator(".shot")).to_have_count(0)
  expect(compact.locator("[data-action=fold]")).to_have_text("Open")
  expect(compact.locator("[data-action=fold]")).to_be_focused()
  in_order(screen, expect, NAMES)
  expect(screen.locator("#side .tile")).to_have_count(9)
  expect(screen.locator("#side [aria-current]")).to_contain_text("#9131")
  screen.locator("#side [data-action=show]").first.click()
  expect(screen.locator(".shot #title")).to_contain_text("#9101")


def test_arrange_drags_a_card_across_the_two_columns_and_the_computer_keeps_its_own_layout(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  screen.locator("[data-action=arrange]").click()
  in_columns(page, 2)
  handle = card(screen, "events").locator("[data-card-control=handle]")
  drag(page, handle, card(screen, "now"))
  expect(card(screen, "events")).to_have_attribute("data-dragging", "")
  expect(card(screen, "now")).to_have_attribute("data-drop", "before")
  page.mouse.up()
  in_order(screen, expect, ["events", "now", "steps", "forecast", "pace"])
  expect(screen.locator("[data-drop], [data-dragging]")).to_have_count(0)
  expect(card(screen, "events").locator("[data-card-control=handle]")).to_be_focused()
  drag(page, card(screen, "events").locator("[data-card-control=handle]"), card(screen, "pace"), above=False)
  expect(card(screen, "pace")).to_have_attribute("data-drop", "after")
  page.mouse.up()
  in_order(screen, expect, NAMES)
  card(screen, "steps").locator("[data-card-control=up]").click()  # the buttons stay
  order = ["steps", "now", "forecast", "pace", "events"]
  in_order(screen, expect, order)
  screen.locator("[data-action=done]").click()
  kept = page.evaluate("() => ({ ...localStorage })")
  assert json.loads(kept[KEY]) == {"order": order, "collapsed": []} and one.KEY not in kept
  screen.locator(".shot [data-action=next]").click()
  expect(screen.locator("#title")).to_contain_text("#9141")
  in_order(screen, expect, order)


def test_an_address_puts_its_journey_on_the_main_shot_and_goes_once_another_takes_it(journeys):
  opened, expect = journeys
  page = events.live(opened, width=1440, height=900)
  screen = screen_of(page)
  page.evaluate("(hash) => { location.hash = hash; }", one.address(9101))
  expect(screen.locator(".shot #title")).to_contain_text("#9101")
  expect(screen.locator("#side .tile")).to_have_count(4)
  expect(page.locator("#app-title")).to_have_text("Journeys")
  page.reload()
  expect(screen.locator(".shot #title")).to_contain_text("#9101")
  expect(card(screen, "steps").locator("li")).to_have_count(9)
  page.wait_for_function("() => document.querySelector('nereus-journeys')?.caught")
  events.red(page)
  events.go(page, 6)
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(screen.locator(".shot .report")).to_have_text("Went red · just now")
  expect(screen.locator(".nk-snack")).to_have_text("Main shot: #9111, it went red")
  assert page.url.endswith("#/board/journeys")
  expect(card(screen, "steps").locator("li")).to_have_count(8)
  events.go(page, 27)
  expect(screen.locator("#title")).to_contain_text("#9131")


def test_the_menu_keeps_its_last_place_when_the_journey_of_the_address_goes_with_its_button(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  page.evaluate("() => { location.hash = '#/board/journeys/9101'; }")
  expect(screen.locator("#title")).to_contain_text("#9101")
  screen.locator(".shot [data-action=pick]").click()
  placed(page, UNDER)
  # The list has it no more, and its own route is still to answer: the way back stands before the position, and the menu follows.
  page.stand.answer, page.stand.closed = listed.NINE[1:], [listed.NINE[0]]
  listed.refresh(page)
  expect(screen.locator("#body [data-action=back]")).to_be_visible()
  placed(page, UNDER)
  last = screen.locator("#picker").bounding_box()
  page.stand.closed = []
  listed.refresh(page)
  expect(screen.locator("#body .nk-empty-title")).to_have_text("This journey was not found")
  expect(screen.locator("#body [data-action=pick]")).to_have_count(0)
  placed(page, f"at('#picker').left === {last['x']} && at('#picker').top === {last['y']}")


def test_an_address_of_no_journey_of_the_list_stands_beside_it_with_the_way_back(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  closed = json.loads(json.dumps(listed.NINE[0]))
  closed["metadata"]["name"], closed["status"] = "example-api-2d2582a082-9001", {**closed["status"], "number": 9001, "title": "A closed one", "state": "closed", "progress": {"done": 9, "total": 9}}
  page.stand.closed = [closed]
  page.evaluate("() => { location.hash = '#/board/journeys/9001'; }")
  expect(screen.locator(".shot #title")).to_contain_text("A closed one")
  expect(screen.locator(".tools p")).to_have_text("Closed")
  expect(card(screen, "steps").locator("li")).to_have_count(9)
  expect(screen.locator("#side .tile")).to_have_count(5)
  screen.get_by_role("button", name="All journeys").first.click()
  expect(screen.locator("#title")).to_contain_text("#9131")
  expect(card(screen, "steps").locator("li")).to_have_count(7)
  page.evaluate("() => { location.hash = '#/board/journeys/1'; }")
  expect(screen.locator("#body .nk-empty-title")).to_have_text("This journey was not found")
  expect(screen.locator("#board")).to_be_hidden()
  expect(screen.locator("#side .tile")).to_have_count(5)
  screen.locator("#side [data-action=show]").first.click()
  expect(screen.locator(".shot #title")).to_contain_text("#9101")


def test_a_window_made_narrow_is_the_phone_s_screen_and_wide_again_the_computer_s(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  screen.locator(".shot [data-action=pick]").click()
  page.set_viewport_size({"width": 839, "height": 900})
  expect(screen.locator("#picker")).to_be_hidden()
  expect(screen.locator("#aside")).to_be_hidden()
  expect(screen.locator("#board")).to_be_hidden()
  expect(screen.locator("#body .row")).to_have_count(4)
  screen.locator(".shot [data-action=open]").click()
  expect(screen.locator("#column [aria-expanded=true]")).to_have_count(1)
  page.set_viewport_size({"width": 840, "height": 900})
  expect(screen.locator(".shot #title")).to_contain_text("#9131")
  expect(screen.locator("#column [aria-expanded=true]")).to_have_count(5)
  expect(screen.locator("#side .tile")).to_have_count(4)


def test_a_press_of_the_mouse_is_not_lost_to_a_read_that_ends_under_it(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  tile = screen.locator("#side [data-action=show]").nth(1)
  box = tile.bounding_box()
  page.mouse.move(box["x"] + 60, box["y"] + 60)
  page.mouse.down()
  page.stand.answer = [{**each, "status": {**each["status"], "owner": "galatea", "title": each["status"]["title"] + " again"}} for each in listed.NINE]
  listed.refresh(page)
  page.wait_for_timeout(500)
  expect(screen.locator("#title")).not_to_contain_text("again")
  page.mouse.up()
  expect(screen.locator("#title")).to_contain_text("#9141")
  expect(screen.locator("#title")).to_contain_text("again")


def test_what_cannot_be_shown_takes_the_whole_width_and_the_first_load_has_the_screen_s_shape(journeys):
  opened, expect = journeys
  page = opened(1440, 900, held=True)
  screen = screen_of(page)
  expect(screen.locator("#side .nk-skeleton").first).to_be_visible()
  expect(screen.locator("#body .nk-skeleton").first).to_be_visible()
  page.stand.answer = listed.DENIED
  page.stand.free.set()
  expect(screen.locator(".nk-empty-title")).to_have_text("You may not read the journeys")
  expect(screen.locator("#aside")).to_be_hidden()
  expect(screen.locator("#board")).to_be_hidden()


def test_a_failed_read_keeps_the_journeys_and_says_when_they_were_read(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  page.stand.answer = page.stand.steps = listed.AWAY
  listed.refresh(page)
  expect(screen.locator("#body .nk-notice")).to_contain_text("last read 14:20")
  expect(card(screen, "steps").locator("li")).to_have_count(7)
  expect(screen.locator("#side .tile")).to_have_count(4)


def test_the_menu_stays_under_its_button_when_the_window_or_what_is_over_it_changes(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect, 1100)
  screen.evaluate("(screen) => clearInterval(screen.timer)")  # its clock would place the menu again
  screen.locator(".shot .pos").click()
  placed(page, UNDER)
  for width in (990, 1300, 860):
    page.set_viewport_size({"width": width, "height": 900})
    placed(page, f"innerWidth === {width} && {UNDER}", timeout=2000)  # before the screen's own next drawing
  page.stand.answer = page.stand.steps = listed.AWAY
  listed.refresh(page)
  expect(screen.locator("#body .nk-notice")).to_be_visible()
  placed(page, UNDER, timeout=2000)


def test_escape_leaves_the_focus_on_what_can_be_done_when_the_address_s_journey_went_away(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  page.evaluate("(hash) => { location.hash = hash; }", one.address(9101))
  expect(screen.locator("#title")).to_contain_text("#9101")
  expect(card(screen, "steps").locator("li")).to_have_count(9)
  screen.locator(".shot .pos").click()
  page.stand.answer = listed.NINE[1:]
  listed.refresh(page)
  expect(screen.locator("#body .nk-empty-title")).to_have_text("This journey was not found")
  page.keyboard.press("Escape")
  expect(screen.locator("#picker")).to_be_hidden()
  expect(screen.locator("#body [data-action=back]")).to_be_focused()


def test_nothing_changes_under_a_card_that_is_dragged_and_a_red_takes_the_main_shot_once_it_lands(journeys):
  opened, expect = journeys
  page = events.live(opened, width=1440, height=900)
  screen = screen_of(page)
  expect(card(screen, "steps").locator("li")).to_have_count(7)
  screen.locator("[data-action=arrange]").click()
  drag(page, card(screen, "events").locator("[data-card-control=handle]"), card(screen, "now"))
  screen.evaluate("(screen) => screen.letGo()")  # the mouse's own hold is over, as after PRESS_MS
  events.red(page)
  events.go(page, 6)
  page.wait_for_function("() => { const screen = document.querySelector('nereus-journeys'); return screen.waiting && screen.due; }")
  expect(screen.locator("#title")).to_contain_text("#9131")
  expect(screen.locator(".nk-snack")).to_have_count(0)
  expect(card(screen, "events")).to_have_attribute("data-dragging", "")
  page.mouse.up()
  expect(screen.locator("#title")).to_contain_text("#9111")
  expect(screen.locator(".nk-snack")).to_have_text("Main shot: #9111, it went red")
  in_order(screen, expect, ["events", "now", "steps", "forecast", "pace"])


def test_on_a_phone_a_read_does_not_take_the_card_that_is_dragged(journeys):
  opened, expect = journeys
  page = opened()
  screen = one.opened_on(page, expect)
  screen.locator("[data-action=arrange]").click()
  drag(page, card(screen, "events").locator("[data-card-control=handle]"), card(screen, "now"))
  one.news(page)
  listed.refresh(page)
  page.wait_for_function("() => { const screen = document.querySelector('nereus-journeys'); return !screen.reading && screen.list.some((each) => each.last?.line === 'Another title'); }")
  expect(card(screen, "events")).to_have_attribute("data-dragging", "")
  page.mouse.up()
  in_order(screen, expect, ["events", "now", "steps", "forecast", "pace"])


def test_a_refusal_takes_the_journeys_away_even_under_a_card_that_is_dragged(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  screen.locator("[data-action=arrange]").click()
  drag(page, card(screen, "events").locator("[data-card-control=handle]"), card(screen, "now"))
  page.stand.answer = page.stand.steps = listed.DENIED
  listed.refresh(page)
  expect(screen.locator(".nk-empty-title")).to_have_text("You may not read the journeys")
  expect(screen.locator("#board")).to_be_hidden()
  page.mouse.up()


@pytest.mark.parametrize("width", [390, 1440])
def test_folded_and_then_a_closed_journey_s_address_shows_one_strip(journeys, width):
  opened, expect = journeys
  page = opened(width, 900)
  screen = screen_of(page)
  screen.locator(".shot [data-action=fold]").click()
  expect(screen.locator("#compact")).to_be_visible()
  closed = json.loads(json.dumps(listed.NINE[0]))
  closed["metadata"]["name"], closed["status"] = "example-api-2d2582a082-9001", {**closed["status"], "number": 9001, "title": "A closed one", "state": "closed", "progress": {"done": 9, "total": 9}}
  page.stand.closed = [closed]
  page.evaluate("() => { location.hash = '#/board/journeys/9001'; }")
  expect(screen.locator("#title")).to_contain_text("A closed one")
  expect(screen.locator("#compact")).to_be_hidden()
  screen.locator("#body [data-action=back]").click()
  expect(screen.locator("#compact")).to_be_visible()  # the list is still folded


def test_a_screen_out_of_the_page_draws_nothing_when_the_window_changes(journeys):
  opened, expect = journeys
  page, _ = shown(opened, expect)
  page.wait_for_function("() => !document.querySelector('nereus-journeys').reading")
  # A read on its way when the screen leaves ends in a render() of its own, so the stand holds one until after the change,
  # and only what is drawn while a change event is told counts.
  page.stand.free.clear()
  page.evaluate("""() => {
    const screen = document.querySelector('nereus-journeys');
    screen.refresh().then(() => { window.ended = true; });
    screen.remove();
    window.drawn = 0;
    screen.render = () => { if (window.event?.type === 'change') window.drawn += 1; };
    matchMedia('(min-width: 840px)').addEventListener('change', () => { window.changed = true; });
  }""")
  page.set_viewport_size({"width": 800, "height": 900})
  page.wait_for_function("() => window.changed")
  page.stand.free.set()
  page.wait_for_function("() => window.ended")
  page.wait_for_function("() => window.drawn === 0", timeout=2000)  # the count only grows, so one draw fails here


def test_the_main_shot_hatches_the_step_in_progress_and_names_the_pull_request_that_went_red(journeys):
  opened, expect = journeys
  page, screen = shown(opened, expect)
  marks = screen.locator(".shot .marks i")
  expect(screen.locator(".shot .marks i.on")).to_have_count(5)
  expect(marks.nth(5)).to_have_class("cur")
  expect(marks.nth(6)).not_to_have_class("cur")
  expect(screen.locator("#side .marks i.cur")).to_have_count(0)  # the tiles' steps are not read
  steps = listed.steps_of(listed.NINE[2])
  steps[3]["queue"] = [{"number": 9204, "state": "red", "at": "2026-12-25T13:55:00Z"}]
  page.stand.steps = (200, {"items": steps})
  screen.locator(".shot [data-action=next]").click()
  expect(screen.locator("#title")).to_contain_text("#9141")
  expect(screen.locator(".shot .report")).to_have_text("#9145 went red on pull request #9204 · 25 min ago")
  expect(marks.nth(3)).to_have_class("cur")


# What does not fit: a pane that scrolls sideways, a control past its strip, over the next or under 44 px, a word cut with no
# title to say it whole, two pieces of a pane one over the other.
FITS = """(screen) => {
  const root = screen.shadowRoot, out = [], at = (node) => node.getBoundingClientRect(), seen = (nodes) => [...nodes].filter((node) => node.getClientRects().length), named = (node) => (node.dataset.action ?? node.dataset.card ?? node.className) + ' ' + node.textContent.trim().slice(0, 30);
  for (const id of ['scroll', 'aside', 'picker-rows']) { const pane = root.getElementById(id); if (pane.scrollWidth > pane.clientWidth) out.push(id + ' scrolls sideways'); }
  for (const strip of seen(root.querySelectorAll('.strip'))) {
    const parts = seen(strip.querySelectorAll('button, .here')).sort((one, other) => at(one).left - at(other).left);
    for (const [n, part] of parts.entries()) {
      if (at(part).left < at(strip).left - .5 || at(part).right > at(strip).right + .5) out.push('past the strip: ' + named(part));
      if (parts[n + 1] && at(part).right > at(parts[n + 1]).left + .5) out.push('over the next: ' + named(part));
      if (Math.abs(at(part).top + at(part).height / 2 - at(parts[0]).top - at(parts[0]).height / 2) > 1) out.push('off the line: ' + named(part));
    }
  }
  for (const button of seen(root.querySelectorAll('button'))) {
    if (at(button).height < (button.matches('.nk-card-handle') ? 28 : 44)) out.push('low: ' + named(button));
    if (button.scrollWidth > button.clientWidth) out.push('cut: ' + named(button));
  }
  for (const node of seen(root.querySelectorAll('.nk-tile-label, .nk-tile-value, .nk-state-chip, .nk-button, .quiet, .nk-card-name, .told, .soon, .tname, .tools > p, .line, .report p'))) if (node.scrollWidth > node.clientWidth && !node.closest('[title]')) out.push('cut: ' + named(node));
  for (const pane of ['#body > *', '#column > *', '#side > *']) {
    const parts = seen(root.querySelectorAll(pane));
    for (const one of parts) for (const other of parts) if (one !== other && at(one).left < at(other).right - .5 && at(other).left < at(one).right - .5 && at(one).top < at(other).bottom - .5 && at(other).top < at(one).bottom - .5) out.push(named(one) + ' is over ' + named(other));
  }
  const main = root.getElementById('scroll'), aside = root.getElementById('aside');
  if (at(main).right > at(aside).left + .5 || at(aside).right > innerWidth + .5) out.push('the panes overlap');
  if (at(root.querySelector('.here') ?? main).width && root.querySelector('#compact:not([hidden]) .name')?.clientWidth < 60) out.push('no room for the name');
  return out;
}"""


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("width", [840, 900, 1024, 1100, 1239, 1240, 1440])
@pytest.mark.parametrize("menu", ["open", "closed"])
def test_nothing_overflows_overlaps_or_is_cut_from_840_pixels(journeys, width, menu, locale):
  opened, expect = journeys
  long = json.loads(json.dumps([*listed.NINE, *listed.NINE[5:]]))
  for place, each in enumerate(long, 1):
    each["metadata"]["name"] = f"example-api-2d2582a082-{9100 + place}"
    each["status"] |= {"number": 9100 + place, "title": listed.LONG, "progress": {"done": 14, "total": 38}}
  page, screen = shown(opened, expect, width, locale=locale, answer=long, title=listed.LONG)
  def fits(where, what=FITS):
    for _ in range(30):
      found = screen.evaluate(what)
      if not found:
        break
      page.wait_for_timeout(100)
    assert not found, where
    baseline.assert_no_overflow(page)

  if (menu == "open") != (width >= 1000):  # the portal's own choice on a first visit (nav.js)
    page.locator("#menu-pin").click()
  expect(page.locator("html")).to_have_attribute("data-menu", "pinned" if menu == "open" else "away")
  room = width - (244 if menu == "open" else 0)
  page.wait_for_function("(room) => document.querySelector('nereus-journeys').clientWidth === room", arg=room)
  if room < 748:
    # No room for two panes, as in the kit's Split: the phone's screen.
    expect(screen.locator("#aside")).to_be_hidden()
    expect(screen.locator("#body .row").first).to_be_visible()
    fits("the phone's screen", listed.CONTROLS)
    return

  in_columns(page, 2 if room >= 996 else 1)
  fits("the main shot")
  screen.locator(".shot [data-action=previous]").click()
  screen.locator(".shot [data-action=previous]").click()
  screen.locator(".shot [data-action=pin]").click()
  expect(screen.locator(".shot .pos b")).to_have_text("13")
  page.stand.answer = page.stand.steps = listed.AWAY
  listed.refresh(page)
  expect(screen.locator("#body .nk-notice").first).to_be_visible()
  fits("pinned, two digits, a failed read")
  screen.locator("#scroll").evaluate("(node) => { node.scrollTop = 600; }")
  expect(screen.locator("#compact")).to_be_visible()
  fits("the compact header")
  screen.locator("#compact [data-action=pick]").click()
  expect(screen.locator("#picker")).to_be_visible()
  fits("the menu")
  page.keyboard.press("Escape")
  screen.locator("#compact [data-action=fold]").click()
  screen.locator("[data-action=arrange]").click()
  expect(screen.locator("#side .tile")).to_have_count(13)
  fits("folded, arranging")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_screen_matches_its_baseline(journeys, scheme):
  opened, expect = journeys
  page, _ = shown(opened, expect, scheme=scheme)
  baseline.matches(page, f"journeys-desk-1440x900-{scheme}")
