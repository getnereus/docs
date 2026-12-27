"""Loading in place and the arrival (#2946, the journey #2942), in the real portal (index.html, app.js, split.js, kit.css)
on a stand-in API whose answers are held: one attribute on a frame, data-loading, turns the kit's skeleton on, and removing
it plays the arrival. Environments draws its Split at once, the list's rows, the item's header and its cards, each at its
final size with a shimmer where the words will be, and nothing moves when the data arrives: every box is measured under
the skeleton and after the data. With reduced motion set on the device nothing runs: no shimmer, no growth, no count.
Skips when there is no browser."""
import pathlib
import re

import pytest

HERE = pathlib.Path(__file__).resolve().parent


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


navigation = load("portal_navigation", HERE / "test_portal_navigation_browser.py")
portal_page = navigation.portal_page
FIRST = "checkout-preview"
SIGNALS = f"/v1/environment/environments/{FIRST}/signals"
# The skeleton's own shape (environments.js, placeholder): four Environments, the first on its way with three Workloads,
# its health and its Kubernetes version, and three ready.
API = {
  "/v1/environment/environments": (200, {"items": [
    navigation.environment(FIRST, "Progressing"), navigation.environment("nereus"), navigation.environment("staging"), navigation.environment("docs"),
  ]}),
  # The opened Environment on an instance without the teams and authorization reefs (deployers null): not answered, the
  # Serves card says the read failed (#3516).
  f"/v1/environment/environments/{FIRST}": (200, {"object": navigation.environment(FIRST, "Progressing"), "deployers": None}),
  "/v1/environment/workloads": (200, {"items": [navigation.workload(FIRST, name) for name in ("storefront", "cart", "search-api")]}),
  SIGNALS: (200, {
    "workloads": {},
    "health": {"state": "healthy", "reason": None, "nodes": {"ready": 1, "total": 1}, "pending": 0,
               "cpu": {"requested": 1, "capacity": 4, "ratio": 0.42, "source": "nodes"}, "memory": {"requested": 1, "capacity": 4, "ratio": 0.31, "source": "nodes"}},
    "kubernetes": {"version": "1.35.5", "upgrade": None, "supportedUntil": "2027-02-28"},
  }),
}
# What must not move: the list's pane, its groups and rows, the item's header and each card.
BOXES = "#env-list, #env-rows .nk-group-title:not([hidden]), #env-rows .nk-pane-row, #env-head, #env-one .nk-card:not([hidden])"


class Held:
  """The answers of the Environments' API, held until the test lets them go: the list's two first, then the signals."""

  def __init__(self, page):
    self.waiting = {"list": [], "signals": []}
    self.open = {"list": False, "signals": False}
    page.route(re.compile(r"/v1/environment/"), self.hold)

  def hold(self, route):
    kind = "signals" if "/signals" in route.request.url else "list"
    if self.open[kind]:
      route.continue_()
    else:
      self.waiting[kind].append(route)

  def release(self, kind):
    self.open[kind] = True
    for route in self.waiting[kind]:
      route.continue_()
    self.waiting[kind] = []


def waiting(opened, width, height=900, locale="en-US", reduced=False):
  """The portal opened on the Environments' route at a window's width with every answer held: the skeleton stays."""
  page = opened([], width=width, height=height, scheme="light", locale=locale, api=API)
  if reduced:
    page.emulate_media(reduced_motion="reduce")
  # The portal reads the Environments as it opens, and their destination shows once they answered: the skeleton is what a
  # person sees who opens the portal on the Environments' route, so the answers are held from a fresh load there.
  held = Held(page)
  page.goto(f"{page.stand.url}/#/environments")
  page.reload()
  page.locator("#env-split[data-loading]").wait_for()
  return page, held


def boxes(page):
  return page.evaluate("""selector => [...document.querySelectorAll(selector)].filter((each) => each.getClientRects().length).map((each) => {
    const box = each.getBoundingClientRect();
    return [each.id || each.className, box.x, box.y, box.width, box.height];
  })""", BOXES)


def running(page):
  return page.evaluate("document.getAnimations().length")


def still(page):
  """Waits for the arrival to end in the frames under test (the shell's Live dot pulses on), polling from Python: the
  portal's CSP refuses wait_for_function's string."""
  for _ in range(100):
    if page.evaluate("document.getAnimations().filter((each) => each.effect.target && each.effect.target.closest('#env-split, #pieces')).length") == 0:
      return
    page.wait_for_timeout(50)
  raise AssertionError("the arrival never ended")


def same(before, after):
  assert [each[0] for each in before] == [each[0] for each in after]
  for was, now in zip(before, after):
    for index, part in enumerate(("x", "y", "width", "height"), start=1):
      assert abs(was[index] - now[index]) <= 1, f"{was[0]}: {part} was {was[index]} and is {now[index]}"


@pytest.mark.parametrize("width", [1440, 900])
def test_the_frame_s_boxes_are_at_the_same_place_and_size_before_and_after_the_data(portal_page, width):
  opened, expect = portal_page
  page, held = waiting(opened, width)
  frame = page.locator("#env-split")
  # The skeleton: one attribute on the frame, which says it is busy; its placeholders are out of a screen reader's way
  # and cannot be chosen, and the shell's title names no item yet.
  expect(frame).to_have_attribute("aria-busy", "true")
  for part in ("#env-rows", "#env-chips", "#env-one"):
    expect(page.locator(part)).to_have_attribute("aria-hidden", "true")
    expect(page.locator(part)).to_have_attribute("inert", "")
  expect(page.locator("#env-summary-title")).to_have_text("Loading…")
  expect(page.locator("#app-title")).to_have_text("Environments")
  # The status bar says the mode at once (#2948), with no time of a read yet.
  expect(page.locator("#shell-live-text")).to_have_text("Live")
  expect(page.locator("#shell-updated")).to_be_hidden()
  # Every piece is drawn: four rows in two groups, the item's header with its five facts (#3586), the
  # health's four tiles, the Workloads' table and what it serves (#3291).
  expect(page.locator("#env-rows .nk-pane-row")).to_have_count(4)
  expect(page.locator("#env-head")).to_be_visible()
  expect(page.locator("#env-facts dd")).to_have_count(5)
  expect(page.locator("#env-health-tiles .nk-tile")).to_have_count(4)
  expect(page.locator("#wl-body tr")).to_have_count(3)
  # The words are not shown, a shimmer runs where they will be, and a meter is empty.
  name = page.locator("#env-rows .nk-pane-row-name").first
  assert name.evaluate("e => getComputedStyle(e).color") == "rgba(0, 0, 0, 0)"
  assert name.evaluate("e => getComputedStyle(e).animationName") == "nk-shimmer"
  assert name.evaluate("e => getComputedStyle(e).animationDuration") == "1.3s"
  assert page.locator("#env-health-cpu .nk-meter-fill").evaluate("e => e.getBoundingClientRect().width") == 0
  assert running(page) > 0
  before = boxes(page)
  assert len(before) == 11
  # The list arrives: the frame is no longer loading, its rows are the real ones and can be chosen; the item still waits
  # for its signals, alone.
  held.release("list")
  expect(frame).not_to_have_attribute("data-loading", "")
  expect(frame).not_to_have_attribute("aria-busy", "true")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text([FIRST, "docs", "nereus", "staging"])
  for part in ("#env-rows", "#env-chips", "#env-one"):
    expect(page.locator(part)).not_to_have_attribute("aria-hidden", "true")
    expect(page.locator(part)).not_to_have_attribute("inert", "")
  expect(page.locator("#env-one")).to_have_attribute("data-loading", "")
  expect(page.locator("#env-one")).to_have_attribute("aria-busy", "true")
  expect(page.locator("#env-name")).to_have_text(FIRST)
  expect(page.locator("#app-title")).to_have_text(FIRST)
  same(before, boxes(page))
  # The signals arrive: nothing is loading, the words are shown and the meter is filled.
  held.release("signals")
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#env-health-cpu .nk-tile-value")).to_have_text("42%")
  expect(page.locator("#env-facts dd").nth(2)).to_have_text("1.35.5")
  still(page)
  assert name.evaluate("e => getComputedStyle(e).color") != "rgba(0, 0, 0, 0)"
  assert name.evaluate("e => getComputedStyle(e).animationName") == "none"
  meter = page.locator("#env-health-cpu .nk-meter")
  assert round(100 * page.locator("#env-health-cpu .nk-meter-fill").bounding_box()["width"] / meter.bounding_box()["width"]) == 42
  same(before, boxes(page))


def test_a_phone_draws_the_list_s_rows_at_once_and_the_item_waits_for_its_signals_in_place(portal_page):
  opened, expect = portal_page
  page, held = waiting(opened, 390, height=844, locale="pt-BR")
  expect(page.locator("#env-rows .nk-pane-row")).to_have_count(4)
  expect(page.locator("#env-one")).to_be_hidden()
  before = boxes(page)
  assert len(before) == 7
  held.release("list")
  expect(page.locator("#env-split")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#env-rows .nk-pane-row-name")).to_have_text([FIRST, "docs", "nereus", "staging"])
  same(before, boxes(page))
  # A tap opens the item: it waits for its signals with its header and its cards already there.
  page.locator(f'#env-rows a.nk-pane-row[href="#/environments/{FIRST}"]').click()
  expect(page.locator("#env-one")).to_have_attribute("data-loading", "")
  expect(page.locator("#env-health-tiles .nk-tile")).to_have_count(4)
  # The pane settles first (a short fade and a 6 px rise): the shimmer goes on, so the test waits by the clock.
  page.wait_for_timeout(400)
  waits = boxes(page)
  assert len(waits) == 4
  held.release("signals")
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#env-health-cpu .nk-tile-value")).to_have_text("42%")
  still(page)
  same(waits, boxes(page))


def test_the_30_second_refresh_of_a_list_that_shows_data_never_brings_the_skeleton_back(portal_page):
  opened, expect = portal_page
  page = navigation.home(opened([], width=1440, height=900, api=API, clock=True))
  navigation.environments(page)
  expect(page.locator("#env-health-cpu .nk-tile-value")).to_have_text("42%")
  held = Held(page)
  page.clock.fast_forward(31000)
  expect(page.locator('#env-list > .nk-refresh [data-act="refresh"]')).to_have_attribute("aria-busy", "true")
  expect(page.locator("#env-split")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#env-rows .nk-pane-row-name").first).to_have_text(FIRST)
  held.release("list")
  held.release("signals")
  expect(page.locator('#env-list > .nk-refresh [data-act="refresh"]')).to_have_attribute("aria-busy", "false")


def test_choosing_a_row_settles_the_item_with_a_short_fade(portal_page):
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=1440, height=900, api=API)))
  expect(page.locator("#env-health-cpu .nk-tile-value")).to_have_text("42%")
  still(page)
  page.locator('#env-rows a.nk-pane-row[href="#/environments/staging"]').click()
  expect(page.locator("#env-name")).to_have_text("staging")
  expect(page.locator("#env-one")).to_have_attribute("data-settle", "")
  head = page.locator("#env-head")
  assert head.evaluate("e => getComputedStyle(e).animationName") == "nk-settle"
  assert head.evaluate("e => getComputedStyle(e).animationDuration") == "0.22s"
  # A row, a chip and a tab change colour smoothly.
  for piece in ("#env-rows .nk-pane-row", "#env-chips .nk-chip"):
    assert "background-color" in page.locator(piece).first.evaluate("e => getComputedStyle(e).transitionProperty")


def test_under_reduced_motion_nothing_runs_while_loading_nor_on_arrival(portal_page):
  opened, expect = portal_page
  page, held = waiting(opened, 1440, reduced=True)
  # A flat placeholder: the words are hidden and the shimmer stands still.
  name = page.locator("#env-rows .nk-pane-row-name").first
  assert name.evaluate("e => getComputedStyle(e).color") == "rgba(0, 0, 0, 0)"
  assert name.evaluate("e => getComputedStyle(e).animationName") == "none"
  assert name.evaluate("e => getComputedStyle(e).backgroundImage") == "none"
  assert name.evaluate("e => getComputedStyle(e).backgroundColor") != "rgba(0, 0, 0, 0)"
  assert running(page) == 0
  held.release("list")
  expect(page.locator("#env-split")).not_to_have_attribute("data-loading", "")
  assert running(page) == 0
  held.release("signals")
  expect(page.locator("#env-one")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#env-health-cpu .nk-tile-value")).to_have_text("42%")
  assert running(page) == 0
  # The meter is at its value at once.
  meter = page.locator("#env-health-cpu .nk-meter")
  assert round(100 * page.locator("#env-health-cpu .nk-meter-fill").bounding_box()["width"] / meter.bounding_box()["width"]) == 42
  page.locator('#env-rows a.nk-pane-row[href="#/environments/staging"]').click()
  expect(page.locator("#env-name")).to_have_text("staging")
  assert running(page) == 0


# The kit's other arrival pieces, which Environments has none of: a bar that grows from its base, a line that draws itself
# and a headline number that counts up, in a frame put on the page for the test (the CSSOM, never a style attribute).
PIECES = """async () => {
  const kit = await import("/split.js");
  const frame = document.createElement("div");
  frame.id = "pieces";
  frame.innerHTML = '<b id="count" data-count-up>1,250 units</b><svg id="plot" viewBox="0 0 10 10" width="100" height="100">'
    + '<rect id="bar" class="nk-grow" x="0" y="0" width="4" height="10"></rect>'
    + '<path id="line" class="nk-draw" pathLength="1" d="M0 5 L10 5" fill="none" stroke="currentColor"></path></svg><div id="box" class="nk-skeleton"></div>';
  document.getElementById("environments").append(frame);
  kit.loading(frame, true);
  window.piecesArrive = () => kit.loading(frame, false);
}"""


def test_a_bar_grows_from_its_base_a_line_draws_itself_and_a_headline_number_counts_up(portal_page):
  opened, expect = portal_page
  page = navigation.environments(navigation.home(opened([], width=1440, height=900, api=API)))
  page.evaluate(PIECES)
  style = "([id, name]) => getComputedStyle(document.getElementById(id))[name]"
  expect(page.locator("#pieces")).to_have_attribute("aria-busy", "true")
  assert page.evaluate(style, ["bar", "transform"]) == "matrix(1, 0, 0, 0.05, 0, 0)"
  assert page.evaluate(style, ["bar", "transformOrigin"]).endswith("10px")
  assert page.evaluate(style, ["line", "strokeDashoffset"]) in ("1", "1px")
  assert page.evaluate(style, ["box", "animationName"]) == "nk-shimmer"
  page.evaluate("window.piecesArrive()")
  expect(page.locator("#pieces")).not_to_have_attribute("data-loading", "")
  # On its way: the number is below its value, the bar below its height.
  seen = page.locator("#count").text_content()
  assert re.fullmatch(r"[\d,]+ units", seen) and int(seen.split()[0].replace(",", "")) < 1250
  assert "transform" in page.evaluate(style, ["bar", "transitionProperty"])
  assert "stroke-dashoffset" in page.evaluate(style, ["line", "transitionProperty"])
  expect(page.locator("#count")).to_have_text("1,250 units")
  still(page)
  assert page.evaluate(style, ["bar", "transform"]) in ("none", "matrix(1, 0, 0, 1, 0, 0)")
  assert page.evaluate(style, ["line", "strokeDashoffset"]) in ("0", "0px")


def test_under_reduced_motion_the_number_is_there_at_once(portal_page):
  opened, expect = portal_page
  # Before the menu's entry is touched: its mark slides to it for a moment, and that is off as well.
  page = opened([], width=1440, height=900, api=API)
  page.emulate_media(reduced_motion="reduce")
  navigation.environments(navigation.home(page))
  page.evaluate(PIECES)
  assert running(page) == 0
  page.evaluate("window.piecesArrive()")
  assert page.locator("#count").text_content() == "1,250 units"
  assert running(page) == 0


@pytest.mark.parametrize("width", [1440, 390])
def test_while_the_first_answer_is_on_its_way_the_menu_has_the_destination_and_the_status_bar_says_live(portal_page, width):
  """#2948, the mockup's Hold: opened on the Environments' route, the menu is complete and the status bar's left says the
  live state before any data; the time of the last read joins it once there is one."""
  opened, expect = portal_page
  page, held = waiting(opened, width)
  destination = page.locator("#tabs [data-tab=environments]")
  navigation.open_menu(page)
  # A phone's bar shows it with no area to open.
  if width >= 600:
    page.locator('#tabs [data-area="platform"]').click()
  expect(destination).to_be_visible()
  expect(destination).to_have_attribute("aria-current", "page")
  expect(destination.locator(".label")).to_have_text("Environments")
  expect(page.locator("#shell-live")).to_be_visible()
  expect(page.locator("#shell-live-text")).to_have_text("Live")
  # No read has ended yet: there is no time to show, and the list's line says it reads.
  expect(page.locator("#shell-updated")).to_be_hidden()
  line = page.locator("#env-list > .nk-refresh .nk-refresh-text")
  expect(line).to_have_text("Updating…")
  held.release("list")
  held.release("signals")
  page.locator("#env-split:not([data-loading])").wait_for()
  expect(destination).to_have_count(1)
  expect(destination).to_have_attribute("aria-current", "page")
  expect(line).to_contain_text("Live, every 30 s · updated ")


def test_an_api_that_serves_no_environments_takes_the_destination_away_again(portal_page):
  opened, expect = portal_page
  page = opened([], width=1440, height=900, scheme="light", locale="en-US", api=API)
  page.route(re.compile(r"/v1/environment/"), lambda route: route.fulfill(status=404, content_type="application/json", body="{}"))
  page.goto(f"{page.stand.url}/#/environments")
  page.reload()
  expect(page.locator('#tabs [data-area="platform"]')).to_be_visible()
  expect(page.locator("#tabs [data-tab=environments]")).to_have_count(0)
