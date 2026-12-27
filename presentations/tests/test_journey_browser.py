"""One journey's screen on a phone (#4431, spec 0020): the reference board Reef's real screen inside the real portal, on the
stand-in of test_journeys_browser.py. It opens at an address of its own and the way back returns to the list; its five cards
fold and reorder by the kit's card.js, and the layout is the same on another journey and after a reload; what could not be read
is said; nothing passes the screen's edge at four widths in both languages. Skips when there is no browser."""
import copy
import importlib.machinery
import importlib.util
import pathlib

import pytest

HERE = pathlib.Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader("journeys_list_browser", str(HERE / "test_journeys_browser.py"))
listed = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(listed)
journeys, baseline = listed.journeys, listed.baseline
NINE, AWAY, DENIED = listed.NINE, listed.AWAY, listed.DENIED
KEY = "nereus.cards.journey.phone"
NAMES = ["now", "steps", "forecast", "pace", "events"]


def address(number):
  return f"#/board/journeys/example-api-2d2582a082-{number}"


def in_order(screen, expect, names):
  """The cards, from the top; read again until they are there."""
  cards = screen.locator("#column [data-card]")
  expect(cards).to_have_count(len(names))
  for at, name in enumerate(names):
    expect(cards.nth(at)).to_have_attribute("data-card", name)


def card(screen, name):
  return screen.locator(f'#column [data-card="{name}"]')


def toggle(screen, name):
  return card(screen, name).locator("[data-card-control=toggle]")


def opened_on(page, expect, title="Rate limits"):
  """Opens the journey on the main shot by its title."""
  screen = listed.screen_of(page)
  screen.locator(".shot [data-action=open]").click()
  expect(screen.locator(".hero #title")).to_contain_text(title)
  expect(card(screen, "events")).to_be_visible()
  return screen


def test_the_title_opens_the_journey_at_its_own_address_and_the_way_back_returns_to_the_list(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  assert page.url.endswith(address(9131))
  expect(page.locator("#app-title")).to_have_text("#9131")
  expect(page.locator("#app-back")).to_be_hidden()  # the way back is the one on the screen, which says where it goes
  expect(screen.locator(".tools p")).to_have_text("Waits for you: 2 steps left")
  back = screen.locator("#body").get_by_role("button", name="All journeys")
  expect(back).to_be_focused()
  back.click()
  expect(screen.locator(".shot #title")).to_contain_text("#9131")
  assert page.url.endswith("#/board/journeys")
  expect(screen.locator(".shot [data-action=open]")).to_be_focused()
  expect(screen.locator("#board")).to_be_hidden()
  screen.locator(".shot [data-action=open]").click()
  expect(back).to_be_visible()
  page.go_back()
  expect(screen.locator(".shot")).to_be_visible()
  assert {path for path in page.stand.asked if path.startswith("/v1/board")} == {"/v1/board/journeys", "/v1/board/items?journey=example-api-2d2582a082-9131"}


def test_only_now_starts_open_and_each_card_says_in_one_line_what_it_holds(journeys):
  opened, expect = journeys
  screen = opened_on(opened(), expect)
  expect(screen.locator("#column [aria-expanded=true]")).to_have_count(1)
  in_order(screen, expect, NAMES)
  expect(card(screen, "now")).to_contain_text("doto step-9137 asks: Should a call over the limit wait or fail at once?")
  expect(card(screen, "now").locator("a.what")).to_have_attribute("href", "https://git.example.com/example/api/issues/9137")
  said = {"steps": "5 of 7 closed · next: #9138", "forecast": "50% by Wed · 85% by Fri next week", "pace": "0 agents · 1 open PR · 0 red · 2 a day", "events": "last event 14 min ago"}
  for name, words in said.items():
    expect(card(screen, name).locator(".nk-card-summary")).to_have_text(words)
  toggle(screen, "steps").click()
  expect(card(screen, "steps").locator("li")).to_have_count(7)
  expect(card(screen, "steps").locator("li .end")).to_have_text(["closed"] * 5 + ["in progress", "to do"])
  toggle(screen, "forecast").click()
  expect(card(screen, "forecast").get_by_role("img", name="50% by Wed · 85% by Fri next week")).to_be_visible()
  toggle(screen, "events").click()
  expect(card(screen, "events").locator(".event")).to_have_count(6)


def test_the_layout_is_kept_on_another_journey_and_after_a_reload(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  toggle(screen, "steps").click()
  toggle(screen, "now").click()
  screen.locator("[data-action=arrange]").click()
  expect(screen.locator("[data-action=done]")).to_be_focused()
  card(screen, "pace").locator("[data-card-control=up]").click()
  card(screen, "pace").locator("[data-card-control=up]").click()
  in_order(screen, expect, ["now", "pace", "steps", "forecast", "events"])
  screen.locator("[data-action=done]").click()
  expect(screen.locator("[data-action=arrange]")).to_be_focused()

  def kept():
    in_order(screen, expect, ["now", "pace", "steps", "forecast", "events"])
    expect(toggle(screen, "now")).to_have_attribute("aria-expanded", "false")
    expect(toggle(screen, "steps")).to_have_attribute("aria-expanded", "true")

  kept()
  screen.locator("#body [data-action=next]").click()
  expect(screen.locator("#title")).to_contain_text("#9141")
  assert page.url.endswith(address(9141))
  expect(card(screen, "steps").locator("li")).to_have_count(6)
  kept()
  page.reload()
  expect(screen.locator("#title")).to_contain_text("#9141")
  expect(card(screen, "steps").locator("li")).to_have_count(6)
  kept()
  screen.locator("[data-action=arrange]").click()
  screen.locator("[data-action=reset]").click()
  in_order(screen, expect, NAMES)
  page.wait_for_function("(key) => localStorage.getItem(key) === null", arg=KEY)
  screen.locator("[data-action=done]").click()
  expect(toggle(screen, "now")).to_have_attribute("aria-expanded", "true")
  page.go_back()
  expect(screen.locator(".shot")).to_be_visible()


PACE_FIRST = ["pace", "now", "steps", "forecast", "events"]


@pytest.mark.parametrize(("kept", "order", "unfolded"), [
  ("{", NAMES, ["now"]), ("5", NAMES, ["now"]), ('{"order": {"a": 1}}', NAMES, ["now"]),
  ('{"order": ["gone", "pace"], "collapsed": "x"}', PACE_FIRST, ["now"]),
  ('{"order": ["pace", "pace"], "collapsed": ["now", "gone"]}', PACE_FIRST, ["steps", "forecast", "pace", "events"]),
])
def test_a_kept_layout_that_no_longer_fits_keeps_only_what_does(journeys, kept, order, unfolded):
  opened, expect = journeys
  page = opened()
  page.evaluate("([key, value]) => localStorage.setItem(key, value)", [KEY, kept])
  screen = opened_on(page, expect)
  in_order(screen, expect, order)
  for name in NAMES:
    expect(toggle(screen, name)).to_have_attribute("aria-expanded", str(name in unfolded).lower())


def test_a_folded_card_has_a_dot_for_news_until_it_is_opened(journeys):
  opened, expect = journeys
  page = opened(answer=copy.deepcopy(NINE))
  screen = opened_on(page, expect)
  expect(card(screen, "steps").locator(".nk-card-summary")).to_contain_text("5 of 7")
  listed.refresh(page)
  expect(screen.locator(".nk-card-new")).to_have_count(0)
  page.stand.answer[1]["status"]["progress"]["done"] = 6
  listed.refresh(page)
  dot = card(screen, "steps").locator(".nk-card-new")
  expect(dot).to_have_count(1)
  expect(card(screen, "now").locator(".nk-card-new")).to_have_count(0)  # it is open: it shows its news
  toggle(screen, "steps").click()
  expect(dot).to_have_count(0)
  toggle(screen, "steps").click()
  expect(dot).to_have_count(0)


def test_a_swipe_and_the_picker_go_to_another_journey_and_back_is_still_the_list(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  listed.finger(page)(screen.locator(".hero"), -140, 5)
  expect(screen.locator("#title")).to_contain_text("#9141")
  screen.locator("#body .pos").click()
  page.wait_for_function("() => history.state && history.state.nereusLayer === true")
  screen.locator("#picker .prow", has_text="#9161").click()
  expect(screen.locator("#title")).to_contain_text("#9161")
  expect(screen.locator("#picker")).to_be_hidden()
  assert page.url.endswith(address(9161))
  screen.locator("#body [data-action=back]").click()
  expect(screen.locator(".shot #title")).to_contain_text("#9161")


def test_a_link_opens_a_journey_by_its_number_a_closed_one_too_and_says_when_there_is_none(journeys):
  opened, expect = journeys
  page = opened()
  screen = listed.screen_of(page)
  expect(screen.locator(".shot")).to_be_visible()
  closed = copy.deepcopy(NINE[0])
  closed["metadata"]["name"], closed["status"]["number"], closed["status"]["state"] = "example-api-2d2582a082-9001", 9001, "closed"
  del closed["state"], closed["forecast"]
  page.stand.closed = [closed]
  page.evaluate("() => { location.hash = '#/board/journeys/9001'; }")
  expect(screen.locator("#title")).to_contain_text("#9001")
  expect(screen.locator(".tools p")).to_have_text("Closed")
  expect(screen.locator("#body [data-action=next]")).to_have_count(0)
  page.evaluate("() => { location.hash = '#/board/journeys/1'; }")
  expect(screen.locator(".nk-empty h2")).to_have_text("This journey was not found")
  screen.get_by_role("button", name="All journeys").click()
  expect(screen.locator(".shot")).to_be_visible()


def test_the_steps_that_cannot_be_read_are_said_and_the_journey_stays(journeys):
  opened, expect = journeys
  page = opened()
  page.stand.steps = AWAY
  screen = opened_on(page, expect)
  expect(screen.locator(".nk-notice")).to_contain_text("The steps could not be read")
  expect(card(screen, "now").locator(".empty")).to_have_text("The steps could not be read")
  page.stand.steps = None
  screen.get_by_role("button", name="Try again").click()
  expect(screen.locator(".nk-notice")).to_have_count(0)
  expect(card(screen, "now")).to_contain_text("Should a call over the limit")
  page.stand.answer = AWAY
  listed.refresh(page)
  expect(screen.locator(".nk-notice")).to_contain_text("Could not update · last read 14:20")
  expect(card(screen, "now")).to_contain_text("Should a call over the limit")
  page.stand.answer, page.stand.steps = NINE, DENIED
  listed.refresh(page)
  expect(card(screen, "now").locator(".empty")).to_have_text("You may not read the steps")
  expect(screen.locator(".nk-notice")).to_have_count(0)
  page.stand.answer = DENIED
  listed.refresh(page)
  expect(screen.locator(".nk-empty h2")).to_have_text("You may not read the journeys")
  expect(screen).not_to_contain_text("9131")


def test_steps_that_come_late_leave_the_journey_on_the_screen_and_another_s_are_never_drawn(journeys):
  opened, expect = journeys
  page = opened()
  page.stand.steps_free.clear()
  screen = opened_on(page, expect)
  expect(card(screen, "now").locator(".nk-skeleton").first).to_be_visible()
  screen.locator("#body [data-action=next]").click()
  expect(screen.locator("#title")).to_contain_text("#9141")
  page.stand.steps_free.set()
  expect(card(screen, "now").locator("a.what")).to_contain_text("#9145")


def news(page, title="Another title"):
  """The next answer of the journey opened, with another title: every read of it draws the cards again."""
  answer = copy.deepcopy(NINE)
  answer[1]["status"]["next"]["title"] = title
  answer[1]["activity"]["last"]["line"] = title
  page.stand.answer = answer


def test_a_redraw_leaves_the_page_where_the_person_scrolled_it(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  for name in NAMES[1:]:
    toggle(screen, name).click()
  expect(toggle(screen, "events")).to_be_focused()
  scroll = screen.locator("#scroll")
  scroll.evaluate("(node) => { node.scrollTop = 100; }")
  news(page)
  listed.refresh(page)
  expect(card(screen, "now")).to_contain_text("Another title")
  expect(toggle(screen, "events")).to_be_focused()
  expect(scroll).to_have_js_property("scrollTop", 100)


def test_a_late_answer_of_another_journey_never_takes_the_steps_of_the_one_shown(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  expect(card(screen, "now").locator("a.what")).to_contain_text("#9137")
  page.stand.slow = "9141"
  page.stand.steps_free.clear()
  screen.locator("#body [data-action=next]").click()
  expect(card(screen, "now").locator(".nk-skeleton").first).to_be_visible()
  screen.locator("#body [data-action=previous]").click()
  expect(card(screen, "now").locator("a.what")).to_contain_text("#9137")
  with page.expect_response(lambda response: response.url.endswith("9141")):
    page.stand.steps_free.set()
  page.wait_for_timeout(300)
  expect(card(screen, "now").locator(".nk-skeleton")).to_have_count(0)
  expect(card(screen, "now").locator("a.what")).to_contain_text("#9137")


def test_a_journey_opened_again_reads_its_steps_and_shows_none_older_than_the_list(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  expect(card(screen, "now").locator("a.what")).to_contain_text("#9137")
  page.evaluate(listed.LIVE, "off")
  screen.locator("#body [data-action=back]").click()
  answer = copy.deepcopy(NINE)
  answer[1]["status"]["progress"]["done"] = 6
  page.stand.answer = answer
  listed.later(page, 1800)
  listed.refresh(page)
  expect(screen.locator(".shot .progress .figure")).to_have_text("6/7")
  page.stand.steps_free.clear()
  screen.locator(".shot [data-action=open]").click()
  expect(card(screen, "steps").locator(".nk-card-summary")).to_contain_text("6 of 7")
  expect(card(screen, "now").locator(".nk-skeleton").first).to_be_visible()
  page.stand.steps_free.set()
  expect(card(screen, "now").locator("a.what")).to_contain_text("#9138")


@pytest.mark.parametrize("folded", [False, True])
def test_a_redraw_keeps_the_focus_on_the_link_of_its_own_card(journeys, folded):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  toggle(screen, "steps").click()
  if folded:
    toggle(screen, "now").click()
  link = card(screen, "steps").locator("a", has_text="#9137")
  link.focus()
  news(page)
  listed.refresh(page)
  expect(card(screen, "steps")).to_contain_text("Another title")
  expect(link).to_be_focused()


def test_a_card_dragged_by_a_finger_leaves_the_screen_drawing(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  screen.locator("[data-action=arrange]").click()
  listed.finger(page)(card(screen, "now").locator("[data-card-control=handle]"), 0, 65)
  in_order(screen, expect, ["steps", "now", "forecast", "pace", "events"])
  page.wait_for_timeout(600)
  page.stand.answer = AWAY
  listed.refresh(page)
  expect(screen.locator(".nk-notice")).to_be_visible()


def test_a_journey_deleted_while_it_is_open_is_not_found(journeys):
  opened, expect = journeys
  page = opened()
  screen = opened_on(page, expect)
  toggle(screen, "steps").focus()
  page.stand.answer = NINE[:1] + NINE[2:]
  listed.refresh(page)
  listed.refresh(page)
  expect(screen.locator(".nk-empty h2")).to_have_text("This journey was not found")
  expect(screen.locator("#board")).to_be_hidden()
  expect(screen.get_by_role("button", name="All journeys")).to_be_focused()


def test_the_shell_is_told_the_older_of_the_two_readings(journeys):
  opened, expect = journeys
  page = opened()
  opened_on(page, expect)
  updated = page.locator("#shell-updated")
  expect(updated).to_contain_text("02:20")
  page.stand.steps = AWAY
  listed.later(page, 600)
  listed.refresh(page)
  expect(listed.screen_of(page).locator(".nk-notice")).to_contain_text("last read 14:20")
  expect(updated).to_contain_text("02:20")
  page.stand.steps = None
  listed.refresh(page)
  expect(updated).to_contain_text("02:30")


def test_the_strip_comes_back_with_the_way_back_once_the_title_scrolls_away(journeys):
  opened, expect = journeys
  screen = opened_on(opened(), expect)
  toggle(screen, "steps").click()
  toggle(screen, "events").click()
  screen.locator("#scroll").evaluate("(node) => { node.scrollTop = 300; }")
  compact = screen.locator("#compact")
  expect(compact).to_be_visible()
  compact.get_by_role("button", name="All journeys").click()
  expect(screen.locator(".shot")).to_be_visible()


CUT = """(screen) => [...screen.shadowRoot.querySelectorAll('.nk-card-name, .all, .arrange, .tools > *, .nk-state-chip, .end, .when, .board .nk-tile-label, .board .nk-tile-value')]
  .filter((node) => node.getClientRects().length && node.scrollWidth > node.clientWidth && getComputedStyle(node).display !== 'inline').map((node) => 'cut: ' + node.textContent)
  .concat([...screen.shadowRoot.querySelectorAll('button, .board a')].filter((node) => node.getClientRects().length && node.getBoundingClientRect().height < 44).map((node) => 'low: ' + (node.textContent || node.getAttribute('aria-label'))))
  .concat([...screen.shadowRoot.querySelectorAll('.dist text')].filter((node) => { const box = node.getBoundingClientRect(), card = node.closest('.nk-card').getBoundingClientRect(); return box.width && (box.left < card.left || box.right > card.right); }).map((node) => 'out of the chart: ' + node.textContent))"""


@pytest.mark.parametrize("locale", ["en-US", "pt-BR"])
@pytest.mark.parametrize("width", [340, 360, 390, 412])
def test_nothing_passes_the_screen_s_edge_and_all_folded_fits_600_pixels(journeys, width, locale):
  opened, expect = journeys
  answer = copy.deepcopy(NINE)
  answer[1]["status"]["title"] = listed.LONG
  page = opened(width, locale=locale, answer=answer)
  screen = opened_on(page, expect, "The portal, the CLI")

  def fits(where):
    found = [*screen.evaluate(listed.CONTROLS), *screen.evaluate(CUT)]
    assert not found, where
    baseline.assert_no_overflow(page)

  fits("only Now open")
  toggle(screen, "now").click()
  expect(screen.locator("#column [aria-expanded=true]")).to_have_count(0)
  if width >= 360:
    tall = screen.evaluate("(screen) => screen.shadowRoot.getElementById('scroll').scrollHeight && screen.shadowRoot.getElementById('board').getBoundingClientRect().bottom - screen.shadowRoot.getElementById('body').getBoundingClientRect().top")
    assert tall <= 600, tall
  for name in NAMES:
    toggle(screen, name).click()
  expect(screen.locator("#column [aria-expanded=true]")).to_have_count(5)
  fits("every card open")
  screen.locator("[data-action=arrange]").click()
  expect(screen.locator("[data-action=done]")).to_be_visible()
  fits("arranging")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("state", ["en", "pt", "open", "arranging"])
def test_each_state_matches_its_baseline(journeys, scheme, state):
  opened, expect = journeys
  page = opened(scheme=scheme, locale="pt-BR" if state == "pt" else "en-US", height=1900 if state == "open" else 844)
  screen = opened_on(page, expect)
  expect(card(screen, "now").locator("a.what")).to_be_visible()
  if state == "open":
    for name in NAMES[1:]:
      toggle(screen, name).click()
  if state == "arranging":
    screen.locator("[data-action=arrange]").click()
  page.mouse.move(0, 0)
  baseline.matches(page, f"journey-{state}-390x{1900 if state == 'open' else 844}-{scheme}")
