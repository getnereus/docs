"""The NDS's list row (#3406, nds/components/list-row; the mockup docs/specs/0017-user-onboarding/project-picker-v2.html,
items 14, 16 and 17 and gesture B) in the real portal, on the Teams screen's stand-in API (test_teams_browser.py): on a
phone a swipe to the left slides the whole row and uncovers its actions (Resend, then Revoke, the destructive last), one
row open at a time, a tap elsewhere closes it, and an action runs as the item's own; a long press opens the same actions
in the kit's menu; on a desktop a hover shows them; the swipe hint plays on the first row only without reduced motion and
counts on the device; the menu's pin is the panel button; an item's facts fold on a phone and the choice is kept. Also
the NDS's own page (nds/components/list-row/index.html), served as the docs site serves it. Skips when there is no
browser."""
import functools
import http.server
import pathlib
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


def load(name, path):
  import importlib.machinery
  import importlib.util
  loader = importlib.machinery.SourceFileLoader(name, str(path))
  module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
  loader.exec_module(module)
  return module


teams = load("teams_browser", HERE / "test_teams_browser.py")
still_page = teams.still_page
Stand, opened_on, PHONE, DESK, PAYMENTS = teams.Stand, teams.opened_on, teams.PHONE, teams.DESK, teams.PAYMENTS
FIRST = '#teams-rows .nk-swipe[data-key="inv-1ab2cd"]'
SECOND = '#teams-rows .nk-swipe[data-key="inv-3oc4ll"]'


def swipe(page, selector, dx):
  box = page.locator(selector).bounding_box()
  y = box["y"] + box["height"] / 2
  x = box["x"] + box["width"] - 40
  page.mouse.move(x, y)
  page.mouse.down()
  for step in range(1, 9):
    page.mouse.move(x + dx * step / 8, y + 2)
  page.mouse.up()


def test_a_swipe_left_uncovers_the_row_s_actions_one_row_at_a_time_and_a_tap_elsewhere_closes_it(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  first = page.locator(FIRST)
  expect(first.locator(".nk-swipe-acts button")).to_have_text(["Resend", "Revoke"])
  expect(first.locator(".nk-swipe-acts button").last).to_have_attribute("data-danger", "")
  # The row says its long press (or Shift+F10) opens a menu.
  expect(first.locator(".nk-pane-row")).to_have_attribute("aria-haspopup", "menu")
  swipe(page, FIRST, -160)
  expect(first).to_have_attribute("data-open", "")
  expect(first.locator(".nk-swipe-acts button").first).to_be_visible()
  # The swipe chose nothing: the list stays.
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  swipe(page, SECOND, -160)
  expect(page.locator(SECOND)).to_have_attribute("data-open", "")
  expect(first).not_to_have_attribute("data-open", "")
  page.locator("#teams-filter").click()
  expect(page.locator("#teams-rows .nk-swipe[data-open]")).to_have_count(0)
  # An action runs as the item's own: Revoke asks first, with the command.
  swipe(page, FIRST, -160)
  page.locator(f"{FIRST} .nk-swipe-acts button", has_text="Revoke").click()
  expect(page.locator(".nk-dialog .nk-term")).to_contain_text("nereus invitation delete inv-1ab2cd")
  page.locator('.nk-dialog [data-act="ok"]').click()
  expect(page.locator(FIRST)).to_have_count(0)


def test_a_long_press_opens_the_row_s_actions_in_the_kit_s_menu(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route="#/teams/invitations")
  box = page.locator(FIRST).bounding_box()
  page.mouse.move(box["x"] + 60, box["y"] + box["height"] / 2)
  page.mouse.down()
  page.wait_for_timeout(700)
  page.mouse.up()
  expect(page.locator(".nk-menu .nk-menu-item")).to_have_text(["Resend", "Revoke"])
  expect(page.locator("#teams-split")).to_have_attribute("data-pane", "list")
  page.locator(".nk-menu .nk-menu-item", has_text="Resend").click()
  # On the list's pane the item is not shown: the snack says it was sent.
  expect(page.locator(".nk-snack")).to_be_visible()
  assert len(stand.sent("PUT", "/v1/authentication/invitations/inv-1ab2cd")) == 1


def test_on_a_desktop_a_hover_shows_the_row_s_actions(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK, route="#/teams/invitations")
  acts = page.locator(f"{FIRST} .nk-swipe-acts")
  expect(acts).to_be_hidden()
  page.locator(FIRST).hover()
  expect(acts).to_be_visible()
  expect(acts.locator("button")).to_have_count(2)
  expect(acts.locator("button").first).to_have_attribute("title", "Resend")
  # Hover away: hidden again.
  page.locator("#teams-filter").hover()
  expect(acts).to_be_hidden()
  # In the Tab order on a desktop; narrowed to a phone with no new draw, out of it, and back in when widened again.
  attributes = lambda value: [teams.attributes_are(expect, page.locator(f"{FIRST} .nk-swipe-act"), "tabindex", [value, value])]
  attributes("0")
  page.set_viewport_size({"width": 590, "height": 844})
  attributes("-1")
  page.set_viewport_size({"width": 700, "height": 844})
  attributes("0")


def test_the_hint_plays_on_the_first_row_only_without_reduced_motion_and_counts_on_the_device(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), PHONE, route="#/teams/invitations")
  # Reduced motion (the fixture's): no hint, nothing counted.
  expect(page.locator("#teams-rows .nk-swipe[data-hint]")).to_have_count(0)
  page.wait_for_function("() => localStorage.getItem('nereus.listRow.hint') === null")
  page.emulate_media(reduced_motion="no-preference")
  page.evaluate("location.hash = '#/teams/teams'")
  page.locator('#teams-rows [data-kind="team"]').first.wait_for()
  page.evaluate("location.hash = '#/teams/invitations'")
  page.wait_for_function("() => localStorage.getItem('nereus.listRow.hint') === '1'")
  # A swipe ends the hints on this device.
  swipe(page, FIRST, -160)
  page.wait_for_function("() => localStorage.getItem('nereus.listRow.hint') === '3'")


def test_the_menu_s_pin_is_the_panel_button_on_the_left(still_page):
  opened, expect = still_page
  page = opened_on(opened, Stand(), DESK)
  pin = page.locator("#menu-pin")
  expect(pin).to_have_class("menu-pin nk-panel-button")
  expect(pin).to_have_attribute("data-side", "left")
  expect(pin.locator("svg .nk-panel-strip")).to_have_count(1)
  expect(pin).to_have_attribute("aria-expanded", "true")
  pin.click()
  expect(pin).to_have_attribute("aria-expanded", "false")


def test_an_item_s_facts_fold_on_a_phone_open_on_a_desktop_and_the_choice_is_kept(still_page):
  opened, expect = still_page
  stand = Stand()
  page = opened_on(opened, stand, PHONE, route=f"#/teams/teams/{PAYMENTS}")
  toggle = page.locator("#teams-one .nk-facts-toggle")
  expect(toggle).to_have_attribute("aria-expanded", "false")
  expect(page.locator("#teams-facts")).to_be_hidden()
  toggle.click()
  expect(page.locator("#teams-facts")).to_be_visible()
  page.reload()
  page.locator("#teams-facts").wait_for()
  expect(page.locator("#teams-one .nk-facts-toggle")).to_have_attribute("aria-expanded", "true")
  desk = opened_on(opened, Stand(), DESK, route=f"#/teams/teams/{PAYMENTS}")
  expect(desk.locator("#teams-one .nk-facts-toggle")).to_be_hidden()
  expect(desk.locator("#teams-facts")).to_be_visible()


@pytest.fixture
def nds_url():
  handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(REPO))
  handler.log_message = lambda *_: None
  server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
  threading.Thread(target=server.serve_forever, daemon=True).start()
  yield f"http://127.0.0.1:{server.server_address[1]}/nds/components/list-row/index.html"
  server.shutdown()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_nds_page_shows_the_row_closed_and_chosen_and_swipes_on_a_phone(nds_url, scheme):
  pytest.importorskip("playwright")
  from playwright import sync_api
  with sync_api.sync_playwright() as playwright:
    browser = teams.org.baseline.navigation.chromium(playwright)
    page = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{nds_url}?theme={scheme}")
    expect = sync_api.expect
    expect(page.locator("html")).to_have_attribute("data-theme", scheme)
    expect(page.locator(".nk-swipe .nk-pane-row[aria-current=true]")).to_have_count(1)
    swipe(page, ".nk-swipe >> nth=0", -160)
    expect(page.locator(".nk-swipe").first).to_have_attribute("data-open", "")
    gallery = browser.new_page(viewport={"width": 1440, "height": 900})
    gallery.on("pageerror", lambda error: errors.append(str(error)))
    gallery.goto(nds_url)
    expect(gallery.locator("iframe")).to_have_count(4)
    browser.close()
    assert errors == []
