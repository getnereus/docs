"""Status on the kit's Split frame (#2947, the journey #2942), in the real portal (index.html, app.js, split.js, kit.css) on
a stand-in API: the Nereids as the list, under the summary line, the filter field and the chips; one Nereid's charts as the
item, its header with the Reef, the version and the RED numbers as facts and the range at the right of them, the six
charts as cards (three in a row, two under a 1300 px window, one on a phone) and Details in the side column. On a computer
the list opens with the first Nereid needing attention chosen; close or a click on the chosen row leaves nothing chosen.
On a phone a tap opens the Nereid and the shell's back arrow returns. Skips when there is no browser."""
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
DETAILS = {
  **navigation.FLUX,
  "secrets/openbao": (200, {**navigation.DETAIL, "reef": "secrets", "nereid": "openbao"}),
}


def status(opened, width, height=900, locale="en-US", api=None, start=""):
  """The Status screen at a window's width, once its rows are there."""
  page = navigation.home(opened([], width=width, height=height, locale=locale, status=(200, navigation.SIGNALLED), detail=DETAILS, api=api, start=start))
  page.locator("#attention .nk-pane-row").first.wait_for()
  return page


def still(page):
  """Waits until the item's pane is still: it settles as it is chosen (#2946, a short fade and a 6 px rise)."""
  for _ in range(40):
    if page.locator("#nereid").evaluate("pane => pane.getAnimations({ subtree: true }).filter((each) => each.animationName === 'nk-settle').length") == 0:
      break
    page.wait_for_timeout(50)
  return page


def row(page, nereid):
  return page.locator(f'#status-rows a.nk-pane-row[href^="#/nereids/"][href*="/{nereid}/"]')


def chosen(page):
  return page.locator('#status-rows a.nk-pane-row[aria-current="true"]')


def width_of(locator):
  return locator.bounding_box()["width"]


def columns(page, selector):
  """How many columns a grid's children sit in: the distinct left edges of its visible children."""
  return page.locator(selector).evaluate("grid => new Set([...grid.children].filter((each) => each.offsetParent).map((each) => Math.round(each.getBoundingClientRect().left))).size")


def test_a_computer_opens_the_list_with_the_first_nereid_needing_attention_and_close_leaves_nothing_chosen(portal_page):
  opened, expect = portal_page
  page = still(status(opened, 1440))
  frame = page.locator("#status-split")
  expect(frame).to_have_class(re.compile(r"\bnk-split\b"))
  expect(frame).to_have_attribute("data-panes", "two")
  assert round(width_of(page.locator("#status-list"))) == 340
  # The list's head: the summary line with its refresh, the filter field and the chips with their counts.
  expect(page.locator("#summary-title")).to_have_text("1 needs attention")
  expect(page.locator("#summary-line")).to_have_text(re.compile(r"^4 ready · checked \d\d?:\d\d"))
  expect(page.locator("#refresh")).to_be_visible()
  expect(page.locator("#search-text")).to_have_attribute("placeholder", "Filter Nereids")
  expect(page.locator("#status-chips [data-filter]")).to_have_text(["All6", "Attention2", "Ready4"])
  # Each row: the Nereid, its state, and one line of its reefs and RED numbers; a reef waiting for one opens nothing.
  flux = row(page, "flux")
  expect(flux.locator(".nk-pane-row-name")).to_have_text("flux")
  expect(flux.locator(".nk-item-state")).to_have_text("NotReady")
  expect(flux.locator(".nk-pane-row-meta")).to_have_text("release · the HelmRelease podinfo failed: install retries exhausted · 0.31/s · 12% err · p95 840ms")
  expect(page.locator("#unserved div.nk-pane-row .nk-pane-row-name")).to_have_text("tenancy")
  # The first Nereid needing attention is chosen; the route stays the home's.
  expect(chosen(page)).to_have_count(1)
  expect(chosen(page).locator(".nk-pane-row-name")).to_have_text("flux")
  expect(page.locator("#detail-name")).to_have_text("flux")
  expect(page.locator("#detail-nereid")).to_have_text("release · Nereid flux")
  expect(page.locator("#app-title")).to_have_text("flux")
  expect(page.locator("#app-subtitle")).to_have_text("Status")
  assert navigation.at_hash(page) == "#/status"
  # Another row chooses it, and the route names it.
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  assert navigation.at_hash(page) == "#/nereids/secrets/openbao/1h"
  # Close: nothing chosen, the pane says so with the list's numbers.
  page.locator("#detail-close").click()
  expect(page.locator("#status-nothing")).to_be_visible()
  expect(page.locator("#status-nothing h2")).to_have_text("No Nereid chosen")
  expect(page.locator("#status-nothing .nk-tile-value")).to_have_text(["6", "2", "4"])
  expect(page.locator("#nereid")).to_be_hidden()
  expect(chosen(page)).to_have_count(0)
  assert navigation.at_hash(page) == "#/status"
  expect(page.locator("#app-title")).to_have_text("Status")
  # A row chooses again; a click on the chosen row leaves nothing chosen.
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  row(page, "openbao").click()
  expect(page.locator("#status-nothing")).to_be_visible()
  expect(chosen(page)).to_have_count(0)


def test_the_item_s_header_has_the_facts_and_the_range_at_their_right(portal_page):
  opened, expect = portal_page
  page = navigation.detail(still(status(opened, 1440)))
  facts = page.locator("#detail-facts")
  expect(facts.locator("dt")).to_have_text(["Reef", "Version", "Rate", "Errors", "p95"])
  expect(facts.locator("dd")).to_have_text(["release", "1.0.0", "0.31/s", "12%", "840ms"])
  # The list holds the facts alone: the range is no fact, and a list with a stray child is read wrong (WCAG 1.3.1).
  expect(facts.locator("dl > div:has(> dt + dd)")).to_have_count(5)
  expect(facts.locator("dl > *")).to_have_count(5)
  ranges = facts.locator(".nk-facts-end [data-range]")
  expect(ranges).to_have_text(["5m", "1h", "24h", "7d"])
  expect(ranges.nth(1)).to_have_attribute("aria-pressed", "true")
  # The range sits at the right of the facts line.
  assert ranges.nth(3).bounding_box()["x"] + ranges.nth(3).bounding_box()["width"] > facts.bounding_box()["x"] + facts.bounding_box()["width"] - 4
  ranges.nth(2).click()
  expect(ranges.nth(2)).to_have_attribute("aria-pressed", "true")
  assert navigation.at_hash(page) == "#/nereids/release/flux/24h"
  navigation.wait_range_asked(page, "24h")


@pytest.mark.parametrize(("width", "wanted"), [(1440, 3), (1100, 2)])
def test_the_six_charts_are_cards_three_in_a_row_two_under_1300_px_and_details_beside_or_under(portal_page, width, wanted):
  opened, expect = portal_page
  page = navigation.detail(still(status(opened, width)))
  cards = page.locator("#detail-plots > .detail-card")
  expect(cards.locator(".detail-label")).to_have_text(["Rate", "Errors", "Duration", "Saturation", "CPU", "Memory"])
  assert columns(page, "#detail-plots") == wanted
  # CPU and memory keep their request and limit notes in their cards.
  expect(cards.nth(4).locator(".detail-note")).to_have_text(["request 100m", "recommended 25m", "limit 500m"])
  # Details: the Reef, the Nereid, the version and the requests.
  details = page.locator("#detail-details")
  expect(details.locator("dt")).to_have_text(["Reef", "Nereid", "Version", "CPU request", "Memory request", "Recommended"])
  expect(details.locator("dd").nth(1)).to_have_text("flux")


def test_a_wide_window_gives_details_its_side_column(portal_page):
  opened, expect = portal_page
  page = navigation.detail(still(status(opened, 1920, 1080)))
  side = page.locator("#nereid .nk-side")
  assert round(width_of(side)) == 320
  assert side.bounding_box()["x"] > page.locator("#detail-plots").bounding_box()["x"] + width_of(page.locator("#detail-plots"))


@pytest.mark.parametrize("width", [1440, 900])
def test_the_nereid_takes_the_whole_width_and_escape_brings_the_list_back(portal_page, width):
  opened, expect = portal_page
  page = still(status(opened, width))
  frame = page.locator("#status-split")
  widen = page.locator("#detail-widen")
  expect(widen).to_be_visible()
  widen.click()
  expect(frame).to_have_attribute("data-wide", "")
  expect(page.locator("#status-list")).to_be_hidden()
  assert round(width_of(page.locator("#nereid"))) == round(width_of(frame))
  expect(page.locator("#detail-name")).to_have_text("flux")
  page.keyboard.press("Escape")
  expect(page.locator("#status-list")).to_be_visible()
  expect(widen).to_have_attribute("aria-pressed", "false")


def test_a_phone_shows_the_list_and_a_tap_opens_the_nereid_with_the_shell_s_back_arrow(portal_page):
  opened, expect = portal_page
  page = status(opened, 390, 844)
  frame = page.locator("#status-split")
  expect(frame).to_have_attribute("data-panes", "one")
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_hidden()
  expect(page.locator("#status-nothing")).to_be_hidden()
  row(page, "flux").click()
  navigation.detail(page)
  expect(page.locator("#nereid")).to_be_visible()
  expect(page.locator("#status-list")).to_be_hidden()
  # Inside the shell: its top bar names the Nereid, its back arrow returns to the list.
  expect(page.locator("#app-bar")).to_be_visible()
  expect(page.locator("#app-title")).to_have_text("flux")
  expect(page.locator("#detail-widen")).to_be_hidden()
  assert columns(page, "#detail-plots") == 1
  page.locator("#app-back").click()
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#nereid")).to_be_hidden()
  assert navigation.at_hash(page) == "#/status"


def test_a_shared_link_opens_the_nereid_beside_the_list(portal_page):
  opened, expect = portal_page
  page = navigation.detail(status(opened, 1440, start=navigation.ROUTE))
  expect(page.locator("#status-list")).to_be_visible()
  expect(page.locator("#detail-name")).to_have_text("flux")
  expect(chosen(page).locator(".nk-pane-row-name")).to_have_text("flux")


def test_the_charts_arrive_the_bars_grow_the_lines_draw_and_the_numbers_count_up(portal_page):
  opened, expect = portal_page
  # Under 1280 px the charts are the portal's own SVG: their area grows and their line draws itself.
  page = navigation.detail(still(status(opened, 1100)))
  card = page.locator("#detail-plots > .detail-card").first
  expect(card.locator(".detail-value")).to_have_attribute("data-count-up", "")
  expect(card.locator("svg .chart-area")).to_have_class(re.compile(r"\bnk-grow\b"))
  expect(card.locator("svg .chart-line")).to_have_class(re.compile(r"\bnk-draw\b"))
  expect(card.locator("svg .chart-line")).to_have_attribute("pathLength", "1")
  expect(page.locator("#nereid")).not_to_have_attribute("data-loading", "")


def test_the_top_bar_has_the_wall_when_the_environments_are_served(portal_page):
  opened, expect = portal_page
  page = status(opened, 1440, api=navigation.ENVIRONMENTS)
  page.locator('#tabs [data-tab="environments"]').wait_for(state="attached")
  expect(page.locator("#env-wall-open")).to_be_visible()
  expect(page.locator("#env-wall-open")).to_have_attribute("href", "#/wall/environments")
  # Live or Manual is the status bar's Live chip (#3153), never a menu in the top bar.
  expect(page.locator("#env-menu-open")).to_have_count(0)


class Held:
  """GET /v1/status and a Nereid's answers, held until the test lets them go."""

  def __init__(self, page):
    self.waiting = {"list": [], "detail": []}
    self.open = {"list": False, "detail": False}
    page.route(re.compile(r"/v1/status"), self.hold)

  def hold(self, route):
    kind = "detail" if "/v1/status/" in route.request.url else "list"
    if self.open[kind]:
      route.continue_()
    else:
      self.waiting[kind].append(route)

  def release(self, kind):
    self.open[kind] = True
    for route in self.waiting[kind]:
      route.continue_()
    self.waiting[kind] = []


def waits_with_its_header(page, expect):
  """flux before its answer: the header from the list's row, with no skeleton over it, and the skeleton on the body."""
  expect(page.locator("#detail-body")).to_have_attribute("data-loading", "")
  expect(page.locator("#nereid")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#detail-name")).to_have_text("flux")
  expect(page.locator("#detail-chip")).to_have_text("NotReady")
  expect(page.locator("#detail-facts dd")).to_have_text(["release", "1.0.0", "0.31/s", "12%", "840ms"])
  expect(page.locator("#detail-facts dd").first).not_to_have_css("color", "rgba(0, 0, 0, 0)")


def shows_its_numbers(page, expect):
  expect(page.locator("#detail-body")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#nereid")).not_to_have_attribute("data-loading", "")
  expect(page.locator("#detail-plots .detail-value").first).to_have_text("0.26/s")


@pytest.mark.parametrize("width", [390, 1440])
def test_a_nereid_s_header_shows_at_once_while_its_answer_is_on_its_way(portal_page, width):
  opened, expect = portal_page
  page = status(opened, width)
  if width > 840:
    navigation.detail(page)
    page.locator("#detail-close").click()
  held = Held(page)
  held.release("list")
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  if width < 840:
    page.locator("#app-back").click()
  # flux was open before on a computer (it is the first pick): another range has no numbers kept.
  page.evaluate("() => { window.location.hash = '#/nereids/release/flux/24h'; }")
  waits_with_its_header(page, expect)
  held.release("detail")
  shows_its_numbers(page, expect)


def test_a_nereid_opened_again_shows_its_last_numbers_at_once_and_reads_them_again(portal_page):
  opened, expect = portal_page
  page = navigation.detail(status(opened, 1440))
  shows_its_numbers(page, expect)
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  held = Held(page)
  held.release("list")
  row(page, "flux").click()
  expect(page.locator("#detail-name")).to_have_text("flux")
  shows_its_numbers(page, expect)
  # The answer is still on its way: what shows is what was kept, and the new one is asked for.
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "true")
  assert held.waiting["detail"]
  held.release("detail")
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "false")
  shows_its_numbers(page, expect)


def test_an_answer_that_comes_after_its_nereid_was_left_is_kept_and_shows_on_the_way_back(portal_page):
  opened, expect = portal_page
  page = status(opened, 390)
  held = Held(page)
  held.release("list")
  row(page, "flux").click()
  waits_with_its_header(page, expect)
  page.locator("#app-back").click()
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  page.locator("#app-back").click()
  row(page, "flux").click()
  waits_with_its_header(page, expect)
  for _ in range(100):
    if len(held.waiting["detail"]) == 3:
      break
    page.wait_for_timeout(50)
  # flux's first answer comes while its second is on its way: it shows, and the second is still waited for.
  assert len(held.waiting["detail"]) == 3
  first, second = held.waiting["detail"].pop(0), held.waiting["detail"].pop(0)
  assert "/release/flux" in first.request.url
  first.continue_()
  shows_its_numbers(page, expect)
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "true")
  # openbao's answer comes while flux shows: it changes nothing there, and openbao opened again has its numbers.
  with page.expect_response(re.compile(r"/v1/status/secrets/openbao")):
    second.continue_()
  expect(page.locator("#detail-name")).to_have_text("flux")
  page.locator("#app-back").click()
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  shows_its_numbers(page, expect)
  expect(page.locator("#nereid")).to_have_attribute("aria-busy", "true")
  held.release("detail")


def test_a_nereid_opened_again_says_the_new_read_failed_in_place_of_its_last_numbers(portal_page):
  opened, expect = portal_page
  page = navigation.detail(status(opened, 1440))
  shows_its_numbers(page, expect)
  row(page, "openbao").click()
  expect(page.locator("#detail-name")).to_have_text("openbao")
  held = Held(page)
  held.release("list")
  row(page, "flux").click()
  shows_its_numbers(page, expect)
  for _ in range(100):
    if held.waiting["detail"]:
      break
    page.wait_for_timeout(50)
  for route in held.waiting["detail"]:
    route.fulfill(status=503, content_type="application/json", body='{"error": {"code": 503, "message": "cannot read"}}')
  expect(page.locator("#detail-error")).to_be_visible()
  expect(page.locator("#detail-body")).to_be_hidden()
  expect(page.locator("#detail-name")).to_have_text("flux")


def asked(page, held, count):
  """Waits until count of the detail's asks are held."""
  for _ in range(100):
    if len(held.waiting["detail"]) >= count:
      break
    page.wait_for_timeout(50)
  assert len(held.waiting["detail"]) == count


def test_an_answer_older_than_a_not_found_is_never_kept(portal_page):
  opened, expect = portal_page
  page = status(opened, 390)
  held = Held(page)
  held.release("list")
  row(page, "flux").click()
  waits_with_its_header(page, expect)
  page.locator("#app-back").click()
  row(page, "flux").click()
  asked(page, held, 2)
  first, second = held.waiting["detail"]
  held.waiting["detail"] = []
  second.fulfill(status=404, content_type="application/json", body='{"error": {"code": 404, "message": "no such Nereid"}}')
  expect(page.locator("#detail-error")).to_be_visible()
  with page.expect_response(re.compile(r"/v1/status/release/flux")):
    first.continue_()
  page.locator("#app-back").click()
  row(page, "flux").click()
  asked(page, held, 1)
  waits_with_its_header(page, expect)
  held.release("detail")


def test_a_sign_in_that_ended_forgets_the_last_numbers(portal_page):
  opened, expect = portal_page
  page = navigation.detail(status(opened, 1440))
  shows_its_numbers(page, expect)
  held = Held(page)
  held.release("list")
  page.route(re.compile(r"/v1/status/secrets/openbao"), lambda route: route.fulfill(
    status=401, content_type="application/json", body='{"error": {"code": 401, "message": "invalid token"}}'))
  row(page, "openbao").click()
  expect(page.locator("#detail-error")).to_be_visible()
  row(page, "flux").click()
  asked(page, held, 1)
  waits_with_its_header(page, expect)
  held.release("detail")


def test_the_skeleton_holds_the_split_until_the_answers_arrive(portal_page):
  opened, expect = portal_page
  page = opened([], width=1440, height=900, scheme="light", status=(200, navigation.SIGNALLED), detail=DETAILS)
  held = Held(page)
  page.reload()
  page.locator("#status-split[data-loading]").wait_for()
  # Every box at its final size: the list's rows and, side by side, the item's header and its six cards.
  expect(page.locator("#status-rows .nk-pane-row")).to_have_count(4)
  expect(page.locator("#detail-plots > .detail-card")).to_have_count(6)
  expect(page.locator("#status-rows")).to_have_attribute("aria-hidden", "true")
  held.release("list")
  expect(page.locator("#status-split")).not_to_have_attribute("data-loading", "")
  expect(chosen(page).locator(".nk-pane-row-name")).to_have_text("flux")
  # The list is there, the Nereid's numbers are not: only what its answer gives waits on the skeleton (#4222).
  waits_with_its_header(page, expect)
  expect(page.locator("#detail-plots > .detail-card")).to_have_count(6)
  held.release("detail")
  shows_its_numbers(page, expect)
  expect(page.locator("#detail-plots .detail-value").first).to_have_text("0.26/s")
